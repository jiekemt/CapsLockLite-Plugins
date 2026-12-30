# 贡献插件

感谢你为 CapsLock Lite 插件市场提交插件！**贡献流程是在 GitHub 上提交 Pull Request，而不是在客户端上传代码。**

## 提交前准备

1. 把插件放在一个独立的公开 GitHub 仓库中，仓库名符合 `capslocklite-plugin-<slug>`，并添加 `capslocklite-plugin`、`capslocklite` 主题。
2. 仓库根目录放好 `plugin.cs`、`plugin.json`、`README.md`、`LICENSE`。`icon.png` 仅用于兼容 1.33.3 及更早版本的客户端，可选；新版客户端使用市场仓库的矢量图标。完整约定见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)，命名见 [docs/NAMING.md](docs/NAMING.md)。
3. 提升 `plugin.json.version`、验证 `source_sha256`（如有旧版 `icon.png` 再验证 `icon_sha256`），提交源码与清单，创建匹配的 `vX.Y.Z` tag 并发布正式 GitHub Release（不能是 draft 或 prerelease）。
4. 在本地 CapsLock Lite 中手动导入 `plugin.cs` 测试：可编译、可加载、动作可触发、权限行为符合 README 描述。

## 提交 PR

1. Fork 本仓库，在 `icons/<slug>.json` 新建矢量图标数据（`<slug>` 为仓库名去掉 `capslocklite-plugin-` 前缀）。图标数据只含几何，不含颜色；格式与约束见 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md#图标数据)。
2. 在 `plugins.json` 的 `plugins` 数组追加一条记录，先写 `name`、`repo` 与 `added_at`（`icon` 由下一步生成）：

   ```json
   {
     "name": "插件显示名称",
     "repo": "https://github.com/<owner>/capslocklite-plugin-<slug>",
     "added_at": "2026-12-30T10:00:00Z"
   }
   ```

3. 运行 `python3 tools/sync_icons.py`，把 `icons/<slug>.json` 嵌入 `plugins.json` 的 `icon` 字段；提交 `icons/<slug>.json` 与更新后的 `plugins.json`。`icons/*.json` 是图标源文件，`plugins.json` 中的 `icon` 必须与它保持完全一致。
4. `name` 必须与插件仓库最新 Release 中 `plugin.json` 的 `name` 完全一致；`added_at` 填 UTC 收录时间（`YYYY-MM-DDTHH:MM:SSZ`），维护者合并时可按实际合并时间调整。不要填写版本、Star、描述、SHA 或其他字段；`plugins.json` 每条记录严格只包含 `name`、`repo`、`added_at` 与 `icon`。
5. 按 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 填写说明，确认 CI 全部通过。
6. 维护者按规定审查后合并；合并后客户端即可从 `plugins.json` 一次读取插件名单与全部矢量图标。

## 更新已有插件

已收录插件发布新版本时，不需要再次修改 `plugins.json`。只需在插件自己的仓库更新版本、tag 和 GitHub Release，规则见 [docs/UPDATES.md](docs/UPDATES.md)。

只有名称、仓库链接、收录状态或**新版矢量图标**变化时，才需要向本仓库提交 PR：图标改动修改 `icons/<slug>.json` 并运行 `tools/sync_icons.py`，无需提升插件版本；只改动旧版 `icon.png` 时仍需按插件发布规则提升版本。

## 检查清单

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，仓库公开、包含许可证与 README。
- [ ] `plugin.cs` 仅使用 C# 5 语法，只有一个公开 `IPlugin` 实现，编译通过。
- [ ] `plugin.json.version` 与最新 Release tag（去掉 `v`）一致，`source_sha256` 匹配 `plugin.cs`。
- [ ] 已在 `icons/<slug>.json` 提供黑白几何矢量图标，并运行 `python3 tools/sync_icons.py` 同步到 `plugins.json`。
- [ ] 如保留旧版 `icon.png`，为 48–512px 的 1:1 PNG、≤256 KiB，并在 `plugin.json` 写入匹配的 `icon_sha256`。
- [ ] 插件 Id、显示名称在全市场唯一；`plugins.json` 只改动与本次插件相关的 `name`、`repo`、`added_at` 与 `icon`。
- [ ] PR 中如实说明插件权限、网络访问、写入位置和隐私影响。

安全问题和违规插件请通过主仓库的 [SECURITY.md](https://github.com/jiekemt/CapsLockLite/blob/main/SECURITY.md) 私下报告，或联系维护者。
