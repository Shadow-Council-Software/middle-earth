#!/usr/bin/env python3
"""
Minimal interactive RTS client for MIDDLE-EARTH (no game engine required).

Use this to command the RTS slot while testing a real FPS client (e.g. GZDoom bridge).

Commands (stdin):
  move <x> <y>     -> MOVE_TO
  ping <x> <y>     -> PING_MAP
  hold | release   -> HOLD_POSITION / RELEASE_HOLD
  quit

Example:
  PYTHONPATH=src python3 integrations/bridge/me_rts_repl.py --client-id repl-rts --team beta
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.transport_tcp import LocalGameClient
from middleware_py.simulation import Role


async def _drain(cli: LocalGameClient, verbose: bool) -> None:
    while True:
        msg = await cli.recv()
        if msg.get("type") == "state":
            if verbose:
                snap = msg.get("snapshot") or {}
                print(f"[me] tick={snap.get('tick')} last={snap.get('last_event')}", flush=True)
        else:
            print(f"[me] {msg}", flush=True)


async def _main(args: argparse.Namespace) -> None:
    cli = LocalGameClient(
        client_id=args.client_id,
        role=Role.RTS,
        team=args.team.lower(),
        host=args.host,
        port=args.port,
    )
    await cli.connect()
    print(f"[me] joined session_id={cli.session_id} entity={cli.entity_id}", flush=True)
    t = asyncio.create_task(_drain(cli, args.verbose))
    loop = asyncio.get_event_loop()
    try:
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                break
            parts = line.strip().split()
            if not parts:
                continue
            cmd = parts[0].lower()
            if cmd == "quit":
                break
            if cmd == "move" and len(parts) >= 3:
                await cli.move_to(int(parts[1]), int(parts[2]), preserve_facing=False)
            elif cmd == "ping" and len(parts) >= 3:
                await cli.send(
                    {
                        "type": "action",
                        "action_type": "PING_MAP",
                        "payload": {"point": [int(parts[1]), int(parts[2])]},
                    }
                )
            elif cmd == "hold":
                await cli.send({"type": "action", "action_type": "HOLD_POSITION", "payload": {}})
            elif cmd == "release":
                await cli.send({"type": "action", "action_type": "RELEASE_HOLD", "payload": {}})
            else:
                print("unknown command", flush=True)
    finally:
        t.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await t
        await cli.close()


def main() -> None:
    p = argparse.ArgumentParser(description="MIDDLE-EARTH RTS stdin REPL")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--client-id", required=True)
    p.add_argument("--team", choices=["alpha", "beta"], required=True)
    p.add_argument("-v", "--verbose", action="store_true", help="Print every state line (noisy at SIM_TICK_HZ)")
    args = p.parse_args()
    asyncio.run(_main(args))


if __name__ == "__main__":
    main()
