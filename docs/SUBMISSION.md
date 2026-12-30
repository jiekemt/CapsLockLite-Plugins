# 插件申报流程

> 插件市场不接受客户端上传或在市场仓库直接放插件代码；所有申报都在 GitHub 上通过 Pull Request 完成。

## 1. 准备插件仓库

1. 新建公开 GitHub 仓库，名称为 `capslocklite-plugin-<slug>`（见 [NAMING.md](NAMING.md)）。
2. 复制 [examples/plugin-template](../examples/plugin-template) 的 `plugin.cs`、`plugin.json` 到仓库根目录，再添加自己的 `README.md` 与 `LICENSE`。
3. 把 `plugin.cs` 修改成实际插件；`plugin.json` 中的 `id`、`name`、`version`、`author`、`description`、`license`、`min_host_version` 要与插件一致。
4. 计算源码哈希并写入 `source_sha256`：

   ```powershell
   (Get-FileHash .\plugin.cs -Algorithm SHA256).Hash.ToLowerInvariant()
   ```

5. 如需要兼容 1.33.3 及更早的客户端，把旧版 `icon.png`（1:1、48–512px、≤256 KiB）放到根目录，并计算 `icon_sha256` 写入 `plugin.json` 的 `icon_sha256`（可选）。新版客户端不再读取该文件，市场图标将在 PR 步骤中提供。
6. 在 README 中说明插件用途、动作、权限、写入位置和是否联网。

## 2. 本地验证

- 在 Windows 10/11 上启动 CapsLock Lite，确认版本至少为 `min_host_version`。
- 将 `plugin.cs` 拖入「插件」页或使用右键「导入插件…」，确认能编译并加载；信任后测试动作和设置。
- 检查 `plugin.json.version` 与即将创建的 tag 一致，`source_sha256` 在最后一次修改 `plugin.cs` 后已更新。
- 如需要审查日志，可查看 CapsLock Lite 插件列表或错误日志 `%APPDATA%\CapsLockLite\error.log`。

## 3. 发布 Release

1. 提交所有文件并推送，工作区保持干净。
2. 创建 tag：

   ```powershell
   git tag v1.0.0
   git push origin v1.0.0
   ```

3. 在 GitHub 仓库的 Releases 页面以该 tag 发布正式 Release（不要勾选 prerelease，也不要保存为 draft）。
4. 发布后确认 GitHub API 的 `releases/latest` 返回该 tag；客户端只读取最新正式 Release。
5. 以后再发布新版本，只需重复更新版本/hash、提交、打新 tag、发布新 Release；不需要再次修改市场名单。

## 4. 向市场提交 PR

1. Fork <https://github.com/jiekemt/CapsLockLite-Plugins>。
2. 在 `icons/<slug>.json` 新建矢量图标数据（`<slug>` 即仓库名去掉 `capslocklite-plugin-` 前缀）。图标数据只描述几何，不允许颜色；格式与限制见 [PLUGIN_CONVENTIONS.md](PLUGIN_CONVENTIONS.md#图标数据)。
3. 编辑 `plugins.json`，在 `plugins` 数组中追加一条包含 `name`、`repo`、`added_at` 的记录（`icon` 由下一步写入）：

   ```json
   {
     "name": "你的插件显示名",
     "repo": "https://github.com/<owner>/capslocklite-plugin-<slug>",
     "added_at": "2026-12-30T10:00:00Z"
   }
   ```

4. 运行 `python3 tools/sync_icons.py`，把 `icons/<slug>.json` 同步进 `plugins.json` 对应条目的 `icon` 字段；同时提交图标源文件和 `plugins.json`。
5. 保持 `schema_version` 为 `1`；`added_at` 为 UTC 收录时间（`YYYY-MM-DDTHH:MM:SSZ`），维护者合并时可按实际合并时间更新。最终每条记录严格只包含 `name`、`repo`、`added_at`、`icon`，不要写入版本、Star、描述、SHA 或其他字段。
6. 提交 PR，按模板说明权限、网络访问、许可证和本地验证结果。
7. 等待 GitHub Actions 校验通过和人工审查；审查规则见 [REVIEW.md](REVIEW.md)。

## 5. 维护者合并

维护者审查通过后合并 PR。合并到 `main` 后，客户端下一次刷新市场即可按 `plugins.json` 读取插件仓库的 GitHub 信息和最新 Release。

## 常见退回原因

- 仓库名、文件名或插件 Id 不符合规则；
- 没有正式 Release、tag 与版本不一致、发布内容与清单哈希不匹配；
- 缺少许可证/README，或未说明高权限/联网行为；
- 源码使用了 C# 6+ 语法、多个 `IPlugin` 实现或需要额外文件；
- `plugins.json` 中写了多余字段、缺少 `icon` 或 `icon` 与 `icons/<slug>.json` 不一致（请运行 `python3 tools/sync_icons.py`）；
- `name` 与 `plugin.json.name` 不一致，或图标数据越界、含颜色字段、在 48px 下无法辨认。
