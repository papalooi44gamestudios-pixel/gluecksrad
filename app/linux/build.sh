#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
BUILD_ENV="$SCRIPT_DIR/.build-env"
WORK_DIR="$SCRIPT_DIR/.build-work"
APP_PATH="$SCRIPT_DIR/Gluecksrad"
ARCHIVE_PATH="$SCRIPT_DIR/Gluecksrad-linux-x86_64.tar.gz"

cleanup() {
  rm -rf "$BUILD_ENV" "$WORK_DIR"
}
trap cleanup EXIT

python3 -m venv "$BUILD_ENV"
"$BUILD_ENV/bin/python" -m pip install --upgrade pip pyinstaller vdf

args=(
  --noconfirm
  --clean
  --onefile
  --name Gluecksrad
  --distpath "$SCRIPT_DIR"
  --workpath "$WORK_DIR"
  --specpath "$WORK_DIR"
  --paths "$PROJECT_ROOT"
)
if [[ -f "$PROJECT_ROOT/win.wav" ]]; then
  args+=(--add-data "$PROJECT_ROOT/win.wav:.")
fi

rm -f "$APP_PATH" "$ARCHIVE_PATH"
"$BUILD_ENV/bin/python" -m PyInstaller "${args[@]}" "$PROJECT_ROOT/glücksrad.py"
chmod +x "$APP_PATH"
tar -czf "$ARCHIVE_PATH" -C "$SCRIPT_DIR" Gluecksrad README.md
printf 'Linux-Paket erstellt: %s\n' "$ARCHIVE_PATH"
