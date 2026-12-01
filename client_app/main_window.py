"""Ana İstemci Penceresi — Ekranlar ve Ağ Protokolü Arasındaki Orkestratör."""

from __future__ import annotations

import os
import subprocess
import sys

from PyQt6.QtWidgets import QMainWindow, QMessageBox, QStackedWidget

from client_app.network import QuizNetworkClient
from client_app.screens.leaderboard_screen import LeaderboardScreen
from client_app.screens.lobby_screen import LobbyScreen
from client_app.screens.menu_screen import MenuScreen
from client_app.screens.quiz_screen import QuizScreen
from client_app.screens.result_screen import ResultScreen
from client_app.screens.settings_dialog import SettingsDialog


class QuizClientWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bilgi Yarışması")
        self.resize(900, 680)
        self.setMinimumSize(780, 600)

        self.net = QuizNetworkClient(self)
        self.net.message_received.connect(self._on_server_message)
        self.net.connect_failed.connect(self._on_connect_failed)
        self.net.connection_lost.connect(self._on_connection_lost)

        self.username = ""
        self.server_addr = ""
        self.current_question_id: int | None = None
        self.has_answered = False
        self.my_score = 0
        self.correct_count = 0
        self.wrong_count = 0
        self._prev_screen_idx = 0

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.menu_screen = MenuScreen()
        self.lobby_screen = LobbyScreen()
        self.quiz_screen = QuizScreen()
        self.result_screen = ResultScreen()
        self.leaderboard_screen = LeaderboardScreen()

        self.stack.addWidget(self.menu_screen)         # 0
        self.stack.addWidget(self.lobby_screen)        # 1
        self.stack.addWidget(self.quiz_screen)         # 2
        self.stack.addWidget(self.result_screen)       # 3
        self.stack.addWidget(self.leaderboard_screen)  # 4

        # Sinyal bağlantıları
        self.menu_screen.connect_requested.connect(self._start_connect)
        self.menu_screen.open_leaderboard.connect(lambda: self._open_leaderboard(0))
        self.menu_screen.open_settings.connect(self._open_settings)
        self.menu_screen.launch_server.connect(self._launch_server_panel)
        self.menu_screen.exit_requested.connect(self.close)

        self.lobby_screen.disconnect_requested.connect(self._disconnect_to_menu)
        self.lobby_screen.open_leaderboard.connect(lambda: self._open_leaderboard(1))

        self.quiz_screen.answer_selected.connect(self._submit_answer)
        self.quiz_screen.joker_fifty_requested.connect(self._request_fifty_fifty)

        self.result_screen.go_home.connect(self._disconnect_to_menu)
        self.result_screen.open_leaderboard.connect(lambda: self._open_leaderboard(3))

        self.leaderboard_screen.back_requested.connect(self._back_from_leaderboard)

    # ------------------------------------------------------------------
    # Ekran Geçişleri & Yardımcılar
    # ------------------------------------------------------------------
    def _open_leaderboard(self, return_idx: int) -> None:
        self._prev_screen_idx = return_idx
        self.leaderboard_screen.refresh_from_disk()
        if self.net.is_connected:
            self.net.send({"type": "GET_LEADERBOARD"})
        self.stack.setCurrentWidget(self.leaderboard_screen)

    def _back_from_leaderboard(self) -> None:
        self.stack.setCurrentIndex(self._prev_screen_idx)

    def _open_settings(self) -> None:
        SettingsDialog(self).exec()

    def _launch_server_panel(self) -> None:
        server_script = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server.py"
        )
        if os.path.exists(server_script):
            subprocess.Popen([sys.executable, server_script])

    # ------------------------------------------------------------------
    # Ağ İşlemleri
    # ------------------------------------------------------------------
    def _start_connect(self, ip: str, port: int, username: str) -> None:
        self.server_addr = f"{ip}:{port}"
        self.net.connect_to(ip, port, username)

    def _on_connect_failed(self, reason: str) -> None:
        self.menu_screen.reset_state(reason)

    def _on_connection_lost(self) -> None:
        self.quiz_screen.stop_timer()
        self.menu_screen.reset_state()
        cur = self.stack.currentWidget()
        if cur not in (self.menu_screen, self.result_screen):
            QMessageBox.information(self, "Bağlantı Kesildi", "Sunucu ile bağlantı sonlandı.")
            self.stack.setCurrentWidget(self.menu_screen)

    def _disconnect_to_menu(self) -> None:
        self.quiz_screen.stop_timer()
        self.net.disconnect_now()
        self.username = ""
        self.current_question_id = None
        self.has_answered = False
        self.my_score = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.setWindowTitle("Bilgi Yarışması")
        self.menu_screen.reset_state()
        self.stack.setCurrentWidget(self.menu_screen)

    def _submit_answer(self, option: str) -> None:
        if self.has_answered or self.current_question_id is None or not self.net.is_connected:
            return
        self.has_answered = True
        self.quiz_screen.mark_selected(option)
        ok = self.net.send({
            "type": "ANSWER",
            "question_id": self.current_question_id,
            "option": option,
        })
        if not ok:
            self.quiz_screen.feedback_lbl.setText("⚠ Cevap gönderilemedi (bağlantı hatası).")

    def _request_fifty_fifty(self) -> None:
        if self.has_answered or self.current_question_id is None or not self.net.is_connected:
            return
        self.net.send({"type": "USE_JOKER", "joker": "50:50", "question_id": self.current_question_id})

    # ------------------------------------------------------------------
    # Sunucu Mesajlarını İşleme
    # ------------------------------------------------------------------
    def _on_server_message(self, msg: dict) -> None:
        mtype = msg.get("type")

        if mtype == "JOIN_OK":
            self.username = msg.get("username", "")
            self.my_score = 0
            self.correct_count = 0
            self.wrong_count = 0
            self.setWindowTitle(f"Bilgi Yarışması - {self.username}")
            self.lobby_screen.set_room_info(self.username, self.server_addr)
            self.quiz_screen.reset_for_new_game(self.username)
            if "top10" in msg:
                self.leaderboard_screen.set_entries(msg["top10"], self.username)
            self.stack.setCurrentWidget(self.lobby_screen)

        elif mtype == "JOIN_ERROR":
            self.net.disconnect_now()
            self.menu_screen.reset_state(msg.get("reason", "Katılım reddedildi."))

        elif mtype == "PLAYER_LIST":
            players = msg.get("players", [])
            self.lobby_screen.update_players(players, self.username)
            # Canlı liderlik tablosunu lobi/oyun başında da dolu tut!
            lb = [
                {
                    "rank": i,
                    "username": p.get("username", ""),
                    "score": p.get("score", 0),
                    "status": p.get("status", "Aktif"),
                }
                for i, p in enumerate(
                    sorted(players, key=lambda x: (-int(x.get("score", 0)), str(x.get("username", "")).lower())),
                    start=1,
                )
            ]
            self.quiz_screen.update_leaderboard(lb, self.username)

        elif mtype == "LEADERBOARD":
            top10 = msg.get("top10", [])
            if top10:
                self.leaderboard_screen.set_entries(top10, self.username)

        elif mtype == "QUESTION":
            self.current_question_id = msg.get("question_id")
            self.has_answered = False
            self.stack.setCurrentWidget(self.quiz_screen)
            self.quiz_screen.show_question(
                idx=int(msg.get("question_index", 1)),
                total=int(msg.get("total_questions", 10)),
                question=str(msg.get("question", "")),
                options=msg.get("options", {}),
                duration=int(msg.get("duration", 20)),
            )
            if "leaderboard" in msg:
                self.quiz_screen.update_leaderboard(msg["leaderboard"], self.username)

        elif mtype == "JOKER_RESULT":
            eliminated = msg.get("eliminated", [])
            if eliminated:
                self.quiz_screen.apply_eliminated(eliminated)

        elif mtype == "ANSWER_ACK":
            accepted = msg.get("accepted", False)
            col = "#38bdf8" if accepted else "#f87171"
            self.quiz_screen.feedback_lbl.setStyleSheet(
                f"font-size: 13px; font-weight: 700; color: {col}; background: transparent;"
            )
            self.quiz_screen.feedback_lbl.setText(msg.get("message", ""))

        elif mtype == "ROUND_RESULT":
            is_correct = bool(msg.get("is_correct", False))
            pts = int(msg.get("points_earned", 0))
            if is_correct:
                self.my_score += pts
                self.correct_count += 1
            else:
                self.wrong_count += 1
            self.quiz_screen.show_round_result(
                correct_opt=str(msg.get("correct_option", "")),
                correct_text=str(msg.get("correct_text", "")),
                your_opt=msg.get("your_option"),
                is_correct=is_correct,
                points=pts,
                total_score=self.my_score,
                reason=str(msg.get("reason", "")),
                leaderboard=msg.get("leaderboard", []),
                my_username=self.username,
            )

        elif mtype == "GAME_OVER":
            self.quiz_screen.stop_timer()
            if "top10" in msg:
                self.leaderboard_screen.set_entries(msg["top10"], self.username)
            self.result_screen.show_results(
                reason=str(msg.get("reason", "Yarışma tamamlandı!")),
                my_score=self.my_score,
                correct_cnt=self.correct_count,
                wrong_cnt=self.wrong_count,
                leaderboard=msg.get("leaderboard", []),
                my_username=self.username,
            )
            self.stack.setCurrentWidget(self.result_screen)

    def closeEvent(self, event) -> None:
        self.quiz_screen.stop_timer()
        self.net.disconnect_now()
        super().closeEvent(event)
