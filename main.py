"""Glass Convert — кез келген файлды дөңгелек шыны мәзір арқылы түрлендіру.
Іске қосу:  pythonw main.py   (--minimized — тек трейде)"""
import logging
import os
import sys
import time
import traceback

# --windowed exe-де stdout/stderr жоқ: кітапханалар (tqdm, pooch) құламауы үшін
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from PySide6.QtCore import QMimeData, QObject, QRunnable, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QAction, QCursor
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QMessageBox, QSystemTrayIcon

import engine
import updater
from i18n import files as n_files, set_lang, tr
import winsys
from config import APP_NAME, APP_TITLE, VERSION, Settings, app_data_dir
from hooks import InputHooks
from ui_radial import RadialMenu
from ui_theme import make_app_icon
from ui_windows import MainWindow, ResizeDialog, Toast

logging.basicConfig(filename=os.path.join(app_data_dir(), "log.txt"), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
log = logging.getLogger(APP_NAME)

FMT_NAMES = {"BG": "Фон өшірілді", "HD": "Сапасы жақсартылды", "SIZE": "Өлшемі өзгертілді"}


# ====================================================================== фондық тапсырма
class JobSignals(QObject):
    progress = Signal(str)
    done = Signal(list)
    failed = Signal(str)


class Job(QRunnable):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.signals = JobSignals()

    def run(self):
        try:
            outs = self.fn(self.signals.progress.emit)
            self.signals.done.emit(outs)
        except engine.UserError as e:
            self.signals.failed.emit(str(e))
        except Exception as e:
            log.error("job failed: %s", traceback.format_exc())
            self.signals.failed.emit(f"{type(e).__name__}: {e}")


# ====================================================================== контроллер
class App(QObject):
    def __init__(self, qapp, start_minimized):
        super().__init__()
        self.qapp = qapp
        self.s = Settings()
        set_lang(self.s.get("language"))
        self.icon = make_app_icon()
        qapp.setWindowIcon(self.icon)
        self.pool = QThreadPool.globalInstance()
        self.pool.setMaxThreadCount(2)
        self._jobs = set()
        self.window = None

        self.menu = RadialMenu(self.s)
        # drop-оқиғасының ішінде диалог ашпау үшін кейінге қалдырамыз
        self.menu.actionChosen.connect(lambda k, f: QTimer.singleShot(40, lambda: self.run_action(k, f)))
        self.toast = Toast(self.s)

        self.hooks = InputHooks(self.s)
        self.hooks.dragStarted.connect(self.on_drag_started)
        self.hooks.dragReleased.connect(self.on_drag_released)
        self.hooks.doubleTap.connect(lambda: self.pick_files(select_under_cursor=True, from_tap=True))
        self.hooks.hotkeyPressed.connect(
            lambda: self.pick_files(select_under_cursor=bool(self.s.get("hotkey_select_under_cursor"))))
        self.hooks.mousePressed.connect(lambda: QTimer.singleShot(0, self._outside_click))
        self.hooks.escPressed.connect(self._esc)
        if not self.hooks.start():
            log.warning("pynput unavailable — global hooks disabled")

        self._build_tray()
        if self.s.get("autostart"):
            winsys.set_autostart(True)

        if self.s.get("first_run"):
            self.s.set("first_run", False)
            self.show_main()
            QTimer.singleShot(900, lambda: self.toast.show_message(
                tr('Glass Convert іске қосылды'),
                tr('Ctrl басып тұрып файлды сүйреңіз немесе файл үстінде Ctrl ×2'), "info", timeout=6000))
        elif not start_minimized:
            self.show_main()
        # күніне бір рет жаңартуды фонда тексеру
        QTimer.singleShot(8000, lambda: self.check_updates(manual=False))

    # ------------------------------------------------------------ трей
    def _build_tray(self):
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip(APP_TITLE)
        self._fill_tray_menu()
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _fill_tray_menu(self):
        paused = self.hooks.paused
        m = QMenu()
        a_open = QAction(tr('Ашу / Баптаулар'), m)
        a_open.triggered.connect(self.show_main)
        a_test = QAction(tr('Мәзірді сынау'), m)
        a_test.triggered.connect(self.test_menu)
        self.a_pause = QAction(tr('Кідірту'), m)
        self.a_pause.setCheckable(True)
        self.a_pause.setChecked(paused)
        self.a_pause.toggled.connect(self._pause)
        a_quit = QAction(tr('Шығу'), m)
        a_quit.triggered.connect(self.quit)
        for a in (a_open, a_test, self.a_pause):
            m.addAction(a)
        m.addSeparator()
        m.addAction(a_quit)
        self._tray_menu = m
        self.tray.setContextMenu(m)

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_main()

    def _pause(self, on):
        self.hooks.paused = on
        self.tray.setToolTip(APP_TITLE + (tr(' — кідіртілді') if on else ""))
        if self.window:
            self.window.set_status(tr('Кідіртілді') if on else "")

    def quit(self):
        self.hooks.stop()
        self.tray.hide()
        self.qapp.quit()

    # ------------------------------------------------------------ терезе
    def show_main(self):
        if self.window is None:
            self.window = MainWindow(self.s, self.icon)
            self.window.settingsChanged.connect(self.on_settings_changed)
            self.window.actionRequested.connect(self.run_action)
            self.window.testMenu.connect(self.test_menu)
            self.window.checkUpdates.connect(lambda: self.check_updates(manual=True))
            if not self.hooks.available:
                self.window.set_status(tr('⚠ pynput орнатылмаған — глобалды пернелер жұмыс істемейді'))
        self.window.show()
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def on_settings_changed(self, key):
        if key == "__hidden__":
            self.toast.show_message(tr('Фонда жұмыс істеп тұр'),
                                    tr('Glass Convert трейде қалды. Ашу үшін сағат жанындағы белгіні басыңыз.'))
            return
        if key in ("__reset__", "language"):
            set_lang(self.s.get("language"))
            self._fill_tray_menu()
            QTimer.singleShot(0, self._rebuild_window)
        if key in ("hotkey", "__reset__"):
            self.hooks.reload()
        if key in ("autostart", "__reset__"):
            winsys.set_autostart(bool(self.s.get("autostart")))

    def _rebuild_window(self):
        """Тіл ауысқанда / баптау тасталғанда терезені жаңа мәтінмен қайта құру."""
        old = self.window
        if old is None:
            return
        geo = old.geometry()
        files = list(old.files)
        old.hide()
        old.deleteLater()
        self.window = None
        self.show_main()
        self.window.setGeometry(geo)
        if files:
            self.window.load_files(files)
        self.window.nav.button(1).setChecked(True)
        self.window._go(1)

    def test_menu(self):
        scr = self.qapp.primaryScreen().geometry()
        files = self.window.files if (self.window and self.window.files) else []
        self.menu.popup(files, mode="click", center=scr.center())

    def _outside_click(self):
        if self.menu.isVisible() and self.menu.mode == "click" and not self.menu.contains_global(QCursor.pos()):
            self.menu.dismiss()

    def _esc(self):
        if self.menu.isVisible():
            self.menu.dismiss()

    # ------------------------------------------------------------ сүйреу режимі
    def on_drag_started(self):
        if self.hooks.paused:
            return
        self.menu.popup([], mode="drop", center=QCursor.pos())

    def on_drag_released(self):
        def check():
            if self.menu.isVisible() and self.menu.mode == "drop" and not self.menu.got_drop:
                self.menu.dismiss()
        QTimer.singleShot(260, check)

    # ------------------------------------------------------------ Ctrl×2 / жылдам перне
    def pick_files(self, select_under_cursor, from_tap=False):
        if self.hooks.paused or self.menu.isVisible():
            return
        self._pick_tries = 0
        self._pick_select = select_under_cursor
        self._pick_tap = from_tap
        self._wait_modifiers()

    def _wait_modifiers(self):
        # пайдаланушы пернелерді жібергенше күтеміз (әйтпесе Ctrl+C бұзылады)
        if winsys.any_modifier_down() and self._pick_tries < 60:
            self._pick_tries += 1
            QTimer.singleShot(25, self._wait_modifiers)
            return
        x, y = winsys.cursor_pos()
        if self._pick_tap and not winsys.explorer_at(x, y):
            return
        cb = self.qapp.clipboard()
        self._clip_backup = QMimeData()
        try:
            md = cb.mimeData()
            for f in md.formats():
                self._clip_backup.setData(f, md.data(f))
        except Exception:
            self._clip_backup = None
        cb.clear()
        self.hooks.suppress(0.8)
        if self._pick_select:
            winsys.click_left()
            QTimer.singleShot(110, self._send_copy)
        else:
            self._send_copy()

    def _send_copy(self):
        winsys.send_ctrl_c()
        self._clip_tries = 0
        QTimer.singleShot(80, self._read_clip)

    def _read_clip(self):
        md = self.qapp.clipboard().mimeData()
        files = []
        if md is not None and md.hasUrls():
            files = [u.toLocalFile() for u in md.urls() if u.isLocalFile() and os.path.isfile(u.toLocalFile())]
        if not files and self._clip_tries < 12:
            self._clip_tries += 1
            QTimer.singleShot(70, self._read_clip)
            return
        if self._clip_backup is not None:
            try:
                self.qapp.clipboard().setMimeData(self._clip_backup)
            except Exception:
                pass
        self._clip_backup = None
        if files:
            self.menu.popup(files, mode="click", center=QCursor.pos())

    # ------------------------------------------------------------ жаңарту
    def check_updates(self, manual=False):
        src = self.s.get("update_source")
        if not src:
            if manual:
                self.toast.show_message(tr('Жаңарту көзі көрсетілмеген'),
                                        tr('Баптаулар → Жаңарту: GitHub репозиторийін жазыңыз'), "error", force=True)
            return
        if not manual:
            if not self.s.get("update_auto") or not updater.is_installed():
                return
            if time.time() - float(self.s.get("update_last_check") or 0) < 20 * 3600:
                return
        if manual:
            self.toast.show_message(tr('Жаңарту тексерілуде…'), "", "busy", force=True)
        job = Job(lambda progress: [updater.check(src)])
        sig = job.signals
        self._jobs.add(sig)

        def done(res):
            self._jobs.discard(sig)
            info = res[0]
            self.s.set("update_last_check", time.time())
            if not info["newer"]:
                if manual:
                    self.toast.show_message(tr('Сізде соңғы нұсқа'), f"v{VERSION}", "ok", force=True)
                return
            if manual:
                self.toast.fade_out()
                self._ask_update(info)
            else:
                self.toast.show_message(tr('Жаңа нұсқа бар: {v}').format(v=info["version"]),
                                        tr('Орнату үшін басыңыз'), "info", timeout=15000,
                                        on_click=lambda: self._ask_update(info), force=True)

        def failed(msg):
            self._jobs.discard(sig)
            log.warning("update check failed: %s", msg)
            if manual:
                self.toast.show_message(tr('Жаңартуды тексеру мүмкін болмады'), msg, "error", force=True)

        sig.done.connect(done)
        sig.failed.connect(failed)
        self.pool.start(job)

    def _ask_update(self, info):
        if not info.get("url"):
            self.toast.show_message(tr('Жаңарту файлы табылмады'), tr('Release ішінде .exe орнатқыш жоқ'),
                                    "error", force=True)
            return
        if not updater.is_installed():
            self.toast.show_message(tr('Жаңа нұсқа бар: {v}').format(v=info["version"]),
                                    tr('Python-нан іске қосылған: орнатқышпен орнатылған нұсқа ғана өзі жаңарады'),
                                    "info", force=True)
            return
        box = QMessageBox()
        box.setWindowIcon(self.icon)
        box.setWindowTitle(APP_TITLE)
        box.setIcon(QMessageBox.Information)
        box.setText(tr('Жаңа нұсқа бар: {v}').format(v=info["version"]) + f"   (v{VERSION} →)")
        if info.get("notes"):
            box.setInformativeText(info["notes"])
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        box.button(QMessageBox.Yes).setText(tr('Жаңарту'))
        box.button(QMessageBox.No).setText(tr('Кейін'))
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        if box.exec() != QMessageBox.Yes:
            return
        self._download_update(info)

    def _download_update(self, info):
        title = tr('Жаңарту жүктелуде…')
        self.toast.show_message(title, "0%", "busy", force=True)
        job = Job(lambda progress: [updater.download(info["url"], lambda p: progress(f"{p}%"))])
        sig = job.signals
        self._jobs.add(sig)
        sig.progress.connect(lambda t: self.toast.show_message(title, t, "busy", force=True))

        def done(res):
            self._jobs.discard(sig)
            self.toast.show_message(tr('Жаңарту орнатылуда…'), tr('Бағдарлама қайта ашылады'), "busy", force=True)
            updater.launch_installer(res[0])
            QTimer.singleShot(700, self.quit)

        def failed(msg):
            self._jobs.discard(sig)
            self.toast.show_message(tr('Жүктеу сәтсіз'), msg, "error", force=True)

        sig.done.connect(done)
        sig.failed.connect(failed)
        self.pool.start(job)

    # ------------------------------------------------------------ әрекеттер
    def run_action(self, key, files):
        files = [f for f in files if os.path.isfile(f)]
        if not files:
            return
        kind, name = key.split(":", 1)
        if kind == "tool" and name == "SIZE":
            dlg = ResizeDialog(files, self.s)
            dlg.setWindowIcon(self.icon)
            dlg.move(QCursor.pos() - dlg.rect().center())
            QTimer.singleShot(60, lambda: (dlg.raise_(), dlg.activateWindow()))
            if dlg.exec() != QDialog.Accepted:
                return
            v = dlg.values()

            def fn(progress):
                outs = []
                for i, f in enumerate(files):
                    progress(f"{i + 1}/{len(files)} · {os.path.basename(f)}")
                    outs += engine.resize_image(f, v["width"], v["height"], v["unit"], v["dpi"],
                                                v["mode"], v["fmt"], self.s)
                return outs
            title = tr(FMT_NAMES["SIZE"])
        elif kind == "tool":
            op = engine.remove_background if name == "BG" else engine.enhance_image

            def fn(progress):
                outs = []
                for i, f in enumerate(files):
                    if len(files) > 1:
                        progress(f"{i + 1}/{len(files)} · {os.path.basename(f)}")
                    outs += op(f, self.s, progress)
                return outs
            title = tr(FMT_NAMES[name])
        else:
            def fn(progress):
                outs = []
                for i, f in enumerate(files):
                    progress(f"{i + 1}/{len(files)} · {os.path.basename(f)} → {name}")
                    outs += engine.convert(f, name, self.s)
                return outs
            title = tr("{fmt} дайын").format(fmt=name)
        self._start_job(fn, title, len(files))

    def _start_job(self, fn, title, n):
        job = Job(fn)
        sig = job.signals
        self._jobs.add(sig)
        self.toast.show_message(tr("Өңделуде…"), n_files(n), "busy")
        sig.progress.connect(lambda t: self.toast.show_message(tr('Өңделуде…'), t, "busy"))

        def done(outs):
            self._jobs.discard(sig)
            if not outs:
                self.toast.show_message(tr('Ештеңе жасалмады'), "", "error")
                return
            last = outs[-1]
            text = os.path.basename(last) if len(outs) == 1 else n_files(len(outs)) + " · " + os.path.basename(last)
            self.toast.show_message(title, text + tr('\nПапкада көрсету үшін басыңыз'), "ok", path=last)
            if self.window:
                self.window.add_results(outs)
            if self.s.get("open_folder_after"):
                winsys.reveal_in_explorer(last)
            log.info("done: %s", outs)

        def failed(msg):
            self._jobs.discard(sig)
            self.toast.show_message(tr('Қате'), msg, "error")
            log.warning("failed: %s", msg)

        sig.done.connect(done)
        sig.failed.connect(failed)
        self.pool.start(job)


# ====================================================================== кіру нүктесі
def main():
    qapp = QApplication(sys.argv)
    qapp.setApplicationName(APP_NAME)
    qapp.setApplicationDisplayName(APP_TITLE)
    qapp.setQuitOnLastWindowClosed(False)
    qapp.setStyle("Fusion")

    # бір ғана нұсқа
    server_name = APP_NAME + "-" + (os.environ.get("USERNAME") or os.environ.get("USER") or "user")
    sock = QLocalSocket()
    sock.connectToServer(server_name)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(300)
        if sock.waitForReadyRead(1500) and bytes(sock.readAll()).startswith(b"ok"):
            return 0  # басқа нұсқа жауап берді — ол терезесін ашты
        log.warning("other instance did not answer — starting anyway")
        sock.abort()
    winsys.create_app_mutex()
    QLocalServer.removeServer(server_name)
    server = QLocalServer()
    server.listen(server_name)

    app = App(qapp, start_minimized="--minimized" in sys.argv)

    def on_conn():
        c = server.nextPendingConnection()
        if c:
            def on_read():
                c.readAll()
                c.write(b"ok")
                c.flush()
                app.show_main()
            c.readyRead.connect(on_read)
    server.newConnection.connect(on_conn)
    return qapp.exec()


def _excepthook(exc_type, exc, tb):
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    log.error("UNHANDLED: %s", text)
    try:
        if QApplication.instance():
            QMessageBox.critical(None, APP_TITLE, text[-1500:])
    except Exception:
        pass


if __name__ == "__main__":
    sys.excepthook = _excepthook
    log.info("start v%s (%s)", VERSION, sys.executable)
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        _excepthook(*sys.exc_info())
        sys.exit(1)
