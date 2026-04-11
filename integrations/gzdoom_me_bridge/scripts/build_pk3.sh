#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${ROOT}/middle_earth_bridge.pk3"
(cd "${ROOT}/pk3_contents" && zip -qr "${OUT}" .)
echo "Wrote ${OUT}"
