"""Studio entry points, bound to one local workspace."""
from pathlib import Path
from .studio import Workspace, evaluate, initialize, read, import_component, list_components, renderer_lock


class _Screenshots:
    """Keep one successful set of immutable screenshots per stdio session."""
    def __init__(self):
        self.latest = None

    def render(self, current, *, refresh=False):
        # Workspace has just reread every snapshot file and verified the revision.
        # Compare the full payload as well as renderer sources before reusing images.
        key = (current.rev, current.raw, renderer_lock())
        cached = self.latest
        if not refresh and cached and cached[0] == key:
            return cached[1], cached[2]
        images = {}
        result = evaluate(current.path, current.raw, images=images)
        self.latest = (key, result, images)
        return result, images


def run_cli(args, path):
    if args.cmd == 'studio-init':
        return initialize(path, args.template, capture=True)
    if args.cmd == 'mcp':
        return serve(path)
    if args.cmd == 'component-import':
        Workspace(path)
        return import_component(args.file)
    if args.cmd == 'component-list':
        Workspace(path)
        return list_components(args.query)
    current = Workspace(path)
    if args.cmd == 'component-use':
        return current.use_component(args.kind, args.version, args.node, read(args.file),
                                     args.expected, not args.apply)
    if args.cmd == 'check':
        return current.summary()
    if args.cmd == 'inspect':
        if args.node:
            return current.resolve(args.node)
        return current.describe('page',args.page) if args.page else current.describe()
    if args.cmd == 'catalog':
        return current.search(args.query)
    if args.cmd == 'history':
        return current.history()
    if args.cmd == 'restore':
        return current.restore(args.revision, args.expected, not args.apply)
    if args.cmd == 'patch':
        return current.patch(read(args.file), args.expected, args.allow, args.nodes, args.fields, not args.apply)
    if args.cmd == 'scenarios':
        return evaluate(path, current.raw)
    raise ValueError("Studio supports scenarios for interactive delivery. Use a v1 project for fixed artboards.")


def serve(path):
    from mcp.server.fastmcp import FastMCP, Image
    api = FastMCP('ProtoAgent Studio')
    screenshots = _Screenshots()

    @api.tool()
    def check() -> dict[str,object]:
        """Check the project snapshot, registry and references."""
        return Workspace(path).summary()

    @api.tool()
    def describe(section:str='manifest', key:str='') -> dict[str,object]:
        """Read manifest, page, node, requirements, actions, theme or fixtures."""
        return Workspace(path).describe(section,key)

    @api.tool()
    def catalog_search(query:str='') -> dict[str,object]:
        """Find registered components by name, purpose, field or action."""
        return Workspace(path).search(query)

    @api.tool()
    def component_import(file:str) -> dict[str,object]:
        """Import a declarative JSON component into the local shared library."""
        Workspace(path)
        return import_component(Path(file))

    @api.tool()
    def component_list(query:str='') -> dict[str,object]:
        """List reusable local component versions available across projects."""
        Workspace(path)
        return list_components(query)

    @api.tool()
    def component_use(kind:str, version:str, node:str, props:dict[str,str], expected:str,
                      dry_run:bool=True) -> dict[str,object]:
        """Pin a shared component and add a page node, then validate and preview it."""
        return Workspace(path).use_component(kind, version, node, props, expected, dry_run)

    @api.tool()
    def resolve(node:str) -> dict[str,object]:
        """Return a node and its component contract and references."""
        return Workspace(path).resolve(node)

    @api.tool()
    def patch(operations:list[dict], expected:str, allowed_pages:list[str], allowed_nodes:list[str],
              allowed_fields:list[str], dry_run:bool=True) -> dict[str,object]:
        """Preview scoped test/replace edits. Applying verifies the candidate in Chromium first."""
        return Workspace(path).patch(operations, expected, allowed_pages, allowed_nodes, allowed_fields, dry_run)

    @api.tool()
    def history() -> dict[str,object]:
        """List earlier revisions."""
        return Workspace(path).history()

    @api.tool()
    def restore(revision:str, expected:str, dry_run:bool=True) -> dict[str,object]:
        """Preview or verify and restore a snapshot."""
        return Workspace(path).restore(revision,expected,dry_run)

    @api.tool()
    def run_scenarios() -> dict[str,object]:
        """Exercise offline acceptance journeys and render the three interaction states."""
        return screenshots.render(Workspace(path), refresh=True)[0]

    @api.tool()
    def preview(page:str, state:str='normal', width:int=1440) -> Image:
        """Render normal, empty or duplicate at 1440, 1280 or 768 CSS pixels."""
        current = Workspace(path)
        if page != current.page or state not in ('normal','empty','duplicate') or width not in (1440,1280,768):
            raise ValueError('unknown preview')
        images = screenshots.render(current)[1]
        return Image(data=images[f'{state}-{width}.png'],format='png')

    @api.tool()
    async def deliver(changes:list[dict]|None=None, expected:str|None=None,
                      allowed_pages:list[str]|None=None, allowed_nodes:list[str]|None=None,
                      allowed_fields:list[str]|None=None) -> dict[str,object]:
        """Deliver a verified standalone prototype, editable ZIP and AI handoff. Scoped edits run on a copy."""
        import asyncio
        from .delivery import deliver as build_delivery
        return await asyncio.to_thread(build_delivery, path, changes=changes, expected=expected,
                                       allowed_pages=allowed_pages, allowed_nodes=allowed_nodes,
                                       allowed_fields=allowed_fields)

    @api.tool()
    def publish(format:str='web') -> dict[str,object]:
        """Validate and deliver a local offline web package. No external publish."""
        if format!='web':
            raise ValueError('Studio currently supports web')
        return screenshots.render(Workspace(path), refresh=True)[0]

    api.run(transport='stdio')
