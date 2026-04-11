from __future__ import annotations

import itertools
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.simulation import AuthoritativeServer, Entity, Role


BASE_ENTITIES = [
    ("rts-1", "rts-p1", Role.RTS, (1, 1)),
    ("rts-2", "rts-p2", Role.RTS, (3, 1)),
    ("fps-1", "fps-p1", Role.FPS, (1, 8)),
    ("fps-2", "fps-p2", Role.FPS, (3, 8)),
]

HOLD_VALUES = [False, True]
HP_VALUES = [100, 50]
FACING_VALUES = [(0, -1), (1, 0), (0, 1), (-1, 0)]


def options_for(base: tuple[str, str, Role, tuple[int, int]]) -> list[Entity]:
    entity_id, owner, role, pos = base
    out: list[Entity] = []
    for hold, hp, facing in itertools.product(HOLD_VALUES, HP_VALUES, FACING_VALUES):
        out.append(
            Entity(
                entity_id=entity_id,
                owner_player_id=owner,
                role=role,
                position=pos,
                facing=facing,
                hp=hp,
                hold=hold,
            )
        )
    return out


class PermutationMatrixTests(unittest.TestCase):
    def test_cartesian_permutation_matrix(self) -> None:
        entity_options = [options_for(base) for base in BASE_ENTITIES]
        permutations = itertools.product(*entity_options)

        expected = (len(HOLD_VALUES) * len(HP_VALUES) * len(FACING_VALUES)) ** len(BASE_ENTITIES)
        count = 0
        role_counts = {Role.RTS: 0, Role.FPS: 0}

        for combo in permutations:
            server = AuthoritativeServer()
            for ent in combo:
                server.add_entity(
                    Entity(
                        entity_id=ent.entity_id,
                        owner_player_id=ent.owner_player_id,
                        role=ent.role,
                        position=ent.position,
                        facing=ent.facing,
                        hp=ent.hp,
                        hold=ent.hold,
                    )
                )
            snap = server.snapshot()
            self.assertEqual(len(snap["entities"]), 4)
            for e in snap["entities"]:
                role = Role(e["role"])
                role_counts[role] += 1
                self.assertIn(e["hold"], [False, True])
                self.assertIn(e["hp"], HP_VALUES)
            count += 1

        self.assertEqual(count, expected)
        self.assertGreater(role_counts[Role.RTS], 0)
        self.assertGreater(role_counts[Role.FPS], 0)


if __name__ == "__main__":
    unittest.main()
