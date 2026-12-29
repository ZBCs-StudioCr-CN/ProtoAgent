# AI 操作接口

[首页](../README.md) · [格式与命令](guide.md) · [stdio 配置](../mcp.example.json)

## 设计输入

MCP 服务绑定一个本地工程。设计方向、素材和参数由调用方确定。AI 读取外部设计规范后，按照 `describe(section="schema")`、`describe(section="atom")`、`describe(section="component_file")` 返回的结构提供 JSON。这三个查询可在创建工程前使用。页面及组件内部节点的细节由实例展开校验。

- 已有工程先调用 `check()`、`describe(section="manifest")`，用 `describe(section="node", page="home", key="open.press")` 取得实例的实际属性和来源字段。
- 新工程调用 `create_project(spec=...)`。完整规格以[工程示例](../example/project.json)为格式参考，直接使用调用方给定的内容。也可调用 `create_project(handoff=文件路径)` 读取 v1 交接包。两个输入都省略时创建两页基础工程。
- 使用 `catalog_search(kind="atom")` 查基础控件，`kind="icon"` 查图标，`kind="component"` 查工程组件。跨工程查找可带 `source`。
- 新组件用 `patch` 添加到 `/components/<类型>`，同时加入实际实例。[嵌套组件补丁](../example/nav-card.json)和[新页面补丁](../example/add-favorites.json)都基于入门工程。业务事件必须先在工程中声明。
- 单独组件调用 `component_import(package=..., page=..., node=..., expected=...)`，支持 [JSON 组件包](../example/component.json)。跨工程使用 `component_use(source, revision, page, node, instance, expected)`。实例位置和跳转目标应与目标工程匹配。

## 修改与核对

`patch(operations, expected, allowed_pages)`、`component_import`、`component_use` 和 `restore` 默认预演。核对影响范围后设置 `dry_run=false`。发生版本冲突时重新读工程。恢复从 `history` 选定的归档版本同样会保留当前版本。

画板写入返回 `screenshots`，按布局和页面 ID 查找文件。仅变更非视觉元数据时可无新增截图。需要单页图像时调用 `preview(page)`。对外原型不放置设计规范、来源笔记、打分或反馈表。

## 修改范围对比

在两页基础工程应用 [NavCard 组件补丁](../example/nav-card.json)后，使用同一版本分别预演下列 `replace` 操作。

| JSON Pointer | 新值 | 预期影响 |
| --- | --- | --- |
| `/components/NavCard/nodes/panel/fill` | `#F0F0F0` | `details`、`home` |
| `/pages/home/nodes/open/args/caption` | `打开详情` | `home` |

只传 `allowed_pages=["home"]` 时，修改共享底色会因范围超出而被拒绝。每次保存后用新版本重新预演下一项，避免把两次变更合在同一次范围判断里。

## 文件和成品

- `publish(format)` 快速导出 present、dev、pdf 或 svg。单页 PNG 使用 preview。文件保存在本机。
- `deliver(formats=["pdf","svg","dev"])` 在独立目录验收并交付。可传 `changes` 补丁数组和 `expected`、`allowed_pages` 在副本上构建。省略 formats 仍会生成网页、截图、可编辑包和单独的 AI 交接包。返回的 `handoff` 为交接路径。
- Studio v2 工程通过原有 `component_import(file)`、`component_list`、`component_use` 操作本机组件库，`run_scenarios` 验证交互，`preview` 读取状态图。修改须同时限定节点、字段和页面。

## 可选转换服务

如需文件交换，在带适配器的源码根目录另启 stdio 服务 `python -m adapters mcp 工程路径`。服务可绑定 v1 工程或 AI 交接包。主服务不会自动启动该进程。

- `export_format(format, out, layout="main")` 支持 sketch、rp1、rp、figma。竖版传 portrait。Figma 返回实现说明 JSON。
- `sketch_inspect`、`sketch_text_patch` 检查画板与文字变更。使用 `sketch_import` 时将服务绑定到新的工程 JSON 路径，先预演再保存。
- `rp_inspect`、`rp_verify` 读取和核对 RP 文件。配置见[文件交换](guide.md#独立格式交换)。
