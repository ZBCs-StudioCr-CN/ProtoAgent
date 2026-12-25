# 让 AI 操作 ProtoAgent

[返回首页](../README.md) · [安装与命令手册](guide.md)

ProtoAgent 是给 AI 用的组件原型编辑器。它提供工具和工程模型。由你使用的 AI 客户端理解需求、选择组件并发起编辑。你可以把这个文件交给 Agent 作为工作指南。

## 连接一个工程

完成[安装](../README.md#从本机开始)，再选择连接方式。

- **MCP**　参考 [mcp.example.json](../mcp.example.json)。把 `<PROTOAGENT_ROOT>` 替换为仓库根目录，`<PROJECT_DIR>` 替换为包含 project.json 的工程目录。例如，使用 Studio 示例时，后者对应仓库中的 work/library。每个服务进程只绑定一个工程。使用虚拟环境时可把 command 改为该环境的 Python 绝对路径。
- **CLI**　让具备命令行能力的 Agent 在仓库根目录运行 `python proto.py`。每条命令都带上工程文件路径。无需另启 MCP 服务。

不要直接编辑 build 中的网页。交接 Studio 工程时一起保留 project.json 和 .snapshots。交接画板工程时保留 project.json 和需要的 .history。工程内容和测试结果以本机文件为准。

## 复用一个组件，新增一条流程

给 AI 的任务可以很短。

> 在画板示例中复用 Go 按钮增加「我的收藏」。新页显示空状态并可返回首页。保留原有详情路径，验证两条流程。

下面的命令能复现 AI 所需的编辑步骤。使用一个新目录。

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

Studio 的 MCP 工具按下面的顺序使用。

| 步骤 | 调用 | 读什么 |
| --- | --- | --- |
| 读取版本 | `check()`、`describe(section="manifest")` | 当前版本、模板和节点摘要 |
| 检索组件 | `catalog_search(query="Heading")` | 用途、可编辑属性、事件和适用模板 |
| 确认目标 | `resolve(node="title")`、`resolve(node="create")` | 首页入口和弹窗分别属于哪个实例 |
| 预演 | `patch`，使用[首页的参数](../README.md)，`dry_run=true` | 版本、页面、节点、字段以及未变节点摘要 |
| 应用 | 同一组参数，`dry_run=false` | 浏览器验证、候选版本及实际差异 |
| 验收 | `preview(page="kb", state="duplicate", width=1280)` | 重名时是否留在表单，原输入是否保留 |
| 交付与恢复 | `publish(format="web")`、`history()`、`restore` | 本机文件、历史版本和恢复预演 |

使用 CLI 可以按[首页按钮修改教程](guide.md#只改首页入口)完成相同任务。发现版本冲突时重新读取工程并重做预演。不要扩大允许范围来绕过冲突。

### 让人检查交互结果

在[示例原型](https://zbcs-studiocr-cn.github.io/ProtoAgent/)搜索「曝光参数」，收藏「摄影与光线」，清空搜索后切到「我的收藏」。打开详情取消收藏，列表会同步变化。创建时先输入已有的「虚拟现实」，再换一个名称，选「问答」并保存。刷新后搜索新名称，检查它是否仍在。

| 没有匹配结果 | 名称冲突 |
| --- | --- |
| ![允许清除筛选](media/empty-1280.png) | ![表单保留原输入](media/duplicate-1280.png) |

每次交接建议留下任务、基础版本、实际变更、未验证项、预览文件和回滚版本。不要在公开记录里放入客户数据或本机路径。
