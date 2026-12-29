## 新增 / 修改插件名单

- 插件名称：
- 插件仓库：
- 插件版本与 Release tag：
- 插件用途：

## 权限与行为说明

- [ ] 已补充 `README.md` 与 `LICENSE`
- [ ] 已说明文件写入、注册表、网络访问、后台常驻等行为
- [ ] 已说明是否使用管理员权限或访问敏感数据

## 发布检查

- [ ] 仓库名为 `capslocklite-plugin-<slug>`，公开且未归档
- [ ] 最新正式 Release tag 为 `vX.Y.Z`，与 `plugin.json.version` 一致
- [ ] `plugin.json.source_sha256` 与 `plugin.cs` 一致；图标哈希（如有）一致
- [ ] 已在本地 CapsLock Lite 导入、信任、触发测试通过
- [ ] `plugins.json` 只修改了与本次插件相关的 `name`、`repo` 与 `added_at` 记录
