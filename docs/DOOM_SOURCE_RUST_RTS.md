# Doom source, Rust, and MIDDLE-EARTH RTS integration

## Scope

The objective is **not** to mechanically translate the entire **id Doom** (or **Chocolate Doom**) codebase into Rust. That would be a multi-year engine project and would inherit **GPL v2** obligations for the combined work.

The approach implemented under **`integrations/rust_doom_me_rts/`** is narrower:

1. **Data compatibility:** read **public WAD lump layouts** (`VERTEXES`, `THINGS`, map markers) that Doom engines consume. These formats are widely documented (Unofficial Doom Spec, community wikis, reference ports).
2. **Integration surface:** speak the **MIDDLE-EARTH** TCP JSON line protocol as an **RTS** client (`join`, `MOVE_TO`, `PING_MAP`), mapping Doom world units into the middleware’s **20×20** authoritative grid.
3. **Minimal “game”:** an interactive **command loop** (stdin) that nudges a notional commander position in Doom space and quantizes to grid cells—sufficient to test **real WAD geometry** against **real middleware** without a framebuffer.

## If you want a fuller Rust “Doom-like” engine later

Reasonable layers (each optional, each with its own license and effort):

| Layer | Purpose | Notes |
|-------|---------|--------|
| WAD / map | Geometry & things | **This repo** starts here only. |
| BSP / collision | Faithful movement | Study **id / Chocolate** for *behavior*, implement cleanly or adopt an existing Rust crate under compatible license. |
| Renderer | Visual play | Same; GPL applies if you copy GPL sources verbatim. |
| Network | Multiplayer | Keep **MIDDLE-EARTH** authoritative for the hybrid session, or fork policy explicitly. |

## Licensing hygiene

- **This repository’s Rust crate** (`me-doom-rts`) is **MIT** and does **not** vendor GPL engine sources.
- **Doom shareware / commercial IWADs** remain proprietary assets of their rights holders; only use WADs you are entitled to distribute or run.
- If you paste or translate **GPL-licensed** engine code into Rust, the resulting module is typically **GPL**; do not mix into MIT crates without a deliberate license strategy and counsel.

## Maintenance

When the wire protocol or grid constants change, update:

- `integrations/rust_doom_me_rts/` (hard-coded 20×20 must match `middleware_py.simulation`),
- **`docs/protocol-v1.md`**, **`CHANGELOG.md`**, and **`docs/RESEARCH_AND_IP_DISCLOSURE.md`** §6 as per project procedure.
