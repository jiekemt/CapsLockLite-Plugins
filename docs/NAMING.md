# 命名规则

统一的命名格式是为了让所有开源 CapsLock Lite 插件在 GitHub 上容易被查找、识别和审查。

## GitHub 仓库

- 格式：`capslocklite-plugin-<slug>`，全部小写 ASCII。
- `<slug>` 使用短横线分词：`[a-z0-9]+(?:-[a-z0-9]+)*`，长度 2–40 字符。
- 整个仓库名不超过 60 字符，例如：`capslocklite-plugin-ime-tools`。
- 仓库必须公开、非归档，添加 GitHub topics：`capslocklite-plugin` 和 `capslocklite`。
- 市场名单中的 `repo` 必须使用 `https://github.com/<owner>/<repo>` 形式，不要带 `.git`、查询参数或锚点。

## 插件显示名称

- 新插件上架时 `plugins.json.name` 与 `plugin.json.name` 必须完全一致；已上架插件审批新版本时可按下方规则申请改名。名称 1–60 字符，不能包含换行、制表符。
- 名称在整个名单中不能重复（比较时做 Unicode NFKC 规范化、折叠连续空白并忽略大小写）。
- 市场矢量图标缺失或无效时，客户端取名称的第一个 Unicode 文本元素作为回退图标字符；因此名称开头不能是空白。
- 已上架插件可以在新版本中申请改名：`plugin.json.name` 规范化后必须与市场内其他插件不重名；经人工审查并通过 `approve-plugin` 审批后，`plugins.json.name` 与新版本一起更新。未通过审批时客户端继续显示原名称。

## 插件 Id

- 沿用主程序规则：小写字母、数字、下划线、短横线组成的点分标识，至少两段，例如 `com.example.screenshot`。
- 最长 64 字符，必须是反向域名风格且在整个市场中唯一。
- 插件动作 Id 在插件内部唯一，由宿主拼接为 `plugin.<插件Id>.<动作Id>`。

## 版本号与 tag

- `plugin.json.version` 使用严格的 `MAJOR.MINOR.PATCH` 三段数字，不写 `v` 前缀，不使用 prerelease 或 build 后缀。
- GitHub Release tag 必须是 `vMAJOR.MINOR.PATCH`，并等于 `v` + `plugin.json.version`，例如版本 `1.4.0` 对应 tag `v1.4.0`。
- 任何对 `plugin.cs`、`plugin.json` 或旧版兼容 `icon.png` 的已发布修改都必须使用更高版本和新 tag，不能移动旧 tag。
- 市场矢量图标写在插件发行版 `plugin.json` 的 `icon` 字段中，随 `plugin.json` 属于插件 Release；修改图标必须提升版本并发布新 tag/Release，再经重新审查批准后分发。
- 新版本发布后必须等待官方同步发现并由维护者重新审查；`plugins.json.version` 只在审批通过后更新，客户端按该版本字段分发。

## 收录时间

- `plugins.json.added_at` 使用 UTC 时间，格式固定为 `YYYY-MM-DDTHH:MM:SSZ`，例如 `2026-12-30T10:00:00Z`（即北京时间 `2026-12-30 18:00`）。面向维护者的同步报告、issue 与审批日志统一按北京时间展示，`--added-at` 也接受北京时间 `YYYY-MM-DD HH:MM[:SS]` 并自动转换为 UTC 存储。
- 它表示插件首次上架市场的时间，由申报 PR 填写、维护者在合并时确认；不是插件仓库创建时间或插件版本发布时间。

## 文件名

- 固定源码名：`plugin.cs`。
- 固定清单名：`plugin.json`。
- 新版市场矢量图标：写在 `plugin.json` 的 `icon` 字段中（不再使用市场仓库的 `icons/<slug>.json`）。
- 旧版兼容图标名（插件仓库，可选）：`icon.png`。
- 必需文档：`README.md`、`LICENSE`。
