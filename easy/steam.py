import json
import os
import re
import threading
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import messagebox, ttk

from cache_manager import SteamCacheManager
from config import (
    COLOR_BG_CARD, COLOR_TEXT_DARK, COLOR_TEXT_MUTED,
    STEAM_APPS_PATHS, STEAM_USERDATA_PATHS,
)


class SteamMixin:
  def open_loading_dialog(
        self, title_text: str = "Lade Steam-Daten..."
    ) -> None:
      self.log(f"Öffne Ladefenster Dialog: '{title_text}'")
      self.loading_dialog = tk.Toplevel(self.root)
      self.loading_dialog.title("Bitte warten")
      self.loading_dialog.geometry("380x160")
      self.loading_dialog.configure(bg=COLOR_BG_CARD)
      self.loading_dialog.resizable(False, False)
      self.loading_dialog.transient(self.root)
      self.loading_dialog.grab_set()

      window_x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 190
      window_y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 80
      self.loading_dialog.geometry(f"+{window_x}+{window_y}")

      tk.Label(
          self.loading_dialog,
          text=title_text,
          font=("Helvetica", 11, "bold"),
          bg=COLOR_BG_CARD,
          fg=COLOR_TEXT_DARK,
      ).pack(pady=(15, 5))

      self.progress_label = tk.Label(
          self.loading_dialog,
          text="Initialisiere... (0%)",
          font=("Helvetica", 9),
          bg=COLOR_BG_CARD,
          fg=COLOR_TEXT_MUTED,
      )
      self.progress_label.pack(pady=(0, 10))

      self.progress_bar = ttk.Progressbar(
          self.loading_dialog,
          orient=tk.HORIZONTAL,
          mode="determinate",
          maximum=100,
      )
      self.progress_bar.pack(fill=tk.X, padx=20, pady=5)
      self.progress_bar["value"] = 0

  def update_loading_progress(
        self, percentage: float, status_text: str = ""
    ) -> None:

      def _update():
        if self.loading_dialog and self.loading_dialog.winfo_exists():
          val = min(100.0, max(0.0, percentage))
          self.progress_bar["value"] = val
          txt = f"{status_text} ({int(val)}%)" if status_text else f"{int(val)}%"
          self.progress_label.config(text=txt)

      self.root.after(0, _update)

  def close_loading_dialog(self) -> None:

      def _close():
        if self.loading_dialog and self.loading_dialog.winfo_exists():
          self.log("Schließe Ladefenster Dialog.")
          self.loading_dialog.destroy()
          self.loading_dialog = None

      self.root.after(0, _close)

  def load_steam_games_local(self) -> None:
      self.log("Suche nach lokal installierten Steam-Spielen...")
      steamapps_path = None
      for steamapps_path_candidate in STEAM_APPS_PATHS:
        self.log(
            f"Prüfe lokalen Steamapps-Pfad: {steamapps_path_candidate}"
        )
        if os.path.exists(steamapps_path_candidate):
          steamapps_path = steamapps_path_candidate
          self.log(f"Gültiger Steamapps-Pfad gefunden: {steamapps_path}")
          break

      if not steamapps_path:
        self.log("Kein gültiger lokaler Steamapps-Ordner gefunden.")
        messagebox.showerror(
            "Fehler",
            "Steam-Ordner konnte nicht automatisch gefunden werden.\n(Gesucht"
            " in ~/.local/share/Steam und ~/.steam/steam)",
        )
        return

      games = []
      temp_map = {}
      cache = SteamCacheManager.load_cache(log_func=self.log)

      try:
        manifest_files = os.listdir(steamapps_path)
        self.log(
            f"Analysiere {len(manifest_files)} Dateien in {steamapps_path}..."
        )
        for filename in manifest_files:
          if filename.startswith("appmanifest_") and filename.endswith(".acf"):
            manifest_path = os.path.join(steamapps_path, filename)
            with open(
                manifest_path, "r", encoding="utf-8", errors="ignore"
            ) as manifest_file:
              manifest_text = manifest_file.read()
              name_match = re.search(
                  r'"name"\s+"([^"]+)"', manifest_text, re.IGNORECASE
              )
              app_id_match = re.search(
                  r'"appid"\s+"(\d+)"', manifest_text, re.IGNORECASE
              )

              if name_match and app_id_match:
                game_name = name_match.group(1)
                app_id = app_id_match.group(1)
                lower_name = game_name.lower()
                if any(
                    excluded_word in lower_name
                    for excluded_word in ["proton", "steam", "soundtrack"]
                ):
                  self.log(
                      f"Gefiltert (System/Soundtrack): {game_name} (AppID:"
                      f" {app_id})"
                  )
                  continue

                self.log(
                    f"Lokal installiertes Spiel gefunden: '{game_name}' (AppID:"
                    f" {app_id})"
                )
                games.append(game_name)
                temp_map[game_name] = app_id
                cache[app_id] = game_name
      except Exception as error:
        self.log(f"Fehler beim Lesen der manifest-Dateien: {error}")
        messagebox.showerror(
            "Fehler", f"Fehler beim Lesen der Steam-Dateien:\n{str(error)}"
        )
        return

      SteamCacheManager.save_cache(cache, log_func=self.log)

      if games:
        self.options = [
            {"name": game_name, "weight": 1}
            for game_name in sorted(set(games))
        ]
        self.steam_games_map = temp_map
        self.update_listbox()
        self.draw_wheel()
        self.log(
            f"Insgesamt {len(self.options)} installierte Spiele geladen."
        )
        messagebox.showinfo(
            "Erfolg",
            f"Es wurden {len(self.options)} installierte Spiele geladen.",
        )
      else:
        self.log("Keine installierten Spiele in den Appmanifesten gefunden.")
        messagebox.showwarning(
            "Hinweis", "Keine passenden installierten Spiele gefunden."
        )

  def load_steam_library_online(self) -> None:
      self.log(
          "Starte Online-Scan der gesamten Steam-Bibliothek in neuem Thread..."
      )
      self.open_loading_dialog("Lade gesamte Steam-Bibliothek...")
      threading.Thread(
          target=self._worker_load_steam_online, daemon=True
      ).start()

  def _worker_load_steam_online(self) -> None:
      self.log(
          "Scanne gesamte Steam-Bibliothek über lokale Configs, Manifeste &"
          " API..."
      )
      self.update_loading_progress(5, "Lade lokalen Cache...")
      steam_cache = SteamCacheManager.load_cache(log_func=self.log)

      try:
        import vdf
      except ImportError:
        self.close_loading_dialog()
        self.root.after(
            0,
            lambda: messagebox.showerror(
                "Fehlende Abhängigkeit",
                "Der Steam-VDF-Parser fehlt. Bitte python3-vdf installieren.",
            ),
        )
        return

      app_ids = set()
      for base_path in STEAM_USERDATA_PATHS:
        self.log(f"Prüfe Userdata-Verzeichnis: {base_path}")
        if os.path.exists(base_path):
          try:
            for user_id in os.listdir(base_path):
              cfg_file = os.path.join(
                  base_path, user_id, "config", "localconfig.vdf"
              )
              if os.path.exists(cfg_file):
                self.log(f"Lese Config-Datei: {cfg_file}")
                try:
                  with open(
                      cfg_file, "r", encoding="utf-8", errors="ignore"
                  ) as config_file:
                    config_data = vdf.load(config_file)
                  steam_apps = (
                      config_data.get("UserLocalConfigStore", {})
                      .get("Software", {})
                      .get("Valve", {})
                      .get("Steam", {})
                      .get("apps", {})
                  )
                  app_ids_from_config = {
                      str(app_id)
                      for app_id in steam_apps
                      if str(app_id).isdigit() and int(app_id) > 0
                  }
                  self.log(
                      f"{len(app_ids_from_config)} AppIDs aus "
                      f"{cfg_file} extrahiert."
                  )
                  app_ids.update(app_ids_from_config)
                except Exception as error:
                  self.log(f"Fehler beim Lesen von {cfg_file}: {error}")
          except Exception as error:
            self.log(f"Fehler beim Scannen von {base_path}: {error}")

      if not app_ids:
        self.log("Keine AppIDs in den Userdata-Konfigurationen gefunden.")
        self.close_loading_dialog()
        self.root.after(
            0,
            lambda: messagebox.showerror(
                "Fehler",
                "Keine lokalen Steam-Nutzerdaten gefunden.\nStelle sicher, dass"
                " Steam gestartet ist.",
            ),
        )
        return

      self.log(
          f"Gesamtanzahl eindeutiger AppIDs in Bibliothek: {len(app_ids)}"
      )
      self.update_loading_progress(15, "Lese lokale Spiel-Manifeste...")
      games_found = {
          app_id: steam_cache[app_id]
          for app_id in app_ids
          if app_id in steam_cache
        }
      self.log(
          f"{len(games_found)} Spiele bereits im Offline-Cache gefunden."
      )

      for steamapps_path in STEAM_APPS_PATHS:
        if os.path.exists(steamapps_path):
          try:
            manifest_files = os.listdir(steamapps_path)
            for filename in manifest_files:
              if filename.startswith("appmanifest_") and filename.endswith(".acf"):
                with open(
                    os.path.join(steamapps_path, filename),
                    "r",
                    encoding="utf-8",
                    errors="ignore",
                ) as manifest_file:
                  manifest_text = manifest_file.read()
                  name_match = re.search(
                      r'"name"\s+"([^"]+)"',
                      manifest_text,
                      re.IGNORECASE,
                  )
                  app_id_match = re.search(
                      r'"appid"\s+"(\d+)"',
                      manifest_text,
                      re.IGNORECASE,
                  )
                  if name_match and app_id_match:
                    app_id = app_id_match.group(1)
                    game_name = name_match.group(1)
                    games_found[app_id] = game_name
                    steam_cache[app_id] = game_name
          except Exception as error:
            self.log(f"Fehler beim Scannen lokaler Manifeste: {error}")

      self.log(
          f"{len(games_found)} Spiele nun aus Cache & lokalen Manifesten"
          " bekannt."
      )

      missing_ids = [
          app_id for app_id in app_ids if app_id not in games_found
      ]
      total_to_fetch = min(len(missing_ids), 150)
      network_error_occurred = False
      unresolved_ids = set(missing_ids)

      if total_to_fetch > 0:
        self.log(
            f"Frage Namen für {total_to_fetch} ungeinstallierte Spiele via Store"
            " API ab..."
        )
        for app_index, app_id in enumerate(missing_ids[:total_to_fetch]):
          progress_percent = 25 + ((app_index + 1) / total_to_fetch) * 70
          self.update_loading_progress(
              progress_percent,
              f"Frage Spieledetails ab "
              f"({app_index + 1}/{total_to_fetch})...",
          )

          for attempt_number in range(2):
            try:
              url = (
                  "https://store.steampowered.com/api/appdetails?"
                  f"appids={aid}&filters=basic"
              )
              req = urllib.request.Request(
                  url, headers={"User-Agent": "Mozilla/5.0"}
              )
              with urllib.request.urlopen(req, timeout=3) as response:
                response_data = json.loads(
                    response.read().decode("utf-8")
                )

              app_data = response_data.get(str(aid), {})
              if app_data.get("success"):
                game_data = app_data.get("data", {})
                game_name = game_data.get("name")
                if game_data.get("type") == "game" and game_name:
                  self.log(
                      f"Store-API Treffer: AppID {aid} -> '{game_name}'"
                  )
                  games_found[str(aid)] = game_name
                  steam_cache[str(aid)] = game_name
              unresolved_ids.discard(aid)
              break
            except (
                urllib.error.URLError,
                urllib.error.HTTPError,
                OSError,
                TimeoutError,
            ) as error:
              if attempt_number == 1:
                self.log(
                    f"Netzwerkfehler bei AppID {aid} nach 2 Versuchen: "
                    f"{error}"
                )
                network_error_occurred = True
              else:
                self.log(
                    f"Netzwerkfehler bei AppID {aid}; erneuter Versuch "
                    f"({attempt_number + 2}/2): {error}"
                )
            except Exception as error:
              self.log(f"Fehler beim Auflösen von AppID {aid}: {error}")
              break
          if network_error_occurred:
            break

      else:
        self.update_loading_progress(95, "Verarbeite Spieleliste...")

      unresolved_count = len(unresolved_ids)

      SteamCacheManager.save_cache(steam_cache, log_func=self.log)
      self.update_loading_progress(100, "Fertig!")
      self.close_loading_dialog()

      new_options = []
      temp_map = {}
      for appid, name in games_found.items():
        if name:
          lower = name.lower()
          if not any(
              x in lower for x in ["proton", "steam", "soundtrack", "demo"]
          ):
            new_options.append({"name": name, "weight": 1})
            temp_map[name] = appid

      def _finish():
        if new_options:
          self.options = sorted(new_options, key=lambda x: x["name"])
          self.steam_games_map = temp_map
          self.update_listbox()
          self.draw_wheel()
          self.log(
              f"Gesamte Bibliothek geladen: {len(self.options)} Spiele bereit."
          )

          if network_error_occurred and unresolved_count > 0:
            messagebox.showwarning(
                "Offline-Modus",
                f"Es wurden {len(self.options)} Spiele"
                f" geladen.\n{unresolved_count} Einträge konnten wegen "
                "eines Netzwerkfehlers nicht aufgelöst werden.",
            )
          else:
            messagebox.showinfo(
                "Erfolg",
                f"Es wurden {len(self.options)} Spiele aus deiner Bibliothek"
                " geladen!",
            )
        else:
          self.log("Keine gültigen Spiele zum Verarbeiten gefunden.")
          messagebox.showwarning(
              "Hinweis", "Keine passenden Spiele in der Bibliothek gefunden."
          )

      self.root.after(0, _finish)
