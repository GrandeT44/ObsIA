#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/build-sidecar.sh
./frontend/node_modules/.bin/tauri build
