from __future__ import annotations

import asyncio
import json
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.protocol import json_dumps_line
from middleware_py.transport_tcp import LocalGameServer


class TransportHeterogeneousSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_welcome_and_state_share_session_id_and_roster(self) -> None:
        game = LocalGameServer()
        await game.start(host="127.0.0.1", port=0)
        # Avoid background sim_tick state lines racing with deterministic readline sequencing.
        await game.stop_background_tasks()
        assert game.server is not None
        socks = game.server.sockets
        assert socks is not None and len(socks) > 0
        port = int(socks[0].getsockname()[1])

        r1, w1 = await asyncio.open_connection("127.0.0.1", port)
        w1.write(
            json_dumps_line({"type": "join", "client_id": "cmd-alpha", "role": "RTS", "team": "alpha"})
        )
        await w1.drain()
        welcome1 = json.loads((await r1.readline()).decode("utf-8"))
        self.assertEqual(welcome1["type"], "welcome")
        sid = welcome1["session_id"]
        self.assertTrue(sid)
        self.assertEqual(welcome1["roster"], [{"client_id": "cmd-alpha", "role": "RTS", "team": "alpha", "entity_id": "rts-alpha"}])
        self.assertIn("teams", welcome1["topology"])
        self.assertEqual(set(welcome1["topology"]["teams"]), {"alpha", "beta"})

        state1 = json.loads((await r1.readline()).decode("utf-8"))
        self.assertEqual(state1["type"], "state")
        self.assertEqual(state1["session_id"], sid)
        self.assertEqual(len(state1["roster"]), 1)

        r2, w2 = await asyncio.open_connection("127.0.0.1", port)
        w2.write(
            json_dumps_line({"type": "join", "client_id": "soldier-alpha-1", "role": "FPS", "team": "alpha"})
        )
        await w2.drain()
        welcome2 = json.loads((await r2.readline()).decode("utf-8"))
        self.assertEqual(welcome2["session_id"], sid)
        self.assertEqual(len(welcome2["roster"]), 2)

        # Join broadcast: both sockets receive a state line.
        st_a = json.loads((await r1.readline()).decode("utf-8"))
        st_b = json.loads((await r2.readline()).decode("utf-8"))
        self.assertEqual(st_a["type"], "state")
        self.assertEqual(st_b["type"], "state")
        self.assertEqual(st_a["session_id"], sid)
        self.assertEqual(st_b["session_id"], sid)
        self.assertEqual(len(st_a["roster"]), 2)
        self.assertEqual(len(st_b["roster"]), 2)
        self.assertEqual(st_a["snapshot"], st_b["snapshot"])

        w1.close()
        w2.close()
        await asyncio.gather(
            w1.wait_closed(),
            w2.wait_closed(),
            return_exceptions=True,
        )
        await game.stop_background_tasks()
        game.server.close()
        await game.server.wait_closed()


if __name__ == "__main__":
    unittest.main()
