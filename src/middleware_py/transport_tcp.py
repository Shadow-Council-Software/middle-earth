#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import contextlib
import json
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from middleware_py.protocol import HOST, PORT, coerce_point, json_dumps_line
from middleware_py.simulation import Action, ActionType, AuthoritativeServer, Entity, Role, advance_tick
from middleware_py.topology import ClientSession as TopologySession
from middleware_py.topology import TeamTopology


@dataclass
class ClientSession:
    client_id: str
    role: Role
    team: str
    entity_id: str
    writer: asyncio.StreamWriter

    def as_topology_session(self) -> TopologySession:
        return TopologySession(
            client_id=self.client_id,
            role=self.role,
            team=self.team,
            entity_id=self.entity_id,
        )


class LocalGameServer:
    # Simulation ticks per second for RTS path following (empty-action advances).
    SIM_TICK_HZ = 20.0

    def __init__(self) -> None:
        # Stable identifier for one authoritative process lifetime (heterogeneous FPS+RTS roster).
        self.session_id = str(uuid.uuid4())
        self.game = self._seed()
        self.clients: Dict[str, ClientSession] = {}
        self.topology = TeamTopology()
        self.server: Optional[asyncio.AbstractServer] = None
        self._sim_task: Optional[asyncio.Task] = None

    @staticmethod
    def _seed() -> AuthoritativeServer:
        game = AuthoritativeServer()
        game.add_entity(Entity("rts-alpha", "rts-alpha-owner", Role.RTS, (2, 3), team="alpha"))
        game.add_entity(Entity("rts-beta", "rts-beta-owner", Role.RTS, (17, 3), team="beta"))
        game.add_entity(Entity("fps-alpha-1", "fps-alpha-1-owner", Role.FPS, (4, 15), team="alpha"))
        game.add_entity(Entity("fps-alpha-2", "fps-alpha-2-owner", Role.FPS, (6, 15), team="alpha"))
        game.add_entity(Entity("fps-beta-1", "fps-beta-1-owner", Role.FPS, (14, 15), team="beta"))
        game.add_entity(Entity("fps-beta-2", "fps-beta-2-owner", Role.FPS, (16, 15), team="beta"))
        return game

    async def start(self, host: str = HOST, port: int = PORT) -> None:
        self.server = await asyncio.start_server(self._handle_client, host=host, port=port)
        addr = ", ".join(str(s.getsockname()) for s in (self.server.sockets or []))
        print(f"LocalGameServer session_id={self.session_id} listening on {addr}")
        self._sim_task = asyncio.create_task(self._simulation_tick_loop())

    async def _simulation_tick_loop(self) -> None:
        interval = 1.0 / max(1.0, float(self.SIM_TICK_HZ))
        try:
            while True:
                await asyncio.sleep(interval)
                advance_tick(self.game, [])
                await self._broadcast_state(reason="sim_tick")
        except asyncio.CancelledError:
            return

    async def stop_background_tasks(self) -> None:
        if self._sim_task is not None:
            self._sim_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._sim_task
            self._sim_task = None

    async def run_forever(self) -> None:
        if self.server is None:
            await self.start()
        assert self.server is not None
        async with self.server:
            await self.server.serve_forever()

    def _session_roster(self) -> List[Dict[str, str]]:
        """Ordered roster of connected humans in this mixed-role session (research / UI / anti-cheat hooks)."""
        rows: List[Dict[str, str]] = []
        for cid in sorted(self.clients.keys()):
            s = self.clients[cid]
            rows.append(
                {
                    "client_id": s.client_id,
                    "role": s.role.value,
                    "team": s.team,
                    "entity_id": s.entity_id,
                }
            )
        return rows

    async def _send(self, writer: asyncio.StreamWriter, msg: Dict[str, Any]) -> None:
        writer.write(json_dumps_line(msg))
        await writer.drain()

    async def _broadcast_state(self, reason: str) -> None:
        state = self.game.snapshot()
        roster = self._session_roster()
        dead_ids: list[str] = []
        for cid, session in list(self.clients.items()):
            try:
                await self._send(
                    session.writer,
                    {
                        "type": "state",
                        "session_id": self.session_id,
                        "reason": reason,
                        "roster": roster,
                        "you": {
                            "client_id": session.client_id,
                            "role": session.role.value,
                            "team": session.team,
                            "entity_id": session.entity_id,
                        },
                        "snapshot": state,
                    },
                )
            except ConnectionError:
                dead_ids.append(cid)
        for cid in dead_ids:
            self._drop_client(cid)

    async def _handle_join(self, writer: asyncio.StreamWriter, msg: Dict[str, Any]) -> Optional[ClientSession]:
        client_id = str(msg.get("client_id", "")).strip()
        role_raw = str(msg.get("role", "")).upper()
        team = str(msg.get("team", "")).strip().lower()
        if not client_id or role_raw not in {"RTS", "FPS"} or team not in {"alpha", "beta"}:
            await self._send(
                writer,
                {"type": "reject", "reason": "join requires client_id, role RTS|FPS, team alpha|beta"},
            )
            return None
        role = Role(role_raw)
        ok, result = self.topology.assign_entity(self.game, client_id, role, team)
        if not ok:
            await self._send(writer, {"type": "reject", "reason": result})
            return None
        session = ClientSession(client_id=client_id, role=role, team=team, entity_id=result, writer=writer)
        self.clients[client_id] = session
        await self._send(
            writer,
            {
                "type": "welcome",
                "session_id": self.session_id,
                "client_id": client_id,
                "role": role.value,
                "team": team,
                "entity_id": result,
                "roster": self._session_roster(),
                "topology": {
                    "rts_per_team": 1,
                    "fps_per_team": len(self.topology.fps_slots[team]),
                    "teams": sorted(self.topology.fps_slots.keys()),
                },
            },
        )
        await self._broadcast_state(reason=f"{client_id} joined")
        return session

    async def _handle_action(self, session: ClientSession, msg: Dict[str, Any]) -> None:
        action_name = str(msg.get("action_type", "")).upper()
        if action_name not in ActionType.__members__:
            await self._send(session.writer, {"type": "error", "reason": f"unknown action_type {action_name}"})
            return

        payload = dict(msg.get("payload", {}))
        if "target" in payload:
            point = coerce_point(payload["target"])
            if point is None:
                await self._send(session.writer, {"type": "error", "reason": "target must be [x, y]"})
                return
            payload["target"] = point
        if "point" in payload:
            point = coerce_point(payload["point"])
            if point is None:
                await self._send(session.writer, {"type": "error", "reason": "point must be [x, y]"})
                return
            payload["point"] = point

        action = Action(
            tick=0,
            player_id=session.client_id,
            role=session.role,
            entity_id=session.entity_id,
            action_type=ActionType[action_name],
            payload=payload,
        )
        advance_tick(self.game, [action])
        await self._broadcast_state(reason=f"{session.client_id} action {action_name}")

    def _drop_client(self, client_id: str) -> None:
        session = self.clients.pop(client_id, None)
        if session is None:
            return
        self.topology.release(self.game, session.as_topology_session())

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        session: Optional[ClientSession] = None
        try:
            while True:
                raw = await reader.readline()
                if not raw:
                    break
                try:
                    msg = json.loads(raw.decode("utf-8"))
                except json.JSONDecodeError:
                    await self._send(writer, {"type": "error", "reason": "invalid json"})
                    continue

                msg_type = str(msg.get("type", "")).lower()
                if msg_type == "join":
                    if session is not None:
                        await self._send(writer, {"type": "error", "reason": "already joined"})
                        continue
                    session = await self._handle_join(writer, msg)
                    continue
                if session is None:
                    await self._send(writer, {"type": "error", "reason": "join first"})
                    continue
                if msg_type == "action":
                    await self._handle_action(session, msg)
                elif msg_type == "ping":
                    await self._send(writer, {"type": "pong"})
                else:
                    await self._send(writer, {"type": "error", "reason": f"unknown type {msg_type}"})
        except ConnectionError:
            pass
        finally:
            if session is not None:
                self._drop_client(session.client_id)
                await self._broadcast_state(reason=f"{session.client_id} left")
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()
            print(f"client disconnected: {peer}")


class LocalGameClient:
    def __init__(self, client_id: str, role: Role, team: str, host: str = HOST, port: int = PORT) -> None:
        self.client_id = client_id
        self.role = role
        self.team = team
        self.host = host
        self.port = port
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.entity_id: Optional[str] = None
        self.session_id: str = ""

    async def connect(self) -> None:
        self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
        await self.send({"type": "join", "client_id": self.client_id, "role": self.role.value, "team": self.team})
        msg = await self.recv()
        if msg.get("type") != "welcome":
            raise RuntimeError(f"join failed: {msg}")
        self.entity_id = str(msg.get("entity_id"))
        self.session_id = str(msg.get("session_id", ""))

    async def send(self, msg: Dict[str, Any]) -> None:
        if self.writer is None:
            raise RuntimeError("not connected")
        self.writer.write(json_dumps_line(msg))
        await self.writer.drain()

    async def recv(self) -> Dict[str, Any]:
        if self.reader is None:
            raise RuntimeError("not connected")
        raw = await self.reader.readline()
        if not raw:
            raise RuntimeError("server closed connection")
        return json.loads(raw.decode("utf-8"))

    async def move_to(self, x: int, y: int, preserve_facing: bool = False) -> None:
        await self.send(
            {
                "type": "action",
                "action_type": "MOVE_TO",
                "payload": {"target": [x, y], "preserve_facing": preserve_facing},
            }
        )

    async def close(self) -> None:
        if self.writer is None:
            return
        self.writer.close()
        with contextlib.suppress(Exception):
            await self.writer.wait_closed()


async def run_client_cli(client_id: str, role: str, team: str, host: str, port: int) -> None:
    cli = LocalGameClient(client_id=client_id, role=Role(role.upper()), team=team.lower(), host=host, port=port)
    await cli.connect()
    print(
        f"connected as {cli.client_id} entity={cli.entity_id} role={cli.role.value} "
        f"team={cli.team} session_id={cli.session_id}"
    )
    print("Commands: move x y | hold | release | ping x y | attack <entity_id> | quit")

    async def reader_task() -> None:
        while True:
            msg = await cli.recv()
            if msg.get("type") == "state":
                snap = msg.get("snapshot", {})
                print(f"[state] tick={snap.get('tick')} last={snap.get('last_event')}")
            else:
                print(f"[msg] {msg}")

    task = asyncio.create_task(reader_task())
    try:
        while True:
            line = await asyncio.to_thread(input, "> ")
            parts = line.strip().split()
            if not parts:
                continue
            cmd = parts[0].lower()
            if cmd == "quit":
                break
            if cmd == "move" and len(parts) >= 3:
                await cli.move_to(int(parts[1]), int(parts[2]), preserve_facing=(cli.role == Role.FPS))
                continue
            if cmd == "hold":
                await cli.send({"type": "action", "action_type": "HOLD_POSITION", "payload": {}})
                continue
            if cmd == "release":
                await cli.send({"type": "action", "action_type": "RELEASE_HOLD", "payload": {}})
                continue
            if cmd == "ping" and len(parts) >= 3:
                await cli.send({"type": "action", "action_type": "PING_MAP", "payload": {"point": [int(parts[1]), int(parts[2])]}})
                continue
            if cmd == "attack" and len(parts) >= 2:
                await cli.send({"type": "action", "action_type": "ATTACK_ENTITY", "payload": {"target_id": parts[1]}})
                continue
            print("unknown command")
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        await cli.close()

