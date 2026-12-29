"""Read the delivered RP9 back and verify every link, not just its existence."""
import hashlib, subprocess, os, json, re
from pathlib import Path
from engine.model import atomic, digest
from engine.export import fit, glyph

def compiler_env(scratch=None):
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('AXURE_')}
    env['PYTHONUTF8'] = '1'
    if scratch:
        # The optional converter can discover a desktop installation or a saved
        # template. Direct its lookup to a private directory for file-only output.
        for key in ('APPDATA','HOME','TMPDIR','TEMP','TMP'):
            env[key] = str(scratch)
        for version in (9,11):
            env[f'AXURE_APP_RP{version}'] = str(scratch/'unavailable')
            env[f'AXURE_DEFAULT_SETTINGS_RP{version}'] = str(scratch/'empty')
            if Path(f'/tmp/axure-rp{version}-blank.rp').exists():
                raise RuntimeError('external template fallback detected, use RP1 export')
    return env

def native_compiler():
    entry=Path(os.environ.get('PROTO_RP_COMPILER') or '').resolve()
    if not entry.is_file():raise RuntimeError('set PROTO_RP_COMPILER to the external RP compiler entry point')
    return entry

def widget_id(page, name):
    return 'w_'+name.replace('.','_')[:28]+'_'+digest([page,name])[:10]

def inspect_native(target):
    path=Path(target).resolve()
    reader=native_compiler().with_name('rp-read.mjs')
    result=subprocess.run(['node',str(reader),str(path),'--json'],env=compiler_env(),capture_output=True,check=True,timeout=120)
    return json.loads(result.stdout)

def verify_native(g,target):
    path=Path(target).resolve()
    report=inspect_native(path)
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

def rp1(g,directory):
    directory=Path(directory);directory.mkdir(exist_ok=True,parents=True)
    assets=directory/'assets';assets.mkdir(exist_ok=True)
    def q(v):return json.dumps(v,ensure_ascii=False)
    W,H=g.model.width,g.model.height
    lines=[f'rp/1 target=9 name={q(g.model.name)} domain=web']
    emitted=set()
    for k in g.order:
        lines+=[f'page #{k} [{W}x{H}] name={q(g.model.pages[k].title)}',f'  box #base_{k} [{W}x{H}] layout=stack fill="#FFFFFF"']
        for name,a in g.layers[k].items():
            typ={'text':'label','rect':'label','check':'checkbox','select':'droplist','icon':'image'}.get(a.kind,a.kind)
            uid=widget_id(k,name)
            text,s=fit(a)
            values=[typ,'#'+uid,f'[{a.w}x{a.h}]',f'x={a.x}',f'y={a.y}']
            if typ=='image':
                fn=a.icon+'-'+a.color[1:]+'.png'
                if fn not in emitted:
                    atomic(assets/fn,glyph(a.icon,a.color))
                    emitted.add(fn)
                values+=['src='+q('assets/'+fn)]
            else:
                if typ=='input':values+=['value='+q(a.label),'placeholder='+q(a.hint)]
                elif typ=='droplist':values+=['options='+json.dumps(a.options,ensure_ascii=False,separators=(',',':')),'selectedIndex=0']
                elif typ=='checkbox':values+=[q(text),'checked='+str(a.checked).lower()]
                else:values+=[q(text)]
                values+=['color='+q(a.color),f'fontSize={s}','fontWeight='+('700' if a.bold else '400')]
                if typ in ('label','button'):values+=['align='+a.align,'verticalAlignment=middle']
                if a.fill:values+=['fill='+q(a.fill)]
                if a.stroke:values+=['stroke='+q(a.stroke)]
                if a.radius:values+=[f'radius={a.radius}']
            if a.to:values+=['goto='+q(a.to)]
            lines.append('    '+' '.join(values))
    out=directory/'project.rp1';atomic(out,'\n'.join(lines)+'\n')
    return out

def native(g,directory):
    directory=Path(directory).resolve()
    entry=native_compiler()
    src=rp1(g,directory/'source')
    target=directory/'prototype.rp'
    args=['node',str(entry),'generate','--spec',str(src),'--out-dir',str(directory/'plan'),'--out-rp',str(target),'--backend','native','--skip-previews','--cache-dir',str(directory/'.cache')]
    cmd=subprocess.run(args,cwd=directory,capture_output=True,encoding='utf8',errors='replace',timeout=180,env=compiler_env(directory))
    if cmd.returncode or not target.is_file():
        for line in (cmd.stderr+'\n'+cmd.stdout).splitlines():
            if line.strip().startswith('{'):
                try:failures=json.loads(line).get('audit',{}).get('failures',[])
                except ValueError:continue
                if failures:raise RuntimeError(str(failures[:3]))
        raise RuntimeError((cmd.stderr or cmd.stdout)[:1500])
    counts = json.loads(cmd.stdout)['rpBuilt']['counts']
    if (counts['pages'] != len(g.order) or counts['interactions'] < g.summary()['links']
            or counts['problems'] or counts['danglingRefs']):
        raise ValueError('native verification failed '+str(counts))
    return target, verify_native(g, target)
