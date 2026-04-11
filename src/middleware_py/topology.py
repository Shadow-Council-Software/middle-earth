from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from middleware_py.simulation import AuthoritativeServer, Role


@dataclass
class ClientSession:
    client_id: str
    role: Role
    team: str
    entity_id: str


class TeamTopology:
    def __init__(self) -> None:
        self.rts_team_owner: Dict[str, str] = {}
        self.fps_team_members: Dict[str, set[str]] = {}
        self.fps_slots: Dict[str, list[str]] = {
            "alpha": ["fps-alpha-1", "fps-alpha-2"],
            "beta": ["fps-beta-1", "fps-beta-2"],
        }

    def assign_entity(
        self, game: AuthoritativeServer, client_id: str, role: Role, team: str
    ) -> Tuple[bool, str]:
        if role == Role.RTS:
            if team in self.rts_team_owner and self.rts_team_owner[team] != client_id:
                return False, "team already has RTS commander"
            entity_id = f"rts-{team}"
            ent = game.entities.get(entity_id)
            if ent is None:
                return False, "unknown RTS team"
            self.rts_team_owner[team] = client_id
            ent.owner_player_id = client_id
            return True, entity_id

        slots = self.fps_slots.get(team)
        if slots is None:
            return False, "unknown FPS team"
        members = self.fps_team_members.setdefault(team, set())
        for eid in slots:
            ent = game.entities[eid]
            if ent.owner_player_id.endswith("-owner"):
                ent.owner_player_id = client_id
                members.add(client_id)
                return True, eid
            if ent.owner_player_id == client_id:
                return True, eid
        return False, "no free FPS slot in team"

    def release(self, game: AuthoritativeServer, session: Optional[ClientSession]) -> None:
        if session is None:
            return
        if session.role == Role.RTS:
            self.rts_team_owner.pop(session.team, None)
            ent = game.entities.get(session.entity_id)
            if ent is not None:
                ent.owner_player_id = f"{session.entity_id}-owner"
            return
        members = self.fps_team_members.get(session.team)
        if members is not None:
            members.discard(session.client_id)
        ent = game.entities.get(session.entity_id)
        if ent is not None:
            ent.owner_player_id = f"{session.entity_id}-owner"

