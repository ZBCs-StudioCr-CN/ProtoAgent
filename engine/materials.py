"""Local artboard materials. Only selected component definitions cross project boundaries."""
import re
import subprocess
from functools import lru_cache

from .model import Graph, ROOT, ICONS, IDENT, LUCIDE, read, serialize, update, window


def prepare_icons(names):
    missing = sorted(name for name in names if not (ICONS/(name+'.png')).is_file())
    if missing or (names and not (ICONS/'LICENSE.txt').is_file()):
        for i in range(0,max(1,len(missing)),128):
            subprocess.run(['node','icons.cjs','--missing',*missing[i:i+128]],cwd=ROOT,check=True,timeout=180)


@lru_cache(maxsize=1)
def tags():
    return read(LUCIDE/'tags.json')


def catalog(g, query='', kind='component', limit=12, offset=0):
    needle = query.strip().casefold()
    if kind=='component':
        rows = [dict(type=name,params=c.params,nodes=len(c.nodes),pages=len(g.users[name]))
                for name,c in g.model.components.items()
                if needle in name.casefold() or any(needle in p.casefold() for p in c.params)]
    elif kind=='icon':
        needle = {'搜索':'search','时间':'clock','收藏':'star','首页':'house','相机':'camera',
                  '返回':'arrow-left','书':'book','课程':'graduation-cap','地图':'map',
                  '日历':'calendar','用户':'user','邮件':'mail','文件':'file','设置':'settings',
                  '音乐':'music','电影院':'cinema','电影':'film','票':'ticket'}.get(needle,needle)
        rows = sorted((name for name,terms in tags().items()
                       if needle in name or any(needle in t.casefold() for t in terms)),
                      key=lambda n:(n!=needle,not n.startswith(needle),n))
    else:
        raise ValueError('choose component or icon')
    return dict(revision=g.rev,kind=kind,**window(rows,limit,offset))


def place(path, source, revision, page, node, instance, expected, dry=True, *, session=None):
    """Pin a static dependency closure by value, leaving the source project independent."""
    if not isinstance(instance,dict) or not isinstance(instance.get('use'),str):
        raise ValueError('expected a component instance with use, x, y and args')
    if not all(re.fullmatch(IDENT,s or '') for s in (page,node)):
        raise ValueError('invalid page or node')
    src = Graph(read(source))
    if src.rev!=revision:
        raise ValueError('source revision conflict')
    target = session() if session else Graph(read(path))
    if target.rev!=expected:
        raise ValueError('revision conflict')
    if page not in target.model.pages or node in target.model.pages[page].nodes:
        raise ValueError('missing page or existing node')

    needed = {'tokens':{}, 'components':{}}
    def collect(value):
        if isinstance(value,dict):
            for item in value.values():
                collect(item)
        elif isinstance(value,list):
            for item in value:
                collect(item)
        elif isinstance(value,str) and value.startswith('~'):
            name = value[1:]
            needed['tokens'][name] = src.model.tokens[name]

    def include(name,depth=0):
        if name in needed['components']:
            return
        if depth>=16 or name not in src.model.components:
            raise ValueError('missing or dynamic component: '+str(name))
        block = src.raw['components'][name]
        needed['components'][name] = block
        for child in block['nodes'].values():
            if 'use' in child:
                include(child['use'],depth+1)
            collect(child)

    include(instance['use'])
    ops = []
    for section,items in needed.items():
        if not items:
            continue
        if section not in target.raw:
            ops.append(dict(op='add',path='/'+section,value=items))
            continue
        existing = target.raw[section]
        for name,value in items.items():
            if name not in existing:
                ops.append(dict(op='add',path=f'/{section}/{name}',value=value))
            elif serialize(existing[name])!=serialize(value):
                # Drawing order is significant even when two dicts compare equal.
                raise ValueError(f'conflicting {section}/{name}')
    ops.append(dict(op='add',path=f'/pages/{page}/nodes/{node}',value=instance))
    result = update(path,ops,expected,[page],dry,session=session)
    return dict(**result,sourceRevision=src.rev,components=list(needed['components']),
                tokens=list(needed['tokens']),dry_run=dry)
