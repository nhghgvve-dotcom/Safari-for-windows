import os
import sys
import logging
import traceback
from pathlib import Path
from urllib.parse import quote_plus

# Use the software rendering path initially to avoid common Qt WebEngine GPU
# driver crashes on some Windows systems. This must be set before Qt imports.
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --disable-gpu-compositing")

def setup_diagnostics():
    log_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SafariForWindows"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "crash.log"
    logging.basicConfig(
        filename=str(log_path),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        encoding="utf-8",
    )
    def handle_exception(exc_type, exc_value, exc_tb):
        logging.critical("Uncaught Python exception", exc_info=(exc_type, exc_value, exc_tb))
    sys.excepthook = handle_exception
    return log_path

from PyQt6.QtCore import Qt, QUrl, QSize, QEvent
from PyQt6.QtGui import QColor, QFont, QPalette, QAction
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QTabWidget, QToolButton, QLabel, QFrame,
    QListWidget, QListWidgetItem, QSplitter, QMenu, QFileDialog,
    QMessageBox, QProgressBar, QSizePolicy
)
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineDownloadRequest
from PyQt6.QtWebEngineWidgets import QWebEngineView


APP_NAME = "Safari for Windows"
FAVORITES = [
    ("YouTube", "https://www.youtube.com", "▶"),
    ("Google", "https://www.google.com", "G"),
    ("GitHub", "https://github.com", "⌘"),
    ("Reddit", "https://www.reddit.com", "R"),
]


def start_page(dark=False):
    cards = "".join(
        f'<a class="favorite" href="{url}"><div class="site-icon">{icon}</div><span>{name}</span></a>'
        for name, url, icon in FAVORITES
    )
    mode = "dark" if dark else "light"
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--bg:#f4f4f7;--card:rgba(255,255,255,.68);--text:#24242a;--muted:#777780;--line:rgba(90,90,110,.15)}}
:root.dark{{--bg:#19191e;--card:rgba(48,48,57,.72);--text:#f5f5f7;--muted:#aaaab4;--line:rgba(255,255,255,.12)}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% 0%,rgba(135,135,185,.18),transparent 55%),var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{width:min(850px,90%);margin:auto;padding:clamp(55px,11vh,110px) 0 60px}}
header{{text-align:center;margin-bottom:58px}}h1{{font-size:clamp(34px,5vw,48px);letter-spacing:-1.8px;font-weight:650;margin:0 0 10px}}.sub{{color:var(--muted);font-size:15px}}
h2{{font-size:19px;margin:0 0 18px}}.favorites{{display:grid;grid-template-columns:repeat(4,1fr);gap:15px}}
.favorite{{text-decoration:none;color:var(--text);background:var(--card);border:1px solid var(--line);border-radius:20px;min-height:125px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;backdrop-filter:blur(25px);transition:transform .18s,background .18s}}
.favorite:hover{{transform:translateY(-3px);background:rgba(130,130,150,.2)}}.site-icon{{width:45px;height:45px;border-radius:14px;display:grid;place-items:center;background:rgba(120,120,145,.17);font-size:23px;font-weight:700}}.favorite span{{font-size:13px;font-weight:600}}
.privacy{{margin-top:48px;padding:23px 25px;background:var(--card);border:1px solid var(--line);border-radius:20px;display:flex;gap:17px;align-items:center;backdrop-filter:blur(25px)}}.shield{{font-size:29px}}.privacy strong{{font-size:15px}}.privacy p{{margin:5px 0 0;color:var(--muted);font-size:12px;line-height:1.5}}
@media(max-width:560px){{.favorites{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main><header><h1>Good to see you.</h1><div class="sub">Your next destination awaits.</div></header>
<h2>Favorites</h2><section class="favorites">{cards}</section>
<section class="privacy"><div class="shield">◈</div><div><strong>Privacy Report</strong><p>This browser does not currently provide Safari's proprietary privacy report or tracking-prevention system.</p></div></section>
</main><script>if("{mode}"==="dark")document.documentElement.classList.add("dark");</script></body></html>"""


class BrowserPage(QWebEnginePage):
    def __init__(self, profile, browser, parent=None):
        super().__init__(profile, parent)
        self.browser = browser

    def createWindow(self, window_type):
        return self.browser.open_popup_tab()


class BrowserView(QWebEngineView):
    def __init__(self, browser):
        super().__init__()
        self.browser = browser
        self.setPage(BrowserPage(browser.profile, browser, self))

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.addSeparator()
        open_link = menu.addAction("Open link in new tab")
        action = menu.exec(event.globalPos())
        if action == open_link:
            self.page().triggerAction(QWebEnginePage.WebAction.OpenLinkInNewTab)


class SafariBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.dark = QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128
        self.sidebar_open = False
        self.drag_offset = None
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.setMinimumSize(850, 560)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)

        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.downloadRequested.connect(self.download_requested)

        root = QWidget()
        self.root_layout = QVBoxLayout(root)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)
        self.setCentralWidget(root)

        self.build_toolbar()
        self.build_content()
        self.build_status()
        self.apply_theme()
        self.add_tab()

    def button(self, label, tooltip, callback, width=34):
        b = QToolButton()
        b.setText(label)
        b.setToolTip(tooltip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedSize(width, 32)
        b.setObjectName("toolbarButton")
        b.clicked.connect(callback)
        return b

    def build_toolbar(self):
        self.toolbar = QFrame()
        self.toolbar.setObjectName("toolbar")
        row = QHBoxLayout(self.toolbar)
        row.setContentsMargins(15, 9, 15, 8)
        row.setSpacing(8)

        lights = QWidget()
        lights_row = QHBoxLayout(lights)
        lights_row.setContentsMargins(0, 0, 0, 0)
        lights_row.setSpacing(8)
        for color, callback, tip in [
            ("#ff5f57", self.close, "Close"),
            ("#febc2e", self.showMinimized, "Minimize"),
            ("#28c840", self.toggle_maximize, "Maximize"),
        ]:
            dot = QPushButton()
            dot.setFixedSize(13, 13)
            dot.setToolTip(tip)
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.setStyleSheet(f"background:{color};border:0;border-radius:6px;")
            dot.clicked.connect(callback)
            lights_row.addWidget(dot)
        row.addWidget(lights)
        row.addSpacing(13)

        self.sidebar_button = self.button("☰", "Show sidebar", self.toggle_sidebar)
        row.addWidget(self.sidebar_button)
        self.back_button = self.button("‹", "Back", self.go_back)
        self.forward_button = self.button("›", "Forward", self.go_forward)
        row.addWidget(self.back_button)
        row.addWidget(self.forward_button)

        self.address = QLineEdit()
        self.address.setObjectName("address")
        self.address.setPlaceholderText("Search or enter website name")
        self.address.setClearButtonEnabled(True)
        self.address.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.address.returnPressed.connect(self.navigate)
        self.address.setMinimumWidth(230)
        self.address.setMaximumWidth(760)
        self.address.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row.addWidget(self.address, 1)

        self.reload_button = self.button("↻", "Reload", self.reload_page)
        row.addWidget(self.reload_button)
        self.share_button = self.button("↑", "Share page", self.share_page)
        row.addWidget(self.share_button)
        self.theme_button = self.button("◐", "Toggle light/dark appearance", self.toggle_theme)
        row.addWidget(self.theme_button)
        self.new_button = self.button("+", "New tab", self.add_tab)
        row.addWidget(self.new_button)

        self.toolbar.installEventFilter(self)
        self.root_layout.addWidget(self.toolbar)

    def build_content(self):
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(13, 15, 13, 12)
        side_layout.addWidget(QLabel("Favorites"))
        self.favorite_list = QListWidget()
        for name, url, icon in FAVORITES:
            item = QListWidgetItem(f"{icon}    {name}")
            item.setData(Qt.ItemDataRole.UserRole, url)
            self.favorite_list.addItem(item)
        self.favorite_list.itemActivated.connect(
            lambda item: self.current_browser().setUrl(QUrl(item.data(Qt.ItemDataRole.UserRole)))
        )
        side_layout.addWidget(self.favorite_list)
        self.sidebar.setMinimumWidth(190)
        self.sidebar.setMaximumWidth(260)
        self.sidebar.hide()

        self.tabs = QTabWidget()
        self.tabs.setObjectName("tabs")
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(1, 1)
        self.root_layout.addWidget(self.splitter, 1)

    def build_status(self):
        self.status = QLabel("Ready")
        self.status.setObjectName("status")
        self.status.setContentsMargins(12, 4, 12, 4)
        self.root_layout.addWidget(self.status)

    def current_browser(self):
        return self.tabs.currentWidget()

    def add_tab(self, url=None):
        view = BrowserView(self)
        index = self.tabs.addTab(view, "Start Page")
        self.tabs.setCurrentIndex(index)
        view.urlChanged.connect(lambda q, v=view: self.update_address(q, v))
        view.titleChanged.connect(lambda t, v=view: self.update_title(t, v))
        view.iconChanged.connect(lambda v=view: self.update_icon(v))
        view.loadProgress.connect(lambda p, v=view: self.update_progress(p, v))
        view.loadFinished.connect(lambda ok, v=view: self.update_nav(v))
        view.renderProcessTerminated.connect(
            lambda status, code, v=view: self.renderer_terminated(v, status, code)
        )
        if url:
            view.setUrl(QUrl(url))
        else:
            view.setHtml(start_page(self.dark), QUrl("https://start.local/"))
        return view

    def renderer_terminated(self, view, status, exit_code):
        logging.error(
            "WebEngine renderer terminated: status=%s exit_code=%s url=%s",
            status, exit_code, view.url().toString()
        )
        if view == self.current_browser():
            self.status.setText(
                f"Web page process stopped (code {exit_code}). Try Reload."
            )

    def open_popup_tab(self):
        view = self.add_tab()
        return view.page()

    def close_tab(self, index):
        if self.tabs.count() == 1:
            view = self.current_browser()
            view.setHtml(start_page(self.dark), QUrl("https://start.local/"))
            return
        view = self.tabs.widget(index)
        self.tabs.removeTab(index)
        view.deleteLater()

    def navigate(self):
        text = self.address.text().strip()
        if not text:
            return
        if "://" in text:
            target = text
        elif "." in text and " " not in text:
            target = "https://" + text
        else:
            target = "https://www.google.com/search?q=" + quote_plus(text)
        self.current_browser().setUrl(QUrl(target))

    def update_address(self, url, view):
        if view == self.current_browser():
            value = url.toString()
            self.address.setText("" if value == "about:blank" else value)

    def update_title(self, title, view):
        index = self.tabs.indexOf(view)
        if index >= 0:
            self.tabs.setTabText(index, (title or "New Tab")[:25])

    def update_icon(self, view):
        index = self.tabs.indexOf(view)
        if index >= 0:
            self.tabs.setTabIcon(index, view.icon())

    def update_progress(self, progress, view):
        if view == self.current_browser():
            self.status.setText("Loading…" if progress < 100 else "Ready")

    def update_nav(self, view):
        if view != self.current_browser():
            return
        self.back_button.setEnabled(view.history().canGoBack())
        self.forward_button.setEnabled(view.history().canGoForward())

    def current_tab_changed(self, index):
        view = self.current_browser()
        if view is None:
            return
        self.address.setText("" if view.url().toString() == "about:blank" else view.url().toString())
        self.update_nav(view)

    def go_back(self):
        self.current_browser().back()

    def go_forward(self):
        self.current_browser().forward()

    def reload_page(self):
        self.current_browser().reload()

    def toggle_maximize(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def toggle_sidebar(self):
        self.sidebar_open = not self.sidebar_open
        self.sidebar.setVisible(self.sidebar_open)
        self.sidebar_button.setText("☷" if self.sidebar_open else "☰")

    def share_page(self):
        menu = QMenu(self)
        copy_action = menu.addAction("Copy page link")
        action = menu.exec(self.share_button.mapToGlobal(self.share_button.rect().bottomLeft()))
        if action == copy_action:
            QApplication.clipboard().setText(self.current_browser().url().toString())
            self.status.setText("Page link copied")

    def download_requested(self, download):
        suggested = download.downloadFileName() or "download"
        path, _ = QFileDialog.getSaveFileName(self, "Save download", suggested)
        if not path:
            download.cancel()
            return
        import os
        download.setDownloadDirectory(os.path.dirname(path))
        download.setDownloadFileName(os.path.basename(path))
        download.accept()
        self.status.setText(f"Downloading {suggested}…")
        download.isFinishedChanged.connect(
            lambda: self.status.setText(f"Finished: {suggested}") if download.isFinished() else None
        )

    def apply_theme(self):
        if self.dark:
            bg, bar, panel, field, fg, line = "#202026", "rgba(39,39,46,245)", "#292930", "#34343c", "#f4f4f7", "#414149"
        else:
            bg, bar, panel, field, fg, line = "#f4f4f7", "rgba(250,250,252,245)", "#eeeeF2", "#e8e8ed", "#25252b", "#d9d9e0"
        self.setStyleSheet(f"""
            QMainWindow{{background:{bg};color:{fg};}}
            QFrame#toolbar{{background:{bar};border-bottom:1px solid {line};}}
            QToolButton#toolbarButton{{color:{fg};background:transparent;border:0;border-radius:9px;font-size:20px;}}
            QToolButton#toolbarButton:hover{{background:rgba(130,130,150,.17);}}
            QToolButton#toolbarButton:disabled{{color:#99999f;}}
            QLineEdit#address{{background:{field};color:{fg};border:1px solid {line};border-radius:11px;padding:8px 14px;font-size:13px;}}
            QTabWidget#tabs::pane{{border:0;background:{bg};}}
            QTabBar::tab{{background:{bg};color:{fg};padding:9px 18px;margin:3px 3px 0 3px;border-radius:9px 9px 0 0;min-width:95px;max-width:190px;font-size:12px;}}
            QTabBar::tab:selected{{background:{field};}}
            QTabBar::tab:hover{{background:rgba(130,130,150,.18);}}
            QFrame#sidebar{{background:{panel};border-right:1px solid {line};}}
            QListWidget{{background:transparent;color:{fg};border:0;outline:0;}}
            QListWidget::item{{padding:10px;border-radius:8px;}}
            QListWidget::item:hover{{background:rgba(130,130,150,.18);}}
            QLabel#status{{background:{panel};color:{fg};border-top:1px solid {line};font-size:11px;}}
            QMenu{{background:{panel};color:{fg};border:1px solid {line};}}
        """)

    def toggle_theme(self):
        self.dark = not self.dark
        self.apply_theme()
        view = self.current_browser()
        if view and view.url().host() == "start.local":
            view.setHtml(start_page(self.dark), QUrl("https://start.local/"))

    def keyPressEvent(self, event):
        mods = event.modifiers()
        if mods & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_T:
                self.add_tab()
                return
            if event.key() == Qt.Key.Key_W:
                self.close_tab(self.tabs.currentIndex())
                return
            if event.key() == Qt.Key.Key_L:
                self.address.setFocus()
                self.address.selectAll()
                return
            if event.key() == Qt.Key.Key_R:
                self.reload_page()
                return
        if event.key() == Qt.Key.Key_F5:
            self.reload_page()
            return
        super().keyPressEvent(event)

    def eventFilter(self, watched, event):
        if watched is self.toolbar:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.Type.MouseMove and self.drag_offset is not None:
                if event.buttons() & Qt.MouseButton.LeftButton and not self.isMaximized():
                    self.move(event.globalPosition().toPoint() - self.drag_offset)
                return True
            if event.type() == QEvent.Type.MouseButtonRelease:
                self.drag_offset = None
                return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 55:
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton and not self.isMaximized():
            self.move(event.globalPosition().toPoint() - self.drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_offset = None
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        theme = menu.addAction("Switch to " + ("light" if self.dark else "dark") + " appearance")
        new_tab = menu.addAction("New tab")
        action = menu.exec(event.globalPos())
        if action == theme:
            self.toggle_theme()
        elif action == new_tab:
            self.add_tab()


def main():
    log_path = setup_diagnostics()
    logging.info("Starting %s", APP_NAME)
    app = QApplication(sys.argv)
    app.aboutToQuit.connect(lambda: logging.info("Application is shutting down normally"))
    logging.info("Qt application initialized; diagnostics: %s", log_path)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Segoe UI", 10))
    window = SafariBrowser()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
