"""Replace the example assertions with your own plugin regression tests."""
import importlib.util
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class LifecycleTests(unittest.TestCase):
    def test_load_and_unload(self):
        host = ModuleType('ddm.plugins')
        host.Plugin = object
        spec = importlib.util.spec_from_file_location('example', ROOT / 'plugin.py')
        module = importlib.util.module_from_spec(spec)
        messages = []
        with patch.dict('sys.modules', {'ddm': ModuleType('ddm'), 'ddm.plugins': host}):
            spec.loader.exec_module(module)
            module.plugin.on_load(SimpleNamespace(log=messages.append))
            module.plugin.on_unload()
        self.assertEqual(messages, ['示例插件已加载', '示例插件已卸载'])
