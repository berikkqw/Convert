"""Баптаулар: %APPDATA%\\GlassConvert\\settings.json"""
import copy
import json
import os
import sys
import threading

APP_NAME = "GlassConvert"
APP_TITLE = "Glass Convert"
VERSION = "1.1.0"

ALL_IMAGE_FORMATS = ["JPG", "PNG", "WEBP", "TIFF", "AVIF", "HEIC", "BMP", "PDF", "GIF", "ICO"]


def app_data_dir():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def resource_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


DEFAULTS = {
    # Көрініс
    "language": "kk",            # kk | ru | en
    "theme": "glass",            # glass | system
    "menu_size": 440,            # дөңгелек мәзір диаметрі (px)
    "animation_speed": 1.0,      # 0.5 .. 2.0
    # Басқару
    "drag_enabled": True,        # пернені басып тұрып файлды сүйрегенде мәзір шығады
    "drag_modifier": "ctrl",     # ctrl | alt | shift | win | none
    "drag_only_explorer": True,  # тек Explorer / жұмыс үстелінен сүйрегенде
    "double_tap_enabled": True,  # пернені 2 рет басу -> тышқан астындағы файл
    "double_tap_key": "ctrl",
    "double_tap_ms": 350,
    "hotkey_enabled": True,      # таңдалған файлға жылдам перне
    "hotkey": "<ctrl>+<shift>+x",
    "hotkey_select_under_cursor": False,
    # Түрлендіру
    "image_formats": list(ALL_IMAGE_FORMATS),
    "jpeg_quality": 92,
    "webp_quality": 90,
    "output_mode": "beside",     # beside | folder
    "output_dir": "",
    "open_folder_after": False,
    # AI
    "bg_model": "u2net",
    "enhance_scale": 2,
    "enhance_ai": True,
    # Жүйе
    "autostart": True,
    "notifications": True,
    "first_run": True,
    # Жаңарту
    "update_source": "berikkqw/Convert",  # GitHub "owner/repo" немесе манифест URL
    "update_auto": True,
    "update_last_check": 0,
}


class Settings:
    def __init__(self):
        self.path = os.path.join(app_data_dir(), "settings.json")
        self._lock = threading.Lock()
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                user = json.load(f)
            for k, v in user.items():
                if k in DEFAULTS:
                    self.data[k] = v
        except FileNotFoundError:
            pass
        except Exception:
            pass

    def save(self):
        with self._lock:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)

    def get(self, key):
        return self.data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def reset(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.data["first_run"] = False
        self.save()
