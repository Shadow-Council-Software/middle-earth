# Real-engine integrations (prototype)

These artifacts attach **game engines to the MIDDLE-EARTH hub**—the **integration layer between clients**—not to each other. Doom-lineage and Spring stubs are **early testbeds** on the path to a **multi-game** framework.

Contents:

| Path | Purpose |
|------|---------|
| `gzdoom_me_bridge/pk3_contents/` | ZScript telemetry + `GameInfo` event handler (source for PK3) |
| `gzdoom_me_bridge/scripts/build_pk3.sh` | Zip `middle_earth_bridge.pk3` |
| `bridge/me_gzdoom_bridge.py` | Log or stdin → MIDDLE-EARTH **FPS** client |
| `bridge/me_rts_repl.py` | Stdin **RTS** client for manual testing |
| `spring_engine/Widgets/middle_earth_bridge.lua` | Spring/BAR/ZK-style **RTS** TCP demo widget |
| `rust_doom_me_rts/` | Rust **RTS** client: reads classic **Doom WAD** map lumps, maps to ME grid (`cargo` required) |

End-to-end procedure: **[`../docs/INTEGRATION_REAL_GAMES.md`](../docs/INTEGRATION_REAL_GAMES.md)**.  
Doom-source / Rust strategy: **[`../docs/DOOM_SOURCE_RUST_RTS.md`](../docs/DOOM_SOURCE_RUST_RTS.md)**.
