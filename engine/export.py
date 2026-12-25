from .verify import widget_id, native_compiler
from .model import Graph,Atom,dump,atomic,digest,serialize
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from PIL import Image,ImageColor
from pathlib import Path
from functools import lru_cache
from io import BytesIO
import json,subprocess,os,sys,re,shutil

ROOT=Path(__file__).resolve().parents[1]
@lru_cache(maxsize=256)
def glyph(name,color):
    base=Image.open(ROOT/'icons'/(name+'.png')).convert('RGBA')
    im=Image.new('RGBA',base.size,ImageColor.getrgb(color));im.putalpha(base.getchannel('A'))
    b=BytesIO();im.save(b,format='PNG')
    return b.getvalue()

@lru_cache(maxsize=1)
def fonts():
    for name,file in [('regular','msyh.ttc'),('bold','msyhbd.ttc')]:
        pdfmetrics.registerFont(TTFont(name,os.getenv('PROTO_FONT_'+name.upper(),str(Path(os.environ.get('WINDIR', 'C:/Windows'))/'Fonts'/file)),subfontIndex=0))

def fit(a):
    if a.kind in ['icon','rect']:return '',a.size
    fonts()
    label=a.label or (a.options[0] if a.options else a.hint)
    font='bold' if a.bold else 'regular'
    limit=a.w-({'input':18,'select':36,'check':24,'button':8}.get(a.kind,0))
    s=a.size
    while s>max(10,a.size-1) and pdfmetrics.stringWidth(label,font,s)>limit:s-=1
    if pdfmetrics.stringWidth(label,font,s)>limit:
        while label and pdfmetrics.stringWidth(label+'…',font,s)>limit:label=label[:-1]
        label+='…'
    return label,s

def subtract(r,cover):
    x,y,X,Y=r
    l,b,h,t=cover
    L,B,R,T=max(l,x),max(b,y),min(X,h),min(Y,t)
    if R<=L or T<=B:return [r]
    return [z for z in [(x,y,X,B),(x,T,X,Y),(x,B,L,T),(R,B,X,T)] if z[2]>z[0] and z[3]>z[1]]

def hitboxes(layers):
    # PDF readers disagree about overlapping link priority. Partition front-to-back.
    covers=[]
    for a in reversed(list(layers.values())):
        region=(a.x,a.y,a.x+a.w,a.y+a.h)
        if a.to:
            fragments=[region]
            for c in covers:
                if c[2]<=region[0] or c[3]<=region[1] or c[0]>=region[2] or c[1]>=region[3]:continue
                fragments=[x for r in fragments for x in subtract(r,c)]
            for r in fragments:yield a.to,r
        if a.to or a.fill or a.kind in ('input','check','select','button'):covers.append(region)

def pdf(g,out,only=None):
    fonts()
    W,H=g.model.width,g.model.height
    c=Canvas(str(out),pagesize=(W,H),pageCompression=1,invariant=1)
    c.setTitle(g.model.name);c.setAuthor('ProtoAgent')
    links=0;cuts=[]
    for k in ([only] if only else g.order):
        p=g.model.pages[k]
        c.bookmarkPage(k);c.addOutlineEntry(p.title,k)
        for id,a in g.layers[k].items():
            x,y,w,h=a.x,H-a.y-a.h,a.w,a.h
            if a.fill or a.stroke:
                if a.fill:c.setFillColor(HexColor(a.fill))
                if a.stroke:c.setStrokeColor(HexColor(a.stroke))
                c.setLineWidth(0.8);c.roundRect(x+.4,y+.4,w-.8,h-.8,min(a.radius,w/2,h/2),stroke=int(bool(a.stroke)),fill=int(bool(a.fill)))
            if a.kind=='icon':
                c.drawImage(ImageReader(BytesIO(glyph(a.icon,a.color))),x,y,w,h,mask='auto')
            if a.kind=='check':
                c.setStrokeColor(HexColor('#6387f6' if a.checked else '#cdd3df'))
                c.setFillColor(HexColor('#6387f6' if a.checked else '#ffffff'))
                c.roundRect(x,y+h/2-7,14,14,2,fill=1,stroke=1)
                if a.checked:
                    c.setStrokeColor(HexColor('#ffffff'));c.setLineWidth(1.5)
                    c.lines([(x+3,y+h/2,x+6,y+h/2-3),(x+6,y+h/2-3,x+11,y+h/2+3)])
            if a.kind=='select':
                c.drawImage(ImageReader(BytesIO(glyph('chevron-down','#788296'))),x+w-24,y+h/2-7,14,14,mask='auto')
            label,s=fit(a)
            if label:
                if label.endswith('…') and not (a.label or a.hint).endswith('…'):cuts.append(k+'/'+id)
                c.setFillColor(HexColor('#999faa' if a.hint and not a.label else a.color))
                c.setFont('bold' if a.bold else 'regular',s)
                baseline=y+h/2-s*.345
                if a.align=='center':c.drawCentredString(x+w/2,baseline,label)
                elif a.align=='right':c.drawRightString(x+w,baseline,label)
                else:c.drawString(x+{'input':10,'check':22,'select':10}.get(a.kind,0),baseline,label)
        if not only:
            for dest,(x,y,x1,y1) in hitboxes(g.layers[k]):
                c.linkRect('',dest,(x,H-y1,x1,H-y),relative=0,thickness=0);links+=1
        c.showPage()
    c.save()
    return {'links':links,'ellipsized':cuts}

def shot(g,out,page):
    if page not in g.layers:raise ValueError('unknown page')
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'preview.pdf';pdf(g,f,page)
        subprocess.run(['pdftoppm','-singlefile','-scale-to',str(g.model.width),'-png',str(f),str(out.with_suffix(''))],check=True)
    return str(out)

def rp1(g,directory):
    directory=Path(directory);directory.mkdir(exist_ok=True,parents=True)
    assets=directory/'assets';assets.mkdir(exist_ok=True)
    def q(v):return json.dumps(v,ensure_ascii=False)
    W,H=g.model.width,g.model.height
    lines=[f'rp/1 target=9 name={q(g.model.name)} domain=web theme=enterprise-light']
    for k in g.order:
        lines+=[f'page #{k} [{W}x{H}] name={q(g.model.pages[k].title)}',f'  box #base_{k} [{W}x{H}] layout=stack fill="#FFFFFF"']
        for name,a in g.layers[k].items():
            typ={'text':'label','rect':'label','check':'checkbox','select':'droplist','icon':'image'}.get(a.kind,a.kind)
            uid=widget_id(k,name)
            text,s=fit(a)
            values=[typ,'#'+uid,f'[{a.w}x{a.h}]',f'x={a.x}',f'y={a.y}']
            if typ=='image':
                fn=a.icon+'-'+a.color[1:]+'.png'
                if not (assets/fn).exists():atomic(assets/fn,glyph(a.icon,a.color))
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

def native(g,directory,compiler=None):
    directory=Path(directory).resolve()
    entry=native_compiler(compiler)
    src=rp1(g,directory/'source')
    target=directory/'prototype.rp'
    args=['node',str(entry),'generate','--spec',str(src),'--out-dir',str(directory/'plan'),'--out-rp',str(target),'--backend','native','--skip-previews','--cache-dir',str(directory.parent/'.cache')]
    cmd=subprocess.run(args,cwd=directory,capture_output=True,encoding='utf8',errors='replace',env={**os.environ,'PYTHONUTF8':'1'})
    atomic(directory/'compiler.log',cmd.stderr+'\n'+cmd.stdout)
    if cmd.returncode or not target.is_file():
        for line in (cmd.stderr+'\n'+cmd.stdout).splitlines():
            if line.strip().startswith('{'):
                try:failures=json.loads(line).get('audit',{}).get('failures',[])
                except ValueError:continue
                if failures:raise RuntimeError(str(failures[:3]))
        raise RuntimeError((cmd.stderr or cmd.stdout)[:1500])
    return str(target)
