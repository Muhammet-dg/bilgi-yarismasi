"""Ayarlar ve Yapay Zeka Yapılandırma Penceresi (Ekran Görüntüsü Sol Alt)."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ai_questions import load_ai_config, save_ai_config


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ayarlar")
        self.setMinimumSize(500, 360)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        tabs = QTabWidget()

        # 1) Genel & Ses Sekmesi (SS sol alt)
        gen_tab = QWidget()
        gl = QVBoxLayout(gen_tab)
        gl.setContentsMargins(16, 14, 16, 14)
        gl.setSpacing(10)

        row_mode = QHBoxLayout()
        row_mode.addWidget(QLabel("Ekran Modu:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Pencere", "Tam Ekran"])
        row_mode.addWidget(self.mode_combo, 1)
        gl.addLayout(row_mode)

        row_lang = QHBoxLayout()
        row_lang.addWidget(QLabel("Dil:"))
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Türkçe"])
        row_lang.addWidget(self.lang_combo, 1)
        gl.addLayout(row_lang)

        self.sound_chk = QCheckBox("Sesleri Aç")
        self.sound_chk.setChecked(True)
        self.notif_chk = QCheckBox("Bildirimleri Göster")
        self.notif_chk.setChecked(True)
        gl.addWidget(self.sound_chk)
        gl.addWidget(self.notif_chk)

        mus_row = QHBoxLayout()
        mus_row.addWidget(QLabel("Müzik:"))
        self.music_slider = QSlider(Qt.Orientation.Horizontal)
        self.music_slider.setRange(0, 100)
        self.music_slider.setValue(70)
        self.music_val = QLabel("70%")
        self.music_slider.valueChanged.connect(lambda v: self.music_val.setText(f"{v}%"))
        mus_row.addWidget(self.music_slider, 1)
        mus_row.addWidget(self.music_val)
        gl.addLayout(mus_row)

        sfx_row = QHBoxLayout()
        sfx_row.addWidget(QLabel("Efekt:"))
        self.sfx_slider = QSlider(Qt.Orientation.Horizontal)
        self.sfx_slider.setRange(0, 100)
        self.sfx_slider.setValue(80)
        self.sfx_val = QLabel("80%")
        self.sfx_slider.valueChanged.connect(lambda v: self.sfx_val.setText(f"{v}%"))
        sfx_row.addWidget(self.sfx_slider, 1)
        sfx_row.addWidget(self.sfx_val)
        gl.addLayout(sfx_row)
        gl.addStretch(1)
        tabs.addTab(gen_tab, "Genel & Ses")

        # 2) Yapay Zeka Soru Üretici Sekmesi
        ai_tab = QWidget()
        al = QVBoxLayout(ai_tab)
        al.setContentsMargins(16, 14, 16, 14)
        al.setSpacing(10)

        cfg = load_ai_config()
        al.addWidget(QLabel("Soru Konusu (Yapay Zeka):"))
        self.topic_edit = QLineEdit(cfg.get("topic", "Genel Kültür, Bilim, Tarih, Coğrafya, Teknoloji"))
        al.addWidget(self.topic_edit)

        al.addWidget(QLabel("Zorluk Seviyesi:"))
        self.diff_combo = QComboBox()
        self.diff_combo.addItems(["Karışık", "Kolay", "Orta", "Zor"])
        idx = self.diff_combo.findText(cfg.get("difficulty", "Karışık"))
        if idx >= 0:
            self.diff_combo.setCurrentIndex(idx)
        al.addWidget(self.diff_combo)

        al.addWidget(QLabel("Gemini API Anahtarı (Opsiyonel — boşsa ücretsiz canlı motor kullanılır):"))
        self.gemini_edit = QLineEdit(cfg.get("gemini_api_key", ""))
        self.gemini_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.gemini_edit.setPlaceholderText("AIza... (İsteğe bağlı)")
        al.addWidget(self.gemini_edit)

        al.addWidget(QLabel("OpenAI API Anahtarı (Opsiyonel):"))
        self.openai_edit = QLineEdit(cfg.get("openai_api_key", ""))
        self.openai_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_edit.setPlaceholderText("sk-... (İsteğe bağlı)")
        al.addWidget(self.openai_edit)
        al.addStretch(1)
        tabs.addTab(ai_tab, "Yapay Zeka")

        root.addWidget(tabs, 1)

        # Alt Butonlar
        btns = QHBoxLayout()
        reset_btn = QPushButton("🔄  Varsayılana Dön")
        reset_btn.setObjectName("MenuBtn")
        reset_btn.clicked.connect(self._reset_defaults)

        save_btn = QPushButton("✔  Kaydet")
        save_btn.setObjectName("SuccessBtn")
        save_btn.clicked.connect(self._save)

        btns.addWidget(reset_btn)
        btns.addStretch(1)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    def _reset_defaults(self) -> None:
        self.mode_combo.setCurrentIndex(0)
        self.music_slider.setValue(70)
        self.sfx_slider.setValue(80)
        self.topic_edit.setText("Genel Kültür, Bilim, Tarih, Coğrafya, Teknoloji")
        self.diff_combo.setCurrentIndex(0)

    def _save(self) -> None:
        save_ai_config({
            "topic": self.topic_edit.text().strip() or "Genel Kültür",
            "difficulty": self.diff_combo.currentText(),
            "gemini_api_key": self.gemini_edit.text().strip(),
            "openai_api_key": self.openai_edit.text().strip(),
        })
        if self.parent() is not None:
            if self.mode_combo.currentText() == "Tam Ekran":
                self.parent().showFullScreen()
            else:
                self.parent().showNormal()
        self.accept()
