"""The Windows desktop entry point. No external browser or separate service."""

import os
import secrets
import sys
import tempfile
import threading
from pathlib import Path


from PySide6.QtCore import QEvent, QProcess, QProcessEnvironment, QSettings, QTimer, QUrl, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineUrlRequestInterceptor,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from waitress import create_server

from app import ROOT, create_app
from sample_data import CLASSROOM_FOUNDER, CLASSROOM_PASSWORD, CLASSROOM_STUDENTS


class DesktopRequests(QWebEngineUrlRequestInterceptor):
    """Only the embedded window can access this process's private loopback port."""

    def __init__(self, origin, token, parent):
        super().__init__(parent)
        self.origin = origin
        self.token = token

    def interceptRequest(self, info):  # Qt callback
        url = info.requestUrl()
        if url.scheme() in ("blob", "data", "about"):
            return
        if url.toString().startswith(self.origin + "/"):
            info.setHttpHeader(b"X-ZJUT-Window", self.token.encode())
        else:
            info.block(True)


def main():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("ZJUT APP")
    app.setWindowIcon(QIcon(str(ROOT / "static/zjut.ico")))
    testing = "--smoke-test" in sys.argv
    sandbox = (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if testing else None
    )
    base = (
        Path(sandbox.name) if testing else Path(os.environ["LOCALAPPDATA"]) / "ZJUT APP"
    )
    base.mkdir(parents=True, exist_ok=True)
    settings = QSettings(str(base / "desktop.ini"), QSettings.Format.IniFormat)
    classroom = "--classroom-demo" in sys.argv or (
        "--regular-app" not in sys.argv and settings.value("mode") == "classroom"
    )
    folder = base / "Classroom demo" if classroom else base
    folder.mkdir(parents=True, exist_ok=True)
    web = create_app(folder / "instance", classroom=classroom)
    if testing and classroom:
        client = web.test_client()
        login = client.post(
            "/api/account/login",
            data={"username": CLASSROOM_FOUNDER, "password": CLASSROOM_PASSWORD},
            headers={"X-ZJUT-Request": "1"},
        )
        directory = client.get("/api/admin")
        if login.status_code != 200 or directory.status_code != 200:
            return 4
        if len(directory.json["users"]) != len(CLASSROOM_STUDENTS) + 1:
            return 4
    token = secrets.token_hex(32)

    def private_app(environ, start_response):
        if not secrets.compare_digest(environ.get("HTTP_X_ZJUT_WINDOW", ""), token):
            start_response("403 Forbidden", [("Content-Type", "text/plain")])
            return [b"Use ZJUT APP."]
        return web(environ, start_response)

    server = create_server(private_app, host="127.0.0.1", port=0, threads=8)
    origin = f"http://127.0.0.1:{server.effective_port}"
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()

    class LocalPage(QWebEnginePage):
        def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
            if url.toString().startswith(origin + "/"):
                return True
            if url.scheme() == "https" and url.host() in (
                "www.lib.zjut.edu.cn",
                "www.pexels.com",
            ):
                from PySide6.QtGui import QDesktopServices

                QDesktopServices.openUrl(url)
            return False

    window = QMainWindow()
    window.setWindowTitle("ZJUT APP — Classroom demo" if classroom else "ZJUT APP")
    if classroom:
        def show_accounts():
            accounts = [f"Founder: {CLASSROOM_FOUNDER}"]
            accounts.extend(f"{name}: {username}" for username, name, _ in CLASSROOM_STUDENTS)
            accounts.append(f"\nDemo password for each account: {CLASSROOM_PASSWORD}")
            QMessageBox.information(window, "Fictional classroom accounts", "\n".join(accounts))

        window.menuBar().addAction("Demo sign-in details", show_accounts)
    def switch_mode():
        process = QProcess(window)
        process.setProgram(sys.executable)
        arguments = [] if getattr(sys, "frozen", False) else [str(ROOT / "desktop.py")]
        process.setArguments([*arguments, "--regular-app" if classroom else "--classroom-demo"])
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("PYINSTALLER_RESET_ENVIRONMENT", "1")
        process.setProcessEnvironment(environment)
        started = process.startDetached()
        process.deleteLater()
        if started:
            window.close()
        else:
            QMessageBox.warning(window, "ZJUT APP", "Could not switch app modes.")

    window.menuBar().addAction(
        "Switch to regular app" if classroom else "Switch to Classroom demo", switch_mode,
    )
    was_maximized = False

    def toggle_full_screen():
        nonlocal was_maximized
        if window.isFullScreen():
            if was_maximized:
                window.showMaximized()
            else:
                window.showNormal()
            full_screen_action.setText("Full screen")
        else:
            was_maximized = window.isMaximized()
            window.showFullScreen()
            full_screen_action.setText("Exit full screen")

    full_screen_action = window.menuBar().addAction("Full screen", toggle_full_screen)
    full_screen_action.setShortcut("F11")
    profile = QWebEngineProfile("ZJUT", app)
    profile.setPersistentStoragePath(str(folder / "profile"))
    profile.setCachePath(str(folder / "cache"))
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
    gate = DesktopRequests(origin, token, profile)
    profile.setUrlRequestInterceptor(gate)
    view = QWebEngineView(window)
    page = LocalPage(profile, view)
    view.setPage(page)
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
    window.setCentralWidget(view)
    window.setMinimumSize(420, 490)
    area = app.primaryScreen().availableGeometry()
    window.resize(min(1340, area.width() - 48), min(900, area.height() - 64))
    window.move(area.center() - window.rect().center())
    window.show()
    settings.setValue("mode", "classroom" if classroom else "regular")
    settings.sync()
    if testing:
        # Exercise the packaged resources, SQLite and a message preview without
        # reading or changing the user's database or sending any messages.
        def check():
            page.runJavaScript(
                """
            (()=>{
              const marketplace = document.querySelector('nav [data-section="listing"]');
              if(!marketplace || !document.querySelector('.games article'))return false;
              marketplace.click();
              return true;
            })()""",
                0,
                lambda ready: QTimer.singleShot(350, details if ready else check),
            )

        def details():
            page.runJavaScript("document.querySelector('.items .cover')?.click()")
            QTimer.singleShot(400, preview)

        def preview():
            page.runJavaScript(
                "document.querySelector('.post-contact button')?.click()"
            )
            QTimer.singleShot(500, finish)

        def finish():
            page.runJavaScript(
                """Boolean(document.querySelector('.demo-note') &&
                  document.querySelector('.chat-item')?.textContent.includes('260') &&
                  document.querySelector('input[name=body]'))""",
                0,
                lambda ok: app.exit(0 if ok else 2),
            )

        QTimer.singleShot(300, check)
        QTimer.singleShot(30000, lambda: app.exit(3))
    view.load(QUrl(origin + "/"))
    result = app.exec()
    page.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    server.close()
    return result


if __name__ == "__main__":
    try:
        code = main()
    except Exception as exc:
        if "--smoke-test" not in sys.argv:
            from ctypes import windll

            windll.user32.MessageBoxW(0, str(exc), "ZJUT APP", 16)
        raise
    sys.exit(code)
