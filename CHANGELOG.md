# Changelog

All notable changes to **game-middleware-py** are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
- **Console script**: `game-middleware-server` → `middleware_py.cli:main`.

### Changed

- Package layout: **src** layout (`src/middleware_py/`) for setuptools and editable installs.

### Notes

- Version **0.1.0** matches the simulation and protocol behavior at extraction time; bump semver when wire format or snapshot schema changes.

[0.1.0]: https://github.com/example/game-middleware-py/releases/tag/v0.1.0
