"""EXE + орнатқыш жинау:  python build.py
1) PyInstaller -> dist\\GlassConvert\\GlassConvert.exe
2) Inno Setup  -> Output\\GlassConvert-Setup-<нұсқа>.exe"""
import glob
import importlib.util
import os
import shutil
import subprocess
import sys

# Windows консолі (cp1252) қазақ әріптерін көрсете алмайды — UTF-8 қосамыз
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from config import VERSION  # noqa: E402


def has(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def find_iscc():
    cands = [shutil.which("ISCC"), shutil.which("iscc")]
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            cands.append(os.path.join(base, "Inno Setup 6", "ISCC.exe"))
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def write_version_file():
    parts = (VERSION.split(".") + ["0", "0", "0"])[:4]
    t = ", ".join(parts)
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({t}), prodvers=({t}), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'Glass Convert'),
      StringStruct('ProductName', 'Glass Convert'),
      StringStruct('FileVersion', '{VERSION}'),
      StringStruct('ProductVersion', '{VERSION}'),
      StringStruct('OriginalFilename', 'GlassConvert.exe')])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)"""
    p = os.path.join(ROOT, "build", "version_info.txt")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def main():
    os.chdir(ROOT)
    print(f"== Glass Convert {VERSION} ==")
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
            "--name", "GlassConvert", "--icon", os.path.join("assets", "icon.ico"),
            "--add-data", f"assets{os.pathsep}assets",
            "--version-file", write_version_file(),
            "--hidden-import", "pynput.keyboard._win32", "--hidden-import", "pynput.mouse._win32",
            "--hidden-import", "win32com.client", "--hidden-import", "pythoncom"]
    for mod in ("pillow_heif", "fitz", "pymupdf", "pdf2docx", "docx", "openpyxl",
                "rembg", "onnxruntime", "pymatting", "pooch"):
        if has(mod):
            args += ["--collect-all", mod]
            print("  + " + mod)
    args.append("main.py")
    subprocess.check_call(args)

    iscc = find_iscc()
    if not iscc:
        print("\nInno Setup табылмады. Орнату: winget install -e --id JRSoftware.InnoSetup")
        print("Немесе: https://jrsoftware.org/isdl.php  — содан кейін build_installer.bat қайта іске қосыңыз.")
        sys.exit(2)
    subprocess.check_call([iscc, f"/DMyAppVersion={VERSION}", "installer.iss"])
    out = sorted(glob.glob(os.path.join(ROOT, "Output", f"GlassConvert-Setup-{VERSION}.exe")))
    print("\nDONE:", out[-1] if out else "Output\\")


if __name__ == "__main__":
    main()
