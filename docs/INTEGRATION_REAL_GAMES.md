# Integrating real games (GZDoom + Spring RTS family)

This document is the **concrete smoke-test path** for wiring **commercial / community engines** to MIDDLE-EARTH **as the layer between two game clients**. Each engine uses a thin adapter; **MIDDLE-EARTH** is the **only** place the hybrid session is unified (tick, roster, grid authority).

**Why Doom shows up first:** Doom **IWAD/PWAD** data and **source ports** are a **quick, deep** way to test bridges—multiplayer culture, simple assets, many forks—**without** waiting for a finished multi-engine product framework. Long term, the same hub pattern applies to **arbitrary** FPS/RTS pairs.

It complements [`INTEGRATION.md`](INTEGRATION.md) (overview) and [`protocol-v1.md`](protocol-v1.md) (wire format).

## Architecture (recommended)

| Role | Engine (example) | Attachment point | Artifact in this repo |
|------|------------------|------------------|------------------------|
| **FPS** | GZDoom + WAD/PWAD | ZScript `Console.Printf` telemetry → file or pipe | `integrations/gzdoom_me_bridge/` + `integrations/bridge/me_gzdoom_bridge.py` |
| **RTS** | Beyond All Reason / Zero-K / Spring game | Lua widget + LuaSocket TCP client | `integrations/spring_engine/Widgets/middle_earth_bridge.lua` |
| **RTS (fallback)** | Any (manual) | Human types grid commands | `integrations/bridge/me_rts_repl.py` |
| **RTS + Doom WAD** | N/A (no renderer) | Rust reads `VERTEXES` / `THINGS`, drives ME as RTS | `integrations/rust_doom_me_rts/` (`me-doom-rts`) |

**Authority model for first tests:** keep **MIDDLE-EARTH** authoritative for the shared 20×20 grid; treat engine positions as **inputs** that you quantize into cells. Do not expect Doom or Spring to render the middleware map faithfully until you build a viewer mod.

### Why GZDoom and Spring (not OpenRA-first)

**OpenRA** Lua is convenient for missions, but raw TCP to arbitrary hosts is not a supported first-class pattern for lightweight mods; you typically need a **C# engine fork**, a **separate sidecar process** parsing logs, or a **custom trait**. **GZDoom** is similar: no built-in JSON/TCP, so this repo uses **ZScript telemetry + Python**. **Spring-engine** games commonly ship **LuaSocket** for widgets, which is why the RTS stub targets that family first.

## Prerequisites

1. **Python:** `pip install -e .` from the `middle-earth` repo root (`PYTHONPATH=src` if running scripts without install).
2. **MIDDLE-EARTH server:** `middle-earth-server server --host 127.0.0.1 --port 8765` (or `python3 src/server_main.py server …`).
3. **GZDoom** (4.11+ recommended) and a legal IWAD/PWAD of your choice.
4. **Spring-engine RTS** (optional for widget path): install BAR, Zero-K, or another LuaSocket-capable build; confirm widgets load (see [Lua Socket](https://springrts.com/wiki/Lua_Socket)).

## A. Build the GZDoom bridge PK3

```bash
chmod +x integrations/gzdoom_me_bridge/scripts/build_pk3.sh
./integrations/gzdoom_me_bridge/scripts/build_pk3.sh
```

This writes `integrations/gzdoom_me_bridge/middle_earth_bridge.pk3`.

Load it **after** the IWAD: `-file middle_earth_bridge.pk3` (order matters if you use other gameplay mods; keep this PK3 last while prototyping).

## B. Run GZDoom with observable telemetry

GZDoom must emit lines matching:

```text
ME_BRIDGE x=<float> y=<float> ang=<float> map=<mapname>
```

The bundled ZScript prints those via `Console.Printf`. You need either:

- **`+logfile /absolute/path/me.log`** (recommended on desktop), or  
- **stdout/stderr pipe** (platform-dependent; some builds buffer differently).

Example:

```bash
gzdoom -iwad DOOM2.WAD -file ./integrations/gzdoom_me_bridge/middle_earth_bridge.pk3 \
  +logfile /tmp/me_gzdoom.log
```

## C. Start the Python FPS bridge

Calibrate `--min-x/--max-x/--min-y/--max-y` to your map’s playable world span in **Doom units** (measure once per WAD or map). Defaults are a coarse 0–4096 square; wrong bounds still produce *some* grid motion, but cells will clip to edges.

```bash
cd /path/to/middle-earth
PYTHONPATH=src python3 integrations/bridge/me_gzdoom_bridge.py \
  --log-file /tmp/me_gzdoom.log \
  --client-id doom-alpha-1 \
  --team alpha \
  --role FPS \
  --min-x 0 --max-x 3584 --min-y 0 --max-y 3584
```

The bridge joins as **FPS**, maps telemetry to `MOVE_TO` + `SET_YAW`, and drains server `state` lines.

**Seeing inputs:** by default **`--trace-inputs`** is on (disable with **`--no-trace-inputs`**). The bridge prints **`[doom>>]`** lines from parsed `ME_BRIDGE` telemetry, **`[me->]`** for each action sent, and **`[me<<]`** compact lines from each `state` (your entity position + tick). Command cheat sheet: **`./scripts/run_gzdoom_me_demo.sh`**.

## D. RTS side — Spring widget (real engine)

1. Copy `integrations/spring_engine/Widgets/middle_earth_bridge.lua` into your game’s **Widgets** directory.
2. Edit `cfg.host`, `cfg.port`, and `cfg.team` (`alpha` or `beta`).
3. Enable the widget in the game UI.
4. With the server running, start or join a match; the widget connects and sends `join` as **RTS**.
5. Press **F8** / **F9** for smoke-test `PING_MAP` and `MOVE_TO` (adjust keycodes if your build differs).

**Next step (your work):** replace F9’s fixed target with **selected-commander position** or **TraceScreenRay** ground hit, quantized into 0…`GRID_W-1` / 0…`GRID_H-1` using the same calibration idea as the Doom bridge.

## E. RTS side — Rust + Doom WAD (no GZDoom required)

Build and run (Rust toolchain required):

```bash
cd integrations/rust_doom_me_rts
cargo build --release
./target/release/me-doom-rts --wad /path/to/DOOM.WAD --map E1M1 \
  --client-id rust-rts-alpha --team alpha
```

This uses **classic WAD map data** to calibrate a Doom-unit commander cursor and quantize to the same **20×20** grid as MIDDLE-EARTH. It is **not** a full Doom-in-Rust port; see **`docs/DOOM_SOURCE_RUST_RTS.md`**.

## F. RTS side — REPL (no RTS coding yet)

```bash
PYTHONPATH=src python3 integrations/bridge/me_rts_repl.py --client-id repl-rts --team beta
```

Then type `move 10 4`, `ping 5 5`, etc. Use this to validate the GZDoom path before the Spring widget is customized.

## G. Slot limits (current server seed)

The stock `LocalGameServer` seeds **one RTS and two FPS slots per team**. Choose distinct `--client-id` values and **do not** collide with another human on the same slot.

## H. Troubleshooting

| Symptom | Likely cause |
|---------|----------------|
| Bridge sees no `ME_BRIDGE` lines | Logfile not flushing; wrong path; ZScript not loaded (PK3 order / version) |
| `reject` on join | Team full, duplicate RTS, or wrong `team` string |
| Grid sticks to border | Doom bounds mis-calibrated |
| Spring `connect failed` | Firewall, wrong port, or server not started |
| Rust `map not found` | Wrong `--map` label; map marker not size-0 in this WAD; try `MAP01` for Doom II |

## I. Maintenance

When you change wire messages or session fields, update **`docs/protocol-v1.md`**, **`CHANGELOG.md`**, and (for IP / papers) **`docs/RESEARCH_AND_IP_DISCLOSURE.md`** §6 per repository procedure.
