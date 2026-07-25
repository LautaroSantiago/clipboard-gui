"""
hotkey.py
Atajo de teclado global para mostrar/ocultar la ventana, incluso con la
app en la bandeja del sistema. Usa python-xlib: se engancha directo a
las teclas del servidor X, no depende de que la app tenga foco.
"""
from __future__ import annotations

import re
import threading
import time

from Xlib import X, XK, display
from Xlib.error import BadAccess, DisplayConnectionError
from gi.repository import GLib

_MODIFIERS = {
    'ctrl': X.ControlMask,
    'control': X.ControlMask,
    'alt': X.Mod1Mask,
    'shift': X.ShiftMask,
    'super': X.Mod4Mask,
    'mod4': X.Mod4Mask,
}

_DEBOUNCE_SECONDS = 0.35


def parse_hotkey(spec: str) -> tuple[int, str]:
    """'<Ctrl><Alt>v' -> (ControlMask|Mod1Mask, 'v')"""
    mods = 0
    for name in re.findall(r'<([^>]+)>', spec):
        mods |= _MODIFIERS.get(name.strip().lower(), 0)
    key = re.sub(r'<[^>]+>', '', spec).strip()
    return mods, (key or 'v')


class HotkeyListener:
    def __init__(self, hotkey_spec: str, on_trigger=None):
        self.hotkey_spec = hotkey_spec
        self.on_trigger = on_trigger
        self._disp = None
        self._thread: threading.Thread | None = None
        self._stop_flag = threading.Event()
        self._last_trigger = 0.0
        self.active = False

    def start(self) -> bool:
        """Devuelve True si pudo enganchar el atajo, False si falló (por
        ejemplo porque otra app ya lo tiene tomado) -no es un error fatal,
        la app sigue andando igual, sólo sin atajo global."""
        mods, key = parse_hotkey(self.hotkey_spec)
        try:
            self._disp = display.Display()
            root = self._disp.screen().root
            keysym = XK.string_to_keysym(key)
            keycode = self._disp.keysym_to_keycode(keysym)
            if keycode == 0:
                return False
            # Hay que pedir la combinación con y sin Bloq Mayús / Bloq Num
            # activados, porque X los trata como modificadores extra.
            variants = {mods, mods | X.LockMask, mods | X.Mod2Mask,
                        mods | X.LockMask | X.Mod2Mask}
            for m in variants:
                root.grab_key(keycode, m, True, X.GrabModeAsync, X.GrabModeAsync)
            root.change_attributes(event_mask=X.KeyPressMask)
            self._disp.sync()
        except (BadAccess, DisplayConnectionError, Exception):
            self._disp = None
            return False

        self._stop_flag.clear()
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()
        self.active = True
        return True

    def stop(self) -> None:
        self._stop_flag.set()
        if self._disp is not None:
            try:
                root = self._disp.screen().root
                root.ungrab_key(X.AnyKey, X.AnyModifier)
                self._disp.flush()
            except Exception:
                pass
        self.active = False

    # -- internos ----------------------------------------------------------

    def _listen(self) -> None:
        while not self._stop_flag.is_set():
            try:
                event = self._disp.next_event()
            except Exception:
                break
            if event.type == X.KeyPress and self.on_trigger:
                now = time.monotonic()
                if now - self._last_trigger < _DEBOUNCE_SECONDS:
                    continue
                self._last_trigger = now
                GLib.idle_add(self.on_trigger)
