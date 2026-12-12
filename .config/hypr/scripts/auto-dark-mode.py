#!/usr/bin/env python3
"""Cambia el modo claro/oscuro del sistema según la salida/puesta del sol
(como el modo "Automático" de macOS).

Escribe org.gnome.desktop.interface color-scheme, que xdg-desktop-portal-gtk
publica como org.freedesktop.appearance color-scheme (lo que leen kitty,
GTK, Firefox, Chromium...).

Sin dependencias. Ubicación configurable con AUTO_DARK_LAT / AUTO_DARK_LON
(por defecto Madrid). Comprueba cada minuto, así que funciona bien tras
suspender.
"""
import math
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone

LAT = float(os.environ.get("AUTO_DARK_LAT", "40.4168"))
LON = float(os.environ.get("AUTO_DARK_LON", "-3.7038"))
ZENITH = 90.833  # puesta oficial (refracción + radio solar)


def sun_times(day):
    """Devuelve (amanecer, anochecer) en UTC para la fecha `day` (algoritmo NOAA)."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lat = math.radians(LAT)
    cos_ha = (math.cos(math.radians(ZENITH)) / (math.cos(lat) * math.cos(decl))
              - math.tan(lat) * math.tan(decl))
    cos_ha = max(-1.0, min(1.0, cos_ha))
    ha = math.degrees(math.acos(cos_ha))
    midnight = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    rise = midnight + timedelta(minutes=720 - 4 * (LON + ha) - eqtime)
    sets = midnight + timedelta(minutes=720 - 4 * (LON - ha) - eqtime)
    return rise, sets


def wanted():
    now = datetime.now(timezone.utc)
    rise, sets = sun_times(now.date())
    return "prefer-light" if rise <= now < sets else "prefer-dark"


def current():
    r = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                       capture_output=True, text=True)
    return r.stdout.strip().strip("'")


def main():
    while True:
        mode = wanted()
        if current() != mode:
            subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", mode])
            gtk = "Adwaita-dark" if mode == "prefer-dark" else "Adwaita"
            subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", gtk])
            print(f"{datetime.now():%F %T} -> {mode}", flush=True)
        time.sleep(60)


if __name__ == "__main__":
    main()
