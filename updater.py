"""Жаңарту: GitHub Releases (owner/repo) немесе JSON манифест URL арқылы.
Манифест форматы: {"version": "1.2.0", "url": "https://.../GlassConvert-Setup-1.2.0.exe", "notes": "..."}"""
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.request

from config import VERSION
from winsys import CREATE_NO_WINDOW

UA = {"User-Agent": "GlassConvert-Updater", "Accept": "application/vnd.github+json"}


def parse_version(v):
    nums = re.findall(r"\d+", str(v))[:4]
    return tuple(int(x) for x in nums) or (0,)


def is_installed():
    """Орнатылған (exe) нұсқа ма? Python-нан іске қосылғанда жаңарту орнатылмайды."""
    return bool(getattr(sys, "frozen", False))


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read()


def check(source):
    source = (source or "").strip().rstrip("/")
    if not source:
        raise ValueError("no-source")
    if "://" in source:
        data = json.loads(_get(source).decode("utf-8"))
        ver = str(data["version"])
        url = data.get("url")
        notes = data.get("notes", "")
    else:
        if source.startswith("github.com/"):
            source = source[len("github.com/"):]
        data = json.loads(_get(f"https://api.github.com/repos/{source}/releases/latest").decode("utf-8"))
        ver = str(data.get("tag_name") or data.get("name") or "0")
        exes = [a for a in data.get("assets", []) if a.get("name", "").lower().endswith(".exe")]
        url = exes[0]["browser_download_url"] if exes else None
        notes = data.get("body") or ""
    ver = ver.lstrip("vV")
    return {"version": ver, "url": url, "notes": notes[:600],
            "newer": parse_version(ver) > parse_version(VERSION)}


def download(url, progress=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    ctx = ssl.create_default_context()
    name = os.path.basename(url.split("?")[0]) or "GlassConvert-Setup.exe"
    if not name.lower().endswith(".exe"):
        name += ".exe"
    path = os.path.join(tempfile.gettempdir(), name)
    with urllib.request.urlopen(req, timeout=60, context=ctx) as r, open(path + ".part", "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        last = -1
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                pct = int(done * 100 / total)
                if pct != last:
                    last = pct
                    progress(pct)
    if os.path.exists(path):
        os.remove(path)
    os.replace(path + ".part", path)
    return path


def launch_installer(path):
    """Бағдарлама жабылғаннан кейін (≈2 с) орнатқышты тыныш режимде іске қосады.
    Орнатқыш аяқталған соң бағдарламаны өзі қайта ашады."""
    cmd = (f'cmd /c "ping -n 3 127.0.0.1 >nul & start "" "{path}" '
           f'/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS"')
    subprocess.Popen(cmd, creationflags=CREATE_NO_WINDOW)
