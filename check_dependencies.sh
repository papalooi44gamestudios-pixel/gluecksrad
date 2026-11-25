#!/bin/bash
set -euo pipefail

echo "=========================================="
echo "   Glücksrad - Abhängigkeiten-Prüfung"
echo "=========================================="
echo ""

MISSING_PKGS=()

# 1. Python 3 prüfen
if ! command -v python3 &> /dev/null; then
    echo "[X] Python 3 fehlt!"
    MISSING_PKGS+=("python3")
else
    echo "[OK] Python 3 ist installiert."
fi

# 2. Python Tkinter prüfen
if python3 -c "import tkinter" &> /dev/null; then
    echo "[OK] Python Tkinter ist verfügbar."
else
    echo "[X] Python Tkinter fehlt!"
    MISSING_PKGS+=("python3-tk")
fi

# Steam localconfig.vdf parser
if python3 -c "import vdf" &> /dev/null; then
    echo "[OK] Steam-VDF-Parser ist verfügbar."
else
    echo "[X] Steam-VDF-Parser fehlt!"
    MISSING_PKGS+=("python3-vdf")
fi

# 3. Audio-Player prüfen (aplay, paplay, ffplay)
if command -v aplay &> /dev/null || command -v paplay &> /dev/null || command -v ffplay &> /dev/null; then
    echo "[OK] Mindestens ein passender Audio-Player (aplay/paplay/ffplay) ist installiert."
else
    echo "[X] Kein unterstützter Audio-Player gefunden!"
    MISSING_PKGS+=("ffmpeg" "alsa-utils")
fi

# 4. Prüfen ob win.wav im Projektordner liegt
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
echo ""
if [ -f "$SCRIPT_DIR/win.wav" ]; then
    echo "[OK] 'win.wav' im Projektordner gefunden."
else
    echo "[!] Hinweises: 'win.wav' fehlt im Projektordner. Der Gewinn-Sound wird stumm sein."
fi

echo ""
echo "------------------------------------------"

# 5. Fehlende Pakete installieren
if [ ${#MISSING_PKGS[@]} -eq 0 ]; then
    :
    echo "Alle notwendigen Abhängigkeiten sind vorhanden."
else
    echo "Fehlende Pakete: ${MISSING_PKGS[*]}"
    echo ""
    read -r -p "Möchtest du die fehlenden Pakete jetzt installieren? (j/N): " choice
    case "$choice" in 
        j|J|y|Y )
            echo "Installiere Pakete..."
            if ! sudo apt-get update || ! sudo apt-get install -y "${MISSING_PKGS[@]}"; then
                echo "[X] Abhängigkeiten konnten nicht installiert werden." >&2
                exit 1
            fi
            ;;
        * )
            echo "Installation übersprungen."
            exit 1
            ;;
    esac
fi

if ! command -v python3 &> /dev/null; then
    echo "[X] Python 3 ist weiterhin nicht verfügbar." >&2
    exit 1
fi
if ! python3 -c "import tkinter" &> /dev/null; then
    echo "[X] Tkinter ist weiterhin nicht verfügbar." >&2
    exit 1
fi
if ! python3 -c "import vdf" &> /dev/null; then
    echo "[X] Steam-VDF-Parser ist weiterhin nicht verfügbar." >&2
    exit 1
fi
if ! command -v aplay &> /dev/null && ! command -v paplay &> /dev/null && ! command -v ffplay &> /dev/null; then
    echo "[X] Es wurde kein unterstützter Audio-Player installiert." >&2
    exit 1
fi

echo "Alle Abhängigkeiten sind installiert."
