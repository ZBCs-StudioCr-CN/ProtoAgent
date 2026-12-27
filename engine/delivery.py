"""Build local artifacts from one validated snapshot. Never edit the source project."""
import shutil
import tempfile
import uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .materials import prepare_icons
from .model import ROOT, Atom, Graph, digest, dump, exclusive, read
from .verify import verify_native

FORMATS = ('pdf', 'sketch', 'svg', 'dev')


def export(g,folder,fmt,page=None,*,source_revision=None):
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    info=g.summary()
    names=g.assets(fmt,page)
    prepare_icons(names)
    if fmt=='png':
        from .export import shot
        target=folder/((page or g.model.start)+'.png')
        shot(g,target,page or g.model.start)
    elif fmt=='svg':
        from .vector import svg
        target=svg(g,folder,page)
    elif fmt=='sketch':
        from .sketch import write_sketch
        target=write_sketch(g,folder/'prototype.sketch',source_revision=source_revision)
    elif fmt in ('review','present'):
        from .review import build_review
        target=build_review(g,folder/'index.html',present=fmt=='present')
    elif fmt=='pdf':
        from .export import pdf
        target=folder/'review.pdf'
        info.update(pdf(g,target))
    elif fmt=='rp1':
        from .export import rp1
        target=rp1(g,folder)
    elif fmt=='rp':
        from .export import native
        target=Path(native(g,folder))
        result=read(folder/'compiler.log')
        counts=result['rpBuilt']['counts']
        if counts['pages']!=info['pages'] or counts['interactions']<info['links'] or counts['problems'] or counts['danglingRefs']:raise ValueError('native verification failed '+str(counts))
        info['native']=counts
        info['verified']=verify_native(g,target)
    elif fmt=='dev':
        target=folder/'screens.json';dump(target,g.dev())
        manifest=g.manifest()
        if source_revision and source_revision!=g.rev:
            manifest['sourceRevision']=source_revision
        dump(folder/'manifest.json',manifest)
        dump(folder/'components.json',g.raw.get('components',{}))
        dump(folder/'tokens.json',g.model.tokens)
        dump(folder/'atom.schema.json',Atom.model_json_schema())
        shutil.copyfile(ROOT/'engine'/'Prototype.tsx',folder/'Prototype.tsx')
        ic=folder/'icons';ic.mkdir(exist_ok=True)
        for asset in ({'LICENSE.txt'} if names else set())|{name+'.png' for name in names}:
            shutil.copyfile(ROOT/'icons'/asset,ic/asset)
        dump(folder/'bindings.json',{page:{k:dict(name=a.bind or k,kind=a.kind,event=g.model.events.get(a.event)) for k,a in nodes.items() if a.event or a.kind in ('input','select','check')} for page,nodes in g.layers.items()})
    else:raise ValueError('unknown format')
    if names and fmt not in ('dev','review','present'):
        shutil.copyfile(ROOT/'icons'/'LICENSE.txt',folder/'ICON-LICENSE.txt')
    info['file']=str(target);return info


def _artboard(raw, stage, changes, allowed_pages, formats):
    from .journeys import verify_presentation
    from .review import preview_feedback

    graph = Graph(raw)
    affected, notes = [], []
    if changes is not None:
        if isinstance(changes, dict):
            feedback, candidate = preview_feedback(graph, changes)
            notes = feedback['notes']
        else:
            candidate = graph.patched(changes)
        affected = graph.diff(candidate, allowed_pages)['affected']
        graph = candidate

    dump(stage/'project.json', graph.raw)
    export(graph, stage, 'present')
    verified = verify_presentation(graph, stage/'index.html', stage/'cover.png')
    for layout,folder in [(graph,stage),(graph.portrait,stage/'portrait')]:
        if layout is None:
            continue
        for fmt in dict.fromkeys(formats or []):
            result = export(layout, folder/fmt, fmt, source_revision=graph.rev)
            if result.get('ellipsized'):
                raise ValueError(f"truncated PDF labels at {layout.model.width}px: {result['ellipsized'][:10]}")
    return dict(revision=graph.rev, affected=affected, verified=verified, notes=notes)


def _studio(workspace, stage, changes, pages, nodes, fields):
    from .studio import evaluate, save_snapshot

    candidate, touched = workspace.raw, set()
    if changes is not None:
        candidate, _, touched = workspace.edits(changes, pages, nodes, fields)
    before = workspace.raw if touched == {'props.button'} else None
    run = evaluate(stage.parent/'project.json', candidate, before)
    output = Path(run['file']).parent
    for name in ('index.html', 'THIRD-PARTY.txt'):
        shutil.copyfile(output/name, stage/name)
    shutil.copyfile(output/'normal-1440.png', stage/'cover.png')
    rev = save_snapshot(stage/'project.json', candidate)
    dump(stage/'project.json', dict(version=2, revision=rev, archived=[]))
    return dict(revision=rev, affected=[workspace.page] if rev!=workspace.rev else [],
                verified=dict(cases=len(run['cases'])))


def deliver(path, out=None, *, changes=None, expected=None, allowed_pages=None,
            allowed_nodes=None, allowed_fields=None, formats=None):
    """Stage privately on the destination volume. Only expose a complete, current result."""
    path = Path(path).resolve()
    base = read(path)
    source = digest(base)
    studio = base.get('version') == 2
    revision = base['revision'] if studio else source
    if expected is not None and revision != expected:
        raise ValueError('revision conflict')
    if changes is not None and (not expected or not allowed_pages):
        raise ValueError('changes require a base revision and explicit page scope')
    if studio and (formats or isinstance(changes,dict)):
        raise ValueError('Studio supports web delivery and scoped operations only')
    if not studio and (allowed_nodes or allowed_fields or set(formats or [])-set(FORMATS)):
        raise ValueError('invalid artboard format or scope')
    if studio:
        from .studio import Workspace, load_snapshot
        workspace = Workspace(path)
        if workspace.index != base:
            raise ValueError('revision conflict')

    target = Path(out).resolve() if out else path.parent/'build'/revision/('delivery-'+uuid.uuid4().hex[:12])
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)/'result'
        stage.mkdir()
        if studio:
            result = _studio(workspace, stage, changes, allowed_pages, allowed_nodes, allowed_fields)
        else:
            result = _artboard(base, stage, changes, allowed_pages, formats)
        bundle = stage/'ProtoAgent.zip'
        files = sorted(f for f in stage.rglob('*') if f.is_file())
        with ZipFile(bundle,'x',compression=ZIP_DEFLATED) as archive:
            for file in files:
                archive.write(file, file.relative_to(stage))
        with exclusive(path):
            if digest(read(path)) != source:
                raise ValueError('revision conflict during delivery')
            if studio:
                load_snapshot(path,revision)
            if target.exists():
                raise FileExistsError(target)
            stage.rename(target)
    return dict(**result, file=str(target/'index.html'), cover=str(target/'cover.png'),
                project=str(target/'project.json'), bundle=str(target/'ProtoAgent.zip'))
