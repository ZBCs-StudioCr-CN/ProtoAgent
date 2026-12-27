"""ProtoAgent CLI / stdio MCP. Tools are scoped to a single local project."""
from pathlib import Path
import json,sys,argparse
from engine.model import ROOT,Graph,Project,Atom,read,update,digest
from engine.verify import verify_native
from engine.session import ArtboardSession
from engine.materials import catalog,place
from engine.delivery import export, deliver as build_delivery, FORMATS

def init(p):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((ROOT/'example/project.json').read_bytes())
    return Graph(read(p)).summary()

def sketch_draft(p,file,board,apply=False):
    from engine.sketch import import_board
    if p.exists():raise FileExistsError('choose a new project path')
    graph,issues=import_board(file,board)
    if apply:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf-8') as stream:
            json.dump(graph.raw,stream,ensure_ascii=False,indent=2)
    return dict(**graph.summary(),dry_run=not apply,issues=issues)

def serve(p):
    from mcp.server.fastmcp import FastMCP, Image
    from engine import export as renderer
    api=FastMCP('ProtoAgent')
    now=ArtboardSession(p)
    @api.tool()
    def sketch_inspect(file:str)->dict[str,object]:
        """List Sketch artboards, dimensions, layer counts, common colors, fonts and repeated group names."""
        from engine.sketch import inspect_sketch
        return inspect_sketch(file)
    @api.tool()
    def sketch_import(file:str,board:str,dry_run:bool=True)->dict[str,object]:
        """Import one Sketch artboard into a new project. Review omitted layers first."""
        return sketch_draft(p,file,board,not dry_run)
    @api.tool()
    def sketch_text_patch(file:str)->dict[str,object]:
        """Propose text edits from our Sketch export. Review and use patch to commit."""
        from engine.sketch import text_patch
        return text_patch(now(),file)
    @api.tool()
    def create_project()->dict[str,object]:
        """Initialize an empty workspace with a working two-screen project. Never overwrites."""
        return init(p)
    @api.tool()
    def describe(section:str='manifest',key:str='',page:str='',limit:int=12,offset:int=0)->dict[str,object]:
        """Use search with key=text or id, node with page and key=id. Also manifest, page, component, tokens, schema, atom, events, flows."""
        g=now()
        if section=='node':return g.resolve(page,key)
        if section=='search':return g.find(key,page,limit,offset)
        if section=='manifest':return g.manifest()
        if section=='schema':return Project.model_json_schema()
        if section=='atom':return Atom.model_json_schema()
        if section in ('tokens','flows','events'):return g.raw.get(section,{})
        return g.raw[{'page':'pages','component':'components'}[section]][key]
    @api.tool()
    def catalog_search(query:str='',kind:str='component',limit:int=12,offset:int=0,source:str='')->dict[str,object]:
        """Find components in the current or specified local artboard project, or icons (kind=icon)."""
        return catalog(Graph(read(source)) if source else now(),query,kind,limit,offset)
    @api.tool()
    def component_use(source:str,revision:str,page:str,node:str,instance:dict,expected:str,dry_run:bool=True)->dict[str,object]:
        """Place {use,x,y,args} from another local artboard project. Pin its source revision and the expected target revision."""
        return place(p,source,revision,page,node,instance,expected,dry_run,session=now)
    @api.tool()
    def check()->dict[str,object]:
        """Validate references, component expansion, bounds, reachability and named journeys."""
        return now().summary()
    @api.tool()
    def patch(operations:list[dict],expected:str,allowed_pages:list[str]|None=None,dry_run:bool=True)->dict[str,object]:
        """Compare-and-swap RFC6902 add/replace/remove/test. Review affected pages before committing."""
        return update(p,operations,expected,allowed_pages,dry_run,session=now)
    @api.tool()
    def history()->dict[str,object]:
        """List restorable snapshots, newest first."""
        return dict(current=now().rev, archived=[f.stem for f in sorted((p.parent/'.history').glob('*.json'),key=lambda f:f.stat().st_mtime, reverse=True)])
    @api.tool()
    def restore(revision:str,expected:str,dry_run:bool=True)->dict[str,object]:
        """Compare or restore an archived revision, preserving current work."""
        import re
        if not re.fullmatch('[a-f0-9]{16}',revision):raise ValueError('bad revision')
        raw=read(p.parent/'.history'/(revision+'.json'))
        if digest(raw)!=revision:raise ValueError('invalid snapshot')
        return update(p,[{'op':'replace','path':'','value':raw}],expected,dry=dry_run,session=now)
    @api.tool()
    def preview(page:str)->Image:
        """Return the selected screen as a PNG for visual review."""
        return Image(data=now.preview(page,renderer),format='png')
    @api.tool()
    def review_patch(feedback:dict)->dict[str,object]:
        """Validate exported review feedback and propose scoped text edits. Never writes the project."""
        from engine.review import proposal
        return proposal(now(),feedback,session=now)
    @api.tool()
    async def deliver(changes:list[dict]|dict|None=None, expected:str|None=None,
                      allowed_pages:list[str]|None=None, formats:list[str]|None=None)->dict[str,object]:
        """Verify and deliver a standalone prototype and editable ZIP. Optional scoped patch or review feedback runs on a copy only. Optional pdf, sketch, svg, dev."""
        import asyncio
        return await asyncio.to_thread(build_delivery,p,changes=changes,expected=expected,
                                       allowed_pages=allowed_pages,formats=formats)
    @api.tool()
    def publish(format:str)->dict[str,object]:
        """Build present (viewer), review (offline feedback), sketch, rp, rp1, pdf, svg or dev locally."""
        g=now()
        if format not in ['dev','pdf','svg','rp','rp1','sketch','review','present']:raise ValueError('invalid format')
        return export(g,p.parent/'build'/g.rev/format,format)
    api.run(transport='stdio')

if __name__=='__main__':
    ag=argparse.ArgumentParser()
    ag.add_argument('cmd',choices='init check inspect schema patch diff export deliver verify mcp studio-init catalog scenarios history restore component-import component-list component-use sketch-inspect sketch-import sketch-text-patch review-patch'.split())
    ag.add_argument('project',type=Path)
    ag.add_argument('--format',choices=['dev','pdf','png','svg','rp','rp1','sketch','review','present'])
    ag.add_argument('--formats',choices=FORMATS,nargs='+')
    ag.add_argument('--board')
    ag.add_argument('--file',type=Path);ag.add_argument('--out',type=Path)
    ag.add_argument('--page');ag.add_argument('--expected');ag.add_argument('--allow',nargs='*');ag.add_argument('--apply',action='store_true')
    ag.add_argument('--template',choices=['library','compact'],default='library')
    ag.add_argument('--node')
    ag.add_argument('--query',default='')
    ag.add_argument('--source',type=Path)
    ag.add_argument('--limit',type=int,default=12)
    ag.add_argument('--offset',type=int,default=0)
    ag.add_argument('--nodes',nargs='+')
    ag.add_argument('--fields',nargs='+')
    ag.add_argument('--revision')
    ag.add_argument('--kind');ag.add_argument('--version')
    a=ag.parse_args();p=a.project.resolve()
    if a.cmd=='export' and not a.format:a.format='dev'
    if a.formats and a.cmd!='deliver':ag.error('--formats requires deliver')
    try:
        if a.cmd=='sketch-inspect':
            from engine.sketch import inspect_sketch
            print(json.dumps(inspect_sketch(p),ensure_ascii=False))
            sys.exit()
        if a.cmd=='sketch-import':
            print(json.dumps(sketch_draft(p,a.file,a.board,a.apply),ensure_ascii=False))
            sys.exit()
        if a.cmd=='deliver':
            if a.apply or a.format or a.page or a.node:
                raise ValueError('deliver always builds a new complete project, use --formats for extra files')
            result=build_delivery(p,a.out,changes=read(a.file) if a.file else None,expected=a.expected,
                                  allowed_pages=a.allow,allowed_nodes=a.nodes,allowed_fields=a.fields,formats=a.formats)
            print(json.dumps(result,ensure_ascii=False))
            sys.exit()
        raw=read(p) if a.cmd not in ('init','studio-init') and p.exists() else None
        if a.cmd=='studio-init' or (raw is not None and raw.get('version')==2):
            from engine.studio_api import run_cli
            result=run_cli(a,p)
            if result is not None:print(json.dumps(result,ensure_ascii=False))
            sys.exit()
        if a.cmd in ('scenarios','history','restore','component-import','component-list') or a.nodes or a.fields:
            raise ValueError('this command or scope needs a v2 project')
        if a.node and a.cmd not in ('inspect','component-use'):
            raise ValueError('unexpected node scope')
        if a.cmd=='mcp':serve(p);sys.exit()
        if a.cmd=='init':r=init(p)
        elif a.cmd=='schema':r={'project':Project.model_json_schema(),'atom':Atom.model_json_schema()}
        elif a.cmd=='patch':r=update(p,read(a.file),a.expected,a.allow,not a.apply)
        elif a.cmd=='component-use':
            if not all((a.source,a.revision,a.file,a.page,a.node,a.expected)):
                raise ValueError('artboard component-use requires --source --revision --file --page --node --expected')
            r=place(p,a.source,a.revision,a.page,a.node,read(a.file),a.expected,not a.apply)
        else:
            g=Graph(raw) if raw is not None else Graph(read(p))
            if a.cmd=='catalog':r=catalog(g,a.query,a.kind or 'component',a.limit,a.offset)
            elif a.cmd=='inspect':
                if a.node:r=g.resolve(a.page,a.node)
                elif a.query:r=g.find(a.query,a.page,a.limit,a.offset)
                else:r=g.raw['pages'][a.page] if a.page else g.manifest()
            elif a.cmd in ('sketch-text-patch','review-patch'):
                if a.apply:raise ValueError('preview only, use patch to apply reviewed operations')
                if a.cmd=='review-patch':
                    from engine.review import proposal
                    r=proposal(g,read(a.file))
                else:
                    from engine.sketch import text_patch
                    r=text_patch(g,a.file)
                if a.out:
                    with a.out.open('x',encoding='utf-8') as stream:
                        json.dump(r['operations'],stream,ensure_ascii=False,indent=2)
            elif a.cmd=='check':r=g.summary()
            elif a.cmd=='diff':r=g.diff(Graph(read(a.file)))
            elif a.cmd=='verify':r=verify_native(g,a.file)
            elif a.cmd=='export':r=export(g,a.out or p.parent/'build'/g.rev/a.format,a.format,a.page)
        print(json.dumps(r,ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr);sys.exit(1)
