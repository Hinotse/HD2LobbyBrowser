"""Orbit desktop window. No hooks in the game or Steam, no local web server."""

import ctypes
import json
import os
import sys
import time
from ctypes import wintypes as wt
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QProcess, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QKeySequence, QPainter, QShortcut
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QMenu,
    QPushButton,
    QSizeGrip,
    QSizePolicy,
    QStackedWidget,
    QStyledItemDelegate,
    QStyleFactory,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .discovery import PROFILE, ROOT, can_join, core, join_url, read, save
from .rooms import (
    FRONTS,
    LANGS,
    REGIONS,
    SORTS,
    TIMERS,
    Labels,
    filtered,
    options,
    search_terms,
)
from .session import GameSession
from .visuals import (
    FAINT,
    GOLD,
    GREEN,
    RED,
    WHITE,
    Banner,
    ColumnHeader,
    RoomDelegate,
    RoomModel,
    icon,
    symbol,
)

USER32 = ctypes.WinDLL("user32", use_last_error=True)
USER32.RegisterHotKey.argtypes = [wt.HWND, ctypes.c_int, wt.UINT, wt.UINT]
USER32.UnregisterHotKey.argtypes = [wt.HWND, ctypes.c_int]
USER32.GetForegroundWindow.restype = wt.HWND
USER32.SetForegroundWindow.argtypes = [wt.HWND]
USER32.IsWindow.argtypes = [wt.HWND]
HOTKEY_ID = 0x403
CONFIG = PROFILE / "settings.json"


def layout(parent=None, horizontal=False, gap=8, margins=(0, 0, 0, 0)):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setContentsMargins(*margins)
    box.setSpacing(gap)
    return box


def text(content="", name=""):
    lab = QLabel(content)
    lab.setTextFormat(Qt.PlainText)
    lab.setObjectName(name)
    return lab


def button(title, action, name="", mark=None, color=WHITE):
    b = QPushButton(title)
    b.setObjectName(name)
    if mark:
        b.setIcon(icon(mark, color))
        b.setIconSize(QSize(18, 18))
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda _checked=False: action())
    return b


class Combo(QComboBox):
    def __init__(self, choices, value, callback):
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setMaxVisibleItems(15)
        self.setItemDelegate(QStyledItemDelegate(self))
        self.view().setStyleSheet("QListView::item {height:28px; padding:0 6px;}")
        for data, label in choices:
            self.addItem(label, data)
        self.setCurrentIndex(max(0, self.findData(value)))
        self.activated.connect(lambda _i: callback(self.currentData()))

    def paintEvent(self, event):
        super().paintEvent(event)
        with QPainter(self) as p:
            symbol(p, "down", self.width() - 23, (self.height() - 16) / 2, 16, FAINT)

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


class Toggle(QPushButton):
    def __init__(self, title, value, callback):
        super().__init__(title)
        self.setStyleSheet(
            "QPushButton {background:transparent; border:none; text-align:left;"
            "padding:0px 0px 0px 26px; min-height:25px; font-weight:400; font-size:14px;}"
            "QPushButton:hover,QPushButton:focus {color:#ffda4b;}"
        )
        self.setCheckable(True)
        self.setChecked(value)
        self.setCursor(Qt.PointingHandCursor)
        self.toggled.connect(callback)

    def paintEvent(self, event):
        super().paintEvent(event)
        with QPainter(self) as p:
            y = (self.height() - 16) // 2
            p.setPen(QColor(GOLD if self.isChecked() else "#778996"))
            p.setBrush(QColor(GOLD if self.isChecked() else "#14202c"))
            p.drawRoundedRect(1, y, 15, 15, 2, 2)
            if self.isChecked():
                symbol(p, "checked", 1, y + 1, 15, "#121920")


class ShrinkLabel(QLabel):
    def __init__(self, name):
        super().__init__()
        self.setObjectName(name)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumHeight(20)
        self.full = ""

    def show_text(self, message):
        self.full = message
        self.setTextFormat(Qt.PlainText)
        self.setToolTip(message)
        self.setText(self.fontMetrics().elidedText(message, Qt.ElideRight, self.width() - 2))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.show_text(self.full)


class Orbit(QWidget):
    def __init__(self, demo=False, testing=False):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Orbit  •  HD2 Lobby Browser")
        self.setWindowIcon(icon("orbit", GOLD))
        self.setMinimumSize(945, 634)
        self.demo, self.testing = demo, testing
        self.config = {} if demo or testing else read(CONFIG)
        lang = self.config.get("language", "en")
        self.t = Labels(lang if lang in LANGS else "en")
        self.f = options(self.config.get("filters"))
        if not isinstance(self.config.get("presets"), dict):
            self.config["presets"] = {}
        self.data = {}
        self.error = self.detail = ""
        self.started = self.finished_at = self.last_join = 0
        self.notice, self.notice_end = "", 0
        self.pending_scan = False
        self.scanning = False
        self.game = False
        self.game_check = 0
        self.session = None
        self.hotkey = ""
        self.setWindowOpacity(self.opacity_value() / 100)
        self.last_window = None
        self.tray = None
        self.exit_requested = False
        self.model = RoomModel(self.t)
        self.worker = QProcess(self)
        self.worker.finished.connect(self.scanned)
        self.worker.errorOccurred.connect(self.worker_error)
        self.root = layout(self, gap=0, margins=(1, 1, 1, 1))
        self.persist = QTimer(self, singleShot=True, interval=350)
        self.persist.timeout.connect(self.store)
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.tick)
        self.setStyleSheet(Path(__file__).with_name("style.qss").read_text(encoding="utf-8"))
        self.setup_geometry()
        if not testing:
            self.register()
        self.build()
        for key, callback in (
            ("Escape", self.conceal),
            ("F5", self.refresh),
            ("Ctrl+F", self.focus_search),
            ("Ctrl+R", self.refresh),
        ):
            QShortcut(QKeySequence(key), self, activated=callback)
        if not testing:
            self.setup_tray()
            self.timer.start()
            QTimer.singleShot(100, self.initial_scan)

    def initial_scan(self):
        if self.isVisible() and not self.scanning and not self.finished_at:
            self.refresh()

    def setup_geometry(self):
        area = (
            QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        ).availableGeometry()
        self.resize(min(1184, area.width() - 40), min(764, area.height() - 32))
        self.move(area.center() - self.rect().center())

    def build(self):
        t, f = self.t, self.f
        self.model.t = t
        if self.root.count():
            old = self.root.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        self.panel = QWidget()
        self.root.addWidget(self.panel)
        main = layout(self.panel, gap=0)
        self.banner = Banner()
        self.banner.setFixedHeight(76)
        main.addWidget(self.banner)
        header = layout(self.banner, True, 12, (81, 0, 16, 0))
        titles = layout(gap=1)
        titles.addStretch()
        titles.addWidget(text("ORBIT    /    HELLDIVERS 2", "eyebrow"))
        titles.addWidget(text(t("LOBBY BROWSER", "大厅浏览器"), "title"))
        titles.addStretch()
        header.addLayout(titles)
        header.addStretch()
        self.live = text("", "label")
        header.addWidget(self.live)
        header.addSpacing(8)
        self.preset = button(t(" Presets", " 预设"), self.presets, mark="bookmark")
        header.addWidget(self.preset)
        languages = Combo(list(zip(LANGS, ("EN", "繁中", "简中"), strict=True)), t.language, self.language)
        languages.setFixedWidth(86)
        languages.setToolTip("Language   /   語言   /   语言")
        header.addWidget(languages)
        hide_key = self.hotkey or ("Esc" if self.testing else t("Tray", "托盘"))
        hide = button(hide_key + "   " + t("Hide", "隐藏"), self.conceal, "ghost", "hide")
        hide.setToolTip(
            t("Hide to tray. Press the shortcut again to return.", "隐藏到托盘，再按快捷键显示。")
        )
        header.addWidget(hide)
        quit_btn = button("", self.close, "quit", "close")
        quit_btn.setFixedWidth(34)
        quit_btn.setToolTip(t("Quit Orbit", "退出 Orbit"))
        quit_btn.setAccessibleName(quit_btn.toolTip())
        header.addWidget(quit_btn)
        body = layout(horizontal=True, gap=0)
        main.addLayout(body, 1)
        self.sidebar(body)
        center = layout(gap=0, margins=(20, 17, 18, 9))
        body.addLayout(center, 1)
        toolbar = layout(horizontal=True, gap=10)
        center.addLayout(toolbar)
        self.search = QLineEdit(f["search"])
        self.search.setMaxLength(100)
        self.search.setMinimumWidth(170)
        self.search.setFixedHeight(39)
        self.search.setPlaceholderText(t("Find a mission, planet or host…", "搜索任务、星球或房主…"))
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("search", FAINT), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(lambda v: self.change("search", v))
        self.search.returnPressed.connect(self.focus_list)
        toolbar.addWidget(self.search, 1)
        auto = Combo(
            [
                (i, t(f"Auto · {i}s", f"自动 · {i}秒") if i else t("Auto off", "手动刷新"))
                for i in TIMERS
            ],
            f["timer"],
            lambda v: self.change("timer", v),
        )
        auto.setFixedSize(122, 39)
        auto.setToolTip(
            t(
                "Refresh automatically while visible. Scans never overlap.",
                "仅在显示时自动刷新，不会同时进行多次搜索。",
            )
        )
        toolbar.addWidget(auto)
        self.refresh_btn = button(t(" Refresh", " 刷新"), self.refresh, mark="refresh", color=GOLD)
        self.refresh_btn.setFixedSize(116, 39)
        self.refresh_btn.setToolTip("F5")
        toolbar.addWidget(self.refresh_btn)
        info = layout(horizontal=True, gap=10)
        center.addSpacing(10)
        center.addLayout(info)
        self.count = text("", "summary")
        info.addWidget(self.count)
        self.status = ShrinkLabel("dim")
        info.addWidget(self.status, 1)
        info.addWidget(text(t("Sort by", "排序"), "dim"))
        sorts = [
            t("Best match", "最佳匹配"),
            t("Newest", "最新创建"),
            t("Lowest relay", "最低延迟"),
            t("Hardest", "最高难度"),
            t("Most slots", "最多空位"),
            t("SOS first", "SOS 优先"),
        ]
        sort = Combo(list(zip(SORTS, sorts, strict=True)), f["sort"], lambda v: self.change("sort", v))
        sort.setFixedWidth(139)
        info.addWidget(sort)
        self.view = QListView()
        self.view.setObjectName("rooms")
        self.view.setUniformItemSizes(True)
        self.view.setModel(self.model)
        self.view.setItemDelegate(RoomDelegate(self.view))
        self.view.setMouseTracking(True)
        self.view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.view.setCursor(Qt.PointingHandCursor)
        self.view.selectionModel().currentChanged.connect(self.selection)
        self.view.doubleClicked.connect(self.join)
        self.view.installEventFilter(self)
        self.head = ColumnHeader(self.view)
        self.head.setToolTip(
            t(
                "Relay is a regional estimate. Age is time since lobby creation.",
                "中继延迟是区域估值。房龄是房间建立至今的时间。",
            )
        )
        center.addSpacing(4)
        center.addWidget(self.head)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.view)
        self.empty = QWidget()
        self.pages.addWidget(self.empty)
        center.addWidget(self.pages, 1)
        blank = layout(self.empty, gap=10)
        blank.addStretch()
        mark = text()
        mark.setPixmap(icon("orbit", GOLD).pixmap(60, 60))
        blank.addWidget(mark, 0, Qt.AlignCenter)
        self.empty_title = text("", "section")
        self.empty_note = text("", "dim")
        self.empty_note.setWordWrap(True)
        self.empty_note.setAlignment(Qt.AlignCenter)
        self.empty_note.setMaximumWidth(520)
        blank.addWidget(self.empty_title, 0, Qt.AlignCenter)
        blank.addWidget(self.empty_note, 0, Qt.AlignCenter)
        self.retry = button(t("Try again", "重试"), self.again)
        blank.addWidget(self.retry, 0, Qt.AlignCenter)
        blank.addStretch()
        foot = QWidget()
        foot.setObjectName("foot")
        foot.setFixedHeight(76)
        main.addWidget(foot)
        wrap = layout(foot, True, 16, (20, 0, 0, 0))
        route = layout(gap=2)
        route.addStretch()
        self.hk = text("", "relay")
        route.addWidget(self.hk)
        route.addWidget(text(t("Regional estimate · not host ping", "区域估值，非房主延迟"), "dim"))
        route.addStretch()
        wrap.addLayout(route)
        wrap.addSpacing(19)
        chosen = layout(gap=2)
        chosen.addStretch()
        self.room = ShrinkLabel("summary")
        self.more = ShrinkLabel("dim")
        chosen.addWidget(self.room)
        chosen.addWidget(self.more)
        chosen.addStretch()
        wrap.addLayout(chosen, 1)
        self.join_btn = button(t(" Join squad", " 加入小队"), self.join, "join", "join", "#131b23")
        self.join_btn.setFixedSize(164, 42)
        wrap.addWidget(self.join_btn)
        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)
        wrap.addWidget(grip, 0, Qt.AlignBottom)
        self.banner.installEventFilter(self)
        for item in self.banner.findChildren(QLabel):
            item.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.render_list()
        self.tick()

    def sidebar(self, body):
        t, f = self.t, self.f
        side = QWidget()
        side.setObjectName("side")
        side.setFixedWidth(230)
        body.addWidget(side)
        box = layout(side, gap=0, margins=(18, 14, 18, 12))
        top = layout(horizontal=True)
        box.addLayout(top)
        top.addWidget(text(t("Filters", "筛选条件"), "section"))
        top.addStretch()
        top.addWidget(button(t("Reset", "重置"), self.reset, "reset"))
        box.addStretch(1)

        def group(title):
            box.addSpacing(7)
            box.addWidget(text(title, "label"))
            box.addSpacing(6)

        def menu(k, choices):
            w = Combo(choices, f[k], lambda v: self.change(k, v))
            box.addWidget(w)
            box.addStretch(2)
            return w

        group(t("REGION", "区域"))
        region = menu(
            "region",
            [("first", t("Asia first", "亚洲优先")), ("all", t("All regions", "全部区域"))]
            + [(k, t.region(k)) for k in REGIONS[2:]],
        )
        region.setToolTip(
            t(
                "Asia first ranks Asian rooms first. Steam does not report a host city.",
                "亚洲优先会把亚洲区房间排在前面。Steam 不提供房主城市。",
            )
        )
        group(t("FACTION", "阵营"))
        menu("faction", [("", t("All factions", "全部阵营"))] + [(k, t.front(k)) for k in FRONTS])
        group(t("PLANET", "星球"))
        planets = [(None, t("Active planets", "活跃星球"))]
        planets.extend(sorted([(i, t.planet(i)) for i in core.PLANET_NAME], key=lambda pair: pair[1]))
        planet_box = menu("planet", planets)
        self.planet_box = planet_box
        self.order_planets()
        planet_box.view().setMinimumWidth(236)
        planet_box.setToolTip(
            t(
                "Select one planet to search it directly. Type its name to jump.",
                "选择星球将搜索该星球。输入名称可快速定位。",
            )
        )
        group(t("DIFFICULTY", "难度"))
        for start in (1, 6):
            row = layout(horizontal=True, gap=5)
            box.addLayout(row)
            for d in range(start, start + 5):
                b = button(str(d), lambda n=d: self.level(n), "level")
                b.setCheckable(True)
                b.setChecked(d in f["levels"])
                b.setToolTip(t.level(d))
                row.addWidget(b, 1)
            box.addSpacing(5)
        box.addWidget(text(t("No selection includes all levels", "未选择时包含全部难度"), "dim"))
        box.addStretch(3)
        group(t("ROOMS", "房间"))
        for k, label in [
            ("joinable", t("Joinable only", "仅可加入的房间")),
            ("sos", t("SOS only", "仅 SOS 求救")),
            ("steam", t("Steam only", "仅 Steam 房间")),
        ]:
            box.addWidget(Toggle(label, f[k], lambda v, key=k: self.change(key, v)))
            box.addSpacing(4)
        box.addStretch(1)

    def order_planets(self):
        # Prefer planets in the active scan, without changing the current scope.
        if self.f["planet"] is not None or not self.data.get("planets"):
            return
        combo = self.planet_box
        if combo.view().isVisible():
            return
        counts = {}
        for r in self.data["rooms"]:
            counts[r["planet"]] = counts.get(r["planet"], 0) + 1
        combo.clear()
        combo.addItem(self.t("Active planets", "活跃星球"), None)
        for i in sorted(core.PLANET_NAME, key=lambda i: (-counts.get(i, 0), self.t.planet(i))):
            tag = "    ·    " + str(counts[i]) if i in counts else ""
            combo.addItem(self.t.planet(i) + tag, i)

    def change(self, key, value):
        self.f[key] = value
        self.persist.start()
        if key == "planet":
            self.refresh()
        self.render_list()

    def level(self, number):
        levels = set(self.f["levels"])
        self.change("levels", sorted(levels ^ {number}))

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def focus_list(self):
        if self.model.rows:
            self.view.setFocus()

    def language(self, code):
        self.t = Labels(code)
        self.persist.start()
        self.build()
        if self.tray:
            self.tray_menu()

    def set_options(self, f):
        scope_changed = self.f["planet"] != f["planet"]
        self.f = f
        self.persist.start()
        self.build()
        if scope_changed:
            self.refresh()

    def reset(self):
        self.set_options(dict(options(), timer=self.f["timer"]))

    def presets(self):
        t = self.t
        menu = QMenu(self)
        sets = self.config["presets"]
        for i in ("1", "2", "3"):
            item = menu.addAction(t("Load preset ", "套用预设 ") + i)
            item.setEnabled(i in sets)
            item.triggered.connect(lambda checked=False, k=i: self.set_options(options(sets[k])))
        menu.addSeparator()
        for i in ("1", "2", "3"):
            word = (
                t("Replace preset ", "覆盖预设 ") if i in sets else t("Save as preset ", "保存至预设 ")
            )
            menu.addAction(word + i, lambda k=i: self.save_preset(k))
        menu.addSeparator()
        for percent in (100, 95, 88, 80):
            action = menu.addAction(t("Opacity ", "不透明度 ") + str(percent) + "%")
            action.setCheckable(True)
            action.setChecked(percent == self.config.get("opacity", 95))
            action.triggered.connect(lambda checked=False, v=percent: self.opacity(v))
        menu.exec(self.preset.mapToGlobal(QPoint(0, self.preset.height() + 3)))
        menu.deleteLater()

    def opacity_value(self):
        value = self.config.get("opacity", 95)
        return value if value in (100, 95, 88, 80) else 95

    def opacity(self, percent):
        self.config["opacity"] = percent
        self.setWindowOpacity(percent / 100)
        self.store()
        self.update()

    def save_preset(self, slot):
        self.config["presets"][slot] = options(self.f)
        if self.store():
            self.notify(self.t("Saved preset ", "已保存预设 ") + slot)

    def store(self):
        if self.demo or self.testing:
            return True
        self.config.update(filters=self.f, language=self.t.language)
        try:
            save(CONFIG, self.config)
            return True
        except OSError:
            self.notify(self.t("Cannot save preferences", "无法保存设置"))
            return False

    def notify(self, message):
        self.notice, self.notice_end = message, time.monotonic() + 4
        self.status.show_text(message)

    def selected(self):
        idx = self.view.currentIndex()
        if idx.isValid() and 0 <= idx.row() < len(self.model.rows):
            return self.model.rows[idx.row()]

    def render_list(self, keep=False):
        previous = self.selected()
        was_visible = self.view.visualRect(self.view.currentIndex()).intersects(
            self.view.viewport().rect()
        )
        y = self.view.verticalScrollBar().value()
        rows = filtered(self.data.get("rooms", []), self.f)
        self.model.replace(rows)
        t = self.t
        self.count.setText(t(f"{len(rows):,} rooms", f"{len(rows):,} 个房间"))
        self.pages.setCurrentIndex(0 if rows else 1)
        if rows:
            match = (
                next(
                    (i for i, r in enumerate(rows) if previous and previous["lobby"] == r["lobby"]), -1
                )
                if keep
                else -1
            )
            self.view.setCurrentIndex(self.model.index(max(0, match)))
            if keep:
                self.view.verticalScrollBar().setValue(y)
                if match >= 0 and was_visible:
                    self.view.scrollTo(self.view.currentIndex())
            else:
                self.view.scrollToTop()
        else:
            self.blank()
        self.selection()
        self.head.update()

    def blank(self):
        t = self.t
        self.retry.setVisible(not self.scanning)
        retry = self.error or not self.data or not self.data.get("rooms")
        self.retry.setText(t("Try again", "重试") if retry else t("Reset filters", "重置筛选"))
        if self.scanning:
            title = t("Searching Steam…", "正在搜索 Steam…")
            note = t("Checking public rooms and regional relays.", "正在查询公开房间与区域中继延迟。")
        elif self.error:
            title = t("Search unavailable", "无法搜索")
            note = self.error_text()
        elif retry:
            title = t("No public rooms found", "没有找到公开房间")
            note = t("Try another planet or refresh in a moment.", "请选择其他星球或稍后刷新。")
        else:
            title = t("No matching rooms", "没有匹配的房间")
            note = t("Clear a filter or try a different search.", "请移除筛选条件或更改搜索内容。")
        self.empty_title.setText(title)
        self.empty_note.setText(note)
        self.empty_note.setToolTip(self.detail)

    def again(self):
        if self.error or not self.data.get("rooms"):
            self.refresh()
        else:
            self.reset()

    def selection(self, *_):
        t, row = self.t, self.selected()
        self.join_btn.setEnabled(bool(can_join(row)) and not self.demo)
        if not row:
            self.room.show_text(t("Select a room", "请选择房间"))
            self.more.show_text(t("Enter to join   ·   Esc to hide", "回车加入   ·   Esc 隐藏"))
            return
        info = [t.planet(row["planet"]), t.mission(row)]
        self.room.show_text("   /   ".join(info))
        extras = [t.host(row), t.extra(row)]
        if row.get("mine"):
            extras.append(t("Current room", "目前房间"))
        elif not can_join(row):
            extras.append(t("Cannot join", "不可加入"))
        elif not self.game and not self.demo:
            extras.append(t("Start Helldivers 2 to join", "请先启动游戏"))
        else:
            extras.append(t("Double-click or press Enter", "双击或按回车加入"))
        self.more.show_text("   ·   ".join(filter(None, extras)))

    def join(self, idx=None):
        if self.demo or time.monotonic() - self.last_join < 3:
            return
        row = self.selected()
        if idx is not None and idx != self.view.currentIndex():
            return
        if not can_join(row):
            return
        t = self.t
        if time.time() - self.model.stamp > 100 or self.data.get("scope") != self.f["planet"]:
            self.notify(
                t("Refreshing old results. Select again when ready.", "结果已过期，刷新后请重新选择。")
            )
            self.refresh()
            return
        if not core.game_running():
            self.notify(t("Start Helldivers 2 in Steam first", "请先从 Steam 启动游戏"))
            return
        try:
            url = join_url(row, self.data["user"])
            os.startfile(url)
        except (OSError, ValueError, KeyError):
            self.notify(t("Steam could not open this room", "Steam 无法打开房间"))
            return
        self.last_join = time.monotonic()
        self.conceal()

    def refresh(self):
        if self.scanning:
            self.pending_scan = self.scope != self.f["planet"]
            return
        if self.demo:
            from .sample import sample

            self.scope = self.f["planet"]
            self.accept(sample(self.scope))
            return
        if self.testing:
            return
        self.scanning = True
        self.error = self.detail = ""
        self.started = time.monotonic()
        self.scope = self.f["planet"]
        self.refresh_btn.setEnabled(False)
        if not self.model.rows:
            self.blank()
        args = [] if getattr(sys, "frozen", False) else [str(ROOT / "orbit.py")]
        args += ["--scan"]
        if self.scope is not None:
            args.append(str(self.scope))
        self.worker.start(sys.executable, args)
        self.show_status()

    def worker_error(self, reason):
        if reason == QProcess.FailedToStart:
            self.accept({"error": "search", "detail": self.worker.errorString()})

    def scanned(self, exit_code, exit_status):
        payload = bytes(self.worker.readAllStandardOutput())
        self.worker.readAllStandardError()
        if self.exit_requested:
            return
        try:
            if exit_code or exit_status == QProcess.CrashExit:
                raise ValueError(f"Worker exited with code {exit_code}")
            result = json.loads(payload)
        except ValueError as exc:
            result = {"error": "search", "detail": str(exc)}
        self.accept(result)

    def accept(self, result):
        self.scanning = False
        self.finished_at = time.monotonic()
        self.refresh_btn.setEnabled(True)
        if self.pending_scan or self.scope != self.f["planet"]:
            self.pending_scan = False
            self.refresh()
            return
        self.error = result.get("error", "")
        self.detail = result.get("detail", "")
        first = not self.data
        if not self.error:
            result["scope"] = self.scope
            self.data = result
            self.order_planets()
            self.model.stamp = result["at"]
            for row in result["rooms"]:
                row["_terms"] = search_terms(row)
        elif self.data.get("scope") != self.scope:
            self.data = {}
        self.render_list(keep=True)
        if not self.error and first and self.isVisible() and not self.search.hasFocus():
            self.focus_list()
        self.show_status()

    def error_text(self):
        t = self.t
        return {
            "steam": t("Open Steam, sign in and retry.", "请打开 Steam，登录后重试。"),
            "install": t(
                "Steam could not find your Helldivers 2 installation.", "找不到 Steam 的游戏安装目录。"
            ),
        }.get(self.error, t("Steam search failed. Refresh to retry.", "Steam 搜索失败，请刷新重试。"))

    def show_status(self):
        t = self.t
        now = time.monotonic()
        seconds = max(0, int(now - self.finished_at))
        hk = self.data.get("hk")
        self.hk.setText(
            t("Hong Kong relay", "香港中继") + "   " + (f"{hk} ms" if hk is not None else "—")
        )
        if self.demo:
            name, color = t("PREVIEW", "预览"), GOLD
        elif self.scanning:
            name, color = t("SCANNING", "搜索中"), GOLD
        elif self.error:
            name, color = t("OFFLINE", "离线"), RED
        else:
            name, color = ("STEAM", GREEN) if self.data else (t("READY", "就绪"), FAINT)
        self.live.setStyleSheet("color:" + color)
        self.live.setText("●  " + name)
        if self.notice_end > now:
            msg = self.notice
        elif self.error:
            msg = self.error_text()
        elif self.scanning:
            msg = t("Searching Steam…  ", "正在搜索…  ") + f"{int(now - self.started)}s"
        elif self.demo:
            msg = t("Sample lobbies · joining disabled", "示例房间 · 无法加入")
        else:
            count = len(self.data.get("planets", []))
            coverage = (
                t(f"{count} planets" if count > 1 else "1 planet", f"{count} 个星球")
                if count
                else "Steam"
            )
            msg = coverage + "   ·   " + t(f"Updated {seconds}s ago", f"{seconds}秒前更新")
        self.status.show_text(msg)
        if self.detail:
            self.status.setToolTip(self.detail)
        self.refresh_btn.setEnabled(not self.scanning)

    def follow_game(self):
        self.session = GameSession(time.monotonic())
        self.conceal()
        self.tick()

    def tick(self):
        now = time.monotonic()
        if self.session:
            self.game = core.game_running()
            self.game_check = now
            if self.session.finished(self.game, now):
                self.close()
                return
        if self.scanning and now - self.started > 65:
            self.worker.kill()
        if not self.isVisible():
            return
        if self.session:
            self.selection()
        elif now - self.game_check >= 4:
            self.game_check = now
            self.game = not self.demo and core.game_running()
            self.selection()
        if (
            not self.demo
            and not self.testing
            and not self.scanning
            and self.finished_at
            and self.f["timer"]
            and now - self.finished_at >= self.f["timer"]
        ):
            self.refresh()
        self.show_status()
        self.view.viewport().update()

    def register(self):
        handle = int(self.winId())
        for mask, label in ((0, "F6"), (3, "Ctrl+Alt+F6")):
            if USER32.RegisterHotKey(handle, HOTKEY_ID, 0x4000 | mask, 0x75):
                self.hotkey = label
                return

    def nativeEvent(self, event_type, message):
        msg = wt.MSG.from_address(int(message))
        if msg.message == 0x312 and msg.wParam == HOTKEY_ID:
            if self.isVisible():
                self.conceal()
            else:
                self.reveal(from_hotkey=True)
            return True, 0
        return super().nativeEvent(event_type, message)

    def eventFilter(self, obj, event):
        if (
            obj is getattr(self, "banner", None)
            and event.type() == QEvent.MouseButtonPress
            and event.button() == Qt.LeftButton
        ):
            self.windowHandle().startSystemMove()
            return True
        if (
            obj is getattr(self, "view", None)
            and event.type() == QEvent.KeyPress
            and event.key() in (Qt.Key_Return, Qt.Key_Enter)
        ):
            if not event.isAutoRepeat():
                self.join()
            return True
        return super().eventFilter(obj, event)

    def paintEvent(self, _event):
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor(11, 19, 26))
            p.setPen(QColor("#54626d"))
            p.drawRect(self.rect().adjusted(0, 0, -1, -1))

    def setup_tray(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            self.tray.setToolTip("Orbit HD2   " + self.hotkey)
            self.tray_menu()
            self.tray.activated.connect(self.tray_action)
            self.tray.show()

    def tray_menu(self):
        menu = QMenu(self)
        menu.addAction(self.t("Show Orbit", "显示 Orbit"), self.reveal)
        menu.addAction(self.t("Quit", "退出"), self.close)
        self.tray.setContextMenu(menu)

    def tray_action(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.reveal()

    def reveal(self, from_hotkey=False):
        if not self.isVisible():
            self.last_window = USER32.GetForegroundWindow() if from_hotkey else None
            screen = QApplication.screenAt(QCursor.pos())
            if screen and self.screen() != screen:
                self.setup_geometry()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        USER32.SetForegroundWindow(int(self.winId()))
        self.tick()
        if not self.testing:
            self.initial_scan()
        if self.model.rows:
            self.focus_list()

    def conceal(self):
        popup = QApplication.activePopupWidget()
        if popup:
            popup.close()
        if not self.hotkey and not self.tray:
            self.showMinimized()
            return
        self.hide()
        if self.last_window and USER32.IsWindow(self.last_window):
            USER32.SetForegroundWindow(self.last_window)
        self.last_window = None

    def closeEvent(self, event):
        self.exit_requested = True
        self.store()
        self.timer.stop()
        if self.tray:
            self.tray.hide()
        if self.hotkey:
            USER32.UnregisterHotKey(int(self.winId()), HOTKEY_ID)
        if self.worker.state() != QProcess.NotRunning:
            self.worker.kill()
            self.worker.waitForFinished(2500)
        event.accept()
        if not self.testing:
            QApplication.quit()


def application():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle(QStyleFactory.create("Fusion"))
    app.setApplicationName("Orbit HD2")
    app.setQuitOnLastWindowClosed(False)
    return app


def run():
    app = application()
    demo = "--demo" in sys.argv
    follow = "--follow-game" in sys.argv and not demo
    key = "OrbitHD2-overlay-v1" + ("-demo" if demo else "")
    sock = QLocalSocket()
    sock.connectToServer(key)
    if sock.waitForConnected(200):
        sock.write(b"follow\n" if follow else b"show\n")
        sock.waitForBytesWritten(500)
        sock.disconnectFromServer()
        return 0
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    if not server.listen(key):
        return 2
    window = Orbit(demo)

    def show_existing():
        peer = server.nextPendingConnection()
        if not peer:
            return
        if not peer.canReadLine():
            peer.waitForReadyRead(500)
        request = bytes(peer.readLine(16)).strip()
        peer.deleteLater()
        if request == b"follow" and not demo:
            window.follow_game()
        else:
            window.reveal()

    server.newConnection.connect(show_existing)
    if follow:
        window.follow_game()
    elif "--tray" not in sys.argv or not window.tray:
        window.reveal()
    return app.exec()
