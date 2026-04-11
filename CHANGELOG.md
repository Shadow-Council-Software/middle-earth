# Changelog

All notable changes to **MIDDLE-EARTH** (repository **`middle-earth`**, Python distribution **`middle-earth`**, import package **`middleware_py`**) are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
