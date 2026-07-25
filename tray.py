"""
tray.py
Ícono de bandeja del sistema (área de notificación de MATE). Usa
Gtk.StatusIcon: aunque está deprecado en favor de AppIndicator/SNI, es lo
que mejor anda "out of the box" con el applet clásico "Área de
notificación" de MATE, sin depender de paquetes extra.
"""
from __future__ import annotations

import warnings

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

import config

warnings.filterwarnings('ignore', category=DeprecationWarning)


class TrayIcon:
    def __init__(self, on_toggle_window=None, on_toggle_capture=None, on_quit=None,
                 capture_enabled: bool = True):
        self.on_toggle_window = on_toggle_window
        self.on_toggle_capture = on_toggle_capture
        self.on_quit = on_quit
        self._capture_enabled = capture_enabled
        self._capture_item: Gtk.CheckMenuItem | None = None

        icon_path = config.ICON_PNG if config.ICON_PNG.exists() else config.ICON_SVG
        self.status_icon = Gtk.StatusIcon.new_from_file(str(icon_path))
        self.status_icon.set_tooltip_text('Portapapeles')
        self.status_icon.connect('activate', self._on_activate)
        self.status_icon.connect('popup-menu', self._on_popup_menu)

    def set_capture_enabled(self, enabled: bool) -> None:
        self._capture_enabled = enabled
        if self._capture_item is not None:
            self._capture_item.set_active(enabled)

    # -- internos ----------------------------------------------------------

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        item_open = Gtk.MenuItem(label='Abrir historial')
        item_open.connect('activate', lambda *_a: self.on_toggle_window and self.on_toggle_window())
        menu.append(item_open)

        menu.append(Gtk.SeparatorMenuItem())

        self._capture_item = Gtk.CheckMenuItem(label='Capturar portapapeles')
        self._capture_item.set_active(self._capture_enabled)
        self._capture_item.connect('toggled', self._on_capture_toggled)
        menu.append(self._capture_item)

        menu.append(Gtk.SeparatorMenuItem())

        item_quit = Gtk.MenuItem(label='Salir')
        item_quit.connect('activate', lambda *_a: self.on_quit and self.on_quit())
        menu.append(item_quit)

        menu.show_all()
        return menu

    def _on_activate(self, _icon) -> None:
        if self.on_toggle_window:
            self.on_toggle_window()

    def _on_popup_menu(self, icon, button, activate_time) -> None:
        menu = self._build_menu()
        menu.popup(None, None, Gtk.StatusIcon.position_menu, icon, button, activate_time)

    def _on_capture_toggled(self, item: Gtk.CheckMenuItem) -> None:
        self._capture_enabled = item.get_active()
        if self.on_toggle_capture:
            self.on_toggle_capture(self._capture_enabled)
