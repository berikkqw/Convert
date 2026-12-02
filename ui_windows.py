"""Терезелер: хабарлама (toast), өлшем диалогы, басты терезе + баптаулар."""
import os

from PySide6.QtCore import (QEasingCurve, QPoint, QPointF, QPropertyAnimation, QRectF, QSize, Qt,
                            QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
                               QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QLineEdit, QPushButton, QScrollArea, QSlider, QSpinBox, QStackedWidget, QVBoxLayout,
                               QWidget)

import engine
from i18n import LANGUAGES, tr
import winsys
from config import ALL_IMAGE_FORMATS, APP_TITLE, VERSION, app_data_dir
from ui_theme import blur_pixmap, is_dark, radial_colors, window_qss, with_alpha


def setup_backdrop(widget, settings):
    """Win11 Acrylic/Mica. Терезе көрсетілгеннен кейін шақыру керек."""
    ok = winsys.apply_backdrop(widget.winId(), glass=settings.get("theme") != "system", dark=is_dark())
    widget.setStyleSheet(window_qss(settings.get("theme"), ok and widget.testAttribute(Qt.WA_TranslucentBackground)))
    return ok


# ====================================================================== Toast
class Toast(QWidget):
    def __init__(self, settings):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                         Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.s = settings
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(380, 92)
        self.title = ""
        self.text = ""
        self.kind = "info"
        self.path = None
        self._bg = None
        self._phase = 0.0
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.fade_out)
        self._spin = QTimer(self)
        self._spin.setInterval(16)
        self._spin.timeout.connect(self._spin_step)
        self._pos_anim = QPropertyAnimation(self, b"pos", self)
        self._pos_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._op_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._op_anim.finished.connect(self._op_done)
        self._fading = False

    def show_message(self, title, text, kind="info", path=None, timeout=3800, on_click=None, force=False):
        if not self.s.get("notifications") and kind != "error" and not force:
            return
        self.title, self.text, self.kind, self.path = title, text, kind, path
        self.on_click = on_click
        scr = QGuiApplication.primaryScreen()
        ag = scr.availableGeometry()
        end = QPoint(ag.right() - self.width() - 16, ag.bottom() - self.height() - 16)
        self.colors = radial_colors(self.s.get("theme"))
        if not self.isVisible() or self._fading:
            self._fading = False
            self._op_anim.stop()
            try:
                local = end - scr.geometry().topLeft()
                pix = scr.grabWindow(0, local.x(), local.y(), self.width(), self.height())
                self._bg = blur_pixmap(pix, 16)
            except Exception:
                self._bg = None
            self.move(end + QPoint(40, 0))
            self.setWindowOpacity(0.0)
            self.show()
            self._pos_anim.stop()
            self._pos_anim.setDuration(320)
            self._pos_anim.setStartValue(end + QPoint(40, 0))
            self._pos_anim.setEndValue(end)
            self._pos_anim.start()
            self._op_anim.setDuration(220)
            self._op_anim.setStartValue(0.0)
            self._op_anim.setEndValue(1.0)
            self._op_anim.start()
        self.update()
        if kind == "busy":
            self._spin.start()
            self._hide_timer.stop()
        else:
            self._spin.stop()
            self._hide_timer.start(timeout if kind != "error" else 7000)

    def fade_out(self):
        self._fading = True
        self._op_anim.stop()
        self._op_anim.setDuration(260)
        self._op_anim.setStartValue(self.windowOpacity())
        self._op_anim.setEndValue(0.0)
        self._op_anim.start()

    def _op_done(self):
        if self._fading:
            self._fading = False
            self._spin.stop()
            self.hide()

    def _spin_step(self):
        self._phase = (self._phase + 0.02) % 1.0
        self.update()

    def mouseReleaseEvent(self, e):
        cb = getattr(self, "on_click", None)
        if cb:
            self.on_click = None
            cb()
        elif self.path:
            winsys.reveal_in_explorer(self.path)
        if self.kind != "busy":
            self.fade_out()

    def paintEvent(self, e):
        col = self.colors if hasattr(self, "colors") else radial_colors("glass")
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 16, 16)
        p.setClipPath(path)
        if self._bg is not None:
            p.drawPixmap(r, self._bg, QRectF(self._bg.rect()))
        else:
            p.fillPath(path, with_alpha(col["tint"], 230))
        p.fillPath(path, with_alpha(col["tint"], max(col["tint"].alpha(), 150)))
        p.setClipping(False)
        p.setPen(QPen(col["border"], 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        # белгі
        ic = QRectF(18, 26, 40, 40)
        colors = {"ok": QColor("#2fbf71"), "error": QColor("#e5484d"), "busy": col["accent"], "info": col["accent"]}
        c = colors.get(self.kind, col["accent"])
        if self.kind == "busy":
            p.setPen(QPen(with_alpha(c, 60), 4))
            p.drawEllipse(ic.adjusted(4, 4, -4, -4))
            p.setPen(QPen(c, 4, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ic.adjusted(4, 4, -4, -4), int(-self._phase * 360 * 16), 100 * 16)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawEllipse(ic)
            p.setPen(QPen(QColor("white"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            if self.kind == "ok":
                p.drawPolyline([QPointF(29, 46), QPointF(36, 53), QPointF(48, 39)])
            elif self.kind == "error":
                p.drawLine(QPointF(31, 39), QPointF(45, 53))
                p.drawLine(QPointF(45, 39), QPointF(31, 53))
            else:
                p.drawLine(QPointF(38, 43), QPointF(38, 55))
                p.drawPoint(QPointF(38, 37))
        f = QFont("Segoe UI Variable Display")
        f.setPixelSize(15)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(col["text"])
        fm_w = self.width() - 86
        p.drawText(QRectF(72, 18, fm_w, 24), int(Qt.AlignLeft) | int(Qt.AlignVCenter),
                   p.fontMetrics().elidedText(self.title, Qt.ElideRight, int(fm_w)))
        f.setPixelSize(12)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(col["sub"])
        p.drawText(QRectF(72, 42, fm_w, 36), int(Qt.AlignLeft) | int(Qt.AlignTop) | int(Qt.TextWordWrap), self.text)
        p.end()


# ====================================================================== Hotkey
class HotkeyEdit(QPushButton):
    """Басып, жаңа перне тіркесімін басыңыз. pynput форматында сақталады: <ctrl>+<shift>+x"""
    changed = Signal(str)

    def __init__(self, value):
        super().__init__()
        self.value = value
        self.recording = False
        self.setFocusPolicy(Qt.StrongFocus)
        self.clicked.connect(self._start)
        self._refresh()

    @staticmethod
    def pretty(v):
        if not v:
            return "—"
        return " + ".join(part.strip("<>").capitalize() for part in v.split("+"))

    def _refresh(self):
        self.setText(tr('Пернені басыңыз…') if self.recording else self.pretty(self.value))

    def _start(self):
        self.recording = True
        self._refresh()
        self.setFocus()

    def focusOutEvent(self, e):
        self.recording = False
        self._refresh()
        super().focusOutEvent(e)

    def keyPressEvent(self, e):
        if not self.recording:
            return super().keyPressEvent(e)
        key = e.key()
        if key == Qt.Key_Escape:
            self.recording = False
            self._refresh()
            return
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
            return
        mods = e.modifiers()
        parts = []
        if mods & Qt.ControlModifier:
            parts.append("<ctrl>")
        if mods & Qt.AltModifier:
            parts.append("<alt>")
        if mods & Qt.ShiftModifier:
            parts.append("<shift>")
        if mods & Qt.MetaModifier:
            parts.append("<cmd>")
        name = None
        if Qt.Key_F1 <= key <= Qt.Key_F24:
            name = f"<f{key - Qt.Key_F1 + 1}>"
        elif Qt.Key_A <= key <= Qt.Key_Z:
            name = chr(ord("a") + key - Qt.Key_A)
        elif Qt.Key_0 <= key <= Qt.Key_9:
            name = chr(ord("0") + key - Qt.Key_0)
        elif key == Qt.Key_Space:
            name = "<space>"
        elif key == Qt.Key_Insert:
            name = "<insert>"
        if not name or not parts:
            return  # кемінде бір модификатор + перне
        self.value = "+".join(parts + [name])
        self.recording = False
        self._refresh()
        self.changed.emit(self.value)


# ====================================================================== Resize
PRESETS = [
    ("Өз өлшемім", None),
    ("3×4 см — құжатқа фото", (30, 40, "mm", 300, "fill")),
    ("3.5×4.5 см — паспорт/виза", (35, 45, "mm", 300, "fill")),
    ("10×15 см — фото басу", (100, 150, "mm", 300, "fill")),
    ("A4 — 210×297 мм", (210, 297, "mm", 300, "fit")),
    ("A5 — 148×210 мм", (148, 210, "mm", 300, "fit")),
    ("1080×1080 px — Instagram", (1080, 1080, "px", 72, "fill")),
    ("1080×1350 px — Instagram портрет", (1080, 1350, "px", 72, "fill")),
    ("1080×1920 px — Stories / Reels", (1080, 1920, "px", 72, "fill")),
    ("1920×1080 px — Full HD", (1920, 1080, "px", 72, "fill")),
]
UNIT_NAMES = [("px", "px — пиксель"), ("mm", "мм — миллиметр"), ("cm", "см — сантиметр"), ("in", "дюйм")]


class ResizeDialog(QDialog):
    def __init__(self, files, settings, parent=None):
        super().__init__(parent)
        self.files = files
        self.s = settings
        self.setWindowTitle(tr('Өлшемін өзгерту'))
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setAttribute(Qt.WA_TranslucentBackground, winsys.supports_backdrop())
        try:
            (w0, h0), dpi = engine.image_info(files[0])
        except Exception:
            (w0, h0), dpi = (1000, 1000), 300
        self.orig = (w0, h0)
        self.ratio = h0 / max(1, w0)
        self.px = [float(w0), float(h0)]
        self._busy = False

        root = QWidget(self)
        root.setObjectName("Root")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(12)
        t = QLabel(tr('Өлшемін өзгерту'))
        t.setObjectName("H2")
        lay.addWidget(t)
        name = os.path.basename(files[0]) + (f"  (+{len(files) - 1})" if len(files) > 1 else "")
        info = QLabel(name + "\n" + tr("Қазіргі өлшемі: {w} × {h} px · {dpi} DPI").format(w=w0, h=h0, dpi=dpi))
        info.setObjectName("Sub")
        lay.addWidget(info)

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(10)
        self.preset = QComboBox()
        for label, _ in PRESETS:
            self.preset.addItem(tr(label))
        g.addWidget(QLabel(tr('Дайын өлшем')), 0, 0)
        g.addWidget(self.preset, 0, 1, 1, 3)

        self.unit = QComboBox()
        for k, label in UNIT_NAMES:
            self.unit.addItem(tr(label), k)
        self.dpi = QSpinBox()
        self.dpi.setRange(30, 2400)
        self.dpi.setValue(dpi)
        self.dpi.setSuffix(" DPI")
        g.addWidget(QLabel(tr('Бірлік')), 1, 0)
        g.addWidget(self.unit, 1, 1)
        g.addWidget(self.dpi, 1, 2, 1, 2)

        self.w = QDoubleSpinBox()
        self.h = QDoubleSpinBox()
        for sp in (self.w, self.h):
            sp.setRange(0.01, 100000)
            sp.setDecimals(0)
            sp.setKeyboardTracking(False)
        self.lock = QPushButton("🔗")
        self.lock.setCheckable(True)
        self.lock.setChecked(True)
        self.lock.setToolTip(tr('Пропорцияны сақтау'))
        self.lock.setFixedWidth(44)
        g.addWidget(QLabel(tr('Ені × Биіктігі')), 2, 0)
        g.addWidget(self.w, 2, 1)
        g.addWidget(self.lock, 2, 2)
        g.addWidget(self.h, 2, 3)

        self.mode = QComboBox()
        self.mode.addItem(tr('Созу (пропорция бұзылуы мүмкін)'), "stretch")
        self.mode.addItem(tr('Кесіп толтыру (ортасынан)'), "fill")
        self.mode.addItem(tr('Сыйғызу (бос өріспен)'), "fit")
        g.addWidget(QLabel(tr('Режим')), 3, 0)
        g.addWidget(self.mode, 3, 1, 1, 3)

        self.fmt = QComboBox()
        self.fmt.addItem(tr('Бастапқы формат'), None)
        for f in ("JPG", "PNG", "WEBP", "TIFF", "PDF"):
            self.fmt.addItem(f, f)
        g.addWidget(QLabel(tr('Формат')), 4, 0)
        g.addWidget(self.fmt, 4, 1, 1, 3)
        lay.addLayout(g)

        self.result = QLabel()
        self.result.setObjectName("Sub")
        lay.addWidget(self.result)

        row = QHBoxLayout()
        row.addStretch(1)
        cancel = QPushButton(tr('Болдырмау'))
        ok = QPushButton(tr('Сақтау'))
        ok.setObjectName("Primary")
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)

        self.unit.currentIndexChanged.connect(self._show)
        self.dpi.valueChanged.connect(self._dpi_changed)
        self.w.valueChanged.connect(lambda v: self._edited(0, v))
        self.h.valueChanged.connect(lambda v: self._edited(1, v))
        self.preset.currentIndexChanged.connect(self._preset)
        self.lock.toggled.connect(lambda on: self._edited(0, self.w.value()) if on else None)
        self._show()
        self.resize(470, 0)

    def showEvent(self, e):
        super().showEvent(e)
        setup_backdrop(self, self.s)

    def _factor(self):
        return engine.unit_factor(self.unit.currentData(), self.dpi.value())

    def _show(self):
        self._busy = True
        f = self._factor()
        dec = 0 if self.unit.currentData() == "px" else (1 if self.unit.currentData() == "mm" else 2)
        for sp, v in ((self.w, self.px[0]), (self.h, self.px[1])):
            sp.setDecimals(dec)
            sp.setValue(v / f)
        self._busy = False
        self._update_result()

    def _edited(self, idx, val):
        if self._busy:
            return
        f = self._factor()
        self.px[idx] = val * f
        if self.lock.isChecked():
            if idx == 0:
                self.px[1] = self.px[0] * self.ratio
            else:
                self.px[0] = self.px[1] / self.ratio
        self._show()

    def _dpi_changed(self):
        if self.unit.currentData() == "px":
            self._update_result()
            return
        # физикалық өлшем сақталады, пиксель қайта есептеледі
        f = self._factor()
        self.px = [self.w.value() * f, self.h.value() * f]
        self._update_result()

    def _preset(self, i):
        data = PRESETS[i][1]
        if not data:
            return
        w, h, unit, dpi, mode = data
        self._busy = True
        self.lock.setChecked(False)
        self.unit.setCurrentIndex([u for u, _ in UNIT_NAMES].index(unit))
        self.dpi.setValue(dpi)
        self.mode.setCurrentIndex(["stretch", "fill", "fit"].index(mode))
        f = engine.unit_factor(unit, dpi)
        self.px = [w * f, h * f]
        self._busy = False
        self._show()

    def _update_result(self):
        w, h = int(round(self.px[0])), int(round(self.px[1]))
        d = self.dpi.value()
        self.result.setText(tr("Нәтиже: {w} × {h} px  ·  {mw:.1f} × {mh:.1f} мм  ·  {d} DPI").format(w=w, h=h, mw=w / d * 25.4, mh=h / d * 25.4, d=d))

    def values(self):
        f = self._factor()
        return dict(width=self.px[0] / f, height=self.px[1] / f, unit=self.unit.currentData(),
                    dpi=self.dpi.value(), mode=self.mode.currentData(), fmt=self.fmt.currentData())


# ====================================================================== Drop zone
class DropZone(QWidget):
    filesDropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(170)
        self.setCursor(Qt.PointingHandCursor)
        self._hl = 0.0
        self._target = 0.0
        self._t = QTimer(self)
        self._t.setInterval(16)
        self._t.timeout.connect(self._step)
        self.thumb = None
        self.caption = tr('Файлдарды осында сүйреңіз немесе басып таңдаңыз')
        self.sub = tr('Суреттер · PDF · Word · Excel · PowerPoint · TXT · CSV')

    def _step(self):
        self._hl += (self._target - self._hl) * 0.2
        if abs(self._hl - self._target) < 0.01:
            self._hl = self._target
            self._t.stop()
        self.update()

    def _set(self, v):
        self._target = v
        self._t.start()

    def enterEvent(self, e):
        self._set(0.5)

    def leaveEvent(self, e):
        self._set(0.0)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._set(1.0)

    def dragLeaveEvent(self, e):
        self._set(0.0)

    def dropEvent(self, e):
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        self._set(0.0)
        if files:
            e.setDropAction(Qt.CopyAction)
            e.accept()
            self.filesDropped.emit(files)

    def mouseReleaseEvent(self, e):
        files, _ = QFileDialog.getOpenFileNames(self, tr('Файл таңдау'))
        if files:
            self.filesDropped.emit(files)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        dark = is_dark()
        acc = radial_colors("glass")["accent"]
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        base = QColor(255, 255, 255, 14) if dark else QColor(255, 255, 255, 110)
        p.setBrush(base if self._hl < 0.01 else with_alpha(acc, int(25 + 45 * self._hl)))
        pen = QPen(with_alpha(acc, int(110 + 145 * self._hl)), 2, Qt.DashLine)
        pen.setDashPattern([6, 5])
        p.setPen(pen)
        p.drawRoundedRect(r, 18, 18)
        fg = QColor(255, 255, 255, 235) if dark else QColor(20, 20, 28, 230)
        cy = r.center().y()
        if self.thumb is not None:
            pm = self.thumb
            th = min(r.height() - 40, 120)
            ratio = th / max(1, pm.height())
            dw = pm.width() * ratio
            dr = QRectF(r.center().x() - dw / 2, r.top() + 14, dw, th)
            p.drawPixmap(dr, pm, QRectF(pm.rect()))
            cy = dr.bottom() + 22
        else:
            # бұлт-жебе белгісі
            p.setPen(QPen(acc, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            x = r.center().x()
            y0 = cy - 40
            p.drawLine(QPointF(x, y0), QPointF(x, y0 + 30))
            p.drawLine(QPointF(x - 10, y0 + 10), QPointF(x, y0))
            p.drawLine(QPointF(x + 10, y0 + 10), QPointF(x, y0))
            p.drawLine(QPointF(x - 18, y0 + 38), QPointF(x + 18, y0 + 38))
            cy += 10
        f = QFont("Segoe UI Variable Display")
        f.setPixelSize(15)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(fg)
        p.drawText(QRectF(r.left(), cy - 12, r.width(), 24), Qt.AlignCenter, self.caption)
        f.setPixelSize(12)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(with_alpha(fg, 150))
        p.drawText(QRectF(r.left(), cy + 12, r.width(), 22), Qt.AlignCenter, self.sub)


# ====================================================================== Main window
def card(title=None, sub=None):
    fr = QFrame()
    fr.setObjectName("Card")
    lay = QVBoxLayout(fr)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    if title:
        t = QLabel(title)
        t.setObjectName("H2")
        lay.addWidget(t)
    if sub:
        s = QLabel(sub)
        s.setObjectName("Sub")
        s.setWordWrap(True)
        lay.addWidget(s)
    return fr, lay


def row(label, widget, sub=None):
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 2, 0, 2)
    v = QVBoxLayout()
    v.setSpacing(0)
    l = QLabel(label)
    v.addWidget(l)
    if sub:
        s = QLabel(sub)
        s.setObjectName("Sub")
        s.setWordWrap(True)
        v.addWidget(s)
    h.addLayout(v, 1)
    h.addWidget(widget, 0, Qt.AlignRight | Qt.AlignVCenter)
    return w


class MainWindow(QWidget):
    settingsChanged = Signal(str)
    actionRequested = Signal(str, list)
    testMenu = Signal()
    checkUpdates = Signal()

    def __init__(self, settings, icon):
        super().__init__()
        self.s = settings
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(icon)
        self.resize(1000, 700)
        self.setMinimumSize(820, 560)
        self._translucent = winsys.supports_backdrop()
        self.setAttribute(Qt.WA_TranslucentBackground, self._translucent)
        self.files = []
        self._first_close = True

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        root = QWidget()
        root.setObjectName("Root")
        outer.addWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(14, 14, 14, 14)
        h.setSpacing(14)

        # бүйір панель
        side = QWidget()
        side.setObjectName("Side")
        side.setFixedWidth(210)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(6, 8, 6, 8)
        sv.setSpacing(4)
        brand = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icon.pixmap(30, 30))
        brand.addWidget(ic)
        bl = QLabel(APP_TITLE)
        bl.setObjectName("Brand")
        brand.addWidget(bl, 1)
        sv.addLayout(brand)
        sv.addSpacing(14)
        self.nav = QButtonGroup(self)
        self.stack = QStackedWidget()
        for i, (txt, builder) in enumerate(((tr('⇄   Түрлендіру'), self._page_convert),
                                            (tr('⚙   Баптаулар'), self._page_settings),
                                            (tr('?   Нұсқаулық'), self._page_help))):
            b = QPushButton(txt)
            b.setObjectName("Nav")
            b.setCheckable(True)
            self.nav.addButton(b, i)
            sv.addWidget(b)
            self.stack.addWidget(builder())
        self.nav.button(0).setChecked(True)
        self.nav.idClicked.connect(self._go)
        sv.addStretch(1)
        self.status = QLabel()
        self.status.setObjectName("Sub")
        self.status.setWordWrap(True)
        sv.addWidget(self.status)
        ver = QLabel(f"v{VERSION}")
        ver.setObjectName("Sub")
        sv.addWidget(ver)
        h.addWidget(side)
        h.addWidget(self.stack, 1)

        self._page_anim = QVariantAnimation(self)
        self._page_anim.setDuration(240)
        self._page_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.apply_theme()

    # ------------------------------------------------------------ жалпы
    def _go(self, i):
        if i == self.stack.currentIndex():
            return
        self.stack.setCurrentIndex(i)
        w = self.stack.currentWidget()
        start = w.pos()
        self._page_anim.stop()
        try:
            self._page_anim.valueChanged.disconnect()
        except Exception:
            pass
        self._page_anim.setStartValue(24.0)
        self._page_anim.setEndValue(0.0)
        self._page_anim.valueChanged.connect(lambda v: w.move(start.x(), start.y() + int(v)))
        self._page_anim.start()

    def apply_theme(self):
        if self.isVisible():
            setup_backdrop(self, self.s)
        else:
            self.setStyleSheet(window_qss(self.s.get("theme"), False))
        for b in getattr(self, "_theme_btns", []):
            b.setChecked(b.property("val") == self.s.get("theme"))

    def showEvent(self, e):
        super().showEvent(e)
        setup_backdrop(self, self.s)

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        if self._first_close:
            self._first_close = False
            self.settingsChanged.emit("__hidden__")

    def set_status(self, text):
        self.status.setText(text)

    def _set(self, key, value):
        self.s.set(key, value)
        self.settingsChanged.emit(key)

    def _scroll(self, inner):
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setWidget(inner)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return sa

    # ------------------------------------------------------------ 1. Түрлендіру
    def _page_convert(self):
        page = QWidget()
        page.setObjectName("Page")
        v = QVBoxLayout(page)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(14)
        t = QLabel(tr('Түрлендіру'))
        t.setObjectName("H1")
        v.addWidget(t)
        s = QLabel(tr('Файлды осы жерге тастаңыз — немесе кез келген жерде Ctrl басып тұрып файлды сүйреңіз.'))
        s.setObjectName("Sub")
        v.addWidget(s)
        self.drop = DropZone()
        self.drop.filesDropped.connect(self.load_files)
        v.addWidget(self.drop)

        self.fmt_card, fl = card(tr('Форматқа айналдыру'))
        self.fmt_grid = QGridLayout()
        self.fmt_grid.setSpacing(8)
        fl.addLayout(self.fmt_grid)
        v.addWidget(self.fmt_card)

        self.tool_card, tl = card(tr('Құралдар'))
        tool_row = QHBoxLayout()
        for key, txt in (("tool:BG", tr('✂  Фонды өшіру')), ("tool:HD", tr('✦  Сапасын жақсарту')),
                         ("tool:SIZE", tr('⤢  Өлшемін өзгерту'))):
            b = QPushButton(txt)
            b.setMinimumHeight(44)
            b.clicked.connect(lambda _=False, k=key: self.actionRequested.emit(k, list(self.files)))
            tool_row.addWidget(b)
        tl.addLayout(tool_row)
        v.addWidget(self.tool_card)

        rc, rl = card(tr('Соңғы нәтижелер'), tr('Екі рет басу — папкада көрсету'))
        self.recent = QListWidget()
        self.recent.setMinimumHeight(110)
        self.recent.itemDoubleClicked.connect(lambda it: winsys.reveal_in_explorer(it.data(Qt.UserRole)))
        rl.addWidget(self.recent)
        v.addWidget(rc, 1)
        self.fmt_card.hide()
        self.tool_card.hide()
        return self._scroll(page)

    def load_files(self, files):
        self.files = [f for f in files if os.path.isfile(f)]
        while self.fmt_grid.count():
            it = self.fmt_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not self.files:
            return
        targets = engine.targets_for_many(self.files, self.s.get("image_formats") or ALL_IMAGE_FORMATS)
        for i, f in enumerate(targets):
            b = QPushButton(f)
            b.setObjectName("Chip")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k="fmt:" + f: self.actionRequested.emit(k, list(self.files)))
            self.fmt_grid.addWidget(b, i // 6, i % 6)
        self.fmt_card.setVisible(bool(targets))
        self.tool_card.setVisible(bool(engine.tools_for(self.files)))
        data = engine.thumbnail_png(self.files[0], 260)
        pm = QPixmap()
        self.drop.thumb = pm if data and pm.loadFromData(data) else None
        n = len(self.files)
        self.drop.caption = os.path.basename(self.files[0]) if n == 1 else tr("{n} файл таңдалды").format(n=n)
        self.drop.sub = tr('Басқа файл таңдау үшін басыңыз немесе жаңасын тастаңыз')
        self.drop.update()
        self.nav.button(0).setChecked(True)
        self._go(0)

    def add_results(self, paths):
        for p in paths:
            it = QListWidgetItem("✓  " + os.path.basename(p))
            it.setToolTip(p)
            it.setData(Qt.UserRole, p)
            self.recent.insertItem(0, it)
        while self.recent.count() > 50:
            self.recent.takeItem(self.recent.count() - 1)

    # ------------------------------------------------------------ 2. Баптаулар
    def _check(self, key, text=None):
        c = QCheckBox(text or "")
        c.setChecked(bool(self.s.get(key)))
        c.toggled.connect(lambda on: self._set(key, on))
        return c

    def _combo(self, key, items):
        cb = QComboBox()
        for val, label in items:
            cb.addItem(label, val)
        idx = max(0, cb.findData(self.s.get(key)))
        cb.setCurrentIndex(idx)
        cb.currentIndexChanged.connect(lambda i: self._set(key, cb.itemData(i)))
        return cb

    def _slider(self, key, lo, hi, scale=1, fmt="{}"):
        box = QWidget()
        hl = QHBoxLayout(box)
        hl.setContentsMargins(0, 0, 0, 0)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(lo, hi)
        sl.setFixedWidth(200)
        sl.setValue(int(round(float(self.s.get(key)) * scale)))
        lab = QLabel(fmt.format(sl.value() / scale if scale != 1 else sl.value()))
        lab.setMinimumWidth(48)
        hl.addWidget(sl)
        hl.addWidget(lab)

        def changed(v):
            val = v / scale if scale != 1 else v
            lab.setText(fmt.format(val))
            self._set(key, val)
        sl.valueChanged.connect(changed)
        return box

    def _page_settings(self):
        page = QWidget()
        page.setObjectName("Page")
        v = QVBoxLayout(page)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(14)
        t = QLabel(tr('Баптаулар'))
        t.setObjectName("H1")
        v.addWidget(t)

        # --- Көрініс
        c, l = card(tr('Көрініс'), tr('Дөңгелек мәзір мен терезелердің стилі'))
        th = QHBoxLayout()
        self._theme_btns = []
        for val, title, desc in (("glass", tr('◍  Шыны'), tr('Мөлдір, артындағы бұлыңғыр (Acrylic)')),
                                 ("system", tr('▣  Жүйелік'), tr('Windows түстері, Mica, тұтас'))):
            b = QPushButton(f"{title}\n{desc}")
            b.setObjectName("Theme")
            b.setCheckable(True)
            b.setProperty("val", val)
            b.setMinimumHeight(70)
            b.clicked.connect(lambda _=False, vv=val: self._set_theme(vv))
            th.addWidget(b)
            self._theme_btns.append(b)
        l.addLayout(th)
        l.addWidget(row(tr('Тіл · Язык · Language'), self._combo("language", LANGUAGES)))
        l.addWidget(row(tr('Мәзір өлшемі'), self._slider("menu_size", 320, 620, 1, "{} px")))
        l.addWidget(row(tr('Анимация жылдамдығы'), self._slider("animation_speed", 5, 20, 10, "{:.1f}×")))
        test = QPushButton(tr('Мәзірді сынау'))
        test.setObjectName("Primary")
        test.clicked.connect(self.testMenu.emit)
        l.addWidget(test, 0, Qt.AlignLeft)
        v.addWidget(c)

        # --- Басқару
        c, l = card(tr('Басқару'), tr('Дөңгелек мәзірді қалай ашу керек'))
        l.addWidget(row(tr('Пернені басып тұрып файлды сүйреу'), self._check("drag_enabled"),
                        tr('Пернені ұстап, файлды тышқанмен апарсаңыз — мәзір ашылады, керек форматқа тастайсыз')))
        l.addWidget(row(tr('Перне'), self._combo("drag_modifier", [("ctrl", "Ctrl"), ("alt", "Alt"),
                                                               ("shift", "Shift"), ("win", "Win"),
                                                               ("none", tr('Пернесіз (әр сүйреуде)'))])))
        l.addWidget(row(tr('Тек Explorer / жұмыс үстелінен'), self._check("drag_only_explorer"),
                        tr('Браузерде мәтін белгілегенде кездейсоқ ашылмайды')))
        l.addWidget(row(tr('Пернені екі рет басу'), self._check("double_tap_enabled"),
                        tr('Тышқанды файлдың үстіне апарып, перне ×2 — мәзір сол файлға ашылады')))
        l.addWidget(row(tr('Екі рет басылатын перне'), self._combo("double_tap_key", [("ctrl", "Ctrl"), ("alt", "Alt"),
                                                                                  ("shift", "Shift")])))
        hk = HotkeyEdit(self.s.get("hotkey"))
        hk.setMinimumWidth(180)
        hk.changed.connect(lambda val: self._set("hotkey", val))
        l.addWidget(row(tr('Жылдам перне (таңдалған файлға)'), self._check("hotkey_enabled"),
                        tr('Explorer-де файлды таңдап, тіркесімді басыңыз')))
        l.addWidget(row(tr('Тіркесім'), hk, tr('Басыңыз да, жаңа тіркесімді енгізіңіз')))
        v.addWidget(c)

        # --- Түрлендіру
        c, l = card(tr('Түрлендіру'))
        l.addWidget(row(tr('JPG / HEIC сапасы'), self._slider("jpeg_quality", 50, 100)))
        l.addWidget(row(tr('WEBP / AVIF сапасы'), self._slider("webp_quality", 40, 100)))
        fl = QLabel(tr('Мәзірдегі сурет форматтары'))
        l.addWidget(fl)
        grid = QGridLayout()
        cur = set(self.s.get("image_formats") or [])
        self._fmt_checks = {}
        for i, f in enumerate(ALL_IMAGE_FORMATS):
            cb = QCheckBox(f)
            cb.setChecked(f in cur)
            cb.toggled.connect(self._formats_changed)
            self._fmt_checks[f] = cb
            grid.addWidget(cb, i // 5, i % 5)
        l.addLayout(grid)
        out = QWidget()
        oh = QHBoxLayout(out)
        oh.setContentsMargins(0, 0, 0, 0)
        self.out_mode = QComboBox()
        self.out_mode.addItem(tr('Файлдың жанына'), "beside")
        self.out_mode.addItem(tr('Бөлек папкаға'), "folder")
        self.out_mode.setCurrentIndex(max(0, self.out_mode.findData(self.s.get("output_mode"))))
        self.out_btn = QPushButton(self._short(self.s.get("output_dir")) or tr('Папка таңдау…'))
        self.out_btn.clicked.connect(self._pick_dir)
        self.out_btn.setVisible(self.s.get("output_mode") == "folder")
        self.out_mode.currentIndexChanged.connect(self._out_mode)
        oh.addWidget(self.out_mode)
        oh.addWidget(self.out_btn)
        l.addWidget(row(tr('Нәтижені сақтау'), out))
        l.addWidget(row(tr('Дайын болғанда папканы ашу'), self._check("open_folder_after")))
        v.addWidget(c)

        # --- AI
        c, l = card(tr('AI құралдары'))
        l.addWidget(row(tr('Фон өшіру моделі'), self._combo("bg_model", [(k, tr(v)) for k, v in engine.BG_MODELS]),
                        tr('Алғашқы рет модель интернеттен жүктеледі (40–200 МБ)')))
        l.addWidget(row(tr('Сапа жақсарту — үлкейту'), self._combo("enhance_scale", [(1, tr('1× (тек тазалау)')),
                                                                                 (2, "2×"), (3, "3×"), (4, "4×")])))
        exe = engine.find_realesrgan()
        l.addWidget(row(tr('Real-ESRGAN (нейрожелі)'), self._check("enhance_ai"),
                        (tr('Табылды: ') + exe) if exe else
                        tr('Табылмады — классикалық әдіс қолданылады. Real-ESRGAN ncnn-vulkan архивін «tools» папкасына шешсеңіз, AI өзі қосылады.')))
        ob = QPushButton(tr('tools папкасын ашу'))
        ob.clicked.connect(self._open_tools)
        l.addWidget(ob, 0, Qt.AlignLeft)
        v.addWidget(c)

        # --- Жүйе
        c, l = card(tr('Жүйе'))
        l.addWidget(row(tr('Windows-пен бірге іске қосу'), self._check("autostart"),
                        tr('Терезе жабылса да, бағдарлама трейде (сағат жанында) жұмыс істей береді')))
        l.addWidget(row(tr('Хабарламалар'), self._check("notifications")))
        v.addWidget(c)

        # --- Жаңарту
        c, l = card(tr('Жаңарту'))
        vl = QLabel(tr('Қазіргі нұсқа: {v}').format(v=VERSION))
        l.addWidget(vl)
        src = QLineEdit(self.s.get("update_source") or "")
        src.setPlaceholderText("owner/repo")
        src.setMinimumWidth(240)
        src.editingFinished.connect(lambda: self._set("update_source", src.text().strip()))
        l.addWidget(row(tr('Жаңарту көзі'), src,
                        tr('GitHub репозиторийі (мысалы: aidos/glass-convert) немесе манифест URL')))
        l.addWidget(row(tr('Жаңартуларды өзі тексеру'), self._check("update_auto")))
        ub = QPushButton(tr('Жаңартуларды тексеру'))
        ub.setObjectName("Primary")
        ub.clicked.connect(lambda: (self._set("update_source", src.text().strip()), self.checkUpdates.emit()))
        l.addWidget(ub, 0, Qt.AlignLeft)
        v.addWidget(c)

        c, l = card(tr('Қалпына келтіру'))
        rb = QPushButton(tr('Баптауларды қалпына келтіру'))
        rb.clicked.connect(self._reset)
        l.addWidget(rb, 0, Qt.AlignLeft)
        v.addWidget(c)
        v.addStretch(1)
        return self._scroll(page)

    def _set_theme(self, val):
        self._set("theme", val)
        self.apply_theme()

    def _formats_changed(self):
        fmts = [f for f in ALL_IMAGE_FORMATS if self._fmt_checks[f].isChecked()]
        if len(fmts) < 2:
            return
        self._set("image_formats", fmts)

    @staticmethod
    def _short(p):
        if not p:
            return ""
        return p if len(p) < 34 else "…" + p[-32:]

    def _out_mode(self, i):
        val = self.out_mode.itemData(i)
        self._set("output_mode", val)
        self.out_btn.setVisible(val == "folder")
        if val == "folder" and not self.s.get("output_dir"):
            self._pick_dir()

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, tr('Нәтиже папкасы'), self.s.get("output_dir") or "")
        if d:
            self._set("output_dir", d)
            self.out_btn.setText(self._short(d))

    def _open_tools(self):
        d = os.path.join(app_data_dir(), "tools")
        os.makedirs(d, exist_ok=True)
        winsys.open_path(d)

    def _reset(self):
        self.s.reset()
        self.settingsChanged.emit("__reset__")

    # ------------------------------------------------------------ 3. Нұсқаулық
    def _page_help(self):
        page = QWidget()
        page.setObjectName("Page")
        v = QVBoxLayout(page)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(14)
        t = QLabel(tr('Нұсқаулық'))
        t.setObjectName("H1")
        v.addWidget(t)
        items = [
            (tr('1 · Сүйреп тастау (негізгі тәсіл)'),
             tr('Ctrl басып тұрып, файлды тышқанмен апарыңыз — курсор астында дөңгелек мәзір ашылады. Файлды керек форматқа (PNG, PDF…) немесе ішкі сақинаға (Фон / HD / Өлшем) тастаңыз. Жаңа файл бірден түпнұсқаның жанында пайда болады. Түпнұсқа өзгермейді.')),
            (tr('2 · Ctrl-ды екі рет басу'),
             tr('Тышқанды файлдың үстіне апарып, Ctrl-ды тез екі рет басыңыз — мәзір сол файлға ашылады. Секторды басып таңдаңыз. Esc — жабу.')),
            (tr('3 · Жылдам перне'),
             tr("Explorer-де бір немесе бірнеше файлды таңдап, {hk} басыңыз.").format(hk=HotkeyEdit.pretty(self.s.get("hotkey")))),
            (tr('Фон өшіру'), tr('AI фонды алып тастап, мөлдір PNG сақтайды: «атауы_nobg.png».')),
            (tr('Сапа жақсарту'), tr('Шуды азайтады, үлкейтеді (2× әдепкі), анықтық пен контрастты жақсартады: «атауы_hd».')),
            (tr('Өлшем'), tr('px / мм / см / дюйм, DPI, дайын өлшемдер (3×4 см, A4, Instagram…), кесу немесе сыйғызу.')),
            (tr('Құжаттар'), tr('Word/Excel/PowerPoint түрлендіру үшін компьютерде Microsoft Office немесе тегін LibreOffice болуы керек. PDF → DOCX/PNG/TXT өзі жұмыс істейді.')),
            (tr('Фонда жұмыс'), tr('Терезені жапсаңыз, бағдарлама сағат жанындағы трейде қалады. Трей белгісін басып баптауларды ашасыз. «Шығу» — толық жабу.')),
        ]
        for title, text in items:
            c, l = card(title, text)
            v.addWidget(c)
        v.addStretch(1)
        return self._scroll(page)
