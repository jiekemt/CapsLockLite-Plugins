# 贡献插件

感谢你为 CapsLock Lite 插件市场提交插件！**所有贡献都在 GitHub 上通过 Pull Request 完成，客户端不能上传插件。**

## 新插件上架

1. 把插件放在独立的公开 GitHub 仓库中，仓库名符合 `capslocklite-plugin-<slug>`，并添加 `capslocklite-plugin`、`capslocklite` 主题。
2. 仓库根目录放好 `plugin.cs`、`plugin.json`、`README.md`、`LICENSE`。`icon.png` 仅用于兼容旧版客户端，可选；新版客户端使用 `plugin.json` 内嵌的矢量 `icon`。完整约定见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)，命名见 [docs/NAMING.md](docs/NAMING.md)。
3. 在 `plugin.json` 中填写完整的 `id`、`name`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256` 与矢量 `icon`（格式见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md#图标数据)）。改完 `plugin.cs` 或任何清单字段后都要同步提升版本并更新哈希。
4. 提交源码与清单，创建匹配的 `vX.Y.Z` tag 并发布正式 GitHub Release（不能是 draft 或 prerelease）。
5. 在本地 CapsLock Lite 中手动导入 `plugin.cs` 测试：可编译、可加载、动作可触发、权限行为符合 README 描述。
6. Fork 本仓库，在本地运行：

   ```bash
   export GITHUB_TOKEN=<你的 GitHub Token>   # 建议提供，避免匿名 API 限流
   python3 tools/sync_registry.py --add <owner>/capslocklite-plugin-<slug> --name "插件显示名称"
   python3 tools/validate_registry.py
   ```

   该命令会从插件 Release 的 `plugin.json` 一次读取并写入 `icon`、`id`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256`，再从 GitHub 补上 `stars` 与 Release 的 `published_at`。`name` 必须与 `plugin.json.name` 完全一致；`added_at` 默认取当前时间并以 UTC（`Z`）写入名单，也可用 `--added-at "YYYY-MM-DD HH:MM"` 按北京时间指定，维护者合并时可按实际合并时间调整。**不要手写或伪造版本、哈希、Star、发布时间、图标等由工具读取的字段。**
7. 提交更新后的 `plugins.json`，按 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 说明权限、网络访问、许可证和本地验证结果。
8. 维护者按规定审查后合并；合并后客户端下一次刷新即可从 `plugins.json` 一次读取插件全部展示数据与图标。初始版本随该 PR 一并审查。

## 已收录插件发布新版本（包括只改图标）

**作者无需修改或向市场仓库提交任何文件。** 在插件自己的仓库中：

1. 修改 `plugin.cs` 和/或 `plugin.json`（文本字段或 `icon`），提升 `plugin.json.version`，重新计算 `source_sha256`。
2. 提交修改，创建新的 `vX.Y.Z` tag，并发布正式 GitHub Release。

市场官方每小时自动同步会读取新 Release：

- 自动更新 `stars`；
- 发现更高版本时只创建/更新 `plugin-review` issue，**不会修改 `plugins.json`，也不会立即向客户端分发**；
- 维护者重新审查新版本源码、权限、行为与图标后，手动运行 **approve-plugin** 工作流写入审核版本；审批通过后客户端才能看到并安装该版本。

因此，**只更新图标也需要随新版本发布并重新审查**，这是有意的规则：图标也是分发给用户的内容。

## 修改名称、仓库或收录信息

- 显示名称变化：在插件仓库发布新版本（提升版本并更新 `source_sha256`），`plugin.json.name` 使用新名称；新名称规范化后必须全市场唯一。官方同步会把名称变更列入待审查报告，维护者审查通过并运行 **approve-plugin** 后才会更新市场名单的 `name`。
- 重名规则：名称查重会先做 Unicode NFKC 规范化、折叠连续空白并忽略大小写，因此全角/半角或多余空格不会绕过检查；与已有插件重名的新名称会在同步和审批时被拒绝。
- 仓库地址或收录状态变化：向本仓库提交 PR 并说明原因。
- 旧版 `icon.png` 变化仍只需在插件仓库提升版本并发布新 Release（仅影响旧版客户端）；市场矢量图标始终来自 `plugin.json.icon`。

## 检查清单

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，仓库公开、非归档，包含许可证与 README。
- [ ] `plugin.cs` 仅使用 C# 5 语法，只有一个公开 `IPlugin` 实现，编译通过。
- [ ] `plugin.json` 包含完整字段与纯几何 `icon`，`version` 与最新 Release tag（去掉 `v`）一致，`source_sha256` 匹配 `plugin.cs`。
- [ ] 如保留旧版 `icon.png`，为 48–512px 的 1:1 PNG、≤256 KiB，并在 `plugin.json` 写入匹配的 `icon_sha256`。
- [ ] 新插件条目由 `tools/sync_registry.py --add` 生成；没有手改版本、哈希、Star、发布时间或图标。
- [ ] 已运行 `python3 tools/validate_registry.py` 通过。
- [ ] 插件 Id、显示名称在全市场唯一。
- [ ] PR 中如实说明插件权限、网络访问、写入位置和隐私影响。

安全问题和违规插件请通过主仓库的 [SECURITY.md](https://github.com/jiekemt/CapsLockLite/blob/main/SECURITY.md) 私下报告，或联系维护者。
