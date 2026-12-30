# CapsLock Lite 插件市场

这里是 CapsLock Lite 的官方插件名单仓库。客户端固定读取本仓库 `main` 分支的 `plugins.json`，只展示经过审查的插件。

## 名单格式

`plugins.json` 记录每个过审插件的显示名称、GitHub 仓库链接、UTC 收录时间，以及随名单一次下发的矢量图标数据：

```json
{
  "schema_version": 1,
  "plugins": [
    {
      "name": "示例插件",
      "repo": "https://github.com/example/capslocklite-plugin-example",
      "added_at": "2026-12-29T14:00:00Z",
      "icon": {
        "viewBox": 64,
        "stroke": 4.2,
        "shapes": [
          {"type":"rect","x":14,"y":8,"w":36,"h":48,"r":9,"paint":"tint"},
          {"type":"rect","x":14,"y":8,"w":36,"h":48,"r":9,"paint":"stroke"},
          {"type":"line","points":[[27,51],[37,51]],"paint":"stroke"}
        ]
      }
    }
  ]
}
```

市场名单不保存版本、commit、SHA-256、Star 或描述；只额外保存市场收录时间 `added_at` 和图标几何数据 `icon`。客户端会从每个插件自己的 GitHub 仓库读取：

- 仓库元数据与 Star 数；
- 最新正式 Release 与 tag（`vMAJOR.MINOR.PATCH`）；
- 该 tag 根目录的 `plugin.json` 与 `plugin.cs`。

## 图标数据

图标不再由客户端逐个插件下载。每个条目的 `icon` 是**不含颜色**的矢量几何数据，客户端使用当前主题的单一强调色绘制，因此全市场图标风格一致，并且刷新市场时只需读取 `plugins.json` 一次即可拿到全部图标。

- 图标源文件位于 [`icons/<slug>.json`](icons/)；修改后运行 `python3 tools/sync_icons.py`，把数据同步进 `plugins.json`。
- CI 会运行 `python3 tools/sync_icons.py --check` 与 `python3 tools/validate_registry.py`，校验几何数据、范围与两份内容一致。
- 几何格式、图元类型、颜色规则与可读性要求见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md#图标数据)。
- 插件仓库里的 `icon.png` 与 `plugin.json.icon_sha256` 仅作为旧版客户端的兼容回退保留，可选；新版客户端不再请求该文件。

## 规则与文档

- [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)：插件仓库目录、清单字段、图标数据与兼容性约定。
- [docs/NAMING.md](docs/NAMING.md)：GitHub 仓库、插件 Id、版本、文件与主题命名规则。
- [docs/SUBMISSION.md](docs/SUBMISSION.md)：提交 PR 的完整步骤。
- [docs/REVIEW.md](docs/REVIEW.md)：自动校验与人工审查规则。
- [docs/UPDATES.md](docs/UPDATES.md)：插件如何发布新版本与更新规则。
- [CONTRIBUTING.md](CONTRIBUTING.md)：贡献入口与 PR 检查清单。
- [examples/plugin-template](examples/plugin-template)：最小插件仓库模板。
- [schema/plugins.schema.json](schema/plugins.schema.json)：`plugins.json` 的 JSON Schema。

## 入口链接

- 市场仓库：<https://github.com/jiekemt/CapsLockLite-Plugins>
- 贡献插件：<https://github.com/jiekemt/CapsLockLite-Plugins/blob/main/CONTRIBUTING.md>
- 插件开发契约（主程序仓库）：<https://github.com/jiekemt/CapsLockLite/blob/main/PLUGIN.md>

## 信任说明

插件通过 `plugin.cs` 注入 CapsLock Lite，并与主程序同进程、以当前用户权限运行，没有沙箱。纳入名单代表仓库与当前版本通过审查；后续版本由插件仓库所有者通过 GitHub Release 发布，客户端会校验 `plugin.json` 与源码 SHA-256。安装/更新与自动更新的信任规则见客户端设置与 [PLUGIN.md](https://github.com/jiekemt/CapsLockLite/blob/main/PLUGIN.md)。
