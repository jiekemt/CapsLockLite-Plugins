# 插件仓库约定

每个进入市场的插件必须是独立的公开 GitHub 仓库，仓库名和插件 Id 遵循 [NAMING.md](NAMING.md)。

## 仓库根目录

```text
capslocklite-plugin-<slug>/
  plugin.cs        必需：唯一源码入口，只含一个 public IPlugin 实现
  plugin.json      必需：插件清单与源码哈希
  icon.png         可选：1:1 PNG 图标；不提供时客户端绘制名称首字符
  README.md        必需：用途、使用方式、权限与网络访问说明
  LICENSE          必需：开源许可证
```

插件只能是单个 C# 源文件，不能拆成多个 `.cs` 或附带运行时程序集。运行环境为 .NET Framework 4.8，插件由宿主使用 `/langversion:5` 编译并引用 `CapsLockLite.exe`，因此只能使用 C# 5 语法。完整 API 与限制见 [PLUGIN.md](https://github.com/jiekemt/CapsLockLite/blob/main/PLUGIN.md)。

## `plugin.json`

UTF-8 JSON，严格只包含以下字段（`icon_sha256` 可选）：

| 字段 | 类型 | 约束 |
| --- | --- | --- |
| `schema_version` | integer | 固定为 `1` |
| `id` | string | 小写点分反向域名；全市场唯一；最长 64 字符 |
| `name` | string | 与市场 `plugins.json` 中的 `name` 完全一致；1–60 字符 |
| `version` | string | 严格 `MAJOR.MINOR.PATCH`；必须等于最新 Release tag 去掉 `v` |
| `author` | string | 1–60 字符 |
| `description` | string | 1–160 字符，单行说明 |
| `license` | string | 1–40 字符，如 `MIT` |
| `min_host_version` | string | 最低宿主版本，`MAJOR.MINOR.PATCH`；当前市场最低为 `1.32.1` |
| `source_sha256` | string | `plugin.cs` 的 SHA-256，64 位小写十六进制 |
| `icon_sha256` | string | 可选；存在 `icon.png` 时必填，为该文件的 SHA-256 |

示例见 [examples/plugin-template/plugin.json](../examples/plugin-template/plugin.json)。

## `icon.png`

- 仅支持 PNG；必须为 1:1 正方形，边长 48–512 像素，文件不超过 256 KiB。
- 图标由插件仓库提供；客户端下载后裁成圆角方形绘制。
- 未提供、下载失败、尺寸/格式无效或非正方形时，客户端会用审核名称的首个 Unicode 字符绘制回退图标，不影响插件安装。
- `icon.png` 的 SHA-256 必须与 `plugin.json.icon_sha256` 一致；不提供图标时不要写 `icon_sha256` 字段。

## 发布版本

1. 更新 `plugin.json.version` 为新的 `X.Y.Z`，并重新计算 `source_sha256`（图标变化时同时更新 `icon_sha256`）。
2. 提交 `plugin.cs`、`plugin.json` 和必要的 `icon.png`。
3. 创建与版本一致的 tag：`vX.Y.Z`。
4. 在该 tag 上发布正式 GitHub Release，不要勾选 prerelease 或保持 draft。
5. 同一 tag 发布后不得移动、删除或复用；任何已发布文件的修改都必须使用新版本号和新 tag。

客户端只读取最新正式 Release（GitHub `releases/latest`），再按该 tag 读取 `plugin.json`、`plugin.cs`、`icon.png`，不读取默认分支上的文件。

## 运行时边界

- 插件与宿主同进程运行，拥有当前用户权限，没有沙箱；必须在 README 和 PR 中说明高权限、文件写入、注册表、网络访问等行为。
- 插件不能注册系统级全局热键、不能新增左侧导航页、不能覆盖内置动作；动作 Id 由宿主自动加 `plugin.` 前缀。
- 请使用唯一的反向域名插件 Id，避免与市场中其他插件冲突；CI 会检查 Id 在名单中唯一。
- 兼容性以客户端实际编译结果为准；`min_host_version` 仅用于提前拦截旧宿主。
