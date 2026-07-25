"""
style.py
Aplica la hoja de estilos GTK con la paleta verde oscura característica
(#11261E base, #3ea86b acento) usada en Arkhas / redshift-gui / nfs-gui /
sysdoctor-gui.
"""
from __future__ import annotations

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gdk, Gtk

CSS = """
window.clipboard-window {
    background-color: #11261E;
}
headerbar {
    background-color: #16332a;
    color: #eafff2;
    box-shadow: none;
    border-bottom: 1px solid #234438;
}
headerbar entry {
    background-color: #0c1b16;
    color: #eafff2;
    border: 1px solid #2c7d54;
    border-radius: 6px;
}
headerbar button {
    color: #d8f3e6;
    background-color: transparent;
    border: none;
}
headerbar button:hover {
    background-color: #234438;
}

button.filter-btn {
    background-color: #16332a;
    color: #a9c9ba;
    border: 1px solid #234438;
    border-radius: 16px;
    padding: 4px 14px;
    font-weight: 600;
}
button.filter-btn:checked {
    background-color: #3ea86b;
    color: #0c1b16;
    border-color: #3ea86b;
}
button.filter-btn:hover {
    border-color: #3ea86b;
}

combobox {
    background-color: #16332a;
    border-radius: 6px;
}
combobox button {
    color: #d8f3e6;
    background-color: #16332a;
}

scrolledwindow, list {
    background-color: #11261E;
}

row.clipboard-row {
    background-color: #16332a;
    border-radius: 10px;
    margin: 3px 10px;
}
row.clipboard-row:hover {
    background-color: #1d4433;
}

label {
    color: #d8f3e6;
}
label.preview-label {
    color: #eafff2;
    font-family: monospace;
    font-size: 13px;
}
label.meta-label {
    color: #6f9686;
    font-size: 11px;
}
label.empty-label {
    color: #6f9686;
    font-style: italic;
}

label.badge {
    border-radius: 10px;
    padding: 2px 4px;
    font-size: 11px;
    font-weight: bold;
}
label.badge-codigo {
    background-color: #3ea86b;
    color: #0c1b16;
}
label.badge-imagen {
    background-color: #2c7d54;
    color: #eafff2;
}
label.badge-enunciado {
    background-color: #234438;
    color: #cdeee0;
}

button.row-action {
    background-color: transparent;
    border: none;
    color: #a9c9ba;
    padding: 4px;
}
button.row-action:hover {
    background-color: #234438;
    border-radius: 6px;
}

switch {
    background-color: #234438;
}
switch:checked {
    background-color: #3ea86b;
}

messagedialog {
    background-color: #16332a;
}
messagedialog label {
    color: #eafff2;
}
"""


def apply() -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS.encode('utf-8'))
    screen = Gdk.Screen.get_default()
    Gtk.StyleContext.add_provider_for_screen(
        screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
