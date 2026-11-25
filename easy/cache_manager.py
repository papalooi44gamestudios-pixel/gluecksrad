import json
import os

from config import CACHE_FILE_PATH


class SteamCacheManager:

  @staticmethod
  def load_cache(log_func=None) -> dict:
    """Liest den lokalen Spielnamen-Cache ein."""
    if os.path.exists(CACHE_FILE_PATH):
      try:
        with open(CACHE_FILE_PATH, "r", encoding="utf-8") as cache_file:
          cached_games = json.load(cache_file)
          if log_func:
            log_func(
                f"Lokaler Cache geladen ({len(cached_games)} Einträge aus"
                f" {CACHE_FILE_PATH})."
            )
          return cached_games
      except Exception as error:
        if log_func:
          log_func(
              f"Fehler beim Lesen der Cache-Datei {CACHE_FILE_PATH}: {error}"
          )
    else:
      if log_func:
        log_func(f"Cache-Datei {CACHE_FILE_PATH} existiert noch nicht.")
    return {}

  @staticmethod
  def save_cache(cache_data: dict, log_func=None) -> None:
    """Speichert aktualisierte Spielnamen lokal ab."""
    try:
      with open(CACHE_FILE_PATH, "w", encoding="utf-8") as cache_file:
        json.dump(cache_data, cache_file, ensure_ascii=False, indent=2)
      if log_func:
        log_func(
            f"Lokaler Steam-Cache mit {len(cache_data)} Einträgen in"
            f" '{CACHE_FILE_PATH}' gespeichert."
        )
    except Exception as error:
      if log_func:
        log_func(
            f"Fehler beim Schreiben der Cache-Datei {CACHE_FILE_PATH}: {error}"
        )
