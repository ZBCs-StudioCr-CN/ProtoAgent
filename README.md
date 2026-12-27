# ProtoAgent · 给 AI 智能体用的组件式原型编辑器

**让 AI 用组件搭建多页原型。修改时，可以只改一个按钮，也可以同步更新所有引用它的页面。**

团队用自然语言描述需求。接入的 AI 智能体通过 MCP 或命令行调用 ProtoAgent，查找组件、组装页面、修改指定实例并验证交互。评审者打开网页即可体验，后续改动从可编辑的本地工程继续。

[接入 AI 智能体](docs/agent.md) · [本机安装](#从本机开始) · [命令手册](docs/guide.md) · [验收记录](docs/verification.md) · [English](docs/english.md)

## 同一个组件，两种修改范围

> 把所有页面的导航卡换成浅色背景。只有首页的按钮改成「查看详情」，其他页面的按钮文案保留。

在 ProtoAgent 里，导航卡的底色属于共享组件，按钮文字由各页面的实例传入。智能体可以在写入前分别预演这两处修改。

| 修改意图 | AI 编辑的位置 | 两页工程的预演结果 |
| --- | --- | --- |
| 统一卡片底色 | `NavCard` 的背景色 | 首页、详情页 |
| 仅改首页按钮 | 首页 `open` 实例的 `caption` 参数 | 仅首页 |

如果修改超出指定页面范围，编辑器会拒绝写入。保存后，下一位智能体可以按相同的节点 ID 继续编辑，也可以恢复历史版本。[查看组件定义](example/nav-card.json) · [复现编辑过程](docs/agent.md#创建并复用导航卡) · [查看实测结果](docs/verification.md#新建组件和修改实例)

## 和 AI 直接生成 HTML 有什么区别

直接生成一份 HTML 适合快速展示单页想法。需要反复调整、跨页复用和交接时，ProtoAgent 把组件、实例、跳转与版本保存在同一份工程中。

| 任务 | AI 一次生成单份 HTML | AI 使用 ProtoAgent |
| --- | --- | --- |
| 新增页面 | 在页面源码中找出能复用的结构和样式 | 检索组件，传入文案、颜色和目标页，复用已有定义 |
| 局部修改 | 通过源码差异和页面预览判断影响 | 按节点定位，预演受影响的页面，限定写入范围 |
| 验证交互 | 按需求补充浏览器测试 | 画板按命名流程点击，Studio 执行已注册的业务场景 |
| 采纳评审意见 | 从截图或留言定位原始代码 | 离线评审记录工程版本和节点，改字建议可转成待检查的补丁 |
| 交给下一位协作者 | 移交网页源码和实现约定 | 移交可编辑工程，按需附带设计稿和前端开发包 |

## 从本机开始

已在 Windows、Python 3.14、Node.js 24 和 Chromium 上验证。AI 由接入的客户端提供，ProtoAgent 在本地运行。

```powershell
git clone https://github.com/ZBCs-StudioCr-CN/ProtoAgent.git
cd ProtoAgent
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py init work/prototype/project.json
python proto.py deliver work/prototype/project.json
```

`init` 创建一个可编辑的两页工程。`deliver` 在离线浏览器中验证流程，返回的 `file` 指向体验网页，`bundle` 指向含本版工程的压缩包。连接 AI 客户端后，智能体可以直接调用这些工具。[接入配置](mcp.example.json) · [让 AI 复用已有按钮新增一页](docs/agent.md#复用一个组件新增一条流程)

## 选择工程类型

| | 画板 v1 | Studio v2 |
| --- | --- | --- |
| 适合 | 自定义组件、多页导航、横竖屏排版 | 验证表单输入、本地数据和失败重试 |
| 组件 | 组合基础控件，跨工程复用组件、嵌套定义与颜色 | 使用已注册组件，导入本地 JSON 展示组件 |
| 验证 | 检查边界、跳转、可达性，浏览器访问各页并检查文字裁切 | 限定节点和字段，运行模板场景与指定改动的截图比较 |
| 交付 | 体验网页、离线评审、Sketch、PDF、SVG、PNG、React，另可选 Axure RP 9 | 交互网页与可编辑快照，可另生成状态图和验收报告 |

Studio 当前提供两套知识库模板，新增业务行为需要在运行时注册。两种工程各自保存，尚不支持自动互转。画板的竖屏布局需在工程中定义。工程和历史版本保存在本机，暂未提供云端存储。

[组件检索与跨工程复用](docs/guide.md#节点定位与跨工程复用) · [导入 Studio 组件](docs/guide.md#导入和复用-studio-组件) · [离线评审和反馈回读](docs/guide.md#离线评审与反馈回读) · [备份和迁移](docs/guide.md#组件和文件存在哪里)

## 接手已有设计与跨平台交付

- **已有网页或 Figma 设计稿**　智能体根据获授权的页面状态、图层和交互说明建立组件工程。当前需要先建模，暂不支持自动抓站或直接转换原生 `.fig` 文件。[网页与 Figma 交接流程](docs/workflows.md)
- **Sketch**　支持单画板导入、分组图层导出，以及保留版本和图层 ID 后的单行文字回读。[支持范围](docs/sketch.md)
- **Axure RP 9**　通过另行安装的外部编译器导出，再回读页面和跳转目标。[编译器与许可要求](docs/guide.md#axure-可选后端)
- **评审和开发**　从同一版画板交付离线网页、可跳转 PDF、逐页 SVG 或 React 开发包。[交付命令](docs/guide.md#直接交付成品)

## 示例与项目资料

[示例工程与交互演示](docs/workflows.md#示例工程) · [测试记录](docs/verification.md) · [版本发布](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases) · [提交问题或需求](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [鸣谢和授权说明](ACKNOWLEDGMENTS.md)

仓库目前未指定自有代码的开源许可证。
