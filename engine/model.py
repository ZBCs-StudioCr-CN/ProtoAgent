"""Validated, data-only component graphs. No application code evaluated here."""
from __future__ import annotations
from typing import Literal,Annotated
import hashlib,json,os,re,tempfile
from pathlib import Path
from copy import deepcopy
from contextlib import contextmanager
from pydantic import BaseModel,ConfigDict,Field,StringConstraints,model_validator
import jsonpatch
from jsonpointer import resolve_pointer

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'icons'
LUCIDE = ROOT / 'node_modules' / 'lucide-static'
IDENT = r'[a-zA-Z][a-zA-Z0-9_]{0,59}'
LOCAL_EDIT = re.compile(r'/(pages|components)/('+IDENT+r')(?:/|$)')

Key=Annotated[str,StringConstraints(pattern='^'+IDENT+'$')]
Color=Annotated[str,StringConstraints(pattern=r'^#[a-fA-F0-9]{6}$')]
class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)

class Atom(Strict):
    kind:Literal['rect','text','button','input','select','check','icon']
    x:int
    y:int
    w:int=Field(gt=0,le=5000)
    h:int=Field(gt=0,le=5000)
    label:str=Field(default='',max_length=800)
    fill:Color|None=None
    stroke:Color|None=None
    color:Color='#000000'
    controlColor:Color|None=None
    hintColor:Color|None=None
    radius:int=Field(default=0,ge=0,le=200)
    size:int=Field(default=14,ge=8,le=100)
    bold:bool=False
    align:Literal['left','center','right']='left'
    to:Key|None=None
    icon:str|None=Field(default=None,pattern=r'^[a-z0-9-]+$')
    overlay:bool=False
    checked:bool=False
    options:list[str]=Field(default_factory=list,json_schema_extra={'default': []})
    hint:str=''
    bind:Key|None=None
    event:Key|None=None
    @property
    def text(self):
        return self.label or (self.options[0] if self.options else self.hint)

    @model_validator(mode='after')
    def semantic(self):
        if self.kind=='select' and not self.options: raise ValueError('empty options')
        if self.kind=='icon' and not self.icon:raise ValueError('missing icon')
        if self.kind in ['input','check','select'] and self.to: raise ValueError('inputs cannot also navigate')
        if self.kind=='button' and not self.to and not self.event:raise ValueError('button needs a target')
        if self.label.startswith('=') or any(x.startswith('=') for x in self.options):raise ValueError('no executable expressions')
        return self

class Block(Strict):
    params:list[Key]=[]
    nodes:dict[Key,dict]
class Page(Strict):
    title:str=Field(min_length=1,max_length=80)
    group:str='General'
    evidence:str='design'
    nodes:dict[Key,dict]

# Alternate layout can position existing nodes, never redefine their behavior.
Geometry = dict[Key,dict[Key,dict[Literal['x','y','w','h','radius','size'],int]]]
class Portrait(Strict):
    width:int=Field(gt=0,le=5000)
    height:int=Field(gt=0,le=5000)
    components:Geometry={}
    pages:Geometry={}

    def project(self,source):
        if self.width >= self.height or source['width'] <= source['height']:
            raise ValueError('portrait requires a landscape board and a taller alternate layout')
        raw = deepcopy({key:value for key,value in source.items() if key!='portrait'})
        raw.update(width=self.width,height=self.height)
        for section,groups in [('pages',self.pages),('components',self.components)]:
            for key,overrides in groups.items():
                nodes = raw.get(section,{}).get(key,{}).get('nodes',{})
                for name,values in overrides.items():
                    if name not in nodes:
                        raise ValueError(f'unknown portrait node {section}/{key}/{name}')
                    nodes[name].update(values)
        return raw

class Project(Strict):
    version:Literal[1]
    name:str
    width:int=Field(gt=0,le=5000)
    height:int=Field(gt=0,le=5000)
    start:Key
    tokens:dict[Key,Color]={}
    components:dict[Key,Block]={}
    pages:dict[Key,Page]
    events:dict[Key,str]={}
    flows:dict[Key,list[Key]]={}
    portrait:Portrait|None=None

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def serialize(o):return json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
def digest(obj):return hashlib.sha256(serialize(obj).encode()).hexdigest()[:16]
def atomic(path,data):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode() if isinstance(data,str) else data);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def dump(p,o):atomic(p,serialize(o))

@contextmanager
def exclusive(path):
    lock = path.with_suffix('.lock')
    lock.touch(exist_ok=False)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)

def check_icon(name):
    if not (ICONS/(name+'.png')).is_file() and not (LUCIDE/'icons'/(name+'.svg')).is_file():
        raise ValueError('unknown icon '+name+' (check the icon catalog or run npm ci)')

def window(rows, limit, offset):
    if not 1<=limit<=50 or offset<0:
        raise ValueError('expected limit 1..50 and nonnegative offset')
    end = offset+limit
    return dict(total=len(rows),matches=rows[offset:end],next=end if end<len(rows) else None)

class Graph:
    """A validated snapshot. Treat source data and expanded pages as read-only."""

    def __init__(self,raw,*,_previous=None,_dirty=None):
        self.raw=raw
        validation_input=raw
        if _previous is not None:
            # Pydantic can reuse the already validated pages outside this edit.
            validation_input={**raw,'pages':{
                k:page if k in _dirty else _previous.model.pages[k]
                for k,page in raw['pages'].items()}}
        self.model=m=Project.model_validate(validation_input)
        self.rev=digest(raw)
        self.layers={}
        self.users={k:set() for k in m.components}
        self.edges={}
        self._params={k:set(c.params) for k,c in m.components.items()}
        self._components={}
        self._icons={}
        self.icon_names=set()
        self._fingerprints={}
        self._link_counts={}
        self.order=[m.start]+[k for k in m.pages if k!=m.start]
        if m.start not in m.pages:raise ValueError('missing start')
        if len(set(p.title for p in m.pages.values()))!=len(m.pages):raise ValueError('duplicate page title')
        incoming={k:set() for k in m.pages}
        for key,p in m.pages.items():
            if _previous is not None and key not in _dirty:
                self.layers[key]=_previous.layers[key]
                self.edges[key]=_previous.edges[key]
                self._components[key]=_previous._components[key]
                self._icons[key]=_previous._icons[key]
                self._link_counts[key]=_previous._link_counts[key]
                if key in _previous._fingerprints:
                    self._fingerprints[key]=_previous._fingerprints[key]
                for icon in self._icons[key]:
                    self._check_icon(icon)
            else:
                self.layers[key]={}
                self._components[key]=set()
                self._icons[key]=set()
                self.expand(key,p.nodes,{},0,0,(),())
                if not self.layers[key]:raise ValueError(f'empty page {key}')
                links=[a.to for a in self.layers[key].values() if a.to]
                self._link_counts[key]=len(links)
                self.edges[key]=set(links)
            for kind in self._components[key]:
                self.users[kind].add(key)
            bad=self.edges[key]-m.pages.keys()
            if bad:raise ValueError(f'{key}: dangling destinations {bad}')
            for dest in self.edges[key]:
                incoming[dest].add(key)
        self._widgets=sum(map(len,self.layers.values()))
        self._links=sum(self._link_counts.values())
        def visit(edges):
            seen={m.start};todo=[m.start]
            while todo:
                for j in edges[todo.pop()]-seen:seen.add(j);todo.append(j)
            return set(m.pages)-seen
        orphan=visit(self.edges)
        stuck=visit(incoming)
        if orphan or stuck:raise ValueError(f'unreachable={sorted(orphan)} no_return={sorted(stuck)}')
        for name,path in m.flows.items():
            if len(path)<2:raise ValueError('empty path '+name)
            for a,b in zip(path,path[1:]):
                if b not in self.edges.get(a,set()):raise ValueError(f'broken flow {name}: {a} -> {b}')
        self.portrait=None
        if m.portrait:
            self.portrait=Graph(m.portrait.project(raw),
                                _previous=_previous.portrait if _previous else None,_dirty=_dirty)
            for page in self.order:
                if self.layers[page].keys()!=self.portrait.layers[page].keys():
                    raise ValueError('portrait changes visible nodes on '+page)

    def _check_icon(self,name):
        if name not in self.icon_names:
            check_icon(name)
            self.icon_names.add(name)

    def fingerprint(self,key):
        if key not in self._fingerprints:
            m=self.model
            data=[m.width,m.height,m.pages[key].title,[
                (k,v.model_dump(),m.events.get(v.event)) for k,v in self.layers[key].items()]]
            if self.portrait:
                data.append(self.portrait.fingerprint(key))
            self._fingerprints[key]=digest(data)
        return self._fingerprints[key]

    def expand(self,key,nodes,props,x,y,path,stack):
        m=self.model
        def resolve(v):
            if type(v) is str:
                if v.startswith('$'):return props[v[1:]]
                if v.startswith('~'):return m.tokens[v[1:]]
            elif type(v) is dict:return {n:resolve(a) for n,a in v.items()}
            elif type(v) is list:return [resolve(i) for i in v]
            return v
        for ident,raw in nodes.items():
            sid=path+(ident,);name='.'.join(sid)
            try:
                n=resolve(raw)
                if 'use' in n:
                    target=n['use']
                    if target in stack or len(stack)>=16:raise ValueError('component recursion')
                    if set(n)-{'use','x','y','args'}:raise ValueError('unknown component field')
                    b=m.components[target];args=n.get('args',{})
                    if set(args)!=self._params[target]:raise ValueError('incorrect arguments for '+target)
                    self._components[key].add(target)
                    self.expand(key,b.nodes,args,x+n.get('x',0),y+n.get('y',0),sid,stack+(target,))
                else:
                    n['x']+=x;n['y']+=y
                    a=Atom.model_validate(n)
                    if a.x<0 or a.y<0 or a.x+a.w>m.width or a.y+a.h>m.height:raise ValueError(f'outside artboard {n}')
                    if a.event and a.event not in m.events:raise ValueError('unregistered action '+a.event)
                    if len(self.layers[key])>4000:raise ValueError('page too complex')
                    if a.kind=='icon':
                        self._check_icon(a.icon)
                        self._icons[key].add(a.icon)
                    if a.overlay:
                        if a.kind!='rect' or not a.fill:raise ValueError('overlay must be opaque rect')
                        # Prune covered labels and form controls behind the popover. Keeps all exporters in sync.
                        for id,z in list(self.layers[key].items()):
                            if z.kind not in ('text','button','input','check','select','icon'):continue
                            if z.x<a.x+a.w and a.x<z.x+z.w and z.y<a.y+a.h and a.y<z.y+z.h:del self.layers[key][id]
                    self.layers[key][name]=a
            except Exception as ex:raise ValueError(f'{key}/{name}: {ex}') from ex
    def summary(self):
        info=dict(revision=self.rev,pages=len(self.layers),components=len(self.users),widgets=self._widgets,links=self._links,flows=len(self.model.flows))
        if self.portrait:
            info['portrait']=dict(width=self.portrait.model.width,height=self.portrait.model.height)
        return info

    def resolve(self, page, node):
        atom=self.layers.get(page,{}).get(node)
        if atom is None:
            raise ValueError('unknown page or visible node')
        result=dict(revision=self.rev,page=page,node=node,
                    atom=atom.model_dump(exclude_defaults=True),
                    labelPath=label_pointer(self,page,node) if atom.label else None,
                    flows=[key for key,path in self.model.flows.items() if page in path])
        if self.portrait:
            result['portrait']=self.portrait.layers[page][node].model_dump(include={'x','y','w','h','radius','size'})
        return result

    def find(self, query, page='', limit=12, offset=0):
        if page and page not in self.layers:
            raise ValueError('unknown page')
        term=query.strip().casefold()
        if not term:
            raise ValueError('provide a node id or text')
        rows=[dict(page=p,node=n,text=a.text[:80]) for p in ([page] if page else self.order)
              for n,a in self.layers[p].items() if term in n.casefold() or term in a.text.casefold()]
        return dict(revision=self.rev,**window(rows,limit,offset))

    def assets(self, fmt, page=None):
        pages=[page] if page and fmt in ('png','svg') else self.order
        names=set()
        for p in pages:
            if p not in self.layers:
                raise ValueError('unknown page')
            for a in self.layers[p].values():
                if a.kind=='icon':
                    names.add(a.icon)
                elif a.kind=='select' and fmt in ('png','pdf','svg'):
                    names.add('chevron-down')
        return names
    def manifest(self):
        return dict(**self.summary(),start=self.model.start,componentUsers={k:sorted(v) for k,v in self.users.items()},screens={k:dict(title=p.title,group=p.group,evidence=p.evidence,fingerprint=self.fingerprint(k),destinations=sorted(self.edges[k])) for k,p in self.model.pages.items()})
    def diff(self,b,allow=None):
        changed=self.layers.keys()^b.layers.keys()
        for k in self.layers.keys() & b.layers.keys():
            if self.layers[k] is not b.layers[k] and self.fingerprint(k)!=b.fingerprint(k):
                changed.add(k)
        diff = dict(before=self.rev,after=b.rev,affected=sorted(changed),orderChanged=self.order!=b.order,flowsChanged=self.model.flows!=b.model.flows,startChanged=self.model.start!=b.model.start,eventsChanged=self.model.events!=b.model.events)
        if allow is not None:
            if not changed <= set(allow):
                raise ValueError(f'unexpected change {diff}')
            if diff['startChanged'] or (diff['orderChanged'] and self.layers.keys()==b.layers.keys()):
                raise ValueError('global navigation change outside scoped patch')
        return diff
    def patched(self, ops):
        """Copy only written subtrees. Global edits use a fresh validation."""
        if not isinstance(ops,list) or not 1 <= len(ops) <= 500:
            raise ValueError('expected 1..500 patch operations')
        if any(not isinstance(op,dict) or op.get('op') not in ('replace','add','remove','test') for op in ops):
            raise ValueError('invalid patch operation')
        targets = set()
        for op in ops:
            if op['op']=='test':
                continue
            match = LOCAL_EDIT.match(op['path'])
            if not match:
                return Graph(jsonpatch.apply_patch(self.raw,deepcopy(ops),in_place=False))
            targets.add(match.groups())
        raw = self.raw.copy()
        dirty = set()
        for section,key in targets:
            if section not in raw:
                return Graph(jsonpatch.apply_patch(self.raw,deepcopy(ops),in_place=False))
            if raw[section] is self.raw[section]:
                raw[section] = raw[section].copy()
            if key in raw[section]:
                raw[section][key] = deepcopy(raw[section][key])
            if section=='pages':
                dirty.add(key)
            else:
                dirty.update(self.users.get(key,()))
        changed = jsonpatch.apply_patch(raw,deepcopy(ops),in_place=True)
        return Graph(changed,_previous=self,_dirty=dirty)

    def dev(self):
        return dict(version=1,width=self.model.width,height=self.model.height,start=self.model.start,events=self.model.events,flows=self.model.flows,pages={k:[{'id':i,**a.model_dump(exclude_none=True)} for i,a in self.layers[k].items()] for k in self.order})

def label_pointer(g, pid, name):
    """Resolve an expanded label through nested component arguments to the source."""
    nodes = g.raw['pages'][pid]['nodes']
    prefix = '/pages/'+pid+'/nodes/'
    args = {}
    for ident in name.split('.'):
        path = prefix+ident
        raw = nodes[ident]
        if 'use' not in raw:
            value = raw.get('label','')
            pointer = args.get(value[1:]) if value.startswith('$') else path+'/label'
            if pointer and resolve_pointer(g.raw,pointer,None)==g.layers[pid][name].label:
                return pointer
            return None
        if raw['use'] not in g.raw['components']:
            # A dynamically selected component has no static source binding.
            return None
        args = {k:args.get(v[1:]) if isinstance(v,str) and v.startswith('$') else path+'/args/'+k
                for k,v in raw.get('args',{}).items()}
        prefix = '/components/'+raw['use']+'/nodes/'
        nodes = g.raw['components'][raw['use']]['nodes']


def update(path,ops,expected,allow=None,dry=False,*,session=None):
    path=Path(path)
    if session is not None and session.path != path:
        raise ValueError('session belongs to another project')
    with exclusive(path):
        g=session() if session else Graph(read(path))
        if g.rev!=expected:raise ValueError('revision conflict')
        after=session.candidate(g,ops) if session else g.patched(ops)
        diff=g.diff(after,allow)
        if not dry and g.rev!=after.rev:
            from .export import checkpoint
            diff['screenshots'] = checkpoint(path, after, diff['affected'])
            if digest(read(path)) != g.rev:
                raise ValueError('revision conflict during preview')
            dump(path.parent/'.history'/(g.rev+'.json'),g.raw)
            source=serialize(after.raw).encode('utf-8')
            atomic(path,source)
            if session:
                session.adopt(source,after)
        return diff
