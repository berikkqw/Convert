"""Тақырыптар: «Шыны» (glass) және «Жүйелік» (system). Түстер, бұлыңғырлау, QSS."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QGuiApplication, QIcon, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QRadialGradient)

import winsys


def is_dark():
    d = winsys.system_dark()
    if d is not None:
        return d
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def accent():
    c = winsys.system_accent()
    if c:
        return QColor(*c)
    return QColor("#5b8cff")


def rgba(r, g, b, a):
    return QColor(int(r), int(g), int(b), int(a))


def with_alpha(c, a):
    q = QColor(c)
    q.setAlpha(int(max(0, min(255, a))))
    return q


def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t),
                  int(a.alpha() + (b.alpha() - a.alpha()) * t))


def radial_colors(mode):
    dark = is_dark()
    acc = accent()
    glass = mode != "system"
    if glass and dark:
        c = dict(tint=rgba(16, 18, 26, 95), sector=rgba(255, 255, 255, 20), border=rgba(255, 255, 255, 46),
                 hub=rgba(255, 255, 255, 30), text=rgba(255, 255, 255, 240), sub=rgba(255, 255, 255, 170),
                 sheen=70, rim_top=rgba(255, 255, 255, 190), rim_bottom=rgba(255, 255, 255, 35),
                 shadow=rgba(0, 0, 0, 120), blur=14)
    elif glass:
        c = dict(tint=rgba(255, 255, 255, 80), sector=rgba(255, 255, 255, 70), border=rgba(255, 255, 255, 170),
                 hub=rgba(255, 255, 255, 110), text=rgba(22, 22, 30, 240), sub=rgba(22, 22, 30, 160),
                 sheen=90, rim_top=rgba(255, 255, 255, 230), rim_bottom=rgba(255, 255, 255, 60),
                 shadow=rgba(0, 0, 0, 80), blur=14)
    elif dark:
        c = dict(tint=rgba(32, 32, 36, 242), sector=rgba(50, 50, 56, 245), border=rgba(255, 255, 255, 24),
                 hub=rgba(42, 42, 48, 250), text=rgba(255, 255, 255, 240), sub=rgba(255, 255, 255, 150),
                 sheen=18, rim_top=rgba(255, 255, 255, 60), rim_bottom=rgba(255, 255, 255, 15),
                 shadow=rgba(0, 0, 0, 130), blur=24)
    else:
        c = dict(tint=rgba(243, 243, 246, 244), sector=rgba(255, 255, 255, 245), border=rgba(0, 0, 0, 22),
                 hub=rgba(250, 250, 252, 252), text=rgba(24, 24, 30, 240), sub=rgba(24, 24, 30, 140),
                 sheen=30, rim_top=rgba(255, 255, 255, 200), rim_bottom=rgba(0, 0, 0, 25),
                 shadow=rgba(0, 0, 0, 70), blur=24)
    c["hover"] = with_alpha(acc, 205 if glass else 235)
    c["hover_text"] = QColor(255, 255, 255) if acc.lightnessF() < 0.72 else QColor(20, 20, 25)
    c["accent"] = acc
    c["dark"] = dark
    c["glass"] = glass
    return c


def blur_pixmap(pix, strength=14):
    """Жылдам «frosted glass»: кішірейту → үлкейту (екі саты)."""
    if pix is None or pix.isNull():
        return None
    img = pix.toImage()
    w, h = img.width(), img.height()
    k1 = max(2, strength // 3)
    s1 = img.scaled(max(1, w // k1), max(1, h // k1), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    s2 = s1.scaled(max(1, s1.width() // 3), max(1, s1.height() // 3), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    u1 = s2.scaled(s1.width(), s1.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    u2 = u1.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    out = QPixmap.fromImage(u2)
    out.setDevicePixelRatio(pix.devicePixelRatio())
    return out


def window_palette(mode, backdrop):
    dark = is_dark()
    acc = accent()
    glass = mode != "system"
    if dark:
        fg, sub = "#f3f3f6", "rgba(255,255,255,160)"
        border = "rgba(255,255,255,26)"
        hover = "rgba(255,255,255,22)"
        field = "rgba(255,255,255,16)" if glass else "#2d2d31"
        if backdrop:
            root = "rgba(14,16,24,70)" if glass else "rgba(30,30,32,200)"
        else:
            root = "#191b22" if glass else "#202020"
        card = "rgba(255,255,255,15)" if glass else "#2b2b2e"
    else:
        fg, sub = "#17171c", "rgba(0,0,0,150)"
        border = "rgba(0,0,0,22)" if not glass else "rgba(255,255,255,170)"
        hover = "rgba(0,0,0,14)"
        field = "rgba(255,255,255,150)" if glass else "#ffffff"
        if backdrop:
            root = "rgba(255,255,255,70)" if glass else "rgba(243,243,243,210)"
        else:
            root = "#eef1f7" if glass else "#f3f3f3"
        card = "rgba(255,255,255,120)" if glass else "#ffffff"
    return dict(fg=fg, sub=sub, border=border, hover=hover, field=field, root=root, card=card,
                acc=acc.name(), acc_text="#ffffff" if acc.lightnessF() < 0.72 else "#111111", dark=dark)


def window_qss(mode, backdrop):
    p = window_palette(mode, backdrop)
    return f"""
* {{ font-family: 'Segoe UI Variable Text', 'Segoe UI', sans-serif; font-size: 10pt; color: {p['fg']}; }}
QWidget#Root {{ background: {p['root']}; }}
QWidget#Side {{ background: transparent; }}
QWidget#Page, QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QFrame#Card {{ background: {p['card']}; border: 1px solid {p['border']}; border-radius: 14px; }}
QLabel {{ background: transparent; }}
QLabel#H1 {{ font-size: 20pt; font-weight: 600; }}
QLabel#H2 {{ font-size: 12pt; font-weight: 600; }}
QLabel#Sub {{ color: {p['sub']}; }}
QLabel#Brand {{ font-size: 13pt; font-weight: 700; }}
QPushButton {{ background: {p['field']}; border: 1px solid {p['border']}; border-radius: 9px; padding: 7px 14px; }}
QPushButton:hover {{ background: {p['hover']}; }}
QPushButton:pressed {{ padding-top: 8px; padding-bottom: 6px; }}
QPushButton:disabled {{ color: {p['sub']}; }}
QPushButton#Primary {{ background: {p['acc']}; color: {p['acc_text']}; border: none; font-weight: 600; }}
QPushButton#Primary:hover {{ background: {p['acc']}; border: 2px solid rgba(255,255,255,90); }}
QPushButton#Nav {{ background: transparent; border: none; text-align: left; padding: 10px 14px; border-radius: 10px; font-size: 10.5pt; }}
QPushButton#Nav:hover {{ background: {p['hover']}; }}
QPushButton#Nav:checked {{ background: {p['card']}; border: 1px solid {p['border']}; font-weight: 600; }}
QPushButton#Chip {{ border-radius: 12px; padding: 12px 6px; font-weight: 700; font-size: 11pt; min-width: 70px; }}
QPushButton#Chip:hover {{ background: {p['acc']}; color: {p['acc_text']}; border-color: {p['acc']}; }}
QPushButton#Theme {{ border-radius: 12px; padding: 14px; font-weight: 600; text-align: left; }}
QPushButton#Theme:checked {{ border: 2px solid {p['acc']}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {p['field']}; border: 1px solid {p['border']}; border-radius: 8px; padding: 6px 10px; min-height: 20px; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {'#2b2b2e' if p['dark'] else '#ffffff'}; border: 1px solid {p['border']}; selection-background-color: {p['acc']}; selection-color: {p['acc_text']}; outline: none; padding: 4px; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: none; }}
QCheckBox {{ spacing: 10px; background: transparent; }}
QCheckBox::indicator {{ width: 38px; height: 20px; border-radius: 10px; background: {p['field']}; border: 1px solid {p['border']}; }}
QCheckBox::indicator:checked {{ background: {p['acc']}; border: 1px solid {p['acc']}; }}
QRadioButton {{ background: transparent; spacing: 8px; }}
QSlider::groove:horizontal {{ height: 4px; background: {p['border']}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {p['acc']}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {p['acc']}; width: 18px; height: 18px; margin: -8px 0; border-radius: 9px; border: 3px solid {'#2b2b2e' if p['dark'] else '#ffffff'}; }}
QListWidget {{ background: transparent; border: none; }}
QListWidget::item {{ padding: 8px; border-radius: 8px; }}
QListWidget::item:hover {{ background: {p['hover']}; }}
QListWidget::item:selected {{ background: {p['hover']}; color: {p['fg']}; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {'#2b2b2e' if p['dark'] else '#ffffff'}; border: 1px solid {p['border']}; padding: 5px; border-radius: 6px; }}
"""


def make_app_icon(size=256):
    """Бағдарлама белгісі: шыны дөңгелек + сегменттер."""
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    c = QPointF(size / 2, size / 2)
    r = size * 0.46
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor("#8ec5ff"))
    g.setColorAt(1, QColor("#7b5cff"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(c, r, r)
    # сегменттер
    p.setPen(QPen(QColor(255, 255, 255, 230), size * 0.035))
    import math
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        p.drawLine(QPointF(c.x() + math.sin(a) * r * 0.42, c.y() - math.cos(a) * r * 0.42),
                   QPointF(c.x() + math.sin(a) * r * 0.98, c.y() - math.cos(a) * r * 0.98))
    p.setBrush(QColor(255, 255, 255, 235))
    p.setPen(Qt.NoPen)
    p.drawEllipse(c, r * 0.34, r * 0.34)
    sheen = QLinearGradient(0, c.y() - r, 0, c.y())
    sheen.setColorAt(0, QColor(255, 255, 255, 110))
    sheen.setColorAt(1, QColor(255, 255, 255, 0))
    path = QPainterPath()
    path.addEllipse(c, r, r)
    p.fillPath(path, sheen)
    p.end()
    return QIcon(pix)
