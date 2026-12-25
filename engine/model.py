"""Validated, data-only component graphs. No application code evaluated here."""
from __future__ import annotations
from typing import Literal,Annotated
import hashlib,json,io,os,re,tempfile
from pathlib import Path
from copy import deepcopy
from pydantic import BaseModel,ConfigDict,Field,StringConstraints,model_validator
import jsonpatch

Key=Annotated[str,StringConstraints(pattern=r'^[a-zA-Z][a-zA-Z0-9_]{0,59}$')]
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
    color:Color='#24272e'
    radius:int=Field(default=0,ge=0,le=200)
    size:int=Field(default=14,ge=8,le=100)
    bold:bool=False
    align:Literal['left','center','right']='left'
    to:Key|None=None
    icon:str|None=Field(default=None,pattern=r'^[a-z0-9-]+$')
    overlay:bool=False
    checked:bool=False
    options:list[str]=[]
    hint:str=''
    bind:Key|None=None
    event:Key|None=None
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

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def serialize(o):return json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
def digest(obj):return hashlib.sha256(serialize(obj).encode()).hexdigest()[:16]
def atomic(path,data):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode() if isinstance(data,str) else data);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def dump(p,o):atomic(p,serialize(o))

class Graph:
    def __init__(self,raw):
        self.raw=raw;self.model=m=Project.model_validate(raw);self.rev=digest(raw)
        self.layers={};self.users={k:set() for k in m.components};self.edges={};self.hashes={}
        self.order=[m.start]+[k for k in m.pages if k!=m.start]
        if m.start not in m.pages:raise ValueError('missing start')
        if len(set(p.title for p in m.pages.values()))!=len(m.pages):raise ValueError('duplicate page title')
        for key,p in m.pages.items():
            self.layers[key]={};self.expand(key,p.nodes,{},0,0,(),())
            if not self.layers[key]:raise ValueError(f'empty page {key}')
            self.edges[key]={a.to for a in self.layers[key].values() if a.to}
            bad=self.edges[key]-m.pages.keys()
            if bad:raise ValueError(f'{key}: dangling destinations {bad}')
            self.hashes[key]=digest([m.width,m.height,p.title,[(k,v.model_dump(),m.events.get(v.event)) for k,v in self.layers[key].items()]])
        def visit(edges):
            seen={m.start};todo=[m.start]
            while todo:
                for j in edges[todo.pop()]-seen:seen.add(j);todo.append(j)
            return set(m.pages)-seen
        orphan=visit(self.edges)
        stuck=visit({k:{i for i,targets in self.edges.items() if k in targets} for k in m.pages})
        if orphan or stuck:raise ValueError(f'unreachable={sorted(orphan)} no_return={sorted(stuck)}')
        for name,path in m.flows.items():
            if len(path)<2:raise ValueError('empty path '+name)
            for a,b in zip(path,path[1:]):
                if b not in self.edges.get(a,set()):raise ValueError(f'broken flow {name}: {a} -> {b}')

    def expand(self,key,nodes,props,x,y,path,stack):
        m=self.model
        def resolve(v):
            if isinstance(v,str) and v.startswith('$'):return props[v[1:]]
            if isinstance(v,str) and v.startswith('~'):return m.tokens[v[1:]]
            if isinstance(v,dict):return {n:resolve(a) for n,a in v.items()}
            if isinstance(v,list):return [resolve(i) for i in v]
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
                    if set(args)!=set(b.params):raise ValueError('incorrect arguments for '+target)
                    self.users[target].add(key)
                    self.expand(key,b.nodes,args,x+n.get('x',0),y+n.get('y',0),sid,stack+(target,))
                else:
                    n['x']+=x;n['y']+=y
                    a=Atom.model_validate(n)
                    if a.x<0 or a.y<0 or a.x+a.w>m.width or a.y+a.h>m.height:raise ValueError(f'outside artboard {n}')
                    if a.event and a.event not in m.events:raise ValueError('unregistered action '+a.event)
                    if len(self.layers[key])>4000:raise ValueError('page too complex')
                    if a.kind=='icon' and not (Path(__file__).resolve().parents[1]/'icons'/(a.icon+'.png')).is_file():raise ValueError('unknown icon '+a.icon)
                    if a.overlay:
                        if a.kind!='rect' or not a.fill:raise ValueError('overlay must be opaque rect')
                        # Prune covered labels and form controls behind the popover. Keeps all exporters in sync.
                        for id,z in list(self.layers[key].items()):
                            if z.kind not in ('text','button','input','check','select','icon'):continue
                            if z.x<a.x+a.w and a.x<z.x+z.w and z.y<a.y+a.h and a.y<z.y+z.h:del self.layers[key][id]
                    self.layers[key][name]=a
            except Exception as ex:raise ValueError(f'{key}/{name}: {ex}') from ex
    def summary(self):
        return dict(revision=self.rev,pages=len(self.layers),components=len(self.users),widgets=sum(map(len,self.layers.values())),links=sum(bool(a.to) for v in self.layers.values() for a in v.values()),flows=len(self.model.flows))
    def manifest(self):
        return dict(**self.summary(),start=self.model.start,componentUsers={k:sorted(v) for k,v in self.users.items()},screens={k:dict(title=p.title,group=p.group,evidence=p.evidence,fingerprint=self.hashes[k],destinations=sorted(self.edges[k])) for k,p in self.model.pages.items()})
    def diff(self,b):
        return dict(before=self.rev,after=b.rev,affected=sorted(k for k in self.hashes.keys()|b.hashes.keys() if self.hashes.get(k)!=b.hashes.get(k)),orderChanged=self.order!=b.order,flowsChanged=self.model.flows!=b.model.flows,startChanged=self.model.start!=b.model.start,eventsChanged=self.model.events!=b.model.events)
    def dev(self):
        return dict(version=1,width=self.model.width,height=self.model.height,start=self.model.start,events=self.model.events,flows=self.model.flows,pages={k:[{'id':i,**a.model_dump(exclude_none=True)} for i,a in self.layers[k].items()] for k in self.order})

def update(path,ops,expected,allow=None,dry=False):
    path=Path(path);lock=path.with_suffix('.lock')
    with lock.open('x') as f:
        try:
            g=Graph(read(path))
            if g.rev!=expected:raise ValueError('revision conflict')
            if not isinstance(ops,list) or not ops or len(ops)>500:raise ValueError('expected 1..500 patch operations')
            if any(x.get('op') not in ('replace','add','remove','test') for x in ops):raise ValueError('invalid patch operation')
            after=Graph(jsonpatch.apply_patch(g.raw,ops,in_place=False));diff=g.diff(after)
            if allow is not None and not set(diff['affected'])<=set(allow):raise ValueError(f'unexpected change {diff}')
            if allow is not None and (diff['startChanged'] or (diff['orderChanged'] and g.layers.keys()==after.layers.keys())):raise ValueError('global navigation change outside scoped patch')
            if not dry and g.rev!=after.rev:
                history=path.parent/'.history'
                dump(history/(g.rev+'.json'),g.raw);dump(path,after.raw)
            return diff
        finally:
            f.close();lock.unlink(missing_ok=True)
