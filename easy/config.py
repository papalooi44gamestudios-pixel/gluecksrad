import os
import sys


APP_TITLE = "Glücksrad"

WINDOW_SIZE = "880x790"

MIN_WINDOW_SIZE = (680, 600)

COLOR_BG_APP = "#f4f6f9"

COLOR_BG_CARD = "#ffffff"

COLOR_TEXT_DARK = "#333333"

COLOR_TEXT_MUTED = "#666666"

WHEEL_COLORS = [
    "#FF5733",
    "#33FF57",
    "#3357FF",
    "#F3FF33",
    "#FF33F3",
    "#33FFF3",
    "#FFA533",
]

IS_FROZEN = getattr(sys, "frozen", False)
RESOURCE_DIR = (
    getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    if IS_FROZEN
    else os.path.dirname(os.path.abspath(__file__))
)

if IS_FROZEN:
    if os.name == "nt":
        DATA_ROOT = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        DATA_ROOT = os.environ.get(
            "XDG_DATA_HOME",
            os.path.join(os.path.expanduser("~"), ".local", "share"),
        )
    SCRIPT_DIR = os.path.join(DATA_ROOT, "Gluecksrad")
    os.makedirs(SCRIPT_DIR, exist_ok=True)
else:
    SCRIPT_DIR = RESOURCE_DIR

CACHE_FILE_PATH = os.path.join(SCRIPT_DIR, "steam_cache.json")

WIN_SOUND_PATH = os.path.join(RESOURCE_DIR, "win.wav")

STEAM_USERDATA_PATHS = [
    os.path.expanduser("~/.local/share/Steam/userdata"),
    os.path.expanduser("~/.steam/steam/userdata"),
    os.path.expanduser("~/.steam/root/userdata"),
]

STEAM_APPS_PATHS = [
    os.path.expanduser("~/.local/share/Steam/steamapps"),
    os.path.expanduser("~/.steam/steam/steamapps"),
]
