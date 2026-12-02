#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
target_triple="${OBSIA_TARGET:-$(rustc -vV | sed -n 's/^host: //p')}"
mkdir -p src-tauri/binaries
.venv/bin/python -m PyInstaller --noconfirm --clean --onefile --name obsia-backend \
 --paths backend --add-data 'backend/migrations:migrations' \
 --hidden-import keyring.backends.SecretService --collect-all uvicorn backend/run.py
cp dist/obsia-backend "src-tauri/binaries/obsia-backend-$target_triple"
