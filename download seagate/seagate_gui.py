#!/usr/bin/env python3
"""Download Seagate + QLinker Bot — Minimal, High-Signal PyQt6 & aria2c Download Manager."""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from aria2_backend import Aria2Backend, infer_filename_from_url, probe_url_metadata
from qlinker_bot import BotReply, QLinkerBot, extract_urls_with_names, fmt_bytes, fmt_eta, fmt_speed
from range_patcher import patch_missing_slices

APP_DIR = Path(__file__).resolve().parent
ICON_PATH = APP_DIR / "seagate_icon.svg"
INSTANCE_KEY = "download_seagate_qlinker_v2"
COMPLETE_SOUND = Path("/usr/share/sounds/freedesktop/stereo/complete.oga")


STYLESHEET = """
QMainWindow, QWidget#root {
    background-color: #0B1120;
    color: #E2E8F0;
    font-family: "Inter", "Ubuntu", "Sans Serif";
}
QLabel {
    color: #E2E8F0;
    background: transparent;
}
QLabel#title {
    font-size: 17px;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: -0.3px;
}
QLabel#subtitle {
    font-size: 11px;
    color: #94A3B8;
}
QFrame#masterCard, QFrame#botPane {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 12px;
}
QFrame#rowCard {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 10px;
}
QFrame#botBubble {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 11px;
}
QFrame#userBubble {
    background-color: #164E63;
    border: 1px solid #0891B2;
    border-radius: 11px;
}
QProgressBar {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 5px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:1 #10B981);
    border-radius: 4px;
}
QProgressBar#barPaused::chunk {
    background-color: #D97706;
    border-radius: 4px;
}
QProgressBar#barError::chunk {
    background-color: #EF4444;
    border-radius: 4px;
}
QProgressBar#barDone::chunk {
    background-color: #10B981;
    border-radius: 4px;
}
QPushButton#primaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0891B2, stop:1 #059669);
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#primaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:1 #10B981);
}
QPushButton#secondaryBtn {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 11.5px;
    font-weight: 600;
}
QPushButton#secondaryBtn:hover {
    background-color: #334155;
    color: #FFFFFF;
}
QPushButton#toggleOnBtn {
    background-color: #064E3B;
    color: #6EE7B7;
    border: 1px solid #10B981;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 700;
}
QPushButton#toggleOffBtn {
    background-color: #111827;
    color: #94A3B8;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#toggleOffBtn:hover {
    border-color: #06B6D4;
    color: #E2E8F0;
}
QPushButton#miniBtn {
    background-color: #0F172A;
    color: #CBD5E1;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 10.5px;
    font-weight: 600;
}
QPushButton#miniBtn:hover {
    border-color: #06B6D4;
    color: #FFFFFF;
}
QPushButton#miniWarnBtn {
    background-color: #451A03;
    color: #FDE68A;
    border: 1px solid #D97706;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 10.5px;
    font-weight: 600;
}
QPushButton#miniWarnBtn:hover {
    background-color: #78350F;
}
QPushButton#miniDangerBtn {
    background-color: #1F1215;
    color: #FCA5A5;
    border: 1px solid #7F1D1D;
    border-radius: 6px;
    padding: 4px 7px;
    font-size: 10.5px;
    font-weight: 700;
}
QPushButton#miniDangerBtn:hover {
    background-color: #7F1D1D;
    color: #FFFFFF;
}
QPushButton#chipBtn {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 10.5px;
    font-weight: 600;
}
QPushButton#chipBtn:hover {
    background-color: #0E7490;
    border-color: #06B6D4;
    color: #FFFFFF;
}
QLineEdit#botInput {
    background-color: #0B1120;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 9px;
    padding: 8px 11px;
    font-size: 12px;
}
QLineEdit#botInput:focus {
    border-color: #06B6D4;
}
QComboBox {
    background-color: #0F172A;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px 9px;
    font-size: 11px;
    font-weight: 600;
}
QComboBox QAbstractItemView {
    background-color: #0F172A;
    color: #E2E8F0;
    selection-background-color: #0E7490;
}
QScrollArea {
    border: none;
    background: transparent;
}
QSplitter::handle {
    background-color: #1E293B;
    width: 2px;
}
QSplitter::handle:hover {
    background-color: #06B6D4;
}
"""


def make_tray_icon(dot_hex: str) -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#0F172A"))
    p.setPen(QColor("#06B6D4"))
    p.drawRoundedRect(6, 6, 52, 52, 12, 12)
    p.setBrush(QColor(dot_hex))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(22, 22, 20, 20)
    p.end()
    return QIcon(pm)


def send_desktop_notification(title: str, body: str, urgency: str = "normal", play_sound: bool = False):
    """Send crisp native Linux Mint desktop notification via notify-send (non-blocking)."""
    if shutil.which("notify-send"):
        cmd = [
            "notify-send",
            "-a", "Download Seagate",
            "-u", urgency,
            "-t", "6000",
        ]
        if ICON_PATH.exists():
            cmd += ["-i", str(ICON_PATH)]
        cmd += [title, body]
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    if play_sound and COMPLETE_SOUND.exists() and shutil.which("paplay"):
        try:
            subprocess.Popen(["paplay", str(COMPLETE_SOUND)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


class FlowLayout(QLayout):
    """Simple wrapping layout so QLinker quick-action chips wrap cleanly onto multiple rows."""

    def __init__(self, parent=None, spacing: int = 6):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, idx):
        return self._items[idx] if 0 <= idx < len(self._items) else None

    def takeAt(self, idx):
        return self._items.pop(idx) if 0 <= idx < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(width, test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect.width(), test_only=False, origin=(rect.x(), rect.y()))

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        from PyQt6.QtCore import QSize
        w = 0
        h = 0
        for item in self._items:
            sz = item.minimumSize()
            w = max(w, sz.width())
            h = max(h, sz.height())
        return QSize(w, h)

    def _do_layout(self, width: int, test_only: bool = False, origin=(0, 0)) -> int:
        from PyQt6.QtCore import QPoint, QRect
        ox, oy = origin
        x = ox
        y = oy
        line_h = 0
        for item in self._items:
            sz = item.sizeHint()
            next_x = x + sz.width() + self._spacing
            if next_x - self._spacing > ox + width and line_h > 0:
                x = ox
                y = y + line_h + self._spacing
                next_x = x + sz.width() + self._spacing
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), sz))
            x = next_x
            line_h = max(line_h, sz.height())
        return (y - oy) + line_h


class UrlProbeWorker(QThread):
    """Non-blocking background worker that probes real Content-Disposition filenames & sizes."""

    probed = pyqtSignal(dict)  # {url, custom_name, meta}

    def __init__(self, urls_with_names: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.urls_with_names = urls_with_names

    def run(self):
        for url, custom_name in self.urls_with_names:
            meta = probe_url_metadata(url, timeout=4.0)
            self.probed.emit({"url": url, "custom_name": custom_name, "meta": meta})


class RangePatchWorker(QThread):
    """Background Error-8 hole patcher: finishes middle gaps using open-ended Range: bytes=START-."""

    progress = pyqtSignal(str, int, int, int)  # key, completed, total, speed_bps
    finished_ok = pyqtSignal(str, str, str, int)  # key, filename, filepath, total_bytes
    failed = pyqtSignal(str, str, str)  # key, filename, err_msg

    def __init__(self, key: str, filename: str, filepath: Path, url: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.filename = filename
        self.filepath = filepath
        self.url = url
        self._stop = None

    def run(self):
        import threading
        self._stop = threading.Event()
        try:
            res = patch_missing_slices(
                self.filepath,
                self.url,
                progress_cb=lambda comp, tot, spd: self.progress.emit(self.key, comp, tot, spd),
                stop_event=self._stop,
            )
            if res.get("ok"):
                self.finished_ok.emit(self.key, self.filename, str(self.filepath), int(res.get("total", 0)))
        except Exception as e:
            self.failed.emit(self.key, self.filename, str(e))

    def request_cancel(self):
        if self._stop is not None:
            self._stop.set()


class UrlPromptDialog(QDialog):
    def __init__(self, title: str, prompt: str, default_name: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedWidth(520)
        self.setStyleSheet("""
            QDialog { background-color: #111827; color: #E2E8F0; }
            QLabel { color: #CBD5E1; font-size: 12px; }
            QLineEdit {
                background-color: #0F172A; color: #F8FAFC;
                border: 1px solid #334155; border-radius: 8px;
                padding: 8px 10px; font-size: 12px;
            }
            QPushButton {
                background-color: #0891B2; color: #FFFFFF; border: none;
                border-radius: 7px; padding: 7px 14px; font-weight: 600;
            }
            QPushButton#cancel { background-color: #1E293B; color: #CBD5E1; }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        lbl = QLabel(prompt)
        lbl.setWordWrap(True)
        lay.addWidget(lbl)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Paste direct download URL here (https://...)")
        lay.addWidget(self.url_edit)

        self.name_edit = QLineEdit(default_name)
        self.name_edit.setPlaceholderText("Optional filename (auto-detected if blank)")
        if default_name:
            self.name_edit.setReadOnly(True)
        lay.addWidget(self.name_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        b_cancel = QPushButton("Cancel")
        b_cancel.setObjectName("cancel")
        b_cancel.clicked.connect(self.reject)
        b_ok = QPushButton("Apply")
        b_ok.clicked.connect(self.accept)
        btn_row.addWidget(b_cancel)
        btn_row.addWidget(b_ok)
        lay.addLayout(btn_row)


class DownloadRowWidget(QFrame):
    def __init__(self, on_toggle, on_swap, on_open, on_remove):
        super().__init__()
        self.setObjectName("rowCard")
        self.on_toggle = on_toggle
        self.on_swap = on_swap
        self.on_open = on_open
        self.on_remove = on_remove
        self._data: dict = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(11, 8, 11, 8)
        lay.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.lbl_name = QLabel("—")
        self.lbl_name.setStyleSheet("font-size: 12px; font-weight: 700; color: #F1F5F9;")
        self.lbl_name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        self.lbl_badge = QLabel("PAUSED")
        self.lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_toggle = QPushButton("Start")
        self.btn_toggle.setObjectName("miniBtn")
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.clicked.connect(lambda: self.on_toggle(self._data))

        self.btn_swap = QPushButton("Swap")
        self.btn_swap.setObjectName("miniBtn")
        self.btn_swap.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_swap.setToolTip("Paste a fresh URL and resume from exact saved bytes")
        self.btn_swap.clicked.connect(lambda: self.on_swap(self._data))

        self.btn_open = QPushButton("Open")
        self.btn_open.setObjectName("miniBtn")
        self.btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open.setToolTip("Open downloaded file")
        self.btn_open.clicked.connect(lambda: self.on_open(self._data))
        self.btn_open.hide()

        self.btn_remove = QPushButton("✕")
        self.btn_remove.setObjectName("miniDangerBtn")
        self.btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_remove.setToolTip("Remove from queue (keeps completed files on disk)")
        self.btn_remove.clicked.connect(lambda: self.on_remove(self._data))

        top.addWidget(self.lbl_name, 1)
        top.addWidget(self.lbl_badge)
        top.addWidget(self.btn_toggle)
        top.addWidget(self.btn_swap)
        top.addWidget(self.btn_open)
        top.addWidget(self.btn_remove)
        lay.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFixedHeight(7)
        lay.addWidget(self.bar)

        bot = QHBoxLayout()
        self.lbl_bytes = QLabel("0 MB / —  (0.0%)")
        self.lbl_bytes.setStyleSheet("font-size: 10.5px; color: #94A3B8;")
        self.lbl_metrics = QLabel("0.00 MB/s  •  0 conn  •  ETA —")
        self.lbl_metrics.setStyleSheet("font-size: 10.5px; font-weight: 600; color: #CBD5E1;")
        bot.addWidget(self.lbl_bytes)
        bot.addStretch()
        bot.addWidget(self.lbl_metrics)
        lay.addLayout(bot)

    def update_row(self, row: dict):
        self._data = row
        fname = row["filename"]
        st = row["status"]
        pct = row["pct"]
        comp = row["completed"]
        tot = row["total"]
        spd = row["speed"]
        conns = row["connections"]
        eta = row["eta_sec"]
        err_msg = row.get("error_message", "")

        self.lbl_name.setText(fname)
        self.lbl_name.setToolTip(f"{fname}\n{row.get('filepath', '')}")
        self.bar.setValue(int(round(pct * 10)))

        if st == "active":
            badge = "1x SAFE" if row.get("single_stream") else "DOWNLOADING"
            self._set_badge(badge, "#064E3B", "#34D399", "#10B981")
            self._set_bar_mode("")
            self.btn_toggle.setText("Pause")
            self.btn_toggle.setEnabled(True)
            self.btn_toggle.show()
            self.btn_swap.show()
            self.btn_open.hide()
            self.btn_swap.setObjectName("miniBtn")
        elif st == "complete":
            self._set_badge("COMPLETE", "#064E3B", "#6EE7B7", "#10B981")
            self._set_bar_mode("barDone")
            self.btn_toggle.hide()
            self.btn_swap.hide()
            self.btn_open.show()
        elif st == "error":
            short_err = "EXPIRED" if any(c in err_msg for c in ("403", "410", "404")) else "ERROR"
            self._set_badge(short_err, "#450A0A", "#FCA5A5", "#EF4444")
            self._set_bar_mode("barError")
            self.btn_toggle.setText("Retry")
            self.btn_toggle.setEnabled(True)
            self.btn_toggle.show()
            self.btn_swap.show()
            self.btn_open.hide()
            self.btn_swap.setObjectName("miniWarnBtn")
        elif st == "waiting":
            self._set_badge("QUEUED", "#164E63", "#67E8F9", "#06B6D4")
            self._set_bar_mode("")
            self.btn_toggle.setText("Pause")
            self.btn_toggle.setEnabled(True)
            self.btn_toggle.show()
            self.btn_swap.show()
            self.btn_open.hide()
            self.btn_swap.setObjectName("miniBtn")
        else:
            self._set_badge("READY" if comp == 0 else "PAUSED", "#451A03", "#FCD34D", "#D97706")
            self._set_bar_mode("barPaused")
            self.btn_toggle.setText("Start" if comp == 0 else "Resume")
            self.btn_toggle.setEnabled(True)
            self.btn_toggle.show()
            self.btn_swap.show()
            self.btn_open.hide()
            self.btn_swap.setObjectName("miniBtn")

        self.btn_swap.style().unpolish(self.btn_swap)
        self.btn_swap.style().polish(self.btn_swap)

        tot_str = fmt_bytes(tot) if tot > 0 else "Pending size"
        self.lbl_bytes.setText(f"{fmt_bytes(comp)} / {tot_str}  ({pct:.1f}%)")

        if st == "error" and err_msg:
            trimmed = err_msg if len(err_msg) <= 46 else err_msg[:46] + "..."
            self.lbl_metrics.setText(f"Failed: {trimmed}")
            self.lbl_metrics.setStyleSheet("font-size: 10.5px; font-weight: 600; color: #FCA5A5;")
        elif st == "complete":
            self.lbl_metrics.setText("Saved cleanly ✓")
            self.lbl_metrics.setStyleSheet("font-size: 10.5px; font-weight: 600; color: #34D399;")
        else:
            self.lbl_metrics.setText(f"{fmt_speed(spd)}  •  {conns} conn  •  ETA {fmt_eta(eta)}")
            self.lbl_metrics.setStyleSheet(
                "font-size: 10.5px; font-weight: 600; color: #38BDF8;"
                if st == "active"
                else "font-size: 10.5px; color: #94A3B8;"
            )

    def _set_badge(self, text: str, bg: str, fg: str, border: str):
        self.lbl_badge.setText(text)
        self.lbl_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border: 1px solid {border}; "
            f"border-radius: 6px; padding: 2px 7px; font-size: 9px; font-weight: 700;"
        )

    def _set_bar_mode(self, obj_name: str):
        if self.bar.objectName() != obj_name:
            self.bar.setObjectName(obj_name)
            self.bar.style().unpolish(self.bar)
            self.bar.style().polish(self.bar)


class QLinkerPanel(QFrame):
    """Native QLinker conversational bot drawer for rapid link pasting & download management."""

    commandSubmitted = pyqtSignal(str, str)  # (raw_cmd, display_label)

    def __init__(self):
        super().__init__()
        self.setObjectName("botPane")
        self.setMinimumWidth(315)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)

        # Sub-header
        hdr = QHBoxLayout()
        t_col = QVBoxLayout()
        t_col.setSpacing(0)
        lbl_t = QLabel("💬 QLinker Bot")
        lbl_t.setStyleSheet("font-size: 14px; font-weight: 800; color: #F8FAFC;")
        lbl_s = QLabel("Paste any link to auto-detect & download")
        lbl_s.setStyleSheet("font-size: 10.5px; color: #94A3B8;")
        t_col.addWidget(lbl_t)
        t_col.addWidget(lbl_s)

        btn_menu = QPushButton("↩ Menu")
        btn_menu.setObjectName("miniBtn")
        btn_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_menu.clicked.connect(lambda: self.commandSubmitted.emit("menu", ""))
        hdr.addLayout(t_col, 1)
        hdr.addWidget(btn_menu)
        lay.addLayout(hdr)

        # Chat stream
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.chat_wrap = QWidget()
        self.chat_wrap.setStyleSheet("background: transparent;")
        self.chat_layout = QVBoxLayout(self.chat_wrap)
        self.chat_layout.setContentsMargins(2, 4, 6, 4)
        self.chat_layout.setSpacing(8)
        self.chat_layout.addStretch()
        self.scroll.setWidget(self.chat_wrap)
        lay.addWidget(self.scroll, 1)

        # Composer bar
        comp = QHBoxLayout()
        comp.setSpacing(6)
        self.input_box = QLineEdit()
        self.input_box.setObjectName("botInput")
        self.input_box.setPlaceholderText("Paste download URL or command (status, pause, clear)...")
        self.input_box.returnPressed.connect(self._on_send)

        self.btn_send = QPushButton("Send")
        self.btn_send.setObjectName("primaryBtn")
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_send.clicked.connect(self._on_send)

        comp.addWidget(self.input_box, 1)
        comp.addWidget(self.btn_send)
        lay.addLayout(comp)

    def _on_send(self):
        raw = self.input_box.text().strip()
        if not raw:
            return
        self.input_box.clear()
        self.commandSubmitted.emit(raw, raw)

    def append_user_message(self, text: str):
        row = QHBoxLayout()
        row.addStretch()
        bubble = QFrame()
        bubble.setObjectName("userBubble")
        b_lay = QVBoxLayout(bubble)
        b_lay.setContentsMargins(10, 7, 10, 7)
        display = text if len(text) <= 90 else text[:87] + "..."
        lbl = QLabel(display)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet("font-size: 11.5px; color: #F0F9FF;")
        b_lay.addWidget(lbl)
        row.addWidget(bubble, 0)
        wrap = QWidget()
        wrap.setLayout(row)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, wrap)
        self._trim_and_scroll()

    def append_bot_message(self, text: str, chips: list[dict] | None = None):
        bubble = QFrame()
        bubble.setObjectName("botBubble")
        b_lay = QVBoxLayout(bubble)
        b_lay.setContentsMargins(10, 8, 10, 8)
        b_lay.setSpacing(6)

        hdr = QLabel("💬 QLinker")
        hdr.setStyleSheet("font-size: 10px; font-weight: 800; color: #38BDF8;")
        b_lay.addWidget(hdr)

        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet("font-size: 11.5px; color: #E2E8F0;")
        b_lay.addWidget(lbl)

        if chips:
            chip_box = QWidget()
            chip_box.setStyleSheet("background: transparent;")
            flow = FlowLayout(chip_box, spacing=5)
            for c in chips:
                btn = QPushButton(c["label"])
                btn.setObjectName("chipBtn")
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                cmd = c["cmd"]
                disp = c["label"]
                btn.clicked.connect(lambda _checked=False, _c=cmd, _d=disp: self.commandSubmitted.emit(_c, _d))
                flow.addWidget(btn)
            b_lay.addWidget(chip_box)

        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        self._trim_and_scroll()

    def _trim_and_scroll(self):
        # Cap history at 80 bubbles to keep memory tiny over days of use
        while self.chat_layout.count() > 81:
            item = self.chat_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        QTimer.singleShot(30, lambda: self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum()))


class SeagateWindow(QMainWindow):
    def __init__(self, backend: Aria2Backend, initial_urls: list[str] | None = None):
        super().__init__()
        self.backend = backend
        self.bot = QLinkerBot(backend)
        self._quitting = False
        self._row_widgets: dict[str, DownloadRowWidget] = {}
        self._latest_rows_by_gid: dict[str, dict] = {}
        self._probe_workers: list[UrlProbeWorker] = []
        self._patch_workers: dict[str, RangePatchWorker] = {}
        self._patching_rows: dict[str, dict] = {}
        self._auto_catch = bool(backend.config.get("auto_catch_clipboard", False))
        self._last_clip_url = ""

        self.setWindowTitle("Download Seagate — QLinker & aria2 Manager")
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(1080, 640)
        self.setMinimumSize(780, 500)
        self.setStyleSheet(STYLESHEET)

        self._build_ui()
        self._build_tray()
        self._setup_single_instance_server()
        self._setup_clipboard_watcher()

        # Welcome QLinker greeting
        welcome = self.bot.welcome_reply()
        self.qlinker.append_bot_message(welcome.text, welcome.chips)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        self.timer.start(1000)
        self._poll()

        if initial_urls:
            QTimer.singleShot(350, lambda: self._on_bot_command("\n".join(initial_urls), ""))

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        main = QVBoxLayout(root)
        main.setContentsMargins(14, 12, 14, 10)
        main.setSpacing(10)

        # --- TOP HEADER ---
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        t_col = QVBoxLayout()
        t_col.setSpacing(1)
        lbl_t = QLabel("Download Seagate")
        lbl_t.setObjectName("title")
        self.lbl_subtitle = QLabel(
            f"aria2c 8x Split  •  {self.backend.download_dir}"
        )
        self.lbl_subtitle.setObjectName("subtitle")
        t_col.addWidget(lbl_t)
        t_col.addWidget(self.lbl_subtitle)

        self.btn_autocatch = QPushButton()
        self.btn_autocatch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_autocatch.setToolTip("Watch clipboard for copied download links and prompt in QLinker Bot")
        self.btn_autocatch.clicked.connect(self._toggle_autocatch)
        self._sync_autocatch_btn()

        self.btn_bot_toggle = QPushButton("💬 QLinker")
        self.btn_bot_toggle.setObjectName("toggleOnBtn")
        self.btn_bot_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bot_toggle.setToolTip("Show / hide QLinker Bot drawer")
        self.btn_bot_toggle.clicked.connect(self._toggle_bot_panel)

        self.lbl_disk = QLabel("disk: checking...")
        self.lbl_disk.setStyleSheet(
            "background-color: #111827; color: #34D399; border: 1px solid #1E293B; "
            "border-radius: 8px; padding: 5px 10px; font-size: 11px; font-weight: 700;"
        )

        hdr.addLayout(t_col, 1)
        hdr.addWidget(self.btn_autocatch)
        hdr.addWidget(self.btn_bot_toggle)
        hdr.addWidget(self.lbl_disk)
        main.addLayout(hdr)

        # --- MAIN SPLIT: LEFT DOWNLOAD QUEUE | RIGHT QLINKER BOT ---
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)

        # Left Pane
        left_pane = QWidget()
        left_lay = QVBoxLayout(left_pane)
        left_lay.setContentsMargins(0, 0, 8, 0)
        left_lay.setSpacing(10)

        m_card = QFrame()
        m_card.setObjectName("masterCard")
        m_lay = QVBoxLayout(m_card)
        m_lay.setContentsMargins(13, 10, 13, 10)
        m_lay.setSpacing(8)

        top_stat = QHBoxLayout()
        self.lbl_total_pct = QLabel("0.0%")
        self.lbl_total_pct.setStyleSheet("font-size: 19px; font-weight: 800; color: #F8FAFC;")
        self.lbl_total_bytes = QLabel("Ready — paste a link in QLinker Bot")
        self.lbl_total_bytes.setStyleSheet("font-size: 11.5px; color: #94A3B8;")
        self.lbl_total_speed = QLabel("0.00 MB/s  •  ETA —")
        self.lbl_total_speed.setStyleSheet("font-size: 12.5px; font-weight: 700; color: #38BDF8;")

        top_stat.addWidget(self.lbl_total_pct)
        top_stat.addSpacing(8)
        top_stat.addWidget(self.lbl_total_bytes, 1)
        top_stat.addWidget(self.lbl_total_speed)
        m_lay.addLayout(top_stat)

        self.master_bar = QProgressBar()
        self.master_bar.setRange(0, 1000)
        self.master_bar.setFixedHeight(10)
        m_lay.addWidget(self.master_bar)

        ctrl = QHBoxLayout()
        ctrl.setSpacing(6)

        self.btn_start_all = QPushButton("▶ Start")
        self.btn_start_all.setObjectName("primaryBtn")
        self.btn_start_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start_all.clicked.connect(self._on_start_all)

        self.btn_pause_all = QPushButton("⏸ Pause")
        self.btn_pause_all.setObjectName("secondaryBtn")
        self.btn_pause_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pause_all.clicked.connect(self._on_pause_all)

        self.btn_clear = QPushButton("🧹 Clear Done")
        self.btn_clear.setObjectName("secondaryBtn")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._on_clear_done)

        self.btn_folder = QPushButton("📁 Folder")
        self.btn_folder.setObjectName("secondaryBtn")
        self.btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_folder.setToolTip("Open current download folder (right-click or use QLinker to change)")
        self.btn_folder.clicked.connect(self._on_open_folder)

        self.speed_combo = QComboBox()
        self.speed_combo.addItem("Cap: Max", "0")
        self.speed_combo.addItem("Cap: 10M", "10M")
        self.speed_combo.addItem("Cap: 5M", "5M")
        self.speed_combo.addItem("Cap: 2M", "2M")
        self.speed_combo.addItem("Cap: 1M", "1M")
        self._sync_speed_combo(self.backend.speed_cap)
        self.speed_combo.currentIndexChanged.connect(self._on_speed_cap_changed)

        ctrl.addWidget(self.btn_start_all)
        ctrl.addWidget(self.btn_pause_all)
        ctrl.addWidget(self.btn_clear)
        ctrl.addWidget(self.btn_folder)
        ctrl.addStretch()
        ctrl.addWidget(self.speed_combo)
        m_lay.addLayout(ctrl)

        left_lay.addWidget(m_card)

        # Scrollable queue rows
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.rows_container = QWidget()
        self.rows_container.setStyleSheet("background: transparent;")
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(0, 0, 4, 0)
        self.rows_layout.setSpacing(7)

        self.lbl_empty = QLabel(
            "No active downloads in queue.\n\n"
            "Paste any direct link into 💬 QLinker Bot on the right —\n"
            "it detects the filename, starts 8x split downloading, and notifies you when done!"
        )
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setStyleSheet(
            "color: #64748B; font-size: 12px; padding: 36px 20px; "
            "border: 1px dashed #1E293B; border-radius: 12px;"
        )
        self.rows_layout.addWidget(self.lbl_empty)
        self.rows_layout.addStretch()
        scroll.setWidget(self.rows_container)
        left_lay.addWidget(scroll, 1)

        # Right Pane: QLinker Bot
        self.qlinker = QLinkerPanel()
        self.qlinker.commandSubmitted.connect(self._on_bot_command)

        self.splitter.addWidget(left_pane)
        self.splitter.addWidget(self.qlinker)
        self.splitter.setSizes([640, 400])
        main.addWidget(self.splitter, 1)

        # --- QUIET FOOTER ---
        foot = QHBoxLayout()
        self.lbl_footer = QLabel("Session auto-saves every 15s  •  Safe single-stream auto-recovery on Error 8")
        self.lbl_footer.setStyleSheet("font-size: 10.5px; color: #64748B;")
        btn_pick_dir = QPushButton("Change Folder")
        btn_pick_dir.setObjectName("miniBtn")
        btn_pick_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_pick_dir.clicked.connect(self._on_pick_folder)
        btn_hide = QPushButton("Hide to Tray")
        btn_hide.setObjectName("miniBtn")
        btn_hide.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_hide.clicked.connect(self._hide_to_tray)
        foot.addWidget(self.lbl_footer, 1)
        foot.addWidget(btn_pick_dir)
        foot.addWidget(btn_hide)
        main.addLayout(foot)

    def _build_tray(self):
        self.icon_idle = make_tray_icon("#F59E0B")
        self.icon_active = make_tray_icon("#06B6D4")
        self.icon_done = make_tray_icon("#10B981")

        self.tray = QSystemTrayIcon(self.icon_idle, self)
        self.tray.setToolTip("Download Seagate — Ready")
        menu = QMenu()
        a_open = QAction("Open Download Seagate", self)
        a_open.triggered.connect(self._show_window)
        a_start = QAction("Start / Resume All", self)
        a_start.triggered.connect(self._on_start_all)
        a_pause = QAction("Pause All", self)
        a_pause.triggered.connect(self._on_pause_all)
        a_quit = QAction("Save & Quit", self)
        a_quit.triggered.connect(self._quit_app)
        menu.addAction(a_open)
        menu.addSeparator()
        menu.addAction(a_start)
        menu.addAction(a_pause)
        menu.addSeparator()
        menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda r: self._show_window()
            if r in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick)
            else None
        )
        self.tray.show()

    def _setup_single_instance_server(self):
        QLocalServer.removeServer(INSTANCE_KEY)
        self.ipc_server = QLocalServer(self)
        self.ipc_server.newConnection.connect(self._on_ipc_connection)
        self.ipc_server.listen(INSTANCE_KEY)

    def _on_ipc_connection(self):
        sock = self.ipc_server.nextPendingConnection()
        if not sock:
            return
        sock.waitForReadyRead(300)
        msg = bytes(sock.readAll()).decode("utf-8", errors="ignore").strip()
        sock.close()
        self._show_window()
        if msg.startswith("URL:"):
            url = msg[4:].strip()
            if url:
                self._on_bot_command(url, url)

    def _setup_clipboard_watcher(self):
        self.clipboard = QApplication.clipboard()
        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

    def _on_clipboard_changed(self):
        if not self._auto_catch:
            return
        text = (self.clipboard.text() or "").strip()
        if not text or len(text) > 1500:
            return
        urls = extract_urls_with_names(text)
        if not urls:
            return
        first_url = urls[0][0]
        if first_url == self._last_clip_url:
            return
        self._last_clip_url = first_url
        short_name = infer_filename_from_url(first_url) or first_url[:52]
        self.qlinker.append_bot_message(
            f"📋 Detected link in clipboard:\n{short_name}",
            chips=[
                {"label": "⬇ Download Now", "cmd": first_url},
                {"label": "Dismiss", "cmd": "status"},
            ],
        )

    # --- QLinker Bot Handling ---

    def _on_bot_command(self, cmd: str, display_label: str):
        if cmd.startswith("__ui_swap__:"):
            gid = cmd.split(":", 1)[1].strip()
            row = self._latest_rows_by_gid.get(gid)
            if row:
                self._on_swap_url(row)
            return

        if display_label:
            self.qlinker.append_user_message(display_label)

        try:
            snap = self.backend.poll_snapshot()
        except Exception:
            snap = None
        reply: BotReply = self.bot.handle_input(cmd, snapshot=snap)
        self.qlinker.append_bot_message(reply.text, reply.chips)

        if reply.ui_action:
            self._run_ui_action(reply.ui_action)

        if reply.urls_to_queue:
            self._queue_urls_async(reply.urls_to_queue)
        else:
            self._poll()

    def _queue_urls_async(self, urls_with_names: list[tuple[str, str]]):
        worker = UrlProbeWorker(urls_with_names, self)
        worker.probed.connect(self._on_url_probed)
        worker.finished.connect(lambda w=worker: self._cleanup_worker(w))
        self._probe_workers.append(worker)
        worker.start()

    def _cleanup_worker(self, w: UrlProbeWorker):
        if w in self._probe_workers:
            self._probe_workers.remove(w)
        w.deleteLater()

    def _on_url_probed(self, payload: dict):
        url = payload["url"]
        custom_name = payload["custom_name"]
        meta = payload["meta"]
        fname = custom_name or meta.get("filename") or infer_filename_from_url(url) or None
        size = int(meta.get("size", 0) or 0)
        bounded_ok = bool(meta.get("supports_bounded_range", True))
        single_stream = (not bool(meta.get("accept_ranges", True))) or (not bounded_ok)
        if not bounded_ok:
            self.backend.remember_single_stream_host(url)

        try:
            gid = self.backend.add_download(
                url,
                filename=fname,
                start_paused=False,
                persist=True,
                single_stream=single_stream,
            )
            size_str = f" ({fmt_bytes(size)})" if size > 0 else ""
            mode_str = (
                "Safe 1x stream (auto-detected host range quirk)"
                if not bounded_ok
                else ("Safe 1x stream" if single_stream else f"{self.backend.conn_per_file}x split")
            )
            shown_name = fname or "auto-detected file"
            self.qlinker.append_bot_message(
                f"⬇ Downloading \"{shown_name}\"{size_str}\nMode: {mode_str}  •  Folder: {self.backend.download_dir.name}",
                chips=[
                    {"label": "⏸ Pause", "cmd": f"pause {gid}"},
                    {"label": "📊 Status", "cmd": "status"},
                    {"label": "📂 Open Folder", "cmd": "open folder"},
                ],
            )
            self._poll()
        except Exception as e:
            self.qlinker.append_bot_message(f"⚠️ Could not queue URL:\n{e}")

    def _run_ui_action(self, action: dict):
        atype = action.get("type")
        if atype == "open_path":
            p = action.get("path", "")
            if p:
                try:
                    subprocess.Popen(["xdg-open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    pass
        elif atype == "pick_folder":
            self._on_pick_folder()
        elif atype == "sync_folder":
            self.lbl_subtitle.setText(f"aria2c 8x Split  •  {self.backend.download_dir}")
        elif atype == "sync_speed_cap":
            self._sync_speed_combo(action.get("value", "0"))
        elif atype == "set_clipboard":
            self._auto_catch = bool(action.get("enabled", False))
            self.backend.config["auto_catch_clipboard"] = self._auto_catch
            self.backend.save_queue_config()
            self._sync_autocatch_btn()

    # --- Polling & Proactive Event Notifications ---

    def _poll(self):
        try:
            snap = self.backend.poll_snapshot()
        except Exception as e:
            self.lbl_footer.setText(f"RPC notice: {e}")
            return

        pct = snap["overall_pct"]
        done_b = snap["total_done"]
        tot_b = snap["total_size"]
        spd = snap["total_speed"]
        eta = snap["overall_eta"]
        c = snap["counts"]
        rows = snap["rows"]

        # Merge any active background RangePatchWorker rows into display
        if self._patching_rows:
            rows = list(self._patching_rows.values()) + rows
            c = dict(c)
            c["active"] += sum(1 for pr in self._patching_rows.values() if pr["status"] == "active")
            spd += sum(pr["speed"] for pr in self._patching_rows.values() if pr["status"] == "active")
            done_b += sum(pr["completed"] for pr in self._patching_rows.values())
            tot_b += sum(pr["total"] for pr in self._patching_rows.values())
            pct = (done_b / tot_b * 100.0) if tot_b > 0 else pct

        self.lbl_disk.setText(f"{snap['disk_label']}: {snap['disk_free_gb']:.1f} GB free")
        self.lbl_subtitle.setText(f"aria2c {self.backend.conn_per_file}x Split  •  {snap['download_dir']}")
        self.lbl_total_pct.setText(f"{pct:.1f}%")
        self.master_bar.setValue(int(round(pct * 10)))

        if not rows:
            self.lbl_total_bytes.setText("Queue empty — paste a link in QLinker Bot")
        else:
            tot_lbl = fmt_bytes(tot_b) if tot_b > 0 else "Pending size"
            status_bits = f"{c['active']} active • {c['paused']} paused • {c['complete']} done"
            if c["error"] > 0:
                status_bits += f" • {c['error']} err"
            self.lbl_total_bytes.setText(f"{fmt_bytes(done_b)} / {tot_lbl}  ({status_bits})")
        self.lbl_total_speed.setText(f"{fmt_speed(spd)}  •  ETA {fmt_eta(eta)}")

        # Tray icon truth
        if c["active"] > 0:
            self.tray.setIcon(self.icon_active)
            self.tray.setToolTip(f"Download Seagate — {pct:.1f}% • {fmt_speed(spd)} • ETA {fmt_eta(eta)}")
        elif c["complete"] > 0 and c["paused"] == 0 and c["waiting"] == 0 and c["error"] == 0:
            self.tray.setIcon(self.icon_done)
            self.tray.setToolTip("Download Seagate — All Downloads Complete!")
        else:
            self.tray.setIcon(self.icon_idle)
            self.tray.setToolTip("Download Seagate — Ready")

        # Sync row widgets cleanly (including removals!)
        self.lbl_empty.setVisible(len(rows) == 0)
        active_keys = set()
        self._latest_rows_by_gid.clear()

        for idx, row in enumerate(rows):
            key = row["gid"] or row["filename"]
            active_keys.add(key)
            if row["gid"]:
                self._latest_rows_by_gid[row["gid"]] = row
            w = self._row_widgets.get(key)
            if w is None:
                w = DownloadRowWidget(self._on_toggle_one, self._on_swap_url, self._on_open_file, self._on_remove_one)
                self._row_widgets[key] = w
                self.rows_layout.insertWidget(self.rows_layout.count() - 1, w)
            w.update_row(row)

        for stale_key in list(self._row_widgets.keys()):
            if stale_key not in active_keys:
                w = self._row_widgets.pop(stale_key)
                self.rows_layout.removeWidget(w)
                w.deleteLater()

        # Process proactive backend events (completions, auto-recovery, errors)
        for ev in snap.get("events", []):
            if ev["type"] == "range_error":
                r = ev["row"]
                self.backend.remember_single_stream_host(r.get("url", ""))
                self._start_range_patch(r)
            bot_reply = self.bot.format_event(ev)
            if bot_reply:
                self.qlinker.append_bot_message(bot_reply.text, bot_reply.chips)
                if bot_reply.notify:
                    title, body, urg = bot_reply.notify
                    play_snd = ev["type"] in ("completed", "all_completed")
                    send_desktop_notification(title, body, urgency=urg, play_sound=play_snd)
                    if not shutil.which("notify-send"):
                        icon = (
                            QSystemTrayIcon.MessageIcon.Warning
                            if urg == "critical"
                            else QSystemTrayIcon.MessageIcon.Information
                        )
                        self.tray.showMessage(title, body, icon, 4500)

    def _start_range_patch(self, row: dict):
        fname = row.get("filename", "")
        fpath = Path(row.get("filepath", ""))
        url = row.get("url", "")
        gid = row.get("gid", "")
        key = f"patch:{fname}"
        if key in self._patch_workers or not url or not fpath.exists():
            return
        # Remove errored aria2 task so it doesn't hold the file while we patch the missing gap
        try:
            self.backend.remove_one(gid, fname, delete_files=False)
        except Exception:
            pass
        self._patching_rows[key] = {
            "gid": key,
            "filename": fname,
            "filepath": str(fpath),
            "dir": str(fpath.parent),
            "url": url,
            "status": "active",
            "completed": row.get("completed", 0),
            "total": row.get("total", 0),
            "pct": row.get("pct", 0.0),
            "speed": 0,
            "connections": 1,
            "eta_sec": -1,
            "error_code": "",
            "error_message": "",
            "single_stream": True,
        }
        worker = RangePatchWorker(key, fname, fpath, url, self)
        worker.progress.connect(self._on_patch_progress)
        worker.finished_ok.connect(self._on_patch_done)
        worker.failed.connect(self._on_patch_failed)
        self._patch_workers[key] = worker
        worker.start()

    def _on_patch_progress(self, key: str, comp: int, tot: int, spd: int):
        pr = self._patching_rows.get(key)
        if not pr:
            return
        pr["completed"] = comp
        pr["total"] = tot
        pr["pct"] = (comp / tot * 100.0) if tot > 0 else 0.0
        pr["speed"] = spd
        pr["eta_sec"] = int((tot - comp) / spd) if (spd > 0 and tot > comp) else -1

    def _on_patch_done(self, key: str, fname: str, fpath: str, tot: int):
        w = self._patch_workers.pop(key, None)
        if w:
            w.deleteLater()
        pr = self._patching_rows.get(key)
        if pr:
            pr["status"] = "complete"
            pr["completed"] = tot
            pr["total"] = tot
            pr["pct"] = 100.0
            pr["speed"] = 0
            pr["eta_sec"] = 0
        reply = self.bot.format_event({
            "type": "completed",
            "row": {"filename": fname, "filepath": fpath, "dir": str(Path(fpath).parent), "total": tot},
        })
        if reply:
            self.qlinker.append_bot_message(reply.text, reply.chips)
            if reply.notify:
                send_desktop_notification(reply.notify[0], reply.notify[1], urgency="normal", play_sound=True)

    def _on_patch_failed(self, key: str, fname: str, err: str):
        w = self._patch_workers.pop(key, None)
        if w:
            w.deleteLater()
        pr = self._patching_rows.get(key)
        if pr:
            pr["status"] = "error"
            pr["speed"] = 0
            pr["error_message"] = err
        self.qlinker.append_bot_message(f"⚠️ Range patch failed on \"{fname}\":\n{err}")

    # --- UI Button Actions ---

    def _toggle_bot_panel(self):
        vis = not self.qlinker.isVisible()
        self.qlinker.setVisible(vis)
        self.btn_bot_toggle.setObjectName("toggleOnBtn" if vis else "toggleOffBtn")
        self.btn_bot_toggle.style().unpolish(self.btn_bot_toggle)
        self.btn_bot_toggle.style().polish(self.btn_bot_toggle)

    def _toggle_autocatch(self):
        self._auto_catch = not self._auto_catch
        self.backend.config["auto_catch_clipboard"] = self._auto_catch
        self.backend.save_queue_config()
        self._sync_autocatch_btn()
        state = "ON" if self._auto_catch else "OFF"
        self.qlinker.append_bot_message(f"📋 Clipboard link auto-catcher is now **{state}**.")

    def _sync_autocatch_btn(self):
        self.btn_autocatch.setText("📋 Auto-Catch: ON" if self._auto_catch else "📋 Auto-Catch")
        self.btn_autocatch.setObjectName("toggleOnBtn" if self._auto_catch else "toggleOffBtn")
        self.btn_autocatch.style().unpolish(self.btn_autocatch)
        self.btn_autocatch.style().polish(self.btn_autocatch)

    def _sync_speed_combo(self, cap_val: str):
        self.speed_combo.blockSignals(True)
        idx = self.speed_combo.findData(cap_val)
        if idx >= 0:
            self.speed_combo.setCurrentIndex(idx)
        self.speed_combo.blockSignals(False)

    def _on_start_all(self):
        try:
            self.backend.start_all()
            self._poll()
        except Exception as e:
            QMessageBox.warning(self, "Start Error", str(e))

    def _on_pause_all(self):
        try:
            self.backend.pause_all()
            self._poll()
        except Exception as e:
            QMessageBox.warning(self, "Pause Error", str(e))

    def _on_clear_done(self):
        n = self.backend.clear_completed()
        if n > 0:
            self.qlinker.append_bot_message(f"🧹 Cleared {n} completed item(s) from queue.")
        self._poll()

    def _on_toggle_one(self, row: dict):
        gid = row.get("gid", "")
        st = row.get("status", "")
        try:
            if st == "error":
                self.backend.retry_one(gid, row.get("filename", ""), row.get("url", ""), single_stream=False)
            elif st in ("active", "waiting"):
                self.backend.pause_one(gid)
            elif gid:
                self.backend.resume_one(gid)
            self._poll()
        except Exception as e:
            QMessageBox.warning(self, "Action Error", str(e))

    def _on_swap_url(self, row: dict):
        fname = row.get("filename", "")
        gid = row.get("gid", "")
        dlg = UrlPromptDialog(
            "Swap / Refresh Download URL",
            f"Paste a fresh link for:\n{fname}\n\naria2c will resume from the exact bytes already saved.",
            default_name=fname,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new_url = dlg.url_edit.text().strip()
            if not new_url:
                return
            try:
                self.backend.swap_url(gid, fname, new_url, auto_resume=True)
                self.qlinker.append_bot_message(f"🔄 Swapped URL for \"{fname}\" and resumed.")
                self._poll()
            except Exception as e:
                QMessageBox.warning(self, "Swap URL Failed", str(e))

    def _on_open_file(self, row: dict):
        fp = row.get("filepath", "")
        if fp and Path(fp).exists():
            subprocess.Popen(["xdg-open", fp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            self._on_open_folder()

    def _on_remove_one(self, row: dict):
        gid = row.get("gid", "")
        fname = row.get("filename", "")
        if gid.startswith("patch:"):
            w = self._patch_workers.pop(gid, None)
            if w:
                w.request_cancel()
            self._patching_rows.pop(gid, None)
            self._poll()
            return
        try:
            self.backend.remove_one(gid, fname, delete_files=False)
            self._poll()
        except Exception as e:
            QMessageBox.warning(self, "Remove Error", str(e))

    def _on_open_folder(self):
        try:
            subprocess.Popen(["xdg-open", str(self.backend.download_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    def _on_pick_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, "Select Download Folder", str(self.backend.download_dir))
        if chosen:
            try:
                new_p = self.backend.set_download_dir(chosen)
                self.qlinker.append_bot_message(f"📁 Download folder changed to:\n{new_p}")
                self._poll()
            except Exception as e:
                QMessageBox.warning(self, "Folder Error", str(e))

    def _on_speed_cap_changed(self):
        val = self.speed_combo.currentData() or "0"
        try:
            self.backend.set_global_speed_limit(str(val))
        except Exception:
            pass

    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _hide_to_tray(self):
        self.hide()
        send_desktop_notification(
            "Download Seagate",
            "Running quietly in the tray. You'll be notified when downloads finish!",
            urgency="low",
        )

    def _quit_app(self):
        self._quitting = True
        self.timer.stop()
        for w in list(self._patch_workers.values()):
            w.request_cancel()
        try:
            self.ipc_server.close()
        except Exception:
            pass
        self.backend.shutdown()
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if not self._quitting:
            try:
                snap = self.backend.poll_snapshot()
                if snap["counts"]["active"] > 0:
                    event.ignore()
                    self._hide_to_tray()
                    return
            except Exception:
                pass
        self._quitting = True
        self.timer.stop()
        try:
            self.ipc_server.close()
        except Exception:
            pass
        self.backend.shutdown()
        self.tray.hide()
        event.accept()


def _notify_existing_instance(initial_urls: list[str]) -> bool:
    """If Download Seagate is already running, raise it (and pass any URL) instead of opening a duplicate."""
    sock = QLocalSocket()
    sock.connectToServer(INSTANCE_KEY)
    if not sock.waitForConnected(250):
        return False
    payload = f"URL:{initial_urls[0]}" if initial_urls else "SHOW"
    sock.write(payload.encode("utf-8"))
    sock.flush()
    sock.waitForBytesWritten(300)
    sock.disconnectFromServer()
    return True


def main():
    os.environ.setdefault("DISPLAY", ":0")
    app = QApplication(sys.argv)
    app.setApplicationName("Download Seagate")
    app.setQuitOnLastWindowClosed(False)

    cli_urls = [a for a in sys.argv[1:] if a.startswith(("http://", "https://", "ftp://", "magnet:"))]
    if _notify_existing_instance(cli_urls):
        sys.exit(0)

    backend = Aria2Backend()
    try:
        backend.start()
    except Exception as e:
        QMessageBox.critical(None, "Download Seagate Startup Error", str(e))
        sys.exit(1)

    win = SeagateWindow(backend, initial_urls=cli_urls)
    signal.signal(signal.SIGINT, lambda *_: win._quit_app())
    sig_t = QTimer()
    sig_t.start(250)
    sig_t.timeout.connect(lambda: None)

    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
