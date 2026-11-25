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

      x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 190
      y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 80
      self.loading_dialog.geometry(f"+{x}+{y}")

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
      for p in STEAM_APPS_PATHS:
        self.log(f"Prüfe lokalen Steamapps-Pfad: {p}")
        if os.path.exists(p):
          steamapps_path = p
          self.log(f"Gültiger Steamapps-Pfad gefunden: {p}")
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
        files = os.listdir(steamapps_path)
        self.log(f"Analysiere {len(files)} Dateien in {steamapps_path}...")
        for f in files:
          if f.startswith("appmanifest_") and f.endswith(".acf"):
            filepath = os.path.join(steamapps_path, f)
            with open(filepath, "r", encoding="utf-8", errors="ignore") as file:
              content = file.read()
              name_m = re.search(r'"name"\s+"([^"]+)"', content, re.IGNORECASE)
              id_m = re.search(r'"appid"\s+"(\d+)"', content, re.IGNORECASE)

              if name_m and id_m:
                game_name, appid = name_m.group(1), id_m.group(1)
                lower_name = game_name.lower()
                if any(
                    x in lower_name for x in ["proton", "steam", "soundtrack"]
                ):
                  self.log(
                      f"Gefiltert (System/Soundtrack): {game_name} (AppID:"
                      f" {appid})"
                  )
                  continue

                self.log(
                    f"Lokal installiertes Spiel gefunden: '{game_name}' (AppID:"
                    f" {appid})"
                )
                games.append(game_name)
                temp_map[game_name] = appid
                cache[appid] = game_name
      except Exception as e:
        self.log(f"Fehler beim Lesen der manifest-Dateien: {e}")
        messagebox.showerror(
            "Fehler", f"Fehler beim Lesen der Steam-Dateien:\n{str(e)}"
        )
        return

      SteamCacheManager.save_cache(cache, log_func=self.log)

      if games:
        self.options = [
            {"name": g, "weight": 1} for g in sorted(list(set(games)))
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
                  ) as f:
                    config_data = vdf.load(f)
                  steam_apps = (
                      config_data.get("UserLocalConfigStore", {})
                      .get("Software", {})
                      .get("Valve", {})
                      .get("Steam", {})
                      .get("apps", {})
                  )
                  ids = {
                      str(app_id)
                      for app_id in steam_apps
                      if str(app_id).isdigit() and int(app_id) > 0
                  }
                  self.log(f"{len(ids)} AppIDs aus {cfg_file} extrahiert.")
                  app_ids.update(ids)
                except Exception as e:
                  self.log(f"Fehler beim Lesen von {cfg_file}: {e}")
          except Exception as e:
            self.log(f"Fehler beim Scannen von {base_path}: {e}")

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
          aid: steam_cache[aid] for aid in app_ids if aid in steam_cache
      }
      self.log(
          f"{len(games_found)} Spiele bereits im Offline-Cache gefunden."
      )

      for p in STEAM_APPS_PATHS:
        if os.path.exists(p):
          try:
            for f in os.listdir(p):
              if f.startswith("appmanifest_") and f.endswith(".acf"):
                with open(
                    os.path.join(p, f), "r", encoding="utf-8", errors="ignore"
                ) as file:
                  content = file.read()
                  nm = re.search(r'"name"\s+"([^"]+)"', content, re.IGNORECASE)
                  im = re.search(r'"appid"\s+"(\d+)"', content, re.IGNORECASE)
                  if nm and im:
                    aid, gname = im.group(1), nm.group(1)
                    games_found[aid] = gname
                    steam_cache[aid] = gname
          except Exception as e:
            self.log(f"Fehler beim Scannen lokaler Manifeste: {e}")

      self.log(
          f"{len(games_found)} Spiele nun aus Cache & lokalen Manifesten"
          " bekannt."
      )

      missing_ids = [aid for aid in app_ids if aid not in games_found]
      total_to_fetch = min(len(missing_ids), 150)
      network_error_occurred = False
      unresolved_ids = set(missing_ids)

      if total_to_fetch > 0:
        self.log(
            f"Frage Namen für {total_to_fetch} ungeinstallierte Spiele via Store"
            " API ab..."
        )
        for index, aid in enumerate(missing_ids[:total_to_fetch]):
          pct = 25 + ((index + 1) / total_to_fetch) * 70
          self.update_loading_progress(
              pct,
              f"Frage Spieledetails ab ({index + 1}/{total_to_fetch})...",
          )

          for attempt in range(2):
            try:
              url = f"https://store.steampowered.com/api/appdetails?appids={aid}&filters=basic"
              req = urllib.request.Request(
                  url, headers={"User-Agent": "Mozilla/5.0"}
              )
              with urllib.request.urlopen(req, timeout=3) as resp:
                res_json = json.loads(resp.read().decode("utf-8"))

              app_data = res_json.get(str(aid), {})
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
            ) as e:
              if attempt == 1:
                self.log(
                    f"Netzwerkfehler bei AppID {aid} nach 2 Versuchen: {e}"
                )
                network_error_occurred = True
              else:
                self.log(
                    f"Netzwerkfehler bei AppID {aid}; erneuter Versuch "
                    f"({attempt + 2}/2): {e}"
                )
            except Exception as e:
              self.log(f"Fehler beim Auflösen von AppID {aid}: {e}")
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
