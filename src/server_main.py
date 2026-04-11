#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

# Allow `python3 src/server_main.py` without prior `pip install -e .`
_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from middleware_py.cli import main

if __name__ == "__main__":
    main()
