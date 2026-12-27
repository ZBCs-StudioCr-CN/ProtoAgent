# ProtoAgent 使用手册 · 专为 AI 智能体设计的组件式交互原型编辑器

[首页](../README.md) · [AI 编辑步骤](agent.md) · [交付案例](workflows.md) · [验收记录](verification.md)

ProtoAgent 在本地运行。智能体通过 MCP 或命令行读取工程和组件定义，组装页面、绑定交互并预演补丁。

| 入口 | 适合的工作 | 交付 |
| --- | --- | --- |
| Studio v2 试用版 | 在已注册模板中按节点修改属性，复测表单与数据行为 | 可离线打开的网页、九张状态图和验收报告 |
| 画板 v1 | 复用自定义组件，增删页面、节点、跳转和流程 | Sketch、PNG、PDF、SVG、React 开发包和可选 RP9 |

## 直接交付成品

完成[本机安装](../README.md#从本机开始)后，AI 可直接把当前版本交给离线 Chromium 验收。通过后生成一个新目录，保留原工程和历次交付。

```powershell
python proto.py deliver example/tide/project.json --formats sketch pdf svg dev
```

- 体验者打开 `index.html` 即可操作原型。画板支持浏览器前进和返回，表单仅在本次演示中保留，业务按钮不提交真实数据。
- 继续编辑时使用 `ProtoAgent.zip`。其中包含本版工程、网页、封面和所选格式。Studio 附带当前快照与依赖声明。交付包不含旧版历史、评审留言和验收日志。重新编辑需要匹配版本的 ProtoAgent 和本机依赖。
- 画板按命名流程实际点击，并访问其余页面。配置了竖屏排版的工程会分别验收两种布局，竖屏导出物位于 `portrait/`。未配置时按原画板比例缩放。Studio 交付网页，运行模板定义的业务场景。

只生成画板网页可用 `export --format present`，征集改字意见可用 `export --format review`。这两个快捷导出都跳过浏览器验收。

## 组件和文件存在哪里

- **画板 v1**　`project.json` 保存组件定义、实例、页面和流程。`patch --file` 读取本地 JSON 操作列表。通过 `add` 写入 `/components/组件名`，再用 `use` 和 `args` 引用。[创建导航卡的例子](agent.md#创建并复用导航卡)展示了完整流程。备份历史版本时带上同目录的 `.history/`。
- **Studio v2**　`project.json` 记录当前和历史版本，`.snapshots/<版本>/` 保存页面、动作、主题、示例数据、已固定的自定义组件和组件锁。组件定义见 [catalog.mts](../studio/catalog.mts)，渲染实现见 [workspace.tsx](../studio/workspace.tsx)。补丁允许对已注册字段执行 `test` 和 `replace`；`component-use` 可把本机组件库中的 JSON 展示组件加入页面。旧工程的快照仍可读取和恢复。
- **交付文件**　Studio 的网页、状态图和报告位于工程旁的 `build/<版本>/review-…/`。画板使用 `export --out` 可另选输出目录。MCP 的 `publish` 只生成本地文件。
- **示例数据**　知识库网页把收藏和新建记录存在浏览器的 `localStorage`，不可用时只在当前页面内存中保留。记录不会写回工程源文件。

Studio 的共享组件库默认位于用户主目录的 `.protoagent/components/`，可用 `PROTO_COMPONENT_LIBRARY` 环境变量改到另一处本地目录。工程会保存所用组件的完整定义，因此共享库文件后来被删除，也不影响已固定版本的工程。把 React、Vue 或设计稿文件放进工程目录，不会自动注册为可用组件。

## 导入和复用 Studio 组件

下面的示例把一个课程提醒放在知识库页面末尾。文件格式是 JSON 契约：`type`、语义版本、字段、外观和标题/正文字段映射。导入只校验并保存本地文件，实际加入工程时会固定定义、创建节点、运行原有浏览器场景。一个类型在同一工程只能固定一个版本。

```powershell
$p = 'work/library/project.json'
python proto.py studio-init $p
python proto.py component-import $p --file example/course-notice.json
python proto.py component-list $p --query 课程
$base = (python proto.py check $p | ConvertFrom-Json).revision
$args = @('component-use',$p,'--kind','CourseNotice','--version','1.0.0','--node','notice','--file','example/course-notice-props.json','--expected',$base)
python proto.py @args
python proto.py @args --apply
python proto.py inspect $p --node notice
```

预演返回影响节点。应用后，`component-use` 在三个宽度打开离线页面，检查新组件文字及原有搜索、收藏、创建和失败重试。另一个 Studio 工程可从同一本机库使用 `CourseNotice`。需要备份跨工程库时复制 `.protoagent/components/`；已用过的定义另存于每个工程的 `.snapshots/`。通过 `history` 和 `restore` 可回到加入组件前的版本。MCP 对应工具为 `component_import`、`component_list`、`component_use`。

此格式只支持声明式展示区块和文字字段。需要按钮事件、远程数据或任意 React/Vue 逻辑时，需扩展受信运行时代码并注册动作。

## 试用 Studio

已在 Windows、Python 3.14、Node 24 和 Chromium 上验证。在仓库根目录用同一 Python 环境运行下面的命令。

```powershell
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py studio-init work/library/project.json
python proto.py check work/library/project.json
python proto.py catalog work/library/project.json --query 创建
python proto.py inspect work/library/project.json --node title
python proto.py scenarios work/library/project.json
```

打开最后一条命令返回的 index.html。试试搜索“曝光参数”，收藏找到的知识库，再创建一个问答库。刷新后可重新找到记录。重置示例会清除当前示例的更改。浏览器禁用本地存储时数据只保留到关闭页面。给地址加上 `#timeout` 或 `#denied` 后重新加载，可体验首次超时或无权限的场景。

使用 `studio-init work/compact/project.json --template compact` 可创建省略详情的五组件版本。两种模板都只使用示例数据。名称上限 32、当前集合内去重和教师创建权限是演示假设。未连接真实账号和业务接口。

## 只改首页入口

```powershell
$p = 'work/library/project.json'
$base = (python proto.py check $p | ConvertFrom-Json).revision
$scope = @('--file','studio/rename.json','--expected',$base,'--allow','kb','--nodes','title','--fields','props.button')
python proto.py patch $p @scope
```

确认预演只列出 title 的 props.button 后再提交。提交时自动运行浏览器验收，单独修改入口文案时还会比较三个宽度的首页截图。按钮区域外有差异会保留诊断并阻止切换。

```powershell
python proto.py patch $p @scope --apply
python proto.py history $p
$current = (python proto.py check $p | ConvertFrom-Json).revision
python proto.py restore $p --expected $current --revision $base
```

最后一条只预演恢复。确认后运行 `python proto.py restore $p --expected $current --revision $base --apply`。每个工程单独用一个目录，备份时保留 project.json 和整个 .snapshots。工程入口原子切换到已验证快照，快照包含需求、页面、动作约束、主题、种子和组件锁。依赖锁或组件目录摘要不一致会阻止加载，请用匹配的源版本打开。

Studio 支持对实例属性、theme.accent、actions.delayMs 和 actions.nameLimit 进行 test 或 replace。主题影响全部节点，须逐项列出允许范围。业务代码和事件绑定由受信组件包维护。试点只支持单页模板和网页导出。

## 接入 MCP

先初始化工程，再把 [示例配置](../mcp.example.json) 中的两个占位符换成本机绝对目录。`python proto.py mcp work/library/project.json` 按工程版本选择工具。Studio 提供 check、describe、catalog_search、resolve、patch、component_import、component_list、component_use、history、restore、run_scenarios、preview、deliver 和 publish。preview 支持 normal、empty、duplicate 三个状态和 1440、1280、768 三种宽度。publish 的 web 输出只写本机。

## 测试和源码打包

```powershell
npm test
python -m unittest discover -s test -v
python tools/release.py --zip build/ProtoAgent-source.zip
```

打包工具按文件清单收集源码，检查常见本机路径、凭据格式和包下载来源。在 Git 工作区还会核对已跟踪和未忽略文件名。已有同名压缩包不会被覆盖。发布前请复核实际暂存差异并确认项目自身许可。第三方来源与交付说明见[鸣谢](../ACKNOWLEDGMENTS.md)。

## 画板 v1

[Sketch 文件交接](sketch.md)涵盖画板分析、单画板导入、分组导出和文字回读。
供 Agent 调用的本地组件原型生成器。命令行和 stdio MCP 共用同一个校验器、修改器和导出器。画板工程以 project.json 为唯一输入。生成器没有站点专用菜单、浏览器抓取、LLM 依赖或线上写操作。Agent 依据截图、界面或需求建模，模型负责重复生成、检查和局部更新。

### 运行画板

在 Windows 上以 Python 3.14.2、Node 24 和微软雅黑验证。基础依赖见 requirements.txt。PNG 需要 PATH 中的 pdftoppm。Windows 默认读取 C:/Windows/Fonts/msyh.ttc 与 msyhbd.ttc。其他环境用 PROTO_FONT_REGULAR 和 PROTO_FONT_BOLD 指向含中文的 TrueType 字体文件。npm ci 安装本地图标源文件、标签和许可。首次预览或导出时按需生成 PNG。npm run icons 可重建已缓存的 Lucide 图标。

```powershell
python -m pip install -r requirements.txt
npm ci
python proto.py init work/project.json
python proto.py check work/project.json
python proto.py inspect work/project.json --page home
python proto.py export work/project.json --format png --page home
python proto.py export work/project.json --format pdf
python proto.py export work/project.json --format svg
python proto.py export work/project.json --format dev
python proto.py mcp work/project.json
```

默认输出至项目旁的 `build/<revision>/<format>`。PNG 是单页预览。PDF 使用矢量文字、书签及文内跳转，前景链接裁开底层卡片热区。SVG 按画板保留文本和形状，图标为嵌入图像。导入设计软件时不承诺保留交互。rp1 是本地编译中间稿和资源目录。rp 是供 Axure RP 9 使用的一个可编辑文件，页面切换模拟状态，表单可编辑。没有从手工修改的 RP 或 SVG 反向合并到 JSON 的功能。

### 节点定位与跨工程复用

先确认素材的使用权限。画板工程本身就可以作为组件来源。以下示例在全新工程里添加一行场次，点「查看场次」进入已有详情页。默认示例画板宽 640 像素，场次行宽 590 像素。

```powershell
$src = 'example/tide/project.json'
$dst = 'work/transfer/project.json'
python proto.py init $dst
python proto.py inspect $src --query '潮水退去以后'
python proto.py inspect $src --page program --node tide.title
python proto.py catalog $src --kind icon --query '电影' --limit 5
$from = (python proto.py catalog $src --query Show | ConvertFrom-Json).revision
$to = (python proto.py check $dst | ConvertFrom-Json).revision
python proto.py inspect $dst --page home
'{"use":"Show","x":24,"y":210,"args":{"time":"19:30","name":"林间最后一班车","detail":"62 分钟 / 双耳录音","target":"details"}}' | Set-Content work/transfer/slot.json -Encoding utf8
python proto.py component-use $dst --source $src --revision $from --expected $to --page home --node evening --file work/transfer/slot.json
```

预演结果中 `affected` 应只有 `home`。确认后在最后一条命令末尾加 `--apply` 写入，再用 `python proto.py export $dst --format review` 查看。新实例和四个颜色变量会随目标工程保存，来源工程的其他页面、历史和事件处理不会复制。目标工程应已有对应的跳转目标和事件定义。

- 同名且内容一致的定义直接复用。颜色冲突、图层顺序不同、嵌套组件名由参数动态指定、节点已存在或任一版本过期都会中止操作。后续修改来源组件不会自动更新目标工程。
- 组件目录按名称或参数搜索。图标支持英文名、英文标签和部分常用中文词。使用 `--limit` 和 `--offset` 分页，每次最多 50 条。图标名称可直接填入 `icon` 字段。保留交付物中的许可说明。
- `inspect --query` 在可见控件的 ID 和文字中搜索。返回文本最多 80 字符，完整文字由 `--page` 与 `--node` 联合查询。返回的 `labelPath` 可能指向共享定义，仍需预演影响范围。

### 离线评审与反馈回读

画板 v1 可以导出单文件网页，适合没有开发环境的评审者。生成网页需要安装 Node 和项目依赖。打开网页只需现代浏览器。页面、图标和文字都包含在文件里，分享前应检查全部画板内容。演示支持页面跳转和本次会话中的表单输入，外部业务服务不会执行。

在新的目录中复制示例工程并导出。

```powershell
New-Item -ItemType Directory work/tide
Copy-Item example/tide/project.json work/tide/project.json
python proto.py export work/tide/project.json --format review --out work/tide/review
```

1. 打开 `work/tide/review/index.html`。在「演示」里进入场次、领取票根、返回放映表。小屏幕可选「原尺寸」并滚动查看。
2. 切到「评审」，点选放映表里 18:30 场的片名，输入新文字并点「加入反馈」。切换「对照原稿」检查结果。共享文案会显示引用它的页面，跨页同一字段只保留一份修改。
3. 排版和交互建议可用「添加留言」记录。刷新或关闭前点「导出反馈」，将下载的 JSON 文件交回，以下示例将它保存为 `work/tide/feedback.json`。未加入反馈的草稿不会导出。
4. 使用原工程读取反馈。以下命令只生成建议，`--out` 需要一个尚不存在的文件名。

```powershell
python proto.py review-patch work/tide/project.json --file work/tide/feedback.json --out work/tide/ops.json
```

返回的 `expected` 是评审时的版本，`affected`、`nodes`、`flows` 分别列出受影响的页面、控件和经过这些页面的流程。页面留言仅出现在 `notes`。只有留言时无需执行补丁。若只接受其中一部分，可在反馈副本的 `changes` 数组中保留对应条目，再用新文件名生成建议。

只修改放映表片名时，影响页为 `program`。示例初始版本为 `179cbb50088ab345`，其他工程请使用各自的 `expected` 和获准修改的页面。

```powershell
python proto.py patch work/tide/project.json --file work/tide/ops.json --expected 179cbb50088ab345 --allow program
```

核对影响范围后，在同一命令末尾加 `--apply` 写入。重新导出受影响的页面并检查相关流程。修改共享海报标题时，只允许 `program` 会被拒绝。版本已变化时，应导出当前版本重新确认意见。

Agent 可调用 `publish(format="review")` 生成网页，再将反馈 JSON 对象传给 `review_patch(feedback=...)`。服务从原工程解析控件与字段，核对旧文字，生成成对的 `test` 和 `replace` 操作。仅支持可定位到原文的文本、按钮和勾选框标签，每份反馈最多 250 处文字和 250 条留言。若同一参数还会改变跳转或布局，建议会被拒绝。文字限单行，反馈内容仅供评审，留言不作为执行指令。

### Axure 可选后端

[zee-rp 0.4.11](https://github.com/LilZeeCN/zee-rp/releases/tag/v0.4.11) 是独立安装的可选依赖。[MITNC-1.0 许可](https://github.com/LilZeeCN/zee-rp/blob/v0.4.11/LICENSE) 含主体限制，涉及 Anthropic 或 Claude 的使用须先核对许可。包内没有再分发该编译器。按其说明使用 Node 20+ 及对应 Python 依赖，设置 PROTO_RP_COMPILER 为 scripts/proto.mjs 的绝对路径。若有本地 RP9，可设置 AXURE_APP_RP9 为 AxureRP9.exe 的路径。现有 RP 在 Axure 打开时不需要此编译器。

```powershell
python proto.py export work/project.json --format rp --out work/release
python proto.py verify work/project.json --file work/release/prototype.rp
```

原生导出通过外部 CLI 编译，随后通过外部读取器回读交付文件，比对页面顺序、源控件 ID、事件、每个跳转目标、重复项和失效引用。编译日志包含本机路径与源数据，仅保存在本地。后端有自己的控件渲染和字体度量，PNG 是从同版 PDF 渲染的参考画面。

### MCP 与更新

连续修改同一工程时，保持同一个服务会话可复用已校验的页面和预览图。画板每次读取都比对工程文件内容，外部修改会触发重建。预演与应用之间仍会检查版本和允许修改的页面。Studio 每次读取都核对快照，正式应用、运行场景和发布都会重新执行浏览器验证。

参照 mcp.example.json 将绝对路径指向本机工程。一个服务进程只绑定一个项目，未写入用户全局配置。工具 create_project、describe、check、patch、history、restore、preview、deliver、publish 均通过 stdio 提供。publish 仅写本地。当路径不存在时先调用 create_project，存在时从 check 获取 revision，describe 读取 manifest、page、component、tokens、events、flows、schema 或 atom。

```json
{
  "operations":[{"op":"replace","path":"/pages/home/nodes/name/label","value":"课程中心"}],
  "expected":"调用 check 得到的 revision",
  "allowed_pages":["home"],"dry_run":true
}
```

先预演再将 dry_run 设为 false。共享组件导致范围外变化会被拒绝。CLI 用 patch 加 --file 指定只含 operations 数组的文件，--expected 指定版本，--allow 指定页面，--apply 才落盘。diff 用 --file 指向另一个工程文件。每次写入前将旧版存入项目目录的 .history，通过画板 MCP 的 history 查询及 restore 预演并恢复。画板 v1 的 CLI 不提供这两条命令。锁定、版本比较及同目录原子替换保护并发修改。每个项目使用独立目录。预演比较展开后的控件、顺序、画布、事件与标题，不能替代人工检查视觉语义。版本号反映源数据，升级渲染器另用新输出目录。

### 模型

- 查看 example/project.json 与 python proto.py schema example/project.json。页面和组件的 nodes 按绘制顺序保存，键是稳定 ID。组件实例用 use、args、x、y，参数用 $name，颜色引用用 ~token。嵌套组件采用局部坐标，最多 16 层。
- 原子控件有 rect、text、icon、button、input、select、check。to 表示页面目标，bind 是字段名，event 引用 events 注册表。纯色覆盖层可设 overlay 以裁去背后相交的文字及表单。画板是固定尺寸。图标可从本地目录按名称或标签查找。
- 使用 flows 建立跨页面用例。拒绝未注册事件、重复标题、越界控件、断链、孤页、不可返回的路径及损坏的用例。截图请用 preview，交付前检查所有受影响页。evidence 可记录脱敏的证据说明。开发包 manifest 会包含该字段。

### 前端复用

将 dev/Prototype.tsx 与 screens.json 引入 React 工程，静态资源指向 dev/icons。manifest.json 包含来源和页面指纹，bindings.json 列出字段及操作。原始组件、色板、字段结构和图标许可单独提供。

```tsx
import {Prototype, type Screens} from './dev/Prototype'
import data from './dev/screens.json'
export function Demo(){
  return <Prototype model={data as Screens} icons="/icons/"
    onAction={async ({action,page,values})=>{
      console.log(action,page,Object.keys(values[page]??{}))
      return false // 仅演示阻止跳转，接入时换成业务适配器
    }}/>
}
```

不传 onAction 时直接演示，回调返回 false 或抛出错误则留在原页。按 action 显式分发给业务层，值按页面隔离。多步表单可读取 values 的相关页面，切勿直接提交所有页面的数据。render 可按页面和稳定元件 ID 替换单个控件。上线前仍需补全接口、权限、校验、内容数据、无障碍与响应式布局。

### 画板测试

python -m unittest discover -s test -v 验证 MCP、回滚、越界、影响范围、PDF 确定性及热区。安装 npm 依赖后，`node test/react.cjs <dev目录>` 在 jsdom 渲染每个状态并沿 flows 触发点击。只使用可信源工程及可信的外部编译器。
