#!/usr/bin/env python3
"""Smoke test: LocalGameServer + RTS + FPS (alpha), one MOVE_TO, assert shared session."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.simulation import Role
from middleware_py.transport_tcp import LocalGameClient, LocalGameServer


async def _drain_state(cli: LocalGameClient, label: str) -> dict:
    msg = await cli.recv()
    if msg.get("type") != "state":
        raise SystemExit(f"{label}: expected state, got {msg}")
    return msg


async def main() -> None:
    game = LocalGameServer()
    await game.start(host="127.0.0.1", port=0)
    await game.stop_background_tasks()
    assert game.server is not None
    socks = game.server.sockets
    assert socks
    port = int(socks[0].getsockname()[1])

    rts = LocalGameClient("smoke-rts", Role.RTS, "alpha", host="127.0.0.1", port=port)
    fps = LocalGameClient("smoke-fps", Role.FPS, "alpha", host="127.0.0.1", port=port)

    try:
        await rts.connect()
        st0 = await _drain_state(rts, "rts after join")
        sid = st0.get("session_id")
        if not sid:
            raise SystemExit("missing session_id on state")

        await fps.connect()
        await _drain_state(rts, "rts after fps join")
        st_fps = await _drain_state(fps, "fps after join")

        if st_fps.get("session_id") != sid:
            raise SystemExit("session_id mismatch")

        roster = st_fps.get("roster") or []
        if len(roster) != 2:
            raise SystemExit(f"expected roster size 2, got {roster}")

        # Avoid MAP_WALLS (includes 10,10) and occupied cells — use open map cell.
        dest = (3, 15)
        await fps.move_to(dest[0], dest[1])
        st_rts = await _drain_state(rts, "rts after fps move")
        st_fps2 = await _drain_state(fps, "fps after fps move")

        ent = next((e for e in st_fps2.get("snapshot", {}).get("entities", []) if e.get("id") == fps.entity_id), None)
        if not ent:
            raise SystemExit("fps entity missing from snapshot")
        if tuple(ent.get("pos", ())) != dest:
            raise SystemExit(f"expected fps at {dest}, got {ent.get('pos')} last={st_fps2.get('snapshot', {}).get('last_event')}")

        print("SMOKE OK: session_id=", sid, "roster=", len(roster), "fps_pos=", ent.get("pos"))
        print("         last_event=", st_fps2.get("snapshot", {}).get("last_event"))
    finally:
        await rts.close()
        await fps.close()
        await game.stop_background_tasks()
        if game.server is not None:
            game.server.close()
            await game.server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
