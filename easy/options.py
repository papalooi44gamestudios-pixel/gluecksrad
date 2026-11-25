import json
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog


class OptionsMixin:
  def update_listbox(self) -> None:
      self.log("Aktualisiere Listbox-Anzeige...")
      self.listbox.delete(0, tk.END)
      for option in self.options:
        display_text = (
        f"{option['name']} (Gewicht: {option['weight']})"
        if self.setting_weights_enabled.get() and option["weight"] > 1
        else option["name"]
        )
        self.listbox.insert(tk.END, display_text)

  def add_option(self) -> None:
      val = self.entry.get().strip()
      if val and val != "Neue Option...":
        self.log(f"Füge neue Option hinzu: '{val}'")
        self.options.append({"name": val, "weight": 1})
        self.entry.delete(0, tk.END)
        self.update_listbox()
        self.draw_wheel()

  def edit_option(self) -> None:
      selection = self.listbox.curselection()
      if not selection:
        messagebox.showwarning(
            "Hinweis",
            "Bitte wähle eine Option in der Liste aus, die du bearbeiten"
            " möchtest.",
        )
        return

      index = selection[0]
      current_opt = self.options[index]

      new_name = simpledialog.askstring(
          "Option bearbeiten",
          "Neuen Namen eingeben:",
          initialvalue=current_opt["name"],
      )
      if new_name:
        new_name = new_name.strip()
        if new_name:
          new_weight_str = simpledialog.askstring(
              "Gewichtung",
              "Gewichtung (ganze Zahl >= 1):",
              initialvalue=str(current_opt["weight"]),
          )
          try:
            new_weight = max(1, int(new_weight_str)) if new_weight_str else 1
          except ValueError:
            new_weight = 1

          old_name = current_opt["name"]
          self.log(
              f"Bearbeite Option Index {index}: '{old_name}' -> '{new_name}'"
              f" (Gewicht: {new_weight})"
          )
          self.options[index] = {"name": new_name, "weight": new_weight}

          if old_name in self.steam_games_map:
            self.steam_games_map[new_name] = self.steam_games_map.pop(old_name)

          self.update_listbox()
          self.draw_wheel()
          self.listbox.selection_set(index)

  def delete_option(self) -> None:
      selection = self.listbox.curselection()
      if not selection:
        messagebox.showwarning(
            "Hinweis",
            "Bitte wähle eine Option in der Liste aus, die du löschen willst.",
        )
        return

      if len(self.options) <= 1:
        messagebox.showwarning(
            "Achtung", "Du musst mindestens eine Option behalten!"
        )
        return

      index = selection[0]
      removed_opt = self.options[index]
      self.log(f"Lösche Option Index {index}: '{removed_opt['name']}'")
      del self.options[index]

      if removed_opt["name"] in self.steam_games_map:
        del self.steam_games_map[removed_opt["name"]]

      self.update_listbox()
      self.draw_wheel()

  def clear_all_options(self) -> None:
      if not self.options:
        return
      if messagebox.askyesno(
          "Alles löschen", "Möchtest du wirklich alle Optionen entfernen?"
      ):
        self.log("Lösche ALLE Optionen aus der Liste.")
        self.options = []
        self.steam_games_map = {}
        self.update_listbox()
        self.draw_wheel()

  def export_json(self) -> None:
      self.log("Starte JSON-Export...")
      file_path = filedialog.asksaveasfilename(
          defaultextension=".json",
          filetypes=[("JSON Dateien", "*.json"), ("Alle Dateien", "*.*")],
      )
      if file_path:
        try:
          export_data = {"options": self.options, "steam_map": self.steam_games_map}
          with open(file_path, "w", encoding="utf-8") as json_file:
            json.dump(export_data, json_file, ensure_ascii=False, indent=4)
          self.log(f"Export erfolgreich gespeichert in: {file_path}")
          messagebox.showinfo("Erfolg", "Liste erfolgreich exportiert.")
        except Exception as error:
          self.log(f"Fehler beim Exportieren: {error}")
          messagebox.showerror("Fehler", f"Export fehlgeschlagen:\n{str(error)}")

  def import_json(self) -> None:
      self.log("Starte JSON-Import...")
      file_path = filedialog.askopenfilename(
          filetypes=[("JSON Dateien", "*.json"), ("Alle Dateien", "*.*")]
      )
      if file_path:
        try:
          with open(file_path, "r", encoding="utf-8") as json_file:
            imported_data = json.load(json_file)
            if isinstance(imported_data, dict) and "options" in imported_data:
              self.options = imported_data["options"]
              self.steam_games_map = imported_data.get("steam_map", {})
            elif isinstance(imported_data, list):
              self.options = [
                  {"name": item, "weight": 1} for item in imported_data
              ]
            self.update_listbox()
            self.draw_wheel()
            self.log(
                f"Import erfolgreich ({len(self.options)} Elemente geladen)."
            )
            messagebox.showinfo("Erfolg", "Liste erfolgreich importiert.")
        except Exception as error:
          self.log(f"Fehler beim Importieren: {error}")
          messagebox.showerror("Fehler", f"Import fehlgeschlagen:\n{str(error)}")
