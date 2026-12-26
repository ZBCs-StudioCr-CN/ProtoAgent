# ProtoAgent · A component-based interactive prototyping tool for AI agents

[中文](../README.md) · [Live demo](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [Offline demo](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip) · [Axure, PDF, SVG and React sample](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip)

ProtoAgent gives your AI assistant the building blocks of a traditional prototyping tool. In a local v1 artboard project, an agent can [define a reusable card](../example/nav-card.json), place it on two screens and wire the buttons to different destinations. Studio v2 lets the agent edit exposed fields in two bundled knowledge-base templates. Current source also imports declarative JSON display components into a local library shared across projects. The live demo shows the bundled prototype. Editing requires a local MCP or CLI client. There is no hosted file storage.

Describe a product flow to an AI assistant. Through MCP or the CLI, the assistant can inspect a project, reuse components, wire up navigation, preview a change and roll it back. You review the working prototype. Ask it to change one button, keep the dialog title intact, then show which pixels changed. In the included experiment, no pixels changed outside the button area across three viewport widths. Restoring the original snapshot reproduced all three home screen images byte for byte.

## Why use a component project

Asking an AI to write one HTML page is a fast way to show an idea. ProtoAgent gives an agent a structured project when the prototype will be revised, tested and handed to someone else.

| Task | One generated HTML page | ProtoAgent |
| --- | --- | --- |
| Reuse | Find and edit repeated markup | Reference a registered component with instance properties |
| Small change | Locate code and check side effects | Scope a patch to a page, node and field before applying it |
| Interaction | Add and maintain tests separately | Check named navigation flows and run Studio browser scenarios |
| Handoff | Relearn the page code and conventions | Read stable IDs, component contracts, revisions and restore history |
| Delivery | Build other formats separately | Export a v1 artboard project to PDF, SVG, React and optional Axure RP 9 |

This compares the workflow of generating a single HTML page. A well-engineered web project can also use components and tests. ProtoAgent packages these editing and review operations as tools an AI agent can call. Direct HTML remains useful for a quick one-page demonstration. Studio can import JSON display components, while new business actions still require runtime registration. The two ProtoAgent project models do not yet convert automatically.

![The teaching library demo](media/normal-1440.png)

## Give your agent a task

> Reuse the Go button in the starter artboard. Add a Favorites screen with an empty state and a way back. Keep the existing detail flow working.

[Inspect the three operations](../example/add-favorites.json) or follow the [agent walkthrough](agent.md). This example adds two instances of a shared component and verifies both navigation flows. In Studio, the agent can instead search registered components and scope edits to a single property.

## Other ways to use the editor

- **Recover a lost prototype.** Give authorized screenshots and a click path to an agent that can read images. Map repeated controls to components and verify navigation with named flows.
- **Hand a Figma design to an Axure team.** Reconstruct frames and interactions in a v1 project. Use the optional external RP 9 compiler to export and check links. ProtoAgent does not read native .fig files, crawl a URL or round-trip arbitrary design tools.
- **Test a working form.** Try the Chinese-language Studio demo. Search for `曝光参数`, star the result, then open `我的收藏`. Create a library with the existing name `虚拟现实` to test conflict handling. Change the name, submit and reload. The demo stores records locally.

## Run locally

Tested on Windows with Python 3.14 and Node.js 24. Run from the repository root.

```sh
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py studio-init work/library/project.json
python proto.py scenarios work/library/project.json
```

Open the returned `file`. To connect a local agent, adapt [the stdio MCP configuration](../mcp.example.json). Studio currently supports two library templates. The separate v1 artboard engine supports custom page graphs and exports.

To reuse a Studio display component, import a [JSON definition](../example/course-notice.json) with `component-import`, inspect it with `component-list`, then add it to a project with `component-use`. The latter pins the full definition in the project snapshot and verifies the rendered page. [Commands and format](guide.md#导入和复用-studio-组件). This format supports text fields and panel or banner views; custom behavior still requires a trusted runtime extension.

```sh
python proto.py check example/handoff/project.json
python proto.py export example/handoff/project.json --format dev --out work/dev
node test/react.cjs work/dev
```

PDF needs Chinese TrueType fonts. PNG additionally requires Poppler's pdftoppm. The [external RP compiler](https://github.com/LilZeeCN/zee-rp/releases/tag/v0.4.11) has a [restricted license](https://github.com/LilZeeCN/zee-rp/blob/v0.4.11/LICENSE) and is distributed separately.

[Verification data](results.json) · [Report an issue](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose) · [Third-party notices](../ACKNOWLEDGMENTS.md)

This alpha has no project-wide open-source license yet.
