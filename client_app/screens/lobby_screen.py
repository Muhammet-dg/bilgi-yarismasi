"""Lobi Ekranı (Ekran Görüntüsü Sol Orta)."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from client_app.widgets import ToastBanner


class LobbyScreen(QWidget):
    disconnect_requested = pyqtSignal()
    open_leaderboard = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 14)
        root.setSpacing(12)

        # Başlık
        header = QHBoxLayout()
        self.title_lbl = QLabel("🏆  Bilgi Yarışması - Lobi")
        self.title_lbl.setStyleSheet("font-size: 18px; font-weight: 800; color: #f8fafc; background: transparent;")
        header.addWidget(self.title_lbl)
        header.addStretch(1)
        lb_btn = QPushButton("🏆  Top 10")
        lb_btn.setObjectName("MenuBtn")
        lb_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        lb_btn.clicked.connect(self.open_leaderboard.emit)
        header.addWidget(lb_btn)
        root.addLayout(header)

        self.toast = ToastBanner()
        root.addWidget(self.toast)

        # Ana 2 Sütun
        body = QHBoxLayout()
        body.setSpacing(14)

        # Sol Kart: Oda Bilgileri
        left = QFrame()
        left.setObjectName("NeonCard")
        left.setFixedWidth(290)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(18, 18, 18, 18)
        ll.setSpacing(10)

        sec1 = QLabel("Oda Bilgileri")
        sec1.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; background: transparent;")
        ll.addWidget(sec1)

        self.room_lbl = QLabel("Oda Adı:  Genel Oda")
        self.user_lbl = QLabel("Oyuncu:  -")
        self.addr_lbl = QLabel("Sunucu:  -")
        self.count_lbl = QLabel("Oyuncu Sayısı:  0 / 16")
        for lbl in (self.room_lbl, self.user_lbl, self.addr_lbl, self.count_lbl):
            lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; background: transparent;")
            ll.addWidget(lbl)

        status_hdr = QLabel("Bağlantı Durumu")
        status_hdr.setStyleSheet("color: #38bdf8; font-size: 13px; font-weight: 700; margin-top: 10px; background: transparent;")
        ll.addWidget(status_hdr)

        self.conn_dot = QLabel("●  Sunucu Aktif")
        self.conn_dot.setStyleSheet("color: #22c55e; font-size: 13px; font-weight: 700; background: transparent;")
        ll.addWidget(self.conn_dot)

        hint = QLabel("Sunucu yarışmayı başlattığında yapay zeka soruları otomatik açılacaktır.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #94a3b8; font-size: 11px; background: transparent;")
        ll.addWidget(hint)

        ll.addStretch(1)

        disc_btn = QPushButton("✖  Odadan Ayrıl")
        disc_btn.setObjectName("DangerBtn")
        disc_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        disc_btn.clicked.connect(self.disconnect_requested.emit)
        ll.addWidget(disc_btn)
        body.addWidget(left)

        # Sağ Kart: Oyuncular Listesi
        right = QFrame()
        right.setObjectName("NeonCard")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(18, 16, 18, 16)
        rl.setSpacing(10)

        sec2 = QLabel("Oyuncular")
        sec2.setStyleSheet("color: #fbbf24; font-size: 14px; font-weight: 800; background: transparent;")
        rl.addWidget(sec2)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Oyuncu", "Durum"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setAlternatingRowColors(True)
        rl.addWidget(self.table)
        body.addWidget(right, 1)

        root.addLayout(body, 1)

        # Alt Durum Çubuğu
        footer = QFrame()
        footer.setObjectName("FooterBar")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(14, 7, 14, 7)
        self.footer_left = QLabel("● Sunucu: -")
        self.footer_left.setStyleSheet("color: #22c55e; font-size: 12px; font-weight: 700; background: transparent;")
        self.footer_right = QLabel("Bağlantılar: 0")
        self.footer_right.setStyleSheet("color: #94a3b8; font-size: 12px; background: transparent;")
        fl.addWidget(self.footer_left)
        fl.addStretch(1)
        fl.addWidget(self.footer_right)
        root.addWidget(footer)

    def set_room_info(self, username: str, server_addr: str) -> None:
        self.title_lbl.setText(f"🏆  Bilgi Yarışması - Lobi ({username})")
        self.user_lbl.setText(f"Oyuncu:  {username}")
        self.addr_lbl.setText(f"Sunucu:  {server_addr}")
        self.footer_left.setText(f"● Sunucu: {server_addr}")
        self.toast.show_message("Başarılı! Odaya başarıyla katıldınız.", "success")

    def update_players(self, players: list[dict], my_username: str) -> None:
        self.table.setRowCount(max(len(players), 6))
        for idx in range(max(len(players), 6)):
            if idx < len(players):
                p = players[idx]
                uname = p.get("username", "")
                status = p.get("status", "Aktif")
                prefix = "👑 " if idx == 0 else "● "
                disp = f"{prefix}{uname} (Siz)" if uname == my_username else f"{prefix}{uname}"
                it_name = QTableWidgetItem(disp)
                it_name.setForeground(QColor("#fbbf24" if uname == my_username else "#f8fafc"))
                it_st = QTableWidgetItem(status)
                it_st.setForeground(QColor("#22c55e"))
                it_st.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            else:
                it_name = QTableWidgetItem("○  Boş Slot")
                it_name.setForeground(QColor("#475569"))
                it_st = QTableWidgetItem("-")
                it_st.setForeground(QColor("#475569"))
                it_st.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(idx, 0, it_name)
            self.table.setItem(idx, 1, it_st)

        self.count_lbl.setText(f"Oyuncu Sayısı:  {len(players)} / 16")
        self.footer_right.setText(f"Bağlantılar: {len(players)}")
