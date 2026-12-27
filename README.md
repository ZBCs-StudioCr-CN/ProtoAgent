# ProtoAgent · 专为 AI 智能体设计的组件式交互原型编辑器

**ProtoAgent 让 AI 智能体用组件搭建交互原型。团队可以在同一份工程中反复修改、预览和回滚。**

[声场 · 双布局原型](#声场--双布局原型) · [潮汐放映室](#潮汐放映室) · [接入 AI 助手](docs/agent.md) · [使用手册](docs/guide.md) · [体验知识库样例](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [测试记录](docs/verification.md) · [下载示例](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/tag/v2.0.0-alpha.1) · [English](docs/english.md)

团队提出需求，AI 从本地工程选择组件、调整实例，再让浏览器实际走完交互流程。交付时，体验者打开网页就能操作原型。下一轮改动从同一版的组件工程继续。[查看成品和可编辑工程的交付方式](docs/guide.md#直接交付成品)

- **画板 v1** 支持自定义组件、多页导航和多格式交付。[跨页复用导航卡](docs/agent.md#创建并复用导航卡)展示了一个组件如何在不同页面使用不同的文案和目标。
- **Studio v2** 提供可交互的知识库模板，支持本地 JSON 展示组件。浏览器可验证搜索、收藏、表单提交和失败重试。[体验知识库](https://zbcs-studiocr-cn.github.io/ProtoAgent/)

## 声场 · 双布局原型

[声场工程](example/listening/project.json)用 9 个可复用组件呈现两场田野听音会。从日程进入场次，选择座位，确认后查看模拟票根。17 个页面和 10 条命名流程共享内容与交互，竖屏由工程内的布局配置调整位置和尺寸。桌面和手机各完成 54 次离线浏览器点击。选座与票根仅用于体验，不连接实际预约服务。

| 桌面日程 | 手机日程 |
| --- | --- |
| ![声场桌面原型展示两场听音会和声波封面](docs/media/listening-desktop.png) | ![声场手机原型将场次和封面改为竖向排列](docs/media/listening-mobile.png) |

AI 可以使用 `deliver` 从该工程生成独立的体验网页和可编辑交付包，按需附带 Sketch、PDF、SVG 与 React 文件。交付前会点击既定流程并检查文字裁切。[查看交付命令](docs/guide.md#直接交付成品)

## 潮汐放映室

[示例工程](example/tide/project.json)用 7 块画板和 12 条跳转串起选场、查看影片、取票和返回放映表的流程。三个场次共用一张海报，日光、夕照和月色由实例参数控制。

![放映表按时间排列三部影片，海报呈现傍晚的灯塔和海面](docs/media/tide.png)

| 午后场 · 影片详情 | 夜场 · 入场票根 |
| --- | --- |
| ![一封慢信，16 点场次的简介、片长和取票入口](docs/media/tide-detail.png) | ![灯塔的另一面，20 点 30 分场次的票根](docs/media/tide-ticket.png) |

**设计交接**　画板可导出为分组的 Sketch 图层、带跳转的 PDF、逐页 SVG 和 React 开发包。对保留版本信息与图层 ID 的 Sketch 稿件，ProtoAgent 可将单行文字改动转为待审核的补丁。[Sketch 导入与文字回读](docs/sketch.md)

### 从评审意见回到组件

评审者在放映表上点选 18:30 场的片名，修改只落在这个场次的实例参数上。点选海报上的「海岸线以南」，侧栏会列出共用这行字的 7 个页面。团队可以逐页对照原稿，决定哪些意见值得采纳。

完成[本机安装](#从本机开始)后，运行以下命令。

```powershell
python proto.py export example/tide/project.json --format review --out work/tide-review
```

把生成的 `index.html` 交给评审者即可离线演示、修改文字和留言。AI 读取导出的反馈文件后，可以先列出受影响的节点、页面和流程，再按确认的范围更新工程。[离线评审与反馈回读](docs/guide.md#离线评审与反馈回读)

## 为什么让 AI 编辑组件工程

让 AI 直接写一份 HTML，通常很快就能看到首屏。需要反复修改、多页协作或交给下一位 Agent 时，页面结构、交互规则和变更记录都要有人持续维护。ProtoAgent 把这些信息放进可检查的工程，供 AI 按组件和节点操作。

| 要完成的工作 | AI 直接生成单份 HTML | AI 使用 ProtoAgent |
| --- | --- | --- |
| 快速展示一个页面 | 写好标记、样式和脚本即可打开 | 先选合适的组件或画板模型，再生成预览 |
| 让多处保持一致 | AI 需要识别并修改各处重复代码 | 引用同一个组件，通过实例参数表达差异 |
| 只改一个位置 | 依赖 AI 找准相关代码，并自行检查连带变化 | 限定页面、节点和字段，先预演再提交 |
| 验证一条操作路径 | 需要另写并维护测试 | 交付时在离线浏览器点击画板流程，Studio 运行表单、重试等业务场景 |
| 换一个会话继续 | 下一位 Agent 需要重新理解页面代码与约定 | 工程保留稳定 ID、组件契约、版本和恢复入口 |
| 交给不同角色 | 通常以网页和源码为起点另行制作 | 画板工程可导出 Sketch、PDF、SVG、React 和可选的 Axure RP 9 |

这张表比较的是**一次性生成单份 HTML** 的常见工作流。认真组织组件、测试和版本的网页项目也能做到其中很多事。ProtoAgent 的价值是把这套编辑与验收步骤作为 Agent 可直接调用的工具。首屏一次性演示时，直接写 HTML 仍然方便。Studio 的新业务动作需要实现并注册，画板与 Studio 也尚未自动互转。

## 教师知识库

Studio 模板包含搜索、收藏、创建问答库和失败重试。组件目录记录每个控件的属性与动作，智能体可根据节点 ID 单独调整开放字段。

| AI 读写的组件 | 人能操作的界面 |
| --- | --- |
| `Workspace` · `workspace` | 教师工作台与本地示例数据 |
| `Heading` · `title` | 标题、说明和新建入口 |
| `Toolbar` · `filters` | 搜索、分区、收藏筛选和视图切换 |
| `Collection` · `results` | 课程卡片、列表与无结果提示 |
| `CreateLibrary` · `create` | 创建表单、重名提示、超时重试 |
| `LibraryDetail` · `detail` | 查看详情，取消收藏后列表同步更新 |

[![点击体验由六个组件组成的教师知识库](docs/media/normal-1440.png)](https://zbcs-studiocr-cn.github.io/ProtoAgent/)

[查看组件目录](studio/catalog.mts) · [查看原型结构](studio/blueprint.json) · [打开交互演示](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [下载离线版](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip)

### 局部修改

将首页的「新建知识库」改为「创建知识库」，同时保留弹窗标题。首页按钮属于 `title` 节点，弹窗标题属于 `create` 节点。以下预演仅允许修改 `title` 的 `props.button` 字段，`expected` 取自 `check` 返回的版本号。

```json
{
  "expected": "<revision>",
  "allowed_pages": ["kb"],
  "allowed_nodes": ["title"],
  "allowed_fields": ["props.button"],
  "operations": [
    {"op": "test", "path": "/page/elements/title/props/button", "value": "新建知识库"},
    {"op": "replace", "path": "/page/elements/title/props/button", "value": "创建知识库"}
  ],
  "dry_run": true
}
```

该操作只改变 1 个节点，另外 5 个节点的摘要保持一致。三个宽度下，按钮容许区域外均为 **0 像素变化**。恢复旧版后，三张首页截图与原图逐字节相同。[查看实验记录](docs/verification.md#一次只改一个字的实验)

### 跨页复用

画板示例通过[可执行补丁](example/add-favorites.json)复用两次 `Go` 组件，新增一个页面和一条往返流程。预演只列出 `home` 和 `favorites`，原详情页未变。[页面组装示例](docs/agent.md#复用一个组件新增一条流程)

## 从本机开始

已在 Windows、Python 3.14、Node.js 24 和 Chromium 上验证。托管演示展示生成结果，编辑器在本机由 AI 调用。

```powershell
git clone https://github.com/ZBCs-StudioCr-CN/ProtoAgent.git
cd ProtoAgent
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py studio-init work/library/project.json
python proto.py deliver work/library/project.json
```

返回的 `file` 指向成品网页，`bundle` 指向含工程的交付包。需要查看状态图和测试报告时，可单独运行 `scenarios`。[客户端配置示例](mcp.example.json)中的两个目录占位符分别对应项目根目录和工程目录。

## 选哪种工程

| | Studio v2 · 组件交互 | 画板 v1 · 自定义组装 |
| --- | --- | --- |
| 适合 | 验证一次真实输入、失败和重试 | 自定义多页结构、复用控件、连接页面 |
| AI 能改什么 | 已注册的实例属性、主题、部分动作规则，以及可导入的 JSON 展示组件 | 组件定义、实例参数、页面、节点、跳转和用例 |
| 如何验证 | 节点与字段范围、Chromium 场景、指定改动的截图比对 | 影响页、布局边界、链接、可达性、命名流程 |
| 交付 | 本地交互网页、九张状态图和验收报告 | 离线评审网页、Sketch、PNG、可跳转 PDF、SVG、React 开发包、可选 Axure RP 9 |

**v2.0.0-alpha.1** 的演示发布包提供两个教师知识库模板。当前源码还支持导入声明式展示组件。扩展新的业务行为需要实现并注册组件。两种工程有各自的模型和输出能力，尚不支持自动互转。ProtoAgent 本身无需模型密钥，AI 能力由所连接的客户端提供。

## 组件与本地存储

**画板可以互相借用组件。** 例如，把放映表里的场次行用在听音会上，保留时间、标题、说明和跳转参数。引擎复制选定组件、嵌套组件及其引用的颜色，原工程和新工程随后可以独立修改。同名定义不一致时，导入会停止并指出冲突。

Agent 可以搜索项目中的文字、节点、组件和本地图标，再读取要修改的实例。以「潮水退去以后」为例，搜索能找到放映表、详情和票根三处。查询 `tide.title` 可以直接定位到放映表实例的 `args.name`。[节点定位与跨工程复用](docs/guide.md#节点定位与跨工程复用)

画板支持通过 [JSON 补丁](example/nav-card.json)定义组合组件，定义随工程保存。Studio 可[导入 JSON 展示组件](example/course-notice.json)到本机共享库，再固定版本并放进工程页面。支持标题、正文等文字字段及 `panel`、`banner` 两种外观，导入不会执行文件中的代码。新业务交互仍需扩展并注册运行时。当前没有云端文件存储服务。[按步骤导入与复用](docs/guide.md#导入和复用-studio-组件)

工程保存在指定的本地目录。画板的组件和页面在 `project.json` 中，历史版本在 `.history/`。Studio 的 `project.json` 是版本索引，备份或迁移时要一起带上 `.snapshots/`，并保留匹配的源码和依赖版本。样例网页中的收藏和新建记录只在当前浏览器中保存。[查看存储与备份说明](docs/guide.md#组件和文件存在哪里)

## 跨平台交付

| ① 浏览课程 | ② 查看详情 | ③ 确认收藏 |
| --- | --- | --- |
| ![课程列表](docs/media/library.png) | ![摄影问答详情](docs/media/photo.png) | ![收藏成功](docs/media/saved.png) |

同一份[三页组件工程](example/handoff/project.json)可以交给产品评审、设计师和前端。[下载 Axure、PDF、SVG 和 React 成品包](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip) · [查看 5 条跳转的回读结果](docs/verification.md#三页画板的导出检查)

已有网页或 Figma 设计稿也能作为起点。由人或 AI 先梳理组件和交互，再用编辑器组装与交付。当前没有自动抓站、原生 `.fig` 直转或任意格式双向转换功能。[网页逆向还原与 Figma 到 Axure 的操作案例](docs/workflows.md)

## 测试与反馈

- [验收记录](docs/verification.md) 涵盖组件复用、局部修改、浏览器交互和原生 RP 文件回读。
- [Agent 操作指南](docs/agent.md) · [命令手册](docs/guide.md) · [发布记录](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases) · [提交问题或需求](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose)
- [反馈指南](CONTRIBUTING.md) · [鸣谢和授权说明](ACKNOWLEDGMENTS.md)。仓库目前未指定自有代码的开源许可证。
