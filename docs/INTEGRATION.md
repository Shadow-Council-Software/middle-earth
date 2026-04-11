# Integrating existing games with MIDDLE-EARTH

MIDDLE-EARTH is the **integration layer between game clients**: adapters in each engine talk **only to the middleware** (TCP JSON lines), which **mediates** the shared session—clients are not required to implement a bespoke protocol to each other.

This document lists **low-friction** adapter patterns over **`middleware_py`**. **Doom-lineage** ports are intentionally used early as a **practical testbed** (WAD data, mature source, multiplayer culture) while the project hardens **multi-game** support (profiles, versioning, operational tooling).

**Normative protocol:** [`docs/protocol-v1.md`](protocol-v1.md) (session id, roster, message shapes, tick model).  
**Research / IP disclosure notebook:** [`docs/RESEARCH_AND_IP_DISCLOSURE.md`](RESEARCH_AND_IP_DISCLOSURE.md) (architecture narrative, reproducibility hooks, dated change log for filings—**not** legal advice).  
**Real games (GZDoom + Spring RTS family):** [`docs/INTEGRATION_REAL_GAMES.md`](INTEGRATION_REAL_GAMES.md) and [`integrations/README.md`](../integrations/README.md).

## Easiest first (no engine fork)

| Target | Approach |
|--------|----------|
| **Any language with sockets** | Implement `join` + `action` + consume `state` per **`protocol-v1.md`**; reference `transport_tcp.py` and `tests/test_transport_session.py` for heterogeneous session behavior. |
| **Second Python process** | `pip install -e .` and use `LocalGameClient`; or raw `asyncio.open_connection` + JSON lines. |
| **Godot / Unity / Unreal** | Small TCP client module; map engine units ↔ `entity_id` / grid cells; one side authoritative (usually MIDDLE-EARTH for parity with current harness). |

## RTS frameworks (adapter in the engine)

| Ecosystem | Notes |
|-----------|--------|
| **OpenRA** | Lua + engine APIs; need a mod or sidecar that forwards orders to TCP (moderate effort). |
| **Spring RTS** | Similar: widget or external AI interface talking TCP. |
| **0 A.D.** | Scripting / simulation boundaries differ; treat as long-horizon. |

Start with a **headless** or **minimal** RTS that already has a **grid** or can **quantize** positions to the 20×20 model, or extend MIDDLE-EARTH with pluggable map sizes (future work).

## FPS / Doom lineage (preferred near-term sandboxes)

| Target | Notes |
|--------|--------|
| **GZDoom** | No native TCP to this protocol. Realistic path: **ZScript** (or external tool) **bridge** sending `MOVE_TO` / `SET_YAW` and receiving `state`; or use MIDDLE-EARTH only for **map export** from WAD and keep rendering in Doom. Use alongside **any** second client (Spring RTS widget, Rust WAD RTS, REPL) to validate **two-sided** integration. |
| **Chocolate Doom / similar** | Same pattern: out-of-process bridge or minimal patch; same role as a **test harness** for the middleware hub. |

## Suggested order of work

1. **Always validate two clients** through the hub (e.g. GZDoom bridge + Spring widget, or GZDoom + `me_rts_repl.py`) so integration assumptions stay **centered on MIDDLE-EARTH**, not a single-engine demo.
2. **Track protocol revisions** in `docs/protocol-v1.md` and mirror any stricter spec from the **`rts-vs-fps-game`** monorepo if you maintain both.
3. **Regression adapters**: Python `LocalGameClient`, `tests/test_transport_session.py`, and `integrations/` bridges—extend as the **multi-game framework** grows (schema, auth, deployment).
4. Per engine, implement **send actions + consume state** first (no full gameplay port).
5. For publications or IP review, append a row to **`RESEARCH_AND_IP_DISCLOSURE.md`** §6 when behavior changes.

Pull requests welcome; open issues with your engine choice and authority model (who owns the simulation).
