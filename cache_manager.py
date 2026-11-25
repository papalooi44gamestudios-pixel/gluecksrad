import json
import os

from config import CACHE_FILE_PATH


class SteamCacheManager:

  @staticmethod
  def load_cache(log_func=None) -> dict:
    """Liest den lokalen Spielnamen-Cache ein."""
    if os.path.exists(CACHE_FILE_PATH):
      try:
        with open(CACHE_FILE_PATH, "r", encoding="utf-8") as f:
          data = json.load(f)
          if log_func:
            log_func(
                f"Lokaler Cache geladen ({len(data)} Einträge aus"
                f" {CACHE_FILE_PATH})."
            )
          return data
      except Exception as e:
        if log_func:
          log_func(
              f"Fehler beim Lesen der Cache-Datei {CACHE_FILE_PATH}: {e}"
          )
    else:
      if log_func:
        log_func(f"Cache-Datei {CACHE_FILE_PATH} existiert noch nicht.")
    return {}

  @staticmethod
  def save_cache(cache_data: dict, log_func=None) -> None:
    """Speichert aktualisierte Spielnamen lokal ab."""
    try:
      with open(CACHE_FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)
      if log_func:
        log_func(
            f"Lokaler Steam-Cache mit {len(cache_data)} Einträgen in"
            f" '{CACHE_FILE_PATH}' gespeichert."
        )
    except Exception as e:
      if log_func:
        log_func(f"Fehler beim Schreiben der Cache-Datei {CACHE_FILE_PATH}: {e}")
