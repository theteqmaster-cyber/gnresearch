#!/usr/bin/env python3
"""TV Casty — Sleek, Resource-Efficient PyQt6 Desktop App & System Tray for Samsung Miracast."""

import os
import signal
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from tv_casty_service import TVCastyService

APP_DIR = Path(__file__).resolve().parent
ICON_PATH = APP_DIR / "tv_casty_icon.svg"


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
    font-size: 19px;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.3px;
}
QLabel#subtitle {
    font-size: 11px;
    color: #94A3B8;
}
QLabel#sectionLabel {
    font-size: 10px;
    font-weight: 700;
    color: #64748B;
    letter-spacing: 1px;
}
QLabel#truthLine {
    font-size: 12px;
    color: #94A3B8;
}
QFrame#card {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 12px;
}
QFrame#metricTile {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 10px;
}
QLabel#metricTitle {
    font-size: 9px;
    font-weight: 700;
    color: #64748B;
    letter-spacing: 0.8px;
}
QLabel#metricValue {
    font-size: 13px;
    font-weight: 700;
    color: #F1F5F9;
}
QLabel#metricSub {
    font-size: 10px;
    color: #94A3B8;
}
QComboBox {
    background-color: #0F172A;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 12px;
    font-weight: 500;
}
QComboBox:hover {
    border-color: #06B6D4;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #0F172A;
    color: #F1F5F9;
    selection-background-color: #0E7490;
    border: 1px solid #334155;
}
QPushButton#scanBtn {
    background-color: #1E293B;
    color: #CBD5E1;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#scanBtn:hover {
    background-color: #334155;
    color: #FFFFFF;
}
QPushButton#powerBtnOff {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0891B2, stop:1 #059669);
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 13.5px;
    font-weight: 700;
    letter-spacing: 0.3px;
}
QPushButton#powerBtnOff:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:1 #10B981);
}
QPushButton#powerBtnWait {
    background-color: #B45309;
    color: #FEF3C7;
    border: 1px solid #F59E0B;
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 13.5px;
    font-weight: 700;
}
QPushButton#powerBtnWait:hover {
    background-color: #92400E;
}
QPushButton#powerBtnOn {
    background-color: #991B1B;
    color: #FEE2E2;
    border: 1px solid #EF4444;
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 13.5px;
    font-weight: 700;
}
QPushButton#powerBtnOn:hover {
    background-color: #B91C1C;
}
QPushButton#modeCard {
    background-color: #0F172A;
    color: #CBD5E1;
    border: 1.5px solid #1E293B;
    border-radius: 10px;
    padding: 8px 11px;
    text-align: left;
    font-size: 12px;
}
QPushButton#modeCard:hover {
    border-color: #334155;
    background-color: #162033;
}
QPushButton#modeCard:checked {
    background-color: #0D2B36;
    border: 1.5px solid #06B6D4;
    color: #FFFFFF;
}
QPushButton#pillBtn {
    background-color: #0F172A;
    color: #94A3B8;
    border: 1px solid #1E293B;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#pillBtn:hover {
    border-color: #334155;
    color: #E2E8F0;
}
QPushButton#pillBtn:checked {
    background-color: #0E3A4A;
    border-color: #06B6D4;
    color: #67E8F9;
}
QPushButton#ghostBtn {
    background: transparent;
    color: #64748B;
    border: none;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 6px;
}
QPushButton#ghostBtn:hover {
    color: #CBD5E1;
}
QPlainTextEdit#logBox {
    background-color: #060A14;
    color: #94A3B8;
    border: 1px solid #1E293B;
    border-radius: 8px;
    font-family: "JetBrains Mono", "Ubuntu Mono", "Monospace";
    font-size: 10px;
    padding: 6px;
}
"""


def make_status_icon(dot_color: str) -> QIcon:
    """Paint a crisp 64x64 tray icon with a live-truth colored status dot."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Dark rounded screen frame
    p.setBrush(QColor("#0F172A"))
    p.setPen(QColor("#38BDF8"))
    p.drawRoundedRect(4, 8, 56, 40, 8, 8)
    # Stand
    p.drawLine(22, 54, 42, 54)
    p.drawLine(32, 48, 32, 54)
    # Live truth status badge dot
    p.setBrush(QColor(dot_color))
    p.setPen(QColor("#0B1120"))
    p.drawEllipse(38, 22, 18, 18)
    p.end()
    return QIcon(pm)


class SignalBridge(QObject):
    state_changed = pyqtSignal(str, str)
    log_received = pyqtSignal(str)
    peers_received = pyqtSignal(list)


class MetricTile(QFrame):
    def __init__(self, title: str, value: str = "—", sub: str = ""):
        super().__init__()
        self.setObjectName("metricTile")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(1)

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("metricTitle")
        self.lbl_value = QLabel(value)
        self.lbl_value.setObjectName("metricValue")
        self.lbl_sub = QLabel(sub)
        self.lbl_sub.setObjectName("metricSub")

        lay.addWidget(self.lbl_title)
        lay.addWidget(self.lbl_value)
        lay.addWidget(self.lbl_sub)

    def set_data(self, value: str, sub: str, accent_color: str | None = None):
        self.lbl_value.setText(value)
        self.lbl_sub.setText(sub)
        if accent_color:
            self.lbl_value.setStyleSheet(f"color: {accent_color}; font-size: 13px; font-weight: 700;")
        else:
            self.lbl_value.setStyleSheet("color: #F1F5F9; font-size: 13px; font-weight: 700;")


class TVCastyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TV Casty — Wireless Display")
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setFixedWidth(480)
        self.setStyleSheet(STYLESHEET)

        self._quitting = False
        self._pulse_on = True
        self._known_peers: list[dict] = []

        self.bridge = SignalBridge()
        self.bridge.state_changed.connect(self._on_state_changed)
        self.bridge.log_received.connect(self._append_log)
        self.bridge.peers_received.connect(self._on_peers_discovered)

        self.service = TVCastyService(
            on_state=lambda s, d: self.bridge.state_changed.emit(s, d),
            on_log=lambda line: self.bridge.log_received.emit(line),
            on_peers=lambda peers: self.bridge.peers_received.emit(peers),
        )

        self._build_ui()
        self._build_tray()
        self._sync_controls_from_config()

        # Poll live ground-truth telemetry every 1.0s
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_truth)
        self.timer.start(1000)
        self._refresh_truth()

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        main = QVBoxLayout(root)
        main.setContentsMargins(16, 12, 16, 10)
        main.setSpacing(9)

        # --- HEADER ---
        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        lbl_t = QLabel("TV Casty")
        lbl_t.setObjectName("title")
        lbl_s = QLabel("Hardware VA-API Wireless Display")
        lbl_s.setObjectName("subtitle")
        title_col.addWidget(lbl_t)
        title_col.addWidget(lbl_s)

        self.badge = QLabel("●  OFFLINE")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._style_badge("#1E293B", "#94A3B8", "#334155")

        hdr.addLayout(title_col)
        hdr.addStretch()
        hdr.addWidget(self.badge)
        main.addLayout(hdr)

        # --- TARGET TV + POWER CARD ---
        ctrl_card = QFrame()
        ctrl_card.setObjectName("card")
        cc_lay = QVBoxLayout(ctrl_card)
        cc_lay.setContentsMargins(12, 9, 12, 9)
        cc_lay.setSpacing(7)

        tv_hdr = QHBoxLayout()
        lbl_tv = QLabel("TARGET DISPLAY")
        lbl_tv.setObjectName("sectionLabel")
        self.btn_scan = QPushButton("↻ Scan")
        self.btn_scan.setObjectName("scanBtn")
        self.btn_scan.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scan.clicked.connect(self._on_scan_clicked)
        tv_hdr.addWidget(lbl_tv)
        tv_hdr.addStretch()
        tv_hdr.addWidget(self.btn_scan)
        cc_lay.addLayout(tv_hdr)

        self.tv_combo = QComboBox()
        self.tv_combo.setMinimumHeight(31)
        cc_lay.addWidget(self.tv_combo)

        self.btn_power = QPushButton("⏻   Cast to TV")
        self.btn_power.setObjectName("powerBtnOff")
        self.btn_power.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_power.setMinimumHeight(39)
        self.btn_power.clicked.connect(self._on_power_clicked)
        cc_lay.addWidget(self.btn_power)

        self.lbl_truth = QLabel("Ready — click Cast and press Allow on your Samsung TV")
        self.lbl_truth.setObjectName("truthLine")
        self.lbl_truth.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_truth.setWordWrap(True)
        cc_lay.addWidget(self.lbl_truth)

        main.addWidget(ctrl_card)

        # --- DISPLAY MODE CARD (EXTEND vs MIRROR DIRECT) ---
        mode_card = QFrame()
        mode_card.setObjectName("card")
        mc_lay = QVBoxLayout(mode_card)
        mc_lay.setContentsMargins(12, 9, 12, 9)
        mc_lay.setSpacing(7)

        m_hdr = QHBoxLayout()
        lbl_m = QLabel("DISPLAY MODE")
        lbl_m.setObjectName("sectionLabel")
        lbl_live_hint = QLabel("Switches live without disconnecting")
        lbl_live_hint.setStyleSheet("font-size: 10px; color: #475569;")
        m_hdr.addWidget(lbl_m)
        m_hdr.addStretch()
        m_hdr.addWidget(lbl_live_hint)
        mc_lay.addLayout(m_hdr)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)

        self.btn_extend = QPushButton("⊞  Extend Screen\n     2nd wireless monitor")
        self.btn_extend.setObjectName("modeCard")
        self.btn_extend.setCheckable(True)
        self.btn_extend.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_extend.clicked.connect(lambda: self._select_mode("extend"))

        self.btn_mirror = QPushButton("▣  Mirror Direct\n     Clone laptop screen")
        self.btn_mirror.setObjectName("modeCard")
        self.btn_mirror.setCheckable(True)
        self.btn_mirror.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mirror.clicked.connect(lambda: self._select_mode("mirror"))

        mode_row.addWidget(self.btn_extend)
        mode_row.addWidget(self.btn_mirror)
        mc_lay.addLayout(mode_row)

        # Extend side placement row
        self.side_row_widget = QWidget()
        side_row = QHBoxLayout(self.side_row_widget)
        side_row.setContentsMargins(0, 0, 0, 0)
        side_row.setSpacing(8)
        lbl_pos = QLabel("TV Position:")
        lbl_pos.setStyleSheet("font-size: 11px; color: #94A3B8;")
        self.btn_left = QPushButton("◀  Left of Laptop")
        self.btn_left.setObjectName("pillBtn")
        self.btn_left.setCheckable(True)
        self.btn_left.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_left.clicked.connect(lambda: self._select_side("left"))

        self.btn_right = QPushButton("Right of Laptop  ▶")
        self.btn_right.setObjectName("pillBtn")
        self.btn_right.setCheckable(True)
        self.btn_right.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_right.clicked.connect(lambda: self._select_side("right"))

        side_row.addWidget(lbl_pos)
        side_row.addWidget(self.btn_left, 1)
        side_row.addWidget(self.btn_right, 1)
        mc_lay.addWidget(self.side_row_widget)

        main.addWidget(mode_card)

        # --- STREAM SETTINGS (QUALITY + AUDIO) ---
        opt_card = QFrame()
        opt_card.setObjectName("card")
        oc_lay = QVBoxLayout(opt_card)
        oc_lay.setContentsMargins(12, 8, 12, 8)
        oc_lay.setSpacing(6)

        lbl_opt = QLabel("QUALITY & AUDIO")
        lbl_opt.setObjectName("sectionLabel")
        oc_lay.addWidget(lbl_opt)

        q_row = QHBoxLayout()
        q_row.setSpacing(7)
        self.preset_btns: dict[str, QPushButton] = {}
        for key, text in [("720p60", "720p • 60fps"), ("1080p30", "1080p • 30fps"), ("720p30", "720p • 30fps")]:
            b = QPushButton(text)
            b.setObjectName("pillBtn")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _chk, k=key: self._select_preset(k))
            self.preset_btns[key] = b
            q_row.addWidget(b, 1)
        oc_lay.addLayout(q_row)

        self.btn_audio = QPushButton("♪  TV Audio: ON  (Routing PC audio to Samsung TV)")
        self.btn_audio.setObjectName("pillBtn")
        self.btn_audio.setCheckable(True)
        self.btn_audio.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_audio.clicked.connect(self._on_audio_toggled)
        oc_lay.addWidget(self.btn_audio)

        main.addWidget(opt_card)

        # --- LIVE TELEMETRY (TRUTH DASHBOARD) ---
        tel_lbl = QLabel("LIVE ENGINE TRUTH")
        tel_lbl.setObjectName("sectionLabel")
        main.addWidget(tel_lbl)

        grid = QGridLayout()
        grid.setSpacing(7)
        self.tile_stream = MetricTile("STREAM & GPU", "Idle", "Intel VA-API Ready")
        self.tile_flow = MetricTile("LIVE PACKET FLOW", "0.00 Mbps", "No packets active")
        self.tile_disp = MetricTile("ACTIVE DISPLAY", "Single", "eDP-1")
        self.tile_sys = MetricTile("LINK & FOOTPRINT", "Not linked", "CPU 0.0% • 0 MB")

        grid.addWidget(self.tile_stream, 0, 0)
        grid.addWidget(self.tile_flow, 0, 1)
        grid.addWidget(self.tile_disp, 1, 0)
        grid.addWidget(self.tile_sys, 1, 1)
        main.addLayout(grid)

        # --- COLLAPSIBLE LOG DRAWER + FOOTER ---
        foot = QHBoxLayout()
        self.btn_log = QPushButton("▸  Live Log")
        self.btn_log.setObjectName("ghostBtn")
        self.btn_log.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_log.clicked.connect(self._toggle_log)

        self.btn_tray = QPushButton("Hide to Tray")
        self.btn_tray.setObjectName("ghostBtn")
        self.btn_tray.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tray.clicked.connect(self._hide_to_tray)

        foot.addWidget(self.btn_log)
        foot.addStretch()
        foot.addWidget(self.btn_tray)
        main.addLayout(foot)

        self.log_box = QPlainTextEdit()
        self.log_box.setObjectName("logBox")
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(200)
        self.log_box.setFixedHeight(96)
        self.log_box.setVisible(False)
        main.addWidget(self.log_box)

        self.adjustSize()

    def _build_tray(self):
        self.icon_offline = make_status_icon("#64748B")
        self.icon_wait = make_status_icon("#F59E0B")
        self.icon_live = make_status_icon("#10B981")
        self.icon_err = make_status_icon("#EF4444")

        self.tray = QSystemTrayIcon(self.icon_offline, self)
        self.tray.setToolTip("TV Casty — Offline")

        menu = QMenu()
        self.act_show = QAction("Open TV Casty", self)
        self.act_show.triggered.connect(self._show_window)
        self.act_toggle = QAction("Connect to TV", self)
        self.act_toggle.triggered.connect(self._on_power_clicked)
        self.act_extend = QAction("Mode: Extend (2nd Monitor)", self)
        self.act_extend.triggered.connect(lambda: self._select_mode("extend"))
        self.act_mirror = QAction("Mode: Mirror Direct", self)
        self.act_mirror.triggered.connect(lambda: self._select_mode("mirror"))
        self.act_quit = QAction("Quit TV Casty", self)
        self.act_quit.triggered.connect(self._quit_app)

        menu.addAction(self.act_show)
        menu.addSeparator()
        menu.addAction(self.act_toggle)
        menu.addAction(self.act_extend)
        menu.addAction(self.act_mirror)
        menu.addSeparator()
        menu.addAction(self.act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _style_badge(self, bg: str, fg: str, border: str):
        self.badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border: 1px solid {border}; "
            f"border-radius: 12px; padding: 4px 11px; font-size: 11px; font-weight: 700;"
        )

    def _sync_controls_from_config(self):
        cfg = self.service.config
        self.tv_combo.clear()
        self.tv_combo.addItem(f"{cfg['tv_name']}   •   {cfg['tv_mac']}", (cfg["tv_mac"], cfg["tv_name"]))

        is_ext = cfg["display_mode"] == "extend"
        self.btn_extend.setChecked(is_ext)
        self.btn_mirror.setChecked(not is_ext)
        self.side_row_widget.setVisible(is_ext)

        is_right = cfg["extend_side"] != "left"
        self.btn_right.setChecked(is_right)
        self.btn_left.setChecked(not is_right)

        for k, b in self.preset_btns.items():
            b.setChecked(k == cfg["preset"])

        self.btn_audio.setChecked(bool(cfg["audio_enabled"]))
        self._update_audio_button_label(bool(cfg["audio_enabled"]))

    def _update_audio_button_label(self, enabled: bool):
        if enabled:
            self.btn_audio.setText("♪  TV Audio: ON  (Routing PC audio to Samsung TV)")
        else:
            self.btn_audio.setText("×  TV Audio: MUTED  (Keep sound on laptop)")

    # --- UI Action Handlers ---

    def _on_scan_clicked(self):
        self.btn_scan.setEnabled(False)
        self.btn_scan.setText("Scanning...")
        self.service.scan_tvs()

    def _on_peers_discovered(self, peers: list):
        self.btn_scan.setEnabled(True)
        self.btn_scan.setText("↻ Scan")
        if not peers:
            return
        self._known_peers = peers
        current_mac = self.service.config["tv_mac"]
        self.tv_combo.clear()
        sel_idx = 0
        for idx, p in enumerate(peers):
            sig = f" ({p['strength']}%)" if p.get("strength") else ""
            tag = " [Miracast]" if p.get("is_miracast") else ""
            label = f"{p['name'] or 'Wi-Fi Display'}{sig}   •   {p['mac']}{tag}"
            self.tv_combo.addItem(label, (p["mac"], p["name"]))
            if p["mac"].upper() == current_mac.upper():
                sel_idx = idx
        self.tv_combo.setCurrentIndex(sel_idx)

    def _on_power_clicked(self):
        st = self.service.state
        if st in ("OFFLINE", "ERROR"):
            data = self.tv_combo.currentData()
            mac, name = data if data else (self.service.config["tv_mac"], self.service.config["tv_name"])
            self.service.connect(tv_mac=mac, tv_name=name)
        else:
            self.service.disconnect()

    def _select_mode(self, mode: str):
        is_ext = mode == "extend"
        self.btn_extend.setChecked(is_ext)
        self.btn_mirror.setChecked(not is_ext)
        self.side_row_widget.setVisible(is_ext)
        self.service.set_display_mode(mode)
        self.adjustSize()

    def _select_side(self, side: str):
        self.btn_right.setChecked(side == "right")
        self.btn_left.setChecked(side == "left")
        self.service.set_display_mode("extend", side=side)

    def _select_preset(self, key: str):
        for k, b in self.preset_btns.items():
            b.setChecked(k == key)
        self.service.set_preset(key)

    def _on_audio_toggled(self, checked: bool):
        self._update_audio_button_label(checked)
        self.service.set_audio_enabled(checked)

    def _toggle_log(self):
        vis = not self.log_box.isVisible()
        self.log_box.setVisible(vis)
        self.btn_log.setText("▾  Hide Log" if vis else "▸  Live Log")
        self.adjustSize()

    def _append_log(self, line: str):
        self.log_box.appendPlainText(line)

    def _on_state_changed(self, state: str, detail: str):
        self._refresh_truth()

    def _refresh_truth(self):
        snap = self.service.get_truth_snapshot()
        st = snap["state"]
        flowing = snap["packets_flowing"]
        self._pulse_on = not self._pulse_on

        # Format uptime MM:SS
        up = snap["uptime_sec"]
        up_str = f"{up // 60:02d}:{up % 60:02d}"

        # 1. Header Truth Badge + Primary Power Button + Tray Icon
        if st == "LIVE" and flowing:
            dot = "●" if self._pulse_on else "◉"
            self.badge.setText(f"{dot}  LIVE  {up_str}")
            self._style_badge("#064E3B", "#34D399", "#10B981")
            self.btn_power.setObjectName("powerBtnOn")
            self.btn_power.setText("■   Disconnect TV")
            self.tray.setIcon(self.icon_live)
            self.tray.setToolTip(f"TV Casty — LIVE ({snap['tx_mbps']:.2f} Mbps • {snap['display_truth']})")
            self.act_toggle.setText("Disconnect TV")
        elif st == "LIVE" and not flowing:
            self.badge.setText("●  STARTING STREAM")
            self._style_badge("#164E63", "#22D3EE", "#06B6D4")
            self.btn_power.setObjectName("powerBtnOn")
            self.btn_power.setText("■   Disconnect TV")
            self.tray.setIcon(self.icon_wait)
            self.act_toggle.setText("Disconnect TV")
        elif st == "STALLED":
            self.badge.setText("▲  STALLED")
            self._style_badge("#7C2D12", "#FDBA74", "#F97316")
            self.btn_power.setObjectName("powerBtnOn")
            self.btn_power.setText("■   Disconnect TV")
            self.tray.setIcon(self.icon_err)
            self.tray.setToolTip("TV Casty — Stream Stalled (0 packets)")
            self.act_toggle.setText("Disconnect TV")
        elif st in ("SCANNING", "WAITING_ALLOW", "HANDSHAKING"):
            lbl_map = {
                "SCANNING": "◌  SCANNING",
                "WAITING_ALLOW": "◉  PRESS ALLOW ON TV",
                "HANDSHAKING": "◌  HANDSHAKING",
            }
            self.badge.setText(lbl_map[st])
            self._style_badge("#451A03", "#FBBF24", "#D97706")
            self.btn_power.setObjectName("powerBtnWait")
            self.btn_power.setText("✕   Cancel Connection")
            self.tray.setIcon(self.icon_wait)
            self.tray.setToolTip(f"TV Casty — {snap['detail']}")
            self.act_toggle.setText("Cancel Connection")
        elif st == "ERROR":
            self.badge.setText("✕  ERROR")
            self._style_badge("#450A0A", "#FCA5A5", "#DC2626")
            self.btn_power.setObjectName("powerBtnOff")
            self.btn_power.setText(f"⏻   Retry Cast to {snap['tv_name']}")
            self.tray.setIcon(self.icon_err)
            self.tray.setToolTip(f"TV Casty — Error: {snap['detail']}")
            self.act_toggle.setText("Retry Cast")
        else:
            self.badge.setText("●  OFFLINE")
            self._style_badge("#1E293B", "#94A3B8", "#334155")
            self.btn_power.setObjectName("powerBtnOff")
            self.btn_power.setText(f"⏻   Cast to {snap['tv_name']}")
            self.tray.setIcon(self.icon_offline)
            self.tray.setToolTip("TV Casty — Offline")
            self.act_toggle.setText(f"Cast to {snap['tv_name']}")

        # Re-polish power button stylesheet on objectName change
        self.btn_power.style().unpolish(self.btn_power)
        self.btn_power.style().polish(self.btn_power)

        self.lbl_truth.setText(snap["detail"] or "Ready")

        # 2. Telemetry Tiles (100% Ground-Truth Live Values)
        self.tile_stream.set_data(
            snap["stream_res"],
            snap["encoder"],
            "#34D399" if (st == "LIVE" and flowing) else None,
        )

        if flowing:
            self.tile_flow.set_data(
                f"{snap['tx_mbps']:.2f} Mbps",
                f"{snap['tx_pps']:.0f} pkt/s  •  RTP Verified",
                "#34D399",
            )
        elif st == "STALLED":
            self.tile_flow.set_data("0.00 Mbps", "Stalled — no RTP flow", "#FB923C")
        else:
            self.tile_flow.set_data("0.00 Mbps", "Idle — 0 packets/s", "#64748B")

        disp_txt = snap["display_truth"]
        if disp_txt.startswith("Extend"):
            self.tile_disp.set_data("Extended 2nd", disp_txt.replace("Extend ", ""), "#38BDF8")
        else:
            self.tile_disp.set_data("Single / Mirror", disp_txt.replace("Mirror ", ""), "#E2E8F0")

        link_str = f"{snap['local_ip']}" if snap["local_ip"] else "Not linked"
        if snap["local_ip"] and snap["signal_pct"]:
            link_str = f"{snap['local_ip']} ({snap['signal_pct']}%)"
        self.tile_sys.set_data(
            link_str,
            f"CPU {snap['cpu_pct']:.1f}%  •  RAM {snap['ram_mb']:.0f} MB",
        )

    # --- Tray & Window Lifecycle ---

    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible():
                self.hide()
            else:
                self._show_window()

    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _hide_to_tray(self):
        self.hide()
        self.tray.showMessage(
            "TV Casty",
            "Running quietly in the system tray. Click the tray icon to reopen.",
            QSystemTrayIcon.MessageIcon.Information,
            2500,
        )

    def _quit_app(self):
        self._quitting = True
        self.timer.stop()
        self.service.shutdown()
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if not self._quitting and self.service.state in ("LIVE", "STALLED", "WAITING_ALLOW", "HANDSHAKING"):
            event.ignore()
            self._hide_to_tray()
            return
        self._quitting = True
        self.timer.stop()
        self.service.shutdown()
        self.tray.hide()
        event.accept()


def main():
    os.environ.setdefault("DISPLAY", ":0")
    app = QApplication(sys.argv)
    app.setApplicationName("TV Casty")
    app.setQuitOnLastWindowClosed(False)

    win = TVCastyWindow()

    # Allow clean Ctrl+C exit if launched from terminal
    signal.signal(signal.SIGINT, lambda *_: win._quit_app())
    sig_timer = QTimer()
    sig_timer.start(250)
    sig_timer.timeout.connect(lambda: None)

    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
