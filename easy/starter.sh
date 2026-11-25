#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CHECKSUM_FILE="$SCRIPT_DIR/SHA256SUMS"
EXPECTED_CHECKSUM="1ff306b360fd74d5efdedcdef128750af021a9dee2750a52e1c23ffd965987ca"

if ! command -v sha256sum >/dev/null 2>&1; then
	echo "Fehler: sha256sum fehlt. Bitte coreutils installieren." >&2
	exit 1
fi

if [[ ! -f "$CHECKSUM_FILE" ]]; then
	echo "Fehler: Prüfsummen-Datei fehlt: $CHECKSUM_FILE" >&2
	exit 1
fi

CHECKSUM_LINE="$(sha256sum "$CHECKSUM_FILE")"
ACTUAL_CHECKSUM="${CHECKSUM_LINE%% *}"
if [[ "$ACTUAL_CHECKSUM" != "$EXPECTED_CHECKSUM" ]]; then
	echo "Fehler: Die Prüfsummen-Datei wurde verändert oder ist beschädigt." >&2
	exit 1
fi

if ! (cd "$SCRIPT_DIR" && sha256sum --check --status "$CHECKSUM_FILE"); then
	echo "Fehler: Mindestens eine Projektdatei stimmt nicht mit ihrer Prüfsumme überein." >&2
	exit 1
fi

"$SCRIPT_DIR/check_dependencies.sh"
exec python3 "$SCRIPT_DIR/glücksrad.py" "$@"
