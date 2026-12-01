"""Özel Neon PyQt6 Bileşenleri (Dairesel Sayaç, Altıgen Soru Kutusu, Altıgen A/B/C/D Şıkları)."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PyQt6.QtWidgets import QLabel, QSizePolicy, QWidget


class NeonTimerWidget(QWidget):
    """Ekran görüntüsündeki parlayan dairesel geri sayım sayacı."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._remaining = 20
        self._total = 20
        self._override: str | None = None
        self.setFixedSize(94, 94)

    def set_time(self, remaining: int, total: int, override: str | None = None) -> None:
        self._remaining = max(0, remaining)
        self._total = max(1, total)
        self._override = override
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(8, 8, self.width() - 16, self.height() - 16)

        # Dış neon halka parlaması
        glow_color = QColor("#ef4444") if self._remaining <= 5 and not self._override else QColor("#38bdf8")
        glow_pen = QPen(QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 65), 10)
        p.setPen(glow_pen)
        p.setBrush(QColor("#0a1230"))
        p.drawEllipse(rect)

        # Arka ray
        p.setPen(QPen(QColor("#1e293b"), 5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)

        # İlerleme yayı
        if not self._override and self._remaining > 0:
            ratio = min(1.0, self._remaining / self._total)
            arc_pen = QPen(glow_color, 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(arc_pen)
            p.drawArc(rect, 90 * 16, int(-360 * ratio * 16))

        # Orta metin
        txt = self._override if self._override is not None else str(self._remaining)
        font = QFont("Segoe UI", 11 if self._override else 23, QFont.Weight.Bold)
        p.setFont(font)
        p.setPen(QColor("#fbbf24") if self._override else (QColor("#f87171") if self._remaining <= 5 else QColor("#ffffff")))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, txt)


class HexQuestionBox(QWidget):
    """Ekran görüntüsündeki altıgen/kesik köşeli neon soru kutusu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = "Soru yükleniyor..."
        self.setMinimumHeight(104)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_text(self, text: str) -> None:
        self._text = text
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cut = min(34.0, h * 0.42)
        poly = QPolygonF([
            QPointF(cut, 3),
            QPointF(w - cut, 3),
            QPointF(w - 3, h / 2),
            QPointF(w - cut, h - 3),
            QPointF(cut, h - 3),
            QPointF(3, h / 2),
        ])

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor("#122052"))
        grad.setColorAt(1.0, QColor("#0a1234"))

        # Dış parlama
        p.setPen(QPen(QColor(56, 189, 248, 55), 6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolygon(poly)

        # Ana dolgu ve parlak kenar
        p.setPen(QPen(QColor("#38bdf8"), 2.0))
        p.setBrush(grad)
        p.drawPolygon(poly)

        # Soru metni
        p.setPen(QColor("#f8fafc"))
        p.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        text_rect = QRectF(cut + 12, 10, w - 2 * (cut + 12), h - 20)
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._text)


class HexOptionButton(QWidget):
    """Ekran görüntüsündeki altıgen neon A/B/C/D seçenek butonu."""

    clicked_option = pyqtSignal(str)

    def __init__(self, letter: str, parent=None):
        super().__init__(parent)
        self.letter = letter
        self._text = ""
        self._enabled = True
        self._hovered = False
        self._mode = "default"  # default | selected | correct | wrong | eliminated
        self.setMinimumHeight(58)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_option(self, text: str, enabled: bool = True, mode: str = "default") -> None:
        self._text = text
        self._enabled = enabled
        self._mode = mode
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.update()

    def set_mode(self, mode: str, enabled: bool = False) -> None:
        self._mode = mode
        self._enabled = enabled
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.update()

    def is_clickable(self) -> bool:
        return self._enabled and self._mode != "eliminated"

    def enterEvent(self, _event) -> None:
        if self.is_clickable():
            self._hovered = True
            self.update()

    def leaveEvent(self, _event) -> None:
        self._hovered = False
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.is_clickable():
            self.clicked_option.emit(self.letter)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cut = min(22.0, h * 0.42)
        poly = QPolygonF([
            QPointF(cut, 3),
            QPointF(w - cut, 3),
            QPointF(w - 3, h / 2),
            QPointF(w - cut, h - 3),
            QPointF(cut, h - 3),
            QPointF(3, h / 2),
        ])

        if self._mode == "correct":
            c1, c2, border, badge = "#16a34a", "#15803d", "#86efac", "#fef08a"
            text_col = "#ffffff"
        elif self._mode == "wrong":
            c1, c2, border, badge = "#dc2626", "#991b1b", "#fca5a5", "#ffffff"
            text_col = "#ffffff"
        elif self._mode == "selected":
            c1, c2, border, badge = "#6d28d9", "#4c1d95", "#c084fc", "#fbbf24"
            text_col = "#ffffff"
        elif self._mode == "eliminated":
            c1, c2, border, badge = "#090f24", "#070b1a", "#1e293b", "#475569"
            text_col = "#475569"
        elif self._hovered and self._enabled:
            c1, c2, border, badge = "#1d4ed8", "#1e3a8a", "#38bdf8", "#fbbf24"
            text_col = "#ffffff"
        else:
            c1, c2, border, badge = "#101c48", "#0a1230", "#2563eb", "#fbbf24"
            text_col = "#f8fafc"

        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor(c1))
        grad.setColorAt(1.0, QColor(c2))

        # Parlama
        bcol = QColor(border)
        p.setPen(QPen(QColor(bcol.red(), bcol.green(), bcol.blue(), 60), 5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolygon(poly)

        # Ana gövde
        p.setPen(QPen(bcol, 1.8))
        p.setBrush(grad)
        p.drawPolygon(poly)

        # Harf (A/B/C/D)
        p.setPen(QColor(badge))
        p.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        p.drawText(QRectF(cut + 4, 0, 30, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignCenter, self.letter)

        # Şık metni
        p.setPen(QColor(text_col))
        p.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        disp = "— Elendi —" if self._mode == "eliminated" else self._text
        p.drawText(
            QRectF(cut + 38, 4, w - (2 * cut + 44), h - 8),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap,
            disp,
        )


class ToastBanner(QLabel):
    """Ekran görüntüsündeki sağ-alt yeşil/kırmızı bildirim bandı."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setVisible(False)
        self.setMinimumHeight(40)

    def show_message(self, text: str, kind: str = "success") -> None:
        if kind == "error":
            bg, border = "rgba(153, 27, 27, 235)", "#f87171"
            prefix = "⚠  "
        elif kind == "info":
            bg, border = "rgba(29, 78, 216, 235)", "#38bdf8"
            prefix = "⏳  "
        else:
            bg, border = "rgba(21, 128, 61, 235)", "#4ade80"
            prefix = "✔  "
        self.setStyleSheet(
            f"background-color: {bg}; border: 1.5px solid {border}; border-radius: 10px;"
            "color: #ffffff; font-weight: 700; font-size: 12px; padding: 6px 14px;"
        )
        self.setText(prefix + text)
        self.setVisible(True)
