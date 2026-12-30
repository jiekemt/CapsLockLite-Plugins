# Example CapsLock Lite Plugin

这是插件仓库模板。实际发布前请修改：

- 仓库名：`capslocklite-plugin-<slug>`
- `plugin.cs` 中的 Id、名称、版本、作者、描述和动作实现
- `plugin.json` 中对应字段、`source_sha256` / `icon_sha256` 与纯几何矢量 `icon`
- 本 README，补充用途、权限、联网与写入位置说明
- 添加 `LICENSE`；可选添加仅用于旧版客户端的 1:1 PNG 图标 `icon.png`（48–512px、≤256 KiB）

市场图标写在 `plugin.json` 的 `icon` 字段中（格式见市场仓库 `docs/PLUGIN_CONVENTIONS.md`）。发布前请按市场规则创建匹配的 `vX.Y.Z` tag 与正式 GitHub Release。首次上架需向市场仓库提交 PR 并通过审查；后续新版本（包括只改图标）由市场官方同步发现，重新审查批准后才会分发给客户端，请勿手改市场 `plugins.json` 的版本、哈希、图标等字段。
