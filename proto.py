"""ProtoAgent CLI / stdio MCP. Tools are scoped to a single local project."""
from pathlib import Path
import json,sys,os,shutil,argparse,tempfile
from engine.model import Graph,Project,Atom,read,update,dump,digest
from engine.vector import svg
from engine.sketch import write_sketch, inspect_sketch, import_board, text_patch
from engine.verify import verify_native
from engine.export import ROOT,pdf,shot,native,rp1

def export(g,folder,fmt,page=None):
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    info=g.summary()
    if fmt=='png':
        target=folder/((page or g.model.start)+'.png')
        shot(g,target,page or g.model.start)
    elif fmt=='svg':target=svg(g,folder,page)
    elif fmt=='sketch':target=write_sketch(g,folder/'prototype.sketch')
    elif fmt=='pdf':
        target=folder/'review.pdf'
        info.update(pdf(g,target))
    elif fmt=='rp1':target=rp1(g,folder)
    elif fmt=='rp':
        target=Path(native(g,folder))
        result=read(folder/'compiler.log')
        counts=result['rpBuilt']['counts']
        if counts['pages']!=info['pages'] or counts['interactions']<info['links'] or counts['problems'] or counts['danglingRefs']:raise ValueError('native verification failed '+str(counts))
        info['native']=counts
        info['verified']=verify_native(g,target)
    elif fmt=='dev':
        target=folder/'screens.json';dump(target,g.dev())
        dump(folder/'manifest.json',g.manifest())
        dump(folder/'components.json',g.raw['components'])
        dump(folder/'tokens.json',g.model.tokens)
        dump(folder/'atom.schema.json',Atom.model_json_schema())
        shutil.copyfile(ROOT/'engine'/'Prototype.tsx',folder/'Prototype.tsx')
        ic=folder/'icons';ic.mkdir(exist_ok=True)
        for asset in {'LICENSE.txt'}|{a.icon+'.png' for layer in g.layers.values() for a in layer.values() if a.icon}:
            shutil.copyfile(ROOT/'icons'/asset,ic/asset)
        dump(folder/'bindings.json',{page:{k:dict(name=a.bind or k,kind=a.kind,event=g.model.events.get(a.event)) for k,a in nodes.items() if a.event or a.kind in ('input','select','check')} for page,nodes in g.layers.items()})
    else:raise ValueError('unknown format')
    if fmt!='dev' and any(a.icon or a.kind=='select' or (fmt=='sketch' and a.checked) for layer in g.layers.values() for a in layer.values()):
        shutil.copyfile(ROOT/'icons'/'LICENSE.txt',folder/'ICON-LICENSE.txt')
    info['file']=str(target);return info

def init(p):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((ROOT/'example/project.json').read_bytes())
    return Graph(read(p)).summary()

def sketch_draft(p,file,board,apply=False):
    if p.exists():raise FileExistsError('choose a new project path')
    graph,issues=import_board(file,board)
    if apply:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf-8') as stream:
            json.dump(graph.raw,stream,ensure_ascii=False,indent=2)
    return dict(**graph.summary(),dry_run=not apply,issues=issues)

def serve(p):
    from mcp.server.fastmcp import FastMCP, Image
    api=FastMCP('ProtoAgent')
    def now():return Graph(read(p))
    @api.tool()
    def sketch_inspect(file:str)->dict[str,object]:
        """List Sketch artboards, dimensions, layer counts, common colors, fonts and repeated group names."""
        return inspect_sketch(file)
    @api.tool()
    def sketch_import(file:str,board:str,dry_run:bool=True)->dict[str,object]:
        """Import one Sketch artboard into a new project. Review omitted layers first."""
        return sketch_draft(p,file,board,not dry_run)
    @api.tool()
    def sketch_text_patch(file:str)->dict[str,object]:
        """Propose text edits from our Sketch export. Review and use patch to commit."""
        return text_patch(now(),file)
    @api.tool()
    def create_project()->dict[str,object]:
        """Initialize an empty workspace with a working two-screen project. Never overwrites."""
        return init(p)
    @api.tool()
    def describe(section:str='manifest',key:str='')->dict[str,object]:
        """Read manifest, page, component, tokens, project schema, atom schema or flow paths."""
        g=now()
        if section=='manifest':return g.manifest()
        if section=='schema':return Project.model_json_schema()
        if section=='atom':return Atom.model_json_schema()
        if section in ('tokens','flows','events'):return g.raw.get(section,{})
        return g.raw[{'page':'pages','component':'components'}[section]][key]
    @api.tool()
    def check()->dict[str,object]:
        """Validate references, component expansion, bounds, reachability and named journeys."""
        return now().summary()
    @api.tool()
    def patch(operations:list[dict],expected:str,allowed_pages:list[str]|None=None,dry_run:bool=True)->dict[str,object]:
        """Compare-and-swap RFC6902 add/replace/remove/test. Review affected pages before committing."""
        return update(p,operations,expected,allowed_pages,dry_run)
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
        return update(p,[{'op':'replace','path':'','value':raw}],expected,dry=dry_run)
    @api.tool()
    def preview(page:str)->Image:
        """Return the selected screen as a PNG for visual review."""
        g=now()
        if page not in g.layers:raise ValueError('unknown page')
        with tempfile.TemporaryDirectory() as dr:
            file=Path(dr)/'frame.png';shot(g,file,page)
            return Image(data=file.read_bytes(),format='png')
    @api.tool()
    def publish(format:str)->dict[str,object]:
        """Build sketch, rp, rp1, pdf, svg or dev under a revision-specific directory. No external publish."""
        g=now()
        if format not in ['dev','pdf','svg','rp','rp1','sketch']:raise ValueError('invalid format')
        return export(g,p.parent/'build'/g.rev/format,format)
    api.run(transport='stdio')

if __name__=='__main__':
    ag=argparse.ArgumentParser()
    ag.add_argument('cmd',choices='init check inspect schema patch diff export verify mcp studio-init catalog scenarios history restore component-import component-list component-use sketch-inspect sketch-import sketch-text-patch'.split())
    ag.add_argument('project',type=Path)
    ag.add_argument('--format',choices=['dev','pdf','png','svg','rp','rp1','sketch'],default='dev')
    ag.add_argument('--board')
    ag.add_argument('--file',type=Path);ag.add_argument('--out',type=Path)
    ag.add_argument('--page');ag.add_argument('--expected');ag.add_argument('--allow',nargs='*');ag.add_argument('--apply',action='store_true')
    ag.add_argument('--template',choices=['library','compact'],default='library')
    ag.add_argument('--node')
    ag.add_argument('--query',default='')
    ag.add_argument('--nodes',nargs='+')
    ag.add_argument('--fields',nargs='+')
    ag.add_argument('--revision')
    ag.add_argument('--kind');ag.add_argument('--version')
    a=ag.parse_args();p=a.project.resolve()
    try:
        if a.cmd=='sketch-inspect':
            print(json.dumps(inspect_sketch(p),ensure_ascii=False))
            sys.exit()
        if a.cmd=='sketch-import':
            print(json.dumps(sketch_draft(p,a.file,a.board,a.apply),ensure_ascii=False))
            sys.exit()
        if a.cmd=='studio-init' or (a.cmd!='init' and p.exists() and read(p).get('version')==2):
            from engine.studio_api import run_cli
            result=run_cli(a,p)
            if result is not None:print(json.dumps(result,ensure_ascii=False))
            sys.exit()
        if a.cmd in ('catalog','scenarios','history','restore','component-import','component-list','component-use') or a.node or a.nodes or a.fields:
            raise ValueError('this command or scope needs a v2 project')
        if a.cmd=='mcp':serve(p);sys.exit()
        if a.cmd=='init':r=init(p)
        elif a.cmd=='schema':r={'project':Project.model_json_schema(),'atom':Atom.model_json_schema()}
        elif a.cmd=='patch':r=update(p,read(a.file),a.expected,a.allow,not a.apply)
        else:
            g=Graph(read(p))
            if a.cmd=='inspect':r=g.manifest() if not a.page else g.raw['pages'][a.page]
            elif a.cmd=='sketch-text-patch':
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
