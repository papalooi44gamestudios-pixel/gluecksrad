# Gluecksrad für Windows

## Paket erstellen

Auf einem Windows-x64-Rechner PowerShell im Projektverzeichnis öffnen und ausführen:

```powershell
.\app\windows\build.ps1
```

Benötigt Python 3 und Internetzugang für PyInstaller und den Steam-VDF-Parser. Das Skript verwendet eine temporäre virtuelle Umgebung und erzeugt `Gluecksrad.exe` sowie `Gluecksrad-windows-x64.zip`.

## Paket starten

`Gluecksrad.exe` benötigt auf dem Zielrechner keine separate Python-Installation. Der Steam-Cache wird unter `%APPDATA%\Gluecksrad\steam_cache.json` gespeichert. `win.wav` wird nur eingebunden, wenn sie beim Build im Projektordner vorhanden ist.

PyInstaller kann Windows-Programme nicht zuverlässig auf Linux cross-compilieren. Deshalb muss dieser Build auf Windows ausgeführt werden.
