# DD监控室CE 社区插件模板

[使用模板](https://github.com/Lanpropro/DD_Monitor_Plugin_Template/generate) · [插件开发指南](https://github.com/Lanpropro/DD_Monitor_Plugins/blob/develop/docs/development/README.md) · [申请收录](https://github.com/Lanpropro/DD_Monitor_Plugins/issues/new?template=4-community.yml)

## 创建自己的插件

1. 点击 **Use this template**，以个人 GitHub 账号创建公开仓库，开启 Issues 和 Actions。用户可以直接在你的仓库报告问题或提出建议。
2. 修改 `plugin.json` 中的 ID、名称、说明、最低本体版本和作者。作者填仓库所有者的 GitHub 登录名。ID 使用小写字母开头，后接小写字母、数字或下划线，上架后保持稳定。版本使用 1.0、1.1、1.1.1 等数字格式。按实际情况填写 `host_capabilities`、`permissions` 和 `dependencies` 字符串列表。
3. 修改 `plugin.py` 和测试。根目录保留入口、清单、README、CHANGELOG、LICENSE 和 NOTICE.md。可选图标放在根目录 `icon.png` 并在清单设置 `"icon": "icon.png"`。其他运行模块放入 `src/`，资源放入 `assets/`。打包只取提交中这些路径，测试与工作流留在作者仓库。
4. 将本 README 换成使用说明，附上本仓库 Issues 链接、验收步骤、权限说明、数据位置、禁用与卸载影响。更新 CHANGELOG 和许可材料。用户报告问题前请提醒他们移除账号、Cookie 和令牌。

## 测试与发布候选

在 Python 3.11 或更新版本中运行以下命令。构建读取最近一次提交，先提交本次插件改动。

```sh
python -m unittest discover -s tests
python tools/package.py
```

在独立的 DD监控室CE 测试环境中，从「设置 → 插件」导入 dist 中的 ZIP，启用并重启。验证功能、从上一版升级、禁用重启及卸载。示例在加载和卸载时各记录一条日志。

确认测试通过后，将版本提交推送到自己的仓库，再推送同版本标签。

```sh
git tag v1.0
git push origin v1.0
```

Actions 运行测试，检查标签与清单一致，生成带 SHA-256 的单插件 ZIP，并在作者仓库发布候选 Release。首次向官方申请收录时填写仓库地址、版本和验收步骤。官方审核通过后才会通过插件商店分发。

后续在自己的仓库处理 Issue，修复后更新版本和 CHANGELOG，再推送新标签。官方定期检查已收录仓库。需要修正已公开的候选时使用新版本，保留旧标签和附件以便核对。
