"""One-way dependency on the core model. Conversion never writes back to the source."""
from pathlib import Path
import shutil
import tempfile

from engine.handoff import read_spec
from engine.materials import prepare_icons
from engine.model import Graph, ICONS

FORMATS = ('sketch','rp1','rp','figma')


def load(source, layout='main'):
    graph = Graph(read_spec(source))
    if layout=='portrait' and graph.portrait:
        return graph.portrait, graph.rev
    if layout=='main':
        return graph, graph.rev
    raise ValueError('layout unavailable')


def convert(source, fmt, out, layout='main'):
    if fmt not in FORMATS:
        raise ValueError('unknown adapter')
    graph, revision = load(source,layout)
    target = Path(out).resolve()
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    info = dict(sourceRevision=revision, layout=layout, format=fmt, **graph.summary())
    icons = graph.assets('dev')
    if fmt=='sketch':
        for page in graph.layers.values():
            for a in page.values():
                if a.kind=='check' and a.checked:
                    icons.add('check')
                elif a.kind=='select':
                    icons.add('chevron-down')
    prepare_icons(icons)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)/'result'
        stage.mkdir()
        if fmt=='sketch':
            from .sketch import write_sketch
            file = write_sketch(graph,stage/'prototype.sketch',source_revision=revision)
        elif fmt=='figma':
            from .figma import write_recipe
            file = write_recipe(graph,stage,revision)
        elif fmt=='rp1':
            from .axure import rp1
            file = rp1(graph,stage)
        else:
            from .axure import native
            converted, info['verified'] = native(graph,Path(tmp))
            file = stage/converted.name
            shutil.copyfile(converted,file)
        if icons:
            shutil.copyfile(ICONS/'LICENSE.txt',stage/'ICON-LICENSE.txt')
        if target.exists():
            raise FileExistsError(target)
        stage.rename(target)
    return dict(**info,file=str(target/file.name))
