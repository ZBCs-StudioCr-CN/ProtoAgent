import argparse
import json
from pathlib import Path
import sys

from .axure import inspect_native, verify_native
from .exchange import convert, load, FORMATS
from .sketch import inspect_sketch, text_patch


def sketch_draft(p,file,board,apply=False):
    from .sketch import import_board
    from proto import init
    if p.exists():raise FileExistsError('choose a new project path')
    graph,issues=import_board(file,board)
    result=init(p,graph.raw) if apply else graph.summary()
    return dict(**result,dry_run=not apply,issues=issues)

def serve(p):
    from mcp.server.fastmcp import FastMCP
    api = FastMCP('ProtoAgent Exchange')

    @api.tool()
    def rp_inspect(file:str)->dict[str,object]:
        """Read an Axure RP file via the configured local reader without modifying the project."""
        return inspect_native(file)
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
        return text_patch(load(p)[0],file)

    @api.tool()
    def export_format(format:str, out:str, layout:str='main')->dict[str,object]:
        """Convert the current v1 project or handoff into a new directory. Figma is a JSON recipe."""
        return convert(p, format, out, layout)

    @api.tool()
    def rp_verify(file:str, layout:str='main')->dict[str,object]:
        """Read back RP9 and compare navigation against the chosen layout."""
        return verify_native(load(p,layout)[0],file)

    api.run()


def main():
    parser = argparse.ArgumentParser(description='Offline file exchange for ProtoAgent v1')
    commands = parser.add_subparsers(dest='cmd', required=True)
    for name in ('mcp','export','sketch-inspect','sketch-import','sketch-text-patch','rp-inspect','verify'):
        cmd = commands.add_parser(name)
        cmd.add_argument('path',type=Path)
        if name in ('sketch-import','sketch-text-patch','verify'):
            cmd.add_argument('--file',type=Path,required=True)
        if name in ('export','verify'):
            cmd.add_argument('--layout',choices=('main','portrait'),default='main')
        if name=='export':
            cmd.add_argument('--format',choices=FORMATS,required=True)
            cmd.add_argument('--out',type=Path,required=True)
        if name=='sketch-import':
            cmd.add_argument('--board',required=True)
            cmd.add_argument('--apply',action='store_true')
        if name=='sketch-text-patch':
            cmd.add_argument('--out',type=Path)
    a = parser.parse_args()
    p = a.path.resolve()
    if a.cmd=='mcp':
        return serve(p)
    if a.cmd=='export':
        result = convert(p,a.format,a.out,a.layout)
    elif a.cmd=='sketch-inspect':
        result = inspect_sketch(p)
    elif a.cmd=='sketch-import':
        result = sketch_draft(p,a.file,a.board,a.apply)
    elif a.cmd=='rp-inspect':
        result = inspect_native(p)
    elif a.cmd=='verify':
        result = verify_native(load(p,a.layout)[0],a.file)
    else:
        result = text_patch(load(p)[0],a.file)
        if a.out:
            with a.out.open('x',encoding='utf-8') as stream:
                json.dump(result['operations'],stream,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error':str(error)},ensure_ascii=False),file=sys.stderr)
        sys.exit(1)
