# DD监控室 CE 官方社区插件开发示例

[用此模板创建仓库](https://github.com/Lanpropro/DD_Monitor_Plugin_Template/generate) · [作者指南](CONTRIBUTING.md) · [AI 协作约定](AGENTS.md) · [插件接口](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/plugins.md) · [申请收录](https://github.com/Lanpropro/DD_Monitor_Plugins/issues/new?template=4-community.yml)

**主播速览** 是一款可以装进 CE 的示例插件。它把功能中心入口、头像列表、后台筛选、显示设置和卸载清理串成一个完整例子。默认展示 5 位虚构主播，无需登录。

![主播速览深色主题。每行展示头像、昵称、平台、房间号和开播状态](docs/preview-dark.png)

[浅色主题](docs/preview-light.png) · [窄窗口](docs/preview-narrow.png) · [设计理念与正反例](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/features/interface-design.md) · [控件截图与动效](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/development/ui-gallery.md) · [界面贡献指南](https://github.com/Lanpropro/DD_Monitor_CE/blob/develop/docs/development/ui-contribution.md)

## 第一次运行

准备 Git、Python 3.11 或更新版本，以及独立的 DD监控室 CE 1.1.7 或更新版本测试环境。在克隆的仓库根目录执行以下命令。

```sh
python -m unittest discover -s tests
python tools/package.py
```

打包读取最近一次 Git 提交。直接下载的源码压缩包缺少 Git 历史。基础测试使用标准库，联调测试需要按[作者指南](CONTRIBUTING.md#在最低本体上联调)设置 `DDM_CE_HOME`。

1. 在 CE「设置 → 插件 → 装载插件…」选择 `dist/example_plugin-1.0.zip`，启用并重启。从功能中心进入「主播速览」。
2. 输入 `tzdt` 找到「桃子电台」。清空搜索后选「待核实」，应只看到「北岛小熊」。缺少头像的「晚风音乐社」用「晚」占位。
3. 点右上角的调节图标，关闭「显示房间号」。列表立即更新，重新打开仍保留设置。点右上角的叉号返回画面墙。
4. 可选地点击「读取本机关注」。点击「更新快照」再次读取，点击回转箭头回到虚构示例。

## 数据与停用

- 读取本机关注由用户触发。插件只取宿主已有的关注和状态快照，有可用的本机哔哩哔哩账号时再取缓存头像。未登录、缺图或其他平台均可使用文字占位。状态可能滞后，未知状态单独标为「待核实」。
- 搜索在本机执行。插件不向直播平台请求数据，不读取 Cookie，不发送弹幕，不修改关注。切换账号会回到示例，关闭页面会停止筛选并释放插件持有的快照。
- 仅「显示房间号」通过宿主保存到插件设置。禁用或卸载后重启，功能入口消失。宿主可能保留设置项，插件不会清除用户的关注或其他设置。

## 用它开发自己的插件

创建个人仓库后，先修改 `plugin.json` 的 ID、作者和功能说明。保留需要的代码，删去用不到的示例数据、资源和权限。把本页换成用户能直接使用的说明，保留作者指南和 AI 约定供协作使用。示例 ID 可本地打包，发布流程会拒绝它。

[从示例改出自己的功能](CONTRIBUTING.md#从示例改出自己的功能) · [独立仓库投稿规则](https://github.com/Lanpropro/DD_Monitor_Plugins/blob/develop/CONTRIBUTING.md#独立仓库投稿) · [反馈模板问题](https://github.com/Lanpropro/DD_Monitor_Plugin_Template/issues)

源码仓库包含预览图、作者指南和测试。安装包仅携带运行文件和用户说明。反馈问题时请移除截图与日志里的账号、真实关注、Cookie、令牌和私密地址。
