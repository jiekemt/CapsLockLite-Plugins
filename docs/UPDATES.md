# 更新规则

## 插件作者

1. 每次修改 `plugin.cs`、`plugin.json`（包括 `description`、`icon` 等任何清单字段）或旧版兼容 `icon.png`，都必须提升 `plugin.json.version`（严格 `MAJOR.MINOR.PATCH`）。
2. 重新计算并更新 `plugin.json.source_sha256`；如同时更新旧版 `icon.png`，同步更新 `icon_sha256`。
3. 提交修改后创建新的 tag `vX.Y.Z` 并发布正式 GitHub Release。
4. 不移动、不删除、不复用已经发布过的 tag；不发布 draft/prerelease 作为最新版本。
5. **发布新 Release 不等于已向用户分发。** 市场仓库的官方同步发现新版本后只会列出待审查项；维护者重新审查源码、权限、行为与图标并执行审批后，新版本才会写入 `plugins.json`。
6. 插件作者不需要为版本更新提交市场仓库 PR，也不要手改 `plugins.json` 的版本、源码哈希、发布时间或图标。新版本未通过审查时，客户端继续显示并分发原已审核版本。
7. **图标写在插件发行版的 `plugin.json.icon` 字段中。** 修改图标必须提升版本并发布新 Release，与代码更新走同样的重新审查流程；不再需要向市场仓库提交 `icons/<slug>.json`，也不需要运行 `sync_icons.py`。旧版 `icon.png` 的改动仍按第 1–4 条处理。
8. 建议在插件仓库保留 `CHANGELOG.md` 并在 GitHub Release 中写明变化、兼容性和权限变化。
9. **已上架插件可以申请改名。** 在新版本中把 `plugin.json.name` 改为新名称并提升版本；新名称在 Unicode NFKC 规范化、折叠连续空白并忽略大小写后必须与市场内其他插件不重名。官方同步会把名称变更列入待审查报告，维护者人工审查通过后由 `approve-plugin` 写入 `plugins.json.name`；与已有插件重名时无法登记或批准。

## 官方自动同步

`.github/workflows/sync-registry.yml` 由 Cloudflare Worker 的 Cron Trigger 每小时整点（UTC 第 0 分钟，即北京时间整点）通过 `workflow_dispatch` 触发运行（GitHub 原生 `schedule: 0 * * * *` 作兜底；任何来源都可能延迟或跳过），也可手动触发：

1. `tools/sync_registry.py --sync` 按 `plugins.json` 名单读取每个仓库的 GitHub 元数据（Star）与最新正式 Release（tag 与 `published_at`）——这是每个插件仅有的两个 GitHub API 请求。
2. 自动更新 `stars`；同名版本内容与已审核记录不一致时只报告警告，不改写已审核字段。
3. 若 GitHub 上存在比名单更新的正式版本，读取该 tag 的 `plugin.json` 一次得到版本、名称、作者、简介、许可证、最低宿主版本、`source_sha256` 与 `icon`；再读取 `plugin.cs` 校验哈希（原始文件读取，不占 GitHub API 配额）。**不会更新版本/哈希/发布时间/图标/名称**；只将仓库、已审核版本、待审查版本、名称变更（如有）、发布时间（北京时间）与源码哈希写入 `plugin-review` issue。新版本 `plugin.json` 缺少 `icon` 时不会登记审批并会在同步提示中报告；新名称与已上架插件重名时也会拒绝登记并报告。
4. `.github/workflows/approve-plugin.yml` 只能由有写权限的维护者手动触发：填写 `repository` 与 `version` 后，工具重新校验指定 tag 的 Release、`plugin.json`、`plugin.cs` 与哈希，并把该版本的清单字段（含 `name` 改名，前提是新名称全市场唯一）和 `icon` 一并写入 `plugins.json` 的该插件条目。未通过人工审查不应触发。

### AI 预审（辅助，不代替人工）

- `sync-registry` 成功后，`.github/workflows/ai-review.yml` 会自动运行（也可以在 Actions 中手动触发，勾选 `force` 可忽略已有同版本预审结果重新生成）。
- 工作流使用内置 `GITHUB_TOKEN` 与 `copilot-requests: write` 权限调用 GitHub Copilot CLI（`@github/copilot`，版本固定在工作流中；GitHub Models 已于 2026-07-30 退役，因此不再使用）。Copilot CLI 以无工具模式运行：`--available-tools` 不开放任何工具，同时禁用内置 MCP 与仓库自定义指令，在空临时目录中仅通过 stdin 读取提示词。
- 对每个待审查版本，脚本把上一已审核版本与待审查版本的 `plugin.json`（省略图标矢量）和 `plugin.cs` 差异/源码（大文件会截断并提示）作为不可信数据送入模型，将风险摘要、发现与建议人工核查项写入当前 `plugin-review` issue 的**同一条** AI 预审评论；后续运行更新这条评论，不重复刷屏。模型不会执行插件代码。
- 同一批待审版本（仓库、版本、发布时间、源码 SHA-256、模型配置均相同）只生成一次；待审版本或配置变化后自动重新生成。模型默认使用 Copilot CLI 的默认模型，可在仓库变量 `COPILOT_MODEL` 中指定（例如服务端可用的模型名）；AI 用量计入仓库所有者的 Copilot 配额。
- 材料中的提示注入仍可能影响模型输出，因此报告仅是线索，**不得作为审批依据**，人工审查与 `approve-plugin` 手动触发仍是必需步骤。

**时间展示约定**：同步报告、issue 与审批日志中的同步运行时间、Release 发布时间均按北京时间（UTC+8）展示；`plugins.json` 内的 `added_at` / `published_at` 仍保存为 UTC `YYYY-MM-DDTHH:MM:SSZ`，由工具自动转换，维护者无需手动换算。

## 客户端如何判断更新

- 客户端打开或刷新市场只请求一次 `plugins.json`，一次取得 `name`、`repo`、`added_at`、`stars`、`icon` 以及审核通过的 `id`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256`、`published_at`。
- **不调用 GitHub API 查询插件仓库的 Star、Release 或 `plugin.json`**，因此客户端的市场刷新不再消耗逐个插件的 GitHub API 配额。
- 安装/更新时只按名单中的已审核版本 tag 下载 `plugin.cs`，并校验其 SHA-256 与名单中的 `source_sha256` 一致；网络失败、哈希不符或版本被下架时不会替换现有插件。
- 对已通过市场安装的插件，将名单中的版本/源码哈希与本地安装记录比较：哈希不同且版本更高（或同版本内容变化）时显示更新。
- 每次正常更新默认弹出确认框，显示仓库、tag、SHA-256 与兼容性信息；用户确认后才信任新哈希并替换源码。
- 用户在设置中开启自动更新后，客户端只为已安装且受信任的市场插件自动安装更新；不自动安装新插件，不修改手动导入的插件。更新后仍会保留插件数据文件。
- 个人插件仓库即使被 GitHub 限流也不会影响客户端市场页面；限流只可能延迟官方同步更新名单。

## 失败与回滚

- tag 内容变化、哈希不匹配、需要更高宿主版本或编译/加载失败时不会替换现有插件。
- 更新失败时恢复旧版本源码、旧信任状态和旧安装记录，并继续使用旧版本。
- 名单请求失败或限流时显示本地缓存与提示，不把未验证的内容当作新版本安装。

## 信任模型

客户端只信任官方市场名单中已审核并写入的版本。插件作者发布新 Release 不会直接到达用户；必须经维护者重新审查后由审批工作流写入 `plugins.json`。关闭自动更新时，每次更新仍需用户确认；开启自动更新即表示接受市场随后审核通过的已收录插件版本。插件仍与宿主同进程运行、没有沙箱，请谨慎选择开启自动更新。
