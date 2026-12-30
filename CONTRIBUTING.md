# 贡献插件

感谢你为 CapsLock Lite 插件市场提交插件！**所有贡献都在 GitHub 上通过 Pull Request 完成，客户端不能上传插件。**

## 新插件上架

1. 把插件放在独立的公开 GitHub 仓库中，仓库名符合 `capslocklite-plugin-<slug>`，并添加 `capslocklite-plugin`、`capslocklite` 主题。
2. 仓库根目录放好 `plugin.cs`、`plugin.json`、`README.md`、`LICENSE`。`icon.png` 仅用于兼容旧版客户端，可选；新版客户端使用市场仓库的矢量图标。完整约定见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)，命名见 [docs/NAMING.md](docs/NAMING.md)。
3. 提升 `plugin.json.version`、验证 `source_sha256`（如有旧版 `icon.png` 再验证 `icon_sha256`），提交源码与清单，创建匹配的 `vX.Y.Z` tag 并发布正式 GitHub Release（不能是 draft 或 prerelease）。
4. 在本地 CapsLock Lite 中手动导入 `plugin.cs` 测试：可编译、可加载、动作可触发、权限行为符合 README 描述。
5. Fork 本仓库，在 `icons/<slug>.json` 新建矢量图标数据（`<slug>` 为仓库名去掉 `capslocklite-plugin-` 前缀）。格式与限制见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md#图标数据)。
6. 在本地运行以下命令生成完整记录（需要能访问 GitHub API；建议设置 `GITHUB_TOKEN` 以避免匿名限流）：

   ```bash
   python3 tools/sync_registry.py --add <owner>/capslocklite-plugin-<slug> --name "插件显示名称"
   python3 tools/sync_icons.py
   python3 tools/validate_registry.py
   ```

   该命令会校验并写入当前最新正式 Release 的 `id`、`version`、作者、描述、许可证、`min_host_version`、`source_sha256`、`published_at`、`stars` 与 `icon`。`name` 必须与 `plugin.json.name` 完全一致；`added_at` 默认取当前 UTC 时间，维护者合并时可按实际合并时间调整。**不要手写或伪造版本、哈希、Star 等爬取字段。**
7. 提交 `icons/<slug>.json` 与更新后的 `plugins.json`，按 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 说明权限、网络访问、许可证和本地验证结果。
8. 维护者按规定审查后合并；合并后客户端下一次刷新即可从 `plugins.json` 读取插件与图标。初始版本随该 PR 一并审查，不另行走版本审批。

## 已收录插件发布新版本

**作者无需再次修改 `plugins.json` 或提交市场 PR。** 按 [docs/UPDATES.md](docs/UPDATES.md) 在插件自己的仓库提升版本、更新哈希并发布新的正式 GitHub Release 即可。

- 市场官方每日自动同步会校验新版本并在发现更新时创建/更新 `plugin-review` issue，**不会自动写入名单，也不会立即向客户端分发**。
- 维护者重新审查新版本源码、权限与行为后，手动运行 **approve-plugin** 工作流提交审批版本；审批通过后客户端才能看到并安装该版本。
- 未通过审查的版本继续由客户端分发原已审核版本。

## 修改图标或收录信息

- 新版矢量图标变化：向本仓库提交 PR，修改 `icons/<slug>.json` 并运行 `python3 tools/sync_icons.py`，无需提升插件版本。
- 显示名称、仓库地址或收录状态变化：提交 PR 并说明原因；如果涉及插件清单名称变更，还需要插件仓库发布与市场名一致的新版本并走审批流程。
- 旧版 `icon.png` 变化仍需在插件仓库提升版本并发布新 Release（仅影响旧版客户端）。

## 检查清单

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，仓库公开、非归档，包含许可证与 README。
- [ ] `plugin.cs` 仅使用 C# 5 语法，只有一个公开 `IPlugin` 实现，编译通过。
- [ ] `plugin.json.version` 与最新 Release tag（去掉 `v`）一致，`source_sha256` 匹配 `plugin.cs`。
- [ ] 已在 `icons/<slug>.json` 提供单色几何矢量图标，并运行 `python3 tools/sync_icons.py`。
- [ ] 如保留旧版 `icon.png`，为 48–512px 的 1:1 PNG、≤256 KiB，并在 `plugin.json` 写入匹配的 `icon_sha256`。
- [ ] 新插件条目由 `tools/sync_registry.py --add` 生成，字段完整；已运行 `python3 tools/validate_registry.py` 通过。
- [ ] 插件 Id、显示名称在全市场唯一。
- [ ] PR 中如实说明插件权限、网络访问、写入位置和隐私影响。

安全问题和违规插件请通过主仓库的 [SECURITY.md](https://github.com/jiekemt/CapsLockLite/blob/main/SECURITY.md) 私下报告，或联系维护者。
