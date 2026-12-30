## 新增插件 / 修改图标或名单

- 插件名称：
- 插件仓库：
- Release 版本与 tag（仅新增插件填写）：
- 插件用途：
- 本次 PR 类型：新插件上架 / 图标修改 / 名称或仓库信息变更 / 其他

## 权限与行为说明

- [ ] 已补充 `README.md` 与 `LICENSE`
- [ ] 已说明文件写入、注册表、网络访问、后台常驻等行为
- [ ] 已说明是否使用管理员权限或访问敏感数据

## 发布检查

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，公开且未归档
- [ ] 已添加/修改 `icons/<slug>.json`，并运行 `python3 tools/sync_icons.py`
- [ ] 图标只含几何数据、不含颜色，并在 48px 下可清楚辨认
- [ ] 新插件条目由 `python3 tools/sync_registry.py --add owner/repo --name "..."` 生成，字段完整且没有手改版本、Star、SHA、发布时间等数据
- [ ] `python3 tools/validate_registry.py` 通过
- [ ] 已在本地 CapsLock Lite 导入、信任、触发测试通过
- [ ] 若是已收录插件的新版本：没有手改 `plugins.json` 的版本/哈希，明白需等维护者重新审查并通过 **approve-plugin** 工作流后才会分发
