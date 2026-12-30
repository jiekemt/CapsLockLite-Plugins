# 审查规则

审查目标是保证插件来源可追溯、可编译、可审查，并尽量降低对用户的风险。审查不等于安全担保：插件仍以当前用户权限运行，没有沙箱。

## 自动检查（CI）

CI 只需离线运行，不访问各插件仓库：

1. `python3 tools/validate_registry.py`：
   - `plugins.json` 符合 [schema v2](../schema/plugins.schema.json)，每条记录严格包含全部必填字段：`name`、`repo`、`added_at`、`icon`、`stars`、`id`、`version`、`author`、`description`、`license`、`min_host_version`、`source_sha256`、`published_at`；
   - 名称、仓库与插件 Id 合法且各自唯一；`added_at`/`published_at` 为合法 UTC 时间；`stars` 为非负整数；版本为严格 `MAJOR.MINOR.PATCH`；哈希为 64 位小写十六进制；
   - 矢量图标仅包含允许的几何图元（`line`/`polygon`/`circle`/`rect`/`arc`），坐标位于 `viewBox` 内，图元合计不超过 64 个、坐标点不超过 256 个，且不含任何颜色字段；`examples/plugin-template/plugin.json` 也校验 `icon`。
2. 编译任务用最新 CapsLock Lite 正式版的 `CapsLockLite.exe` 作引用，按插件运行时参数（`/langversion:5`）编译名单中每个仓库最新正式 Release 的 `plugin.cs`；CI 不实例化、不执行插件代码。

## 官方同步与版本审查

- `sync-registry` 定时工作流负责校验上游：仓库公开且未归档、最新正式 Release tag、`plugin.json` 字段与 `icon`、`plugin.cs` 与 `source_sha256` 一致，并校验待审查版本内容。每个插件只调用 GitHub API 2 次（仓库元数据与最新 Release），`plugin.json`/`plugin.cs` 各读取一次原始文件。
- 新版本（包括只改图标）不会被自动写入 `plugins.json`；同步工具只更新 Star 并输出待审查 issue。版本、哈希、发布时间与图标只在人工审批工作流写入。
- 新插件上架 PR 中的完整条目由 `sync_registry.py --add` 从 `plugin.json` 生成；维护者按人工审查规则审查其初始版本（含 `icon`）。

## 人工审查

维护者会检查：

- 插件用途与描述一致，有实际可用动作，不能是空壳或占位仓库。
- 许可证清晰、来源合法；README 说明如何使用、需要哪些权限、是否联网以及写入哪些位置。
- 源码可读、无混淆；不包含恶意行为、隐藏下载、凭据收集、绕过系统安全机制或骚扰用户的行为。
- 与插件功能相符的最小权限；网络访问、文件写入、注册表操作和后台常驻必须明确说明。
- 不污染宿主、其他插件或用户配置目录之外的位置；不伪造其他插件或系统组件身份。
- `README.md` 的说明、`plugin.json` 元数据与插件实际行为一致。
- 名称、描述、图标不冒充官方组件或误导用户；矢量图标需符合统一单色几何风格，在 48px 下仍能辨认，且与插件用途一致。
- 对版本更新，必须审查上一个已审核版本之后的所有变更（包括 `plugin.json` 文本、`icon`、依赖、网络端点、权限、写入位置与行为变化）；无法确认安全时应拒绝或要求作者修改后发新版本。

## 裁决与下架

- 维护者可以要求作者修改后重新提交；CI 或人工审查未通过不合并。
- 发现新版本有问题时，不触发审批工作流，客户端继续分发上一个已审核版本。
- 收录后发现违规、安全风险或仓库不可访问时，维护者可提交 PR 从 `plugins.json` 移除或紧急处理。
- 下架只阻止客户端继续发现/新装；不会远程删除用户已经安装的插件。

## 维护者检查清单

- [ ] CI 全部通过，`plugins.json` 只有预期改动。
- [ ] 新插件/更新版本均人工检查过源码、许可证、README、权限说明与 `plugin.json`（含 `icon`）。
- [ ] 没有重复 Id、重复仓库、误导性名称或图标问题；`plugin.json.icon` 通过 48px 可读性检查。
- [ ] 版本、tag 与清单一致，发布物可复现；待审查 issue 中的版本哈希与审核记录一致。
- [ ] 版本更新（含图标变化）只在审查通过后通过 **approve-plugin** 工作流写入，未直接手改版本/哈希/图标字段。
