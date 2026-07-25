"""
controller.py
Conecta el monitor de portapapeles, la bandeja, el atajo global y la
ventana entre sí. window.py no sabe nada de tray/hotkey/monitor más allá
de lo que necesita para sus propias acciones; todo el cableado vive acá.
"""
from __future__ import annotations

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

import config
import storage
from monitor import ClipboardMonitor
from tray import TrayIcon
from hotkey import HotkeyListener
from window import MainWindow


class Controller:
    def __init__(self, app: Gtk.Application):
        self.app = app
        self.settings = config.load()
        storage.init_db()

        self.monitor = ClipboardMonitor(on_new_item=self._on_new_item)
        self.monitor.set_enabled(self.settings['capture_enabled'])

        self.window = MainWindow(monitor=self.monitor, on_toggle_capture=self._on_capture_toggle)
        self.window.set_capture_enabled(self.settings['capture_enabled'])
        self.app.add_window(self.window)

        self.tray = TrayIcon(
            on_toggle_window=self.toggle_window,
            on_toggle_capture=self._on_capture_toggle,
            on_quit=self.quit,
            capture_enabled=self.settings['capture_enabled'],
        )

        self.hotkey = HotkeyListener(self.settings['hotkey'], on_trigger=self.toggle_window)

    def start(self) -> None:
        self.monitor.start()
        if not self.hotkey.start():
            print(f"Aviso: no se pudo activar el atajo global {self.settings['hotkey']} "
                  "(puede que ya lo use otra app). El resto de la app funciona igual.")
        if self.settings.get('start_minimized'):
            self.window.hide()
        else:
            self.window.present()

    def toggle_window(self) -> None:
        if self.window.get_visible():
            self.window.hide()
        else:
            self.window.refresh()
            self.window.present()

    def quit(self) -> None:
        self.monitor.stop()
        self.hotkey.stop()
        self.app.quit()

    # -- callbacks compartidos entre ventana y bandeja ----------------------

    def _on_new_item(self, _item_id: int) -> None:
        self.window.refresh()

    def _on_capture_toggle(self, enabled: bool) -> None:
        self.monitor.set_enabled(enabled)
        self.window.set_capture_enabled(enabled)
        self.tray.set_capture_enabled(enabled)
        config.update(capture_enabled=enabled)
