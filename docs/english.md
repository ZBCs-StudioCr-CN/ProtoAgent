# ProtoAgent · An editor for AI agents to build prototypes from components

An AI agent uses ProtoAgent to assemble screens, edit individual components and verify interactions. Reviewers open an offline prototype. The next agent can continue from the same local project, with stable component and node IDs.

[中文](../README.md) · [Agent integration](agent.md) · [Command reference](guide.md) · [Verification](verification.md)

## How a scoped edit works

A navigation card appears on two screens. The team wants a lighter background on both screens and a new button label on the home screen only.

| Requested change | Where the agent edits | Previewed impact |
| --- | --- | --- |
| Change the shared background | The panel in the `NavCard` definition | Home and details |
| Change one button label | The `caption` argument on the home instance | Home only |

ProtoAgent checks the source revision and the allowed pages before writing. An edit that affects a page outside that scope fails. The [component definition](../example/nav-card.json) and [recorded checks](verification.md#新建组件和修改实例) show how to reproduce both previews.

## Why use a component project

Generating a single HTML file works well for a quick demonstration. A component project also records how repeated elements, changes and user journeys relate to each other.

| Task | One generated HTML page | ProtoAgent |
| --- | --- | --- |
| Reuse | Find and edit repeated markup | Search for a component and supply instance arguments |
| Small change | Inspect the code diff and check side effects | Preview affected pages and limit the scope of the edit |
| Interaction | Write and maintain separate tests | Follow named journeys or run registered Studio scenarios |
| Feedback | Locate the code behind a screenshot | Resolve text suggestions against a node and revision |
| Handoff | Share the page source and conventions | Deliver an editable project with optional design and development files |

## Run locally

Tested on Windows with Python 3.14, Node.js 24 and Chromium. Run from the repository root.

```sh
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
python proto.py init work/prototype/project.json
python proto.py deliver work/prototype/project.json
```

`init` creates a project with two screens. `deliver` verifies its navigation in an offline browser. Open the returned `file` to try it. The `bundle` contains the editable version. An external AI client can use the CLI or the [stdio MCP configuration](../mcp.example.json).

## Editing and delivery

- **Artboards v1** support custom components, page navigation and optional portrait geometry. Reusing a component across projects copies its nested components and referenced colors. Conflicting definitions stop the transfer. [Component reuse](agent.md#定位节点与复用素材)
- **Studio v2** provides two knowledge base templates for testing forms, local state and retries. It also accepts reusable JSON display components. New business actions require runtime registration. [Studio components](guide.md#导入和复用-studio-组件)
- **Offline review** links proposed text changes to the source version and affected nodes. The agent can inspect the impact before applying a patch. [Review workflow](guide.md#离线评审与反馈回读)
- **Design handoff** supports Sketch, PDF, SVG, PNG and React exports from artboards. Sketch import covers individual artboards. Text feedback requires preserved layer IDs and revision metadata. [Sketch support](sketch.md)

The two project models do not convert automatically. Website and Figma handoffs require an agent to model the authorized source material first. Native `.fig` conversion is unavailable. The optional [Axure RP 9 compiler](https://github.com/LilZeeCN/zee-rp/releases/tag/v0.4.11) has a [separate license](https://github.com/LilZeeCN/zee-rp/blob/v0.4.11/LICENSE). PDF output requires Chinese TrueType fonts. PNG export also requires Poppler's `pdftoppm`.

## Project resources

[Example projects and demos](workflows.md#示例工程) · [Verification data](results.json) · [Report an issue](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new/choose) · [Third party notices](../ACKNOWLEDGMENTS.md)

This alpha has no project-wide open-source license yet.
