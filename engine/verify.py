"""Read the delivered RP9 back and verify every link, not just its existence."""
import hashlib, subprocess, os, json, re
from pathlib import Path
from .model import digest

def native_compiler(override=None):
    entry=Path(override or os.environ.get('PROTO_RP_COMPILER') or os.environ.get('ZEE_PROTO','')).resolve()
    if not entry.is_file():raise RuntimeError('set PROTO_RP_COMPILER to the external RP compiler entry point')
    return entry

def widget_id(page, name):
    return 'w_'+name.replace('.','_')[:28]+'_'+digest([page,name])[:10]

def verify_native(g,target):
    path=Path(target).resolve()
    reader=native_compiler().with_name('rp-read.mjs')
    result=subprocess.run(['node',str(reader),str(path),'--json'],capture_output=True,check=True)
    report=json.loads(result.stdout)
    counts=report['counts']
    if report['version']!=9 or report['records']['unparseable'] or report['problems'] or counts['danglingRefs'] or report['duplicates']:
        raise ValueError('invalid native file '+str(counts))
    if [p['name'] for p in report['pages']]!=[g.model.pages[k].title for k in g.order]:raise ValueError('page order/title mismatch')
    actual={};expected={}
    for k,p in zip(g.order,report['pages']):
        for name,a in g.layers[k].items():
            if a.to:expected[(k,widget_id(k,name))]=g.model.pages[a.to].title
        for w in p['widgets']:
            for e in w.get('interactions',[]):
                if e['disabled'] or e['event']!='OnClick':raise ValueError('unexpected event')
                for c in e['cases']:
                    if c['disabled']:raise ValueError('disabled case')
                    for a in c['actions']:
                        dest=re.search('「(.+)」',a.get('human',''))
                        if a['disabled'] or not dest:raise ValueError('unknown target '+str(a))
                        uid=w['name'][w['name'].index('w_'):]
                        actual[(k,uid)]=dest[1]
    if expected!=actual or len(actual)!=counts['actions']:
        bad=[(i,expected.get(i),actual.get(i)) for i in expected.keys()|actual.keys() if expected.get(i)!=actual.get(i)]
        raise ValueError('native link mismatch '+str(bad[:6]))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),revision=g.rev,counts=counts,matched=len(actual),fileFormat=report['format'])
