# 审查规则

审查目标是保证插件来源可追溯、可编译、可审查，并尽量降低对用户的风险。审查不等于安全担保：插件仍以当前用户权限运行，没有沙箱。

## 自动检查（CI）

每次 PR 与 `main` 更新都会运行：

1. `plugins.json` 符合 [schema](../schema/plugins.schema.json)，每项严格只有 `name`、`repo`、`added_at`、`icon`；`added_at` 为合法的 UTC 时间 `YYYY-MM-DDTHH:MM:SSZ`。`python3 tools/sync_icons.py --check` 必须确认内嵌 `icon` 与 `icons/<slug>.json` 一致。
2. 名称非空、1–60 字符、不重复；仓库链接为规范 GitHub URL，仓库名符合 `capslocklite-plugin-<slug>`，仓库公开且未归档，仓库不重复。
3. 读取每个仓库最新正式 Release：tag 必须为 `vMAJOR.MINOR.PATCH` 且非 draft/prerelease；根目录存在 `plugin.json` 与 `plugin.cs`。
4. `plugin.json` 字段完整、无未知字段；`version` 与 tag 一致；`name` 与名单一致；`id` 符合规则且在所有名单中唯一；`source_sha256` 与 `plugin.cs` 一致。
5. 矢量图标 `icon` 仅包含允许的几何图元（`line`/`polygon`/`circle`/`rect`/`arc`），坐标位于 `viewBox` 内，图元合计不超过 64 个、坐标点不超过 256 个，且不含任何颜色字段；图标源文件必须位于 `icons/<slug>.json` 并与 `plugins.json` 中内嵌数据一致。插件仓库里的 `icon.png` 仅用于旧版客户端兼容，可选；存在时必须提供匹配的 `icon_sha256`，格式为 1:1 PNG、48–512px、≤256 KiB，不存在时不得写 `icon_sha256`。
6. 使用最新 CapsLock Lite 正式版的 `CapsLockLite.exe` 作为引用，按插件运行时参数（`/langversion:5`）编译 `plugin.cs` 成功。CI 不实例化、不执行插件代码。

## 人工审查

维护者会检查：

- 插件用途与描述一致，有实际可用动作，不能是空壳或占位仓库。
- 许可证清晰、来源合法；README 说明如何使用、需要哪些权限、是否联网以及写入哪些位置。
- 源码可读、无混淆；不包含恶意行为、隐藏下载、凭据收集、绕过系统安全机制或骚扰用户的行为。
- 与插件功能相符的最小权限；网络访问、文件写入、注册表操作和后台常驻必须明确说明。
- 不污染宿主、其他插件或用户配置目录之外的位置；不伪造其他插件或系统组件身份。
- `README.md` 的说明、`plugin.json` 元数据与插件实际行为一致。
- 名称、描述、图标不冒充官方组件或误导用户；矢量图标需符合统一单色几何风格，在 48px 下仍能辨认，且与插件用途一致。

## 裁决与下架

- 维护者可以要求作者修改后重新提交；CI 或人工审查未通过不合并。
- 收录后发现违规、安全风险或仓库不可访问时，维护者可提交 PR 从 `plugins.json` 移除或在紧急情况直接处理。
- 下架只阻止客户端继续发现/新装；不会远程删除用户已经安装的插件。
- 市场收录针对仓库；之后的新版本由作者通过 GitHub Release 直接发布，不逐版本修改名单。客户端会校验版本/hash 并让用户确认（或按用户开启的自动更新设置处理）。

## 维护者检查清单

- [ ] CI 全部通过，`plugins.json` 只有预期改动。
- [ ] 人工检查过源码、许可证、README 与权限说明。
- [ ] 没有重复 Id、重复仓库、误导性名称或图标问题；`icons/<slug>.json` 与 `plugins.json` 已同步并通过 48px 可读性检查。
- [ ] 版本、tag 与清单一致，发布物可复现。
