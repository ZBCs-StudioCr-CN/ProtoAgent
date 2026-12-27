# v2.0.0-alpha.1 测试记录

[项目首页](../README.md) · [测试数据](results.json) · [下载浏览器验收包](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip) · [下载交接示例](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip)

2026-12-25 在 Windows 运行。Python 3.14.2，Node.js 24.15.0，Playwright Python 1.62.0，Chromium 151.0.7922.34，字体优先 Microsoft YaHei。测试用独立模拟数据，不依赖登录态或真实业务接口。

| 测试层 | 本次结果 | 复跑入口 |
| --- | --- | --- |
| Python | 11 项通过，含画板 6 项、Studio 5 项 | [画板](../test/test_engine.py) · [Studio](../test/test_studio.py) |
| TypeScript 和 Node | 类型检查通过，4 项组件和仓库测试通过 | [组件测试](../test/catalog.mjs) |
| 浏览器 | 12 项验收在 library 和 compact 两套模板下均通过 | [浏览器用例](../studio/scenarios.py) |
| 交付文件 | 3 页、5 个跳转，RP 9 回读匹配 5 个目标，失效引用为 0 | [交接工程](../example/handoff/project.json) |

各层分别计数。浏览器会在三个视口检查截图和键盘焦点，完整业务旅程每个模板各跑一次。

## 独立成品验收

源码中的交付流程另行验证，和上表的发行版记录分开计数。Python 24 项、Node 5 项与 TypeScript 检查通过。测试覆盖作用范围、旧版本冲突、验证中断、并发修改、竖屏几何约束和解包后重开 Studio 快照。

| 场景 | 检查结果 |
| --- | --- |
| 潮汐放映室 | 在副本修改一场片名，7 页和 3 条流程通过，原版本不变 |
| 双场次听音会 | 17 页、10 条流程。横屏和竖屏各完成 54 次浏览器点击，覆盖选座、改选、确认与返回 |
| 双布局交付 | 34 个 SVG 可解析。两份 Sketch 在 ProtoAgent 内回读时匹配同一工程版本，未产生文字差异 |
| 知识库 | library 和 compact 模板分别完成 12 项业务验收 |

画板验证以能否从一个页面点击到指定目标为准。同一目的地有多个入口时，可通过其中一个可用入口。浏览器以离线模式运行，验收不涉及真实下单、第三方设计客户端或真机兼容性。

## 组件素材与按需读取

[画板用例](../test/test_engine.py)覆盖嵌套组件及其颜色的迁移、移除来源文件后独立加载、同名冲突、源版本过期、文字检索和节点回溯。Sketch 回读检查放映表中的每个矩形，防止多个形状被归入同一节点。当前示例首张画板的 45 个矩形均被保留。

离线评审采用浏览器原生 gzip 解压。7 页样例的 HTML 从 349,429 字节降至 247,468 字节，解压后的画板模型和图标数据与上一版逐项相同。使用支持 `DecompressionStream` 的现代浏览器打开。此结果仅涉及评审文件。

## 离线评审和增量校验

在 Windows 的离线 Chromium 中使用[潮汐放映室](../example/tide/project.json)验证 7 页、12 条跳转和 3 条取票流程。在 1440、1024、390 和 344 像素宽度检查评审界面。导出反馈后，在工程副本上完成预演、应用和再次读取。重复提交旧反馈会触发版本冲突。

| 修改内容 | 验证结果 |
| --- | --- |
| 放映表中 18:30 场的片名 | 定位到实例参数 `tide.args.name`，仅影响 `program`，三条流程都经过该页 |
| 共享海报的标题 | 定位到 `Poster` 的文字定义，涉及 7 个页面 |
| 页面留言 | 随反馈返回，不产生写入操作 |
| 外部编辑保持相同文件长度与修改时间 | 会话读到新内容，使用旧版本的写入被拒绝 |

[复跑离线评审](guide.md#离线评审与反馈回读) · [查看回归用例](../test/test_engine.py)

## 本机组件导入与跨工程复用

Studio 将声明式 JSON 展示组件保存在本地共享库，并将所用版本的完整定义写入工程快照。

当前源码通过 TypeScript 检查、5 项 Node 测试和 19 项 Python 测试。其中 Studio 的 6 项测试覆盖组件导入、两个工程复用同一版本、删除库文件后打开已有工程以及恢复旧快照。两套模板各通过 12 个 Chromium 场景，并在 1440、1280、768 三种宽度生成状态图。

此前单独验证了 `CourseNotice` 导入和应用。工程由 6 个节点变为 7 个节点，Chromium 在三种宽度检查组件标题与正文，并执行原有 12 项业务场景。页首 alpha.1 发布包的原始测试数据保持原样。

## 新建组件和修改实例

2026-12-26 在独立画板工程中通过 MCP 和 CLI 分别运行了[导航卡补丁](../example/nav-card.json)。补丁把已有按钮、矩形和标题组合为一个新组件。应用后，首页和详情页都引用 `NavCard`，共 2 个组件定义、9 个展开控件、3 条跳转。React 模拟点击导航卡按钮，能从首页进入详情再回到首页。[复跑步骤](agent.md#创建并复用导航卡)

| 预演操作 | 实际影响的页面 |
| --- | --- |
| 修改共享卡片的底色 `/components/NavCard/nodes/panel/fill` | 首页、详情页 |
| 修改首页实例的按钮文案 `/pages/home/nodes/open/args/caption` | 仅首页 |

另在 Studio 的 `library` 模板验证了编辑范围。通过 MCP 向页面添加新节点时，编辑器拒绝了 `add` 操作。对已有按钮执行 `test` 和 `replace` 时，预演仅列出 `title` 节点，另外 5 个节点的摘要保持不变。两次预演都没有保存修改。

## 复用组件新增页面

[新增收藏页补丁](../example/add-favorites.json)在画板示例上复用了两次 Go 按钮。预演影响 favorites 与 home，旧详情页未变。实际提交版本与预演一致。React 模拟渲染验证了 3 个页面、2 条流程和 4 次点击。[复跑步骤](agent.md#复用一个组件新增一条流程)

## 一次只改一个字的实验

目标是把「新建知识库」改成「创建知识库」，保留同名弹窗。对 [rename.json](../studio/rename.json) 先运行 test 再 replace，允许范围为 `kb / title / props.button`。修改前版本 `6e791eaa3920998c`，应用后 `fcff06498cf1c3a3`，恢复后回到原版本。新建工程有独立 ID，复跑时版本号会不同。

| 视口宽度 | 实际差异边界，单位为像素 | 按钮容许区域外差异 | 回滚后的整张首页截图 |
| --- | --- | --- | --- |
| 1440 | (1193,148) 到 (1211,162) | 0 | 字节一致 |
| 1280 | (1113,148) 到 (1131,162) | 0 | 字节一致 |
| 768 | (641,148) 到 (658,162) | 0 | 字节一致 |

其余五个节点摘要未变。浏览器单独断言弹窗标题。像素检查范围为正常首页，容许区域取改动前后入口按钮的边界并留少量边缘余量。当前只对单独修改 `props.button` 自动做这一比较。

## 浏览器验收清单

| 场景 | 通过条件 |
| --- | --- |
| 空白 | 全空格名称被拦截，无新增写入 |
| 重名 | 输入「虚拟现实」后提示冲突，保留名称 |
| 正常创建 | 新问答库位于首项，ID、名称、类型与持久化记录一致 |
| 连续提交 | 请求进行中禁用按钮，最终只增加一条记录 |
| 超时与权限 | 失败保留草稿，首次超时能重试，无权限时禁止提交 |
| 重新加载 | 用新名称搜索后找回同一 ID |
| 搜索 | 按描述找到「摄影与光线」，无结果可恢复 |
| 收藏 | 列表和详情使用同一份数据，精简版从列表取消 |
| 视图 | 切换到列表后保留收藏筛选 |
| 取消 | 关闭表单不写入，再打开时草稿为空 |
| 重置 | 清空样例变更，回到初始条数 |
| 键盘 | Tab 到达入口，Enter 打开，焦点进入名称框，Esc 关闭后返回入口 |

## 三页画板的导出检查

`example/handoff/project.json` 对应版本 `caece3a7d1ec93af`。导出三张 PNG、三份 SVG、带内部链接的 PDF、React 开发包和原生 RP 9 文件。

- 页面模型含 2 个组件、59 个展开控件、5 条跳转和 3 条命名流程。PDF 导出没有报告文字截断。
- React 模拟渲染走完 3 条流程，共 10 次点击，含 1 次主动阻断动作。断言阻断后留在当前页。
- 使用外置 zee-rp 0.4.11 编译。回读得到 3 页、71 个原生控件、5 个交互和 5 个动作，目标逐项匹配，失效引用和结构问题均为 0。原生控件计数与源模型展开计数口径不同。
- 本次核验覆盖文件结构和跳转目标，未在 Axure 桌面客户端逐页播放。未测试原生 Figma 文件导入。

## 历史大工程回归

另一份内部画板工程在 jsdom 中渲染了 193 个页面及状态，执行 15 条预设流程和 73 次点击，包含动作阻断。该数据用于说明工程规模，原始页面和资料不公开。数字不能代表 193 项真实业务测试，也不能从三页公开示例复现。

## 本机复跑

先完成[安装](../README.md#从本机开始)。运行 npm ci 后再执行 Python 测试，否则 Studio 测试可能跳过。画板测试还需要中文字体及 pdftoppm。复跑请用新的工程目录。

```powershell
npm test
python -m unittest discover -s test -v
python proto.py studio-init work/full/project.json
python proto.py scenarios work/full/project.json
python proto.py studio-init work/small/project.json --template compact
python proto.py scenarios work/small/project.json
python proto.py export example/handoff/project.json --format dev --out work/dev
node test/react.cjs work/dev
```

[按步骤复跑按钮修改与恢复](guide.md#只改首页入口) · [复跑 RP 编译与回读](workflows.md#figma-到-axure)

尚未验证 macOS、Linux、其他浏览器、原型跨平台往返保真度或真实服务权限。测试结果只描述以上环境和样例。
