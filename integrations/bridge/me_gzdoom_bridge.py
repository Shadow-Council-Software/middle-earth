#!/usr/bin/env python3
"""
Bridge: GZDoom (or any process emitting ME_BRIDGE lines) -> MIDDLE-EARTH FPS client.

Telemetry format (from ZScript):
  ME_BRIDGE x=<float> y=<float> ang=<float> map=<name>

Run (example):
  pip install -e /path/to/middle-earth
  middle-earth-server server --host 127.0.0.1 --port 8765
  gzdoom -file middle_earth_bridge.pk3 +logfile /tmp/me_gzdoom.log
  PYTHONPATH=src python3 integrations/bridge/me_gzdoom_bridge.py \\
    --log-file /tmp/me_gzdoom.log --client-id doom-p1 --team alpha --role FPS

Or pipe stdout:
  gzdoom -file middle_earth_bridge.pk3 2>&1 | \\
  PYTHONPATH=src python3 integrations/bridge/me_gzdoom_bridge.py --stdin ...
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import re
import sys
from pathlib import Path
from typing import Optional, Tuple

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.simulation import GRID_H, GRID_W, Role
from middleware_py.transport_tcp import LocalGameClient

_LINE = re.compile(
    r"^ME_BRIDGE\s+x=([-\d.]+)\s+y=([-\d.]+)\s+ang=([-\d.]+)\s+map=(\S+)\s*$"
)
_BOOT = re.compile(r"^ME_BRIDGE boot handler=")


def quantize(x: float, y: float, bounds: dict[str, float]) -> Tuple[int, int]:
    min_x = float(bounds["min_x"])
    max_x = float(bounds["max_x"])
    min_y = float(bounds["min_y"])
    max_y = float(bounds["max_y"])
    if max_x <= min_x or max_y <= min_y:
        raise ValueError("invalid bounds: max must exceed min")
    nx = (x - min_x) / (max_x - min_x)
    ny = (y - min_y) / (max_y - min_y)
    gx = int(nx * float(GRID_W - 1))
    gy = int(ny * float(GRID_H - 1))
    gx = max(0, min(GRID_W - 1, gx))
    gy = max(0, min(GRID_H - 1, gy))
    return gx, gy


def yaw_bucket(deg: float, step: float) -> float:
    s = max(1.0, step)
    return round((float(deg) % 360.0) / s) * s


async def _drain_client(cli: LocalGameClient, *, verbose: bool, trace_inputs: bool) -> None:
    eid = cli.entity_id or ""
    while True:
        msg = await cli.recv()
        if msg.get("type") == "state":
            snap = msg.get("snapshot") or {}
            if trace_inputs and eid:
                ent = next((e for e in snap.get("entities", []) if e.get("id") == eid), None)
                pos = ent.get("pos") if ent else None
                print(
                    f"[me<<] tick={snap.get('tick')} my_entity={eid} my_pos={pos} "
                    f"last={snap.get('last_event')}",
                    flush=True,
                )
            elif verbose:
                print(f"[me] state tick={snap.get('tick')} roster={msg.get('roster')}", flush=True)
        elif verbose:
            print(f"[me] {msg}", flush=True)


async def _pump_log_file(path: Path, q: asyncio.Queue[str]) -> None:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        f.seek(0, 2)
        partial = ""
        while True:
            chunk = await asyncio.to_thread(f.read, 4096)
            if chunk:
                partial += chunk
                while "\n" in partial:
                    line, partial = partial.split("\n", 1)
                    await q.put(line)
            else:
                await asyncio.sleep(0.05)


async def _pump_stdin(q: asyncio.Queue[str]) -> None:
    loop = asyncio.get_event_loop()
    while True:
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if not line:
            await q.put("")
            return
        await q.put(line.rstrip("\n"))


async def _run_async(args: argparse.Namespace) -> None:
    bounds = {
        "min_x": args.min_x,
        "max_x": args.max_x,
        "min_y": args.min_y,
        "max_y": args.max_y,
    }
    role = Role(args.role.upper())
    cli = LocalGameClient(
        client_id=args.client_id,
        role=role,
        team=args.team.lower(),
        host=args.host,
        port=args.port,
    )
    await cli.connect()
    print(f"[me] joined session_id={cli.session_id} entity_id={cli.entity_id}", flush=True)

    drain = asyncio.create_task(
        _drain_client(cli, verbose=args.verbose, trace_inputs=args.trace_inputs)
    )
    q: asyncio.Queue[str] = asyncio.Queue()
    if args.log_file:
        asyncio.create_task(_pump_log_file(Path(args.log_file), q))
    else:
        asyncio.create_task(_pump_stdin(q))

    last_cell: Optional[Tuple[int, int]] = None
    last_yaw: Optional[float] = None

    try:
        while True:
            line = await q.get()
            if line == "" and args.stdin:
                break
            if not line or _BOOT.match(line):
                continue
            m = _LINE.match(line.strip())
            if not m:
                continue
            fx, fy, ang, map_name = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
            cell = quantize(fx, fy, bounds)
            yb = yaw_bucket(ang, args.yaw_step)
            if args.trace_inputs:
                print(
                    f"[doom>>] map={map_name} x={fx:.1f} y={fy:.1f} ang={ang:.1f} "
                    f"-> cell=({cell[0]},{cell[1]}) yaw_q={yb:.0f}",
                    flush=True,
                )
            moved = last_cell != cell
            turned = last_yaw is None or abs(last_yaw - yb) >= args.yaw_step * 0.5
            if moved:
                preserve = args.preserve_facing if role == Role.FPS else False
                if args.trace_inputs:
                    print(f"[me->] MOVE_TO target={list(cell)} preserve_facing={preserve}", flush=True)
                await cli.move_to(cell[0], cell[1], preserve_facing=preserve)
                last_cell = cell
            if turned and role == Role.FPS:
                if args.trace_inputs:
                    print(f"[me->] SET_YAW yaw_deg={yb % 360.0:.1f}", flush=True)
                await cli.send(
                    {
                        "type": "action",
                        "action_type": "SET_YAW",
                        "payload": {"yaw_deg": yb % 360.0},
                    }
                )
                last_yaw = yb
            if args.send_cooldown > 0:
                await asyncio.sleep(args.send_cooldown)
    finally:
        drain.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await drain
        await cli.close()


def main() -> None:
    p = argparse.ArgumentParser(description="GZDoom log/stdout -> MIDDLE-EARTH FPS bridge")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--client-id", required=True)
    p.add_argument("--team", choices=["alpha", "beta"], required=True)
    p.add_argument("--role", choices=["FPS", "RTS"], default="FPS")
    p.add_argument("--log-file", help="Path to GZDoom +logfile")
    p.add_argument("--stdin", action="store_true", help="Read ME_BRIDGE lines from stdin")
    p.add_argument("--min-x", type=float, default=0.0)
    p.add_argument("--max-x", type=float, default=4096.0)
    p.add_argument("--min-y", type=float, default=0.0)
    p.add_argument("--max-y", type=float, default=4096.0)
    p.add_argument("--yaw-step", type=float, default=15.0, help="Quantize yaw sends to reduce traffic")
    p.add_argument("--send-cooldown", type=float, default=0.0, help="Sleep after each handled telemetry line")
    p.add_argument("--preserve-facing", action="store_true", help="FPS MOVE_TO preserve_facing=true")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument(
        "--trace-inputs",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Print GZDoom telemetry -> ME actions and compact state lines (use --no-trace-inputs to quiet)",
    )
    args = p.parse_args()
    if bool(args.log_file) == bool(args.stdin):
        p.error("Specify exactly one of: --log-file PATH or --stdin")
    asyncio.run(_run_async(args))


if __name__ == "__main__":
    main()
