"""
monitor.py
Vigila el portapapeles del sistema (selección CLIPBOARD, la de Ctrl+C/Ctrl+V)
y guarda cada contenido nuevo en storage.py ya clasificado.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

import config
import storage
from classifier import classify_text


class ClipboardMonitor:
    """on_new_item(item_id) se llama (en el hilo principal de GTK) cada vez
    que se guarda una entrada nueva, para que la ventana pueda refrescarse."""

    def __init__(self, on_new_item=None):
        self.clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self._handler_id = None
        self._last_hash = None
        self._ignore_next = False
        self.enabled = True
        self.on_new_item = on_new_item

    def ignore_next_change(self) -> None:
        """La propia app está por poner algo en el portapapeles (ej. "copiar
        de nuevo" un ítem del historial); el próximo owner-change no debe
        generar una entrada duplicada."""
        self._ignore_next = True

    def start(self) -> None:
        if self._handler_id is None:
            self._handler_id = self.clipboard.connect('owner-change', self._on_owner_change)

    def stop(self) -> None:
        if self._handler_id is not None:
            self.clipboard.disconnect(self._handler_id)
            self._handler_id = None

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    # -- internos ----------------------------------------------------------

    def _on_owner_change(self, clipboard: Gtk.Clipboard, _event) -> None:
        if self._ignore_next:
            self._ignore_next = False
            return
        if not self.enabled:
            return
        try:
            if clipboard.wait_is_image_available():
                self._handle_image(clipboard)
            elif clipboard.wait_is_text_available():
                self._handle_text(clipboard)
        except GLib.Error:
            # la app origen a veces cierra antes de responder al request;
            # no es un error que le importe al usuario, se ignora ese copy
            pass

    def _handle_text(self, clipboard: Gtk.Clipboard) -> None:
        text = clipboard.wait_for_text()
        if not text or not text.strip():
            return
        digest = hashlib.sha256(text.encode('utf-8', 'ignore')).hexdigest()
        if digest == self._last_hash:
            return
        self._last_hash = digest
        category, language = classify_text(text)
        item_id = storage.add_item(category, language, content=text)
        self._after_add(item_id)

    def _handle_image(self, clipboard: Gtk.Clipboard) -> None:
        pixbuf = clipboard.wait_for_image()
        if pixbuf is None:
            return
        digest = hashlib.sha256(pixbuf.get_pixels()).hexdigest()
        if digest == self._last_hash:
            return
        self._last_hash = digest
        config.ensure_dirs()
        filename = f'{int(time.time() * 1000)}_{digest[:8]}.png'
        path = config.IMAGES_DIR / filename
        pixbuf.savev(str(path), 'png', [], [])
        item_id = storage.add_item('imagen', None, image_path=str(path))
        self._after_add(item_id)

    def _after_add(self, item_id: int) -> None:
        settings = config.load()
        removed_paths = storage.prune_old(settings['max_items'])
        for p in removed_paths:
            try:
                Path(p).unlink(missing_ok=True)
            except OSError:
                pass
        if self.on_new_item:
            self.on_new_item(item_id)
