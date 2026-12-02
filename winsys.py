"""Windows жүйелік функциялары (ctypes / winreg). Басқа ОЖ-да қауіпсіз бос жауап береді."""
import os
import subprocess
import sys

IS_WIN = sys.platform == "win32"

if IS_WIN:
    import ctypes
    import winreg
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    try:
        dwmapi = ctypes.windll.dwmapi
    except Exception:  # pragma: no cover
        dwmapi = None

    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
    user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]

    class MARGINS(ctypes.Structure):
        _fields_ = [("l", ctypes.c_int), ("r", ctypes.c_int), ("t", ctypes.c_int), ("b", ctypes.c_int)]

CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0

VK_CODES = {"ctrl": (0x11,), "alt": (0x12,), "shift": (0x10,), "win": (0x5B, 0x5C)}
EXPLORER_ROOTS = {"CabinetWClass", "ExploreWClass", "Progman", "WorkerW"}
EXPLORER_CHILDREN = {"SysListView32", "DirectUIHWND", "SHELLDLL_DefView"}


# ---------------------------------------------------------------- пернетақта / тышқан
def key_down(name):
    if not IS_WIN or name not in VK_CODES:
        return False
    return any(user32.GetAsyncKeyState(c) & 0x8000 for c in VK_CODES[name])


def any_modifier_down():
    return any(key_down(k) for k in VK_CODES)


def cursor_pos():
    if not IS_WIN:
        return (0, 0)
    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return (pt.x, pt.y)


def _class_name(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def explorer_at(x, y):
    """Нүкте астында Explorer терезесі немесе жұмыс үстелі ме?"""
    if not IS_WIN:
        return True
    try:
        hwnd = user32.WindowFromPoint(wintypes.POINT(int(x), int(y)))
        if not hwnd:
            return False
        if _class_name(hwnd) in EXPLORER_CHILDREN:
            return True
        root = user32.GetAncestor(hwnd, 2)  # GA_ROOT
        return _class_name(root) in EXPLORER_ROOTS
    except Exception:
        return True


def send_ctrl_c():
    """Ctrl+C (VK коды арқылы — орыс/қазақ раскладкасында да жұмыс істейді)."""
    if not IS_WIN:
        return
    k = user32.keybd_event
    k(0x11, 0, 0, 0)
    k(0x43, 0, 0, 0)
    k(0x43, 0, 2, 0)
    k(0x11, 0, 2, 0)


def click_left():
    if not IS_WIN:
        return
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    user32.mouse_event(0x0004, 0, 0, 0, 0)


_mutex = None


def create_app_mutex(name="GlassConvertMutex"):
    """Орнатқыш бағдарламаның іске қосылғанын осы арқылы біледі (AppMutex)."""
    global _mutex
    if IS_WIN and _mutex is None:
        try:
            ctypes.windll.kernel32.CreateMutexW(None, False, name)
            _mutex = True
        except Exception:
            pass


# ---------------------------------------------------------------- тақырып
def system_dark():
    if not IS_WIN:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            v, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return int(v) == 0
    except Exception:
        return None


def system_accent():
    if not IS_WIN:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as k:
            v, _ = winreg.QueryValueEx(k, "AccentColor")  # 0xAABBGGRR
            v = int(v) & 0xFFFFFFFF
            return (v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)
    except Exception:
        return None


def windows_build():
    if not IS_WIN:
        return 0
    try:
        return sys.getwindowsversion().build
    except Exception:
        return 0


def supports_backdrop():
    return IS_WIN and windows_build() >= 22621 and dwmapi is not None


def apply_backdrop(hwnd, glass=True, dark=False):
    """Windows 11: Acrylic (шыны) немесе Mica (жүйелік) фоны. True — сәтті."""
    if not IS_WIN or dwmapi is None:
        return False
    try:
        hwnd = int(hwnd)
        val = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), 4)  # immersive dark mode
        if not supports_backdrop():
            return False
        corner = ctypes.c_int(2)  # DWMWCP_ROUND
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), 4)
        backdrop = ctypes.c_int(3 if glass else 2)  # 3 = Acrylic, 2 = Mica
        r = dwmapi.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(backdrop), 4)
        m = MARGINS(-1, -1, -1, -1)
        dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(m))
        return r == 0
    except Exception:
        return False


# ---------------------------------------------------------------- автозапуск
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(pyw):
        exe = pyw
    main = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    return f'"{exe}" "{main}" --minimized'


def set_autostart(enabled, name="GlassConvert"):
    if not IS_WIN:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, name, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(k, name)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- Explorer
def reveal_in_explorer(path):
    try:
        if IS_WIN:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path)])
    except Exception:
        pass


def open_path(path):
    try:
        if IS_WIN:
            os.startfile(path)  # noqa
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass
