import math
import random
import tkinter as tk
from tkinter import messagebox

from config import COLOR_TEXT_DARK, WHEEL_COLORS


class WheelDrawingMixin:
  def get_expanded_slices(self) -> list:
      slices = []
      for opt in self.options:
        weight = (
            max(1, opt["weight"]) if self.setting_weights_enabled.get() else 1
        )
        slices.extend([opt["name"]] * weight)
      return slices

  def draw_wheel(self) -> None:
      if self.confetti_running:
        return

      self.canvas.delete("all")
      w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
      if w < 50 or h < 50:
        return

      cx, cy = w / 2, h / 2
      radius = min(cx, cy) - 15
      slices = self.get_expanded_slices()
      num_slices = len(slices)

      if num_slices == 0:
        self.canvas.create_text(
            cx,
            cy,
            text="Keine Optionen vorhanden!",
            font=("Helvetica", 11),
            fill=COLOR_TEXT_MUTED,
        )
        return

      arc_angle = 360 / num_slices

      for i, opt_name in enumerate(slices):
        start_angle = i * arc_angle + self.angle
        color = WHEEL_COLORS[i % len(WHEEL_COLORS)]

        self.canvas.create_arc(
            cx - radius,
            cy - radius,
            cx + radius,
            cy + radius,
            start=start_angle,
            extent=arc_angle,
            fill=color,
            outline="white",
            width=2,
        )

        rad_angle = math.radians(start_angle + arc_angle / 2)
        tx = cx + (radius * 0.65) * math.cos(rad_angle)
        ty = cy - (radius * 0.65) * math.sin(rad_angle)
        display_text = (
            opt_name if len(opt_name) <= 12 else opt_name[:10] + "..."
        )

        self.canvas.create_text(
            tx, ty, text=display_text, font=("Helvetica", 10, "bold"), fill="white"
        )

      self.canvas.create_polygon(
          cx - 10, 2, cx + 10, 2, cx, 22, fill=COLOR_TEXT_DARK
      )

  def spin_wheel(self) -> None:
      if self.is_spinning or not self.options:
        self.log("Drehen abgebrochen: Bereits am Drehen oder Liste leer.")
        return
      self.is_spinning = True

      total_spin = 360 * 5 + random.uniform(0, 360)
      start_angle = self.angle
      target_angle = start_angle + total_spin
      duration_ms = 3000
      frames = 50
      delay_ms = duration_ms // frames
      frame_count = [0]
      last_sector = -1

      self.log(
          f"Spin gestartet! Startwinkel: {start_angle:.2f}°, Zielwinkel:"
          f" {target_angle:.2f}° (Gesamtdrehung: {total_spin:.2f}°)"
      )

      def animate():
        nonlocal last_sector
        if frame_count[0] < frames:
          t = frame_count[0] / frames
          ease_out = 1 - pow(1 - t, 3)
          self.angle = start_angle + total_spin * ease_out

          slices = self.get_expanded_slices()
          if slices:
            current_sector = int(
                (self.angle % 360) // (360 / len(slices))
            )
            if current_sector != last_sector:
              self.play_click_sound()
              last_sector = current_sector

          self.draw_wheel()
          frame_count[0] += 1
          self.root.after(delay_ms, animate)
        else:
          self.angle = target_angle % 360
          self.is_spinning = False
          self.draw_wheel()

          slices = self.get_expanded_slices()
          num_slices = len(slices)
          arc_angle = 360 / num_slices
          hit_angle = (90 - (self.angle % 360)) % 360
          winner_index = int(hit_angle // arc_angle) % num_slices
          winner = slices[winner_index]

          self.log(
              f"Spin beendet. Endwinkel: {self.angle:.2f}°. Gewinner:"
              f" '{winner}'"
          )
          self.play_win_sound()
          self.start_confetti()

          self.history[winner] = self.history.get(winner, 0) + 1

          if self.setting_auto_remove.get():
            self.log(
                f"Ausschluss-Modus aktiv: Entferne Gewinner '{winner}' aus der"
                " Liste."
            )
            self.options = [o for o in self.options if o["name"] != winner]
            if winner in self.steam_games_map:
              del self.steam_games_map[winner]
            self.update_listbox()

          self.show_result_dialog(winner)

      animate()

  def start_confetti(self) -> None:
      self.log("Starte Konfetti-Partikelanimation...")
      w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
      cx, cy = w / 2, h / 2

      self.confetti_particles = []
      for _ in range(80):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 10)
        self.confetti_particles.append({
            "x": cx,
            "y": cy,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed - 3,
            "color": random.choice(WHEEL_COLORS + ["#FFFFFF"]),
            "size": random.randint(4, 8),
        })

      self.confetti_running = True
      self.animate_confetti()

  def animate_confetti(self) -> None:
      if not self.confetti_running:
        return

      self.canvas.delete("all")
      h = self.canvas.winfo_height()
      self.draw_wheel_background_only()

      active_particles = []
      for p in self.confetti_particles:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += 0.4

        self.canvas.create_rectangle(
            p["x"],
            p["y"],
            p["x"] + p["size"],
            p["y"] + p["size"],
            fill=p["color"],
            outline="",
        )

        if p["y"] < h:
          active_particles.append(p)

      self.confetti_particles = active_particles
      if self.confetti_particles:
        self.root.after(30, self.animate_confetti)
      else:
        self.confetti_running = False
        self.log("Konfetti-Animation beendet.")
        self.draw_wheel()

  def draw_wheel_background_only(self) -> None:
      w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
      cx, cy = w / 2, h / 2
      radius = min(cx, cy) - 15
      slices = self.get_expanded_slices()
      num_slices = len(slices)
      if num_slices == 0:
        return

      arc_angle = 360 / num_slices
      for i in range(num_slices):
        start_angle = i * arc_angle + self.angle
        self.canvas.create_arc(
            cx - radius,
            cy - radius,
            cx + radius,
            cy + radius,
            start=start_angle,
            extent=arc_angle,
            fill=WHEEL_COLORS[i % len(WHEEL_COLORS)],
            outline="white",
            width=2,
        )
      self.canvas.create_polygon(
          cx - 10, 2, cx + 10, 2, cx, 22, fill=COLOR_TEXT_DARK
      )
