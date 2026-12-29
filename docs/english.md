# ProtoAgent

**Describe the interaction. Let an AI agent build a component-based prototype you can open offline.**

ProtoAgent runs locally. Your AI client supplies the model, interprets the design brief and controls the project through MCP or the CLI. ProtoAgent manages components, renders previews and checks navigation in an offline browser. You can build and deliver a prototype without installing a design application.

[中文](../README.md) · [MCP configuration](../mcp.example.json) · [Agent tools](agent.md) · [Command reference](guide.md)

## Direct HTML or ProtoAgent?

| Task | AI writing a single HTML file | AI using ProtoAgent |
| --- | --- | --- |
| Reuse a component | Extract common markup and styles | Find an existing definition and supply instance arguments |
| Change one or many instances | Review the source diff and rendered pages | Preview affected pages and limit the write to an explicit scope |
| Verify navigation | Check manually or add browser tests | Run declared journeys, check for clipped text and capture each page |
| Restore a previous version | Use source control or backups | Preview and restore a saved project revision |
| Hand off to another agent | Share the HTML and project conventions | Share an editable project, a structured handoff and optional React files |

The [navigation card](../example/nav-card.json) illustrates the difference between a shared edit and an instance edit. Changing the panel fill affects both pages. Changing the home button caption affects only the home page. A write restricted to the home page rejects the shared change.

## Local setup

Use Python 3.14, Node.js 24, Poppler's `pdftoppm` and Chinese TrueType fonts. Where Microsoft YaHei is unavailable, set `PROTO_FONT_REGULAR` and `PROTO_FONT_BOLD` to the appropriate font files.

```powershell
python -m pip install -r requirements-studio.txt
npm ci
python -m playwright install chromium
```

Configure a local stdio MCP server with absolute paths to `proto.py` and your project. Use `describe` to read the schema and `create_project(spec=...)` to supply a v1 design. Use `check` for an existing project. Import declarative components with `component_import` or reuse definitions across projects with `component_use`.

For a v1 specification saved as `spec.json`, run these commands.

```powershell
python proto.py init work/project.json --file spec.json
python proto.py check work/project.json
python proto.py deliver work/project.json
```

## Delivery and exchange

- Share `index.html` with people who want to try the prototype. Keep `ProtoAgent.zip` for continued editing.
- Give the implementation agent `AI-handoff.zip` for components, resolved layers, interactions, assets and screenshots. Rebuild a v1 project with `python proto.py init new/project.json --file AI-handoff.zip`.
- Export PDF, SVG, PNG or React files from the core. Connect real services and submission handlers separately.
- Use `python -m adapters` for optional file exchange. Sketch supports single-artboard import, grouped export and text change proposals. Figma output is a JSON construction recipe. Native `.fig` files are unsupported. RP1 text works locally. Binary RP9 conversion and verification require a separate file compiler.
- Existing Studio v2 projects use their own compatibility runtime. To package source without the adapters, run `python tools/release.py --core-only --zip core.zip`.

See [third-party notices](../ACKNOWLEDGMENTS.md). The repository owner has not specified an open-source license for the project's own code.
