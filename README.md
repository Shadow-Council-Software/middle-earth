# game-middleware-py

Authoritative **grid** simulation for coupled **RTS + FPS** play: entities, teams, actions, and a **line-delimited JSON** protocol over **TCP**.

Extracted from [rts-vs-fps-game](https://github.com/example/rts-vs-fps-game) so adapters (GZDoom bridges, RTS engines, test harnesses) can evolve **without** the demo UI monorepo.

## Install

```bash
cd game-middleware-py
pip install -e .
```

Run the server:

```bash
game-middleware-server server --host 127.0.0.1 --port 8765
# or
python3 src/server_main.py server --host 127.0.0.1 --port 8765
```

## Consumers

Clone or install this package next to your game repo, or `pip install -e` from a checkout path. The demo game (`rts-vs-fps-game`) resolves imports via `pip install -e ../game-middleware-py` or a sibling directory — see that repo’s `README.md`.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
