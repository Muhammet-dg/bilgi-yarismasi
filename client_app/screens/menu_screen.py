"""Ana Menü ve Sunucuya Bağlanma Ekranı (Ekran Görüntüsü Sol Üst)."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from client_app.widgets import ToastBanner


class MenuScreen(QWidget):
    connect_requested = pyqtSignal(str, int, str)
    open_leaderboard = pyqtSignal()
    open_settings = pyqtSignal()
    launch_server = pyqtSignal()
    exit_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 20, 32, 16)
        root.setSpacing(10)

        root.addStretch(1)

        # Logo & Kupa Başlığı
        trophy = QLabel("🏆")
        trophy.setAlignment(Qt.AlignmentFlag.AlignCenter)
        trophy.setStyleSheet("font-size: 52px; background: transparent;")
        root.addWidget(trophy)

        title = QLabel("BİLGİ YARIŞMASI")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 32px; font-weight: 900; color: #fbbf24; letter-spacing: 3px; background: transparent;"
        )
        root.addWidget(title)

        subtitle = QLabel("Yapay Zeka Destekli Çok Oyunculu Yarışma")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size: 12px; color: #94a3b8; background: transparent; margin-bottom: 6px;")
        root.addWidget(subtitle)

        # Bağlantı Kartı
        card = QFrame()
        card.setObjectName("NeonCard")
        card.setMaximumWidth(460)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(22, 18, 22, 18)
        card_lay.setSpacing(10)

        row_addr = QHBoxLayout()
        row_addr.setSpacing(10)

        ip_box = QVBoxLayout()
        ip_lbl = QLabel("Sunucu IP")
        ip_lbl.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: 700; background: transparent;")
        self.ip_edit = QLineEdit("127.0.0.1")
        ip_box.addWidget(ip_lbl)
        ip_box.addWidget(self.ip_edit)
        row_addr.addLayout(ip_box, 3)

        port_box = QVBoxLayout()
        port_lbl = QLabel("Port")
        port_lbl.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: 700; background: transparent;")
        self.port_edit = QLineEdit("5000")
        port_box.addWidget(port_lbl)
        port_box.addWidget(self.port_edit)
        row_addr.addLayout(port_box, 1)
        card_lay.addLayout(row_addr)

        user_lbl = QLabel("Kullanıcı Adı")
        user_lbl.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: 700; background: transparent;")
        self.user_edit = QLineEdit()
        self.user_edit.setPlaceholderText("Yarışmacı adınızı girin...")
        self.user_edit.returnPressed.connect(self._on_start_clicked)
        card_lay.addWidget(user_lbl)
        card_lay.addWidget(self.user_edit)

        self.start_btn = QPushButton("▶   Yarışmaya Başla")
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self._on_start_clicked)
        card_lay.addWidget(self.start_btn)

        # Menü Butonları (SS ile birebir)
        btn_row1 = QHBoxLayout()
        btn_row1.setSpacing(10)
        self.lb_btn = QPushButton("🏆  Top 10 Liderlik")
        self.lb_btn.setObjectName("MenuBtn")
        self.lb_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lb_btn.clicked.connect(self.open_leaderboard.emit)
        btn_row1.addWidget(self.lb_btn)

        self.srv_btn = QPushButton("⚙  Sunucu Paneli")
        self.srv_btn.setObjectName("MenuBtn")
        self.srv_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.srv_btn.clicked.connect(self.launch_server.emit)
        btn_row1.addWidget(self.srv_btn)
        card_lay.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(10)
        self.settings_btn = QPushButton("⚙  Ayarlar")
        self.settings_btn.setObjectName("MenuBtn")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.clicked.connect(self.open_settings.emit)
        btn_row2.addWidget(self.settings_btn)

        self.exit_btn = QPushButton("🚪  Çıkış Yap")
        self.exit_btn.setObjectName("MenuBtn")
        self.exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.exit_btn.clicked.connect(self.exit_requested.emit)
        btn_row2.addWidget(self.exit_btn)
        card_lay.addLayout(btn_row2)

        self.toast = ToastBanner()
        card_lay.addWidget(self.toast)

        center_row = QHBoxLayout()
        center_row.addStretch(1)
        center_row.addWidget(card)
        center_row.addStretch(1)
        root.addLayout(center_row)

        root.addStretch(1)

        # Alt Bilgi (SS'deki gibi Sürüm 2.0.0 ve "Bilginle Fark Yarat!")
        footer = QHBoxLayout()
        ver = QLabel("Sürüm 2.0.0  •  PyQt6")
        ver.setStyleSheet("color: #64748b; font-size: 11px; background: transparent;")
        slogan = QLabel("Bilginle Fark Yarat!")
        slogan.setStyleSheet("color: #38bdf8; font-size: 12px; font-style: italic; font-weight: 700; background: transparent;")
        footer.addWidget(ver)
        footer.addStretch(1)
        footer.addWidget(slogan)
        root.addLayout(footer)

    def _on_start_clicked(self) -> None:
        ip = self.ip_edit.text().strip()
        port_txt = self.port_edit.text().strip()
        uname = self.user_edit.text().strip()
        if not ip:
            self.toast.show_message("Lütfen sunucu IP adresini girin.", "error")
            return
        try:
            port = int(port_txt)
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            self.toast.show_message("Lütfen 1-65535 arasında geçerli bir port girin.", "error")
            return
        if not uname:
            self.toast.show_message("Lütfen bir kullanıcı adı girin.", "error")
            return

        self.start_btn.setEnabled(False)
        self.toast.show_message("Sunucuya bağlanılıyor... Lütfen bekleyin.", "info")
        self.connect_requested.emit(ip, port, uname)

    def reset_state(self, error_msg: str = "") -> None:
        self.start_btn.setEnabled(True)
        if error_msg:
            self.toast.show_message(error_msg, "error")
        else:
            self.toast.setVisible(False)
