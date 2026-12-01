"""Yarışma Ekranı (Ekran Görüntüsü Üst Orta + Canlı Liderlik Tablosu)."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from client_app.widgets import HexOptionButton, HexQuestionBox, NeonTimerWidget


class QuizScreen(QWidget):
    answer_selected = pyqtSignal(str)
    joker_fifty_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._remaining = 20
        self._total = 20
        self._joker_used = False

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 12, 20, 12)
        root.setSpacing(10)

        # Üst Bar: Sol (50:50 Joker + Soru Sayacı) | Orta (Dairesel Sayaç) | Sağ (Altın Puan)
        top = QHBoxLayout()
        left_box = QHBoxLayout()
        left_box.setSpacing(8)

        self.joker_btn = QPushButton("50:50")
        self.joker_btn.setObjectName("JokerBtn")
        self.joker_btn.setToolTip("Yarı Yarıya Joker Hakkı (2 yanlış şıkkı eler)")
        self.joker_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.joker_btn.clicked.connect(self._on_joker_clicked)
        left_box.addWidget(self.joker_btn)

        info_col = QVBoxLayout()
        self.progress_lbl = QLabel("SORU 1 / 10")
        self.progress_lbl.setStyleSheet(
            "background: #111c48; border: 1.5px solid #2563eb; border-radius: 10px;"
            "color: #38bdf8; font-weight: 800; font-size: 12px; padding: 4px 12px;"
        )
        self.player_lbl = QLabel("Oyuncu: -")
        self.player_lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 600; background: transparent;")
        info_col.addWidget(self.progress_lbl)
        info_col.addWidget(self.player_lbl)
        left_box.addLayout(info_col)
        top.addLayout(left_box, 1)

        self.timer_widget = NeonTimerWidget()
        top.addWidget(self.timer_widget, 0, Qt.AlignmentFlag.AlignCenter)

        right_wrap = QHBoxLayout()
        right_wrap.addStretch(1)
        self.score_pill = QLabel("🏆   0")
        self.score_pill.setStyleSheet(
            "background: #111c48; border: 2px solid #fbbf24; border-radius: 14px;"
            "color: #fbbf24; font-weight: 900; font-size: 16px; padding: 8px 18px;"
        )
        right_wrap.addWidget(self.score_pill)
        top.addLayout(right_wrap, 1)
        root.addLayout(top)

        # Altıgen Neon Soru Kutusu
        self.question_box = HexQuestionBox()
        root.addWidget(self.question_box)

        # 2x2 Altıgen Şık Butonları
        grid = QGridLayout()
        grid.setSpacing(10)
        self.options: dict[str, HexOptionButton] = {}
        for opt, (r, c) in {"A": (0, 0), "B": (0, 1), "C": (1, 0), "D": (1, 1)}.items():
            btn = HexOptionButton(opt)
            btn.clicked_option.connect(self.answer_selected.emit)
            grid.addWidget(btn, r, c)
            self.options[opt] = btn
        root.addLayout(grid)

        # Geri Bildirim Bandı
        self.feedback_lbl = QLabel("")
        self.feedback_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_lbl.setWordWrap(True)
        self.feedback_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #38bdf8; background: transparent;")
        root.addWidget(self.feedback_lbl)

        # Canlı Liderlik Tablosu Kartı (Her zaman net görünür!)
        lb_card = QFrame()
        lb_card.setObjectName("NeonCard")
        lb_lay = QVBoxLayout(lb_card)
        lb_lay.setContentsMargins(14, 10, 14, 10)
        lb_lay.setSpacing(6)

        lb_hdr = QLabel("🏆  Canlı Liderlik Tablosu")
        lb_hdr.setStyleSheet("color: #fbbf24; font-size: 13px; font-weight: 800; background: transparent;")
        lb_lay.addWidget(lb_hdr)

        self.lb_table = QTableWidget(0, 4)
        self.lb_table.setHorizontalHeaderLabels(["#", "Oyuncu", "Puan", "Durum"])
        self.lb_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.lb_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.lb_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.lb_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.lb_table.verticalHeader().setVisible(False)
        self.lb_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.lb_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.lb_table.setAlternatingRowColors(True)
        self.lb_table.setMinimumHeight(130)
        lb_lay.addWidget(self.lb_table)
        root.addWidget(lb_card, 1)

    def reset_for_new_game(self, username: str) -> None:
        self._joker_used = False
        self.joker_btn.setEnabled(True)
        self.player_lbl.setText(f"Oyuncu: {username}")
        self.score_pill.setText("🏆   0")
        self.lb_table.setRowCount(0)

    def _on_joker_clicked(self) -> None:
        if not self._joker_used:
            self._joker_used = True
            self.joker_btn.setEnabled(False)
            self.joker_fifty_requested.emit()

    def show_question(self, idx: int, total: int, question: str, options: dict, duration: int) -> None:
        self.progress_lbl.setText(f"SORU {idx} / {total}")
        self.question_box.set_text(question)
        self.feedback_lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #94a3b8; background: transparent;")
        self.feedback_lbl.setText("Cevabınızı seçin (yalnızca ilk seçiminiz kabul edilir).")
        for opt in ("A", "B", "C", "D"):
            self.options[opt].set_option(options.get(opt, ""), enabled=True, mode="default")
        self._total = max(1, duration)
        self._remaining = duration
        self.timer_widget.set_time(self._remaining, self._total)
        self._timer.start()

    def apply_eliminated(self, eliminated: list[str]) -> None:
        for opt in eliminated:
            if opt in self.options:
                self.options[opt].set_mode("eliminated", enabled=False)
        self.feedback_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #fbbf24; background: transparent;")
        self.feedback_lbl.setText("✨ 50:50 Jokeri kullanıldı! 2 yanlış şık elendi.")

    def mark_selected(self, chosen: str) -> None:
        for opt, btn in self.options.items():
            if btn._mode == "eliminated":
                continue
            btn.set_mode("selected" if opt == chosen else "default", enabled=False)
        self.feedback_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #38bdf8; background: transparent;")
        self.feedback_lbl.setText(f"✔ Cevabınız ({chosen}) gönderildi. Diğer oyuncular bekleniyor...")

    def show_round_result(
        self,
        correct_opt: str,
        correct_text: str,
        your_opt: str | None,
        is_correct: bool,
        points: int,
        total_score: int,
        reason: str,
        leaderboard: list[dict],
        my_username: str,
    ) -> None:
        self._timer.stop()
        self.timer_widget.set_time(0, self._total, override="BİTTİ")
        self.score_pill.setText(f"🏆   {total_score}")

        for opt, btn in self.options.items():
            if opt == correct_opt:
                btn.set_mode("correct", enabled=False)
            elif opt == your_opt and not is_correct:
                btn.set_mode("wrong", enabled=False)
            elif btn._mode != "eliminated":
                btn.set_mode("default", enabled=False)

        if your_opt is None:
            fb = f"{reason}  •  Cevap vermediniz  •  Doğru cevap: {correct_opt}) {correct_text}"
            col = "#f87171"
        elif is_correct:
            fb = f"🎉 {reason}  •  Doğru cevap! (+{points} puan)"
            col = "#4ade80"
        else:
            fb = f"✖ {reason}  •  Yanlış ({your_opt})  •  Doğru cevap: {correct_opt}) {correct_text}"
            col = "#f87171"
        self.feedback_lbl.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {col}; background: transparent;")
        self.feedback_lbl.setText(fb)
        self.update_leaderboard(leaderboard, my_username)

    def update_leaderboard(self, leaderboard: list[dict], my_username: str) -> None:
        self.lb_table.setRowCount(len(leaderboard))
        for r, row in enumerate(leaderboard):
            rank_val = row.get("rank", r + 1)
            uname = row.get("username", "")
            score = row.get("score", 0)
            status = row.get("status", "Aktif")
            rank_disp = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(rank_val, str(rank_val))
            disp_name = f"{uname} (Siz)" if uname == my_username else uname

            fg = QColor("#f87171") if status == "Ayrıldı" else (QColor("#fbbf24") if uname == my_username else QColor("#f8fafc"))
            items = [
                QTableWidgetItem(rank_disp),
                QTableWidgetItem(disp_name),
                QTableWidgetItem(str(score)),
                QTableWidgetItem(status),
            ]
            for c, it in enumerate(items):
                it.setForeground(fg)
                if c != 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.lb_table.setItem(r, c, it)

    def stop_timer(self) -> None:
        self._timer.stop()

    def _on_tick(self) -> None:
        if self._remaining > 0:
            self._remaining -= 1
            self.timer_widget.set_time(self._remaining, self._total)
        else:
            self._timer.stop()
            for btn in self.options.values():
                if btn.is_clickable():
                    btn.set_mode("default", enabled=False)
