# ProtoAgent · A component-based interactive prototyping tool for AI agents

[中文](../README.md) · [Live demo](https://zbcs-studiocr-cn.github.io/ProtoAgent/) · [Offline demo](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-v2-demo.zip) · [Axure, PDF, SVG and React sample](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/releases/download/v2.0.0-alpha.1/ProtoAgent-handoff.zip)

ProtoAgent is a local prototyping editor for AI agents. The v1 artboard engine supports reusable components, multi-page flows and scoped edits. Studio v2 provides two interactive knowledge-base templates and a shared local library of JSON display components.

## Field Notes

The [editable sample](../example/listening/project.json) presents two listening sessions with seat selection and simulated tickets. Nine shared components cover 17 screens and ten journeys. The desktop and portrait layouts share text and navigation. Both layouts passed 54 offline browser clicks. The tickets are demonstration content and do not create bookings.

| Desktop | Portrait |
| --- | --- |
| ![Listening sessions on the desktop layout](media/listening-desktop.png) | ![Listening sessions on the portrait layout](media/listening-mobile.png) |

For a verified handoff, run `python proto.py deliver example/tide/project.json --formats sketch pdf svg dev` after setup. The offline browser follows named journeys and visits all artboards. Projects with a portrait layout are checked in both orientations. Open `index.html` to try the result. The separate ZIP includes the editable project and selected exports without earlier revisions.

## Tide Cinema

The [sample project](../example/tide/project.json) covers three screenings across seven artboards. A shared poster changes with the time of day. Designers can edit grouped Sketch layers, reviewers can follow links in a PDF and developers can use the React package. [Sketch handoff](sketch.md) also supports single-artboard import and proposals for single-line text edits when layer IDs and revision metadata survive the round trip.

![Tide Cinema screening schedule](media/tide.png)

After setup, run `python proto.py export example/tide/project.json --format review --out work/tide-review`. The resulting `index.html` works offline. Reviewers can navigate the prototype, suggest text changes, see where a shared label appears and download their feedback before closing the page. The agent can call `review_patch` to check the source revision and inspect affected nodes, pages and flows. Applying accepted changes requires a separate scoped patch. Page notes remain comments.

## Why use a component project

Asking an AI to write one HTML page is a fast way to show an idea. ProtoAgent gives an agent a structured project when the prototype will be revised, tested and handed to someone else.

| Task | One generated HTML page | ProtoAgent |
| --- | --- | --- |
| Reuse | Find and edit repeated markup | Reference a registered component with instance properties |
| Small change | Locate code and check side effects | Scope a patch to a page, node and field before applying it |
| Interaction | Add and maintain tests separately | Check named navigation flows and run Studio browser scenarios |
| Handoff | Relearn the page code and conventions | Read stable IDs, component contracts, revisions and restore history |
| Delivery | Build other formats separately | Export a v1 artboard project to Sketch, PDF, SVG, React and optional Axure RP 9 |

This compares the workflow of generating a single HTML page. A well-engineered web project can also use components and tests. ProtoAgent packages these editing and review operations as tools an AI agent can call. Direct HTML remains useful for a quick one-page demonstration. Studio can import JSON display components, while new business actions still require runtime registration. The two ProtoAgent project models do not yet convert automatically.

![The teaching library demo](media/normal-1440.png)

## Reusing components

Artboards support local component reuse across projects. Use `catalog_search` to inspect a source project's component parameters and revision, then preview `component_use` with a target page, a new node ID and instance arguments. The destination keeps its own copy of the selected definition, nested components and referenced color tokens. Conflicting definitions stop the transfer. Searchable Lucide icons are rasterized on demand.

The [Favorites example](../example/add-favorites.json) adds a screen and two instances of the Go button. Both the new route and the existing detail flow remain available. The [agent walkthrough](agent.md) covers scope checks, previews and rollback.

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
