from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple


HOST = "127.0.0.1"
PORT = 8765


def json_dumps_line(msg: Dict[str, Any]) -> bytes:
    return (json.dumps(msg, separators=(",", ":")) + "\n").encode("utf-8")


def coerce_point(raw: Any) -> Optional[Tuple[int, int]]:
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        return (int(raw[0]), int(raw[1]))
    return None

