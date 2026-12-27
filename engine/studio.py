"""Versioned multi-file workspaces for the bundled ProtoAgent Studio catalog."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid

import jsonpatch
from .model import ROOT, read, dump, serialize, digest, exclusive

STUDIO = ROOT / 'studio'
FILES = {
    'project': 'manifest.json', 'page': 'pages/main.json',
    'requirements': 'requirements/task.json', 'fixtures': 'fixtures/seed.json',
    'actions': 'actions/policy.json', 'theme': 'theme/tokens.json', 'lock': 'catalog.lock',
    'custom': 'components/custom.json',
}
OPTIONAL = {'custom'}
PREVIOUS_CATALOG = '28eac4b49ed2bcb152ef9d632762c826ce0ca0817c7bbe2bcac6e1ec96531c3d'


def checksum(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def catalog_lock():
    return {name: checksum(ROOT / name) for name in ('package-lock.json', 'studio/catalog.mts')}


def compatible_lock(raw, current):
    old = {**current, 'studio/catalog.mts': PREVIOUS_CATALOG}
    return raw['lock'] == current or (not raw.get('custom') and raw['lock'] == old)


def component_library():
    return Path(os.environ.get('PROTO_COMPONENT_LIBRARY', str(Path.home() / '.protoagent' / 'components'))).expanduser().resolve()


def _run_compiler(mode, payload, folder=None):
    command = ['node', 'studio/compile.mjs', mode]
    if folder is not None:
        command.append(str(folder.resolve()))
    result = subprocess.run(command, cwd=ROOT, input=payload, encoding='utf-8',
                            capture_output=True, timeout=30 if mode=='component' else 120)
    if result.returncode:
        raise ValueError(result.stderr[:1600])
    return result.stdout


@lru_cache(maxsize=24)
def _cached_validation(mode, payload, validator):
    # Keep only immutable output. Exceptions and build artifacts are never cached.
    return _run_compiler(mode, payload)


def _validate(mode, payload, lock):
    if len(payload) > 512 * 1024:
        return json.loads(_run_compiler(mode, payload))
    validator = (lock['package-lock.json'], lock['studio/catalog.mts'], checksum(STUDIO / 'compile.mjs'))
    return json.loads(_cached_validation(mode, payload, validator))


def validate_component(data):
    return _validate('component', serialize(data), catalog_lock())


def import_component(file):
    component = validate_component(read(file))
    library = component_library()
    target = library / component['type'] / (component['version'] + '.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    with exclusive(target):
        if target.exists():
            if read(target) != component:
                raise ValueError('component version already exists with different content')
        else:
            dump(target, component)
    return {'type': component['type'], 'version': component['version'], 'file': str(target)}


def list_components(query=''):
    files = sorted(component_library().glob('*/*.json'))
    lock = catalog_lock()
    needle = query.casefold()
    matches = []
    # Validate independent library entries in bounded batches. A corrupt file must
    # not suppress valid siblings, even when JSON decoding fails before Node.
    for start in range(0, len(files), 256):
        batch = []
        for file in files[start:start+256]:
            try:
                data = read(file)
                if not isinstance(data, dict) or (file.parent.name, file.stem) != (data.get('type'), data.get('version')):
                    continue
                batch.append(json.dumps(data, allow_nan=False, separators=(',', ':')))
            except (ValueError, OSError, RecursionError):
                continue
        if not batch:
            continue
        for component in _validate('components', '['+','.join(batch)+']', lock):
            if component and (not needle or needle in json.dumps(component, ensure_ascii=False).casefold()):
                matches.append({'type': component['type'], 'version': component['version'],
                                'description': component['description']})
    return {'matches': matches}


def compiler(raw, folder=None, *, lock=None):
    data = {k:v for k,v in raw.items() if k != 'lock'}
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    if folder is not None:
        _run_compiler('build', payload, folder)
    else:
        return _validate('check', payload, lock or catalog_lock())


def snapshot(path, rev):
    if not re.fullmatch('[0-9a-f]{16}', rev):
        raise ValueError('invalid revision')
    return path.parent / '.snapshots' / rev


def load_snapshot(path, rev):
    folder = snapshot(path, rev)
    raw = {k:read(folder / f) for k,f in FILES.items() if k not in OPTIONAL or (folder / f).exists()}
    if revision(raw) != rev:
        raise ValueError('snapshot digest mismatch')
    return raw


def revision(raw):
    return digest({k:raw[k] for k in FILES if k in raw})


def save_snapshot(path, raw):
    rev = revision(raw)
    folder = snapshot(path, rev)
    if not folder.exists():
        folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as td:
            stage = Path(td) / 'candidate'
            for k,f in FILES.items():
                if k in raw:
                    dump(stage / f, raw[k])
            os.replace(stage, folder)
    load_snapshot(path, rev)
    return rev


def initialize(path, template='library'):
    path.parent.mkdir(parents=True, exist_ok=True)
    with exclusive(path):
        if path.exists():
            raise FileExistsError(path)
        data = read(STUDIO / 'blueprint.json')
        data['project'].update(template=template, id='pa-'+uuid.uuid4().hex)
        if template == 'compact':
            elements = data['page']['elements']
            elements['workspace']['children'].remove('detail')
            del elements['detail']
        data['lock'] = catalog_lock()
        data['custom'] = []
        compiler(data, lock=data['lock'])
        rev = save_snapshot(path, data)
        dump(path, dict(version=2, revision=rev, archived=[]))
    return Workspace(path).summary()


class Workspace:
    def __init__(self, path):
        self.path = path
        self.index = read(path)
        if self.index.get('version') != 2:
            raise ValueError('expected Studio project')
        self.rev = self.index['revision']
        self.raw = load_snapshot(path, self.rev)
        current = catalog_lock()
        if not compatible_lock(self.raw, current):
            raise ValueError('catalog lock mismatch, restore the matching source and package lock')
        self.catalog = compiler(self.raw, lock=current)
        self.nodes = self.raw['page']['elements']
        self.page = self.raw['project']['entry']

    def summary(self):
        return dict(version=2, revision=self.rev, **self.raw['project'],
                    nodes=len(self.nodes), requirement=self.raw['requirements']['id'])

    def search(self, query=''):
        needle = query.casefold()
        return dict(matches=[c for c in self.catalog if not needle or
                    needle in json.dumps(c, ensure_ascii=False).casefold()])

    def resolve(self, node):
        element = self.nodes[node]
        return dict(id=node, page=self.page, element=element,
                    contract=next(c for c in self.catalog if c['type']==element['type']),
                    references=[k for k,v in self.nodes.items() if node in v.get('children',[])],
                    requirement=self.raw['requirements']['id'] if node in self.raw['requirements']['nodes'] else None)

    def describe(self, section='manifest', key=''):
        if section == 'manifest':
            return dict(**self.summary(), fingerprints={n:digest(v) for n,v in self.nodes.items()},
                        lock=self.raw['lock'], cases=self.raw['requirements']['cases'])
        if section == 'node':
            return self.resolve(key)
        if section == 'page' and key and key != self.page:
            raise ValueError('unknown page')
        if section == 'fixtures':
            return dict(items=self.raw[section])
        return self.raw[section]

    def history(self):
        return dict(current=self.rev, archived=self.index['archived'])

    def use_component(self, kind, version, node, props, expected, dry_run=True):
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,47}', kind) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError('invalid component identity')
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,47}', node) or node in self.nodes:
            raise ValueError('invalid or existing node id')
        file = component_library() / kind / (version + '.json')
        component = validate_component(read(file))
        if component['type'] != kind or component['version'] != version:
            raise ValueError('component library mismatch')
        candidate = json.loads(json.dumps(self.raw))
        pinned = candidate.setdefault('custom', [])
        found = next((item for item in pinned if item['type'] == kind), None)
        if found and found != component:
            raise ValueError('component type already pinned to another version')
        if not found:
            pinned.append(component)
        candidate['page']['elements'][node] = {'type': kind, 'props': props}
        candidate['page']['elements'][candidate['page']['root']]['children'].append(node)
        candidate['lock'] = catalog_lock()
        return self._transition(candidate, expected, {node, candidate['page']['root']},
                                {'component.' + kind}, dry_run)

    def patch(self, operations, expected, allowed_pages, allowed_nodes, allowed_fields, dry_run=True):
        candidate, changed, fields = self.edits(operations, allowed_pages, allowed_nodes, allowed_fields)
        return self._transition(candidate, expected, changed, fields, dry_run)

    def edits(self, operations, allowed_pages, allowed_nodes, allowed_fields):
        if not isinstance(operations, list) or not 1 <= len(operations) <= 100:
            raise ValueError('expected 1..100 operations')
        if set(allowed_pages or []) != {self.page} or not allowed_fields or not allowed_nodes:
            raise ValueError('explicit page, node and field scope required')
        scope = set(allowed_nodes)
        if not scope <= self.nodes.keys():
            raise ValueError('unknown node in scope')
        changed, fields = set(), set()
        for op in operations:
            if op.get('op') not in ('replace','test'):
                raise ValueError('only replace/test for registered fields')
            pointer = op['path']
            node_field = re.fullmatch(r'/page/elements/([A-Za-z][A-Za-z0-9_-]*)/props/([A-Za-z][A-Za-z0-9_-]*)',pointer)
            if node_field:
                node, prop = node_field.groups()
                field = 'props.' + prop
                users = {node}
            elif pointer in ('/theme/accent','/actions/delayMs','/actions/nameLimit'):
                field = pointer[1:].replace('/','.')
                users = set(self.nodes) if field.startswith('theme.') else {
                    n for n,v in self.nodes.items() if v['type'] == 'CreateLibrary'}
            else:
                raise ValueError('unregistered field: '+pointer)
            if field not in allowed_fields or not users <= scope:
                raise ValueError('out of scope: '+pointer)
            if op['op'] != 'test':
                changed.update(users)
                fields.add(field)
        candidate = jsonpatch.apply_patch(self.raw, operations, in_place=False)
        return candidate, changed, fields

    def restore(self, revision, expected, dry_run=True):
        if revision not in self.index['archived']:
            raise ValueError('revision is not archived')
        candidate = load_snapshot(self.path, revision)
        restored = candidate['page']['elements']
        changed = {k for k in self.nodes.keys() | restored.keys() if restored.get(k)!=self.nodes.get(k)}
        if self.raw['theme'] != candidate['theme'] or self.raw['actions'] != candidate['actions']:
            changed.update(self.nodes)
        return self._transition(candidate, expected, changed, {'restore'}, dry_run)

    def _transition(self, candidate, expected, nodes, fields, dry_run):
        if self.rev != expected or read(self.path) != self.index:
            raise ValueError('revision conflict')
        lock = catalog_lock()
        if not compatible_lock(candidate, lock):
            raise ValueError('catalog mismatch')
        compiler(candidate, lock=lock)
        rev = revision(candidate)
        report = dict(before=self.rev, after=rev, affected=[self.page] if rev!=self.rev else [],
                      nodes=sorted(nodes), fields=sorted(fields), cases=self.raw['requirements']['cases'],
                      unchanged={k:digest(v) for k,v in self.nodes.items() if k not in nodes},
                      dry_run=dry_run)
        if dry_run or rev == self.rev:
            return report
        with exclusive(self.path):
            if read(self.path) != self.index:
                raise ValueError('revision conflict')
            save_snapshot(self.path, candidate)
            # Only validated snapshots can become the working version.
            compare = self.raw if fields == {'props.button'} else None
            report['verification'] = evaluate(self.path, candidate, compare)
            if read(self.path) != self.index:
                raise ValueError('revision conflict')
            load_snapshot(self.path, rev)
            archived = [self.rev] + [r for r in self.index['archived'] if r!=rev]
            dump(self.path, dict(version=2, revision=rev, archived=archived))
        return report


def renderer_lock():
    return {f.name:checksum(f) for f in sorted(STUDIO.iterdir())
            if f.suffix in ('.mts','.tsx','.mjs','.css','.py')}


def evaluate(path, raw, compare=None, *, images=None):
    from studio.scenarios import verify
    rev = revision(raw)
    base = path.parent / 'build' / rev
    base.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='review-',dir=base))
    try:
        renderer = renderer_lock()
        lock = catalog_lock()
        if not compatible_lock(raw, lock):
            raise ValueError('catalog mismatch')
        compiler(raw, output)
        if compare:
            compiler(compare, output / 'before')
        report = verify(output, raw, compare)
        if renderer != renderer_lock() or lock != catalog_lock():
            raise ValueError('renderer changed during verification')
        files = {}
        for file in sorted(output.iterdir()):
            if not file.is_file():
                continue
            payload = file.read_bytes()
            files[file.name] = hashlib.sha256(payload).hexdigest()
            if images is not None and file.suffix == '.png':
                images[file.name] = payload
        manifest = dict(revision=rev, lock=raw['lock'], renderer=renderer,
                        artifacts=files, delivery=digest([rev,renderer,files]), **report)
        dump(output / 'report.json', manifest)
        return dict(revision=rev, file=str(output / 'index.html'), report=str(output / 'report.json'),
                    cases=report['passed'], visual=report.get('visual'))
    except Exception as exc:
        dump(output / 'failure.json', dict(revision=rev, error=str(exc)))
        raise RuntimeError(f'candidate failed, see {output}: {exc}') from exc
