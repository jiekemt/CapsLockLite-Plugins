# 插件仓库约定

每个进入市场的插件必须是独立的公开 GitHub 仓库，仓库名和插件 Id 遵循 [NAMING.md](NAMING.md)。

## 仓库根目录

```text
capslocklite-plugin-<slug>/
  plugin.cs        必需：唯一源码入口，只含一个 public IPlugin 实现
  plugin.json      必需：插件清单与源码哈希
  icon.png         可选：仅旧版客户端使用的兼容 PNG；新版客户端忽略
  README.md        必需：用途、使用方式、权限与网络访问说明
  LICENSE          必需：开源许可证
```

插件只能是单个 C# 源文件，不能拆成多个 `.cs` 或附带运行时程序集。运行环境为 .NET Framework 4.8，插件由宿主使用 `/langversion:5` 编译并引用 `CapsLockLite.exe`，因此只能使用 C# 5 语法。完整 API 与限制见 [PLUGIN.md](https://github.com/jiekemt/CapsLockLite/blob/main/PLUGIN.md)。

## `plugin.json`

UTF-8 JSON，严格只包含以下字段（`icon_sha256` 仅兼容旧版客户端，可选）：

| 字段 | 类型 | 约束 |
| --- | --- | --- |
| `schema_version` | integer | 固定为 `1` |
| `id` | string | 小写点分反向域名；全市场唯一；最长 64 字符 |
| `name` | string | 1–60 字符；新插件上架时必须与 `plugins.json.name` 完全一致；已上架插件可在新版本中申请改名，但规范化后必须全市场唯一，审批通过后更新市场名单名称 |
| `version` | string | 严格 `MAJOR.MINOR.PATCH`；必须等于 Release tag 去掉 `v` |
| `author` | string | 1–60 字符 |
| `description` | string | 1–160 字符，单行说明 |
| `license` | string | 1–40 字符，如 `MIT` |
| `min_host_version` | string | 最低宿主版本，`MAJOR.MINOR.PATCH`；当前市场最低为 `1.32.1` |
| `source_sha256` | string | `plugin.cs` 的 SHA-256，64 位小写十六进制 |
| `icon_sha256` | string | 可选；仅旧版客户端使用，存在 `icon.png` 时必填，为该文件的 SHA-256 |

示例见 [examples/plugin-template/plugin.json](../examples/plugin-template/plugin.json)。

## 市场名单如何承载这些数据

市场仓库的 `plugins.json`（schema v2）是客户端的**唯一市场数据源**。每条记录把渲染列表和安装所需的字段全部内嵌：

- 基本展示：`name`、`repo`、`added_at`、`stars`、`icon`；
- 审核通过的清单：`id`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256`；
- 已审核 Release 的发布时间：`published_at`。

这些字段由官方爬虫校验后生成，提交 PR 时不要手工描述或篡改；`version`、`source_sha256`、`published_at` 只有在版本通过重新审查后才会更新。

官方同步与审查：

- 每小时计划任务运行 `tools/sync_registry.py --sync`，只自动更新 `stars` 等非版本元数据；发现更新版本时只写待审查报告/issue，不改写已审核版本字段。
- 人工审查通过后，通过手动触发的 `approve-plugin` 工作流写入审核版本（或维护者运行 `tools/sync_registry.py --approve owner/repo --version X.Y.Z`）。
- 客户端打开或刷新市场只请求一次 `plugins.json`，不再调用每个插件仓库的 GitHub API；安装时只按已审核版本 tag 下载 `plugin.cs`，并校验名单中的 `source_sha256`。

## 发布版本

1. 更新 `plugin.json.version` 为新的 `X.Y.Z`，并重新计算 `source_sha256`（如同时更新旧版 `icon.png`，再更新 `icon_sha256`）。
2. 提交 `plugin.cs`、`plugin.json` 和可选的旧版 `icon.png`。
3. 创建与版本一致的 tag：`vX.Y.Z`。
4. 在该 tag 上发布正式 GitHub Release，不要勾选 prerelease 或保持 draft。
5. 同一 tag 发布后不得移动、删除或复用；任何已发布文件的修改都必须使用新版本号和新 tag。
6. 等待官方同步发现并由维护者重新审查；审查通过写入 `plugins.json` 前，客户端仍只分发上一个已审核版本。

## 图标数据

新版客户端的市场图标来自**插件发行版的 `plugin.json.icon`**。图标与版本号、简介、作者、`source_sha256` 等一起随 Release 发布，官方同步读取一次 `plugin.json` 即可得到全部清单与图标，审批通过后写入市场仓库 `plugins.json` 对应条目的 `icon`；客户端再用当前主题的单一强调色绘制，保证全市场风格统一。数据本身不能携带颜色。

- 图标写在插件仓库根目录的 `plugin.json` 中，字段名为 `icon`。
- 不再需要向市场仓库提交 `icons/<slug>.json`；市场仓库不接受独立图标 PR。
- 修改图标必须按发布新版本处理：提升 `plugin.json.version`、更新 `source_sha256`、打新 tag、发布正式 Release，然后重新审查通过后才会分发。
- 图标最多 64 个图元、合计 256 个坐标点；所有坐标必须位于 `viewBox` 内，并且必须能在 48×48px 的列表图标中清楚辨认。
- 颜色只允许在客户端绘制阶段由主题决定：`stroke` 为强调色线条，`solid` 为强调色实心填充，`tint` 为同色系浅填充。数据中出现颜色字段会被校验器与客户端拒绝。

### 几何格式

```json
{
  "viewBox": 64,
  "stroke": 4.2,
  "shapes": [
    {"type":"rect","x":14,"y":8,"w":36,"h":48,"r":9,"paint":"tint"},
    {"type":"rect","x":14,"y":8,"w":36,"h":48,"r":9,"paint":"stroke"},
    {"type":"circle","cx":24,"cy":20,"r":2.4,"paint":"solid"},
    {"type":"line","points":[[27,51],[37,51]],"paint":"stroke"}
  ]
}
```

| 字段 / 图元 | 约束 |
| --- | --- |
| `viewBox` | 24–128 的整数；默认 64 |
| `stroke` | 1–8 的全局线宽；默认 4.2 |
| `shapes` | 1–64 个图元，按数组顺序绘制 |
| `line` | 2–64 个点的折线；`paint` 只能为 `stroke`；可用 `width` 覆盖线宽（1–14） |
| `polygon` | 3–64 个点的闭合多边形；`paint` 为 `stroke` / `tint` / `solid` |
| `circle` | `cx`、`cy`、`r`；`r` 至少 0.5；`paint` 为 `stroke` / `tint` / `solid` |
| `rect` | `x`、`y`、`w`、`h`、可选圆角 `r`；`paint` 为 `stroke` / `tint` / `solid` |
| `arc` | `cx`、`cy`、`r`、`start`、`sweep`（角度）；`paint` 只能为 `stroke` |

图标按 64×64 视图框设计，客户端会把线条与端点处理成圆头、圆角连接，并在图标绘制的物理像素尺寸上做 4× 超采样合成后缩放。设计时请保持留白、单一视觉重心和一致的线条粗细。

### 旧版客户端兼容

- 插件仓库仍可选带 `icon.png`（1:1、48–512px、≤256 KiB），供旧版客户端使用；`plugin.json.icon_sha256` 必须与它匹配。
- 新版客户端完全忽略插件仓库的 `icon.png` 与 `icon_sha256`；市场图标只取市场名单中内嵌的 `icon`。
- 旧版 `icon.png` 的改动只影响旧版客户端，仍需按旧规则提升插件版本并发布新 Release；新版矢量图标同样随新版 Release 发布并重新审查。

## 运行时边界

- 插件与宿主同进程运行，拥有当前用户权限，没有沙箱；必须在 README 和 PR 中说明高权限、文件写入、注册表、网络访问等行为。
- 插件不能注册系统级全局热键、不能新增左侧导航页、不能覆盖内置动作；动作 Id 由宿主自动加 `plugin.` 前缀。
- 请使用唯一的反向域名插件 Id，避免与市场中其他插件冲突；CI 会检查 Id 在名单中唯一。
- 兼容性以客户端实际编译结果为准；`min_host_version` 仅用于提前拦截旧宿主。
