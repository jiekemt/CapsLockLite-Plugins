## 新增插件 / 名称或收录信息变更

- 插件名称：
- 插件仓库：
- Release 版本与 tag（仅新增插件填写）：
- 插件用途：
- 本次 PR 类型：新插件上架 / 名称或仓库信息变更 / 其他

## 权限与行为说明

- [ ] 已补充 `README.md` 与 `LICENSE`
- [ ] 已说明文件写入、注册表、网络访问、后台常驻等行为
- [ ] 已说明是否使用管理员权限或访问敏感数据

## 发布检查

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，公开且未归档
- [ ] 新插件的 `plugin.json` 已包含纯几何 `icon`（无颜色），并在 48px 下可清楚辨认
- [ ] 新插件条目由 `python3 tools/sync_registry.py --add owner/repo --name "..."` 生成，字段完整且没有手改版本、Star、SHA、发布时间或图标
- [ ] `python3 tools/validate_registry.py` 通过
- [ ] 已在本地 CapsLock Lite 导入、信任、触发测试通过
- [ ] 若是已收录插件的新版本（包括只改图标）：没有手改 `plugins.json`，明白需在插件仓库提升版本并等待维护者重新审查、运行 **approve-plugin** 工作流后才会分发
