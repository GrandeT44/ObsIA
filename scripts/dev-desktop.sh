#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
target_triple="$(rustc -vV | sed -n 's/^host: //p')"
if [[ ! -f "src-tauri/binaries/obsia-backend-$target_triple" ]]; then
  ./scripts/build-sidecar.sh
fi
./frontend/node_modules/.bin/tauri dev
