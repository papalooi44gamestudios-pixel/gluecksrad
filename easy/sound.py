import os
import subprocess
import threading

from config import SCRIPT_DIR, WIN_SOUND_PATH


class SoundMixin:
  def play_click_sound(self) -> None:
      if not self.setting_sound.get():
        return
      volume = self.volume_spin.get()
      if volume <= 0:
        return
      try:
        self.root.bell()
      except Exception as error:
        self.log(f"System-Bell konnte nicht abgespielt werden: {error}")

  def play_win_sound(self) -> None:
      if not self.setting_sound.get():
        self.log("Sound ist deaktiviert. win.wav wird übersprungen.")
        return
      volume = self.volume_win.get()
      if volume <= 0:
        self.log("Gewinn-Lautstärke steht auf 0%. win.wav wird übersprungen.")
        return

      if os.path.exists(WIN_SOUND_PATH):
        try:
          ffplay_volume = str(volume)
          paplay_volume = str(int(volume * 655.36))
          self.log(
              f"Spiele Gewinn-Sound '{WIN_SOUND_PATH}' (Lautstärke: {volume}%)..."
          )

          players = [
              [
                  "ffplay",
                  "-nodisp",
                  "-autoexit",
                  "-loglevel",
                  "quiet",
                  "-volume",
                    ffplay_volume,
              ],
                  ["paplay", "--volume=" + paplay_volume],
              ["aplay", "-q"],
          ]

          for player_cmd in players:
            try:
              self.log(f"Versuche Audio-Player: {player_cmd[0]}")
              subprocess.Popen(player_cmd + [WIN_SOUND_PATH])
              break
            except FileNotFoundError:
              self.log(f"Player '{player_cmd[0]}' nicht vorhanden.")
              continue
        except Exception as error:
          self.log(f"Fehler beim Abspielen von win.wav: {error}")
      else:
        self.log(f"Audio-Datei '{WIN_SOUND_PATH}' wurde nicht gefunden.")
