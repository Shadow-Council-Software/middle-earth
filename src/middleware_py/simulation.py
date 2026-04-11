from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple

# Grid matches manual test harness / default map (see manual_test_ui_py).
GRID_W = 20
GRID_H = 20
MAP_WALLS: Set[Tuple[int, int]] = {
    (9, 8),
    (10, 8),
    (11, 8),
    (9, 9),
    (10, 9),
    (11, 9),
    (9, 10),
    (10, 10),
    (11, 10),
}

# --- ATTACK_ENTITY damage propagation (do not couple primary vs splash) ---
# Primary hit: only `friendly_fire`, `damage`, and target identity apply. If the
# primary is rejected, the whole action aborts — splash must not run as a side
# effect of a blocked directed hit (avoids overlapping “blocked shot” vs “AoE
# still detonated” states).
# Splash: uses only splash_* fields plus `splash_hits_allies`. It must never
# consult `friendly_fire`; ally filtering for AoE is explicit via
# `splash_hits_allies`, not inferred from the primary payload.


class Role(str, Enum):
    RTS = "RTS"
    FPS = "FPS"


class ActionType(str, Enum):
    MOVE_TO = "MOVE_TO"
    ATTACK_ENTITY = "ATTACK_ENTITY"
    SET_FACING = "SET_FACING"
    SET_YAW = "SET_YAW"
    HOLD_POSITION = "HOLD_POSITION"
    RELEASE_HOLD = "RELEASE_HOLD"
    PING_MAP = "PING_MAP"


@dataclass
class Action:
    tick: int
    player_id: str
    role: Role
    entity_id: str
    action_type: ActionType
    payload: Dict[str, object] = field(default_factory=dict)


@dataclass
class Entity:
    entity_id: str
    owner_player_id: str
    role: Role
    position: Tuple[int, int]
    facing: Tuple[int, int] = (0, -1)
    yaw_deg: float = -90.0
    hp: int = 100
    hold: bool = False
    # Faction for friendly-fire rules (e.g. alpha, beta). Empty = skip same-team checks.
    team: str = ""
    # RTS: cardinal path to this cell; advanced each sim tick. FPS uses instant MOVE_TO only.
    move_goal: Optional[Tuple[int, int]] = None


class AuthoritativeServer:
    # How many grid cells an RTS unit steps per tick while pursuing move_goal.
    RTS_TILES_PER_TICK = 1
    # Cap pings included in snapshot() to bound wire size in long sessions.
    SNAPSHOT_PING_TAIL = 32

    def __init__(self) -> None:
        self.tick = 0
        self.entities: Dict[str, Entity] = {}
        self.events: List[str] = []
        self.pings: List[Tuple[Role, Tuple[int, int], int]] = []

    def add_entity(self, entity: Entity) -> None:
        entity.yaw_deg = self._yaw_from_facing(entity.facing)
        self.entities[entity.entity_id] = entity

    @staticmethod
    def _yaw_from_facing(facing: Tuple[int, int]) -> float:
        fx, fy = facing
        if (fx, fy) == (1, 0):
            return 0.0
        if (fx, fy) == (0, 1):
            return 90.0
        if (fx, fy) == (-1, 0):
            return 180.0
        return 270.0

    @staticmethod
    def _cardinal_from_yaw(yaw_deg: float) -> Tuple[int, int]:
        yaw = yaw_deg % 360.0
        if yaw < 45 or yaw >= 315:
            return (1, 0)
        if yaw < 135:
            return (0, 1)
        if yaw < 225:
            return (-1, 0)
        return (0, -1)

    def position_occupied(self, position: Tuple[int, int], ignore_entity_id: str | None = None) -> bool:
        for ent in self.entities.values():
            if ignore_entity_id is not None and ent.entity_id == ignore_entity_id:
                continue
            if ent.position == position:
                return True
        return False

    def _in_bounds(self, pos: Tuple[int, int]) -> bool:
        x, y = pos
        return 0 <= x < GRID_W and 0 <= y < GRID_H

    def _cell_blocked(self, pos: Tuple[int, int], *, ignore_entity_id: str | None) -> bool:
        if not self._in_bounds(pos):
            return True
        if pos in MAP_WALLS:
            return True
        return self.position_occupied(pos, ignore_entity_id=ignore_entity_id)

    @staticmethod
    def _step_toward(from_pos: Tuple[int, int], goal: Tuple[int, int]) -> Tuple[int, int]:
        """One cardinal step reducing Manhattan distance toward goal."""
        px, py = from_pos
        gx, gy = goal
        dx, dy = gx - px, gy - py
        if dx == 0 and dy == 0:
            return from_pos
        if abs(dx) >= abs(dy):
            return (px + (1 if dx > 0 else -1), py)
        return (px, py + (1 if dy > 0 else -1))

    def _apply_facing_toward_delta(self, entity: Entity, step_dx: int, step_dy: int) -> None:
        if step_dx == 0 and step_dy == 0:
            return
        if abs(step_dx) >= abs(step_dy):
            entity.facing = (1 if step_dx > 0 else -1, 0)
        else:
            entity.facing = (0, 1 if step_dy > 0 else -1)
        entity.yaw_deg = self._yaw_from_facing(entity.facing)

    def _advance_rts_paths(self) -> None:
        for entity in list(self.entities.values()):
            if entity.role != Role.RTS or entity.move_goal is None:
                continue
            if entity.hold:
                entity.move_goal = None
                continue
            gx, gy = entity.move_goal
            px, py = entity.position
            if (px, py) == (gx, gy):
                entity.move_goal = None
                continue
            steps_budget = max(1, int(self.RTS_TILES_PER_TICK))
            for _ in range(steps_budget):
                px, py = entity.position
                if (px, py) == (gx, gy):
                    entity.move_goal = None
                    break
                nxt = self._step_toward((px, py), (gx, gy))
                if nxt == (px, py):
                    entity.move_goal = None
                    break
                if self._cell_blocked(nxt, ignore_entity_id=entity.entity_id):
                    self.events.append(
                        f"T{self.tick}: move_blocked {entity.entity_id} wanted {nxt} (goal {entity.move_goal})"
                    )
                    entity.move_goal = None
                    break
                sx, sy = nxt[0] - px, nxt[1] - py
                self._apply_facing_toward_delta(entity, sx, sy)
                entity.position = nxt
                self.events.append(f"T{self.tick}: move_step {entity.entity_id} -> {entity.position}")
                if entity.position == (gx, gy):
                    entity.move_goal = None
                    break

    @staticmethod
    def _coerce_nonneg_int(value: object, default: int) -> int:
        try:
            v = int(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return default
        return max(0, v)

    @staticmethod
    def _is_same_team(attacker: Entity, target: Entity) -> bool:
        return bool(attacker.team and target.team and attacker.team == target.team)

    def _attack_apply_primary(
        self,
        action: Action,
        attacker: Entity,
        target: Entity,
        *,
        damage: int,
        friendly_fire: bool,
    ) -> bool:
        """Directed hit only. Returns False if blocked (no HP change). Never reads splash_* keys."""
        if self._is_same_team(attacker, target) and not friendly_fire:
            self.events.append(
                f"T{self.tick}: reject {action.player_id} FRIENDLY_FIRE_BLOCKED "
                f"{attacker.entity_id}->{target.entity_id}"
            )
            return False
        target.hp = max(0, target.hp - damage)
        self.events.append(
            f"T{self.tick}: attack {attacker.entity_id} -> {target.entity_id} "
            f"dmg={damage} hp={target.hp} ff={friendly_fire}"
        )
        return True

    def _attack_apply_splash(
        self,
        action: Action,
        attacker: Entity,
        epicenter: Tuple[int, int],
        *,
        radius: int,
        damage: int,
        exclude_ids: Set[str],
        splash_hits_allies: bool,
    ) -> None:
        """Collateral Manhattan AoE from epicenter cell. Does not read friendly_fire or primary damage."""
        tx, ty = epicenter
        for other in self.entities.values():
            if other.entity_id in exclude_ids:
                continue
            if not splash_hits_allies and self._is_same_team(attacker, other):
                continue
            ox, oy = other.position
            dist = abs(ox - tx) + abs(oy - ty)
            if dist <= radius:
                other.hp = max(0, other.hp - damage)
                self.events.append(
                    f"T{self.tick}: splash {attacker.entity_id} ~> {other.entity_id} "
                    f"dist={dist} dmg={damage} hp={other.hp} allies={splash_hits_allies}"
                )

    def apply_action(self, action: Action) -> None:
        entity = self.entities.get(action.entity_id)
        if entity is None:
            self.events.append(f"T{self.tick}: reject {action.player_id} unknown entity")
            return
        if entity.owner_player_id != action.player_id:
            self.events.append(f"T{self.tick}: reject {action.player_id} NOT_OWNER {entity.entity_id}")
            return

        if action.action_type == ActionType.MOVE_TO:
            if entity.hold:
                self.events.append(f"T{self.tick}: reject {action.player_id} HOLD_LOCK {entity.entity_id}")
                return
            target = action.payload.get("target")
            if not isinstance(target, tuple) or len(target) != 2:
                self.events.append(f"T{self.tick}: reject {action.player_id} INVALID_MOVE_PAYLOAD")
                return
            target_pos = (int(target[0]), int(target[1]))
            if not self._in_bounds(target_pos):
                self.events.append(f"T{self.tick}: reject {action.player_id} OUT_OF_BOUNDS {target_pos}")
                return
            if target_pos in MAP_WALLS:
                self.events.append(f"T{self.tick}: reject {action.player_id} BLOCKED_CELL {target_pos}")
                return
            if self.position_occupied(target_pos, ignore_entity_id=entity.entity_id):
                self.events.append(f"T{self.tick}: reject {action.player_id} OCCUPIED_POSITION {target_pos}")
                return
            preserve_facing = bool(action.payload.get("preserve_facing", False))

            if entity.role == Role.RTS:
                entity.move_goal = target_pos
                dx = target_pos[0] - entity.position[0]
                dy = target_pos[1] - entity.position[1]
                if (dx != 0 or dy != 0) and not preserve_facing:
                    if abs(dx) >= abs(dy):
                        self._apply_facing_toward_delta(entity, 1 if dx > 0 else -1, 0)
                    else:
                        self._apply_facing_toward_delta(entity, 0, 1 if dy > 0 else -1)
                self.events.append(f"T{self.tick}: move_order {entity.entity_id} goal {target_pos}")
                return

            entity.move_goal = None
            dx = target_pos[0] - entity.position[0]
            dy = target_pos[1] - entity.position[1]
            if (dx != 0 or dy != 0) and not preserve_facing:
                if abs(dx) >= abs(dy):
                    entity.facing = (1 if dx > 0 else -1, 0)
                else:
                    entity.facing = (0, 1 if dy > 0 else -1)
                entity.yaw_deg = self._yaw_from_facing(entity.facing)
            entity.position = target_pos
            self.events.append(f"T{self.tick}: move {entity.entity_id} -> {entity.position}")
            return

        if action.action_type == ActionType.SET_FACING:
            facing = action.payload.get("facing")
            if not isinstance(facing, tuple) or len(facing) != 2:
                self.events.append(f"T{self.tick}: reject {action.player_id} INVALID_FACING_PAYLOAD")
                return
            fx, fy = int(facing[0]), int(facing[1])
            valid = {(1, 0), (-1, 0), (0, 1), (0, -1)}
            if (fx, fy) not in valid:
                self.events.append(f"T{self.tick}: reject {action.player_id} INVALID_FACING_VALUE {(fx, fy)}")
                return
            entity.facing = (fx, fy)
            entity.yaw_deg = self._yaw_from_facing(entity.facing)
            self.events.append(f"T{self.tick}: face {entity.entity_id} -> {entity.facing}")
            return

        if action.action_type == ActionType.SET_YAW:
            yaw = action.payload.get("yaw_deg")
            try:
                yaw_val = float(yaw)
            except (TypeError, ValueError):
                self.events.append(f"T{self.tick}: reject {action.player_id} INVALID_YAW_PAYLOAD")
                return
            yaw_norm = yaw_val % 360.0
            entity.yaw_deg = yaw_norm
            entity.facing = self._cardinal_from_yaw(yaw_norm)
            self.events.append(f"T{self.tick}: yaw {entity.entity_id} -> {yaw_norm:.1f}")
            return

        if action.action_type == ActionType.ATTACK_ENTITY:
            target_id = action.payload.get("target_id")
            target = self.entities.get(str(target_id))
            if target is None:
                self.events.append(f"T{self.tick}: reject {action.player_id} UNKNOWN_TARGET")
                return
            friendly_fire = bool(action.payload.get("friendly_fire", False))
            damage = self._coerce_nonneg_int(action.payload.get("damage", 10), 10)
            splash_radius = self._coerce_nonneg_int(action.payload.get("splash_radius", 0), 0)
            splash_damage = self._coerce_nonneg_int(action.payload.get("splash_damage", 0), 0)
            # Independent of friendly_fire: explicit splash ally policy (default: splash can hurt allies).
            splash_hits_allies = bool(action.payload.get("splash_hits_allies", True))

            primary_ok = self._attack_apply_primary(
                action, entity, target, damage=damage, friendly_fire=friendly_fire
            )
            if not primary_ok:
                # Do not apply splash when the directed attack was blocked — keeps states from overlapping.
                return

            if splash_radius > 0 and splash_damage > 0:
                self._attack_apply_splash(
                    action,
                    entity,
                    target.position,
                    radius=splash_radius,
                    damage=splash_damage,
                    exclude_ids={entity.entity_id, target.entity_id},
                    splash_hits_allies=splash_hits_allies,
                )
            return

        if action.action_type == ActionType.HOLD_POSITION:
            entity.hold = True
            entity.move_goal = None
            self.events.append(f"T{self.tick}: hold {entity.entity_id}")
            return

        if action.action_type == ActionType.RELEASE_HOLD:
            entity.hold = False
            self.events.append(f"T{self.tick}: release_hold {entity.entity_id}")
            return

        if action.action_type == ActionType.PING_MAP:
            point = action.payload.get("point")
            if not isinstance(point, tuple) or len(point) != 2:
                self.events.append(f"T{self.tick}: reject {action.player_id} INVALID_PING_PAYLOAD")
                return
            clean_point = (int(point[0]), int(point[1]))
            self.pings.append((action.role, clean_point, self.tick))
            self.events.append(f"T{self.tick}: ping {action.role} {clean_point}")
            return

        self.events.append(f"T{self.tick}: reject {action.player_id} UNKNOWN_ACTION")

    def snapshot(self) -> Dict[str, object]:
        ordered = sorted(self.entities.values(), key=lambda e: e.entity_id)
        tail = self.pings[-self.SNAPSHOT_PING_TAIL :]
        return {
            "tick": self.tick,
            "entities": [
                {
                    "id": e.entity_id,
                    "owner": e.owner_player_id,
                    "role": e.role.value,
                    "team": e.team,
                    "pos": e.position,
                    "facing": e.facing,
                    "yaw_deg": e.yaw_deg,
                    "hp": e.hp,
                    "hold": e.hold,
                }
                for e in ordered
            ],
            "pings": [{"role": r.value, "point": [p[0], p[1]], "tick": t} for r, p, t in tail],
            "last_event": self.events[-1] if self.events else None,
        }

    def step(self, actions: List[Action]) -> Dict[str, object]:
        self.tick += 1
        for action in actions:
            if action.tick == self.tick:
                self.apply_action(action)
        self._advance_rts_paths()
        return self.snapshot()


def advance_tick(server: AuthoritativeServer, actions: List[Action]) -> Dict[str, object]:
    next_tick = server.tick + 1
    stamped = [
        Action(next_tick, a.player_id, a.role, a.entity_id, a.action_type, dict(a.payload))
        for a in actions
    ]
    return server.step(stamped)


def make_actions() -> List[Action]:
    return [
        Action(1, "rts-p1", Role.RTS, "rts-u1", ActionType.MOVE_TO, {"target": (5, 5)}),
        Action(1, "fps-p1", Role.FPS, "fps-u1", ActionType.MOVE_TO, {"target": (4, 4)}),
        Action(2, "rts-p2", Role.RTS, "rts-u2", ActionType.PING_MAP, {"point": (8, 3)}),
        Action(2, "fps-p2", Role.FPS, "fps-u2", ActionType.ATTACK_ENTITY, {"target_id": "rts-u1"}),
        Action(3, "rts-p1", Role.RTS, "rts-u1", ActionType.HOLD_POSITION, {}),
        Action(3, "rts-p1", Role.RTS, "rts-u1", ActionType.MOVE_TO, {"target": (9, 9)}),
        Action(4, "fps-p1", Role.FPS, "fps-u1", ActionType.ATTACK_ENTITY, {"target_id": "rts-u2"}),
        Action(4, "rts-p2", Role.RTS, "rts-u2", ActionType.MOVE_TO, {"target": (6, 6)}),
    ]


def seed_server() -> AuthoritativeServer:
    server = AuthoritativeServer()
    server.add_entity(Entity("rts-u1", "rts-p1", Role.RTS, (1, 1), team="a"))
    server.add_entity(Entity("rts-u2", "rts-p2", Role.RTS, (2, 1), team="b"))
    server.add_entity(Entity("fps-u1", "fps-p1", Role.FPS, (1, 8), team="a"))
    server.add_entity(Entity("fps-u2", "fps-p2", Role.FPS, (2, 8), team="b"))
    return server


def print_projection(snapshot: Dict[str, object], role: Role) -> None:
    entities = [e for e in snapshot["entities"] if e["role"] in (role.value, Role.RTS.value, Role.FPS.value)]
    print(f"{role.value} view tick={snapshot['tick']} entities={entities} event={snapshot['last_event']}")


def run_demo(max_ticks: int = 5) -> None:
    server = seed_server()
    actions = make_actions()
    print("Starting minimal 2v2 RTS/FPS integration runtime")
    for _ in range(max_ticks):
        snapshot = server.step(actions)
        print_projection(snapshot, Role.RTS)
        print_projection(snapshot, Role.FPS)
    print("\nEvent log:")
    for event in server.events:
        print(f"- {event}")

