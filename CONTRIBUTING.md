# 从模板到独立社区插件

[使用模板](https://github.com/Lanpropro/DD_Monitor_Plugin_Template/generate) · [CE 插件接口](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/plugins.md) · [插件开发指南](https://github.com/Lanpropro/DD_Monitor_Plugins/blob/develop/docs/development/README.md) · [投稿规则](https://github.com/Lanpropro/DD_Monitor_Plugins/blob/develop/CONTRIBUTING.md#独立仓库投稿)

第一次开发请先按 [README](README.md) 运行示例。创建个人公开仓库并启用 Issues 和 Actions 后，作者可以自行维护版本与反馈。官方插件仓库负责审核和商店收录。

## 从示例改出自己的功能

| 我想做什么 | 从哪里读起 | 要保留的行为 |
| --- | --- | --- |
| 做最小插件 | [入口](plugin.py) 与 [生命周期测试](tests/test_plugin.py) | 模块导出一个 `plugin` 实例。没有窗口时也能加载和卸载 |
| 在功能中心加入口 | [注册与打开工作区](plugin.py) | `QToolButton` 提供透明底图标、可搜索名称和提示。宿主拒绝展示时释放新页面 |
| 展示主播数据 | [虚构样本和快照转换](src/rooms.py) | 用平台和房间号确定身份，昵称仅用于展示。保留未知状态 |
| 做列表与筛选 | [工作区](src/page.py) 与 [图文控件](src/presentation.py) | 只为当前页创建控件。搜索、切换来源和关闭页面时取消旧任务 |
| 增加一个设置 | [设置页工厂](plugin.py) | 每次构造新页面。回填完成再连接信号，只有用户修改才保存 |
| 做平台接入 | [CE 平台模板](https://github.com/Lanpropro/DD_Monitor_CE/tree/develop/plugins_user/_template_platform) | 在独立源码目录实现协议，按公开接口注册平台。核对最低版本和依赖 |

**第一个练习**。在 `src/rooms.py` 给 `DEMO` 增加一位同名、不同房号的虚构主播，更新 [数据测试](tests/test_rooms.py) 和 [界面测试](tests/test_ui.py) 的人数与筛选预期。搜索昵称应返回两行，再加房号只剩一行。给第二位保留空图片，检查占位没有套用上一位的头像。

仅需要生命周期时，可以把入口收回到下面的规模。同时删除未用模块、资源和相应测试，清空清单中不再需要的能力、权限和依赖。保留打包检查。

```python
from ddm.plugins import Plugin


class MyPlugin(Plugin):
    def on_load(self, context):
        self.context = context
        context.log("示例插件已加载")

    def on_unload(self):
        self.context.log("示例插件已卸载")


plugin = MyPlugin()
```

CE 会以独立模块名加载每个 `plugin.py`。示例在入口声明本插件的包路径，允许 `from .src.page import Overview`。不要把通用名 `src` 加到宿主的导入路径。资源相对模块文件定位，避免工作目录变化导致图标消失。

## 让第一次打开就能看懂

[界面设计与整页对比](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/features/interface-design.md) · [控件截图与动效演示](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/development/ui-gallery.md) · [头像与图文接入](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/development/ui-contribution.md#头像与图文控件接入) · [组件目录](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/development/ui-components.md)

| 宽窗口 · 浅色 | 窄窗口 · 浅色 |
| --- | --- |
| ![搜索与状态同行](docs/preview-light.png) | ![窄窗口中状态移到下一行](docs/preview-narrow.png) |

- 读者首先需要认出主播。头像旁保留昵称，下一行写平台和可选房间号。无头像时使用首字。刷新时按身份重建头像，避免串图。把外部昵称当纯文本处理。
- 「读取本机关注」会用到本机数据，图标旁保留动词。设置、关闭、翻页等常用动作可以只放图标，配好提示、可访问名称和键盘焦点。开播状态同时显示文字与色点。
- [工作区页头](src/page.py)直接用 `NavigationButton` 的 `settings` 和 `close`。常态只显示三条调节线和细叉，悬停再突出当前按钮。细叉在这里表示「返回画面墙」。独立设置窗口沿用宿主标题栏的圆形关闭键。
- 页面选用 `ddm.ui` 里的 `SettingsSurface`、`Avatar`、`SegmentedControl`、`ToggleSwitch` 等。跟随宿主主题，复用分段选择和开关的动效。需要试样时在 CE 源码根目录使用 `控件库.cmd` 和 `动效实验室.cmd`。开发工具和宿主源码都留在本体仓库。
- 尽量让主操作、筛选和结果在同一屏可见。窄窗口先让筛选换行，长昵称省略，身份和状态仍能辨认。截图用示例数据。

## 数据、权限与后台任务

1. **默认离线。** 页面先显示虚构样本。点击读取时，在界面线程调用 `context.rooms.follows()`。这是一份当前快照。更新按钮重新取快照，没有查询平台的副作用。
2. **头像复用。** 从 `local_bili_account()` 取当前账号代次，用 `local_bili_avatars(generation)` 一次取回可用的缓存头像。只给对应的哔哩哔哩房间使用，找不到时回退首字。切换账号后丢弃旧快照。不要保存凭据或把昵称、头像、搜索词写进日志。
3. **只做必要的后台工作。** 搜索框停顿 120 毫秒后，把不可变房间数据和筛选条件交给单个工作线程。新的输入会取消旧任务，界面定时器仅在当前任务进行时检查结果。线程不接触窗口、图片、宿主账号或配置。关闭时停表并取消任务。
4. **扩展到联网功能时。** 优先使用宿主事件和缓存。针对相同的房间合并重复请求，限制并发和总频率，设置超时与取消。切换账号或房间后丢弃旧响应。遇到限流先停止请求，遵守平台给出的等待时间，并向用户说明数据可能过期。不要按关注人数为每位主播单独设置轮询。
5. **声明与实际访问一致。** `host_capabilities` 描述所需能力，`permissions` 说明数据用途，`dependencies` 列出依赖。这些字段不能代替运行时检查。示例用 `supports('ui')` 和 `supports('rooms')` 检查对应服务，清单中的 `workspace` 表示使用工作区。CE 1.1.7 不提供 `supports('workspace')` 探测，按 `register_workspace_control` 和 `show_workspace` 的返回值处理。新增依赖还须确认目标客户端能提供，清单不会自动安装它们。

## 在最低本体上联调

按 [CE 公开稳定版](https://github.com/Lanpropro/DD_Monitor_CE/releases) 标签准备独立的本体源码和对应 Python 环境。示例以 `v1.1.7` 为最低版本。以下命令在插件仓库根目录运行，假定相邻目录 `DD_Monitor_CE` 就是该版本的测试源码，当前 Python 已安装该版本的依赖。

```powershell
$env:DDM_CE_HOME = (Resolve-Path '../DD_Monitor_CE').Path
python -m unittest discover -s tests -v
```

[离屏联调](tests/test_ui.py) 使用 CE 的插件管理器、工作区与设置页，在临时目录加载插件。测试窗口、账号和房间数据均为测试提供。未设置 `DDM_CE_HOME` 时这些用例会跳过，基础 CI 只覆盖标准库测试与打包。为功能修改添加对应测试，检查输出中的失败与跳过项。

| 人工验收 | 应看到的结果 |
| --- | --- |
| 安装候选 ZIP，启用并重启 | 功能中心只有一个入口，首次打开不要求登录 |
| 搜索、连续改词、切换筛选、缩窄窗口 | 最后一次输入生效，空结果有说明，状态和按钮仍可用 |
| 切换深浅主题，用 Tab 和空格操作设置 | 图标清楚，设置回填不写配置，修改后重开仍生效 |
| 在隔离测试环境读取快照、切换账号 | 空关注与缺图均可处理，换账号后没有旧头像或旧列表 |
| 筛选期间返回、再次进入、切换其他工作区 | 旧任务无迟到更新，返回时恢复画面墙 |
| 从上一版升级，再禁用、卸载并重启 | 保留约定的设置，入口和后台工作随插件停用。首次发布记录无上一版可测 |

## 发布前替换清单

- `plugin.json` 的 `id` 以小写字母开头，仅含小写字母、数字和下划线，最多 64 个字符。选用唯一 ID，首次发布后保持稳定。把 `YOUR-GITHUB-LOGIN` 换成仓库所有者的 GitHub 用户名。替换名称、功能说明、权限和依赖。版本号和最低本体版本均用一至四段数字。
- 替换图标和示例数据。保留 `icon` 字段时必须提供根目录 `icon.png`。在 `NOTICE.md` 记录图标、代码及其他资源来源与许可。核对 `LICENSE`。
- 将 README 改成用户说明，包含安装入口、用法、最低版本、数据位置与用途、禁用和卸载影响、验收步骤及作者 Issues 链接。更新 `CHANGELOG.md`。按自己的实际功能同步本指南、[AGENTS.md](AGENTS.md) 和测试。
- [打包脚本](tools/package.py) 只读取当前 Git 提交。必须保留根目录的 `plugin.py`、`plugin.json`、`README.md`、`CHANGELOG.md`、`LICENSE` 和 `NOTICE.md`。可选的 `icon.png` 以及 `src/`、`assets/` 下所有已提交文件也会进入 ZIP。检查每个文件，移除私密内容和缓存。最多 256 个文件，压缩及解压后各不超过 100 MiB。

先完成测试并提交源码，再运行 `python tools/package.py`。核对 `dist/release.md` 中的提交、文件名和 SHA-256。实际导入 ZIP 验收，避免只测未提交的工作区代码。

## 提交收录与更新

当作者决定发布时，把验收过的提交推到自己的仓库，再给该提交推送匹配标签。例如 `my_plugin` 版本 `1.0` 使用 `v1.0`。推送标签会触发[发布工作流](.github/workflows/release.yml)，公开创建稳定版 Release 并附上唯一的 `my_plugin-1.0.zip`。示例 ID、作者不符或标签不匹配都会阻止发布。

首次发布后[申请官方收录](https://github.com/Lanpropro/DD_Monitor_Plugins/issues/new?template=4-community.yml)，附仓库地址、版本和验收步骤。通过审核后才进入商店。后续在作者仓库处理反馈、更新版本与变更记录，使用新标签发布，保留旧标签及附件供核对。
