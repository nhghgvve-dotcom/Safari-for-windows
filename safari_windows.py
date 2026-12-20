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

from PyQt6.QtCore import Qt, QUrl, QSize, QEvent, QByteArray, QSettings
from PyQt6.QtGui import QColor, QFont, QPalette, QAction, QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QTabWidget, QToolButton, QLabel, QFrame,
    QListWidget, QListWidgetItem, QSplitter, QMenu, QFileDialog,
    QMessageBox, QProgressBar, QSizePolicy, QInputDialog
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
:root{{--bg:#f1f2f6;--card:rgba(255,255,255,.58);--text:#202127;--muted:#777b86;--line:rgba(80,85,105,.13)}}
:root.dark{{--bg:#17181e;--card:rgba(45,47,58,.64);--text:#f5f6fa;--muted:#a5a8b4;--line:rgba(255,255,255,.11)}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% -8%,rgba(155,169,215,.27),transparent 52%),radial-gradient(ellipse at 85% 70%,rgba(185,177,220,.13),transparent 42%),var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{width:min(940px,88%);margin:auto;padding:clamp(48px,9vh,88px) 0 60px}}
header{{text-align:center;margin-bottom:54px}}h1{{font-size:clamp(35px,5vw,49px);letter-spacing:-2px;font-weight:650;margin:0 0 9px}}.sub{{color:var(--muted);font-size:14px}}
h2{{font-size:18px;font-weight:650;letter-spacing:-.25px;margin:0 0 17px}}.favorites{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}}
.favorite{{text-decoration:none;color:var(--text);background:var(--card);border:1px solid var(--line);border-radius:19px;min-height:132px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:13px;backdrop-filter:blur(32px);box-shadow:0 5px 20px rgba(30,35,55,.035);transition:transform .18s,background .18s}}
.favorite:hover{{transform:translateY(-2px);background:rgba(140,145,170,.22)}}.site-icon{{width:48px;height:48px;border-radius:15px;display:grid;place-items:center;background:rgba(125,132,158,.15);font-size:23px;font-weight:700}}.favorite span{{font-size:13px;font-weight:600}}
.section{{margin-top:40px}}.suggestions{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}.suggestion{{min-height:105px;padding:17px 18px;border-radius:17px;background:var(--card);border:1px solid var(--line);backdrop-filter:blur(28px)}}.suggestion strong{{font-size:13px}}.suggestion p{{margin:7px 0 0;color:var(--muted);font-size:12px;line-height:1.5}}
.privacy{{margin-top:38px;padding:18px 21px;background:var(--card);border:1px solid var(--line);border-radius:18px;display:flex;gap:16px;align-items:center;backdrop-filter:blur(28px)}}.shield{{font-size:27px}}.privacy strong{{font-size:14px}}.privacy p{{margin:5px 0 0;color:var(--muted);font-size:12px;line-height:1.5}}
@media(max-width:650px){{.favorites{{grid-template-columns:repeat(2,1fr)}}.suggestions{{grid-template-columns:1fr}}}}
</style></head><body><main><header><h1>Good to see you.</h1><div class="sub">Your next destination awaits.</div></header>
<h2>Favorites</h2><section class="favorites">{cards}</section>
<section class="section"><h2>Suggestions</h2><div class="suggestions">
<div class="suggestion"><strong>Pick up where you left off</strong><p>Your open tabs and recent pages will appear here as browsing history features are added.</p></div>
<div class="suggestion"><strong>Explore the web</strong><p>Search for something new or enter a website in the Smart Search field above.</p></div>
<div class="suggestion"><strong>Made for your browsing</strong><p>Your bookmarks stay saved on this Windows device.</p></div>
</div></section>
<section class="privacy"><div class="shield">◈</div><div><strong>Privacy Report</strong><p>Safari-style Start Page design. Apple's proprietary Safari privacy report is not included in this independent browser.</p></div></section>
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
        self.settings = QSettings('LivingRoomStudios', 'SafariForWindows')
        self.bookmarks = self.settings.value('bookmarks', [], type=list)
        self.download_items = []
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.setMinimumSize(850, 560)
        # Use the native Windows title bar and window controls.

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

    def svg_icon(self, paths, color="#55555d", size=20):
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24"><g fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{paths}</g></svg>'
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        return QIcon(pixmap)

    def button(self, label, tooltip, callback, width=36, icon=None):
        b = QToolButton()
        if icon:
            b.setIcon(self.svg_icon(icon, "#f5f5f7" if self.dark else "#34343b"))
            b.setIconSize(QSize(19, 19))
        else:
            b.setText(label)
        b.setToolTip(tooltip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedSize(width, 34)
        b.setObjectName("toolbarButton")
        b.setAutoRaise(True)
        b.clicked.connect(callback)
        return b

    def build_toolbar(self):
        self.toolbar = QFrame()
        self.toolbar.setObjectName("toolbar")
        row = QHBoxLayout(self.toolbar)
        row.setContentsMargins(15, 9, 15, 8)
        row.setSpacing(8)

        row.addSpacing(4)

        self.sidebar_button = self.button("", "Show sidebar", self.toggle_sidebar, icon='<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>')
        row.addWidget(self.sidebar_button)
        self.back_button = self.button("", "Back", self.go_back, icon='<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>')
        self.forward_button = self.button("", "Forward", self.go_forward, icon='<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>')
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

        self.reload_button = self.button("", "Reload", self.reload_page, icon='<path d="M20 7v5h-5"/><path d="M20 12a8 8 0 1 1-2.3-5.7L20 12"/>')
        row.addWidget(self.reload_button)
        self.home_button = self.button("", "Start Page", self.go_home, icon='<path d="m3 10 9-7 9 7"/><path d="M5 9v12h14V9M9 21v-7h6v7"/>')
        row.addWidget(self.home_button)
        self.bookmark_button = self.button("", "Add bookmark", self.add_bookmark, icon='<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/>')
        row.addWidget(self.bookmark_button)
        self.download_button = self.button("", "Downloads", self.show_downloads, icon='<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 20h16"/>')
        row.addWidget(self.download_button)
        self.share_button = self.button("", "Share page", self.share_page, icon='<path d="M12 16V3"/><path d="m7 8 5-5 5 5"/><path d="M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>')
        row.addWidget(self.share_button)
        self.page_menu_button = self.button("•••", "Page menu", self.show_page_menu, width=38)
        row.addWidget(self.page_menu_button)
        self.new_button = self.button("", "New tab", self.add_tab, icon='<path d="M12 5v14M5 12h14"/>')
        row.addWidget(self.new_button)

        self.toolbar.installEventFilter(self)
        self.root_layout.addWidget(self.toolbar)

    def build_content(self):
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(13, 15, 13, 12)
        side_layout.addWidget(QLabel("Tab Groups"))
        self.group_list = QListWidget()
        self.group_list.addItem("  Personal")
        side_layout.addWidget(self.group_list)
        side_layout.addWidget(QLabel("Bookmarks"))
        self.favorite_list = QListWidget()
        self.favorite_list.itemActivated.connect(
            lambda item: self.current_browser().setUrl(QUrl(item.data(Qt.ItemDataRole.UserRole)))
        )
        side_layout.addWidget(self.favorite_list)
        self.refresh_bookmarks()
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
        self.status.hide()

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

    def refresh_bookmarks(self):
        if not hasattr(self, "favorite_list"):
            return
        self.favorite_list.clear()
        for entry in self.bookmarks:
            if isinstance(entry, dict) and entry.get("url"):
                item = QListWidgetItem("  " + entry.get("title", entry["url"]))
                item.setData(Qt.ItemDataRole.UserRole, entry["url"])
                self.favorite_list.addItem(item)

    def add_bookmark(self):
        view = self.current_browser()
        url = view.url().toString()
        if not url or url.startswith("https://start.local"):
            return
        if any(isinstance(x, dict) and x.get("url") == url for x in self.bookmarks):
            return
        self.bookmarks.append({"title": view.title() or url, "url": url})
        self.settings.setValue("bookmarks", self.bookmarks)
        self.refresh_bookmarks()
        self.status.setText("Bookmark Added")

    def go_home(self):
        self.current_browser().setHtml(start_page(self.dark), QUrl("https://start.local/"))

    def show_downloads(self):
        menu = QMenu(self)
        if not self.download_items:
            empty = menu.addAction("No downloads")
            empty.setEnabled(False)
        for name, path, state in self.download_items[-12:]:
            action = menu.addAction(name + " — " + state)
            action.setToolTip(path)
            action.triggered.connect(lambda checked=False, p=path: os.startfile(p) if os.path.exists(p) else None)
        menu.exec(self.download_button.mapToGlobal(self.download_button.rect().bottomLeft()))

    def show_page_menu(self):
        menu = QMenu(self)
        zoom_in = menu.addAction("Zoom In")
        zoom_out = menu.addAction("Zoom Out")
        zoom_reset = menu.addAction("Actual Size")
        menu.addSeparator()
        find_action = menu.addAction("Find on Page…")
        copy_action = menu.addAction("Copy Page Link")
        chosen = menu.exec(self.page_menu_button.mapToGlobal(self.page_menu_button.rect().bottomLeft()))
        view = self.current_browser()
        if chosen == zoom_in:
            view.setZoomFactor(min(3.0, view.zoomFactor() + 0.1))
        elif chosen == zoom_out:
            view.setZoomFactor(max(0.5, view.zoomFactor() - 0.1))
        elif chosen == zoom_reset:
            view.setZoomFactor(1.0)
        elif chosen == find_action:
            term, ok = QInputDialog.getText(self, "Find on Page", "Find:")
            if ok and term:
                view.findText(term)
        elif chosen == copy_action:
            QApplication.clipboard().setText(view.url().toString())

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
        self.sidebar_button.setToolTip("Hide sidebar" if self.sidebar_open else "Show sidebar")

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
        self.download_items.append((suggested, path, "Downloading"))
        self.status.setText(f"Downloading {suggested}…")
        def finished():
            state = "Finished" if download.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted else "Failed"
            for i, entry in enumerate(self.download_items):
                if entry[1] == path:
                    self.download_items[i] = (suggested, path, state)
            self.status.setText(state + ": " + suggested)
        download.isFinishedChanged.connect(finished)

    def apply_theme(self):
        # Safari-inspired Tahoe chrome while retaining native Windows
        # non-client decorations so WacOS can theme the title bar.
        if self.dark:
            bg, bar, panel, field, fg, muted, line = (
                "#1c1c20", "rgba(38,38,43,248)", "#242429",
                "#303036", "#f5f5f7", "#a5a5ad", "#3b3b42"
            )
        else:
            bg, bar, panel, field, fg, muted, line = (
                "#f5f5f7", "rgba(250,250,252,248)", "#ededf1",
                "#e7e7ec", "#242429", "#777780", "#d8d8df"
            )
        self.setStyleSheet(f"""
            QMainWindow {{ background:{bg}; color:{fg}; }}
            QWidget {{ font-family:"Segoe UI Variable","Segoe UI",sans-serif; }}
            QFrame#toolbar {{
                background:{bar}; border:0; border-bottom:1px solid {line};
            }}
            QToolButton#toolbarButton {{
                color:{fg}; background:rgba(130,130,150,.055); border:1px solid transparent;
                border-radius:12px; padding:5px; font-size:15px;
            }}
            QToolButton#toolbarButton:hover {{ background:rgba(125,125,145,.19); border-color:{line}; }}
            QToolButton#toolbarButton:pressed {{ background:rgba(125,125,145,.29); }}
            QToolButton#toolbarButton:disabled {{ color:{muted}; }}
            QLineEdit#address {{
                background:{field}; color:{fg}; border:1px solid {line};
                border-radius:19px; padding:10px 20px; font-size:13px;
                selection-background-color:#8b8b98;
            }}
            QLineEdit#address:focus {{
                background:{field}; border:1px solid #a4a4ae;
            }}
            QTabWidget#tabs::pane {{ border:0; background:{bg}; }}
            QTabWidget#tabs {{ background:{bar}; }}
            QTabBar {{ background:{bar}; qproperty-drawBase:0; }}
            QTabBar::tab {{
                background:transparent; color:{muted}; padding:9px 22px;
                margin:5px 3px 5px 3px; border:1px solid transparent;
                border-radius:15px; min-width:105px; max-width:230px;
                font-size:12px;
            }}
            QTabBar::tab:selected {{
                background:{field}; color:{fg}; border:1px solid {line};
            }}
            QTabBar::tab:hover:!selected {{
                background:rgba(130,130,150,.12); color:{fg};
            }}
            QFrame#sidebar {{ background:{panel}; border-right:1px solid {line}; }}
            QListWidget {{
                background:transparent; color:{fg}; border:0; outline:0;
            }}
            QListWidget::item {{ padding:10px 12px; border-radius:9px; }}
            QListWidget::item:hover {{ background:rgba(130,130,150,.16); }}
            QLabel#status {{
                background:{panel}; color:{muted}; border:0;
                font-size:10px; padding:2px 10px;
            }}
            QMenu {{ background:{panel}; color:{fg}; border:1px solid {line}; padding:5px; }}
            QMenu::item {{ padding:7px 24px; border-radius:6px; }}
            QMenu::item:selected {{ background:rgba(130,130,150,.2); }}
        """)
        self.toolbar.setFixedHeight(58)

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
