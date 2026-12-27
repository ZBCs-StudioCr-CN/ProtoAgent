# ProtoAgent · 设计交接与示例工程

[回到首页](../README.md) · [命令手册](guide.md) · [下载三页样例](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip)

[让 AI 从需求组装页面](agent.md) · [网页逆向还原](#网页逆向还原) · [Figma 到 Axure](#figma-到-axure) · [示例工程](#示例工程)

## 网页逆向还原

适合旧系统改版、临时接手项目，或者原型丢失但网页还能使用的情况。先选择一条能从头走到尾的任务，再决定哪些页面值得重建。

### 1. 收集可核对的状态

以[在线知识库](https://zbcs-studiocr-cn.github.io/ProtoAgent/)为例。分别记录列表、打开详情、收藏后的反馈，以及怎么返回。保留视口尺寸和点击顺序。只使用已获授权的页面，截图先遮盖姓名、账号、客户数据和凭据。不要把 Cookie、访问令牌或浏览器配置交给建模工具。

### 2. 给能看图的 Agent 一份任务

> 根据附件中的三个状态制作 ProtoAgent v1 画板工程，保存在 work/course/project.json。先列出每张图的入口、返回路径和需要确认的规则。重复的顶栏和卡片抽成组件，给页面、按钮和表单字段分配稳定 ID。用 to 建立跳转，用 flows 描述完整旅程。把观察到的事实和推测分别写入 evidence。不要把整张截图用作背景。先运行 check，再给我 PDF 和各页预览。

### 3. 核对看起来相同的操作是否真的一样

[三页示例](../example/handoff/project.json) 用同一教学场景演示了如何取舍。它将详情和收藏反馈拆成独立画板，简化为三门课程，保留五条跳转。它能解释演示流程，不会记住新的收藏。要测试本地数据更新，使用 Studio。

| 来源 | 工程中的表达 | 核对点 |
| --- | --- | --- |
| 顶栏、卡片反复出现 | `components.Shell` 和 `components.Book` | 只维护一份布局，标题与颜色从实例传入 |
| 点击「查看摄影与光线」 | `library.open → photo` | 详情有返回入口 |
| 点击「收藏知识库」 | `photo.save → saved`，同时绑定 `favorite` | React 中业务回调返回 false 会阻止跳转 |
| 再次查看 | `saved.reopen → photo` | 有来路也有回路，`flows.revisit` 可复跑 |

## Figma 到 Axure

典型场景是设计师用 Figma 维护视觉稿，交付方要在 Axure RP 9 中继续编辑。**目前需要先建模。** 以下流程的起点是已获授权的画框截图、尺寸、文本样式和交互说明。也可由已获访问授权的设计工具提供节点信息。CLI 的输入是 ProtoAgent 工程文件。

| Figma 里的信息 | v1 建模方式 | 需要重新核对 |
| --- | --- | --- |
| Frame 与坐标 | 页面 ID、画布宽高、节点 x / y / w / h | 主画板使用统一画布，可另定义一套竖屏几何属性 |
| 图层、文本、颜色 | rect、text、icon 与 tokens | 替代字体、图标、圆角、遮挡和换行 |
| 组件与实例 | components、use、args | 原生导出展开实例，不保留 Figma 组件关联 |
| On Click、Overlay、Variant | to、独立页面状态、flows | 动效、变量、条件规则须逐项重新设计 |
| Auto Layout、约束 | 按目标视口排成固定画板 | 无自动布局往返同步 |

1. 用上表映射画框，参照[示例工程](../example/handoff/project.json)完成建模。先生成 PDF，在评审前确认文字与跳转。
2. 按[可选后端说明](guide.md#axure-可选后端)核对许可并安装编译器。将下方占位路径换成本机实际位置。
3. 导出 RP 文件，回读并比较页面顺序、稳定控件 ID 和每个目标。最后在目标版本的 Axure 中手动核对渲染与交互。

```powershell
$p = 'example/handoff/project.json'
python proto.py check $p
python proto.py inspect $p --page photo
python proto.py export $p --format pdf --out work/review
$env:PROTO_RP_COMPILER = '<compiler-dir>/scripts/proto.mjs'
python proto.py export $p --format rp --out work/rp9
python proto.py verify $p --file work/rp9/prototype.rp
```

仓库的实测覆盖 JSON 到 RP 9 编译和文件回读。Sketch 支持[单画板导入](sketch.md#单画板导入)。原生 `.fig`、Adobe XD 文件导入以及 RP 反向解析仍未提供。修改 RP 文件后，如需长期保留变更，请同步更新源工程。

## 一次建模，多种交付

```powershell
$p = 'example/handoff/project.json'
python proto.py check $p
python proto.py export $p --format png --page library --out work/images
python proto.py export $p --format pdf --out work/review
python proto.py export $p --format svg --out work/design
python proto.py export $p --format dev --out work/dev
node test/react.cjs work/dev
```

| 谁来使用 | 文件 | 交接建议 |
| --- | --- | --- |
| 需求评审 | review.pdf | 使用支持内部链接的阅读器，沿着收藏、返回、再次查看三条路径检查 |
| 设计师 | 每页 SVG 和 PNG | SVG 保留图形和文本，图标是嵌入位图。导入设计工具后检查字体，重新连接交互 |
| 前端 | dev/Prototype.tsx、screens.json、bindings.json、icons/ | 用 onAction 接业务，用 render 局部替换控件，参照[前端复用](guide.md#前端复用) |
| Axure 使用者 | prototype.rp | 编译在交付方本机完成，接收方用 RP 9 打开。无需共享编译器或编译日志 |
| 业务试用者 | Studio 的 index.html 和 THIRD-PARTY.txt | 本地输入、失败重试和重置。只支持已注册的模板和行为 |

只分享明确选定的交付物。开发包的 manifest 可能包含 evidence，编译日志可能包含本机路径。交接前检查其内容，并保留图标和库的许可。

## 示例工程

以下工程用于复现具体的编辑和验收任务。在线演示展示的是生成结果，编辑操作由连接本地工程的智能体完成。

| 要验证的能力 | 工程或操作 | 可观察的结果 |
| --- | --- | --- |
| 跨页复用和局部修改 | [导航卡组件](../example/nav-card.json) · [操作步骤](agent.md#创建并复用导航卡) | 修改共享定义与单个实例时，预演列出的页面不同 |
| 增加页面和返回路径 | [新增收藏页](../example/add-favorites.json) · [复现流程](agent.md#复用一个组件新增一条流程) | 新入口和原详情流程都可以往返 |
| 评审反馈回读 | [潮汐放映室](../example/tide/project.json) · [回读步骤](guide.md#离线评审与反馈回读) | 改动一个实例只影响放映表，改共享标题会涉及七页 |
| 双布局与导航 | [声场](../example/listening/project.json) · [横屏](media/listening-desktop.png) · [竖屏](media/listening-mobile.png) | 复用同一组节点与跳转，两种布局分别完成十条模拟流程 |
| 表单、收藏与失败重试 | [知识库在线演示](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [离线版](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip) | 验证已注册的模板行为和本地数据变化 |

<details>
<summary>查看画板和 Studio 生成的界面</summary>

| 放映表 | 影片详情 | 票根 |
| --- | --- | --- |
| ![放映表](media/tide.png) | ![影片详情](media/tide-detail.png) | ![模拟票根](media/tide-ticket.png) |

![Studio 知识库示例中的搜索、收藏与创建入口](media/normal-1440.png)

</details>
