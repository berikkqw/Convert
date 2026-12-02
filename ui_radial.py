"""Дөңгелек шыны мәзір: сыртқы сақина — форматтар, ішкі сақина — құралдар (фон / HD / өлшем)."""
import math

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import (QBrush, QColor, QCursor, QFont, QGuiApplication, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import QWidget

import engine
from i18n import files as n_files, tr
from ui_theme import blur_pixmap, lerp_color, radial_colors, with_alpha

TOOL_LABELS = {"BG": "Фон", "HD": "HD", "SIZE": "Өлшем"}
TOOL_HINTS = {"BG": "Фонды өшіру", "HD": "Сапасын жақсарту", "SIZE": "Өлшемін өзгерту"}
MARGIN = 30


def _clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t, s=1.35):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def _wedge(c, rin, rout, start, span, gap):
    """Сақина бөлігі. Бұрыш: 0° — жоғары, сағат тілімен."""
    path = QPainterPath()
    go = math.degrees(gap / 2 / max(rout, 1))
    gi = math.degrees(gap / 2 / max(rin, 1))
    a0o, a1o = start + go, start + span - go
    a0i, a1i = start + gi, start + span - gi
    if a1i <= a0i:
        a0i = a1i = start + span / 2
    orect = QRectF(c.x() - rout, c.y() - rout, 2 * rout, 2 * rout)
    irect = QRectF(c.x() - rin, c.y() - rin, 2 * rin, 2 * rin)
    path.arcMoveTo(orect, 90 - a0o)
    path.arcTo(orect, 90 - a0o, -(a1o - a0o))
    path.arcTo(irect, 90 - a1i, (a1i - a0i))
    path.closeSubpath()
    return path


class _Sector:
    __slots__ = ("key", "label", "ring", "index", "count", "hover")

    def __init__(self, key, label, ring, index, count):
        self.key, self.label, self.ring, self.index, self.count = key, label, ring, index, count
        self.hover = 0.0


class RadialMenu(QWidget):
    actionChosen = Signal(str, list)   # "fmt:PNG" / "tool:BG", файлдар
    dismissed = Signal()

    def __init__(self, settings):
        super().__init__(None)
        self.s = settings
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.files = []
        self.sectors = []
        self.hovered = None          # _Sector | "hub" | None
        self.mode = "drop"
        self.got_drop = False
        self.colors = radial_colors("glass")
        self._bg = None
        self._thumb = None
        self._title = ""
        self._sub = ""
        self._lin = 0.0
        self._closing = False
        self._chosen = None
        self._hub_hover = 0.0
        self._size = 440
        self._doc_label = ""
        self._anim = QVariantAnimation(self)
        self._anim.valueChanged.connect(self._on_anim)
        self._anim.finished.connect(self._on_anim_done)
        self._tick = QTimer(self)
        self._tick.setInterval(16)
        self._tick.timeout.connect(self._step)

    # ------------------------------------------------------------ көрсету / жабу
    def popup(self, files, mode="drop", center=None):
        self._anim.stop()
        self.mode = mode
        self.got_drop = False
        self._closing = False
        self._chosen = None
        self.hovered = None
        self.colors = radial_colors(self.s.get("theme"))
        self._size = int(self.s.get("menu_size") or 440)
        W = self._size + 2 * MARGIN
        center = center or QCursor.pos()
        screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
        sg = screen.geometry()
        x = min(max(center.x() - W // 2, sg.left()), sg.right() - W + 1)
        y = min(max(center.y() - W // 2, sg.top()), sg.bottom() - W + 1)
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint
        flags |= Qt.Tool | Qt.WindowDoesNotAcceptFocus
        if self.isVisible():
            self.hide()
        self.setWindowFlags(flags)
        self.setGeometry(x, y, W, W)
        self._grab_background(screen, QRect(x, y, W, W))
        self.set_files(files)
        self._lin = 0.0
        self.show()
        self.raise_()
        self._run_anim(1.0, 300)
        self._tick.start()

    def dismiss(self, chosen=None):
        if not self.isVisible() or self._closing:
            return
        self._closing = True
        self._chosen = chosen
        self._run_anim(0.0, 230 if chosen else 170)

    def contains_global(self, gp):
        """Глобал нүкте дөңгелектің ішінде ме?"""
        if not self.isVisible():
            return False
        lp = self.mapFromGlobal(gp)
        c = self._center()
        return math.hypot(lp.x() - c.x(), lp.y() - c.y()) <= self._size / 2 + 6

    def _run_anim(self, end, ms):
        speed = float(self.s.get("animation_speed") or 1.0)
        self._anim.stop()
        self._anim.setStartValue(float(self._lin))
        self._anim.setEndValue(float(end))
        self._anim.setDuration(max(60, int(ms / max(0.3, speed))))
        self._anim.start()

    def _on_anim(self, v):
        self._lin = float(v)
        self.update()

    def _on_anim_done(self):
        if self._closing:
            self._tick.stop()
            self.hide()

    def hideEvent(self, e):
        self._tick.stop()
        self._closing = False
        self.dismissed.emit()
        super().hideEvent(e)

    def _grab_background(self, screen, rect):
        self._bg = None
        try:
            sg = screen.geometry()
            local = rect.translated(-sg.topLeft())
            pix = screen.grabWindow(0, local.x(), local.y(), local.width(), local.height())
            if not pix.isNull():
                self._bg = blur_pixmap(pix, self.colors["blur"])
        except Exception:
            self._bg = None

    # ------------------------------------------------------------ мазмұн
    def set_files(self, files):
        self.files = list(files or [])
        imgfmts = self.s.get("image_formats") or ["PNG", "JPG"]
        if self.files:
            targets = engine.targets_for_many(self.files, imgfmts)
            tools = engine.tools_for(self.files)
        else:
            targets = list(imgfmts)
            tools = ["BG", "HD", "SIZE"]
        self.sectors = [_Sector("fmt:" + f, f, "fmt", i, len(targets)) for i, f in enumerate(targets)]
        self.sectors += [_Sector("tool:" + t, tr(TOOL_LABELS[t]), "tool", i, len(tools)) for i, t in enumerate(tools)]
        self._thumb = None
        if self.files:
            n = len(self.files)
            first = self.files[0]
            label = engine.current_label(first)
            self._title = n_files(1) + " · " + label if n == 1 else n_files(n)
            data = engine.thumbnail_png(first, 200)
            if data:
                pm = QPixmap()
                if pm.loadFromData(data):
                    self._thumb = pm
            self._doc_label = label
            self._sub = "" if targets or tools else tr('Қолдау жоқ формат')
        else:
            self._title = tr('Тастаңыз')
            self._sub = tr('файлды секторға')
            self._doc_label = ""
        self.update()

    # ------------------------------------------------------------ геометрия
    def _geom(self):
        R = self._size / 2
        has_tools = any(s.ring == "tool" for s in self.sectors)
        hub = R * 0.30
        if has_tools:
            tools = (hub + 7, R * 0.53)
            fmt = (R * 0.53 + 7, R)
        else:
            tools = None
            fmt = (hub + 7, R)
        return R, hub, tools, fmt

    def _center(self):
        return QPointF(self.width() / 2, self.height() / 2)

    def _sector_at(self, pos):
        c = self._center()
        dx, dy = pos.x() - c.x(), pos.y() - c.y()
        d = math.hypot(dx, dy)
        R, hub, tools, fmt = self._geom()
        if d <= hub + 3:
            return "hub"
        if d > R + 10:
            return None
        ang = (math.degrees(math.atan2(dx, -dy)) + 360) % 360
        ring = "tool" if tools and d < tools[1] + 3 else "fmt"
        items = [s for s in self.sectors if s.ring == ring]
        if not items:
            return None
        span = 360 / len(items)
        idx = int(((ang + span / 2) % 360) // span)
        return items[idx] if idx < len(items) else None

    # ------------------------------------------------------------ анимация қадамы
    def _step(self):
        changed = False
        speed = float(self.s.get("animation_speed") or 1.0)
        k = min(1.0, 0.24 * speed)
        for s in self.sectors:
            t = 1.0 if s is self.hovered else 0.0
            if abs(s.hover - t) > 0.004:
                s.hover += (t - s.hover) * k
                changed = True
            elif s.hover != t:
                s.hover = t
                changed = True
        th = 1.0 if self.hovered == "hub" else 0.0
        if abs(self._hub_hover - th) > 0.004:
            self._hub_hover += (th - self._hub_hover) * k
            changed = True
        if changed:
            self.update()

    def _set_hover(self, h):
        if h is not self.hovered:
            self.hovered = h
            self.update()

    # ------------------------------------------------------------ тышқан (click режимі)
    def mouseMoveEvent(self, e):
        if not self._closing:
            self._set_hover(self._sector_at(e.position()))

    def mouseReleaseEvent(self, e):
        if self._closing:
            return
        s = self._sector_at(e.position())
        if isinstance(s, _Sector):
            self._choose(s)
        else:
            self.dismiss()

    def mousePressEvent(self, e):
        if self._sector_at(e.position()) is None:
            self.dismiss()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(e)

    def leaveEvent(self, e):
        if self.mode == "click":
            self._set_hover(None)

    def _choose(self, s):
        files = list(self.files)
        self.dismiss(chosen=s)
        if files:
            self.actionChosen.emit(s.key, files)

    # ------------------------------------------------------------ drag & drop режимі
    @staticmethod
    def _local_files(mime):
        if not mime.hasUrls():
            return []
        return [u.toLocalFile() for u in mime.urls() if u.isLocalFile() and u.toLocalFile()]

    def dragEnterEvent(self, e):
        files = self._local_files(e.mimeData())
        if not files:
            e.ignore()
            return
        if files != self.files:
            self.set_files(files)
        e.setDropAction(Qt.CopyAction)
        e.accept()
        self._set_hover(self._sector_at(e.position()))

    def dragMoveEvent(self, e):
        s = self._sector_at(e.position())
        self._set_hover(s)
        if isinstance(s, _Sector):
            e.setDropAction(Qt.CopyAction)
            e.accept()
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self._set_hover(None)

    def dropEvent(self, e):
        s = self._sector_at(e.position())
        files = self._local_files(e.mimeData())
        if isinstance(s, _Sector) and files:
            self.got_drop = True
            e.setDropAction(Qt.CopyAction)
            e.accept()
            self.files = files
            self._choose(s)
        else:
            e.ignore()
            self.dismiss()

    # ------------------------------------------------------------ сурет салу
    def paintEvent(self, ev):
        lin = self._lin
        if lin <= 0.001:
            return
        col = self.colors
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self._closing:
            op = ease_out_cubic(lin)
            sc = 0.86 + 0.14 * lin
        else:
            op = ease_out_cubic(_clamp(lin * 1.4))
            sc = 0.62 + 0.38 * ease_out_back(lin)
        W = self.width()
        c = self._center()
        R, hub, tools, fmt = self._geom()

        p.setOpacity(op)
        p.translate(c)
        p.scale(sc, sc)
        p.translate(-c)

        # көлеңке
        sr = R + 26
        g = QRadialGradient(QPointF(c.x(), c.y() + 10), sr)
        g.setColorAt(0.0, col["shadow"])
        g.setColorAt(max(0.0, (R - 14) / sr), col["shadow"])
        g.setColorAt(1.0, with_alpha(col["shadow"], 0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(c.x(), c.y() + 10), sr, sr)

        disc = QPainterPath()
        disc.addEllipse(c, R, R)
        p.save()
        p.setClipPath(disc)
        if self._bg is not None:
            # фон экранға қатысты қозғалмайды (шын шыны эффектісі)
            tw = W / sc
            p.drawPixmap(QRectF(c.x() - tw / 2, c.y() - tw / 2, tw, tw), self._bg, QRectF(self._bg.rect()))
        else:
            p.fillPath(disc, with_alpha(col["tint"], max(col["tint"].alpha(), 215)))
        p.fillPath(disc, col["tint"])
        sheen = QLinearGradient(c.x(), c.y() - R, c.x(), c.y() + R)
        sheen.setColorAt(0.0, QColor(255, 255, 255, col["sheen"]))
        sheen.setColorAt(0.45, QColor(255, 255, 255, 0))
        sheen.setColorAt(1.0, QColor(255, 255, 255, int(col["sheen"] * 0.25)))
        p.fillPath(disc, sheen)

        # секторлар
        order = 0
        for ring_name, radii in (("tool", tools), ("fmt", fmt)):
            if radii is None:
                continue
            items = [s for s in self.sectors if s.ring == ring_name]
            if not items:
                continue
            span = 360 / len(items)
            rin, rout = radii
            for s in items:
                if self._closing:
                    appear = 1.0
                else:
                    appear = ease_out_cubic(_clamp(lin * 1.6 - order * 0.045))
                order += 1
                if appear <= 0.001:
                    continue
                self._paint_sector(p, c, s, rin, rout, s.index * span - span / 2, span, appear, op, ring_name)
        p.setOpacity(op)
        self._paint_hub(p, c, hub)
        p.restore()

        # жиек (rim)
        rim = QLinearGradient(c.x(), c.y() - R, c.x(), c.y() + R)
        rim.setColorAt(0.0, col["rim_top"])
        rim.setColorAt(1.0, col["rim_bottom"])
        p.setPen(QPen(QBrush(rim), 1.4))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, R - 0.7, R - 0.7)
        p.end()

    def _paint_sector(self, p, c, s, rin, rout, start, span, appear, op, ring):
        col = self.colors
        h = s.hover
        chosen = self._chosen is s
        off = (1 - appear) * 16
        grow = 5 * h + (8 * (1 - self._lin) if chosen else 0)
        gap = 7 if ring == "fmt" else 6
        path = _wedge(c, rin + off * 0.4, rout - 2 + grow - off * 0.2, start, span, gap)
        fill = lerp_color(col["sector"], col["hover"], h if not chosen else 1.0)
        p.setOpacity(op * appear)
        p.setPen(QPen(fill, 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fill)
        p.drawPath(path)
        p.setPen(QPen(lerp_color(col["border"], with_alpha(QColor(255, 255, 255), 120), h), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        if h > 0.02:  # ішкі жарқырау
            glow = QRadialGradient(c, rout + grow)
            glow.setColorAt(rin / (rout + grow), QColor(255, 255, 255, 0))
            glow.setColorAt(1.0, QColor(255, 255, 255, int(70 * h)))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawPath(path)
        # жазу
        mid = math.radians(start + span / 2)
        rm = (rin + rout) / 2 + grow * 0.3
        pt = QPointF(c.x() + math.sin(mid) * rm, c.y() - math.cos(mid) * rm)
        R = self._size / 2
        f = QFont("Segoe UI Variable Display")
        f.setStyleStrategy(QFont.PreferAntialias)
        if ring == "fmt":
            f.setPixelSize(max(11, int(R * (0.085 if len(s.label) <= 4 else 0.07) * (1 + 0.06 * h))))
            f.setWeight(QFont.Bold)
        else:
            f.setPixelSize(max(10, int(R * 0.058 * (1 + 0.06 * h))))
            f.setWeight(QFont.DemiBold)
        p.setFont(f)
        tc = lerp_color(col["text"], col["hover_text"], h if not chosen else 1.0)
        box = QRectF(pt.x() - 60, pt.y() - 20, 120, 40)
        if col["glass"]:
            p.setPen(QColor(0, 0, 0, 50) if not col["dark"] else QColor(0, 0, 0, 90))
            p.drawText(box.translated(0, 1), Qt.AlignCenter, s.label)
        p.setPen(tc)
        p.drawText(box, Qt.AlignCenter, s.label)

    def _paint_hub(self, p, c, hub):
        col = self.colors
        hh = self._hub_hover
        r = hub * (1 + 0.03 * hh)
        p.setPen(QPen(col["border"], 1.0))
        p.setBrush(col["hub"])
        p.drawEllipse(c, r, r)
        hs = QLinearGradient(c.x(), c.y() - r, c.x(), c.y() + r)
        hs.setColorAt(0, QColor(255, 255, 255, int(col["sheen"] * 0.8)))
        hs.setColorAt(0.6, QColor(255, 255, 255, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(hs)
        p.drawEllipse(c, r, r)

        R = self._size / 2
        title = self._title
        sub = self._sub
        if isinstance(self.hovered, _Sector):
            if self.hovered.ring == "tool":
                sub = tr(TOOL_HINTS.get(self.hovered.key.split(":", 1)[1], ""))
            else:
                sub = "→ " + self.hovered.label
        tw, th = r * 1.30, r * 0.78
        img_rect = QRectF(c.x() - tw / 2, c.y() - r * 0.62, tw, th)
        if self._thumb is not None:
            pm = self._thumb
            ratio = min(img_rect.width() / pm.width(), img_rect.height() / pm.height())
            dw, dh = pm.width() * ratio, pm.height() * ratio
            dr = QRectF(c.x() - dw / 2, img_rect.center().y() - dh / 2, dw, dh)
            clip = QPainterPath()
            clip.addRoundedRect(dr, 6, 6)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(dr, pm, QRectF(pm.rect()))
            p.restore()
            p.setPen(QPen(QColor(255, 255, 255, 120), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(dr, 6, 6)
        elif self.files:
            dw, dh = r * 0.62, r * 0.78
            dr = QRectF(c.x() - dw / 2, img_rect.center().y() - dh / 2, dw, dh)
            p.setPen(QPen(col["border"], 1))
            p.setBrush(with_alpha(col["accent"], 200))
            p.drawRoundedRect(dr, 7, 7)
            f = QFont("Segoe UI Variable Display")
            f.setPixelSize(max(9, int(R * 0.05)))
            f.setWeight(QFont.Bold)
            p.setFont(f)
            p.setPen(col["hover_text"])
            p.drawText(dr, Qt.AlignCenter, self._doc_label[:5])
        else:
            # бос күй: жебе белгісі
            p.setPen(QPen(col["text"], max(2.0, R * 0.012), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            a = r * 0.22
            cy = img_rect.center().y()
            p.drawLine(QPointF(c.x(), cy - a), QPointF(c.x(), cy + a))
            p.drawLine(QPointF(c.x() - a * 0.6, cy + a * 0.4), QPointF(c.x(), cy + a))
            p.drawLine(QPointF(c.x() + a * 0.6, cy + a * 0.4), QPointF(c.x(), cy + a))

        f = QFont("Segoe UI Variable Display")
        f.setPixelSize(max(10, int(R * 0.055)))
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(col["text"])
        p.drawText(QRectF(c.x() - r, c.y() + r * 0.22, 2 * r, r * 0.34), Qt.AlignCenter, title)
        if sub:
            f.setPixelSize(max(9, int(R * 0.045)))
            f.setWeight(QFont.Normal)
            p.setFont(f)
            p.setPen(col["sub"])
            p.drawText(QRectF(c.x() - r, c.y() + r * 0.52, 2 * r, r * 0.30), Qt.AlignCenter, sub)
