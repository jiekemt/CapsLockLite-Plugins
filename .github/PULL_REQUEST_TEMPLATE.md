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
- [ ] `plugin.json.source_sha256` 与 `plugin.cs` 一致；旧版兼容 `icon.png` 存在时 `icon_sha256` 一致
- [ ] 已添加 `icons/<slug>.json` 并运行 `python3 tools/sync_icons.py`，`plugins.json` 中的 `icon` 与图标源文件一致
- [ ] 图标只含几何数据、不含颜色，并在 48px 下可清楚辨认
- [ ] 已在本地 CapsLock Lite 导入、信任、触发测试通过
- [ ] `plugins.json` 只修改了与本次插件相关的 `name`、`repo`、`added_at` 与 `icon` 记录
