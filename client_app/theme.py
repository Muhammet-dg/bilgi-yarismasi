"""Koyu Neon Stüdyo Tema ve PyQt6 QSS Stil Tanımları."""

COLORS = {
    "bg_dark": "#06091a",
    "bg_panel": "#0d1534",
    "bg_card": "#111c44",
    "bg_input": "#080d22",
    "border_blue": "#2563eb",
    "border_cyan": "#38bdf8",
    "border_purple": "#a855f7",
    "accent_purple": "#6d28d9",
    "accent_purple_hi": "#7c3aed",
    "accent_gold": "#fbbf24",
    "accent_green": "#22c55e",
    "accent_red": "#ef4444",
    "text_white": "#f8fafc",
    "text_muted": "#94a3b8",
}

APP_STYLESHEET = """
QMainWindow, QDialog {
    background: qradialgradient(cx:0.5, cy:0.25, radius:0.9, fx:0.5, fy:0.2,
        stop:0 #142258, stop:0.48 #0a102b, stop:1 #050816);
    color: #f8fafc;
    font-family: "Segoe UI", sans-serif;
}

QWidget {
    color: #f8fafc;
    font-family: "Segoe UI", sans-serif;
}

QFrame#NeonCard {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(17, 29, 72, 230), stop:1 rgba(10, 17, 46, 235));
    border: 1.5px solid #2563eb;
    border-radius: 16px;
}

QFrame#NeonCardPurple {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(25, 22, 74, 235), stop:1 rgba(12, 16, 44, 240));
    border: 1.5px solid #8b5cf6;
    border-radius: 16px;
}

QFrame#FooterBar {
    background-color: rgba(8, 13, 35, 235);
    border: 1px solid #1e3a8a;
    border-radius: 10px;
}

QPushButton#PrimaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #5b21b6, stop:0.5 #7c3aed, stop:1 #6d28d9);
    border: 1.5px solid #c084fc;
    border-radius: 12px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 11px 22px;
}
QPushButton#PrimaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6d28d9, stop:0.5 #8b5cf6, stop:1 #7c3aed);
    border-color: #e9d5ff;
}
QPushButton#PrimaryBtn:disabled {
    background: #1e293b;
    border-color: #334155;
    color: #64748b;
}

QPushButton#MenuBtn {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(20, 34, 82, 220), stop:1 rgba(11, 19, 49, 235));
    border: 1.5px solid #2563eb;
    border-radius: 12px;
    color: #f8fafc;
    font-size: 13px;
    font-weight: 600;
    padding: 10px 20px;
}
QPushButton#MenuBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #1d4ed8, stop:1 #1e3a8a);
    border-color: #38bdf8;
}

QPushButton#DangerBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #991b1b, stop:1 #dc2626);
    border: 1.5px solid #f87171;
    border-radius: 12px;
    color: #ffffff;
    font-size: 13px;
    font-weight: 700;
    padding: 10px 18px;
}
QPushButton#DangerBtn:hover {
    background: #ef4444;
}

QPushButton#SuccessBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #15803d, stop:1 #22c55e);
    border: 1.5px solid #86efac;
    border-radius: 12px;
    color: #ffffff;
    font-size: 13px;
    font-weight: 700;
    padding: 10px 18px;
}
QPushButton#SuccessBtn:hover {
    background: #22c55e;
}

QPushButton#JokerBtn {
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.7, stop:0 #1e3a8a, stop:1 #0b1334);
    border: 2px solid #38bdf8;
    border-radius: 22px;
    color: #f8fafc;
    font-size: 12px;
    font-weight: 700;
    min-width: 56px;
    min-height: 44px;
    padding: 4px 10px;
}
QPushButton#JokerBtn:hover {
    background: #2563eb;
    border-color: #fbbf24;
}
QPushButton#JokerBtn:disabled {
    background: #0f172a;
    border-color: #334155;
    color: #475569;
}

QLineEdit, QComboBox {
    background-color: #080e26;
    border: 1.5px solid #2563eb;
    border-radius: 10px;
    color: #f8fafc;
    padding: 8px 12px;
    font-size: 13px;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #38bdf8;
}

QTableWidget {
    background-color: rgba(8, 13, 34, 210);
    alternate-background-color: rgba(17, 27, 68, 160);
    border: 1px solid #1e3a8a;
    border-radius: 10px;
    gridline-color: rgba(37, 99, 235, 65);
    color: #f8fafc;
    font-size: 13px;
    selection-background-color: rgba(56, 189, 248, 70);
}
QHeaderView::section {
    background-color: #111c48;
    color: #38bdf8;
    font-weight: 700;
    font-size: 12px;
    padding: 7px 10px;
    border: none;
    border-bottom: 1.5px solid #2563eb;
}

QTabWidget::pane {
    border: 1px solid #2563eb;
    border-radius: 10px;
    background-color: #0b1230;
}
QTabBar::tab {
    background-color: #0d1536;
    color: #94a3b8;
    padding: 8px 16px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #1d4ed8;
    color: #ffffff;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #1e293b;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: #38bdf8;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #f8fafc;
    border: 2px solid #38bdf8;
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
}

QScrollBar:vertical {
    background: #080e26;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #2563eb;
    border-radius: 4px;
    min-height: 24px;
}
"""
