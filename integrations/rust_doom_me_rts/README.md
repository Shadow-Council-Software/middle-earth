# `me-doom-rts` — Doom WAD data + MIDDLE-EARTH RTS client (Rust)

This crate is a **minimal integrator**, not a port of the Doom engine.

## What it does

1. Reads a classic **IWAD/PWAD** and locates a map marker (`E1M1`, `MAP01`, …).
2. Parses **`VERTEXES`** (axis-aligned bounds) and **`THINGS`** (player 1 start, type `1`).
3. Maps Doom world coordinates into the fixed **20×20** MIDDLE-EARTH grid (same idea as the Python GZDoom bridge).
4. Opens **one TCP connection**, sends `join` as **`RTS`**, then accepts stdin commands (`n`/`s`/`e`/`w`, `go`, `ping`, `where`).

## What it is *not*

- No rendering, BSP, collision, or play-sim from the **id Doom** or **Chocolate Doom** source trees.
- No embedding of GPL engine code in this crate (see parent doc **`docs/DOOM_SOURCE_RUST_RTS.md`**).

## Build

Requires **Rust 1.74+** (see `Cargo.toml`).

```bash
cd integrations/rust_doom_me_rts
cargo build --release
```

Binary: `target/release/me-doom-rts`

## Run

Terminal 1:

```bash
middle-earth-server server --host 127.0.0.1 --port 8765
```

Terminal 2 (paths and `client_id` are examples):

```bash
./target/release/me-doom-rts \
  --wad /path/to/DOOM.WAD \
  --map E1M1 \
  --host 127.0.0.1 \
  --port 8765 \
  --client-id rust-rts-alpha \
  --team alpha
```

Type `help` at the prompt.

## License

This crate is **MIT** (see repository `LICENSE`). Reading WAD files does not, by itself, constrain your license; **if you later link or translate GPL engine code**, comply with the GPL separately.
