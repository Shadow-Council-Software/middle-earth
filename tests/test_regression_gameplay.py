from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.simulation import Action, ActionType, AuthoritativeServer, Entity, Role, advance_tick


def make_server() -> AuthoritativeServer:
    s = AuthoritativeServer()
    # Cross-team layout so default direct attacks (friendly_fire=False) stay valid.
    s.add_entity(Entity("rts-1", "rts-p1", Role.RTS, (1, 1), team="red"))
    s.add_entity(Entity("rts-2", "rts-p2", Role.RTS, (3, 1), team="blue"))
    s.add_entity(Entity("fps-1", "fps-p1", Role.FPS, (1, 8), team="blue"))
    s.add_entity(Entity("fps-2", "fps-p2", Role.FPS, (3, 8), team="red"))
    return s


class GameplayRegressionTests(unittest.TestCase):
    def test_owner_move_succeeds(self) -> None:
        s = make_server()
        snap = advance_tick(
            s,
            [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (2, 1)})],
        )
        e = next(x for x in snap["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (2, 1))
        self.assertIn("move_step", str(snap["last_event"]))

    def test_rts_move_is_gradual_across_ticks(self) -> None:
        s = make_server()
        # Vertical path: avoid (3,1) where rts-2 stands.
        advance_tick(
            s,
            [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (1, 4)})],
        )
        e = next(x for x in s.snapshot()["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (1, 2))
        advance_tick(s, [])
        e = next(x for x in s.snapshot()["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (1, 3))
        advance_tick(s, [])
        e = next(x for x in s.snapshot()["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (1, 4))

    def test_move_to_wall_rejected(self) -> None:
        s = make_server()
        snap = advance_tick(
            s,
            [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (10, 9)})],
        )
        e = next(x for x in snap["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (1, 1))
        self.assertIn("BLOCKED_CELL", str(snap["last_event"]))

    def test_non_owner_rejected(self) -> None:
        s = make_server()
        snap = advance_tick(
            s,
            [Action(0, "fps-p1", Role.FPS, "rts-1", ActionType.MOVE_TO, {"target": (2, 1)})],
        )
        e = next(x for x in snap["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (1, 1))
        self.assertIn("NOT_OWNER", str(s.events[-1]))

    def test_occupied_tile_rejected(self) -> None:
        s = make_server()
        advance_tick(
            s,
            [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (3, 1)})],
        )
        self.assertIn("OCCUPIED_POSITION", s.events[-1])

    def test_hold_release_flow(self) -> None:
        s = make_server()
        advance_tick(s, [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.HOLD_POSITION, {})])
        advance_tick(s, [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (2, 1)})])
        self.assertIn("HOLD_LOCK", s.events[-1])
        advance_tick(s, [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.RELEASE_HOLD, {})])
        snap = advance_tick(s, [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.MOVE_TO, {"target": (2, 1)})])
        e = next(x for x in snap["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["pos"], (2, 1))

    def test_attack_bounds_hp(self) -> None:
        s = make_server()
        for _ in range(15):
            advance_tick(
                s,
                [Action(0, "fps-p1", Role.FPS, "fps-1", ActionType.ATTACK_ENTITY, {"target_id": "rts-1"})],
            )
        e = next(x for x in s.snapshot()["entities"] if x["id"] == "rts-1")
        self.assertEqual(e["hp"], 0)

    def test_facing_yaw_coherence(self) -> None:
        s = make_server()
        advance_tick(s, [Action(0, "fps-p1", Role.FPS, "fps-1", ActionType.SET_FACING, {"facing": (1, 0)})])
        e1 = next(x for x in s.snapshot()["entities"] if x["id"] == "fps-1")
        self.assertEqual(e1["yaw_deg"], 0.0)
        advance_tick(s, [Action(0, "fps-p1", Role.FPS, "fps-1", ActionType.SET_YAW, {"yaw_deg": 180.0})])
        e2 = next(x for x in s.snapshot()["entities"] if x["id"] == "fps-1")
        self.assertEqual(e2["facing"], (-1, 0))

    def test_ping_telemetry(self) -> None:
        s = make_server()
        advance_tick(s, [Action(0, "rts-p1", Role.RTS, "rts-1", ActionType.PING_MAP, {"point": (7, 7)})])
        self.assertEqual(len(s.pings), 1)
        role, point, tick = s.pings[0]
        self.assertEqual(role, Role.RTS)
        self.assertEqual(point, (7, 7))
        self.assertEqual(tick, 1)
        snap = s.snapshot()
        self.assertIn("pings", snap)
        self.assertEqual(len(snap["pings"]), 1)
        self.assertEqual(snap["pings"][0]["role"], "RTS")
        self.assertEqual(snap["pings"][0]["point"], [7, 7])
        self.assertEqual(snap["pings"][0]["tick"], 1)

    def test_friendly_fire_blocks_direct_by_default(self) -> None:
        s = AuthoritativeServer()
        s.add_entity(Entity("ally-a", "p1", Role.FPS, (5, 5), team="gold"))
        s.add_entity(Entity("ally-b", "p1", Role.RTS, (6, 5), team="gold"))
        advance_tick(s, [Action(0, "p1", Role.FPS, "ally-a", ActionType.ATTACK_ENTITY, {"target_id": "ally-b"})])
        victim = next(x for x in s.snapshot()["entities"] if x["id"] == "ally-b")
        self.assertEqual(victim["hp"], 100)
        self.assertIn("FRIENDLY_FIRE_BLOCKED", s.events[-1])

    def test_friendly_fire_allowed_when_flag_set(self) -> None:
        s = AuthoritativeServer()
        s.add_entity(Entity("ally-a", "p1", Role.FPS, (5, 5), team="gold"))
        s.add_entity(Entity("ally-b", "p1", Role.RTS, (6, 5), team="gold"))
        advance_tick(
            s,
            [
                Action(
                    0,
                    "p1",
                    Role.FPS,
                    "ally-a",
                    ActionType.ATTACK_ENTITY,
                    {"target_id": "ally-b", "friendly_fire": True},
                )
            ],
        )
        victim = next(x for x in s.snapshot()["entities"] if x["id"] == "ally-b")
        self.assertEqual(victim["hp"], 90)

    def test_splash_can_damage_allies_without_friendly_fire_flag(self) -> None:
        s = AuthoritativeServer()
        s.add_entity(Entity("atk", "p1", Role.FPS, (10, 10), team="gold"))
        s.add_entity(Entity("foe", "p2", Role.RTS, (10, 11), team="rust"))
        s.add_entity(Entity("buddy", "p1", Role.RTS, (10, 12), team="gold"))
        advance_tick(
            s,
            [
                Action(
                    0,
                    "p1",
                    Role.FPS,
                    "atk",
                    ActionType.ATTACK_ENTITY,
                    {
                        "target_id": "foe",
                        "splash_radius": 2,
                        "splash_damage": 7,
                    },
                )
            ],
        )
        snap = {e["id"]: e for e in s.snapshot()["entities"]}
        self.assertEqual(snap["foe"]["hp"], 90)  # direct damage 10
        self.assertEqual(snap["buddy"]["hp"], 93)  # splash 7, ally — not gated by friendly_fire

    def test_splash_not_applied_when_primary_blocked(self) -> None:
        s = AuthoritativeServer()
        s.add_entity(Entity("ally-a", "p1", Role.FPS, (5, 5), team="gold"))
        s.add_entity(Entity("ally-b", "p1", Role.RTS, (6, 5), team="gold"))
        s.add_entity(Entity("bystander", "p2", Role.RTS, (7, 5), team="rust"))
        advance_tick(
            s,
            [
                Action(
                    0,
                    "p1",
                    Role.FPS,
                    "ally-a",
                    ActionType.ATTACK_ENTITY,
                    {
                        "target_id": "ally-b",
                        "splash_radius": 3,
                        "splash_damage": 20,
                    },
                )
            ],
        )
        snap = {e["id"]: e for e in s.snapshot()["entities"]}
        self.assertEqual(snap["ally-b"]["hp"], 100)
        self.assertEqual(snap["bystander"]["hp"], 100)
        self.assertTrue(any("FRIENDLY_FIRE_BLOCKED" in ev for ev in s.events))

    def test_splash_hits_allies_false_skips_same_team(self) -> None:
        s = AuthoritativeServer()
        s.add_entity(Entity("atk", "p1", Role.FPS, (10, 10), team="gold"))
        s.add_entity(Entity("foe", "p2", Role.RTS, (10, 11), team="rust"))
        s.add_entity(Entity("buddy", "p1", Role.RTS, (10, 12), team="gold"))
        advance_tick(
            s,
            [
                Action(
                    0,
                    "p1",
                    Role.FPS,
                    "atk",
                    ActionType.ATTACK_ENTITY,
                    {
                        "target_id": "foe",
                        "splash_radius": 2,
                        "splash_damage": 7,
                        "splash_hits_allies": False,
                    },
                )
            ],
        )
        snap = {e["id"]: e for e in s.snapshot()["entities"]}
        self.assertEqual(snap["foe"]["hp"], 90)
        self.assertEqual(snap["buddy"]["hp"], 100)


if __name__ == "__main__":
    unittest.main()
