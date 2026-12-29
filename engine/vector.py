"""Editable text and shapes per artboard. SVG keeps route IDs as data, without scripts."""
import base64
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET
from .export import glyph,fit
from .model import atomic

def svg(g,folder,only=None):
    @lru_cache(maxsize=256)
    def image(name,color):
        return base64.b64encode(glyph(name,color)).decode()
    if only and only not in g.layers:raise ValueError('unknown page')
    for k in [only] if only else g.order:
        root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(g.model.width),height=str(g.model.height),viewBox=f'0 0 {g.model.width} {g.model.height}')
        ET.SubElement(root,'title').text=g.model.pages[k].title
        ET.SubElement(root,'rect',width='100%',height='100%',fill='#ffffff')
        for i,a in g.layers[k].items():
            attrs={'id':i,'transform':f'translate({a.x} {a.y})'}
            if a.to:attrs['data-target']=a.to
            if a.event:attrs['data-event']=a.event
            node=ET.SubElement(root,'g',attrs)
            w,h=str(a.w),str(a.h)
            if a.fill or a.stroke:ET.SubElement(node,'rect',width=w,height=h,rx=str(a.radius),fill=a.fill or 'none',stroke=a.stroke or 'none')
            if a.kind=='check':
                ET.SubElement(node,'rect',x='0',y=str(a.h/2-7),width='14',height='14',rx='3',fill=(a.controlColor or a.color) if a.checked else 'white',stroke=a.controlColor or a.color)
                if a.checked:ET.SubElement(node,'path',d=f'M3 {a.h/2} l3 3 5 -6',stroke='white',fill='none')
            if a.kind in ('icon','select'):
                ico=a.kind=='icon'
                b64=image(a.icon if ico else 'chevron-down',a.color if ico else a.controlColor or a.color)
                ET.SubElement(node,'image',{'x':'0' if ico else str(a.w-24),'y':'0' if ico else str(a.h/2-7),'width':w if ico else '14','height':h if ico else '14','{http://www.w3.org/1999/xlink}href':'data:image/png;base64,'+b64})
            label,size=fit(a)
            if label:
                x={'center':a.w/2,'right':a.w}.get(a.align,{'input':10,'check':22,'select':10}.get(a.kind,0))
                ET.SubElement(node,'text',{'x':str(x),'y':str(a.h/2+size*.345),'font-family':'Microsoft YaHei, sans-serif','font-weight':'700' if a.bold else '400','font-size':str(size),'text-anchor':dict(left='start',center='middle',right='end')[a.align],'fill':(a.hintColor or a.color) if a.hint and not a.label else a.color,'{http://www.w3.org/XML/1998/namespace}space':'preserve'}).text=label
        out=Path(folder)/(k+'.svg')
        atomic(out,ET.tostring(root,encoding='utf-8',xml_declaration=True))
    return out if only else Path(folder)
