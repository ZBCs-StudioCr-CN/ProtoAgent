# ProtoAgent · 专为 AI 智能体设计的组件式交互原型编辑器

**你提需求，AI 像产品经理使用传统原型工具一样，选组件、搭页面、连交互。评审后，继续改同一份原型。**

[接入 AI 助手](docs/agent.md) · [使用手册](docs/guide.md) · [体验知识库样例](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [测试记录](docs/verification.md) · [下载示例](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/tag/v2.0.0-alpha.1) · [English](docs/english.md)

ProtoAgent 在本机运行。你把需求发给支持 **MCP 或命令行** 的 AI 助手，它调用编辑器，把组件、页面和交互保存在同一份工程里。下次只想改一个按钮，可以先看会影响哪些页面和控件，再决定是否保存，改错了也能回滚。

- **想让 AI 自己搭页面？** 用画板 v1。AI 可以把基础控件组合成新组件，在多个页面复用并设置跳转。[试做一张两页共用的导航卡](docs/agent.md#创建并复用导航卡)
- **想试表单、收藏和失败重试？** [打开 Studio 知识库样例](https://zbcs-studiocr-cn.github.io/ProtoAgent/)。网页展示生成结果。要让 AI 修改原型，需在本地连接编辑器。Studio 可以修改模板开放字段，也能导入本地 JSON 展示组件并加入页面。

## 为什么让 AI 编辑组件工程

让 AI 直接写一份 HTML，通常很快就能看到首屏。需要反复修改、多页协作或交给下一位 Agent 时，页面结构、交互规则和变更记录都要有人持续维护。ProtoAgent 把这些信息放进可检查的工程，供 AI 按组件和节点操作。

| 要完成的工作 | AI 直接生成单份 HTML | AI 使用 ProtoAgent |
| --- | --- | --- |
| 快速展示一个页面 | 写好标记、样式和脚本即可打开 | 先选合适的组件或画板模型，再生成预览 |
| 让多处保持一致 | AI 需要识别并修改各处重复代码 | 引用同一个组件，通过实例参数表达差异 |
| 只改一个位置 | 依赖 AI 找准相关代码，并自行检查连带变化 | 限定页面、节点和字段，先预演再提交 |
| 验证一条操作路径 | 需要另写并维护测试 | 检查链接与命名流程，Studio 还能运行浏览器业务场景 |
| 换一个会话继续 | 下一位 Agent 需要重新理解页面代码与约定 | 工程保留稳定 ID、组件契约、版本和恢复入口 |
| 交给不同角色 | 通常以网页和源码为起点另行制作 | 画板工程可导出 PDF、SVG、React 和可选的 Axure RP 9 |

这张表比较的是**一次性生成单份 HTML** 的常见工作流。认真组织组件、测试和版本的网页项目也能做到其中很多事。ProtoAgent 的价值是把这套编辑与验收步骤作为 Agent 可直接调用的工具。首屏一次性演示时，直接写 HTML 仍然方便。Studio 的新业务动作需要实现并注册，画板与 Studio 也尚未自动互转。

## 和 AI 一起做原型

> **第一轮**　给老师做一个知识库。能搜索课程、收藏资料，还能新建问答库。创建失败时，保留已经填好的内容。

这个例子使用 Studio 自带的教师知识库模板。搜索、收藏和重试已在模板中实现，AI 可以查询组件和动作，调整开放的属性。下面是同一份原型的两种视角。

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

> **第二轮**　只把首页的「新建知识库」改成「创建知识库」。弹窗标题别动，搜索和收藏要照常工作。

AI 找到首页的 `title` 节点，把这次改动限制在 `props.button`。弹窗的同名文字归 `create` 节点管理。下面是 AI 通过 MCP 发给编辑器的预演请求。把 `expected` 换成 `check` 返回的实际版本即可试用。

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

这次实测只改了 1 个节点，另外 5 个节点的摘要保持一致。三个宽度下，按钮容许区域外均为 **0 像素变化**。恢复旧版后，三张首页截图与原图逐字节相同。[查看实验记录](docs/verification.md#一次只改一个字的实验)

> **换一类任务**　复用现有按钮，给首页加一个「我的收藏」入口。新页面要能返回首页，原来的详情页别动。

自定义页面可以用画板编辑工具。这个[可执行补丁](example/add-favorites.json)复用了两次 `Go` 组件，新增一个页面和一条往返流程。预演只列出 `home` 和 `favorites`，原详情页未变。[跟着 AI 组装一个页面](docs/agent.md#复用一个组件新增一条流程)

## 从本机开始

已在 Windows、Python 3.14、Node.js 24 和 Chromium 上验证。托管演示展示生成结果，编辑器在本机由 AI 调用。

```powershell
git clone https://github.com/ZBCs-StudioCr-CN/ProtoAgent.git
cd ProtoAgent
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py studio-init work/library/project.json
python proto.py check work/library/project.json
```

将 [MCP 示例](mcp.example.json) 的两个目录占位符换成实际绝对路径，让客户端启动 stdio 服务。也可以给能执行命令的 AI 发送下面这段任务。

> 使用 ProtoAgent 编辑 work/library/project.json。先 check 获取版本，检索创建相关组件，再分别检查 title 和 create。只改首页按钮文案为“创建知识库”。请先预演，告诉我影响哪些节点。我确认后再应用，返回浏览器验收结果和回滚入口。

想先亲手看效果，可以运行 `python proto.py scenarios work/library/project.json`，然后打开结果中的 `file`。

## 选哪种工程

| | Studio v2 · 组件交互 | 画板 v1 · 自定义组装 |
| --- | --- | --- |
| 适合 | 验证一次真实输入、失败和重试 | 自定义多页结构、复用控件、连接页面 |
| AI 能改什么 | 已注册的实例属性、主题、部分动作规则，以及可导入的 JSON 展示组件 | 组件定义、实例参数、页面、节点、跳转和用例 |
| 如何验证 | 节点与字段范围、Chromium 场景、指定改动的截图比对 | 影响页、布局边界、链接、可达性、命名流程 |
| 交付 | 本地交互网页、九张状态图和验收报告 | PNG、可跳转 PDF、SVG、React 开发包、可选 Axure RP 9 |

**v2.0.0-alpha.1** 的演示发布包提供两个教师知识库模板。当前源码还支持导入声明式展示组件。扩展新的业务行为需要实现并注册组件。两种工程有各自的模型和输出能力，尚不支持自动互转。ProtoAgent 本身无需模型密钥，AI 能力由你选用的客户端提供。

## 能上传自己的组件吗？工程存在哪里？

画板支持通过 [JSON 补丁](example/nav-card.json)定义组合组件，定义随工程保存。Studio 可[导入 JSON 展示组件](example/course-notice.json)到本机共享库，再固定版本并放进工程页面。支持标题、正文等文字字段及 `panel`、`banner` 两种外观，导入不会执行文件中的代码。新业务交互仍需扩展并注册运行时。当前没有云端文件存储服务。[按步骤导入与复用](docs/guide.md#导入和复用-studio-组件)

工程保存在你指定的本地目录。画板的组件和页面在 `project.json` 中，历史版本在 `.history/`。Studio 的 `project.json` 是版本索引，备份或迁移时要一起带上 `.snapshots/`，并保留匹配的源码和依赖版本。样例网页中的收藏和新建记录只在当前浏览器中保存。[查看存储与备份说明](docs/guide.md#组件和文件存在哪里)

## 把编辑好的原型交给团队

| ① 浏览课程 | ② 查看详情 | ③ 确认收藏 |
| --- | --- | --- |
| ![课程列表](docs/media/library.png) | ![摄影问答详情](docs/media/photo.png) | ![收藏成功](docs/media/saved.png) |

同一份[三页组件工程](example/handoff/project.json)可以交给产品评审、设计师和前端。[下载 Axure、PDF、SVG 和 React 成品包](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip) · [查看 5 条跳转的回读结果](docs/verification.md#三页画板的导出检查)

已有网页或 Figma 设计稿也能作为起点。由人或 AI 先梳理组件和交互，再用编辑器组装与交付。当前没有自动抓站、原生 `.fig` 直转或任意格式双向转换功能。[网页逆向还原与 Figma 到 Axure 的操作案例](docs/workflows.md)

## 测试与反馈

- [验收记录](docs/verification.md) 保留 alpha.1 的 11 项 Python、4 项 Node 测试及交付回读；当前源码已通过 12 项 Python、5 项 Node 测试，并复测 12 项浏览器业务场景。
- [Agent 操作指南](docs/agent.md) · [命令手册](docs/guide.md) · [发布记录](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases) · [提交问题或需求](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose)
- [反馈指南](CONTRIBUTING.md) · [鸣谢和授权说明](ACKNOWLEDGMENTS.md)。仓库目前未指定自有代码的开源许可证。
