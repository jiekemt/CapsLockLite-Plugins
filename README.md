# CapsLock Lite 插件市场

这里是 CapsLock Lite 的官方插件名单仓库。客户端固定读取本仓库 `main` 分支的 `plugins.json`，只展示经过审查的插件。

## 名单格式

`plugins.json` 记录每个过审插件的显示名称、GitHub 仓库链接和 UTC 收录时间：

```json
{
  "schema_version": 1,
  "plugins": [
    {
      "name": "示例插件",
      "repo": "https://github.com/example/capslocklite-plugin-example",
      "added_at": "2026-12-29T14:00:00Z"
    }
  ]
}
```

市场名单不保存版本、commit、SHA-256、Star、图标或描述；只额外保存市场收录时间 `added_at`。客户端会从每个插件自己的 GitHub 仓库读取：

- 仓库元数据与 Star 数；
- 最新正式 Release 与 tag（`vMAJOR.MINOR.PATCH`）；
- 该 tag 根目录的 `plugin.json`、`plugin.cs` 与可选 `icon.png`。

## 规则与文档

- [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)：插件仓库目录、清单字段、图标与兼容性约定。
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

插件通过 `plugin.cs` 注入 CapsLock Lite，并与主程序同进程、以当前用户权限运行，没有沙箱。纳入名单代表仓库与当前版本通过审查；后续版本由插件仓库所有者通过 GitHub Release 发布，客户端会校验 `plugin.json` 与源码 SHA-256。用户默认在每次安装/更新时确认并信任新哈希，也可以显式开启自动更新。
