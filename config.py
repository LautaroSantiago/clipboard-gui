"""
config.py
Rutas de la aplicación (siguiendo el estándar XDG) y ajustes persistidos
en un archivo JSON simple. Sin dependencia de GTK.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

APP_NAME = 'clipboard-gui'

XDG_CONFIG_HOME = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
XDG_DATA_HOME = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))

CONFIG_DIR = XDG_CONFIG_HOME / APP_NAME
DATA_DIR = XDG_DATA_HOME / APP_NAME
IMAGES_DIR = DATA_DIR / 'images'
DB_PATH = DATA_DIR / 'history.db'
CONFIG_PATH = CONFIG_DIR / 'config.json'
LOCK_PATH = DATA_DIR / 'clipboard-gui.lock'

# Íconos empaquetados junto al propio código (funciona sin importar dónde
# se haya instalado la app, no depende de la caché del tema de íconos).
APP_DIR = Path(__file__).resolve().parent
ICON_SVG = APP_DIR / 'icons' / 'clipboard-gui.svg'
ICON_PNG = APP_DIR / 'icons' / 'clipboard-gui.png'

DEFAULTS = {
    'max_items': 500,
    'hotkey': '<Ctrl><Alt>v',
    'capture_enabled': True,
    'window_width': 940,
    'window_height': 620,
    'start_minimized': True,
    'ignore_password_managers': True,
}


def ensure_dirs() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)


def load() -> dict:
    ensure_dirs()
    if not CONFIG_PATH.exists():
        save(DEFAULTS.copy())
        return DEFAULTS.copy()
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {}
    merged = DEFAULTS.copy()
    merged.update({k: v for k, v in data.items() if k in DEFAULTS})
    return merged


def save(settings: dict) -> None:
    ensure_dirs()
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


def update(**kwargs) -> dict:
    settings = load()
    settings.update(kwargs)
    save(settings)
    return settings
