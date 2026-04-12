# MIDDLE-EARTH

**Integration layer** between **two (or more) game clients** of different genres: it sits **between** them as the shared **authoritative** match brain—**not** inside either engine—using a **discrete grid** simulation, entities, teams, actions, and a **line-delimited JSON** protocol over **TCP**.

**Near-term testbed:** **Doom-family** titles and source ports (GZDoom, Chocolate Doom lineage, WAD tooling) are deliberately used as a **fast, familiar** way to exercise bridges, telemetry, and session semantics while the **multi-game integration framework** matures. Doom’s own multiplayer stacks remain **in-engine**; coupled hybrid play is mediated by **MIDDLE-EARTH** as the cross-client hub.

Python package name on disk: **`middle-earth`** (this repository). Import path remains **`middleware_py`** for compatibility with existing clients and the `rts-vs-fps-game` harness.

The **rts-vs-fps-game** repository is the **documentation and whitepaper home** for the integration pattern (protocol specs, ADRs, Gherkin, reference harnesses). Canonical **technical documents** that back MIDDLE-EARTH are indexed at **`docs/for-middle-earth/SOURCE-INDEX.md`** in that repo — sync or quote from there when publishing middleware-facing docs.

## Install

```bash
cd middle-earth
pip install -e .
```

Run the server:

```bash
middle-earth-server server --host 127.0.0.1 --port 8765
# or
python3 src/server_main.py server --host 127.0.0.1 --port 8765
```

## Publish to GitHub (first time)

With [GitHub CLI](https://cli.github.com/) installed and `gh auth login` done:

```bash
chmod +x scripts/publish-to-github.sh
./scripts/publish-to-github.sh
```

Defaults to **`Shadow-Council-Software/middle-earth`**. Override with:

```bash
export GITHUB_REPO_OWNER=your-org
export GITHUB_REPO_NAME=middle-earth
./scripts/publish-to-github.sh
```

## Consumers

Clone or install next to your game repo:

```bash
pip install -e ../middle-earth
```

The demo game **`rts-vs-fps-game`** also accepts a sibling folder named `middle-earth` or legacy `game-middleware-py` (see that repo’s `projects/middleware_bootstrap.py`).

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p "test_*.py" -v
```

Hub smoke (RTS + FPS, no GZDoom):

```bash
PYTHONPATH=src python3 scripts/smoke_hub_two_clients.py
```

GZDoom + ME command reminder:

```bash
./scripts/run_gzdoom_me_demo.sh
```

## Protocol and research docs

- **[docs/protocol-v1.md](docs/protocol-v1.md)** — wire format and unified tick semantics for mixed RTS/FPS sessions.
- **[docs/RESEARCH_AND_IP_DISCLOSURE.md](docs/RESEARCH_AND_IP_DISCLOSURE.md)** — technical narrative and dated disclosure maintenance (whitepaper / IP workflows).
- **[docs/INTEGRATION_REAL_GAMES.md](docs/INTEGRATION_REAL_GAMES.md)** — GZDoom (Doom WAD) + Spring RTS–family bridges under `integrations/`.
- **[docs/DOOM_SOURCE_RUST_RTS.md](docs/DOOM_SOURCE_RUST_RTS.md)** — Rust RTS client from WAD map data (`integrations/rust_doom_me_rts/`).

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
