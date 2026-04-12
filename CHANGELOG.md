# Changelog

All notable changes to **MIDDLE-EARTH** (repository **`middle-earth`**, Python distribution **`middle-earth`**, import package **`middleware_py`**) are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.7] - 2026-04-11

### Added

- **`scripts/smoke_hub_two_clients.py`:** automated hub smoke (RTS+FPS, `MOVE_TO`, roster/`session_id` checks).
- **`scripts/run_gzdoom_me_demo.sh`:** prints copy-paste commands for GZDoom + ME + optional RTS REPL.

### Changed

- **`me_gzdoom_bridge.py`:** **`--trace-inputs`** (default on; **`--no-trace-inputs`** to quiet) logs `[doom>>]` telemetry, `[me->]` actions, `[me<<]` compact `state` for the joined entity.
- **Docs:** `README.md`, `docs/INTEGRATION_REAL_GAMES.md` — trace behavior and script references.

[0.1.7]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.7

## [0.1.6] - 2026-04-11

### Changed

- **Documentation:** Clarified product framing—MIDDLE-EARTH as the **hub between two (or more) game clients**; **Doom / source ports** as an early **integration testbed** en route to a **multi-game framework** (`README.md`, `docs/INTEGRATION.md`, `docs/INTEGRATION_REAL_GAMES.md`, `docs/protocol-v1.md`, `docs/RESEARCH_AND_IP_DISCLOSURE.md`).

[0.1.6]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.6

## [0.1.5] - 2026-04-11

### Added

- **Rust WAD-aware RTS client** `integrations/rust_doom_me_rts/` (`me-doom-rts`): reads classic Doom **WAD** map markers + **VERTEXES** / **THINGS**, quantizes to the MIDDLE-EARTH 20×20 grid, speaks **TCP JSON** as **RTS** (stdin command loop).
- **Documentation:** `docs/DOOM_SOURCE_RUST_RTS.md` (scope vs full Doom-in-Rust port, GPL hygiene); CI job **`rust-me-doom-rts`** (`cargo test` / `cargo build --release`).

[0.1.5]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.5

## [0.1.4] - 2026-04-11

### Added

- **Real-engine integration prototypes:** GZDoom PK3 (`integrations/gzdoom_me_bridge/`) with ZScript `ME_BRIDGE` telemetry; Python bridge `integrations/bridge/me_gzdoom_bridge.py`; Spring-engine Lua widget `integrations/spring_engine/Widgets/middle_earth_bridge.lua`; RTS stdin helper `integrations/bridge/me_rts_repl.py`.
- **Documentation:** `docs/INTEGRATION_REAL_GAMES.md`, `integrations/README.md`; cross-links from root `README.md`, `docs/INTEGRATION.md`, and `docs/README.md`.

[0.1.4]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.4

## [0.1.3] - 2026-04-11

### Added

- **Unified session fields on the wire:** each `LocalGameServer` exposes a UUID **`session_id`** on `welcome` and `state`; every broadcast includes an ordered **`roster`** of connected clients (`client_id`, `role`, `team`, `entity_id`) for heterogeneous FPS+RTS match integrity.
- **Snapshot `pings`:** `AuthoritativeServer.snapshot()` now includes a bounded tail of `PING_MAP` events (`role`, grid `point`, `tick`) for cross-role tactical awareness.
- **Documentation:** `docs/protocol-v1.md` (normative wire spec), `docs/RESEARCH_AND_IP_DISCLOSURE.md` (research / invention-disclosure style notebook with maintenance procedure), `tests/test_transport_session.py` (session/roster regression).

### Changed

- **`welcome.topology`:** added `teams` list for explicit session team enumeration.

[0.1.3]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.3

## [0.1.2] - 2026-04-11

### Added

- **MIT `LICENSE`** file and **`scripts/publish-to-github.sh`** to create the GitHub repository and push (via `gh repo create`).

### Changed

- **README:** Point to **rts-vs-fps-game** as the documentation / spec source; reference `docs/for-middle-earth/SOURCE-INDEX.md` there for docs that back this package; document publish script.

[0.1.2]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.2

## [0.1.1] - 2026-04-11

### Changed

- **Project branding:** codename **MIDDLE-EARTH**; repository directory **`middle-earth`**; PyPI/setuptools name **`middle-earth`**.
- **Console script:** **`middle-earth-server`** (alias **`game-middleware-server`** retained).
- **Metadata:** homepage and description updated for Shadow Council Software GitHub org.

## [0.1.0] - 2026-04-11

### Added

- Initial release as a **standalone package**, extracted from the `rts-vs-fps-game` monorepo (`projects/middleware_py`).
- **Authoritative simulation** (`middleware_py.simulation`): 20×20 grid, `MAP_WALLS`, `Entity`, `Role` (RTS / FPS), `Action` / `ActionType`, `AuthoritativeServer`, `advance_tick`.
- **RTS movement**: path goals with per-tick stepping along the grid (`move_goal`, `_advance_rts_paths`); walls and bounds enforced; `HOLD` / release clearing paths.
- **Combat**: `ATTACK_ENTITY` with primary vs splash rules, `friendly_fire`, `splash_hits_allies` semantics aligned with regression tests.
- **Facing**: `SET_FACING`, `SET_YAW`; FPS `MOVE_TO` with optional `preserve_facing`.
- **TCP transport** (`middleware_py.transport_tcp`): `LocalGameServer` with `SIM_TICK_HZ` background tick loop, JSON join/action/state broadcast, `LocalGameClient`, CLI helpers.
- **Topology** (`middleware_py.topology`): team/session wiring for joins.
- **Protocol helpers** (`middleware_py.protocol`): `json_dumps_line`, `coerce_point`, default HOST/PORT.
- **CLI** (`middleware_py.cli`): `server` and `client` subcommands.

### Changed

- Package layout: **src** layout (`src/middleware_py/`) for setuptools and editable installs.

[0.1.1]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.1
[0.1.0]: https://github.com/Shadow-Council-Software/middle-earth/releases/tag/v0.1.0
