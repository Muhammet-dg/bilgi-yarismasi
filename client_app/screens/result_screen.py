"""Yarışma Sonucu Ekranı (Ekran Görüntüsü Sağ Üst)."""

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


class ResultScreen(QWidget):
    go_home = pyqtSignal()
    open_leaderboard = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 16, 28, 16)
        root.setSpacing(10)

        trophy = QLabel("🏆")
        trophy.setAlignment(Qt.AlignmentFlag.AlignCenter)
        trophy.setStyleSheet("font-size: 46px; background: transparent;")
        root.addWidget(trophy)

        ribbon = QLabel("Yarışma Sonucu")
        ribbon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ribbon.setFixedWidth(280)
        ribbon.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5b21b6, stop:0.5 #7c3aed, stop:1 #5b21b6);"
            "border: 1.5px solid #c084fc; border-radius: 16px;"
            "color: #ffffff; font-size: 16px; font-weight: 800; padding: 7px 20px;"
        )
        r_row = QHBoxLayout()
        r_row.addStretch(1)
        r_row.addWidget(ribbon)
        r_row.addStretch(1)
        root.addLayout(r_row)

        self.reason_lbl = QLabel("Tüm sorular tamamlandı!")
        self.reason_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reason_lbl.setStyleSheet("color: #94a3b8; font-size: 12px; background: transparent;")
        root.addWidget(self.reason_lbl)

        self.total_score_lbl = QLabel("Toplam Puanın\n0")
        self.total_score_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.total_score_lbl.setStyleSheet("color: #fbbf24; font-size: 26px; font-weight: 900; background: transparent;")
        root.addWidget(self.total_score_lbl)

        # 3'lü İstatistik Kartları (Doğru | Yanlış | Sıralama)
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self.correct_val = self._make_stat_card(stats_row, "✔  Doğru", "#22c55e")
        self.wrong_val = self._make_stat_card(stats_row, "✖  Yanlış", "#ef4444")
        self.rank_val = self._make_stat_card(stats_row, "🏅  Sıralama", "#38bdf8")
        root.addLayout(stats_row)

        # Nihai Sıralama Tablosu
        card = QFrame()
        card.setObjectName("NeonCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 12, 16, 12)
        cl.setSpacing(6)
        hdr = QLabel("Nihai Sıralama")
        hdr.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; background: transparent;")
        cl.addWidget(hdr)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["#", "Oyuncu", "Puan", "Durum"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setAlternatingRowColors(True)
        cl.addWidget(self.table)
        root.addWidget(card, 1)

        # Alt Butonlar
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        home_btn = QPushButton("🏠  Ana Menü")
        home_btn.setObjectName("PrimaryBtn")
        home_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        home_btn.clicked.connect(self.go_home.emit)

        top10_btn = QPushButton("🏆  Top 10 Tablosu")
        top10_btn.setObjectName("MenuBtn")
        top10_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        top10_btn.clicked.connect(self.open_leaderboard.emit)

        btn_row.addStretch(1)
        btn_row.addWidget(home_btn)
        btn_row.addWidget(top10_btn)
        btn_row.addStretch(1)
        root.addLayout(btn_row)

    def _make_stat_card(self, parent_layout: QHBoxLayout, title: str, color: str) -> QLabel:
        card = QFrame()
        card.setObjectName("NeonCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(4)
        t = QLabel(title)
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 700; background: transparent;")
        v = QLabel("0")
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setStyleSheet(f"color: {color}; font-size: 22px; font-weight: 900; background: transparent;")
        lay.addWidget(t)
        lay.addWidget(v)
        parent_layout.addWidget(card, 1)
        return v

    def show_results(
        self,
        reason: str,
        my_score: int,
        correct_cnt: int,
        wrong_cnt: int,
        leaderboard: list[dict],
        my_username: str,
    ) -> None:
        self.reason_lbl.setText(reason)
        my_rank = "-"
        for row in leaderboard:
            if row.get("username") == my_username:
                my_rank = f"#{row.get('rank', '-')}"
                my_score = row.get("score", my_score)
                break

        self.total_score_lbl.setText(f"Toplam Puanın: {my_score}")
        self.correct_val.setText(str(correct_cnt))
        self.wrong_val.setText(str(wrong_cnt))
        self.rank_val.setText(my_rank)

        self.table.setRowCount(len(leaderboard))
        for r, row in enumerate(leaderboard):
            rank_val = row.get("rank", r + 1)
            uname = row.get("username", "")
            status = row.get("status", "")
            rank_disp = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(rank_val, str(rank_val))
            disp_name = f"{uname} (Siz)" if uname == my_username else uname
            fg = QColor("#f87171") if status == "Ayrıldı" else (QColor("#fbbf24") if uname == my_username else QColor("#f8fafc"))
            for c, txt in enumerate([rank_disp, disp_name, str(row.get("score", 0)), status]):
                it = QTableWidgetItem(txt)
                it.setForeground(fg)
                if c != 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, it)
