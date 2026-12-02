"""Түрлендіру қозғалтқышы: суреттер, құжаттар, фон өшіру, сапа жақсарту, өлшем өзгерту.
Qt-ке тәуелді емес — бөлек тексеруге болады."""
import glob
import io
import os
import shutil
import subprocess
import sys
import tempfile
import threading

from PIL import Image, ImageOps, ImageSequence, features

from config import app_data_dir, resource_dir
from i18n import tr
from winsys import CREATE_NO_WINDOW, IS_WIN


class UserError(Exception):
    """Пайдаланушыға түсінікті қате."""


# ---------------------------------------------------------------- плагиндер
_plugins_done = False


def register_plugins():
    global _plugins_done
    if _plugins_done:
        return
    _plugins_done = True
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    try:
        has_avif = features.check("avif")
    except Exception:
        has_avif = False
    if not has_avif:
        try:
            import pillow_avif  # noqa: F401
        except Exception:
            pass


# ---------------------------------------------------------------- түрлер
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".gif", ".tif", ".tiff",
              ".heic", ".heif", ".avif", ".ico", ".tga", ".jp2", ".dib", ".ppm"}
PDF_EXTS = {".pdf"}
WORD_EXTS = {".docx", ".doc", ".rtf", ".odt", ".docm", ".dotx"}
TEXT_EXTS = {".txt", ".md"}
EXCEL_EXTS = {".xlsx", ".xls", ".xlsm", ".ods"}
CSV_EXTS = {".csv"}
PPT_EXTS = {".pptx", ".ppt", ".odp", ".ppsx"}

EXT_FOR = {
    "JPG": ".jpg", "PNG": ".png", "WEBP": ".webp", "TIFF": ".tiff", "AVIF": ".avif",
    "HEIC": ".heic", "BMP": ".bmp", "PDF": ".pdf", "GIF": ".gif", "ICO": ".ico",
    "DOCX": ".docx", "DOC": ".doc", "RTF": ".rtf", "ODT": ".odt", "TXT": ".txt",
    "HTML": ".html", "XLSX": ".xlsx", "XLS": ".xls", "CSV": ".csv", "ODS": ".ods",
    "PPTX": ".pptx", "PPT": ".ppt", "ODP": ".odp",
}
WRITABLE_IMAGE = {"JPG", "PNG", "WEBP", "TIFF", "AVIF", "HEIC", "BMP", "GIF"}


def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    for kind, exts in (("image", IMAGE_EXTS), ("pdf", PDF_EXTS), ("word", WORD_EXTS),
                       ("text", TEXT_EXTS), ("excel", EXCEL_EXTS), ("csv", CSV_EXTS),
                       ("ppt", PPT_EXTS)):
        if ext in exts:
            return kind
    return None


def current_label(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    return {"jpeg": "JPG", "jfif": "JPG", "jpg": "JPG", "tif": "TIFF", "heif": "HEIC"}.get(ext, ext.upper())


def targets_for(path, image_formats):
    k = kind_of(path)
    cur = current_label(path)
    if k == "image":
        lst = list(image_formats)
    elif k == "pdf":
        lst = ["DOCX", "PNG", "JPG", "TXT", "WEBP", "TIFF"]
    elif k == "word":
        lst = ["PDF", "DOCX", "DOC", "RTF", "ODT", "TXT", "HTML", "PNG"]
    elif k == "text":
        lst = ["PDF", "DOCX", "RTF", "ODT"]
    elif k == "excel":
        lst = ["PDF", "XLSX", "XLS", "CSV", "ODS", "HTML"]
    elif k == "csv":
        lst = ["XLSX", "PDF", "ODS", "XLS"]
    elif k == "ppt":
        lst = ["PDF", "PPTX", "PPT", "ODP", "PNG"]
    else:
        lst = []
    return [f for f in lst if f != cur]


def targets_for_many(paths, image_formats):
    if not paths:
        return []
    common = targets_for(paths[0], image_formats)
    for p in paths[1:]:
        t = set(targets_for(p, image_formats))
        common = [f for f in common if f in t]
    return common


def tools_for(paths):
    if paths and all(kind_of(p) == "image" for p in paths):
        return ["BG", "HD", "SIZE"]
    return []


# ---------------------------------------------------------------- шығыс жолы
def output_path(src, suffix, ext, settings=None):
    folder = os.path.dirname(os.path.abspath(src))
    if settings is not None and settings.get("output_mode") == "folder" and settings.get("output_dir"):
        folder = settings.get("output_dir")
        os.makedirs(folder, exist_ok=True)
    base = os.path.splitext(os.path.basename(src))[0] + suffix
    p = os.path.join(folder, base + ext)
    i = 1
    while os.path.exists(p):
        p = os.path.join(folder, f"{base} ({i}){ext}")
        i += 1
    return p


def _q(settings, key, default):
    try:
        return int(settings.get(key)) if settings is not None else default
    except Exception:
        return default


# ---------------------------------------------------------------- суреттер
def load_image(src):
    register_plugins()
    try:
        im = Image.open(src)
        im.load()
    except Exception as e:
        ext = os.path.splitext(src)[1].lower()
        if ext in (".heic", ".heif"):
            raise UserError(tr("HEIC ашу үшін 'pillow-heif' керек: pip install pillow-heif")) from e
        raise UserError(tr("Суретті ашу мүмкін болмады: {name}").format(name=os.path.basename(src))) from e
    return im


def _has_alpha(im):
    return im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)


def _flatten(im, bg=(255, 255, 255)):
    if _has_alpha(im):
        rgba = im.convert("RGBA")
        base = Image.new("RGB", rgba.size, bg)
        base.paste(rgba, mask=rgba.getchannel("A"))
        return base
    return im.convert("RGB")


def _rgb_or_rgba(im):
    return im.convert("RGBA") if _has_alpha(im) else im.convert("RGB")


def _square(im):
    w, h = im.size
    if w == h:
        return im
    s = max(w, h)
    canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    canvas.paste(im, ((s - w) // 2, (s - h) // 2))
    return canvas


def save_image(im, out, fmt, settings=None, dpi=None, icc=None):
    register_plugins()
    jq = _q(settings, "jpeg_quality", 92)
    wq = _q(settings, "webp_quality", 90)
    kw = {}
    if dpi:
        try:
            kw["dpi"] = (float(dpi[0]), float(dpi[1]))
        except Exception:
            pass
    if fmt == "JPG":
        img = _flatten(im)
        extra = {"icc_profile": icc} if icc else {}
        img.save(out, "JPEG", quality=jq, optimize=True, progressive=True,
                 subsampling=0 if jq >= 90 else 2, **extra, **kw)
    elif fmt == "PNG":
        img = im if im.mode in ("RGB", "RGBA", "L", "LA", "P", "1", "I;16") else _rgb_or_rgba(im)
        extra = {"icc_profile": icc} if icc else {}
        img.save(out, "PNG", optimize=True, **extra, **kw)
    elif fmt == "WEBP":
        extra = {"icc_profile": icc} if icc else {}
        _rgb_or_rgba(im).save(out, "WEBP", quality=wq, method=4, **extra)
    elif fmt == "TIFF":
        extra = {"icc_profile": icc} if icc else {}
        _rgb_or_rgba(im).save(out, "TIFF", compression="tiff_lzw", **extra, **kw)
    elif fmt == "AVIF":
        if "AVIF" not in Image.SAVE:
            raise UserError(tr("AVIF үшін Pillow 11.3+ немесе 'pillow-avif-plugin' керек"))
        _rgb_or_rgba(im).save(out, "AVIF", quality=wq)
    elif fmt == "HEIC":
        if "HEIF" not in Image.SAVE:
            raise UserError(tr("HEIC сақтау үшін 'pillow-heif' керек: pip install pillow-heif"))
        _rgb_or_rgba(im).save(out, "HEIF", quality=jq)
    elif fmt == "BMP":
        _flatten(im).save(out, "BMP", **kw)
    elif fmt == "GIF":
        _rgb_or_rgba(im).save(out, "GIF")
    elif fmt == "ICO":
        sq = _square(im.convert("RGBA"))
        sizes = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256) if s <= max(sq.size)] or [(16, 16)]
        sq.save(out, "ICO", sizes=sizes)
    elif fmt == "PDF":
        res = float(dpi[0]) if dpi else 150.0
        _flatten(im).save(out, "PDF", resolution=res)
    else:
        raise UserError(tr("Қолдау жоқ формат: {fmt}").format(fmt=fmt))
    return out


def convert_image(src, fmt, settings=None):
    im = load_image(src)
    icc = im.info.get("icc_profile")
    dpi = im.info.get("dpi")
    out = output_path(src, "", EXT_FOR[fmt], settings)
    n = getattr(im, "n_frames", 1)
    if n > 1 and fmt in ("GIF", "WEBP"):
        frames, durs = [], []
        for fr in ImageSequence.Iterator(im):
            frames.append(fr.convert("RGBA"))
            durs.append(fr.info.get("duration", im.info.get("duration", 100)) or 100)
        if fmt == "GIF":
            frames[0].save(out, "GIF", save_all=True, append_images=frames[1:], duration=durs,
                           loop=im.info.get("loop", 0), disposal=2)
        else:
            frames[0].save(out, "WEBP", save_all=True, append_images=frames[1:], duration=durs,
                           loop=im.info.get("loop", 0), quality=_q(settings, "webp_quality", 90))
        return [out]
    if n > 1:
        im.seek(0)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    save_image(im, out, fmt, settings, dpi=dpi, icc=icc)
    return [out]


def thumbnail_png(path, size=180):
    """Мәзір ортасына арналған кішкентай сурет (PNG bytes) немесе None."""
    try:
        k = kind_of(path)
        if k == "image":
            register_plugins()
            im = Image.open(path)
            if im.format == "JPEG":
                im.draft("RGB", (size * 2, size * 2))  # үлкен JPEG-ті жылдам ашу
            if getattr(im, "n_frames", 1) > 1:
                im.seek(0)
            try:
                im = ImageOps.exif_transpose(im)
            except Exception:
                pass
            im = _rgb_or_rgba(im)
        elif k == "pdf":
            import fitz
            doc = fitz.open(path)
            pix = doc[0].get_pixmap(dpi=40, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            doc.close()
        else:
            return None
        im.thumbnail((size, size), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue()
    except Exception:
        return None


# ---------------------------------------------------------------- PDF
def _fitz():
    try:
        import fitz
        return fitz
    except Exception as e:
        raise UserError(tr("PDF үшін 'PyMuPDF' керек: pip install PyMuPDF")) from e


def pdf_to_images(src, fmt, settings=None, dpi=200, out_base_src=None):
    fitz = _fitz()
    base = out_base_src or src
    doc = fitz.open(src)
    outs = []
    try:
        many = len(doc) > 1
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            out = output_path(base, f"_p{i + 1}" if many else "", EXT_FOR[fmt], settings)
            save_image(img, out, fmt, settings, dpi=(dpi, dpi))
            outs.append(out)
    finally:
        doc.close()
    return outs


def pdf_to_docx(src, settings=None):
    try:
        from pdf2docx import Converter
    except Exception as e:
        raise UserError(tr("PDF → DOCX үшін 'pdf2docx' керек: pip install pdf2docx")) from e
    out = output_path(src, "", ".docx", settings)
    cv = Converter(src)
    try:
        cv.convert(out)
    finally:
        cv.close()
    return [out]


def pdf_to_txt(src, settings=None):
    fitz = _fitz()
    out = output_path(src, "", ".txt", settings)
    doc = fitz.open(src)
    try:
        text = "\n\n".join(p.get_text() for p in doc)
    finally:
        doc.close()
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    return [out]


# ---------------------------------------------------------------- Office (COM) / LibreOffice
WORD_CODES = {"PDF": 17, "DOCX": 16, "DOC": 0, "RTF": 6, "TXT": 7, "HTML": 10, "ODT": 23}
EXCEL_CODES = {"XLSX": 51, "XLS": 56, "CSV": 62, "ODS": 60, "HTML": 44}
PPT_CODES = {"PDF": 32, "PPTX": 24, "PPT": 1, "ODP": 35}


class _ComScope:
    def __enter__(self):
        import pythoncom
        pythoncom.CoInitialize()
        return self

    def __exit__(self, *a):
        import pythoncom
        pythoncom.CoUninitialize()


def _word_com(src, out, fmt):
    import win32com.client as wc
    with _ComScope():
        app = wc.DispatchEx("Word.Application")
        app.Visible = False
        app.DisplayAlerts = 0
        try:
            doc = app.Documents.Open(os.path.abspath(src), ConfirmConversions=False, ReadOnly=True,
                                     AddToRecentFiles=False, Visible=False)
            try:
                if fmt == "TXT":
                    doc.SaveAs2(out, FileFormat=7, Encoding=65001)
                else:
                    doc.SaveAs2(out, FileFormat=WORD_CODES[fmt])
            finally:
                doc.Close(False)
        finally:
            app.Quit()


def _excel_com(src, out, fmt):
    import win32com.client as wc
    with _ComScope():
        app = wc.DispatchEx("Excel.Application")
        app.Visible = False
        app.DisplayAlerts = False
        try:
            wb = app.Workbooks.Open(os.path.abspath(src), UpdateLinks=0, ReadOnly=True)
            try:
                if fmt == "PDF":
                    wb.ExportAsFixedFormat(0, out)
                else:
                    try:
                        wb.SaveAs(out, FileFormat=EXCEL_CODES[fmt])
                    except Exception:
                        if fmt == "CSV":
                            wb.SaveAs(out, FileFormat=6)
                        else:
                            raise
            finally:
                wb.Close(False)
        finally:
            app.Quit()


def _ppt_com(src, out, fmt):
    import win32com.client as wc
    with _ComScope():
        app = wc.Dispatch("PowerPoint.Application")
        pres = app.Presentations.Open(os.path.abspath(src), ReadOnly=True, Untitled=False, WithWindow=False)
        try:
            pres.SaveAs(out, PPT_CODES[fmt])
        finally:
            pres.Close()
            try:
                if app.Presentations.Count == 0:
                    app.Quit()
            except Exception:
                pass


def find_soffice():
    cands = [shutil.which("soffice"), shutil.which("libreoffice"),
             r"C:\Program Files\LibreOffice\program\soffice.exe",
             r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
             "/usr/bin/soffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


LO_FILTERS = {"PDF": "pdf", "DOCX": "docx", "DOC": "doc", "RTF": "rtf", "ODT": "odt",
              "TXT": "txt:Text (encoded):UTF8", "HTML": "html", "XLSX": "xlsx", "XLS": "xls",
              "CSV": "csv", "ODS": "ods", "PPTX": "pptx", "PPT": "ppt", "ODP": "odp"}


def _libreoffice(src, out, fmt):
    so = find_soffice()
    if not so:
        raise RuntimeError(tr('LibreOffice табылмады'))
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([so, "--headless", "--norestore", "--convert-to", LO_FILTERS[fmt],
                        "--outdir", td, os.path.abspath(src)],
                       check=True, timeout=300, creationflags=CREATE_NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        produced = [p for p in glob.glob(os.path.join(td, "*")) if os.path.isfile(p)]
        if not produced:
            raise RuntimeError(tr('LibreOffice файл жасамады'))
        shutil.move(produced[0], out)


def _python_fallback(src, out, fmt):
    k = kind_of(src)
    if k == "csv" and fmt == "XLSX":
        import csv
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        with open(src, "r", encoding="utf-8-sig", newline="") as f:
            sample = f.read(4096)
            f.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            except Exception:
                dialect = csv.excel
            for row in csv.reader(f, dialect):
                ws.append(row)
        wb.save(out)
        return True
    if k == "excel" and fmt == "CSV" and src.lower().endswith((".xlsx", ".xlsm")):
        import csv
        from openpyxl import load_workbook
        wb = load_workbook(src, read_only=True, data_only=True)
        ws = wb.active
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            for row in ws.iter_rows(values_only=True):
                w.writerow(["" if v is None else v for v in row])
        return True
    if k == "text" and fmt == "DOCX":
        import docx
        d = docx.Document()
        with open(src, "r", encoding="utf-8", errors="replace") as f:
            for line in f.read().splitlines():
                d.add_paragraph(line)
        d.save(out)
        return True
    if k == "word" and fmt == "TXT" and src.lower().endswith(".docx"):
        import docx
        d = docx.Document(src)
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(p.text for p in d.paragraphs))
        return True
    if k == "text" and fmt == "PDF":
        fitz = _fitz()
        font = None
        for c in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if os.path.exists(c):
                font = c
                break
        with open(src, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        doc = fitz.open()
        lines = text.splitlines() or [""]
        per_page = 52
        for i in range(0, len(lines), per_page):
            page = doc.new_page(width=595, height=842)
            chunk = "\n".join(lines[i:i + per_page])
            if font:
                page.insert_font(fontname="F0", fontfile=font)
                page.insert_textbox(fitz.Rect(50, 50, 545, 800), chunk, fontsize=11, fontname="F0")
            else:
                page.insert_textbox(fitz.Rect(50, 50, 545, 800), chunk, fontsize=11)
        doc.save(out)
        doc.close()
        return True
    return False


def office_convert(src, fmt, settings=None):
    k = kind_of(src)
    if fmt == "PNG":  # құжат -> PDF -> суреттер
        with tempfile.TemporaryDirectory() as td:
            tmp_pdf = os.path.join(td, "doc.pdf")
            _office_to(src, tmp_pdf, "PDF", k)
            return pdf_to_images(tmp_pdf, "PNG", settings, dpi=150, out_base_src=src)
    out = output_path(src, "", EXT_FOR[fmt], settings)
    _office_to(src, out, fmt, k)
    return [out]


def _office_to(src, out, fmt, k):
    errors = []
    if k in ("csv", "text"):
        try:
            if _python_fallback(src, out, fmt):
                return
        except Exception as e:
            errors.append(f"python: {e}")
    if IS_WIN:
        try:
            if k in ("word", "text"):
                _word_com(src, out, fmt)
            elif k in ("excel", "csv"):
                _excel_com(src, out, fmt)
            elif k == "ppt":
                _ppt_com(src, out, fmt)
            if os.path.exists(out):
                return
        except Exception as e:
            errors.append(f"MS Office: {e}")
    try:
        _libreoffice(src, out, fmt)
        return
    except Exception as e:
        errors.append(f"LibreOffice: {e}")
    try:
        if _python_fallback(src, out, fmt):
            return
    except Exception as e:
        errors.append(f"python: {e}")
    raise UserError(tr('Құжатты түрлендіру үшін Microsoft Office немесе LibreOffice керек.\n') +
                    "\n".join(errors[-2:]))


# ---------------------------------------------------------------- негізгі диспетчер
def convert(src, fmt, settings=None):
    k = kind_of(src)
    if k == "image":
        return convert_image(src, fmt, settings)
    if k == "pdf":
        if fmt == "DOCX":
            return pdf_to_docx(src, settings)
        if fmt == "TXT":
            return pdf_to_txt(src, settings)
        if fmt in WRITABLE_IMAGE:
            return pdf_to_images(src, fmt, settings)
    if k in ("word", "text", "excel", "csv", "ppt"):
        return office_convert(src, fmt, settings)
    raise UserError(tr("{name}: бұл түрлендіруге қолдау жоқ ({fmt})").format(name=os.path.basename(src), fmt=fmt))


# ---------------------------------------------------------------- фон өшіру
_rembg_lock = threading.Lock()
_rembg = {"session": None, "model": None}

BG_MODELS = [("u2net", "U2Net — әмбебап (ұсынылады)"),
             ("isnet-general-use", "ISNet — нақтырақ шеттер"),
             ("u2netp", "U2Net-P — жылдам, жеңіл"),
             ("u2net_human_seg", "Адамдарға арналған"),
             ("birefnet-general", "BiRefNet — ең сапалы (баяу)")]


def remove_background(src, settings=None, progress=None):
    try:
        from rembg import new_session, remove
    except Exception as e:
        raise UserError(tr('Фон өшіру үшін AI кітапханасы керек:\npip install rembg onnxruntime')) from e
    model = (settings.get("bg_model") if settings is not None else None) or "u2net"
    with _rembg_lock:
        if _rembg["session"] is None or _rembg["model"] != model:
            if progress:
                progress(tr('AI моделі дайындалуда (алғашқы рет жүктеледі)…'))
            _rembg["session"] = new_session(model)
            _rembg["model"] = model
        session = _rembg["session"]
    im = load_image(src)
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    if progress:
        progress(tr('Фон өшірілуде…'))
    res = remove(im.convert("RGBA"), session=session, post_process_mask=True)
    out = output_path(src, "_nobg", ".png", settings)
    res.save(out, "PNG", optimize=True)
    return [out]


# ---------------------------------------------------------------- сапа жақсарту
def find_realesrgan():
    names = ("realesrgan-ncnn-vulkan.exe", "realesrgan-ncnn-vulkan")
    for d in (os.path.join(app_data_dir(), "tools"), os.path.join(resource_dir(), "tools")):
        if not os.path.isdir(d):
            continue
        for n in names:
            hits = glob.glob(os.path.join(d, "**", n), recursive=True)
            if hits:
                return hits[0]
    return None


def _classic_enhance(im, scale):
    alpha = None
    if _has_alpha(im):
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        rgb = rgba.convert("RGB")
    else:
        rgb = im.convert("RGB")
    w, h = rgb.size
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    try:
        import cv2
        import numpy as np
        a = np.asarray(rgb)
        if w * h <= 6_000_000:
            a = cv2.fastNlMeansDenoisingColored(a, None, 3, 3, 7, 21)
        if (nw, nh) != (w, h):
            a = cv2.resize(a, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB)
        l_, a_, b_ = cv2.split(lab)
        l_ = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8)).apply(l_)
        a = cv2.cvtColor(cv2.merge((l_, a_, b_)), cv2.COLOR_LAB2RGB)
        blur = cv2.GaussianBlur(a, (0, 0), sigmaX=1.0 + 0.3 * scale)
        a = cv2.addWeighted(a, 1.6, blur, -0.6, 0)
        res = Image.fromarray(a)
    except ImportError:
        from PIL import ImageEnhance, ImageFilter
        res = rgb.resize((nw, nh), Image.LANCZOS)
        res = res.filter(ImageFilter.UnsharpMask(radius=1.6, percent=120, threshold=2))
        res = ImageEnhance.Contrast(res).enhance(1.05)
    if alpha is not None:
        res = res.convert("RGBA")
        res.putalpha(alpha.resize((nw, nh), Image.LANCZOS))
    return res


def enhance_image(src, settings=None, progress=None):
    scale = float(settings.get("enhance_scale") if settings is not None else 2) or 2
    im = load_image(src)
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    longest = max(im.size)
    if longest * scale > 8000:
        scale = max(1.0, 8000 / longest)
    target = (max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale))))
    exe = find_realesrgan() if (settings is None or settings.get("enhance_ai")) else None
    res = None
    if exe:
        try:
            if progress:
                progress(tr('AI арқылы сапа жақсартылуда (Real-ESRGAN)…'))
            with tempfile.TemporaryDirectory() as td:
                inp = os.path.join(td, "in.png")
                outp = os.path.join(td, "out.png")
                _rgb_or_rgba(im).save(inp)
                subprocess.run([exe, "-i", inp, "-o", outp, "-n", "realesrgan-x4plus", "-s", "4"],
                               cwd=os.path.dirname(exe), check=True, timeout=1800,
                               creationflags=CREATE_NO_WINDOW,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                res = Image.open(outp)
                res.load()
                if res.size != target:
                    res = res.resize(target, Image.LANCZOS)
        except Exception:
            res = None
    if res is None:
        if progress:
            progress(tr('Сапа жақсартылуда…'))
        res = _classic_enhance(im, scale)
    cur = current_label(src)
    fmt = cur if cur in ("JPG", "PNG", "WEBP", "TIFF") else "PNG"
    if _has_alpha(res) and fmt == "JPG":
        fmt = "PNG"
    out = output_path(src, "_hd", EXT_FOR[fmt], settings)
    if fmt == "JPG" and settings is not None:
        class _S:  # сапаны жоғары ұстау
            def get(self, k):
                return 97 if k == "jpeg_quality" else settings.get(k)
        save_image(res, out, fmt, _S(), dpi=im.info.get("dpi"), icc=im.info.get("icc_profile"))
    else:
        save_image(res, out, fmt, settings, dpi=im.info.get("dpi"), icc=im.info.get("icc_profile"))
    return [out]


# ---------------------------------------------------------------- өлшем
UNITS = ("px", "mm", "cm", "in")


def unit_factor(unit, dpi):
    """1 бірлік неше пиксель."""
    return {"px": 1.0, "mm": dpi / 25.4, "cm": dpi / 2.54, "in": float(dpi)}[unit]


def resize_image(src, width, height, unit="px", dpi=300, mode="stretch", fmt=None, settings=None):
    """mode: stretch (созу) | fill (кесіп толтыру) | fit (сыйғызу, өріспен)"""
    f = unit_factor(unit, dpi)
    tw, th = max(1, int(round(width * f))), max(1, int(round(height * f)))
    if tw * th > 400_000_000:
        raise UserError(tr('Өлшем тым үлкен'))
    im = load_image(src)
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    if im.mode not in ("RGB", "RGBA", "L", "LA"):
        im = _rgb_or_rgba(im)
    if mode == "fill":
        res = ImageOps.fit(im, (tw, th), Image.LANCZOS)
    elif mode == "fit":
        color = (0, 0, 0, 0) if _has_alpha(im) else (255, 255, 255)
        if not _has_alpha(im):
            im = im.convert("RGB")
        res = ImageOps.pad(im, (tw, th), Image.LANCZOS, color=color)
    else:
        res = im.resize((tw, th), Image.LANCZOS)
    label = fmt or current_label(src)
    if label not in WRITABLE_IMAGE and label != "PDF":
        label = "PNG"
    out = output_path(src, f"_{tw}x{th}", EXT_FOR[label], settings)
    save_image(res, out, label, settings, dpi=(dpi, dpi), icc=im.info.get("icc_profile"))
    return [out]


def image_info(src):
    im = load_image(src)
    dpi = im.info.get("dpi")
    d = 300
    if dpi:
        try:
            d = int(round(float(dpi[0]))) or 300
        except Exception:
            pass
    if d < 30:
        d = 300
    return im.size, d
