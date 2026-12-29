"""Portable, data-only exchange. Never execute or extract archive contents."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, is_zipfile

from .materials import prepare_icons
from .model import Graph, ICONS, digest, read, serialize

FORMAT = 'ProtoAgent.handoff/1'
MAX_TOTAL = 512 * 1024 * 1024
MAX_JSON = 64 * 1024 * 1024


def _color(value):
    return {'$type': 'color', '$value': {
        'colorSpace': 'srgb', 'hex': value,
        'components': [int(value[i:i+2], 16)/255 for i in (1, 3, 5)]}}


def _artboards(stage, graph, put):
    assets = graph.assets('dev')
    prepare_icons(assets)
    for name in sorted(assets):
        put(f'icons/{name}.png', (ICONS/(name+'.png')).read_bytes())
    if assets:
        put('icons/LICENSE.txt', (ICONS/'LICENSE.txt').read_bytes())
    put('tokens.json', {k:_color(v) for k,v in graph.model.tokens.items()})
    layouts = {}
    for key, view, folder in [('main',graph,'cover'), ('portrait',graph.portrait,'portrait')]:
        if view is None:
            continue
        images = {p.stem.partition('-')[2]:p for p in (stage/'screenshots'/folder).glob('*.png')}
        if set(images) != set(view.order):
            raise ValueError(f'incomplete screenshots for {key}')
        pages = {}
        for pid, layers in view.dev()['pages'].items():
            for node in layers:
                if node['kind'] in ('input','check','select'):
                    node.setdefault('bind',node['id'])
                if node['kind']=='icon':
                    node['asset'] = 'icons/'+node['icon']+'.png'
            base = f'layouts/{key}/{pid}'
            put(base+'.json', layers)
            put(base+'.png', images[pid].read_bytes())
            pages[pid] = dict(title=view.model.pages[pid].title, layers=base+'.json', screenshot=base+'.png')
        layouts[key] = dict(width=view.model.width, height=view.model.height, pages=pages)
    return dict(kind='artboard', name=graph.model.name, start=graph.model.start,
                coordinates=dict(unit='css-px', origin='top-left', zOrder='back-to-front'),
                defaults=dict(fontFamily='Microsoft YaHei, sans-serif', lineHeight=1.25, background='#ffffff'),
                components='project.json#/components' if 'components' in graph.raw else None,
                tokens='tokens.json', events=graph.model.events, flows=graph.model.flows, layouts=layouts)


def _studio(stage, revision, put):
    from .studio import FILES, load_snapshot
    raw = load_snapshot(stage/'project.json', revision)
    files = {}
    for key, value in raw.items():
        files[key] = f'.snapshots/{revision}/{FILES[key]}'
        put(files[key], value)
    images = []
    for image in sorted((stage/'screenshots').glob('*.png')):
        images.append('screenshots/'+image.name)
        put(images[-1], image.read_bytes())
    if not images:
        raise ValueError('missing state captures')
    return dict(kind='studio', snapshot=files, screenshots=images)


def write_handoff(stage, revision):
    project = read(stage/'project.json')
    checksums = {}
    with ZipFile(stage/'AI-handoff.zip', 'x', compression=ZIP_DEFLATED) as out:
        def put(name, data):
            if not isinstance(data, bytes):
                data = serialize(data).encode('utf-8')
            checksums[name] = hashlib.sha256(data).hexdigest()
            out.writestr(name, data)
        put('project.json', project)
        if project['version']==2:
            manifest = _studio(stage, revision, put)
        else:
            graph = Graph(project)
            if graph.rev != revision:
                raise ValueError('handoff revision mismatch')
            manifest = _artboards(stage, graph, put)
        manifest.update(format=FORMAT, revision=revision, source='project.json', sha256=checksums)
        out.writestr('handoff.json', serialize(manifest))


def read_spec(path):
    """Read a JSON graph or a verified v1 handoff. Derived files never override the source."""
    path = Path(path)
    if not is_zipfile(path):
        raw = read(path)
    else:
        with ZipFile(path) as archive:
            names = archive.namelist()
            if (len(names)!=len(set(names)) or len(names)>20000
                    or not {'handoff.json','project.json'} <= set(names)
                    or sum(f.file_size for f in archive.infolist()) > MAX_TOTAL
                    or any(archive.getinfo(n).file_size > MAX_JSON for n in ('handoff.json','project.json'))):
                raise ValueError('invalid or excessive handoff')
            meta = json.loads(archive.read('handoff.json'))
            if (meta.get('format')!=FORMAT or meta.get('source')!='project.json'
                    or set(meta['sha256'])!=set(names)-{'handoff.json'}):
                raise ValueError('invalid handoff manifest')
            for name, expected in meta['sha256'].items():
                checksum = hashlib.sha256()
                with archive.open(name) as src:
                    for chunk in iter(lambda: src.read(1024*1024), b''):
                        checksum.update(chunk)
                if checksum.hexdigest()!=expected:
                    raise ValueError('handoff checksum mismatch: '+name)
            raw = json.loads(archive.read('project.json'))
            if raw.get('version')==1 and (meta.get('kind')!='artboard' or digest(raw)!=meta['revision']):
                raise ValueError('handoff revision mismatch')
    if raw.get('version')!=1:
        raise ValueError('requires a v1 artboard. For Studio use the editable project and its snapshots.')
    return raw
