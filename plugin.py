"""CE 从单个 plugin.py 加载插件。仅在本插件的命名空间下查找 src。"""
from pathlib import Path

from ddm.plugins import Plugin

__path__ = [str(Path(__file__).resolve().parent)]
__package__ = __name__
if __spec__ is not None:
    __spec__.submodule_search_locations = __path__


class ExamplePlugin(Plugin):
    def on_load(self, context):
        self.context = context
        self.page = None
        self.registered = False
        context.log("示例插件已加载")
        if getattr(context, 'window', None) is None or not context.supports('ui'):
            return

        from PySide6.QtCore import QSize
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QToolButton

        context.ui.register_page('display', '主播速览 · 显示设置', self.make_settings)
        entry = QToolButton(context.window)
        entry.setText('主播速览')
        entry.setToolTip(entry.text())
        entry.setAccessibleName(entry.text())
        entry.setIcon(QIcon(str(Path(__file__).with_name('icon.png'))))
        entry.setIconSize(QSize(22, 22))
        entry.clicked.connect(self.open_page)
        self.registered = context.register_workspace_control('overview', entry)
        if not self.registered:
            entry.deleteLater()

    def open_page(self):
        from .src.page import Overview

        if self.page is None:
            self.page = Overview(self.context)
            self.page.closed.connect(self._page_closed)
        if not self.context.show_workspace(self.page, supports_portrait=True):
            self.page.close()

    def _page_closed(self):
        self.page = None

    def make_settings(self, parent):
        from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget
        from ddm.ui import HintLabel, SettingsSurface, ToggleSwitch

        page = QWidget(parent)
        box = QVBoxLayout(page)
        card = SettingsSurface(page)
        row = QHBoxLayout(card)
        row.setContentsMargins(16, 14, 16, 14)
        row.addWidget(QLabel('显示房间号', card), 1)
        switch = ToggleSwitch('显示房间号', card)
        switch.setChecked(self.context.setting('show_room_id', True))
        switch.toggled.connect(self._set_show_id)
        row.addWidget(switch)
        box.addWidget(card)
        box.addWidget(HintLabel('房间号会显示在昵称下方，便于区分同名主播。关闭后仍可按房间号搜索。'))
        box.addStretch()
        return page

    def _set_show_id(self, checked):
        self.context.set_setting('show_room_id', checked)
        if self.page is not None:
            self.page.render_rows()

    def on_event(self, event, payload):
        if event == 'account.changed' and self.page is not None and self.page.local:
            self.page.show_demo()

    def on_unload(self):
        if self.page is not None:
            self.page.close()
        if self.registered:
            self.context.unregister_workspace_control('overview')
            self.registered = False
        self.context.log("示例插件已卸载")


plugin = ExamplePlugin()
