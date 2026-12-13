"""Original scalable marks and list delegate for the Orbit desktop window."""

import time
from functools import lru_cache

from PySide6.QtCore import QAbstractListModel, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QWidget

from .rooms import FRONTS, age_text, mission_icon

GOLD, WHITE, FAINT = "#ffda4b", "#f1f4f7", "#9baebb"
GREEN, RED = "#60e2bb", "#ff827b"
CENTER, LEFT = Qt.AlignCenter, Qt.AlignLeft | Qt.AlignVCenter
SHAPES = {
    "flag": [[(5, 21), (5, 3), (19, 3), (16, 8), (19, 13), (5, 13)]],
    "bolt": [[(13, 2), (4, 14), (11, 14), (10, 22), (20, 9), (13, 9), (14, 2)]],
    "arrow": [[(4, 12), (12, 4), (20, 12)], [(6, 18), (12, 12), (18, 18)], [(4, 22), (20, 22)]],
    "data": [
        [(3, 5), (17, 5), (21, 9), (21, 20), (3, 20), (3, 5)],
        [(8, 5), (8, 11), (16, 11), (16, 5)],
        [(8, 16), (16, 16)],
    ],
    "shield": [
        [(4, 5), (12, 2), (20, 5), (20, 12), (17, 18), (12, 22), (7, 18), (4, 12), (4, 5)],
        [(8, 11), (16, 11)],
        [(12, 7), (12, 15)],
    ],
    "pulse": [
        [(2, 12), (6, 12), (9, 5), (14, 19), (17, 12), (22, 12)],
        [(4, 6), (4, 3), (20, 3), (20, 6)],
        [(4, 18), (4, 21), (20, 21), (20, 18)],
    ],
    "diamond": [
        [(12, 2), (22, 12), (12, 22), (2, 12), (12, 2)],
        [(9, 12), (12, 9), (15, 12), (12, 15), (9, 12)],
    ],
    "target": [[(12, 1), (12, 6)], [(1, 12), (6, 12)], [(18, 12), (23, 12)], [(12, 18), (12, 23)]],
    "refresh": [[(20, 3), (20, 9), (14, 9)], [(4, 21), (4, 15), (10, 15)]],
    "search": [[(15, 15), (21, 21)]],
    "join": [[(3, 12), (20, 12)], [(13, 5), (20, 12), (13, 19)]],
    "down": [[(6, 9), (12, 15), (18, 9)]],
    "close": [[(5, 5), (19, 19)], [(5, 19), (19, 5)]],
    "bookmark": [[(5, 3), (19, 3), (19, 21), (12, 16), (5, 21), (5, 3)]],
    "checked": [[(4, 12), (10, 18), (20, 6)]],
    "hide": [[(4, 12), (20, 12)]],
    "clock": [[(12, 6), (12, 12), (16, 14)]],
    "filters": [[(2, 6), (22, 6)], [(2, 17), (22, 17)], [(8, 3), (8, 9)], [(16, 14), (16, 20)]],
}


def poly(pts):
    return QPolygonF([QPointF(x, y) for x, y in pts])


def symbol(p, name, x, y, size, color):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(x, y)
    p.scale(size / 24, size / 24)
    p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if name == "orbit":
        p.translate(12, 12)
        p.rotate(-32)
        p.drawEllipse(QRectF(-8, -8, 16, 16))
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawPolygon(poly([(-12, 1), (12, -4), (6, 2), (-3, 3), (0, 0)]))
        p.drawEllipse(QRectF(-2, 4, 5, 1.5))
    elif name == "refresh":
        p.drawArc(QRectF(3, 3, 18, 18), 23 * 16, 142 * 16)
        p.drawArc(QRectF(3, 3, 18, 18), 203 * 16, 142 * 16)
    elif name in ("target", "clock"):
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        if name == "target":
            p.drawEllipse(QRectF(11, 11, 2, 2))
    elif name == "search":
        p.drawEllipse(QRectF(3, 3, 14, 14))
    for pts in SHAPES.get(name, ()):
        p.drawPolyline(poly(pts))
    p.restore()


def icon(name, color=WHITE):
    px = QPixmap(96, 96)
    px.fill(Qt.transparent)
    with QPainter(px) as p:
        symbol(p, name, 0, 0, 96, color)
    return QIcon(px)


@lru_cache(48)
def font(size, bold=False, family="Segoe UI"):
    f = QFont(family)
    f.setFamilies([family, "Microsoft JhengHei UI", "Microsoft YaHei UI"])
    f.setPixelSize(size)
    if bold:
        f.setWeight(QFont.DemiBold)
    return f


def label(p, text, rect, size, color, bold=False, align=LEFT, family="Segoe UI"):
    f = font(size, bold, family)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(rect, align, QFontMetrics(f).elidedText(text, Qt.ElideRight, int(rect.width())))


def columns(w):
    # Mission takes all extra width. Compact layouts omit the difficulty name.
    age, ping, area, squad = 65, 93, 100, 82
    diff = 150 if w >= 802 else (111 if w >= 736 else 65)
    mission = w - age - ping - area - squad - diff
    return [0, mission, mission + diff, w - age - ping - area, w - age - ping, w - age, w]


class Banner(QWidget):
    def paintEvent(self, _event):
        with QPainter(self) as p:
            w, h = self.width(), self.height()
            grad = QLinearGradient(0, 0, w, 0)
            grad.setColorAt(0, QColor("#222b34"))
            grad.setColorAt(0.52, QColor("#18242e"))
            grad.setColorAt(1, QColor("#111b23"))
            p.fillRect(self.rect(), grad)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(155, 180, 202, 13), 1))
            for i in range(240, w * 2 // 3, 22):
                p.drawLine(i, 0, i, h)
            for j in range(8, h, 22):
                p.drawLine(240, j, w * 2 // 3, j)
            p.save()
            p.translate(w * 0.39, h * 1.42)
            p.rotate(-23)
            for i in range(5):
                p.setPen(QPen(QColor(165, 193, 214, 38 - i * 4), 1))
                p.drawEllipse(QPointF(0, 0), 105 + i * 53, 57 + i * 17)
            p.restore()
            p.setPen(Qt.NoPen)
            for i in range(32):
                p.setBrush(QColor(190, 205, 212, 40 + (i * 41) % 115))
                p.drawEllipse(QPointF(263 + i * 83 % (w // 3), 8 + i * 17 % (h - 16)), 1, 1)
            p.fillRect(0, 0, 192, 3, QColor(GOLD))
            p.setBrush(QColor(GOLD))
            for i in (196, 204, 212):
                p.drawPolygon(poly([(i, 3), (i + 3, 0), (i + 8, 0), (i + 5, 3)]))
            p.fillRect(0, h - 1, w, 1, QColor("#35414c"))
            symbol(p, "orbit", 18, (h - 50) / 2, 50, GOLD)


class RoomModel(QAbstractListModel):
    def __init__(self, t):
        super().__init__()
        self.rows = []
        self.stamp = time.time()
        self.t = t

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self.rows):
            return None
        r, t = self.rows[index.row()], self.t
        if role == Qt.DisplayRole:
            return f"{t.mission(r)} • {t.planet(r['planet'])} • {t.level(r['diff'])}"
        if role == Qt.ToolTipRole:
            return "\n".join(
                filter(
                    None,
                    [
                        self.data(index),
                        t.extra(r),
                        t("Host", "房主") + "  ·  " + t.host(r),
                        t("Estimated relay latency, shared by region.", "延迟是区域中继估值。"),
                        t("Double-click to request a join in Steam.", "双击通过 Steam 加入房间。"),
                    ],
                )
            )

    def replace(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()


class RoomDelegate(QStyledItemDelegate):
    def sizeHint(self, opt, idx):
        return QSize(250, 62)

    def paint(self, p, opt, idx):
        p.save()
        p.translate(opt.rect.topLeft())
        model = idx.model()
        t, r = model.t, model.rows[idx.row()]
        w, h = opt.rect.width(), opt.rect.height()
        _, d, q, a, l, b, end = columns(w)
        selected = opt.state & QStyle.State_Selected
        hover = opt.state & QStyle.State_MouseOver
        p.fillRect(
            0,
            0,
            w,
            h - 2,
            QColor("#34332a")
            if selected
            else QColor("#263744")
            if hover
            else QColor(29, 41, 52, 208)
            if idx.row() % 2 == 0
            else QColor(24, 35, 45, 202),
        )
        if selected:
            p.fillRect(0, 0, 3, h - 2, QColor(GOLD))
            p.setPen(QColor(255, 218, 75, 110))
            p.drawRect(0, 0, w - 1, h - 3)
        p.setRenderHint(QPainter.Antialiasing)
        c = FRONTS.get(r["faction"], FAINT)
        tile = QColor(c)
        tile.setAlpha(20)
        p.setBrush(tile)
        tile.setAlpha(85)
        p.setPen(tile)
        p.drawPolygon(poly([(15, 19), (22, 12), (51, 12), (51, 41), (44, 48), (15, 48)]))
        symbol(p, mission_icon(r), 21, 18, 24, c)
        badge = 45 if r["sos"] else 0
        label(p, t.mission(r), QRectF(63, 6, d - 73 - badge, 24), 15, WHITE, True)
        if badge:
            p.fillRect(d - 49, 10, 37, 18, QColor("#8c343a"))
            label(p, "SOS", QRectF(d - 49, 9, 37, 19), 11, "#ffe1dd", True, CENTER)
        front = t.front(r["faction"]) or "—"
        n = QFontMetrics(font(12, True)).horizontalAdvance(front) + 2
        label(p, front, QRectF(63, 30, n, 22), 12, c, True)
        label(p, " ·  " + t.planet(r["planet"]), QRectF(63 + n, 30, d - 73 - n, 22), 12, FAINT)
        level = r["diff"]
        p.setBrush(QColor("#141d24"))
        level_color = GOLD if level >= 8 else WHITE
        p.setPen(QPen(QColor(level_color), 1))
        p.drawPolygon(
            poly([(d + 7, 18), (d + 25, 18), (d + 25, 37), (d + 20, 42), (d + 2, 42), (d + 2, 23)])
        )
        label(p, str(level or "–"), QRectF(d + 2, 17, 23, 25), 13, level_color, True, CENTER)
        if q - d > 70:
            label(p, t.level(level), QRectF(d + 33, 0, q - d - 39, h - 2), 12, WHITE)
        count, cap = r["members"], r["limit"] or 4
        label(p, f"{count} / {cap}", QRectF(q, 8, 70, 25), 14, WHITE, True)
        for i in range(min(6, cap)):
            p.fillRect(q + i * 12, 38, 9, 4, QColor(GOLD if i < count else "#485660"))
        label(p, t.region(r["region"]), QRectF(a, 0, l - a - 4, h - 2), 13, WHITE)
        ms = r["ping"]
        color = FAINT if ms is None else GREEN if ms < 80 else GOLD if ms < 160 else RED
        for i in range(3):
            lit = ms is not None and (i == 0 or ms < (160 if i == 1 else 80))
            p.fillRect(l + 5 * i, 32 - 4 * i, 3, 4 + 4 * i, QColor(color if lit else "#40505a"))
        label(
            p,
            f"{ms} ms" if ms is not None else "—",
            QRectF(l + 20, 0, b - l - 20, h - 2),
            13,
            color,
            True,
        )
        age = r["age"]
        if age is not None:
            age += max(0, int(time.time() - model.stamp))
        label(p, age_text(age), QRectF(b, 0, end - b - 3, h - 2), 12, FAINT)
        p.restore()


class ColumnHeader(QWidget):
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.setFixedHeight(28)

    def paintEvent(self, _event):
        t = self.view.model().t
        col = columns(self.view.viewport().width())
        col[0] = 15
        headings = [
            t("MISSION  /  PLANET", "任务  /  星球"),
            t("DIFFICULTY", "难度"),
            t("SQUAD", "小队"),
            t("REGION", "区域"),
            t("RELAY", "中继延迟"),
            t("AGE", "房龄"),
        ]
        with QPainter(self) as p:
            for i, name in enumerate(headings):
                label(p, name, QRectF(col[i], 0, col[i + 1] - col[i], 26), 11, FAINT, True)
