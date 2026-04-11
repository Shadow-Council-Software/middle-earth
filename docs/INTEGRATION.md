# Integrating existing games with MIDDLE-EARTH

This document lists **low-friction** integration directions: thin adapters over the existing **`middleware_py`** wire protocol (JSON lines over TCP).

## Easiest first (no engine fork)

| Target | Approach |
|--------|----------|
| **Any language with sockets** | Implement `join` + `action` + consume `state` (see `rts-vs-fps-game` `docs/protocol-v1-spec.md` if present, or read `transport_tcp.py` + tests). |
| **Second Python process** | `pip install -e .` and use `LocalGameClient`; or raw `asyncio.open_connection` + JSON lines. |
| **Godot / Unity / Unreal** | Small TCP client module; map engine units ↔ `entity_id` / grid cells; one side authoritative (usually MIDDLE-EARTH for parity with current harness). |

## RTS frameworks (adapter in the engine)

| Ecosystem | Notes |
|-----------|--------|
| **OpenRA** | Lua + engine APIs; need a mod or sidecar that forwards orders to TCP (moderate effort). |
| **Spring RTS** | Similar: widget or external AI interface talking TCP. |
| **0 A.D.** | Scripting / simulation boundaries differ; treat as long-horizon. |

Start with a **headless** or **minimal** RTS that already has a **grid** or can **quantize** positions to the 20×20 model, or extend MIDDLE-EARTH with pluggable map sizes (future work).

## FPS / Doom lineage

| Target | Notes |
|--------|--------|
| **GZDoom** | No native TCP to this protocol. Realistic path: **ZScript** (or external tool) **bridge** sending `MOVE_TO` / `SET_YAW` and receiving `state`; or use MIDDLE-EARTH only for **map export** from WAD and keep rendering in Doom. |
| **Chocolate Doom / similar** | Same pattern: out-of-process bridge or minimal patch. |

## Suggested order of work

1. **Freeze protocol doc** next to this repo (`docs/protocol-v1.md` — can mirror monorepo spec).
2. **Reference adapter**: minimal third-party Python client that plays one RTS unit (regression for integrators).
3. Pick one **target engine** and implement **send actions + render state** only (no full gameplay port first).

Pull requests welcome; open issues with your engine choice and authority model (who owns the simulation).
