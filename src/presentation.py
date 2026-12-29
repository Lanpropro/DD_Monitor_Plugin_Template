"""复用宿主头像、卡片与主题，插件只提供自己的图形和内容。"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from ddm import theme
from ddm.ui import ActionButton, Avatar, ElidedLabel, SettingsSurface

ROOT = Path(__file__).resolve().parents[1]
# 24 × 24 线框图标。原始路径留在这里，切换主题时按文字颜色重绘。
PATHS = {
    'settings': 'M3 7h5m5 0h8M3 17h9m5 0h4 M8 7a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0 '
                'M12 17a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0',
    'close': 'M6 6l12 12M18 6L6 18',
    'prev': 'M15 5l-7 7 7 7',
    'next': 'M9 5l7 7-7 7',
    'read': 'M4 5v14h16V5z M4 14h5l1 2h4l1-2h5 M12 7v5m-2-2 2 2 2-2',
    'demo': 'M4 10a8 8 0 1 1 2 8 M4 4v6h6',
}


class Tool(ActionButton):
    def __init__(self, label, icon, callback, *, compact=False):
        super().__init__('' if compact else label)
        self.setAccessibleName(label)
        self.setToolTip(label)
        if compact:
            self.setFixedWidth(theme.CONTROL_HEIGHT + 4)
            self.setStyleSheet('padding: 0')
        self.path = PATHS[icon]
        self.clicked.connect(callback)
        theme.signals().changed.connect(self.refresh_icon)
        self.refresh_icon()

    def refresh_icon(self):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
               f'width="40" height="40"><path d="{self.path}" fill="none" '
               f'stroke="{theme.TEXT1}" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round"/></svg>')
        pixmap = QPixmap(40, 40)
        pixmap.fill(Qt.transparent)
        with QPainter(pixmap) as painter:
            QSvgRenderer(svg.encode()).render(painter)
        self.setIcon(QIcon(pixmap))


def plain_label(text):
    label = ElidedLabel()
    label.setTextFormat(Qt.PlainText)
    label.setText(text)
    return label


def room_card(room, face, show_id):
    card = SettingsSurface()
    card.setProperty('settingsSolid', True)
    row = QHBoxLayout(card)
    row.setContentsMargins(14, 10, 16, 10)
    row.setSpacing(12)
    avatar = Avatar(room.name, sum(map(ord, room.room_id)), size=40, parent=card)
    if room.image:
        face = QPixmap(str(ROOT / 'assets' / room.image))
    if face is not None and not face.isNull():
        avatar.set_pixmap_image(face)
    row.addWidget(avatar)

    details = QVBoxLayout()
    details.setSpacing(2)
    name = plain_label(room.name)
    name.setStyleSheet('font-weight: 600')
    details.addWidget(name)
    platform = '哔哩哔哩' if room.platform == 'bilibili' else room.platform
    identity = f'{platform}  ·  {room.room_id}' if show_id else platform
    caption = plain_label(identity)
    caption.setStyleSheet(f'color: {theme.TEXT2}')
    details.addWidget(caption)
    row.addLayout(details, 1)

    state, color = {True: ('直播中', theme.PINK), False: ('未开播', theme.TEXT3),
                    None: ('待核实', theme.WARNING)}[room.live]
    dot = QLabel()
    dot.setFixedSize(8, 8)
    dot.setStyleSheet(f'background: {color}; border-radius: 4px')
    row.addWidget(dot)
    row.addWidget(QLabel(state))
    card.setAccessibleName(f'{room.name}，{identity}，{state}')
    return card
