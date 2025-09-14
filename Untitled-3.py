# -*- coding: utf-8 -*-

import sys
import math

from PyQt6.QtCore import Qt, QPointF, QRectF, QSize
from PyQt6.QtGui import QPainter, QPen, QColor, QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QGroupBox, QLabel, QPushButton,
    QGridLayout, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QSpinBox, QTextEdit, QDial, QSizePolicy
)

# ===== Palette & constants =====
APP_BG  = "#ffffff"
TEXT    = "#121212"
BROWN_H = "#ac7356"
GREEN   = "#0faa04"
RED     = "#ba3b3f"
ORANGE  = "#ffa31a"
FOOTER  = "#16b36b"
LCD_GRN = "#7afc6b"
NARROW_W = 220

# Typography & spacing
FONT_S  = 11
FONT_M  = 13
FONT_L  = 13
KEY_W   = 160
ROW_GAP = 2
BTN_PADV, BTN_PADH = 6, 12

# Drawing helpers
NEEDLE_RED = QColor(228, 36, 36)
TICK_COL   = QColor(30, 30, 30)

# === HalfGauge: đồng hồ bán nguyệt (hàng trên: inverted=True; hàng dưới: False) ===
class HalfGauge(QWidget):
    def __init__(self, minv, maxv, labels, *, inverted=False, center_text="", value=0, parent=None):
        super().__init__(parent)
        self.minv = float(minv)
        self.maxv = float(maxv)
        self.labels = list(labels)
        self.inverted = inverted          # True = vòm úp (tâm ở trên); False = vòm ngửa (tâm ở dưới)
        self.center_text = center_text    # MP1/MP2
        self.value = float(value)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(300, 170)

    def sizeHint(self) -> QSize:
        return QSize(360, 200)

    def _value_to_angle(self, v: float) -> float:
        """Map giá trị -> góc 180..0 (trái→phải)."""
        t = 0.0 if self.maxv == self.minv else (v - self.minv) / (self.maxv - self.minv)
        return 180.0 * (1.0 - max(0.0, min(1.0, t)))

    def paintEvent(self, _evt):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # vùng vẽ
        r = self.rect().adjusted(16, 8, -16, -8)
        w, h = r.width(), r.height()

        # bán kính & tâm cho nửa hình tròn
        radius = min(w/2.0 - 8, h - 24)
        cx = r.center().x()
        cy = (r.top() + 18) if self.inverted else (r.bottom() - 18)
        sign = 1 if self.inverted else -1  # đảo chiều sin để lật vòm

        def pt(angle_deg, rad=radius):
            a = math.radians(angle_deg)
            return QPointF(cx + rad * math.cos(a), cy + sign * rad * math.sin(a))

        # ---- vạch chia ----
        pen_tick = QPen(QColor("#222")); pen_tick.setWidth(2)
        p.setPen(pen_tick)
        for deg in range(0, 181, 10):
            outer = pt(deg, radius)
            inner = pt(deg, radius - (14 if deg % 30 == 0 else 8))
            p.drawLine(inner, outer)

        # ---- số ----
        p.setFont(QFont("", 10, QFont.Weight.DemiBold))
        for v in self.labels:
            ang = self._value_to_angle(v)
            pos = pt(ang, radius - 28)
            bw = 28; bh = 18
            p.drawText(QRectF(pos.x()-bw/2, pos.y()-bh/2, bw, bh),
                       Qt.AlignmentFlag.AlignCenter, str(v))

        # nhãn MP1/MP2 đặt gần núm tròn (trụ kim)
        if self.center_text:
            p.setFont(QFont("", 11, QFont.Weight.Black))
            pivot = QPointF(cx, cy)
            voffset = -22 if not self.inverted else 14
            p.drawText(QRectF(pivot.x()-24, pivot.y()+voffset-10, 48, 20),
                       Qt.AlignmentFlag.AlignCenter, self.center_text)

        # ---- kim đỏ: trụ ở giữa, mũi kim hướng về 0 (mép trái) ----
        x_left  = pt(180).x()
        x_right = pt(0).x()
        y_base  = cy
        pivot = QPointF(cx, y_base)

        # rút ngắn kim để không che số (≈ 1/3 chiều dây cung)
        chord = x_right - x_left
        needle_len = max(28.0, 0.33 * chord)

        tip = QPointF(max(x_left + 8, cx - needle_len), y_base)

        pen_needle = QPen(QColor(210, 38, 38))
        pen_needle.setWidth(6)
        pen_needle.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen_needle)
        p.drawLine(pivot, tip)

        # núm tròn ở trụ giữa
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(210, 38, 38))
        p.drawEllipse(pivot, 7, 7)


class RoundGauge(QWidget):
    """Đồng hồ tròn 0..360°; 0° ở hướng lên, tăng theo chiều kim đồng hồ."""
    def __init__(self, labels=None, parent=None):
        super().__init__(parent)
        self.labels = labels or [0,30,60,90,120,150,180,210,240,270,300,330]
        self.setMinimumSize(260, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self) -> QSize:
        return QSize(280, 280)

    def _pt(self, cx, cy, r, deg):
        rad = math.radians(deg)
        return QPointF(cx + r*math.sin(rad), cy - r*math.cos(rad))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = self.rect().adjusted(12, 12, -12, -12)
        cx, cy = rect.center().x(), rect.center().y()
        radius = min(rect.width(), rect.height())/2 - 10

        # vạch chia & số
        pen_tick = QPen(QColor("#1b1b1b")); pen_tick.setWidth(2)
        p.setPen(pen_tick)
        for d in range(0, 360, 10):
            outer = self._pt(cx, cy, radius, d)
            inner = self._pt(cx, cy, radius - (16 if d % 30 == 0 else 8), d)
            p.drawLine(inner, outer)

        p.setFont(QFont("", 10, QFont.Weight.DemiBold))
        for v in self.labels:
            pos = self._pt(cx, cy, radius - 28, v)
            p.drawText(QRectF(pos.x()-18, pos.y()-10, 36, 20),
                       Qt.AlignmentFlag.AlignCenter, str(v))

        # kim đỏ thẳng lên 0° (rút ngắn để không đè lên số)
        pen_needle = QPen(QColor(210, 38, 38)); pen_needle.setWidth(8)
        pen_needle.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen_needle)
        MARGIN_TO_NUMBERS = 52
        tip = self._pt(cx, cy, radius - MARGIN_TO_NUMBERS, 0)
        p.drawLine(QPointF(cx, cy), tip)

        # núm tròn giữa
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(210, 38, 38))
        p.drawEllipse(QPointF(cx, cy), 8, 8)

        # Ô xanh “0” ngay dưới núm kim (nằm trong mặt đồng hồ)
        pill_w, pill_h = 34, 20
        y_offset = radius * 0.18
        rect0 = QRectF(cx - pill_w/2, cy + y_offset - pill_h/2, pill_w, pill_h)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(LCD_GRN))
        p.drawRoundedRect(rect0, 4, 4)
        p.setPen(QColor(0, 0, 0))
        p.setFont(QFont("", 10, QFont.Weight.DemiBold))
        p.drawText(rect0, Qt.AlignmentFlag.AlignCenter, "0")


class SemiGauge(QWidget):
    """Đồng hồ bán nguyệt kiểu speedometer (UI tĩnh)"""
    def __init__(self, caption="MP1", parent=None):
        super().__init__(parent)
        self.caption = caption
        self.setMinimumHeight(140)

    def paintEvent(self, ev):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        margin = 12
        cx = w/2
        cy = h - 8
        r  = min(w/2 - margin, h - 16)

        # ticks 0..360 mỗi 5°
        for val in range(0, 361, 5):
            phi = math.pi * (1 - val/360)
            if val % 30 == 0: L = 18; thick = 2.6
            elif val % 10 == 0: L = 12; thick = 2.0
            else: L = 7; thick = 1.4
            x1 = cx + (r - L) * math.cos(phi)
            y1 = cy - (r - L) * math.sin(phi)
            x2 = cx + r * math.cos(phi)
            y2 = cy - r * math.sin(phi)
            p.setPen(QPen(TICK_COL, thick))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            if val % 60 == 0:
                tx = cx + (r - 36) * math.cos(phi)
                ty = cy - (r - 36) * math.sin(phi)
                p.setPen(TICK_COL)
                f = QFont(); f.setPointSize(9); f.setBold(True)
                p.setFont(f)
                p.drawText(QRectF(tx-16, ty-10, 32, 20), Qt.AlignmentFlag.AlignCenter, str(val))

        # nhãn "MP1/MP2"
        f = QFont(); f.setPointSize(11); f.setBold(True)
        p.setFont(f); p.setPen(TICK_COL)
        p.drawText(QRectF(0, 22, w, 22), Qt.AlignmentFlag.AlignHCenter, self.caption)

        # thanh đỏ trang trí
        p.setPen(QPen(NEEDLE_RED, 6, cap=Qt.PenCapStyle.RoundCap))
        y_bar = cy - r + 18
        p.drawLine(QPointF(cx - r + 30, y_bar), QPointF(cx + r - 30, y_bar))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(NEEDLE_RED)
        p.drawEllipse(QPointF(cx - r + 30, y_bar), 6.5, 6.5)


class FullGauge(QWidget):
    """Đồng hồ tròn 360° (UI tĩnh) cho 'Độ lệch pha'"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)

    def paintEvent(self, ev):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        margin = 18
        cx, cy = w/2, h/2 + 6
        r = min(w, h)/2 - margin

        for deg in range(0, 360, 5):
            phi = math.radians(-deg + 90)  # 0° ở trên
            if deg % 30 == 0: L = 18; thick = 2.6
            elif deg % 10 == 0: L = 12; thick = 2.0
            else: L = 7; thick = 1.4
            x1 = cx + (r - L) * math.cos(phi)
            y1 = cy + (r - L) * math.sin(phi)
            x2 = cx + r * math.cos(phi)
            y2 = cy + r * math.sin(phi)
            p.setPen(QPen(TICK_COL, thick))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            if deg % 30 == 0:
                tx = cx + (r - 34) * math.cos(phi)
                ty = cy + (r - 34) * math.sin(phi)
                p.setPen(TICK_COL)
                f = QFont(); f.setPointSize(9); f.setBold(True)
                p.setFont(f)
                p.drawText(QRectF(tx-16, ty-10, 32, 20), Qt.AlignmentFlag.AlignCenter, str(deg if deg else 0))

        # kim đỏ hướng 0°
        p.setPen(QPen(NEEDLE_RED, 5, cap=Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(cx, cy), QPointF(cx, cy - r + 26))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(NEEDLE_RED)
        p.drawEllipse(QPointF(cx, cy), 8, 8)


def set_expand(w):
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return w

def pill(text, bg=GREEN, fs=FONT_M, padv=4, padh=8, weight=700):
    lab = QLabel(text)
    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lab.setStyleSheet(
        f"QLabel{{background:{bg}; color:#fff; border-radius:8px; "
        f"padding:{padv}px {padh}px; font-weight:{weight}; font-size:{fs}px;}}"
    )
    lab.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return lab

def soft(text, fs=FONT_L):
    btn = QPushButton(text)
    btn.setStyleSheet(
        "QPushButton{"
        f"background:{ORANGE}; color:#fff; border:none; border-radius:8px; "
        f"padding:{BTN_PADV}px {BTN_PADH}px; font-weight:700; font-size:{fs}px;}}"
    )
    btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return btn

def solid(text, color=GREEN, fs=FONT_L):
    btn = QPushButton(text)
    btn.setStyleSheet(
        "QPushButton{"
        f"background:{color}; color:#fff; border:none; border-radius:8px; "
        f"padding:{BTN_PADV+2}px {BTN_PADH+2}px; font-weight:700; font-size:{fs}px;}}"
    )
    btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return btn

def white_btn(text, fs=FONT_L):
    btn = QPushButton(text)
    btn.setStyleSheet(f"""
        QPushButton {{
            background: #ffffff; color: {TEXT};
            border: 1px solid #cfd3d8; border-radius: 8px;
            padding: {BTN_PADV}px {BTN_PADH}px; font-weight: 700; font-size: {fs}px;
        }}
        QPushButton:hover {{ background: #f5f5f5; }}
        QPushButton:pressed {{ background: #eeeeee; }}
    """)
    btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return btn

def apply_solid_style(btn, color, fs=FONT_L):
    btn.setStyleSheet(
        "QPushButton{"
        f"background:{color}; color:#fff; border:none; border-radius:8px; "
        f"padding:{BTN_PADV+2}px {BTN_PADH+2}px; font-weight:700; font-size:{fs}px;}}"
    )

def set_pill_status(label: QLabel, text: str, bg: str) -> None:
    label.setText(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet(
        f"QLabel{{background:{bg}; color:#fff; border-radius:8px; "
        "padding:6px 10px; font-weight:700;}}"
    )
    label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

def kv(label, value="", fs=FONT_S, key_bold=True, key_w=KEY_W, row_gap=ROW_GAP):
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, row_gap)
    k = QLabel(label)
    k.setFixedWidth(key_w)
    k.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
    k.setStyleSheet(
        f"color:{TEXT}; font-size:{fs}px; font-weight:{700 if key_bold else 400};"
    )
    v = QLabel(value)
    v.setAlignment(Qt.AlignmentFlag.AlignCenter)
    v.setStyleSheet(f"color:{TEXT}; font-size:{fs}px; font-weight:700;")
    w = QWidget(); w.setLayout(row)
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    row.addWidget(k); row.addWidget(v)
    return w

def group(title):
    gb = QGroupBox(title)
    gb.setStyleSheet(
    f"QGroupBox{{background:{APP_BG}; color:{TEXT}; border:2px solid {GREEN}; "
    "border-radius:8px; margin-top:18px; font-weight:600;}}"
    "QGroupBox::title{ subcontrol-origin: margin; left:10px; padding:0 4px; "
    f"font-size:{FONT_L}px; font-weight:800; }}")
    gb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return gb

def sub_card(title):
    card = QGroupBox()
    card.setStyleSheet("QGroupBox{background:#fff; border:1px solid #cfd3d8; border-radius:8px; padding:0;}")
    v = QVBoxLayout(card); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
    head = QLabel(title)
    head.setAlignment(Qt.AlignmentFlag.AlignCenter)
    head.setStyleSheet(
        f"QLabel{{background:{BROWN_H}; color:white; padding:6px; font-weight:800; "
        "border-top-left-radius:8px; border-top-right-radius:8px;}}"
    )
    v.addWidget(head)
    body = QWidget(); body_l = QVBoxLayout(body); body_l.setContentsMargins(8, 8, 8, 8); body_l.setSpacing(8)
    v.addWidget(body, 1)
    card.body = body_l
    return card

def black_header_block(title):
    box = QWidget()
    v = QVBoxLayout(box); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
    head = QLabel(title); head.setAlignment(Qt.AlignmentFlag.AlignCenter)
    head.setStyleSheet(
        "QLabel{background:#000; color:#fff; padding:8px; border:2px solid #000; border-bottom:none;"
        "border-top-left-radius:8px; border-top-right-radius:8px; font-weight:800;}"
    )
    body = QGroupBox()
    body.setStyleSheet(
        f"QGroupBox{{background:{APP_BG}; color:{TEXT}; border:2px solid #000; border-top:none; "
        "border-bottom-left-radius:8px; border-bottom-right-radius:8px; padding:10px;}}"
    )
    inner = QVBoxLayout(body); inner.setContentsMargins(10, 10, 10, 10); inner.setSpacing(8)
    v.addWidget(head); v.addWidget(body, 1)
    box.inner = inner
    return box

def lcd(text="0.0"):
    lab = QLabel(text)
    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lab.setStyleSheet(
        f"QLabel{{background:{LCD_GRN}; color:#000; border-radius:4px; padding:2px 6px; font-weight:800;}}"
    )
    return lab

# ===== Blocks =====
def make_source_panel():
    gb = group("Nguồn điện lưới 3 pha")
    g = QVBoxLayout(gb); g.setSpacing(6)
    for k, val in [("Điện áp:", "380V"), ("Dòng điện:", "0.0 A"), ("Tần số:", "50Hz"), ("Công suất:", "0.0 W")]:
        g.addWidget(kv(k, val))

    st_row = QHBoxLayout(); st_row.setContentsMargins(0, 0, 0, 0); st_row.setSpacing(8)
    st_row.addWidget(QLabel("Trạng thái:"))
    st_pill = pill("BẬT", GREEN); st_pill.setFixedWidth(90)
    st_row.addWidget(st_pill, 0); st_row.addStretch(1)
    st_w = QWidget(); st_w.setLayout(st_row); g.addWidget(st_w)

    g.addStretch(1)
    on_btn, off_btn = solid("BẬT", GREEN), solid("TẮT", RED)
    on_btn.setMinimumHeight(40); off_btn.setMinimumHeight(40)
    btn_col = QVBoxLayout(); btn_col.setContentsMargins(16, 0, 16, 10); btn_col.setSpacing(10)
    btn_col.addWidget(on_btn); btn_col.addWidget(off_btn)
    btn_wrap = QWidget(); btn_wrap.setLayout(btn_col); g.addWidget(btn_wrap)

    def set_status(is_on: bool) -> None:
        set_pill_status(st_pill, "BẬT" if is_on else "TẮT", GREEN if is_on else RED)
    on_btn.clicked.connect(lambda: set_status(True))
    off_btn.clicked.connect(lambda: set_status(False))
    return gb

def big_status(text="TẮT", bg=RED):
    lab = QLabel(text); lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lab.setStyleSheet(f"QLabel{{background:{bg}; color:#fff; border-radius:10px; padding:6px; font-weight:800;}}")
    lab.setMinimumHeight(64)
    lab.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return lab

def make_generator_panel(title):
    gb = group(title)
    g = QVBoxLayout(gb); g.setSpacing(6)

    for k, val in [
        ("Điện áp kích từ:", "-0.1 V"),
        ("Điện áp V1:", "0 V"),
        ("Điện áp V2:", "0 V"),
        ("Điện áp V3:", "0 V"),
        ("Tần số F1:", "0 Hz"),
        ("Tần số F2:", "0 Hz"),
        ("Tần số F3:", "0 Hz"),
        ("Dòng điện:", "0.0 A"),
    ]:
        g.addWidget(kv(k, val))

    rows_grid = QGridLayout()
    rows_grid.setContentsMargins(0, 0, 0, 0)
    rows_grid.setHorizontalSpacing(8)
    rows_grid.setVerticalSpacing(2)

    def add_pill_row(r, label_text, pill_text, pill_color):
        lbl = QLabel(label_text)
        lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        lbl.setStyleSheet(f"color:{TEXT}; font-size:{FONT_S}px; font-weight:700;")
        p = pill(pill_text, pill_color, fs=FONT_M)
        rows_grid.addWidget(lbl, r, 0)
        rows_grid.addWidget(p,   r, 1)

    add_pill_row(0, "Trình tự pha:", "+",     GREEN)
    add_pill_row(1, "Cảnh báo:",     "Không", GREEN)
    add_pill_row(2, "Quạt phụ trợ:", "Tắt",   RED)

    rows_wrap = QWidget(); rows_wrap.setLayout(rows_grid); g.addWidget(rows_wrap)

    g.addWidget(soft("Kích từ"))
    g.addWidget(soft("Kiểm tra đồng bộ"))

    bottom = QGridLayout()
    bottom.setContentsMargins(0, 6, 0, 0)
    bottom.setHorizontalSpacing(6)
    bottom.setVerticalSpacing(6)
    bottom.setColumnStretch(0, 1)
    bottom.setColumnStretch(1, 2)

    btn_on, btn_off = solid("BẬT", GREEN), solid("TẮT", RED)
    btn_on.setMinimumHeight(44); btn_off.setMinimumHeight(44)
    btn_on.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    btn_off.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    status_btn = QPushButton("TẮT")
    apply_solid_style(status_btn, RED)
    status_btn.setEnabled(False)
    status_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    bottom.addWidget(btn_on,  0, 0)
    bottom.addWidget(btn_off, 1, 0)
    bottom.addWidget(status_btn, 0, 1, 2, 1)

    def set_status(is_on: bool):
        status_btn.setText("BẬT" if is_on else "TẮT")
        apply_solid_style(status_btn, GREEN if is_on else RED)

    btn_on.clicked.connect(lambda: set_status(True))
    btn_off.clicked.connect(lambda: set_status(False))
    g.addLayout(bottom)
    return gb

def make_output_panel():
    gb = group("Đầu ra hòa đồng bộ")
    grid = QGridLayout(gb); grid.setHorizontalSpacing(12); grid.setVerticalSpacing(8)

    # Cột 1: Điều khiển hòa đồng bộ
    ctl = sub_card("Điều khiển hòa đồng bộ")
    cv  = QVBoxLayout(); cv.setContentsMargins(0, 0, 0, 0); cv.setSpacing(2)

    def row_pill(lbl: str, text: str, color: str):
        h = QHBoxLayout(); h.setContentsMargins(0, 0, 0, 0)
        k = QLabel(lbl); k.setFixedWidth(KEY_W)
        k.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        k.setStyleSheet(f"color:{TEXT}; font-size:{FONT_S}px; font-weight:700;")
        p = pill(text, color, fs=FONT_M)
        p.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        h.addWidget(k); h.addWidget(p, 1)
        w = QWidget(); w.setLayout(h); return w

    for _lbl, _txt, _clr in [
        ("Máy phát số 1:", "Đóng", RED),
        ("Máy phát số 2:", "Đóng", RED),
        ("Chế độ hòa đồng bộ:", "Tự động", GREEN),
    ]:
        cv.addWidget(row_pill(_lbl, _txt, _clr))

    cv.addWidget(kv("Điện áp hòa đồng bộ:",  "5.2V", fs=FONT_S))
    cv.addWidget(kv("Dòng điện hòa đồng bộ:", "3A",  fs=FONT_S))
    cv.addWidget(kv("Tần số hòa đồng bộ:",    "60Hz",fs=FONT_S))
    cv.addWidget(kv("Công suất hòa đồng bộ:", "350W",fs=FONT_S))

    big = solid("CHƯA HÒA ĐỒNG BỘ", RED, fs=FONT_L+1); big.setMinimumHeight(70)
    cv.addWidget(big)
    for t in ("Ngắt tải", "KHÔNG KIỂM TRA", "CHƯA ĐỦ ĐIỀU KIỆN", "NGẮT ĐỒNG BỘ"):
        cv.addWidget(solid(t, RED, fs=FONT_L))
    ctl.body.addLayout(cv)

    # Cột 2: Tham số tải
    load = sub_card("Tham số tải")
    load.body.setContentsMargins(8, 2, 8, 8); load.body.setSpacing(4)
    load_v = QVBoxLayout(); load_v.setContentsMargins(0, 0, 0, 0); load_v.setSpacing(6)

    def result_box():
        ed = QLineEdit("0")
        ed.setReadOnly(True)
        ed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ed.setMinimumHeight(28)
        ed.setFixedWidth(120)
        ed.setStyleSheet("QLineEdit{background:#ffffff; border:1px solid #cfd3d8; border-radius:6px; padding:3px 6px;}")
        return ed

    lg = QGridLayout(); lg.setVerticalSpacing(16); lg.setHorizontalSpacing(14)
    for i, name in enumerate(["Tải T1", "Tải T2", "Tải T3"]):
        lbl = QLabel(name); lbl.setStyleSheet(f"font-weight:700; font-size:{FONT_M}px;")
        lg.addWidget(lbl, i, 0, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        lg.addWidget(result_box(), i, 1, Qt.AlignmentFlag.AlignVCenter)

    grid_wrap = QWidget(); grid_wrap.setLayout(lg)
    grid_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    load_v.addWidget(grid_wrap, 0, Qt.AlignmentFlag.AlignTop)
    load_v.addStretch(1)

    load_v.addWidget(solid("Kết nối tải vào máy phát 1", GREEN))
    load_v.addWidget(solid("Ngắt kết nối tải máy phát 1", RED))
    load_v.addWidget(solid("Kết nối tải máy phát 2", GREEN))
    load_v.addWidget(solid("Ngắt kết nối tải máy phát 2", RED))
    load.body.addLayout(load_v)

    # Cột 3: Cảnh báo
    warn = sub_card("Cảnh báo")
    wv = QVBoxLayout(); wv.setContentsMargins(0, 0, 0, 0); wv.setSpacing(6)
    for t in ["Kích từ: Bình thường", "Trình tự pha: Đúng", "Mất pha: Không",
              "Ngược pha: Không", "Quá tải: Không", "Ngắn mạch: Không"]:
        wv.addWidget(pill(t, GREEN, fs=FONT_M))
    warn_wrap = QWidget(); warn_wrap.setLayout(wv)
    warn_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    warn.body.addWidget(warn_wrap, 0, Qt.AlignmentFlag.AlignTop)
    warn.body.addStretch(1)

    grid.addWidget(ctl, 0, 0)
    grid.addWidget(load, 0, 1)
    grid.addWidget(warn, 0, 2)
    return gb

def make_db_panel():
    box = black_header_block("Quản lý cơ sở dữ liệu"); v = box.inner
    r = QHBoxLayout(); r.addWidget(QLabel("Vị trí lưu trữ:")); r.addWidget(QComboBox()); v.addLayout(r)
    r2 = QHBoxLayout(); r2.addWidget(QLabel("Dung lượng(MB):")); r2.addWidget(QLineEdit("1024")); v.addLayout(r2)
    r3 = QHBoxLayout(); r3.addWidget(QLabel("Tự động sao lưu:")); cb = QComboBox(); cb.addItems(["Mỗi ngày","Mỗi tuần","Mỗi tháng"]); r3.addWidget(cb); v.addLayout(r3)
    v.addWidget(white_btn("Lưu thiết lập"))
    r4 = QHBoxLayout(); r4.addWidget(QLabel("Mật khẩu cũ:")); r4.addWidget(QLineEdit()); v.addLayout(r4)
    r5 = QHBoxLayout(); r5.addWidget(QLabel("Mật khẩu mới:")); r5.addWidget(QLineEdit()); v.addLayout(r5)
    v.addWidget(white_btn("Thiết lập mật khẩu"))
    v.addWidget(solid("Phân tích dữ liệu", GREEN))
    return box

def make_conditions_panel():
    container = group("Điều kiện hòa đồng bộ")
    main = QHBoxLayout(container); main.setSpacing(10)

    # --- helper dựng 1 cột gồm 2 đồng hồ bán nguyệt ---
    def column_card(title, maxv, labels, mp1="MP1", mp2="MP2"):
        card = sub_card(title)
        # Đồng hồ trên: NGƯỢC (vòm úp)
        g1 = HalfGauge(0, maxv, labels, center_text=mp1, inverted=True, value=0)
        card.body.addWidget(g1)
        # Nhãn LCD giữa hai đồng hồ
        card.body.addWidget(lcd("0.0"), 0, Qt.AlignmentFlag.AlignHCenter)
        # Đồng hồ dưới: THƯỜNG (vòm ngửa)
        g2 = HalfGauge(0, maxv, labels, center_text=mp2, inverted=False, value=0)
        card.body.addWidget(g2)
        return card

    # Cột 1: Điện áp (0..360)
    vu_labels = [0,60,120,180,240,300,360]
    col_voltage = column_card("Độ lệch điện áp", 360, vu_labels)

    # Cột 2: Tần số (0..80)
    vf_labels = [0,10,20,30,40,50,60,70,80]
    col_freq = column_card("Độ lệch tần số", 80, vf_labels, mp1="MP1", mp2="MP2")

    # Cột 3: Đồng hồ tròn độ lệch pha (0..360°)
    phase = sub_card("Độ lệch pha")
    rg = RoundGauge()                 # kim đứng thẳng ở 0°
    phase.body.addWidget(rg, 1)

    # Cột 4: Ngưỡng an toàn
    safe = sub_card("Ngưỡng an toàn đồng bộ")
    safe.body.setContentsMargins(8, 2, 8, 8); safe.body.setSpacing(4)
    grid = QGridLayout(); grid.setHorizontalSpacing(8); grid.setVerticalSpacing(4)

    def row(r, key, val):
        k = QLabel(key); k.setStyleSheet(f"color:{TEXT}; font-size:{FONT_S}px; font-weight:700;")
        v = QLabel(val); v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setStyleSheet(f"color:{TEXT}; font-size:{FONT_S}px; font-weight:700;")
        grid.addWidget(k, r, 0, Qt.AlignmentFlag.AlignLeft  | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(v, r, 1, Qt.AlignmentFlag.AlignVCenter)

    row(0, "Ngưỡng lệch điện áp:", "0.5V")
    row(1, "Ngưỡng lệch tần số:",  "2Hz")
    row(2, "Ngưỡng lệch pha:",     "5°")
    wrap = QWidget(); wrap.setLayout(grid)
    wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    safe.body.addWidget(wrap, 0, Qt.AlignmentFlag.AlignTop)
    safe.body.addStretch(1)

    # Thêm 4 cột (tỉ trọng 2-2-2-1)
    main.addWidget(col_voltage, 2)
    main.addWidget(col_freq,    2)
    main.addWidget(phase,       2)
    main.addWidget(safe,        1)
    return container


def make_scenario_panel():
    box = black_header_block("Mô phỏng tình huống"); v = box.inner
    v.addWidget(solid("Mất pha máy phát", ORANGE))
    v.addWidget(solid("Quá tải", ORANGE))
    v.addWidget(solid("DỪNG TÌNH HUỐNG", GREEN))
    return box

def make_guide_panel():
    box = black_header_block("Hướng dẫn thí nghiệm"); v = box.inner
    v.addWidget(QLabel("Bài 1: Hòa đồng bộ tự động"))
    v.addWidget(QLabel("Bài 2: Hòa đồng bộ bán tự động"))
    v.addWidget(QLabel("Bài 3: Phân tích dữ liệu hòa đồng bộ"))
    v.addWidget(solid("Bước: tiếp theo \n Nhấn \"ĐÓNG\" nguồn điện lưới 3 pha", ORANGE))
    return box

def make_logs_panel():
    box = black_header_block("Logs"); v = box.inner
    v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
    body = box.findChild(QGroupBox)
    body.setStyleSheet("""
        QGroupBox{
            background:#5e5e5e; color:#ffffff;
            border:2px solid #000; border-top:none;
            border-bottom-left-radius:8px; border-bottom-right-radius:8px; padding:0;
        }
    """)
    filler = QWidget()
    filler.setStyleSheet("background:transparent;")
    filler.setMinimumHeight(180)
    filler.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    v.addWidget(filler)
    return box

# ===== Main window =====
class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Giao diện SCADA (nguồn có trạng thái BẬT/TẮT)")
        self.setStyleSheet(f"QMainWindow, QWidget{{background:{APP_BG}; color:{TEXT};}}")
        central = QWidget(); self.setCentralWidget(central)
        root = QGridLayout(central); root.setContentsMargins(6, 6, 6, 6); root.setHorizontalSpacing(4); root.setVerticalSpacing(8)

        src   = make_source_panel()
        g1    = make_generator_panel("Máy phát điện số 1")
        g2    = make_generator_panel("Máy phát điện số 2")
        out   = make_output_panel()
        src.setFixedWidth(NARROW_W); g1.setFixedWidth(NARROW_W); g2.setFixedWidth(NARROW_W)

        root.setColumnStretch(0, 0); root.setColumnStretch(1, 0); root.setColumnStretch(2, 0)
        root.setColumnStretch(3, 1); root.setColumnStretch(4, 0)

        cond  = make_conditions_panel()
        db    = make_db_panel()
        scen  = make_scenario_panel()
        guide = make_guide_panel()
        logs  = make_logs_panel()

        root.addWidget(src, 0, 0)
        root.addWidget(g1,  0, 1)
        root.addWidget(g2,  0, 2)
        root.addWidget(out, 0, 3)

        col_right = QVBoxLayout()
        col_right.setSpacing(5)
        col_right.setContentsMargins(8, 0, 8, 0)
        col_right.addWidget(db)
        col_right.addWidget(scen)
        col_right.addWidget(guide)
        col_right.addWidget(logs)
        col_right.addStretch(1)
        root.addLayout(col_right, 0, 4, 2, 1)

        root.addWidget(cond, 1, 0, 1, 4)

        footer = QLabel("HỆ THỐNG HÒA ĐỒNG BỘ")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(f"QLabel{{background:{FOOTER}; color:#fff; padding:8px; font-weight:900;}}")
        root.addWidget(footer, 2, 0, 1, 5)

        root.setColumnStretch(0, 1); root.setColumnStretch(1, 1); root.setColumnStretch(2, 1)
        root.setColumnStretch(3, 2); root.setColumnStretch(4, 1)
        root.setRowStretch(0, 3); root.setRowStretch(1, 3); root.setRowStretch(2, 0)
        self.resize(1500, 860)

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet("""
        QLabel, QLineEdit, QComboBox, QSpinBox, QTextEdit { font-weight: 700; }
        QGroupBox::title { font-weight: 700; }
    """)
    w = Main(); w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
