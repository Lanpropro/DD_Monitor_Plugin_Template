"""主播速览工作区。宿主与图片归界面线程，后台只做本地搜索。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QBoxLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QScrollArea, QVBoxLayout, QWidget)

from ddm import theme
from ddm.search import matches_query
from ddm.ui import HintLabel, NavigationButton, SegmentedControl, TitleLabel, settings_color

from .presentation import ROOT, Tool, room_card
from .rooms import DEMO, filter_rooms, from_snapshot

PAGE_SIZE = 8
OPTIONS = [('all', '全部'), ('live', '直播中'), ('offline', '未开播'), ('unknown', '待核实')]


class Overview(QWidget):
    closed = Signal()

    def __init__(self, context):
        super().__init__()
        self.context = context
        self.setWindowTitle('主播速览')
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setObjectName('RoomOverview')
        self.setAttribute(Qt.WA_StyledBackground)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='overview')
        self.job = None
        self.delay = QTimer(self, singleShot=True, interval=120)
        self.delay.timeout.connect(self.start_filter)
        self.poll = QTimer(self, interval=30)
        self.poll.timeout.connect(self.finish_filter)

        box = QVBoxLayout(self)
        box.setContentsMargins(20, 16, 20, 14)
        box.setSpacing(12)
        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QPixmap(str(ROOT / 'icon.png')).scaledToWidth(32, Qt.SmoothTransformation))
        header.addWidget(logo)
        header.addWidget(TitleLabel('主播速览'), 1)
        settings = NavigationButton('显示设置', 'settings', self)
        settings.clicked.connect(self.open_settings)
        header.addWidget(settings)
        close = NavigationButton('返回画面墙', 'close', self)
        close.clicked.connect(self.close)
        header.addWidget(close)
        box.addLayout(header)

        source = QHBoxLayout()
        self.note = HintLabel()
        source.addWidget(self.note, 1)
        self.demo = Tool('回到示例', 'demo', self.show_demo, compact=True)
        source.addWidget(self.demo)
        self.read = Tool('读取本机关注', 'read', self.read_snapshot)
        self.read.setEnabled(context.supports('rooms'))
        source.addWidget(self.read)
        box.addLayout(source)

        self.filters = QBoxLayout(QBoxLayout.LeftToRight)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('搜索主播、拼音或房间号')
        self.search.setAccessibleName('搜索主播')
        self.filters.addWidget(self.search, 1)
        self.status = SegmentedControl(OPTIONS, 'all')
        self.status.setProperty('settingsSolid', True)
        self.filters.addWidget(self.status)
        box.addLayout(self.filters)

        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        scroll.setWidget(content)
        scroll.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)
        box.addWidget(scroll, 1)
        self.scroll = scroll
        self.rows = QVBoxLayout(content)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(6)
        self.rows.setAlignment(Qt.AlignTop)

        footer = QHBoxLayout()
        self.summary = HintLabel()
        footer.addWidget(self.summary, 1)
        self.prev = Tool('上一页', 'prev', lambda: self.turn(-1), compact=True)
        self.next = Tool('下一页', 'next', lambda: self.turn(1), compact=True)
        footer.addWidget(self.prev)
        footer.addWidget(self.next)
        box.addLayout(footer)

        self.search.textChanged.connect(self.schedule_filter)
        self.status.valueChanged.connect(self.schedule_filter)
        theme.signals().changed.connect(self.apply_theme)
        theme.signals().changed.connect(self.render_rows)
        self.apply_theme()
        self.show_demo()
        self.search.setFocus()

    def open_settings(self):
        self.context.ui.open_page('display')

    def apply_theme(self):
        self.setStyleSheet(f"#RoomOverview {{ background: {settings_color('background')} }}")
        self.search.setStyleSheet(f"QLineEdit {{ background: {settings_color('control')} }}")

    def resizeEvent(self, event):
        narrow = self.width() < self.status.sizeHint().width() + 280
        self.filters.setDirection(QBoxLayout.TopToBottom if narrow else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def show_demo(self):
        self.set_source(DEMO, {}, local=False)

    def read_snapshot(self):
        try:
            rooms = from_snapshot(self.context.rooms.follows())
            account = self.context.local_bili_account()
            faces = {}
            if account:
                _, faces = self.context.local_bili_avatars(account['generation'])
        except RuntimeError:
            self.note.setText('暂时无法读取，保留当前列表。请稍后重试。')
            return
        self.set_source(rooms, faces, local=True)

    def set_source(self, rooms, faces, *, local):
        self.local = local
        self.demo.setVisible(local)
        self.read.setText('更新快照' if local else '读取本机关注')
        self.read.setAccessibleName(self.read.text())
        self.read.setToolTip('仅读取本机已有数据，不向直播平台发起请求')
        self.note.setText('本机关注快照 · 手动更新' if local else '示例数据 · 以下主播均为虚构')
        self.search.setText('')
        self.status.setValue('all')
        self.cancel_filter()
        self.rooms = self.results = rooms
        self.faces = faces
        self.page_index = 0
        self.render_rows()

    def cancel_filter(self):
        self.delay.stop()
        self.poll.stop()
        if self.job is not None:
            self.cancelled.set()
            self.job.cancel()
            self.job = None

    def schedule_filter(self):
        self.cancel_filter()
        self.delay.start()

    def start_filter(self):
        self.cancelled = Event()
        self.job = self.pool.submit(filter_rooms, self.rooms, self.search.text().strip(),
                                    self.status.value(), matches_query, self.cancelled)
        self.summary.setText('正在筛选…')
        self.poll.start()

    def finish_filter(self):
        # 只取当前任务的结果。旧任务没有页面引用，也没有回写界面的回调。
        if self.job is None or not self.job.done():
            return
        self.poll.stop()
        job, self.job = self.job, None
        try:
            self.results = job.result()
        except Exception:
            self.summary.setText('筛选失败，请修改搜索词重试。')
            return
        self.page_index = 0
        self.render_rows()

    def turn(self, offset):
        self.page_index += offset
        self.render_rows()

    def render_rows(self):
        while self.rows.count():
            old = self.rows.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        start = self.page_index * PAGE_SIZE
        show_id = self.context.setting('show_room_id', True)
        for room in self.results[start:start + PAGE_SIZE]:
            face = self.faces.get(room.room_id) if room.platform == 'bilibili' else None
            self.rows.addWidget(room_card(room, face, show_id))
        total = len(self.results)
        if not total:
            hint = '本机还没有关注主播。' if not self.rooms else '没有匹配的主播，请调整筛选条件。'
            self.rows.addWidget(HintLabel(hint))
        self.scroll.verticalScrollBar().setValue(0)
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        self.summary.setText(f'共 {total} 位主播' + (f'   ·   {self.page_index + 1} / {pages} 页' if pages > 1 else ''))
        self.prev.setVisible(pages > 1)
        self.next.setVisible(pages > 1)
        self.prev.setEnabled(start > 0)
        self.next.setEnabled(start + PAGE_SIZE < total)

    def closeEvent(self, event):
        self.cancel_filter()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.rooms = self.results = ()
        self.faces = {}
        self.closed.emit()
        super().closeEvent(event)
