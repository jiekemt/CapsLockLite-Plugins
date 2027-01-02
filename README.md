# CapsLock Lite 插件市场

这里是 CapsLock Lite 的官方插件名单仓库。客户端固定读取本仓库 `main` 分支的 `plugins.json`，**一次请求即可获得插件市场的全部展示与更新信息**，不再逐个调用各插件仓库的 GitHub API。

## `plugins.json`（schema v2）

每个条目都是完整、自包含的已审核数据：显示信息、审核通过的版本与清单、源码哈希、发布时间、Star 数以及矢量图标。示例：

```json
{
  "schema_version": 2,
  "plugins": [
    {
      "name": "示例插件",
      "repo": "https://github.com/example/capslocklite-plugin-example",
      "added_at": "2026-12-29T14:00:00Z",
      "stars": 12,
      "id": "com.example.plugin",
      "version": "1.2.0",
      "author": "Example",
      "description": "一句话说明插件用途。",
      "license": "MIT",
      "min_host_version": "1.32.1",
      "source_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
      "published_at": "2026-12-29T12:00:00Z",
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

| 字段 | 含义 |
| --- | --- |
| `name` / `repo` / `added_at` | 显示名、GitHub 仓库链接、UTC 收录时间 |
| `stars` | 官方定时同步记录的 GitHub Star 数 |
| `id` / `version` / `author` / `description` / `license` / `min_host_version` / `source_sha256` | 审核通过的 `plugin.json` 清单字段与源码 SHA-256 |
| `published_at` | 该已审核 Release 的 UTC 发布时间（用于“按更新时间排序”） |
| `icon` | 不含颜色的纯几何矢量图标数据，由客户端按主题绘制 |

完整约束见 [schema/plugins.schema.json](schema/plugins.schema.json) 与 [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)。

## 官方同步与版本审查

- **每小时自动同步**：Cloudflare Worker 的 Cron Trigger 在每小时整点（UTC 第 0 分钟，即北京时间整点）调用 `workflow_dispatch` 触发 `.github/workflows/sync-registry.yml`，执行 `python3 tools/sync_registry.py --sync`，按名单统一爬取各仓库元数据、Star 数、最新 Release 及清单/源码哈希；工作流内保留 GitHub 原生 `schedule: 0 * * * *` 作兜底，也可在 Actions 页手动触发。
- **Star 等元数据自动更新**：爬取结果直接提交到 `plugins.json`。
- **AI 预审报告（仅供参考）**：同步发现待审版本后，`.github/workflows/ai-review.yml` 会自动运行（也可在 Actions 中手动触发），通过 GitHub Copilot CLI 对比上一已审核版本与待审查版本的 `plugin.json`/`plugin.cs`，在对应的 `plugin-review` issue 里创建或更新一条 AI 预审报告评论。它使用内置 `GITHUB_TOKEN` 与 `copilot-requests: write` 权限（AI 用量计入仓库所有者的 Copilot 配额，需要可用的 Copilot 订阅），调用 Copilot CLI 时不开放任何工具。AI 预审不会写入 `plugins.json`，也不能触发审批；模型输出可能漏报或误报，最终仍以人工审查为准。
- **新版本必须重新审查**：爬取发现比名单更新的版本时，**不会修改该插件的版本、源码哈希或发布时间**；只创建/更新带 `plugin-review` 标签的 issue 列出待审查版本、哈希和发布时间，客户端仍分发原已审核版本。
- **审批后分发**：维护者人工审查通过后，手动运行 `.github/workflows/approve-plugin.yml` 的 `approve-plugin` 工作流，填入 `repository`（`owner/capslocklite-plugin-<slug>`）与 `version`。工作流重新校验该版本 Release、清单与源码哈希后才写入 `plugins.json`；新版本中的 `plugin.json.name` 若为全市场唯一的新名称，会随审批一起更新 `plugins.json.name`。
- **新插件上架**：在插件的 `plugin.json` 中内嵌矢量 `icon` 并发布正式 Release，然后运行 `python3 tools/sync_registry.py --add owner/repo --name "显示名"` 生成完整条目；初始版本随 PR 一起审查。详见 [docs/SUBMISSION.md](docs/SUBMISSION.md)。

客户端每次刷新市场只请求一次 `plugins.json`（带 ETag/缓存）。安装或更新时只下载名单中**已审核版本** tag 下的 `plugin.cs`，并校验内嵌的 `source_sha256`。插件作者后续发布新 Release 不会自动进入客户端，直到重新审查通过。

**时间约定**：面向审核的同步运行时间、待审查 issue 中的发布时间与审批日志统一使用**北京时间（UTC+8）**，便于维护者直接核对；`plugins.json` 中的 `added_at` 与 `published_at` 仍按 UTC（`Z` 后缀）存储，以保持 schema 与客户端兼容。

官方同步对每个已收录插件只发起 **2 个 GitHub API 请求**（仓库元数据取 Star、`releases/latest` 取 tag 与 `published_at`），其余版本号、名称、作者、简介、许可证、最低宿主版本、`source_sha256` 与 `icon` 均来自该 Release tag 下的一次 `plugin.json` 原始文件读取；`plugin.cs` 仅用于校验哈希，不占 GitHub API 配额。客户端完全不访问这些接口。

## 图标数据

- 市场图标写在**插件发行版**的 `plugin.json` 的 `icon` 字段中，与版本、简介、作者、`source_sha256` 等信息一起随 Release 发布。官方同步读取一次 `plugin.json` 即可获得全部清单数据，审批通过后原样写入 `plugins.json` 的 `icon` 字段，客户端按当前主题的单一强调色绘制。
- `plugin.json.icon` 只允许 `viewBox`、`stroke` 与 `line` / `polygon` / `circle` / `rect` / `arc` 图元，不允许任何颜色字段。
- **修改图标必须提升 `plugin.json.version`、重新计算 `source_sha256`、打新 tag 并发布新 Release**，然后与代码更新一样经过官方同步发现和人工重新审查，审批通过后才会分发。不再需要向市场仓库提交单独的图标文件。
- 市场仓库不再接受或保存 `icons/<slug>.json` 图标源文件。
- 插件仓库里的 `icon.png` 与 `plugin.json.icon_sha256` 仅用于兼容 1.33.4 及更早客户端，新版客户端完全忽略。

## 本地工具

```bash
python3 tools/sync_registry.py --sync --report pending-updates.md   # 同步元数据，版本仅报告
python3 tools/sync_registry.py --add owner/repo --name "显示名"       # 新插件上架条目
python3 tools/sync_registry.py --approve owner/repo --version 1.2.0   # 审查通过后写入版本与图标
python3 tools/validate_registry.py                                  # 离线校验，不需要 GitHub API
```

## 规则与文档

- [docs/PLUGIN_CONVENTIONS.md](docs/PLUGIN_CONVENTIONS.md)：插件仓库目录、清单字段、图标数据与兼容性约定。
- [docs/NAMING.md](docs/NAMING.md)：仓库、插件 Id、版本与命名规则。
- [docs/SUBMISSION.md](docs/SUBMISSION.md)：新插件申报流程。
- [docs/REVIEW.md](docs/REVIEW.md)：自动校验与人工审查规则。
- [docs/UPDATES.md](docs/UPDATES.md)：版本更新、官方同步与客户端更新判断。
- [CONTRIBUTING.md](CONTRIBUTING.md)：贡献入口与检查清单。
- [examples/plugin-template](examples/plugin-template)：最小插件仓库模板。
- [schema/plugins.schema.json](schema/plugins.schema.json)：`plugins.json` 的 JSON Schema。

## 信任说明

插件通过 `plugin.cs` 注入 CapsLock Lite，并与主程序同进程、以当前用户权限运行，没有沙箱。市场仅分发人工审查通过并写入 `plugins.json` 的版本；官方爬虫不会自动发布新版本。安装/更新与自动更新的信任规则见客户端设置与 [PLUGIN.md](https://github.com/jiekemt/CapsLockLite/blob/main/PLUGIN.md)。
