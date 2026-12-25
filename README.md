# ProtoAgent

**把已有界面还原成能改、能点、能验证的原型。**

[在线试玩](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [下载离线版](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip) · [下载 Axure / PDF 示例](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip) · [使用手册](docs/guide.md) · [测试记录](docs/verification.md) · [English](docs/english.md)

> “只把首页的『新建知识库』改成『创建知识库』。弹窗标题别动，收藏和搜索也得照常工作。”

这句话里，改一个字最简单。难的是证明别处没变。ProtoAgent 让 AI 助手先找出目标组件，预演差异，再用浏览器走完业务流程。这个例子里，三个宽度下，**按钮范围外变化均为 0 像素**。还原旧版后，三张首页截图与原图逐字节一致。[查看这次修改](docs/verification.md#一次只改一个字的实验)

[![教师知识库的浏览器实测画面。点击进入在线演示](docs/media/normal-1440.png)](https://zbcs-studiocr-cn.github.io/ProtoAgent/)

## 先试一条真实交互

打开[教师知识库](https://zbcs-studiocr-cn.github.io/ProtoAgent/)，搜索 **曝光参数**，收藏「摄影与光线」。清空搜索后，切到「我的收藏」，从详情取消收藏，观察列表同步变化。

再新建一个叫「虚拟现实」的知识库。重名时输入会保留。换个名字，选择「问答」并创建，第一张卡片会显示刚才输入的名称。刷新页面再搜索一次。演示使用浏览器本地数据，右上角可以重置。

| 没有匹配结果时，能清除筛选 | 名称冲突时，能原地修正 |
| --- | --- |
| ![无匹配结果与清除筛选按钮](docs/media/empty-1280.png) | ![重名后表单保留输入并显示错误](docs/media/duplicate-1280.png) |

## 哪些工作适合交给 ProtoAgent

| 手头有什么 | 想交付什么 | 怎么做 |
| --- | --- | --- |
| 旧系统还能打开，原型源文件丢了 | 一份可以继续改的页面工程 | [网页逆向还原](docs/workflows.md#网页逆向还原)。用有权查看的截图、操作记录梳理控件与状态，交给 Agent 建模 |
| 设计师在 Figma 画稿，评审方要求 Axure | 能在 RP 9 里打开的原型 | [Figma 到 Axure](docs/workflows.md#figma-到-axure)。从画框与交互说明重建页面，用可选编译器生成 .rp 并回读链接 |
| 一套流程要交给多个团队 | 给产品的 PDF、给设计的 SVG、给前端的 React | [一次建模，多种交付](docs/workflows.md#一次建模多种交付)。复用页面 ID 和跳转关系，按用途选择输出 |
| 表单已能点击，想知道失败后会怎样 | 可输入、可重试、可重置的演示 | [Studio](docs/guide.md#试用-studio) 在本地模拟重名、超时、无权限和连续提交 |
| 迭代频繁，担心 AI 改动过多 | 能检查范围、复测、回滚的版本 | [限定修改范围](docs/guide.md#只改首页入口)。限定页面、节点和字段，验证通过后切换版本 |

**导入边界**　Agent 或人负责读图和整理交互，ProtoAgent 负责校验工程、生成文件和验证结果。当前没有 URL 自动抓站、原生 `.fig` 解析或任意原型格式双向转换功能。

## 看一份可以交接的工程

| ① 浏览课程 | ② 查看详情 | ③ 确认收藏 |
| --- | --- | --- |
| ![课程列表](docs/media/library.png) | ![摄影问答详情](docs/media/photo.png) | ![收藏成功](docs/media/saved.png) |

[查看源工程](example/handoff/project.json) · [下载成品包](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip) · [查看 RP 回读结果](docs/verification.md#三页画板的导出检查)

这三张画板用页面跳转演示收藏结果。要体验输入、写入和重新加载，请打开上面的 Studio 演示。两种工程共用 CLI 和 MCP，各自保留适合的交互方式。

## 从本机开始

已在 Windows、Python 3.14、Node.js 24 和 Chromium 上验证。以下命令在仓库根目录运行。仅体验演示无需安装。

```powershell
git clone https://github.com/ZBCs-StudioCr-CN/ProtoAgent.git
cd ProtoAgent
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
```

**做交互演示**　初始化教师知识库，运行浏览器验收，打开最后一条命令返回的 `file`。

```powershell
python proto.py studio-init work/library/project.json
python proto.py check work/library/project.json
python proto.py scenarios work/library/project.json
```

**做跨团队交付**　直接用仓库里的三页示例生成评审稿和开发包。PDF 需要中文字体，PNG 另需 `pdftoppm`，RP 9 需要[外置编译器](docs/guide.md#axure-可选后端)。

```powershell
python proto.py check example/handoff/project.json
python proto.py export example/handoff/project.json --format pdf
python proto.py export example/handoff/project.json --format dev
```

**让 Agent 接手**　把 [MCP 示例](mcp.example.json) 中的占位符换成绝对路径，绑定刚才的 Studio 工程。可直接发给助手这段任务。

> 读取当前工程版本，定位首页创建按钮与弹窗标题。只修改 title 节点的 props.button 为“创建知识库”。先给出影响清单，等我确认后再应用。完成后返回三个宽度的截图差异、业务测试和恢复版本号。

## 版本与验证

当前为 **v2.0.0-alpha.1**。Studio 提供两个教师知识库模板，画板 v1 支持自定义多页工程。生成器本地运行，不要求模型 API 密钥。调用外部 AI 助手时，由你选择提供哪些资料。

- [测试记录](docs/verification.md) 包括 11 项 Python 测试、4 项 Node 测试、12 项浏览器验收、RP 文件回读和历史大工程回归。
- [完整手册](docs/guide.md) 包括依赖、命令、MCP、版本恢复、画板模型及 React 接入。
- [发布记录](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases) · [提交问题或需求](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose) · [反馈指南](CONTRIBUTING.md) · [鸣谢和授权说明](ACKNOWLEDGMENTS.md)

仓库目前未指定自有代码的开源许可证。第三方组件和图标按各自许可使用。
