"""可选联调。DDM_CE_HOME 指向独立 CE 源码，关注与账号数据全部由测试提供。"""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Event
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ID = json.loads((ROOT / 'plugin.json').read_text(encoding='utf-8'))['id']
HOST = os.environ.get('DDM_CE_HOME')
if HOST:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ['DDM_NO_SAVE'] = '1'
    sys.path.insert(0, HOST)
    from PySide6.QtCore import QEvent, QSize, Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QBoxLayout

    from ddm import plugins, theme
    from ddm.ui import ActionButton, Avatar, NavigationButton, ToggleSwitch


@unittest.skipUnless(HOST, '设置 DDM_CE_HOME 后运行 CE 离屏联调')
class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if Path(plugins.__file__).resolve().parents[1] != Path(HOST).resolve():
            raise RuntimeError('加载的本体与 DDM_CE_HOME 不符')
        cls.app = QApplication.instance() or QApplication([])
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        folder = Path(cls.directory.name) / PLUGIN_ID
        folder.mkdir()
        for filename in ('plugin.py', 'plugin.json', 'icon.png'):
            shutil.copyfile(ROOT / filename, folder / filename)
        for name in ('src', 'assets'):
            shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns('__pycache__'))

    def setUp(self):
        theme.apply('dark')
        self.window = QWidget()
        self.window.settings = {}
        self.controls = Mock()
        self.window.sidebar = SimpleNamespace(workspace_controls=self.controls)
        self.window._content = QWidget(self.window)
        self.window._content.resize(740, 540)
        self.wall = QWidget()
        QVBoxLayout(self.window._content).addWidget(self.wall)
        self.window.show()
        self.manager = plugins.PluginManager(self.window, self.directory.name, enabled=[PLUGIN_ID])
        self.manager.load()
        self.addCleanup(self.cleanup_ui)
        self.assertEqual(self.manager.skipped, [])
        self.plugin, = self.manager.plugins
        self.entry = self.controls.add.call_args.args[2]
        self.assertFalse(self.entry.icon().isNull())
        self.assertIsNone(self.plugin.page)
        self.entry.click()
        self.app.processEvents()
        self.page = self.plugin.page

    def cleanup_ui(self):
        if self.manager is not None:
            self.manager.unload()
        self.window.close()
        self.window.deleteLater()
        self.app.sendPostedEvents(None, QEvent.DeferredDelete)

    def settle(self):
        limit = time.monotonic() + 5
        while self.page.delay.isActive() or self.page.poll.isActive():
            self.assertLess(time.monotonic(), limit, '筛选没有结束')
            self.app.processEvents()
            time.sleep(0.01)  # 让后台线程也能执行 Python 代码。

    def test_ui_and_settings(self):
        self.assertTrue(self.wall.isHidden())
        self.assertEqual(self.page.rows.count(), 5)
        for mode, width in [('light', 374), ('dark', 740)]:
            theme.apply(mode)
            self.window._content.resize(width, 560)
            self.app.processEvents()
            self.assertLessEqual(self.page.minimumSizeHint().width(), width)
            self.assertEqual(self.page.filters.direction() == QBoxLayout.TopToBottom, width == 374)
            for tool in self.page.findChildren(ActionButton):
                self.assertTrue(tool.accessibleName() and tool.toolTip())
                self.assertFalse(tool.icon().isNull())
        self.assertFalse(self.page.rows.itemAt(0).widget().findChild(Avatar).pixmap().isNull())
        self.assertEqual(self.page.rows.itemAt(4).widget().findChild(Avatar).text(), '晚')
        settings, close = self.page.findChildren(NavigationButton, options=Qt.FindDirectChildrenOnly)
        for button, kind, name in [(settings, 'settings', '显示设置'), (close, 'close', '返回画面墙')]:
            self.assertEqual(button.kind, kind)
            self.assertEqual(button.size(), QSize(34, 34))
            self.assertEqual(button.accessibleName(), name)
            self.assertEqual(button.toolTip(), name)
            self.assertTrue(button.focusPolicy() & Qt.TabFocus)
        close.setFocus()
        QTest.keyClick(close, Qt.Key_Backtab)
        self.assertTrue(settings.hasFocus())
        QTest.keyClick(settings, Qt.Key_Space)
        switch = self.window.findChild(ToggleSwitch)
        self.assertTrue(switch.isVisible())
        self.assertTrue(switch.isChecked())
        self.assertFalse(self.manager.plugin_settings)
        switch.click()
        self.assertFalse(self.plugin.context.setting('show_room_id', True))
        self.assertNotIn('10001', self.page.rows.itemAt(0).widget().accessibleName())
        switch.window().close()
        self.window.activateWindow()
        self.app.processEvents()
        settings.setFocus()
        QTest.keyClick(settings, Qt.Key_Tab)
        self.assertTrue(close.hasFocus())
        QTest.keyClick(close, Qt.Key_Space)
        self.assertTrue(self.wall.isVisible())
        self.assertIsNone(self.plugin.page)
        self.entry.click()
        self.assertNotIn('10001', self.plugin.page.rows.itemAt(0).widget().accessibleName())

    def test_rejected_workspace_can_reopen(self):
        self.page.close()
        with patch.object(self.plugin.context, 'show_workspace', return_value=False):
            self.entry.click()
        self.assertIsNone(self.plugin.page)
        self.entry.click()
        self.assertIsNotNone(self.plugin.page)

    def test_search_and_status(self):
        self.page.search.setText('tzdt 10001')
        self.settle()
        self.assertEqual([r.name for r in self.page.results], ['桃子电台'])
        self.manager.emit('account.changed')
        self.assertEqual(self.page.search.text(), 'tzdt 10001')
        self.page.search.clear()
        self.page.status.setValue('unknown')
        self.settle()
        self.assertEqual([r.name for r in self.page.results], ['北岛小熊'])
        self.page.search.setText('没有这个名字')
        self.settle()
        self.assertEqual(len(self.page.results), 0)
        self.assertIn('没有匹配', self.page.rows.itemAt(0).widget().text())

    def test_snapshot_paging_and_account_change(self):
        data = [dict(platform='bilibili', room_id=str(i), uname='同名') for i in range(1, 9001)]
        data.insert(1, dict(platform='other', room_id='1', uname='同名'))
        face = QPixmap(16, 16)
        face.fill(Qt.blue)
        context = self.plugin.context
        with (patch.object(type(context), 'rooms', SimpleNamespace(follows=lambda: data)),
              patch.object(context, 'local_bili_account', return_value={'generation': 7}),
              patch.object(context, 'local_bili_avatars', return_value=(None, {'1': face})) as avatars):
            self.page.read.click()
            avatars.assert_called_once_with(7)
            self.assertEqual(len(self.page.results), 9001)
            self.assertEqual(self.page.rows.count(), 8)
            self.assertFalse(self.page.rows.itemAt(0).widget().findChild(Avatar).pixmap().isNull())
            self.assertEqual(self.page.rows.itemAt(1).widget().findChild(Avatar).text(), '同')
            self.page.next.click()
            self.assertEqual(self.page.page_index, 1)
            self.page.search.setText('旧账号')
            self.manager.emit('account.changed')
            self.assertEqual(self.page.search.text(), '')
            self.assertFalse(self.page.delay.isActive())
            self.assertFalse(self.page.faces)
            self.assertEqual(len(self.page.results), 5)
            data.clear()
            self.page.read.click()
            self.assertIn('还没有关注', self.page.rows.itemAt(0).widget().text())

    def test_cancel_pending_search_and_unload(self):
        started, release = Event(), Event()

        def slow_match(text, query):
            started.set()
            release.wait(5)
            return False

        with patch.object(sys.modules[type(self.page).__module__], 'matches_query', slow_match):
            self.page.search.setText('旧任务')
            self.page.delay.stop()
            self.page.start_filter()
            try:
                self.assertTrue(started.wait(2))
                old = self.page.cancelled
                self.page.search.setText('桃子')
                self.assertTrue(old.is_set())
            finally:
                release.set()
        self.settle()
        self.assertEqual([r.name for r in self.page.results], ['桃子电台'])
        self.page.search.setText('卸载中')
        self.manager.unload()
        self.manager = None
        self.assertFalse(self.page.delay.isActive() or self.page.poll.isActive())
        self.assertIsNone(self.plugin.page)
        self.controls.remove.assert_called_once_with(PLUGIN_ID, 'overview')
        self.assertTrue(self.wall.isVisible())
