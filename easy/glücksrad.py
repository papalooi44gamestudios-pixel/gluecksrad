import sys
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from config import (
    APP_TITLE, COLOR_BG_APP, COLOR_BG_CARD, COLOR_TEXT_DARK,
    COLOR_TEXT_MUTED, MIN_WINDOW_SIZE, WINDOW_SIZE, WHEEL_COLORS,
)
from dialogs import DialogsMixin
from options import OptionsMixin
from sound import SoundMixin
from steam import SteamMixin
from wheel_drawing import WheelDrawingMixin


class WheelApp(DialogsMixin, OptionsMixin, SoundMixin, SteamMixin, WheelDrawingMixin):
  def __init__(self, root: tk.Tk):
    self.root = root
    self.debug_mode = "--debug" in sys.argv

    if self.debug_mode:
      self.log("Debug-Modus ist AKTIV. Ausführliches Logging eingeschaltet.")

    # Haupt-Datenstrukturen
    self.options = [
        {"name": "Option 1", "weight": 1},
        {"name": "Option 2", "weight": 1},
        {"name": "Option 3", "weight": 1},
        {"name": "Option 4", "weight": 1},
        {"name": "Option 5", "weight": 1},
    ]
    self.steam_games_map = {}
    self.history = {}

    # Status-Variablen für Rad-Animation
    self.angle = 0
    self.is_spinning = False
    self.last_canvas_width = 0
    self.last_canvas_height = 0

    # Konfetti-Animation
    self.confetti_particles = []
    self.confetti_running = False

    # Ladefenster-Referenzen
    self.loading_dialog = None
    self.progress_bar = None
    self.progress_label = None

    # Einstellungen
    self.setting_auto_remove = tk.BooleanVar(value=False)
    self.setting_weights_enabled = tk.BooleanVar(value=True)
    self.setting_sound = tk.BooleanVar(value=True)

    # Lautstärke
    self.volume_spin = tk.IntVar(value=50)
    self.volume_win = tk.IntVar(value=80)

    self.log("Hauptfenster wird konfiguriert...")
    self._setup_main_window()
    self.log("Erstelle Hauptmenü...")
    self._build_menu()
    self.log("Erstelle GUI-Layout und Elemente...")
    self._build_ui_layout()
    self.log("Anwendungsinitialisierung abgeschlossen.")

  def log(self, message: str) -> None:
    """Gibt Konsolenmeldungen aus, wenn der --debug Parameter aktiv ist."""
    if self.debug_mode:
      print(f"[DEBUG] {message}")

  def _setup_main_window(self) -> None:
    self.root.title(APP_TITLE)
    self.root.geometry(WINDOW_SIZE)
    self.root.minsize(*MIN_WINDOW_SIZE)
    self.root.configure(bg=COLOR_BG_APP)

  def _build_menu(self) -> None:
    menubar = tk.Menu(self.root)

    # Menü: Einstellungen
    settings_menu = tk.Menu(menubar, tearoff=0)
    settings_menu.add_checkbutton(
        label="Ausschluss-Modus (Gewinner sofort löschen)",
        variable=self.setting_auto_remove,
        command=lambda: self.log(
            f"Ausschluss-Modus geändert auf: {self.setting_auto_remove.get()}"
        ),
    )
    settings_menu.add_checkbutton(
        label="Gewichtung im Rad aktivieren",
        variable=self.setting_weights_enabled,
        command=self._on_toggle_weights,
    )
    settings_menu.add_checkbutton(
        label="Sound generell aktivieren",
        variable=self.setting_sound,
        command=lambda: self.log(
            f"Sound aktiviert: {self.setting_sound.get()}"
        ),
    )
    menubar.add_cascade(label="Einstellungen", menu=settings_menu)

    # Menü: Datei
    data_menu = tk.Menu(menubar, tearoff=0)
    data_menu.add_command(
        label="Liste exportieren (JSON)", command=self.export_json
    )
    data_menu.add_command(
        label="Liste importieren (JSON)", command=self.import_json
    )
    menubar.add_cascade(label="Datei", menu=data_menu)

    # Menü: Statistik
    stats_menu = tk.Menu(menubar, tearoff=0)
    stats_menu.add_command(
        label="Historie anzeigen", command=self.show_history_dialog
    )
    menubar.add_cascade(label="Statistik", menu=stats_menu)

    self.root.config(menu=menubar)

  def _build_ui_layout(self) -> None:
    left_frame = tk.Frame(self.root, bg=COLOR_BG_APP)
    left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20, pady=20)

    right_frame = tk.Frame(self.root, bg=COLOR_BG_CARD, bd=1, relief=tk.SOLID)
    right_frame.pack(
        side=tk.RIGHT, fill=tk.Y, expand=False, padx=20, pady=20, ipadx=10
    )

    self._build_wheel_section(left_frame)
    self._build_control_section(right_frame)

  def _build_wheel_section(self, parent: tk.Frame) -> None:
    tk.Label(
        parent,
        text="Dein Glücksrad",
        font=("Helvetica", 18, "bold"),
        bg=COLOR_BG_APP,
        fg=COLOR_TEXT_DARK,
    ).pack(pady=10)

    self.canvas = tk.Canvas(parent, bg=COLOR_BG_APP, highlightthickness=0)
    self.canvas.pack(fill=tk.BOTH, expand=True, pady=10)
    self.canvas.bind("<Configure>", self._on_canvas_resize)

    tk.Button(
        parent,
        text="DREHEN!",
        font=("Helvetica", 14, "bold"),
        command=self.spin_wheel,
        bg="#2196F3",
        fg="white",
        relief=tk.FLAT,
        padx=20,
        pady=8,
    ).pack(pady=15)

  def _build_control_section(self, parent: tk.Frame) -> None:
    tk.Label(
        parent,
        text="Optionen verwalten",
        font=("Helvetica", 14, "bold"),
        bg=COLOR_BG_CARD,
        fg=COLOR_TEXT_DARK,
    ).pack(pady=10)

    # Steam-Import Buttons
    tk.Button(
        parent,
        text="Lokal installierte Spiele",
        font=("Helvetica", 10, "bold"),
        command=self.load_steam_games_local,
        bg="#1b2838",
        fg="white",
        relief=tk.FLAT,
        pady=5,
    ).pack(fill=tk.X, padx=10, pady=(0, 4))

    tk.Button(
        parent,
        text="Gesamte Steam-Bibliothek",
        font=("Helvetica", 10, "bold"),
        command=self.load_steam_library_online,
        bg="#2a475e",
        fg="white",
        relief=tk.FLAT,
        pady=5,
    ).pack(fill=tk.X, padx=10, pady=(0, 10))

    # Optionen-Listbox
    list_container = tk.Frame(parent, bg=COLOR_BG_CARD)
    list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    self.listbox = tk.Listbox(
        list_container, font=("Helvetica", 11), selectmode=tk.SINGLE, height=8
    )
    scrollbar = tk.Scrollbar(
        list_container, orient=tk.VERTICAL, command=self.listbox.yview
    )
    self.listbox.configure(yscrollcommand=scrollbar.set)
    self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    self.listbox.bind("<Double-Button-1>", lambda e: self.edit_option())
    self.update_listbox()

    # Bearbeiten & Löschen Buttons
    btn_box = tk.Frame(parent, bg=COLOR_BG_CARD)
    btn_box.pack(fill=tk.X, padx=10, pady=5)

    tk.Button(
        btn_box,
        text="Bearbeiten",
        font=("Helvetica", 10),
        command=self.edit_option,
        bg="#FF9800",
        fg="white",
        relief=tk.FLAT,
        pady=4,
    ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

    tk.Button(
        btn_box,
        text="Löschen",
        font=("Helvetica", 10),
        command=self.delete_option,
        bg="#F44336",
        fg="white",
        relief=tk.FLAT,
        pady=4,
    ).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

    tk.Button(
        parent,
        text="Alles löschen",
        font=("Helvetica", 10, "bold"),
        command=self.clear_all_options,
        bg="#D32F2F",
        fg="white",
        relief=tk.FLAT,
        pady=4,
    ).pack(fill=tk.X, padx=10, pady=(0, 5))

    # Eingabe für neue Option
    add_frame = tk.Frame(parent, bg=COLOR_BG_CARD)
    add_frame.pack(fill=tk.X, padx=10, pady=5)

    self.entry = tk.Entry(add_frame, font=("Helvetica", 11))
    self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    self.entry.insert(0, "Neue Option...")
    self.entry.bind(
        "<FocusIn>",
        lambda e: self.entry.delete(0, tk.END)
        if self.entry.get() == "Neue Option..."
        else None,
    )
    self.entry.bind("<Return>", lambda e: self.add_option())

    tk.Button(
        add_frame,
        text="Hinzufügen",
        font=("Helvetica", 10, "bold"),
        command=self.add_option,
        bg="#4CAF50",
        fg="white",
        relief=tk.FLAT,
    ).pack(side=tk.RIGHT)

    self._build_volume_section(parent)

  def _build_volume_section(self, parent: tk.Frame) -> None:
    vol_frame = tk.LabelFrame(
        parent,
        text=" Lautstärke-Regler ",
        font=("Helvetica", 10, "bold"),
        bg=COLOR_BG_CARD,
        fg=COLOR_TEXT_DARK,
    )
    vol_frame.pack(fill=tk.X, padx=10, pady=10, ipadx=5, ipady=5)

    tk.Label(
        vol_frame,
        text="Spinning-Sound:",
        font=("Helvetica", 9),
        bg=COLOR_BG_CARD,
        anchor="w",
    ).pack(fill=tk.X, padx=5)
    ttk.Scale(
        vol_frame,
        from_=0,
        to=100,
        orient=tk.HORIZONTAL,
        variable=self.volume_spin,
        command=lambda v: self.log(
            f"Lautstärke Dreh-Sound geändert auf: {int(float(v))}%"
        ),
    ).pack(fill=tk.X, padx=5, pady=(0, 5))

    tk.Label(
        vol_frame,
        text="Winning-Sound:",
        font=("Helvetica", 9),
        bg=COLOR_BG_CARD,
        anchor="w",
    ).pack(fill=tk.X, padx=5)
    ttk.Scale(
        vol_frame,
        from_=0,
        to=100,
        orient=tk.HORIZONTAL,
        variable=self.volume_win,
        command=lambda v: self.log(
            f"Lautstärke Gewinn-Sound geändert auf: {int(float(v))}%"
        ),
    ).pack(fill=tk.X, padx=5, pady=(0, 5))

  def _on_toggle_weights(self) -> None:
    self.log(
        f"Gewichtung im Rad geändert auf: {self.setting_weights_enabled.get()}"
    )
    self.update_listbox()
    self.draw_wheel()

  def _on_canvas_resize(self, event: tk.Event) -> None:
    if (
        event.width > 50
        and event.height > 50
        and (
            event.width != self.last_canvas_width
            or event.height != self.last_canvas_height
        )
    ):
      self.last_canvas_width = event.width
      self.last_canvas_height = event.height
      self.log(f"Canvas skaliert: B={event.width}px, H={event.height}px")
      self.draw_wheel()


if __name__ == "__main__":
  root = tk.Tk()
  app = WheelApp(root)
  root.mainloop()
