# ProtoAgent

**让 AI 用组件搭建交互原型。你描述需求，打开网页就能体验。**

ProtoAgent 是面向 AI 智能体的本地原型生产平台。接入的 AI 决定设计风格、布局与交互，通过 MCP 或命令行操作组件。ProtoAgent 保存可编辑工程，生成过程截图，在离线浏览器中验证操作流程，最后交付可直接打开的网页。整个过程无需安装设计软件。

[接入 AI](docs/agent.md) · [本机安装](#从本机开始) · [命令手册](docs/guide.md) · [下载源码](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/archive/refs/heads/main.zip) · [English](docs/english.md)

## 和 AI 直接生成 HTML 有什么区别

单页想法可以直接写成 HTML。跨页复用、反复调整和多人交接时，ProtoAgent 额外保留组件定义、实例参数、页面关系和版本记录。

| 任务 | AI 直接生成单份 HTML | AI 使用 ProtoAgent |
| --- | --- | --- |
| 新增页面 | 从源码中提取可复用的结构和样式 | 检索组件，传入文案、颜色和目标页 |
| 修改一处或多处 | 对照源码差异和页面预览确认范围 | 按稳定节点 ID 定位，预演受影响的页面，限定写入范围 |
| 验证交互 | 手动走查，或另写自动化测试 | 离线浏览器按工程中的流程点击，检查页面和文字裁切，保存截图 |
| 恢复修改 | 使用版本管理或备份 | 按工程版本预演恢复，保留修改历史 |
| 交给下一位协作者 | 移交网页源码和实现约定 | 交付可编辑工程、结构化 AI 交接包，按需附带 React 开发包 |

### 同一个组件，两种修改范围

[导航卡定义](example/nav-card.json)把卡片底色放在共享组件里，把按钮文案交给各页面的实例。AI 可以在写入前分别预演两次更改。

| 修改意图 | AI 编辑的位置 | 受影响的页面 |
| --- | --- | --- |
| 统一导航卡底色 | 共享组件 `NavCard` 的 `panel.fill` | 首页、详情页 |
| 只改首页按钮文字 | 首页 `open` 实例的 `caption` 参数 | 仅首页 |

如果只允许修改首页，第一项会被拒绝，第二项可以保存。[查看组件复用与范围控制](docs/agent.md#修改范围对比)

## 从本机开始

准备 Python 3.14、Node.js 24、Poppler 的 `pdftoppm` 和中文 TrueType 字体。Windows 默认使用微软雅黑。其他环境可通过 `PROTO_FONT_REGULAR`、`PROTO_FONT_BOLD` 指定常规和粗体文件。在项目根目录执行一次安装。

```powershell
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
```

**通过 AI 操作**　参照 [MCP 配置示例](mcp.example.json)，把入口与工程路径换成本机绝对路径，在支持 stdio MCP 的 AI 客户端中使用。模型和设计规范由客户端提供，用户只需描述任务。

**通过命令行操作**　将 AI 编写的 v1 工程规范保存为 `spec.json`。以下命令创建工程、检查结构并交付。已有工程可跳过初始化。每次交付都会创建新目录，并返回成品和交接包的路径。

```powershell
python proto.py init work/project.json --file spec.json
python proto.py check work/project.json
python proto.py deliver work/project.json
```

## 一份工程，多种交付

| 使用者 | 文件 | 用途 |
| --- | --- | --- |
| 体验者 | `index.html` | 本地打开，操作按钮、表单和页面跳转 |
| 继续修改原型的 AI | `ProtoAgent.zip` | 保留可编辑工程，继续调整组件和实例 |
| 在其他工具中实现原型的 AI | `AI-handoff.zip` | 读取组件定义、逐页坐标、交互关系、图标和截图 |
| 需要核对页面的人 | `screenshots/` | 查看浏览器实际访问各页时的画面 |
| 开发者 | 可选的 `dev/` | 使用 React 组件、页面数据和事件绑定接入业务逻辑 |

画板保存时另有中间 PNG 预览。需要其他文件时可导出逐页 SVG、带跳转的 PDF 或单页 PNG。网页可独立分发，工程与交接包包含源数据，按需分享。实际支付、提交和账号等业务还需连接自己的服务。

## 设计与组件从哪里来

- **设计规范**　把品牌要求、参考稿或 DESIGN.md 交给 AI，由它转换为工程数据。核心不预设审美风格，也不自动加载设计技能。
- **组件**　可以从七类基础控件和本地图标开始，定义带参数的嵌套组件，导入[声明式组件包](example/component.json)，或从已有工程[复用组件](docs/guide.md#节点定位与跨工程复用)。外部源代码需先转换为声明式结构。
- **修改范围**　可以只改一个实例，也可以更新共享定义。AI 能预演受影响页面，按版本和页面范围写入，必要时恢复历史版本。横竖版可共享内容和动作，竖版几何尺寸需单独定义。

## 与其他工具交换文件

核心入口为 `python proto.py`。可选的 `python -m adapters` 独立读取 v1 工程或 [AI 交接包](docs/guide.md#ai-交接包)，不会在原型生产过程中自动运行。

| 目标 | 支持范围 |
| --- | --- |
| [Sketch](docs/sketch.md) | 检查、单画板导入、分组导出和单行文字变更回读 |
| Figma | 导出供下游 AI 实现的 JSON 与图标，暂不支持原生 `.fig` 读写 |
| [RP](docs/guide.md#rp9-二进制文件) | 直接导出 RP1 文本。RP9 文件生成、读取与校验需单独配置本机文件转换器 |

从旧版升级时，第三方格式命令已移至[独立入口](docs/guide.md#独立格式交换)。通用画板使用 v1 工程，旧 Studio v2 工程通过[兼容模块](docs/guide.md#兼容旧-studio-v2-工程)打开。需要仅含核心的源码包时运行 `python tools/release.py --core-only --zip core.zip`。

[报告问题](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [鸣谢与许可](ACKNOWLEDGMENTS.md)

仓库目前未指定自有代码的开源许可证。
