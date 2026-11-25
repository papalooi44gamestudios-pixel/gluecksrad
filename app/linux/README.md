# Gluecksrad für Linux

## Paket erstellen

Im Projektverzeichnis ausführen:

```bash
./app/linux/build.sh
```

Der Build benötigt Python 3, das passende `venv`-Systempaket und Internetzugang. Auf Debian/Ubuntu ist das meist `python3-venv` (bei versionsgebundenem Python z. B. `python3.12-venv`). PyInstaller und der VDF-Parser werden in einer temporären virtuellen Umgebung installiert. Das Ergebnis ist `Gluecksrad-linux-x86_64.tar.gz`.

## Paket starten

Archiv entpacken und die enthaltene Datei `Gluecksrad` ausführen. Eine Python-Installation ist auf dem Zielsystem nicht erforderlich. Die Steam-Cache-Datei wird unter `~/.local/share/Gluecksrad/steam_cache.json` gespeichert (oder unter `$XDG_DATA_HOME/Gluecksrad/steam_cache.json`).

Der Linux-Build muss auf Linux erstellt werden und ist für x86_64 gedacht. Optionale Systembibliotheken der grafischen Desktop-Umgebung werden nicht mitgeliefert. `win.wav` wird nur eingebunden, wenn die Datei beim Build im Projektordner liegt.
