# 工程与文件操作

[首页](../README.md) · [MCP 操作](agent.md) · [Sketch 文件](sketch.md)

## 画板 v1

下列命令由 AI 在项目根目录执行。每个工程使用独立目录。指定规范时使用 `init 路径 --file 规范.json`。不传文件时生成中性的两页基础工程。可直接用 `check` 读取已有工程，无需初始化。

```powershell
$p = 'work/demo/project.json'
python proto.py schema $p
python proto.py init $p --file example/project.json
$rev = (python proto.py check $p | ConvertFrom-Json).revision
python proto.py inspect $p --page home --node open.press
python proto.py catalog $p --kind atom
$change = @('component-import',$p,'--file','example/component.json','--page','home','--node','external','--expected',$rev)
python proto.py @change
python proto.py @change --apply
python proto.py deliver $p --formats pdf svg dev
```

`component-import` 读取单个 JSON 包。用 `components` 提供定义，`instance` 指定实际渲染的组件、坐标和参数，`tokens` 可选。仅复制该实例引用的组件和颜色变量。同名但不同的定义、覆盖现有节点、未知参数、缺失引用和越界都会被拒绝。导入文件只包含声明式数据。

颜色字段引用 `~变量名`。表单控件可设置 `controlColor` 和 `hintColor`，未指定时沿用文字颜色。各交换格式及浏览器原生控件可表现不同。横向画板可添加 `portrait`，通过页面或组件中的同名节点覆盖坐标、尺寸、字号和半径。内容和动作沿用主布局。

## 截图与交付

- 保存画板时在 `build/<revision>/previews/` 保存 PDF 渲染的中间 PNG，包含新增或变更的页面和已定义的竖版。截图依赖 pdftoppm、字体与本地图标。预演不写入工程。
- `deliver` 在新目录生成 `index.html`、封面、可编辑工程和压缩包。逐页浏览器截图单独保存在 `screenshots/`，不混入网页或工程压缩包。Studio 带有配套 THIRD-PARTY.txt。历史备份应保留 `.history/` 或 Studio 的 `.snapshots/`。
- 单独导出使用 `export 工程路径 --format present|png|pdf|svg|dev`，选择一种格式。PNG、SVG 可带 `--page`。默认输出目录为 `build/<版本>/<格式>`，可用 `--out` 指定新目录。快速导出不执行完整网页验收。
- 通过浏览器验证仅说明本地原型能执行指定操作。真实接口、客户端文件往返和真机表现需按目标环境另行验证。

### 节点定位与跨工程复用

选择有权使用的本机 v1 工程作为组件来源。以下命令向已有的目标工程添加一个实例。将 `Card` 换成源工程中的组件名，`instance.json` 提供 `use`、`x`、`y` 与 `args`。目标页 ID 为 `home`，新实例 ID 为 `card`。

```powershell
$src = 'work/source/project.json'
$dst = 'work/target/project.json'
$from = (python proto.py catalog $src --query Card | ConvertFrom-Json).revision
$to = (python proto.py check $dst | ConvertFrom-Json).revision
python proto.py inspect $dst --page home
python proto.py component-use $dst --source $src --revision $from --expected $to --page home --node card --file instance.json
```

预演结果中 `affected` 应只有 `home`。核对范围后在最后一条命令末尾加 `--apply` 写入，再用 `python proto.py export $dst --format present` 查看。新实例和所需颜色变量会随目标工程保存，来源工程的其他页面、历史和事件处理不会复制。目标工程应已有对应的跳转目标和事件定义。

- 同名且内容一致的定义直接复用。颜色冲突、图层顺序不同、嵌套组件名由参数动态指定、节点已存在或任一版本过期都会中止操作。后续修改来源组件不会自动更新目标工程。
- 组件目录按名称或参数搜索。图标支持英文名、英文标签和部分常用中文词。使用 `--limit` 和 `--offset` 分页，每次最多 50 条。图标名称可直接填入 `icon` 字段。保留交付物中的许可说明。
- `inspect --query` 在可见控件的 ID 和文字中搜索。返回文本最多 80 字符，完整文字由 `--page` 与 `--node` 联合查询。返回的 `labelPath` 可能指向共享定义，仍需预演影响范围。

### AI 交接包

每次 `deliver` 额外写入独立的 `AI-handoff.zip`。对外展示只需 `index.html`。需要继续编辑时使用 `ProtoAgent.zip`。交接包和截图可包含源数据，按需提供给实现方。

从 `handoff.json` 读取 `format=ProtoAgent.handoff/1`、`kind`、`revision` 和文件索引。v1 画板的 `project.json` 保留组件定义、嵌套实例、参数、事件和原始颜色引用。按 `layouts.main` 或 `layouts.portrait` 获取宽高，按页面 ID 找到图层 JSON 和浏览器截图。图层以页面左上角为原点，使用 CSS 像素，按从后到前的顺序排列。`id` 为点号分隔的实例路径，`to` 指向目标页，`bind` 表示控件绑定，`event` 与清单中的动作对应。以 `start` 为入口，用 `flows` 检查结果。图标和许可在 `icons/`，`tokens.json` 为 sRGB 颜色交换数据。截图反映验收流程访问页面时的状态。

```powershell
$delivery = python proto.py deliver example/project.json --out work/delivery | ConvertFrom-Json
$zip = $delivery.handoff
python proto.py init work/rebuilt/project.json --file $zip
```

导入时校验清单内的 SHA-256 和工程版本，仅解析数据，使用工程定义和本机同版本图标库重建。校验值用于发现损坏，不能证明来源身份。压缩包解压总量上限为 512 MiB，工程和清单各不超过 64 MiB。Studio v2 的 `kind=studio` 交接包提供结构化快照与状态截图。继续编辑 v2 应解压可编辑包并打开其中的工程。

### 独立格式交换

原先在 `proto.py` 下的第三方格式命令均迁到 `python -m adapters`。从包含适配器的源码根目录运行。上述 `$zip` 也可换成 v1 工程 JSON。每次写入新目录，默认选主布局，存在竖版时可加 `--layout portrait`。转换失败不修改已验收的交付物。

```powershell
python -m adapters export $zip --format sketch --out work/design
python -m adapters export $zip --format figma --out work/figma
python -m adapters export $zip --format rp1 --out work/rp-text
```

Sketch 读写见[画板交接](sketch.md)。`figma.recipe.json` 描述画框、图层、样式、组件来源、控件和跳转目标，由下游 AI 在目标环境实现。它不能作为原生 `.fig` 打开。RP1 输出中间文本与素材，无需额外编译器。任意业务事件和后台服务仍需由目标实现接入。

### RP9 二进制文件

仅使用 `rp`、`rp-inspect`、`verify` 时需另配可信的本机 [zee-rp 0.4.11](https://github.com/LilZeeCN/zee-rp/releases/tag/v0.4.11) 与配套读取器。按其说明安装依赖，将 `PROTO_RP_COMPILER` 指向 `scripts/proto.mjs` 的绝对路径。该工具的 [MITNC-1.0 许可](https://github.com/LilZeeCN/zee-rp/blob/v0.4.11/LICENSE) 含主体限制，使用前请核对。两个源码包均不含该工具。

```powershell
python -m adapters export $zip --format rp --out work/rp
python -m adapters rp-inspect work/rp/prototype.rp
python -m adapters verify $zip --file work/rp/prototype.rp
```

适配器指定本地文件模式，关闭预览，隔离桌面软件路径与模板。临时目录中的编译产物不随文件交付。回读检查页面、源控件、动作和跳转目标。转换器可能施加格式默认值或拒绝不兼容的布局，回读不保证客户端像素一致。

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

先预演再将 dry_run 设为 false。共享组件导致范围外变化会被拒绝。CLI 用 patch 加 --file 指定只含 operations 数组的文件，--expected 指定版本，--allow 指定页面，--apply 才落盘。diff 用 --file 指向另一个工程文件。每次写入前将旧版存入项目目录的 .history，通过画板 MCP 的 history 查询及 restore 预演并恢复。画板 v1 的 CLI 不提供这两条命令。锁定、版本比较及同目录原子替换保护并发修改。每个项目使用独立目录。预演比较展开后的控件、顺序、画布、事件与标题，源文件中的设计意图由调用方核对。版本号反映源数据，升级渲染器另用新输出目录。

### 模型

- 查看 example/project.json 与 python proto.py schema example/project.json。页面和组件的 nodes 按绘制顺序保存，键是稳定 ID。组件实例用 use、args、x、y，参数用 $name，颜色引用用 ~token。嵌套组件采用局部坐标，最多 16 层。
- 原子控件有 rect、text、icon、button、input、select、check。to 表示页面目标，bind 是字段名，event 引用 events 注册表。纯色覆盖层可设 overlay 以裁去背后相交的文字及表单。画板是固定尺寸。图标可从本地目录按名称或标签查找。
- 使用 flows 建立跨页面用例。拒绝未注册事件、重复标题、越界控件、断链、孤页、不可返回的路径及损坏的用例。截图请用 preview，交付前检查所有受影响页。evidence 可记录脱敏的证据说明。开发包 manifest 会包含该字段。

### 前端复用

将 dev/Prototype.tsx 与 screens.json 引入 React 工程，静态资源指向 dev/icons。manifest.json 包含来源和页面指纹，bindings.json 列出字段及操作。原始组件、色板、字段结构和图标许可单独提供。

```tsx
import {Prototype, type Screens} from './dev/Prototype'
import data from './dev/screens.json'
export function PrototypeView(){
  return <Prototype model={data as Screens} icons="/icons/"
    onAction={async ({action,page,values})=>{
      console.log(action,page,Object.keys(values[page]??{}))
      return false // 阻止跳转，接入时换成业务适配器
    }}/>
}
```

不传 onAction 时仅使用本地交互，回调返回 false 或抛出错误则留在原页。按 action 显式分发给业务层，值按页面隔离。多步表单可读取 values 的相关页面，切勿直接提交所有页面的数据。render 可按页面和稳定元件 ID 替换单个控件。上线前仍需补全接口、权限、校验、内容数据、无障碍与响应式布局。

### 画板测试

python -m unittest discover -s test -v 验证 MCP、回滚、越界、影响范围、PDF 确定性及热区。安装 npm 依赖后，`node test/react.cjs <dev目录>` 在 jsdom 渲染每个状态并沿 flows 触发点击。只使用可信源工程及可信的外部编译器。

## 兼容旧 Studio v2 工程

`project.json` 指向 `.snapshots/` 中的工程版本，保留原组件锁键和版本算法。专用组件与模板在 `studio/compat/`。仅在打开 v2 文件或显式执行 `studio-init` 时使用。模板支持 library 和 compact。使用 `scenarios` 运行交互并输出状态图，`history` 查看版本，`restore` 预演回滚。Studio 不支持画板格式导出。

Studio 的共享组件库默认位于用户主目录的 `.protoagent/components/`，可用 `PROTO_COMPONENT_LIBRARY` 环境变量改到另一处本地目录。工程会保存所用组件的完整定义，因此共享库文件后来被删除，也不影响已固定版本的工程。把 React、Vue 或设计稿文件放进工程目录，不会自动注册为可用组件。

### 导入和复用 Studio 组件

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
