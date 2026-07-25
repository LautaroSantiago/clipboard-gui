#!/usr/bin/env python3
"""
main.py
Punto de entrada. Asegura instancia única (fcntl, mismo patrón que Arkhas)
antes de arrancar la app GTK.
"""
from __future__ import annotations

import fcntl
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config

_lock_file = None  # hay que mantener la referencia viva todo el proceso


def _acquire_single_instance_lock() -> None:
    global _lock_file
    config.ensure_dirs()
    _lock_file = open(config.LOCK_PATH, 'w')
    try:
        fcntl.flock(_lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print('clipboard-gui ya está corriendo (bandeja del sistema).')
        sys.exit(0)
    _lock_file.write(str(os.getpid()))
    _lock_file.flush()


def main() -> None:
    _acquire_single_instance_lock()
    from app import ClipboardGuiApp
    app = ClipboardGuiApp()
    app.run(sys.argv)


if __name__ == '__main__':
    main()
