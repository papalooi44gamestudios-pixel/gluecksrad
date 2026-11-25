import subprocess
import tkinter as tk
from tkinter import messagebox

from config import COLOR_BG_CARD, COLOR_TEXT_DARK, COLOR_TEXT_MUTED


class DialogsMixin:
  def show_result_dialog(self, winner: str) -> None:
      self.log(f"Öffne Ergebnis-Dialog für Gewinner: '{winner}'")
      dialog = tk.Toplevel(self.root)
      dialog.title("Ergebnis")
      dialog.geometry("380x280")
      dialog.configure(bg=COLOR_BG_CARD)
      dialog.transient(self.root)
      dialog.grab_set()

      window_x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 190
      window_y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 140
      dialog.geometry(f"+{window_x}+{window_y}")

      tk.Label(
          dialog,
          text="Gewonnen hat:",
          font=("Helvetica", 11),
          bg=COLOR_BG_CARD,
          fg=COLOR_TEXT_MUTED,
      ).pack(pady=(15, 0))
      tk.Label(
          dialog,
          text=winner,
          font=("Helvetica", 14, "bold"),
          bg=COLOR_BG_CARD,
          fg=COLOR_TEXT_DARK,
          wraplength=340,
      ).pack(pady=5)

      btn_frame = tk.Frame(dialog, bg=COLOR_BG_CARD)
      btn_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

      def action_spin():
        self.log("Ergebnis-Aktion: Nochmal rollen")
        dialog.destroy()
        self.spin_wheel()

      tk.Button(
          btn_frame,
          text="Nochmal rollen",
          font=("Helvetica", 10),
          command=action_spin,
          bg="#2196F3",
          fg="white",
          relief=tk.FLAT,
      ).pack(fill=tk.X, pady=3)

      if winner in self.steam_games_map:

        def action_launch():
          dialog.destroy()
          app_id = self.steam_games_map.get(winner)
          if app_id:
            self.log(
                f"Starte Steam-Spiel via Protokoll: steam://run/{app_id} ({winner})"
            )
            try:
              subprocess.Popen(["steam", f"steam://run/{app_id}"])
            except Exception as error:
              self.log(f"Fehler beim Starten von Steam: {error}")
              messagebox.showerror(
                  "Fehler", f"Steam-Start fehlgeschlagen: {error}"
              )

        tk.Button(
            btn_frame,
            text="Spiel starten (Steam)",
            font=("Helvetica", 10, "bold"),
            command=action_launch,
            bg="#1b2838",
            fg="white",
            relief=tk.FLAT,
        ).pack(fill=tk.X, pady=3)

      if not self.setting_auto_remove.get():

        def action_remove():
          self.log(
              f"Ergebnis-Aktion: Gewinner '{winner}' manuell entfernen"
          )
          if len(self.options) <= 1:
            messagebox.showwarning(
                "Achtung", "Du musst mindestens eine Option behalten!"
            )
            dialog.destroy()
            return
            self.options = [
              option for option in self.options if option["name"] != winner
            ]
          if winner in self.steam_games_map:
            del self.steam_games_map[winner]
          self.update_listbox()
          self.draw_wheel()
          dialog.destroy()

        tk.Button(
            btn_frame,
            text="Option entfernen",
            font=("Helvetica", 10),
            command=action_remove,
            bg="#F44336",
            fg="white",
            relief=tk.FLAT,
        ).pack(fill=tk.X, pady=3)

      def action_close():
        self.log("Ergebnis-Dialog geschlossen (Nichts tun).")
        dialog.destroy()

      tk.Button(
          btn_frame,
          text="Nichts tun",
          font=("Helvetica", 10),
          command=action_close,
          bg="#e0e0e0",
          fg=COLOR_TEXT_DARK,
          relief=tk.FLAT,
      ).pack(fill=tk.X, pady=3)

  def show_history_dialog(self) -> None:
      self.log("Öffne Historie/Statistik-Fenster...")
      hist_dialog = tk.Toplevel(self.root)
      hist_dialog.title("Historie / Statistik")
      hist_dialog.geometry("350x300")
      hist_dialog.configure(bg=COLOR_BG_CARD)
      hist_dialog.transient(self.root)

      tk.Label(
          hist_dialog,
          text="Bisherige Gewinner:",
          font=("Helvetica", 12, "bold"),
          bg=COLOR_BG_CARD,
          fg=COLOR_TEXT_DARK,
      ).pack(pady=10)

      text_box = tk.Text(
          hist_dialog, font=("Helvetica", 10), bg="#f9f9f9", bd=1, relief=tk.SOLID
      )
      text_box.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

      if not self.history:
        text_box.insert(tk.END, "Bisher wurde noch nicht gedreht.")
      else:
        for name, count in sorted(
          self.history.items(), key=lambda history_entry: history_entry[1], reverse=True
        ):
          text_box.insert(tk.END, f"{name}: {count}x gewonnen\n")
      text_box.config(state=tk.DISABLED)
