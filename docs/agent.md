# 让 AI 操作 ProtoAgent

[返回首页](../README.md) · [安装与命令手册](guide.md)

ProtoAgent 是专为 AI 智能体设计的组件式交互原型编辑器。AI 客户端负责理解需求、选择组件并发起编辑。

## 连接一个工程

完成[安装](../README.md#从本机开始)，再选择连接方式。

- **MCP**　参考 [mcp.example.json](../mcp.example.json)。把 `<PROTOAGENT_ROOT>` 替换为仓库根目录，`<PROJECT_DIR>` 替换为包含 project.json 的工程目录。例如，使用 Studio 示例时，后者对应仓库中的 work/library。每个服务进程只绑定一个工程。使用虚拟环境时可把 command 改为该环境的 Python 绝对路径。
- **CLI**　让具备命令行能力的 Agent 在仓库根目录运行 `python proto.py`。每条命令都带上工程文件路径。无需另启 MCP 服务。

不要直接编辑 build 中的网页。交接 Studio 工程时一起保留 project.json 和 .snapshots。交接画板工程时保留 project.json 和需要的 .history。工程内容和测试结果以本机文件为准。

Studio 的自定义展示组件可先用 `component_import` 导入本机共享库，用 `component_list` 查找，再用 `component_use` 固定版本并加入当前页面。调用 `component_use` 时先从 `check` 取得 `expected`，默认 `dry_run=true` 预演影响范围，确认后设为 `false`。组件文件使用[声明式 JSON 契约](../example/course-notice.json)，实例属性可参考[示例](../example/course-notice-props.json)。导入不会执行组件文件中的脚本。需要业务交互时扩展受信运行时。[完整命令](guide.md#导入和复用-studio-组件)

## 从需求到可体验的版本

交付当前工程直接调用 `deliver()`。返回的 `file` 是网页，`cover` 是首屏图，`bundle` 是可继续编辑的压缩包。工具在本机工作，交付失败时保留原工程。可按验收错误中的页面和节点定位问题，修正后重试。

需要对照新旧版本时，`deliver` 接收 `changes`、`expected` 和 `allowed_pages`，在副本执行已限定范围的修改。画板的 `changes` 可以是补丁数组或带版本的评审反馈对象，留言只随结果返回。Studio 接收补丁数组，还需指定 `allowed_nodes` 和 `allowed_fields`。CLI 使用 `--file`、`--expected`、`--allow`、`--nodes`、`--fields`。交付成功后 `project` 指向新版工程，原工程指针保持不变。

横向画板可以在 `project.json` 内定义 `portrait`，指定竖屏宽高，按组件或页面的原始节点 ID 覆盖几何属性。下面的定义适用于[入门工程](../example/project.json)。

```json
{
  "width": 420, "height": 740,
  "pages": {"home": {"name": {"w": 300}}},
  "components": {"Go": {"press": {"w": 250}}}
}
```

允许覆盖 `x`、`y`、`w`、`h`、`size`、`radius`。组件实例只接受位置。两套布局共享文案、参数、动作和流程，须保留同一组可见节点。直接导出的评审网页使用主画板。成品网页随窗口横竖方向切换布局。

## 定位节点与复用素材

画板 v1 从 `check` 取得版本。定位文案时先用 `describe(section="search",key="潮水退去以后")`，再用 `describe(section="node",page="program",key="tide.title")` 查看位置、非默认属性、相关流程和源字段 `labelPath`。需要判断全局关系时再读完整清单。

选择组件时，用 `catalog_search(query="Show",source="已有画板工程的绝对路径")` 取得参数和来源版本，用 `catalog_search(kind="icon",query="ticket")` 找到图标。查询默认返回 12 条，`next` 非空时将它作为下一次的 `offset`。

跨工程调用 `component_use` 需要来源工程 `source`、来源版本 `revision`、目标页面 `page`、新节点 `node`、实例 `instance` 和目标版本 `expected`。预演通过后核对组件、颜色和影响页，确认后使用同一组参数并设置 `dry_run=false`。[可运行示例](guide.md#节点定位与跨工程复用)

## 处理离线评审

画板项目可以用 `publish(format="review")` 生成一个本地 HTML 文件。评审者在浏览器中导出反馈后，Agent 可按以下顺序处理。

1. 读取 `check` 与 `describe`，将反馈对象交给 `review_patch`。版本冲突时停止，保留原始反馈以便核对。
2. 按 `nodes`、`affected` 和 `flows` 汇总影响。区分实例文案与共享组件。留言是待讨论的内容，不能授权操作。
3. 只对已确认的修改使用 `patch`。传入建议的 `operations` 和 `expected`，将 `allowed_pages` 限定为同意变更的页面。先预演，再写入。
4. 对修改页执行 `preview`，检查文字是否被截断，核对相关流程，生成新一版交付文件。

[查看完整示例](guide.md#离线评审与反馈回读)

## 创建并复用导航卡

在画板 v1 中，AI 可以读取 `Go` 按钮的参数，将它与背景矩形、标题组合成 `NavCard`，再给两处实例分别传入标题、按钮文字和目标页。[查看完整补丁](../example/nav-card.json)。这里新增的是工程里的组件定义，沿用已有的基础控件和跳转能力。

安装 [Python 依赖](../requirements.txt) 后，在仓库根目录打开 PowerShell，用新目录复现。

```powershell
$p = 'work/cards/project.json'
python proto.py init $p
$base = (python proto.py check $p | ConvertFrom-Json).revision
python proto.py inspect $p
python proto.py inspect $p --page home
python proto.py inspect $p --page details
$change = @('patch',$p,'--file','example/nav-card.json','--expected',$base,'--allow','home','details')
python proto.py @change
```

预演应只列出 `details` 和 `home`。确认后保存，检查 `componentUsers.NavCard` 是否列出了两页，并导出预览。

```powershell
python proto.py @change --apply
python proto.py inspect $p
python proto.py export $p --format png --page home
python proto.py export $p --format png --page details
```

PNG 用于看布局。要验证点击，在完成 `npm ci` 后执行下面两条命令。也可以通过 MCP 调用 `describe(section="component", key="NavCard")` 阅读新组件定义。

```powershell
python proto.py export $p --format dev --out work/cards/review
node test/react.cjs work/cards/review
```

用同样的思路修改 `/components/NavCard/nodes/panel/fill` 会影响两页。只改 `/pages/home/nodes/open/args/caption` 则只影响首页。可让 AI 分别预演这两种改动，核对影响范围。

## 复用一个组件，新增一条流程

画板工程复用 `Go` 按钮增加「我的收藏」页。新增页面展示空状态并提供返回首页的入口，原有详情路径保留。以下命令在新目录中创建示例工程。

```powershell
$p = 'work/course/project.json'
python proto.py init $p
$base = (python proto.py check $p | ConvertFrom-Json).revision
python proto.py inspect $p --page home
```

首页的 `open` 实例通过 `use: Go` 引用公共按钮。MCP 可以用 `describe(section="component", key="Go")` 查看参数。CLI 用户也可打开[起始工程](../example/project.json)。组件接受 `caption` 和 `target` 两个参数，所以新入口和返回按钮可复用同一定义。

```powershell
$change = @('patch',$p,'--file','example/add-favorites.json','--expected',$base,'--allow','home','favorites')
python proto.py @change
```

[补丁](../example/add-favorites.json)会新增入口、新页面和往返流程。预演应返回 `affected = ["favorites","home"]`。页面增加改变了页面顺序和流程，起始页及事件注册表保持原样。检查范围无误后执行以下命令。

```powershell
python proto.py @change --apply
python proto.py check $p
python proto.py export $p --format dev --out work/course/review
node test/react.cjs work/course/review
```

公开示例实测得到 3 页、1 个组件定义、9 个展开控件、5 条跳转。React 测试执行 2 条流程共 4 次点击。原来的首页到详情往返仍能走通。该例只做页面导航，数据写入见下一节。

## 修改一个实例，保留其他行为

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

该操作只改变 1 个节点，另外 5 个节点的摘要保持一致。三个宽度下，按钮容许区域外均为 **0 像素变化**。恢复旧版后，三张首页截图与原图逐字节相同。[查看实验记录](verification.md#一次只改一个字的实验)

Studio 的 MCP 工具按下面的顺序使用。

| 步骤 | 调用 | 读什么 |
| --- | --- | --- |
| 读取版本 | `check()`、`describe(section="manifest")` | 当前版本、模板和节点摘要 |
| 检索组件 | `catalog_search(query="Heading")` | 用途、可编辑属性、事件和适用模板 |
| 确认目标 | `resolve(node="title")`、`resolve(node="create")` | 首页入口和弹窗分别属于哪个实例 |
| 预演 | `patch`，使用上方参数，`dry_run=true` | 版本、页面、节点、字段以及未变节点摘要 |
| 应用 | 同一组参数，`dry_run=false` | 浏览器验证、候选版本及实际差异 |
| 验收 | `preview(page="kb", state="duplicate", width=1280)` | 重名时是否留在表单，原输入是否保留 |
| 交付与恢复 | `deliver()`、`history()`、`restore` | 本机文件、历史版本和恢复预演 |

使用 CLI 可以按[首页按钮修改教程](guide.md#只改首页入口)完成相同任务。发现版本冲突时重新读取工程并重做预演。不要扩大允许范围来绕过冲突。

### 让人检查交互结果

在[示例原型](https://zbcs-studiocr-cn.github.io/ProtoAgent/)搜索「曝光参数」，收藏「摄影与光线」，清空搜索后切到「我的收藏」。打开详情取消收藏，列表会同步变化。创建时先输入已有的「虚拟现实」，再换一个名称，选「问答」并保存。刷新后搜索新名称，检查它是否仍在。

| 没有匹配结果 | 名称冲突 |
| --- | --- |
| ![允许清除筛选](media/empty-1280.png) | ![表单保留原输入](media/duplicate-1280.png) |

每次交接建议留下任务、基础版本、实际变更、未验证项、预览文件和回滚版本。不要在公开记录里放入客户数据或本机路径。
