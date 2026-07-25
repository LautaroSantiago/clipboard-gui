"""
app.py
Aplicación GTK: aplica el estilo y arranca el controlador.
"""
from __future__ import annotations

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gio, Gtk

import style
from controller import Controller


class ClipboardGuiApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='ar.lautaro.clipboardgui',
                          flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.controller: Controller | None = None

    def do_activate(self) -> None:
        if self.controller is None:
            style.apply()
            self.controller = Controller(self)
            self.controller.start()
        else:
            self.controller.toggle_window()
