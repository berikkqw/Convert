"""Глобалды тышқан/пернетақта бақылауы (pynput). Сигналдар Qt негізгі ағынына жіберіледі."""
import time

from PySide6.QtCore import QObject, Signal

import winsys

try:
    from pynput import keyboard, mouse
except Exception:  # pragma: no cover
    keyboard = mouse = None

DRAG_THRESHOLD = 12


class InputHooks(QObject):
    dragStarted = Signal()      # пернемен файл сүйреу басталды
    dragReleased = Signal()     # тышқан батырмасы жіберілді (сүйреу аяқталды)
    doubleTap = Signal()        # пернені екі рет басу
    hotkeyPressed = Signal()    # жылдам перне
    mousePressed = Signal()     # кез келген тышқан басылуы (мәзірден тыс басуды анықтау)
    escPressed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.paused = False
        self.suppress_until = 0.0
        self._lbtn = False
        self._press = (0, 0)
        self._fired = False
        self._start_ok = False
        self._tap_down = None
        self._tap_clean = True
        self._last_tap = 0.0
        self._hotkey = None
        self._ml = None
        self._kl = None
        self.available = keyboard is not None

    # ------------------------------------------------------------ басқару
    def start(self):
        if not self.available:
            return False
        self.reload()
        self._ml = mouse.Listener(on_click=self._on_click, on_move=self._on_move)
        self._kl = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)
        self._ml.daemon = True
        self._kl.daemon = True
        self._ml.start()
        self._kl.start()
        return True

    def stop(self):
        for l in (self._ml, self._kl):
            try:
                if l:
                    l.stop()
            except Exception:
                pass

    def reload(self):
        self._hotkey = None
        if not self.available:
            return
        combo = self.s.get("hotkey")
        if combo:
            try:
                self._hotkey = keyboard.HotKey(keyboard.HotKey.parse(combo), self._fire_hotkey)
            except Exception:
                self._hotkey = None

    def suppress(self, seconds):
        self.suppress_until = time.monotonic() + seconds

    def _suppressed(self):
        return time.monotonic() < self.suppress_until

    # ------------------------------------------------------------ тышқан
    def _modifier_ok(self):
        m = self.s.get("drag_modifier")
        if m == "none":
            return True
        return winsys.key_down(m)

    def _on_click(self, x, y, button, pressed):
        if pressed:
            self.mousePressed.emit()
        if button != mouse.Button.left:
            return
        if pressed:
            self._lbtn = True
            self._press = (x, y)
            self._fired = False
            self._start_ok = (not self.s.get("drag_only_explorer")) or winsys.explorer_at(x, y)
        else:
            self._lbtn = False
            if self._fired:
                self._fired = False
                self.dragReleased.emit()

    def _on_move(self, x, y):
        if not self._lbtn or self._fired or self.paused or not self._start_ok:
            return
        if not self.s.get("drag_enabled"):
            return
        if abs(x - self._press[0]) + abs(y - self._press[1]) < DRAG_THRESHOLD:
            return
        if not self._modifier_ok():
            return
        self._fired = True
        self.dragStarted.emit()

    # ------------------------------------------------------------ пернетақта
    @staticmethod
    def _key_name(key):
        K = keyboard.Key
        if key in (K.ctrl, K.ctrl_l, K.ctrl_r):
            return "ctrl"
        if key in (K.alt, K.alt_l, K.alt_r, getattr(K, "alt_gr", None)):
            return "alt"
        if key in (K.shift, K.shift_l, K.shift_r):
            return "shift"
        if key in (K.cmd, getattr(K, "cmd_l", None), getattr(K, "cmd_r", None)):
            return "win"
        return None

    def _fire_hotkey(self):
        if not self.paused and self.s.get("hotkey_enabled"):
            self.hotkeyPressed.emit()

    def _on_press(self, key):
        if key == keyboard.Key.esc:
            self.escPressed.emit()
        if self._suppressed():
            return
        if self._hotkey is not None:
            try:
                self._hotkey.press(self._kl.canonical(key))
            except Exception:
                pass
        name = self._key_name(key)
        if name and name == self.s.get("double_tap_key"):
            if self._tap_down is None:
                self._tap_down = time.monotonic()
                self._tap_clean = True
        else:
            self._tap_clean = False
            self._last_tap = 0.0

    def _on_release(self, key):
        if self._suppressed():
            return
        if self._hotkey is not None:
            try:
                self._hotkey.release(self._kl.canonical(key))
            except Exception:
                pass
        name = self._key_name(key)
        if name and name == self.s.get("double_tap_key") and self._tap_down is not None:
            now = time.monotonic()
            held = now - self._tap_down
            self._tap_down = None
            if self._tap_clean and held < 0.3 and not self._lbtn:
                window = (self.s.get("double_tap_ms") or 350) / 1000.0
                if self._last_tap and now - self._last_tap <= window:
                    self._last_tap = 0.0
                    if self.s.get("double_tap_enabled") and not self.paused:
                        self.doubleTap.emit()
                else:
                    self._last_tap = now
            else:
                self._last_tap = 0.0
