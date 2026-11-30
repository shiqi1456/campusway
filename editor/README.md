# UB 路网标注工作台（第一版）

双击项目根目录的 `启动标注工具.cmd`，访问 `http://127.0.0.1:8765/editor/`。不需要 npm 安装。需要 Node.js；启动器优先使用 PATH 中的 Node，另支持本机 Codex 自带运行时。

启动器在后台运行本地服务。使用完可双击 `停止标注工具.cmd` 结束由启动器运行的服务；草稿与导出的文件仍保留。开发时直接在终端启动的服务用 Ctrl+C 停止。

## 开发与检查

在项目根目录执行：

```powershell
node scripts/prepare_editor_manifest.mjs
node --test editor/model.test.mjs
node scripts/serve_editor.mjs
```

数据规则位于 `model.mjs`，界面逻辑位于 `app.js`。准备脚本保留现有来源信息，为图片增加尺寸与 SHA-256；原始图片没有修改。替换或更新楼层图后，需要重新生成 `maps.json`，已有标注遇到图纸版本变化会拒绝自动导入，需要明确做数据迁移。

浏览器自动保存到 localStorage；正式备份使用导出 JSON，建议手动保存进 `data/annotations/`。本地 HTTP 服务只读，不将标注写回磁盘。当前图纸与初始路网均没有默认的现场核实状态。

第一版支持同图纸节点与折线通道、节点拖动、属性编辑、关联删除、60 步撤销、缩放平移、自动草稿及校验导入导出。没有跨图纸连接、实际距离自动测量或路径计算功能。

使用说明和项目下一步见 `guide.html`。更多工程规划见项目根目录的 `第一阶段开发思路.md`。
