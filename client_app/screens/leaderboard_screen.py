"""Top 10 Liderlik Tablosu Ekranı (Ekran Görüntüsü Sağ Orta)."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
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

from leaderboard_store import load_top10


class LeaderboardScreen(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 22, 36, 20)
        root.setSpacing(14)

        title = QLabel("🏆  Top 10 Liderlik Tablosu")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 22px; font-weight: 900; color: #fbbf24; background: transparent;")
        root.addWidget(title)

        card = QFrame()
        card.setObjectName("NeonCardPurple")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(10)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["#", "Oyuncu", "Puan"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setAlternatingRowColors(True)
        cl.addWidget(self.table)
        root.addWidget(card, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        refresh_btn = QPushButton("🔄  Yenile")
        refresh_btn.setObjectName("MenuBtn")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh_from_disk)

        back_btn = QPushButton("🏠  Geri Dön")
        back_btn.setObjectName("PrimaryBtn")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.clicked.connect(self.back_requested.emit)

        btn_row.addStretch(1)
        btn_row.addWidget(refresh_btn)
        btn_row.addWidget(back_btn)
        btn_row.addStretch(1)
        root.addLayout(btn_row)

        self.refresh_from_disk()

    def refresh_from_disk(self) -> None:
        self.set_entries(load_top10())

    def set_entries(self, entries: list[dict], highlight_user: str = "") -> None:
        self.table.setRowCount(len(entries))
        medals = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}
        for r, row in enumerate(entries):
            rank = int(row.get("rank", r + 1))
            uname = str(row.get("username", "-"))
            score = int(row.get("score", 0))

            if rank == 1:
                color = QColor("#fbbf24")
            elif rank == 2:
                color = QColor("#e2e8f0")
            elif rank == 3:
                color = QColor("#fb923c")
            elif highlight_user and uname == highlight_user:
                color = QColor("#38bdf8")
            else:
                color = QColor("#cbd5e1")

            bold = QFont("Segoe UI", 11, QFont.Weight.Bold if rank <= 3 else QFont.Weight.DemiBold)
            for c, text in enumerate([medals.get(rank, str(rank)), uname, f"{score:,}".replace(",", ".")]):
                it = QTableWidgetItem(text)
                it.setForeground(color)
                it.setFont(bold)
                if c != 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, it)
