# 插件申报流程

> 插件市场不接受客户端上传或在市场仓库直接放插件代码；新插件通过 GitHub Pull Request 申报，后续版本通过官方同步 + 人工审批发布。

## 1. 准备插件仓库

1. 新建公开 GitHub 仓库，名称为 `capslocklite-plugin-<slug>`（见 [NAMING.md](NAMING.md)）。
2. 复制 [examples/plugin-template](../examples/plugin-template) 的 `plugin.cs`、`plugin.json` 到仓库根目录，再添加自己的 `README.md` 与 `LICENSE`。
3. 把 `plugin.cs` 修改成实际插件；`plugin.json` 中的 `id`、`name`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256` 与 `icon` 要与插件一致。
4. 计算源码哈希并写入 `source_sha256`：

   ```powershell
   (Get-FileHash .\plugin.cs -Algorithm SHA256).Hash.ToLowerInvariant()
   ```

5. 在 `plugin.json` 的 `icon` 字段写入纯几何矢量图标（不允许颜色，格式见 [PLUGIN_CONVENTIONS.md](PLUGIN_CONVENTIONS.md#图标数据)）。官方同步和审批会从这份 `plugin.json` 一次读取图标与全部清单字段。
6. 如需要兼容旧版客户端，把 `icon.png`（1:1、48–512px、≤256 KiB）放到根目录，并计算 `icon_sha256` 写入 `plugin.json` 的 `icon_sha256`（可选）。新版客户端不读取该文件。
7. 在 README 中说明插件用途、动作、权限、写入位置和是否联网。

## 2. 本地验证

- 在 Windows 10/11 上启动 CapsLock Lite，确认版本至少为 `min_host_version`。
- 将 `plugin.cs` 拖入「插件」页或使用右键「导入插件…」，确认能编译并加载；信任后测试动作和设置。
- 检查 `plugin.json.version` 与即将创建的 tag 一致，`source_sha256` 在最后一次修改 `plugin.cs` 后已更新，`icon` 能通过市场校验器检查。
- 如需要审查日志，可查看 CapsLock Lite 插件列表或错误日志 `%APPDATA%\CapsLockLite\error.log`。

## 3. 发布 Release

1. 提交所有文件并推送，工作区保持干净。
2. 创建 tag：

   ```powershell
   git tag v1.0.0
   git push origin v1.0.0
   ```

3. 在 GitHub 仓库的 Releases 页面以该 tag 发布正式 Release（不要勾选 prerelease，也不要保存为 draft）。
4. 发布后确认 GitHub API 的 `releases/latest` 返回该 tag；初始上架和后续审批都只接受正式 Release。

## 4. 向市场提交 PR

1. Fork <https://github.com/jiekemt/CapsLockLite-Plugins>。
2. 在本地运行以下命令生成完整名单条目。该工具只读取一次该 Release 的 `plugin.json` 输出全部清单字段与 `icon`，并用 GitHub API 获取 `stars` 和 Release 的 `published_at`：

   ```bash
   export GITHUB_TOKEN=<你的 GitHub Token>   # 建议提供，避免匿名 API 限流
   python3 tools/sync_registry.py --add <owner>/capslocklite-plugin-<slug> --name "你的插件显示名"
   python3 tools/validate_registry.py
   ```

   `name` 必须与 `plugin.json.name` 完全一致；`added_at` 默认取当前时间并以 UTC（`Z`）写入名单，可用 `--added-at "2026-12-31 08:00"` 按北京时间指定，维护者合并时可按实际合并时间调整。名称查重会先做 Unicode NFKC 规范化、折叠连续空白并忽略大小写，与已有插件重名会直接失败并列出冲突插件。不要手写版本、Star、描述、SHA、图标或其他字段。
3. 保持 `schema_version` 为 `2`，提交更新后的 `plugins.json`。**不再需要提交 `icons/<slug>.json` 或运行 `sync_icons.py`。**
4. 提交 PR，按模板说明权限、网络访问、许可证和本地验证结果。
5. 等待 GitHub Actions 校验通过和人工审查；审查规则见 [REVIEW.md](REVIEW.md)。

## 5. 维护者合并与后续更新

- 维护者审查通过后合并 PR。新插件的初始版本随该 PR 一并审查（含 `plugin.json.icon`），合并后客户端下一次刷新市场即可一次读取 `plugins.json` 看到并安装它。
- 插件后续发布新版本（包括只改图标或申请改名）时，作者只需在自己的仓库发布新 Release，无需再改市场仓库。官方每小时同步会创建/更新待审查 issue（名称变更会单独标注）；维护者重新审查后手动运行 **approve-plugin** 工作流写入新版本，客户端才会收到更新。详见 [UPDATES.md](UPDATES.md)。

## 常见退回原因

- 仓库名、文件名或插件 Id 不符合规则；
- 没有正式 Release、tag 与版本不一致、发布内容与清单哈希不匹配；
- 缺少许可证/README，或未说明高权限/联网行为；
- 源码使用了 C# 6+ 语法、多个 `IPlugin` 实现或需要额外文件；
- `plugin.json` 缺少 `icon`，或图标数据越界、含颜色字段、在 48px 下无法辨认；
- `name` 与 `plugin.json.name` 不一致，改名后的新名称与市场内已有插件重名（规范化后比较），或手改/伪造了工具生成的版本、Star、SHA、发布时间、图标等字段；
- 直接调用 `--approve` 试图发布未经过审查的版本。
