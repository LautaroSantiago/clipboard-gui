"""
window.py
Ventana principal: lista del historial con filtros por categoría/lenguaje,
buscador y acciones por ítem (copiar de nuevo, fijar, borrar).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

import config
import storage
from classifier import display_language

CATEGORY_LABELS = {
    'todo': 'Todo',
    'imagen': 'Imagen',
    'codigo': 'Código',
    'enunciado': 'Enunciado',
}


def _relative_time(iso_ts: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_ts)
    except (ValueError, TypeError):
        return ''
    now = datetime.now(timezone.utc)
    secs = int((now - dt).total_seconds())
    if secs < 5:
        return 'recién'
    if secs < 60:
        return f'hace {secs} s'
    mins = secs // 60
    if mins < 60:
        return f'hace {mins} min'
    hours = mins // 60
    if hours < 24:
        return f'hace {hours} h'
    days = hours // 24
    return f'hace {days} d'


class MainWindow(Gtk.Window):
    def __init__(self, monitor=None, on_toggle_capture=None):
        super().__init__(title='Portapapeles')
        settings = config.load()
        self.set_default_size(settings['window_width'], settings['window_height'])
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_from_file(str(config.ICON_PNG if config.ICON_PNG.exists() else config.ICON_SVG))
        self.get_style_context().add_class('clipboard-window')

        self._monitor = monitor
        self.on_toggle_capture = on_toggle_capture

        self._category = 'todo'
        self._language = 'todos'
        self._search = ''
        self._lang_by_index = ['todos']

        self.connect('delete-event', self._on_delete_event)

        self._build_ui()
        self.refresh()

    # -- construcción de la UI --------------------------------------------

    def _build_ui(self) -> None:
        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.set_title('Portapapeles')
        self.set_titlebar(header)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text('Buscar…')
        self._search_entry.connect('search-changed', self._on_search_changed)
        header.pack_start(self._search_entry)

        clear_btn = Gtk.Button.new_from_icon_name('edit-clear-all-symbolic', Gtk.IconSize.BUTTON)
        clear_btn.set_tooltip_text('Limpiar historial (mantiene los fijados)')
        clear_btn.connect('clicked', self._on_clear_clicked)
        header.pack_end(clear_btn)

        self._capture_switch = Gtk.Switch()
        self._capture_switch.set_active(True)
        self._capture_switch.set_tooltip_text('Capturar portapapeles')
        self._capture_switch.connect('notify::active', self._on_capture_switch)
        header.pack_end(self._capture_switch)

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(root_box)

        filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        filter_box.set_margin_top(8)
        filter_box.set_margin_bottom(4)
        filter_box.set_margin_start(10)
        filter_box.set_margin_end(10)
        self._category_buttons = {}
        group_btn = None
        for key in ('todo', 'imagen', 'codigo', 'enunciado'):
            if group_btn is None:
                btn = Gtk.RadioButton(label=CATEGORY_LABELS[key])
                group_btn = btn
            else:
                btn = Gtk.RadioButton.new_from_widget(group_btn)
                btn.set_label(CATEGORY_LABELS[key])
            btn.set_mode(False)  # se dibuja como botón normal, no como radio
            btn.get_style_context().add_class('filter-btn')
            btn.set_active(key == 'todo')
            btn.connect('toggled', self._on_category_toggled, key)
            filter_box.pack_start(btn, False, False, 0)
            self._category_buttons[key] = btn
        root_box.pack_start(filter_box, False, False, 0)

        self._lang_combo = Gtk.ComboBoxText()
        self._lang_combo.set_margin_start(10)
        self._lang_combo.set_margin_end(10)
        self._lang_combo.set_margin_bottom(6)
        self._lang_combo.connect('changed', self._on_lang_changed)
        root_box.pack_start(self._lang_combo, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._listbox.get_style_context().add_class('clipboard-list')
        scrolled.add(self._listbox)
        root_box.pack_start(scrolled, True, True, 0)

        self.show_all()
        self._lang_combo.hide()

    # -- eventos generales -------------------------------------------------

    def _on_delete_event(self, *_args):
        # cerrar la ventana no cierra la app: sigue capturando desde la
        # bandeja. "Salir" de verdad está en el menú de la bandeja.
        self.hide()
        return True

    def _on_category_toggled(self, btn: Gtk.ToggleButton, key: str) -> None:
        if not btn.get_active():
            return
        self._category = key
        if key == 'codigo':
            self._populate_lang_combo()
            self._lang_combo.show()
        else:
            self._language = 'todos'
            self._lang_combo.hide()
        self.refresh()

    def _populate_lang_combo(self) -> None:
        self._lang_combo.remove_all()
        self._lang_combo.append_text('Todos los lenguajes')
        langs = storage.distinct_languages()
        for lang in langs:
            self._lang_combo.append_text(display_language(lang))
        self._lang_by_index = ['todos'] + langs
        self._lang_combo.set_active(0)

    def _on_lang_changed(self, combo: Gtk.ComboBoxText) -> None:
        idx = combo.get_active()
        if idx < 0:
            return
        self._language = self._lang_by_index[idx] if idx < len(self._lang_by_index) else 'todos'
        self.refresh()

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search = entry.get_text().strip()
        self.refresh()

    def _on_capture_switch(self, switch: Gtk.Switch, _pspec) -> None:
        if self.on_toggle_capture:
            self.on_toggle_capture(switch.get_active())

    def _on_clear_clicked(self, _btn) -> None:
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO, text='¿Limpiar todo el historial?',
        )
        dialog.format_secondary_text('Los elementos fijados no se van a borrar.')
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.YES:
            for p in storage.clear_all(keep_pinned=True):
                _safe_unlink(p)
            self.refresh()

    def set_capture_enabled(self, enabled: bool) -> None:
        self._capture_switch.set_active(enabled)

    # -- refresco de la lista ----------------------------------------------

    def refresh(self) -> None:
        for child in list(self._listbox.get_children()):
            self._listbox.remove(child)

        items = storage.get_items(category=self._category, language=self._language,
                                   search=self._search or None)
        if not items:
            row = Gtk.ListBoxRow(selectable=False)
            label = Gtk.Label(label='Sin elementos todavía. Copiá algo para empezar.')
            label.get_style_context().add_class('empty-label')
            label.set_margin_top(30)
            row.add(label)
            self._listbox.add(row)
        else:
            for item in items:
                self._listbox.add(self._build_row(item))
        self._listbox.show_all()

    def _build_row(self, item) -> Gtk.ListBoxRow:
        row = Gtk.ListBoxRow(selectable=False)
        row.get_style_context().add_class('clipboard-row')
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(10)
        box.set_margin_end(10)
        row.add(box)

        if item['category'] == 'imagen' and item['image_path']:
            box.pack_start(self._build_thumb(item['image_path']), False, False, 0)
        else:
            badge_text = display_language(item['language']) if item['category'] == 'codigo' else 'Enunciado'
            badge = Gtk.Label(label=badge_text)
            badge.get_style_context().add_class('badge')
            badge.get_style_context().add_class(f"badge-{item['category']}")
            badge.set_size_request(92, -1)
            box.pack_start(badge, False, False, 0)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        text_box.set_hexpand(True)
        text_box.set_valign(Gtk.Align.CENTER)
        preview = Gtk.Label(label=item['preview'] or '')
        preview.set_xalign(0)
        preview.set_line_wrap(True)
        preview.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        preview.set_lines(2)
        preview.set_ellipsize(Pango.EllipsizeMode.END)
        preview.get_style_context().add_class('preview-label')
        text_box.pack_start(preview, False, False, 0)

        meta = Gtk.Label(label=_relative_time(item['timestamp']))
        meta.set_xalign(0)
        meta.get_style_context().add_class('meta-label')
        text_box.pack_start(meta, False, False, 0)
        box.pack_start(text_box, True, True, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        pin_btn = Gtk.ToggleButton()
        pin_btn.set_image(Gtk.Image.new_from_icon_name(
            'starred-symbolic' if item['pinned'] else 'non-starred-symbolic', Gtk.IconSize.BUTTON))
        pin_btn.set_active(bool(item['pinned']))
        pin_btn.set_tooltip_text('Fijar / no fijar')
        pin_btn.get_style_context().add_class('row-action')
        pin_btn.connect('toggled', self._on_pin_toggled, item['id'])
        actions.pack_start(pin_btn, False, False, 0)

        copy_btn = Gtk.Button.new_from_icon_name('edit-copy-symbolic', Gtk.IconSize.BUTTON)
        copy_btn.set_tooltip_text('Copiar al portapapeles')
        copy_btn.get_style_context().add_class('row-action')
        copy_btn.connect('clicked', self._on_copy_clicked, item['id'])
        actions.pack_start(copy_btn, False, False, 0)

        del_btn = Gtk.Button.new_from_icon_name('edit-delete-symbolic', Gtk.IconSize.BUTTON)
        del_btn.set_tooltip_text('Borrar')
        del_btn.get_style_context().add_class('row-action')
        del_btn.connect('clicked', self._on_delete_clicked, item['id'])
        actions.pack_start(del_btn, False, False, 0)

        box.pack_start(actions, False, False, 0)
        return row

    def _build_thumb(self, image_path: str) -> Gtk.Widget:
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(image_path, 56, 56, True)
            return Gtk.Image.new_from_pixbuf(pixbuf)
        except GLib.Error:
            return Gtk.Image.new_from_icon_name('image-missing', Gtk.IconSize.DIALOG)

    # -- acciones por fila ---------------------------------------------------

    def _on_pin_toggled(self, _btn, item_id: int) -> None:
        storage.toggle_pin(item_id)

    def _on_copy_clicked(self, _btn, item_id: int) -> None:
        item = storage.get_item(item_id)
        if not item:
            return
        if self._monitor is not None:
            self._monitor.ignore_next_change()
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        if item['category'] == 'imagen' and item['image_path']:
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file(item['image_path'])
                clipboard.set_image(pixbuf)
            except GLib.Error:
                return
        else:
            clipboard.set_text(item['content'] or '', -1)
        clipboard.store()

    def _on_delete_clicked(self, _btn, item_id: int) -> None:
        image_path = storage.delete_item(item_id)
        if image_path:
            _safe_unlink(image_path)
        self.refresh()


def _safe_unlink(path_str: str) -> None:
    try:
        Path(path_str).unlink(missing_ok=True)
    except OSError:
        pass
