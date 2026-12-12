"""使用 DD监控室CE 公开的插件生命周期。"""
from ddm.plugins import Plugin


class ExamplePlugin(Plugin):
    def on_load(self, context):
        self.context = context
        context.log("示例插件已加载")

    def on_unload(self):
        self.context.log("示例插件已卸载")


plugin = ExamplePlugin()
