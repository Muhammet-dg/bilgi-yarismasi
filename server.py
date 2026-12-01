"""Bilgi Yarışması Sunucu Paneli (PyQt6 + Yapay Zeka 10 Soru + Canlı & Top 10 Liderlik)."""

from __future__ import annotations

import json
import os
import random
import socket
import sys
import threading
import time

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ai_questions import QUESTIONS_FILE, generate_fresh_questions
from client_app.screens.settings_dialog import SettingsDialog
from client_app.theme import APP_STYLESHEET
from leaderboard_store import load_top10, record_scores

QUESTION_DURATION = 20
BETWEEN_QUESTIONS_DELAY = 4
POINTS_PER_CORRECT = 100
VALID_OPTIONS = ("A", "B", "C", "D")


def send_json_line(sock: socket.socket, payload: dict) -> bool:
    try:
        raw = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        sock.sendall(raw)
        return True
    except OSError:
        return False


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


class ServerSignals(QObject):
    log_msg = pyqtSignal(str)
    players_changed = pyqtSignal(list, dict, int, int)
    questions_changed = pyqtSignal(list, int)
    status_changed = pyqtSignal(str, str, str)
    ai_done = pyqtSignal(list, str)
    ai_failed = pyqtSignal(str)


class QuizServerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sunucu Paneli — Bilgi Yarışması")
        self.resize(1040, 680)
        self.setMinimumSize(880, 580)

        self.sig = ServerSignals()
        self.sig.log_msg.connect(self._append_log)
        self.sig.players_changed.connect(self._render_players)
        self.sig.questions_changed.connect(self._render_questions)
        self.sig.status_changed.connect(self._render_status)
        self.sig.ai_done.connect(self._on_ai_questions_ready)
        self.sig.ai_failed.connect(self._on_ai_failed)

        self.local_ip = get_local_ip()
        self.lock = threading.RLock()
        self.server_socket: socket.socket | None = None
        self.running = False
        self.current_port = 5000
        self.started_at: float | None = None
        self.game_state = "STOPPED"  # STOPPED | LOBBY | RUNNING | FINISHED
        self.players: dict[str, dict] = {}
        self.socket_to_username: dict[socket.socket, str] = {}
        self.questions: list[dict] = []
        self.current_question: dict | None = None
        self.round_open = False
        self.current_answers: dict[str, str] = {}
        self.stop_event = threading.Event()
        self.round_early_end = threading.Event()

        self._uptime_timer = QTimer(self)
        self._uptime_timer.setInterval(1000)
        self._uptime_timer.timeout.connect(self._tick_uptime)

        self._build_ui()
        self._preload_questions()

    # ------------------------------------------------------------------
    # Arayüz İnşası (Ekran Görüntüsü Orta Merkez - Sunucu Paneli)
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(14, 14, 14, 12)
        outer.setSpacing(10)

        main_row = QHBoxLayout()
        main_row.setSpacing(14)

        # Sol Menü Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("NeonCard")
        sidebar.setFixedWidth(190)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(12, 16, 12, 16)
        sb.setSpacing(8)

        sb_title = QLabel("⚙  Sunucu Paneli")
        sb_title.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; margin-bottom: 8px; background: transparent;")
        sb.addWidget(sb_title)

        self.nav_btns: dict[int, QPushButton] = {}
        for idx, label in [
            (0, "🏠  Genel Bakış"),
            (1, "👥  Oyuncular"),
            (2, "📝  Sorular (AI)"),
            (3, "📋  Loglar"),
        ]:
            b = QPushButton(label)
            b.setObjectName("MenuBtn")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _checked=False, i=idx: self._switch_tab(i))
            sb.addWidget(b)
            self.nav_btns[idx] = b

        settings_btn = QPushButton("⚙  Ayarlar / AI")
        settings_btn.setObjectName("MenuBtn")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(lambda: SettingsDialog(self).exec())
        sb.addWidget(settings_btn)

        sb.addStretch(1)

        port_lbl = QLabel("Port:")
        port_lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 700; background: transparent;")
        sb.addWidget(port_lbl)
        self.port_edit = QLineEdit("5000")
        sb.addWidget(self.port_edit)

        self.btn_start_srv = QPushButton("▶  Sunucuyu Başlat")
        self.btn_start_srv.setObjectName("SuccessBtn")
        self.btn_start_srv.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start_srv.clicked.connect(self.start_server)
        sb.addWidget(self.btn_start_srv)

        self.btn_start_game = QPushButton("🚀  Yarışmayı Başlat")
        self.btn_start_game.setObjectName("PrimaryBtn")
        self.btn_start_game.setEnabled(False)
        self.btn_start_game.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start_game.clicked.connect(self.start_game)
        sb.addWidget(self.btn_start_game)

        self.btn_stop_srv = QPushButton("⏹  Sunucuyu Durdur")
        self.btn_stop_srv.setObjectName("DangerBtn")
        self.btn_stop_srv.setEnabled(False)
        self.btn_stop_srv.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_stop_srv.clicked.connect(self.stop_server)
        sb.addWidget(self.btn_stop_srv)

        main_row.addWidget(sidebar)

        # Sağ İçerik Alanı
        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        # Üst 3 İstatistik Kartı (Bağlananlar | Açık Port | Sunucu Süresi)
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self.card_players = self._make_stat_card(stats_row, "👥  Bağlananlar", "0 / 16", "#38bdf8")
        self.card_port = self._make_stat_card(stats_row, "🌐  Açık Port", "5000", "#fbbf24")
        self.card_uptime = self._make_stat_card(stats_row, "⏱  Sunucu Süresi", "00:00:00", "#22c55e")
        right_col.addLayout(stats_row)

        # Durum Şeridi
        status_card = QFrame()
        status_card.setObjectName("NeonCard")
        sc = QHBoxLayout(status_card)
        sc.setContentsMargins(14, 10, 14, 10)
        self.status_lbl = QLabel("Durum: Sunucu kapalı — Başlatmak için sol menüden 'Sunucuyu Başlat'a tıklayın.")
        self.status_lbl.setStyleSheet("color: #e2e8f0; font-size: 12px; font-weight: 600; background: transparent;")
        self.timer_lbl = QLabel("Bekleniyor")
        self.timer_lbl.setStyleSheet("color: #38bdf8; font-size: 13px; font-weight: 800; background: transparent;")
        sc.addWidget(self.status_lbl, 1)
        sc.addWidget(self.timer_lbl)
        right_col.addWidget(status_card)

        # Sekme Yığını
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_overview_tab())
        self.stack.addWidget(self._build_players_tab())
        self.stack.addWidget(self._build_questions_tab())
        self.stack.addWidget(self._build_logs_tab())
        right_col.addWidget(self.stack, 1)

        main_row.addLayout(right_col, 1)
        outer.addLayout(main_row, 1)

        # Alt Durum Çubuğu
        footer = QFrame()
        footer.setObjectName("FooterBar")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(14, 6, 14, 6)
        self.footer_dot = QLabel(f"● Sunucu Kapalı  |  Yerel IP: {self.local_ip}")
        self.footer_dot.setStyleSheet("color: #ef4444; font-size: 12px; font-weight: 700; background: transparent;")
        fl.addWidget(self.footer_dot)
        fl.addStretch(1)
        self.footer_ai = QLabel("🤖 Her yarışmada yapay zeka ile 10 yeni soru otomatik üretilir")
        self.footer_ai.setStyleSheet("color: #94a3b8; font-size: 11px; background: transparent;")
        fl.addWidget(self.footer_ai)
        outer.addWidget(footer)

        self._switch_tab(0)

    def _make_stat_card(self, parent_lay: QHBoxLayout, title: str, val: str, color: str) -> QLabel:
        card = QFrame()
        card.setObjectName("NeonCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)
        t = QLabel(title)
        t.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 700; background: transparent;")
        v = QLabel(val)
        v.setStyleSheet(f"color: {color}; font-size: 20px; font-weight: 900; background: transparent;")
        lay.addWidget(t)
        lay.addWidget(v)
        parent_lay.addWidget(card, 1)
        return v

    def _build_overview_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        # Sol: Bağlanan Oyuncular Tablosu
        card = QFrame()
        card.setObjectName("NeonCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        hdr = QLabel("Bağlanan Oyuncular")
        hdr.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; background: transparent;")
        cl.addWidget(hdr)

        self.overview_table = self._create_player_table()
        cl.addWidget(self.overview_table)
        lay.addWidget(card, 1)

        # Sağ: Hızlı Yönetim Butonları (SS'deki gibi!)
        ctrl = QFrame()
        ctrl.setObjectName("NeonCard")
        ctrl.setFixedWidth(210)
        rl = QVBoxLayout(ctrl)
        rl.setContentsMargins(12, 14, 12, 14)
        rl.setSpacing(10)

        btn_kick = QPushButton("✖  Seçili Oyuncuyu At")
        btn_kick.setObjectName("DangerBtn")
        btn_kick.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_kick.clicked.connect(self._kick_selected_player)
        rl.addWidget(btn_kick)

        btn_kick_all = QPushButton("👥  Tümünü At")
        btn_kick_all.setObjectName("DangerBtn")
        btn_kick_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_kick_all.clicked.connect(self._kick_all_players)
        rl.addWidget(btn_kick_all)

        diff_lbl = QLabel("Zorluk Seviyesi:")
        diff_lbl.setStyleSheet("color: #38bdf8; font-size: 12px; font-weight: 700; margin-top: 8px; background: transparent;")
        rl.addWidget(diff_lbl)

        self.diff_combo_overview = QComboBox()
        self.diff_combo_overview.addItems(["Kolay", "Orta", "Zor", "Çok Zor"])
        self.diff_combo_overview.setCurrentText("Zor")
        self.diff_combo_overview.currentTextChanged.connect(self._sync_difficulty_from_overview)
        rl.addWidget(self.diff_combo_overview)

        btn_ai = QPushButton("🤖  10 Yeni Soru Üret")
        btn_ai.setObjectName("PrimaryBtn")
        btn_ai.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ai.clicked.connect(lambda: self._trigger_ai_generation(auto_start_game=False))
        self.btn_ai_overview = btn_ai
        rl.addWidget(btn_ai)

        rl.addStretch(1)
        lay.addWidget(ctrl)
        return w

    def _build_players_tab(self) -> QWidget:
        card = QFrame()
        card.setObjectName("NeonCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        hdr = QLabel("Tüm Oyuncular & Canlı Puanlar")
        hdr.setStyleSheet("color: #fbbf24; font-size: 14px; font-weight: 800; background: transparent;")
        cl.addWidget(hdr)
        self.full_player_table = self._create_player_table()
        cl.addWidget(self.full_player_table)
        return card

    def _build_questions_tab(self) -> QWidget:
        card = QFrame()
        card.setObjectName("NeonCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(10)

        top = QHBoxLayout()
        self.q_hdr_lbl = QLabel("📝  Aktif 10 Soru (Yapay Zeka)")
        self.q_hdr_lbl.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; background: transparent;")
        top.addWidget(self.q_hdr_lbl)
        top.addStretch(1)

        self.diff_combo_questions = QComboBox()
        self.diff_combo_questions.addItems(["Kolay", "Orta", "Zor", "Çok Zor"])
        self.diff_combo_questions.setCurrentText("Zor")
        self.diff_combo_questions.setMinimumWidth(120)
        self.diff_combo_questions.currentTextChanged.connect(self._sync_difficulty_from_questions)
        top.addWidget(self.diff_combo_questions)

        self.btn_ai_regen = QPushButton("🤖  10 Yeni Soru Üret")
        self.btn_ai_regen.setObjectName("PrimaryBtn")
        self.btn_ai_regen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ai_regen.clicked.connect(lambda: self._trigger_ai_generation(auto_start_game=False))
        top.addWidget(self.btn_ai_regen)
        cl.addLayout(top)

        self.questions_table = QTableWidget(0, 3)
        self.questions_table.setHorizontalHeaderLabels(["#", "Soru", "Doğru"])
        self.questions_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.questions_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.questions_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.questions_table.verticalHeader().setVisible(False)
        self.questions_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.questions_table.setAlternatingRowColors(True)
        cl.addWidget(self.questions_table)
        return card

    def _build_logs_tab(self) -> QWidget:
        card = QFrame()
        card.setObjectName("NeonCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        top = QHBoxLayout()
        hdr = QLabel("📋  Sunucu Olay Günlüğü")
        hdr.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 800; background: transparent;")
        clr = QPushButton("Temizle")
        clr.setObjectName("MenuBtn")
        clr.clicked.connect(lambda: self.log_edit.clear())
        top.addWidget(hdr)
        top.addStretch(1)
        top.addWidget(clr)
        cl.addLayout(top)

        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setStyleSheet(
            "background-color: #070b1e; border: 1px solid #1e3a8a; border-radius: 10px;"
            "color: #cbd5e1; font-family: Consolas, monospace; font-size: 12px; padding: 8px;"
        )
        cl.addWidget(self.log_edit)
        return card

    def _create_player_table(self) -> QTableWidget:
        tbl = QTableWidget(0, 5)
        tbl.setHorizontalHeaderLabels(["#", "Kullanıcı Adı", "IP Adresi", "Puan", "Durum"])
        tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        tbl.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tbl.setAlternatingRowColors(True)
        return tbl

    def _switch_tab(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        for i, btn in self.nav_btns.items():
            btn.setObjectName("PrimaryBtn" if i == idx else "MenuBtn")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    # ------------------------------------------------------------------
    # UI Güncelleme Slotları
    # ------------------------------------------------------------------
    def _append_log(self, msg: str) -> None:
        self.log_edit.append(f"[{time.strftime('%H:%M:%S')}] {msg}")

    def _render_status(self, status_text: str, timer_text: str, timer_color: str) -> None:
        if status_text:
            self.status_lbl.setText(status_text)
        if timer_text:
            self.timer_lbl.setText(timer_text)
        if timer_color:
            self.timer_lbl.setStyleSheet(
                f"color: {timer_color}; font-size: 13px; font-weight: 800; background: transparent;"
            )

    def _render_players(self, leaderboard: list, addr_map: dict, active_cnt: int, total_cnt: int) -> None:
        self.card_players.setText(f"{active_cnt} / 16")
        for tbl in (self.overview_table, self.full_player_table):
            tbl.setRowCount(len(leaderboard))
            for r, row in enumerate(leaderboard):
                uname = row["username"]
                st = row["status"]
                rank_disp = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(row["rank"], str(row["rank"]))
                fg = QColor("#f87171") if st == "Ayrıldı" else (QColor("#38bdf8") if st == "Cevapladı" else QColor("#22c55e"))
                vals = [rank_disp, uname, addr_map.get(uname, "-"), str(row["score"]), st]
                for c, txt in enumerate(vals):
                    it = QTableWidgetItem(txt)
                    it.setForeground(QColor("#f8fafc") if c in (1, 2) else fg)
                    if c != 1:
                        it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    tbl.setItem(r, c, it)

    def _render_questions(self, questions: list, active_id: int) -> None:
        self.questions_table.setRowCount(len(questions))
        for r, q in enumerate(questions):
            qid = q.get("id", r + 1)
            is_active = active_id > 0 and qid == active_id
            prefix = "▶ " if is_active else ""
            fg = QColor("#fbbf24") if is_active else QColor("#f8fafc")
            for c, txt in enumerate([str(qid), f"{prefix}{q.get('question', '')}", str(q.get("answer", "-"))]):
                it = QTableWidgetItem(txt)
                it.setForeground(fg)
                if c != 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.questions_table.setItem(r, c, it)

    def _tick_uptime(self) -> None:
        if self.started_at is None:
            return
        sec = int(time.monotonic() - self.started_at)
        h, rem = divmod(sec, 3600)
        m, s = divmod(rem, 60)
        self.card_uptime.setText(f"{h:02d}:{m:02d}:{s:02d}")

    # ------------------------------------------------------------------
    # Yapay Zeka 10 Soru Üretimi
    # ------------------------------------------------------------------
    def _preload_questions(self) -> None:
        if os.path.exists(QUESTIONS_FILE):
            try:
                with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list) and data:
                    self.questions = data
                    self._render_questions(self.questions, -1)
            except Exception:
                pass

    def _sync_difficulty_from_overview(self, text: str) -> None:
        if hasattr(self, "diff_combo_questions") and self.diff_combo_questions.currentText() != text:
            self.diff_combo_questions.blockSignals(True)
            self.diff_combo_questions.setCurrentText(text)
            self.diff_combo_questions.blockSignals(False)

    def _sync_difficulty_from_questions(self, text: str) -> None:
        if hasattr(self, "diff_combo_overview") and self.diff_combo_overview.currentText() != text:
            self.diff_combo_overview.blockSignals(True)
            self.diff_combo_overview.setCurrentText(text)
            self.diff_combo_overview.blockSignals(False)

    def _trigger_ai_generation(self, auto_start_game: bool = False) -> None:
        selected_diff = self.diff_combo_overview.currentText()
        self.btn_ai_regen.setEnabled(False)
        self.btn_ai_overview.setEnabled(False)
        self.sig.status_changed.emit(
            f"🤖 Yapay zeka sıfırdan {selected_diff.upper()} seviyede 10 yeni soru üretiyor...",
            "AI Üretiyor...",
            "#fbbf24",
        )
        self.sig.log_msg.emit(f"Yapay zeka ile {selected_diff} seviyede 10 yeni soru üretiliyor...")

        def _worker():
            try:
                qs, source = generate_fresh_questions(count=10, difficulty=selected_diff, save_to_file=True)
                self.sig.ai_done.emit(qs, f"{source}|{'AUTO' if auto_start_game else 'MANUAL'}")
            except Exception as exc:
                self.sig.ai_failed.emit(str(exc))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_ai_questions_ready(self, qs: list, meta: str) -> None:
        source, mode = meta.split("|", 1)
        self.btn_ai_regen.setEnabled(True)
        self.btn_ai_overview.setEnabled(True)
        with self.lock:
            self.questions = qs
        self.q_hdr_lbl.setText(f"📝  Aktif {len(qs)} Soru  •  Kaynak: {source}")
        self.footer_ai.setText(f"🤖 Son Soru Kaynağı: {source} ({len(qs)} yeni soru)")
        self._render_questions(qs, -1)
        self.sig.log_msg.emit(f"10 yeni soru üretildi! Kaynak: {source}")

        if mode == "AUTO":
            threading.Thread(target=self._game_loop, daemon=True).start()
        else:
            self.sig.status_changed.emit(f"✔ 10 yeni soru hazır ({source}).", "Hazır", "#22c55e")

    def _on_ai_failed(self, err: str) -> None:
        self.btn_ai_regen.setEnabled(True)
        self.btn_ai_overview.setEnabled(True)
        self.sig.log_msg.emit(f"Soru üretim hatası: {err}")
        self.sig.status_changed.emit(f"⚠ Soru üretim hatası: {err}", "Hata", "#ef4444")

    # ------------------------------------------------------------------
    # Sunucu Başlat / Durdur / Oyuncu Atma
    # ------------------------------------------------------------------
    def _kick_selected_player(self) -> None:
        row = self.overview_table.currentRow()
        if row < 0:
            return
        item = self.overview_table.item(row, 1)
        if not item:
            return
        uname = item.text()
        with self.lock:
            pdata = self.players.get(uname)
            if pdata and pdata.get("sock"):
                try:
                    pdata["sock"].close()
                except OSError:
                    pass
                self.sig.log_msg.emit(f"Oyuncu atıldı: {uname}")

    def _kick_all_players(self) -> None:
        with self.lock:
            for uname, pdata in list(self.players.items()):
                if pdata.get("sock"):
                    try:
                        pdata["sock"].close()
                    except OSError:
                        pass
            self.sig.log_msg.emit("Tüm oyuncuların bağlantısı kesildi.")

    def start_server(self) -> None:
        if self.running:
            return
        try:
            port = int(self.port_edit.text().strip())
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Geçersiz Port", "Lütfen 1-65535 arasında geçerli bir port girin.")
            return

        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", port))
            srv.listen(32)
            srv.settimeout(1.0)
        except OSError as exc:
            QMessageBox.critical(self, "Sunucu Hatası", f"Port {port} dinlenemedi:\n{exc}")
            return

        with self.lock:
            self.server_socket = srv
            self.running = True
            self.current_port = port
            self.started_at = time.monotonic()
            self.game_state = "LOBBY"
            self.players.clear()
            self.socket_to_username.clear()
            self.current_question = None
            self.round_open = False
            self.current_answers.clear()
            self.stop_event.clear()
            self.round_early_end.clear()

        self.port_edit.setEnabled(False)
        self.btn_start_srv.setEnabled(False)
        self.btn_start_game.setEnabled(True)
        self.btn_stop_srv.setEnabled(True)
        self.card_port.setText(str(port))
        self.footer_dot.setText(f"● Sunucu Aktif  |  {self.local_ip}:{port}")
        self.footer_dot.setStyleSheet("color: #22c55e; font-size: 12px; font-weight: 700; background: transparent;")
        self._uptime_timer.start()

        self._emit_players()
        self.sig.status_changed.emit(
            f"Lobi açık ({self.local_ip}:{port}) — Oyuncular bekleniyor...", "Lobi Açık", "#22c55e"
        )
        self.sig.log_msg.emit(f"Sunucu 0.0.0.0:{port} adresinde başlatıldı.")
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop_server(self) -> None:
        if not self.running:
            return
        self.stop_event.set()
        self.round_early_end.set()
        self._uptime_timer.stop()

        with self.lock:
            self.running = False
            self.game_state = "STOPPED"
            self.round_open = False
            if self.server_socket:
                try:
                    self.server_socket.close()
                except OSError:
                    pass
                self.server_socket = None
            for pdata in self.players.values():
                if pdata.get("sock"):
                    try:
                        pdata["sock"].close()
                    except OSError:
                        pass
                    pdata["sock"] = None

        self.port_edit.setEnabled(True)
        self.btn_start_srv.setEnabled(True)
        self.btn_start_game.setEnabled(False)
        self.btn_stop_srv.setEnabled(False)
        self.footer_dot.setText(f"● Sunucu Kapalı  |  Yerel IP: {self.local_ip}")
        self.footer_dot.setStyleSheet("color: #ef4444; font-size: 12px; font-weight: 700; background: transparent;")
        self.sig.status_changed.emit("Sunucu durduruldu.", "Kapalı", "#ef4444")
        self.sig.log_msg.emit("Sunucu kapatıldı.")

    # ------------------------------------------------------------------
    # Ağ Döngüleri & Protokol
    # ------------------------------------------------------------------
    def _build_leaderboard_locked(self) -> list[dict]:
        sorted_items = sorted(self.players.items(), key=lambda kv: (-kv[1]["score"], kv[0].lower()))
        lb = []
        prev_score = None
        rank = 0
        for idx, (uname, pdata) in enumerate(sorted_items, start=1):
            if pdata["score"] != prev_score:
                rank = idx
                prev_score = pdata["score"]
            lb.append({
                "rank": rank,
                "username": uname,
                "score": pdata["score"],
                "status": "Ayrıldı" if not pdata["active"] else pdata["status"],
            })
        return lb

    def _emit_players(self) -> None:
        with self.lock:
            lb = self._build_leaderboard_locked()
            addrs = {u: f"{p['addr'][0]}:{p['addr'][1]}" for u, p in self.players.items()}
            active_cnt = sum(1 for p in self.players.values() if p["active"])
            total_cnt = len(self.players)
        self.sig.players_changed.emit(lb, addrs, active_cnt, total_cnt)

    def _active_sockets_locked(self) -> list[tuple[str, socket.socket]]:
        return [(u, p["sock"]) for u, p in self.players.items() if p["active"] and p["sock"] is not None]

    def _broadcast_locked(self, payload: dict) -> None:
        for _, s in self._active_sockets_locked():
            send_json_line(s, payload)

    def _broadcast_player_list_locked(self) -> None:
        pl = [
            {"username": u, "status": "Ayrıldı" if not p["active"] else p["status"], "score": p["score"]}
            for u, p in self.players.items()
        ]
        self._broadcast_locked({"type": "PLAYER_LIST", "players": pl})

    def _accept_loop(self) -> None:
        while self.running and not self.stop_event.is_set():
            try:
                conn, addr = self.server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True).start()

    def _handle_client(self, conn: socket.socket, addr: tuple) -> None:
        buf = b""
        joined_user: str | None = None
        conn.settimeout(1.0)
        try:
            while self.running and not self.stop_event.is_set():
                try:
                    chunk = conn.recv(4096)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue
                    if not isinstance(msg, dict):
                        continue
                    mtype = msg.get("type")
                    if joined_user is None:
                        if mtype == "JOIN":
                            joined_user = self._process_join(conn, addr, msg)
                            if joined_user is None:
                                return
                        else:
                            send_json_line(conn, {"type": "JOIN_ERROR", "reason": "Önce JOIN gönderilmelidir."})
                            return
                    else:
                        if mtype == "ANSWER":
                            self._process_answer(conn, msg)
                        elif mtype == "USE_JOKER":
                            self._process_joker(conn, msg)
                        elif mtype == "GET_LEADERBOARD":
                            send_json_line(conn, {"type": "LEADERBOARD", "top10": load_top10()})
        finally:
            if joined_user is not None:
                self._handle_disconnect(conn, joined_user)
            try:
                conn.close()
            except OSError:
                pass

    def _process_join(self, conn: socket.socket, addr: tuple, msg: dict) -> str | None:
        uname = str(msg.get("username", "")).strip()
        if not uname or len(uname) > 24:
            send_json_line(conn, {"type": "JOIN_ERROR", "reason": "Kullanıcı adı 1-24 karakter olmalıdır."})
            return None
        with self.lock:
            if self.game_state != "LOBBY":
                send_json_line(conn, {"type": "JOIN_ERROR", "reason": "Yarışma başladı, yeni katılım kapalı."})
                return None
            if uname.lower() in {u.lower() for u in self.players}:
                send_json_line(conn, {"type": "JOIN_ERROR", "reason": f"'{uname}' adı zaten kullanımda."})
                return None
            self.players[uname] = {"sock": conn, "addr": addr, "score": 0, "status": "Aktif", "active": True}
            self.socket_to_username[conn] = uname
            send_json_line(conn, {
                "type": "JOIN_OK",
                "username": uname,
                "top10": load_top10(),
                "message": "Odaya başarıyla katıldınız!",
            })
            self._broadcast_player_list_locked()
        self.sig.log_msg.emit(f"Oyuncu katıldı: {uname} ({addr[0]}:{addr[1]})")
        self._emit_players()
        return uname

    def _process_joker(self, conn: socket.socket, msg: dict) -> None:
        with self.lock:
            if not self.round_open or self.current_question is None:
                return
            if msg.get("joker") == "50:50" and msg.get("question_id") == self.current_question["id"]:
                correct = self.current_question["answer"]
                wrongs = [o for o in VALID_OPTIONS if o != correct]
                eliminated = random.sample(wrongs, 2)
                send_json_line(conn, {"type": "JOKER_RESULT", "joker": "50:50", "eliminated": eliminated})

    def _process_answer(self, conn: socket.socket, msg: dict) -> None:
        with self.lock:
            uname = self.socket_to_username.get(conn)
            if not uname or uname not in self.players or not self.players[uname]["active"]:
                return
            q_id = msg.get("question_id")
            opt = msg.get("option")
            if not self.round_open or self.current_question is None or q_id != self.current_question["id"]:
                send_json_line(conn, {"type": "ANSWER_ACK", "accepted": False, "message": "Süre doldu veya soru kapalı."})
                return
            if not isinstance(opt, str) or opt.upper() not in VALID_OPTIONS:
                return
            if uname in self.current_answers:
                send_json_line(conn, {"type": "ANSWER_ACK", "accepted": False, "message": "İlk cevabınız zaten kaydedildi."})
                return
            clean = opt.upper()
            self.current_answers[uname] = clean
            self.players[uname]["status"] = "Cevapladı"
            send_json_line(conn, {
                "type": "ANSWER_ACK",
                "accepted": True,
                "option": clean,
                "message": f"Cevabınız ({clean}) kaydedildi. Diğer oyuncular bekleniyor...",
            })
            self.sig.log_msg.emit(f"Cevap: {uname} -> Soru {q_id}: {clean}")
            active = [u for u, p in self.players.items() if p["active"]]
            if active and all(u in self.current_answers for u in active):
                self.round_early_end.set()
        self._emit_players()

    def _handle_disconnect(self, conn: socket.socket, uname: str) -> None:
        with self.lock:
            self.socket_to_username.pop(conn, None)
            if uname not in self.players:
                return
            if self.game_state == "LOBBY":
                self.players.pop(uname, None)
                self._broadcast_player_list_locked()
            else:
                self.players[uname]["active"] = False
                self.players[uname]["sock"] = None
                self.players[uname]["status"] = "Ayrıldı"
                active = [u for u, p in self.players.items() if p["active"]]
                if not active or (self.round_open and all(u in self.current_answers for u in active)):
                    self.round_early_end.set()
        self.sig.log_msg.emit(f"Oyuncu ayrıldı: {uname}")
        self._emit_players()

    # ------------------------------------------------------------------
    # Yarışma Başlatma (Her Seferinde AI ile 10 Yeni Soru!)
    # ------------------------------------------------------------------
    def start_game(self) -> None:
        with self.lock:
            if self.game_state != "LOBBY":
                return
            if sum(1 for p in self.players.values() if p["active"]) < 1:
                QMessageBox.warning(self, "Oyuncu Yok", "Başlatmak için en az 1 oyuncu bağlı olmalıdır.")
                return
            self.game_state = "RUNNING"

        self.btn_start_game.setEnabled(False)
        self.sig.log_msg.emit("Yarışma başlatılıyor — Yapay zeka her seferinde 10 yeni soru üretiyor...")
        self._trigger_ai_generation(auto_start_game=True)

    def _game_loop(self) -> None:
        total = len(self.questions)
        ended_no_players = False

        for idx, q in enumerate(self.questions, start=1):
            if self.stop_event.is_set():
                return
            with self.lock:
                active = [u for u, p in self.players.items() if p["active"]]
                if not active:
                    ended_no_players = True
                    break
                self.current_question = q
                self.current_answers.clear()
                self.round_open = True
                self.round_early_end.clear()
                for u in active:
                    self.players[u]["status"] = "Cevaplıyor..."
                lb = self._build_leaderboard_locked()
                self._broadcast_locked({
                    "type": "QUESTION",
                    "question_id": q["id"],
                    "question_index": idx,
                    "total_questions": total,
                    "question": q["question"],
                    "options": q["options"],
                    "duration": QUESTION_DURATION,
                    "leaderboard": lb,
                })

            self._emit_players()
            self.sig.questions_changed.emit(self.questions, q["id"])
            self.sig.status_changed.emit(f"Soru {idx}/{total}: {q['question']}", f"{QUESTION_DURATION} sn", "#38bdf8")

            start_ts = time.monotonic()
            last_disp = QUESTION_DURATION
            early = False
            while not self.stop_event.is_set():
                elapsed = time.monotonic() - start_ts
                rem = max(0, int(QUESTION_DURATION - elapsed + 0.999))
                if rem != last_disp:
                    last_disp = rem
                    self.sig.status_changed.emit("", f"{rem} sn", "#ef4444" if rem <= 5 else "#38bdf8")
                if elapsed >= QUESTION_DURATION:
                    break
                if self.round_early_end.wait(timeout=0.1):
                    early = True
                    break

            if self.stop_event.is_set():
                return

            with self.lock:
                self.round_open = False
                correct_opt = q["answer"]
                correct_text = q["options"].get(correct_opt, "")
                active = [u for u, p in self.players.items() if p["active"]]
                if not active:
                    ended_no_players = True
                    break
                for uname, pdata in self.players.items():
                    if self.current_answers.get(uname) == correct_opt:
                        pdata["score"] += POINTS_PER_CORRECT
                    if pdata["active"]:
                        pdata["status"] = "Aktif"
                lb = self._build_leaderboard_locked()
                reason_txt = "Tüm oyuncular cevapladı." if early else "Süre doldu."
                for uname, sock in self._active_sockets_locked():
                    ans = self.current_answers.get(uname)
                    ok = ans == correct_opt
                    send_json_line(sock, {
                        "type": "ROUND_RESULT",
                        "question_id": q["id"],
                        "correct_option": correct_opt,
                        "correct_text": correct_text,
                        "your_option": ans,
                        "is_correct": ok,
                        "points_earned": POINTS_PER_CORRECT if ok else 0,
                        "reason": reason_txt,
                        "leaderboard": lb,
                    })

            self._emit_players()
            self.sig.status_changed.emit(f"Soru {idx} bitti • Doğru: {correct_opt}", "Tur Bitti", "#fbbf24")
            self.sig.log_msg.emit(f"Soru {idx} kapandı ({reason_txt}) | Doğru: {correct_opt}")

            if idx < total:
                for sec in range(BETWEEN_QUESTIONS_DELAY, 0, -1):
                    if self.stop_event.is_set():
                        return
                    self.sig.status_changed.emit("", f"Sonraki: {sec} sn", "#fbbf24")
                    time.sleep(1.0)

        if self.stop_event.is_set():
            return

        with self.lock:
            self.game_state = "FINISHED"
            self.round_open = False
            lb = self._build_leaderboard_locked()
            top10 = record_scores(lb)
            end_reason = (
                "Aktif oyuncu kalmadığı için yarışma sonlandırıldı."
                if ended_no_players
                else "Tüm sorular tamamlandı! İşte nihai sıralama:"
            )
            self._broadcast_locked({
                "type": "GAME_OVER",
                "reason": end_reason,
                "leaderboard": lb,
                "top10": top10,
            })

        self._emit_players()
        self.sig.questions_changed.emit(self.questions, -1)
        self.sig.status_changed.emit("Yarışma tamamlandı! Yeni oyun için sunucuyu yeniden başlatabilirsiniz.", "🏆 Bitti", "#fbbf24")
        self.sig.log_msg.emit(f"Yarışma tamamlandı ve Top 10 liderlik tablosu güncellendi.")

    def closeEvent(self, event) -> None:
        self.stop_server()
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)
    win = QuizServerWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
