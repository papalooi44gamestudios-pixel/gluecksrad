import math
import random
import tkinter as tk
from tkinter import messagebox

from config import COLOR_TEXT_DARK, WHEEL_COLORS


class WheelDrawingMixin:
  def get_expanded_slices(self) -> list:
      slices = []
      for option in self.options:
        weight = (
            max(1, option["weight"])
            if self.setting_weights_enabled.get()
            else 1
        )
        slices.extend([option["name"]] * weight)
      return slices

  def draw_wheel(self) -> None:
      if self.confetti_running:
        return

      self.canvas.delete("all")
      canvas_width = self.canvas.winfo_width()
      canvas_height = self.canvas.winfo_height()
      if canvas_width < 50 or canvas_height < 50:
        return

      center_x = canvas_width / 2
      center_y = canvas_height / 2
      radius = min(center_x, center_y) - 15
      slices = self.get_expanded_slices()
      slice_count = len(slices)

      if slice_count == 0:
        self.canvas.create_text(
            center_x,
            center_y,
            text="Keine Optionen vorhanden!",
            font=("Helvetica", 11),
            fill=COLOR_TEXT_MUTED,
        )
        return

      arc_angle = 360 / slice_count

      for slice_index, option_name in enumerate(slices):
        start_angle = slice_index * arc_angle + self.angle
        color = WHEEL_COLORS[slice_index % len(WHEEL_COLORS)]

        self.canvas.create_arc(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            start=start_angle,
            extent=arc_angle,
            fill=color,
            outline="white",
            width=2,
        )

        label_angle = math.radians(start_angle + arc_angle / 2)
        text_x = center_x + (radius * 0.65) * math.cos(label_angle)
        text_y = center_y - (radius * 0.65) * math.sin(label_angle)
        display_text = (
          option_name
          if len(option_name) <= 12
          else option_name[:10] + "..."
        )

        self.canvas.create_text(
          text_x,
          text_y,
          text=display_text,
          font=("Helvetica", 10, "bold"),
          fill="white",
        )

      self.canvas.create_polygon(
          center_x - 10,
          2,
          center_x + 10,
          2,
          center_x,
          22,
          fill=COLOR_TEXT_DARK,
      )

  def spin_wheel(self) -> None:
      if self.is_spinning or not self.options:
        self.log("Drehen abgebrochen: Bereits am Drehen oder Liste leer.")
        return
      self.is_spinning = True

      total_rotation = 360 * 5 + random.uniform(0, 360)
      start_angle = self.angle
      target_angle = start_angle + total_rotation
      duration_ms = 3000
      frames = 50
      delay_ms = duration_ms // frames
      frame_number = [0]
      last_sector = -1

      self.log(
          f"Spin gestartet! Startwinkel: {start_angle:.2f}°, Zielwinkel:"
          f" {target_angle:.2f}° (Gesamtdrehung: {total_spin:.2f}°)"
      )

      def animate():
        nonlocal last_sector
        if frame_number[0] < frames:
          progress = frame_number[0] / frames
          ease_out = 1 - pow(1 - progress, 3)
          self.angle = start_angle + total_rotation * ease_out

          expanded_options = self.get_expanded_slices()
          if expanded_options:
            current_sector = int(
                (self.angle % 360) // (360 / len(expanded_options))
            )
            if current_sector != last_sector:
              self.play_click_sound()
              last_sector = current_sector

          self.draw_wheel()
          frame_number[0] += 1
          self.root.after(delay_ms, animate)
        else:
          self.angle = target_angle % 360
          self.is_spinning = False
          self.draw_wheel()

          expanded_options = self.get_expanded_slices()
          slice_count = len(expanded_options)
          arc_angle = 360 / slice_count
          hit_angle = (90 - (self.angle % 360)) % 360
          winner_index = int(hit_angle // arc_angle) % slice_count
          winner = expanded_options[winner_index]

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
            self.options = [
              option for option in self.options if option["name"] != winner
            ]
            if winner in self.steam_games_map:
              del self.steam_games_map[winner]
            self.update_listbox()

          self.show_result_dialog(winner)

      animate()

  def start_confetti(self) -> None:
      self.log("Starte Konfetti-Partikelanimation...")
      canvas_width = self.canvas.winfo_width()
      canvas_height = self.canvas.winfo_height()
      center_x = canvas_width / 2
      center_y = canvas_height / 2

      self.confetti_particles = []
      for _ in range(80):
        particle_angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 10)
        self.confetti_particles.append({
            "x": center_x,
            "y": center_y,
            "vx": math.cos(particle_angle) * speed,
            "vy": math.sin(particle_angle) * speed - 3,
            "color": random.choice(WHEEL_COLORS + ["#FFFFFF"]),
            "size": random.randint(4, 8),
        })

      self.confetti_running = True
      self.animate_confetti()

  def animate_confetti(self) -> None:
      if not self.confetti_running:
        return

      self.canvas.delete("all")
      canvas_height = self.canvas.winfo_height()
      self.draw_wheel_background_only()

      active_particles = []
      for particle in self.confetti_particles:
        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]
        particle["vy"] += 0.4

        self.canvas.create_rectangle(
            particle["x"],
            particle["y"],
            particle["x"] + particle["size"],
            particle["y"] + particle["size"],
            fill=particle["color"],
            outline="",
        )

        if particle["y"] < canvas_height:
          active_particles.append(particle)

      self.confetti_particles = active_particles
      if self.confetti_particles:
        self.root.after(30, self.animate_confetti)
      else:
        self.confetti_running = False
        self.log("Konfetti-Animation beendet.")
        self.draw_wheel()

  def draw_wheel_background_only(self) -> None:
      canvas_width = self.canvas.winfo_width()
      canvas_height = self.canvas.winfo_height()
      center_x = canvas_width / 2
      center_y = canvas_height / 2
      radius = min(center_x, center_y) - 15
      slices = self.get_expanded_slices()
      slice_count = len(slices)
      if slice_count == 0:
        return

      arc_angle = 360 / slice_count
      for slice_index in range(slice_count):
        start_angle = slice_index * arc_angle + self.angle
        self.canvas.create_arc(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            start=start_angle,
            extent=arc_angle,
            fill=WHEEL_COLORS[slice_index % len(WHEEL_COLORS)],
            outline="white",
            width=2,
        )
      self.canvas.create_polygon(
          center_x - 10,
          2,
          center_x + 10,
          2,
          center_x,
          22,
          fill=COLOR_TEXT_DARK,
      )
