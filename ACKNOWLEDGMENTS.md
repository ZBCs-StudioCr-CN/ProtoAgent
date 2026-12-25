# ProtoAgent 鸣谢与依赖说明

## 设计参考

感谢 [Sculta](https://github.com/wrong-nebula/sculta) 对 Agent 驱动编辑和预览验收流程的启发。ProtoAgent 通过自己的工程模型、修改范围检查和快照机制实现编辑流程。

## 运行与构建依赖

第三方库通过包管理器安装，依赖名称和版本保留上游标识。原型中的界面文案、组件绑定、演示记录、场景和版本操作由 ProtoAgent 维护。

| 用途 | 项目 |
| --- | --- |
| 命令与工程校验 | [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)、[Pydantic](https://pypi.org/project/pydantic/)、[jsonpatch](https://pypi.org/project/jsonpatch/) |
| 画板与预览 | [ReportLab](https://pypi.org/project/reportlab/)、[Pillow](https://pypi.org/project/pillow/)、[pypdf](https://pypi.org/project/pypdf/)、[Poppler](https://poppler.freedesktop.org/) 的 pdftoppm |
| 组件目录与运行时 | [json-render](https://github.com/vercel-labs/json-render)（Apache-2.0）、[React](https://github.com/facebook/react)、[Ant Design](https://github.com/ant-design/ant-design)、[Zod](https://github.com/colinhacks/zod)（后三者为 MIT） |
| 图标 | [Lucide](https://lucide.dev/license)（ISC 和部分 MIT）、[resvg-js](https://github.com/thx/resvg-js)（MPL-2.0，构建时使用） |
| 构建与测试 | [TypeScript](https://github.com/microsoft/TypeScript)、[esbuild](https://github.com/evanw/esbuild)、[jsdom](https://github.com/jsdom/jsdom)、[Playwright](https://playwright.dev/python/) |

## 交付时保留的文件

- Studio 离线包将实际打入网页的第三方包版本和许可收集到 `THIRD-PARTY.txt`，随网页一起交付。is-mobile 从发行包的 README 读取许可，icons-svg 使用[同一图标项目的 MIT 许可](https://github.com/ant-design/ant-design-icons/blob/master/LICENSE)。
- 画板图标由 Lucide 在本地生成，调整描边宽度和颜色。保留导出目录中的 `ICON-LICENSE.txt` 或开发包中的 `icons/LICENSE.txt`。
- 可选 RP9 适配器只调用单独安装的 [zee-rp](https://github.com/LilZeeCN/zee-rp/releases/tag/v0.4.11)。[MITNC-1.0](https://github.com/LilZeeCN/zee-rp/blob/v0.4.11/LICENSE) 包含使用主体限制。源码包不含该工具、模板或预编译产物。

这些说明列出第三方来源。ProtoAgent 自身的授权以项目所有者另行发布的许可为准。
