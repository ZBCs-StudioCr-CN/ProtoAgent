"""Sketch document v146. Keep the component graph in the source project."""
import json
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from .export import glyph
from .model import Graph, atomic, digest, serialize


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'protoagent:sketch:' + name)).upper()


def color(value):
    r, g, b = bytes.fromhex(value[1:])
    return dict(_class='color', red=r/255, green=g/255, blue=b/255, alpha=1)


def paint(value, border=False):
    grad = {'_class':'gradient', 'gradientType':0, 'elipseLength':0,
            'from':'{0.5, 0}', 'to':'{0.5, 1}',
            'stops':[dict(_class='gradientStop',color=color(value),position=i) for i in (0,1)]}
    settings = dict(_class='graphicsContextSettings', blendMode=0, opacity=1)
    attrs = dict(position=1, thickness=1) if border else dict(
        noiseIndex=0, noiseIntensity=0, patternFillType=1, patternTileScale=1)
    return dict(_class='border' if border else 'fill', isEnabled=True, color=color(value),
                fillType=0, gradient=grad, contextSettings=settings, **attrs)


def layer(kind, key, name, x, y, w, h):
    options = dict(_class='exportOptions', exportFormats=[], includedLayerIds=[],
                   layerOptions=0, shouldTrim=False)
    frame = dict(_class='rect', constrainProportions=False, x=x, y=y, width=w, height=h)
    obj = dict(_class=kind, do_objectID=uid(key), frame=frame, name=name, nameIsFixed=True,
               booleanOperation=-1, exportOptions=options, isFixedToViewport=False,
               isFlippedHorizontal=False, isFlippedVertical=False, isLocked=False,
               isVisible=True, isTemplate=False, layerListExpandedType=1,
               resizingConstraint=63, resizingType=0, rotation=0, shouldBreakMaskChain=False)
    if kind in ('artboard','page','group'):
        obj.update(hasClickThrough=False, layers=[])
        if kind != 'group':
            ruler = dict(_class='rulerData', guides=[], base=0)
            obj.update(horizontalRulerData=ruler, verticalRulerData=ruler)
    else:
        obj['style'] = dict(_class='style', do_objectID=uid(key+'/style'), fills=[], borders=[],
            startMarkerType=0, endMarkerType=0, miterLimit=10, windingRule=1, innerShadows=[],
            borderOptions=dict(_class='borderOptions', isEnabled=True, dashPattern=[],
                               lineCapStyle=0, lineJoinStyle=0),
            colorControls=dict(_class='colorControls', isEnabled=False, brightness=0,
                               contrast=1, hue=0, saturation=1))
    return obj


def rectangle(key, x, y, w, h, radius, fill, stroke):
    obj = layer('rectangle',key,'底色',x,y,w,h)
    radius = min(radius,w/2,h/2)
    points = [dict(_class='curvePoint', cornerRadius=radius, cornerStyle=0,
                   curveFrom=p, curveTo=p, hasCurveFrom=False, hasCurveTo=False,
                   curveMode=1, point=p) for p in ('{0, 0}','{1, 0}','{1, 1}','{0, 1}')]
    obj.update(edited=False, fixedRadius=radius, hasConvertedToNewRoundCorners=True,
               isClosed=True, needsConvertionToNewRoundCorners=False,
               pointRadiusBehaviour=1, points=points)
    if fill:
        obj['style']['fills'].append(paint(fill))
    if stroke:
        obj['style']['borders'].append(paint(stroke,True))
    return obj


def label_of(a):
    return a.label or (a.options[0] if a.options else a.hint)


def text_layer(key, a):
    label = label_of(a)
    x = {'input':10,'check':22,'select':10}.get(a.kind,0) if a.align=='left' else 0
    obj = layer('text',key+'/text',label[:40],x,0,max(1,a.w-x),a.h)
    font = dict(name='MicrosoftYaHei-Bold' if a.bold else 'MicrosoftYaHei',size=a.size)
    attrs = dict(MSAttributedStringFontAttribute=dict(_class='fontDescriptor',attributes=font),
                 MSAttributedStringColorAttribute=color('#999FAA' if not a.label and a.hint else a.color),
                 paragraphStyle=dict(_class='paragraphStyle', alignment=['left','right','center'].index(a.align)))
    run = dict(_class='stringAttribute',location=0,length=len(label.encode('utf-16-le'))//2,
               attributes=attrs)
    obj.update(attributedString=dict(_class='attributedString',string=label,attributes=[run]),
               automaticallyDrawOnUnderlyingPath=False,dontSynchroniseWithSymbol=False,
               glyphBounds='{{0, 0}, {0, 0}}',lineSpacingBehaviour=2,textBehaviour=2)
    obj['style']['textStyle'] = dict(_class='textStyle',verticalAlignment=1,encodedAttributes=attrs)
    return obj


def widget(key, name, a, images):
    group = layer('group',key,name,a.x,a.y,a.w,a.h)
    children = group['layers']
    if a.fill or a.stroke or a.kind=='rect':
        children.append(rectangle(key+'/base',0,0,a.w,a.h,a.radius,a.fill,a.stroke))
    if a.kind=='check':
        children.append(rectangle(key+'/box',0,(a.h-14)/2,14,14,3,
                                  '#6387F6' if a.checked else '#FFFFFF','#CDD3DF'))
    if a.kind in ('icon','select') or (a.kind=='check' and a.checked):
        icon = {'check':'check','select':'chevron-down'}.get(a.kind,a.icon)
        tint = '#FFFFFF' if a.kind=='check' else a.color
        ref = 'images/'+uid(icon+tint)+'.png'
        images[ref] = glyph(icon,tint)
        x = a.w-24 if a.kind=='select' else 0
        obj = layer('bitmap',key+'/image',icon,x,0,a.w,a.h) if a.kind=='icon' else layer(
            'bitmap',key+'/image',icon,x,(a.h-14)/2,14,14)
        obj.update(image=dict(_class='MSJSONFileReference',_ref_class='MSImageData',_ref=ref),
                   clippingMask='{{0, 0}, {1, 1}}',fillReplacesImage=False,intendedDPI=72)
        children.append(obj)
    if a.kind not in ('icon','rect') and label_of(a):
        children.append(text_layer(key,a))
    if a.to:
        group['flow'] = dict(_class='MSImmutableFlowConnection',animationType=0,
                             destinationArtboardID=uid('board/'+a.to))
    return group

def group_instances(items, pid, prefix=''):
    """Keep the source drawing order and make component instances movable as units."""
    from itertools import groupby
    for key, members in groupby(items,lambda item:item['name'][len(prefix):].split('.')[0]):
        name = prefix+key
        layers = list(members)
        if layers[0]['name']==name:
            yield layers[0]
            continue
        children = list(group_instances(layers,pid,name+'.'))
        frames = [child['frame'] for child in children]
        x,y = min(f['x'] for f in frames),min(f['y'] for f in frames)
        w = max(f['width']+f['x'] for f in frames)-x
        h = max(f['height']+f['y'] for f in frames)-y
        obj = layer('group',pid+'/instance/'+name,name,x,y,w,h)
        for f in frames:
            f['x'] -= x
            f['y'] -= y
        obj.update(layers=children,hasClickThrough=True)
        yield obj


def write_sketch(g, target):
    w,h = g.model.width,g.model.height
    page = layer('page','page',g.model.name,0,0,0,0)
    page['userInfo'] = {'org.protoagent': {'revision':g.rev}}
    images, boards = {}, {}
    for index,pid in enumerate(g.order):
        board = layer('artboard','board/'+pid,g.model.pages[pid].title,
                      (index%4)*(w+100),(index//4)*(h+100),w,h)
        board.update(backgroundColor=color('#FFFFFF'),hasBackgroundColor=True,
                     includeBackgroundColorInExport=True,isFlowHome=pid==g.model.start,resizesContent=False)
        for name,a in g.layers[pid].items():
            board['layers'].append(widget(pid+'/'+name,name,a,images))
        board['layers'] = list(group_instances(board['layers'],pid))
        boards[board['do_objectID']] = {'name':board['name']}
        page['layers'].append(board)
    page_id = page['do_objectID']
    ref = 'pages/'+page_id
    assets = dict(_class='assetCollection',do_objectID=uid('assets'),colorAssets=[],gradientAssets=[],
                  images=[],colors=[],gradients=[],exportPresets=[])
    doc = dict(_class='document',do_objectID=uid('document'),assets=assets,colorSpace=1,
               currentPageIndex=0,foreignLayerStyles=[],foreignSymbols=[],foreignTextStyles=[],
               layerStyles=dict(_class='sharedStyleContainer',do_objectID=uid('styles'),objects=[]),
               layerTextStyles=dict(_class='sharedTextStyleContainer',do_objectID=uid('textstyles'),objects=[]),
               pages=[dict(_class='MSJSONFileReference',_ref_class='MSImmutablePage',_ref=ref)],
               perDocumentLibraries=[])
    version = dict(commit='ProtoAgent',version=146,compatibilityVersion=99,
                   app='com.bohemiancoding.sketch3',variant='NONAPPSTORE',appVersion='100',build=0)
    meta = dict(**version,autosaved=0,created=version,saveHistory=[],
                pagesAndArtboards={page_id:dict(name=page['name'],artboards=boards)})
    files = {'document':doc,'meta':meta,'user':dict(document=dict(pageListHeight=110,pageListCollapsed=0)),ref:page}
    buf = BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,obj in files.items():
            archive.writestr(name+'.json',serialize(obj))
        for name,data in images.items():
            archive.writestr(name,data)
    atomic(target,buf.getvalue())
    return target


def pages(file):
    # Read JSON members only. No extraction, file references or scripts are executed.
    with zipfile.ZipFile(file) as archive:
        entries = archive.infolist()
        if len(entries)>10000 or len(set(archive.namelist())) != len(entries):
            raise ValueError('duplicate or excessive Sketch entries')
        budget = 64*1024*1024
        def load(name):
            nonlocal budget
            budget -= archive.getinfo(name).file_size
            if budget < 0:
                raise ValueError('Sketch JSON exceeds 64 MiB')
            return json.loads(archive.read(name))
        return [load(p['_ref']+'.json') for p in load('document.json')['pages']]


def walk(layers, x=0, y=0):
    for layer in layers:
        f = layer['frame']
        left, top = x+f['x'], y+f['y']
        yield layer,left,top
        if layer['_class']=='group':
            yield from walk(layer['layers'],left,top)


def inspect_sketch(file):
    from collections import Counter
    result = []
    data = pages(file)
    symbols = {m['symbolID']:m['name'] for p in data for m in p['layers'] if m['_class']=='symbolMaster'}
    for board in (b for p in data for b in p['layers'] if b['_class']=='artboard'):
        counts, colors, fonts, groups = Counter(), Counter(), Counter(), Counter()
        instances = Counter()
        for obj,_,_ in walk(board['layers']):
            kind = obj['_class']
            counts[kind] += 1
            if kind=='group':
                groups[obj['name']] += 1
            if kind=='symbolInstance':
                instances[obj['symbolID']] += 1
            for paint in obj.get('style',{}).get('fills',[]):
                if paint['isEnabled'] and paint['fillType']==0:
                    colors[hex_color(paint['color'])] += 1
            if kind=='text':
                for run in obj['attributedString']['attributes']:
                    attrs = run['attributes']
                    font = attrs['MSAttributedStringFontAttribute']['attributes']
                    fonts[f"{font['name']} {font['size']}"] += 1
                    if 'MSAttributedStringColorAttribute' in attrs:
                        colors[hex_color(attrs['MSAttributedStringColorAttribute'])] += 1
        result.append(dict(id=board['do_objectID'],name=board['name'],frame=board['frame'],
                           layers=dict(counts),colors=dict(colors.most_common(20)),
                           symbols=[dict(id=k,name=symbols.get(k),uses=v) for k,v in instances.most_common()],
                           fonts=dict(fonts.most_common(20)),
                           repeatedGroups={k:n for k,n in groups.most_common(20) if n>1}))
    return dict(artboards=result)


def hex_color(c):
    return '#' + ''.join(f'{round(255*c[k]):02X}' for k in ('red','green','blue'))


def import_board(file, board_id):
    """Map one external artboard to a v1 draft. Keep local symbol instances."""
    data = pages(file)
    masters = {m['symbolID']:m for p in data for m in p['layers'] if m['_class']=='symbolMaster'}
    matches = [b for p in data for b in p['layers'] if b['_class']=='artboard' and b['do_objectID']==board_id]
    if len(matches)!=1:
        raise ValueError('choose one artboard ID from sketch-inspect')
    board = matches[0]
    width,height = (round(board['frame'][key]) for key in ('width','height'))
    nodes, tokens, issues = {}, {}, []
    components = {}
    budget = 20000

    def token(c):
        value = hex_color(c)
        name = 'color_'+value[1:]
        tokens[name] = value
        return '~'+name

    def visit(items, x, y, depth, dest, origin, overrides, stack):
        nonlocal budget
        if depth > 32:
            raise ValueError('too many nested groups')
        for obj in items:
            budget -= 1
            if budget<0:
                raise ValueError('too many expanded layers')
            ident = obj['do_objectID']
            key = 'n'+uid(ident).replace('-','')
            if key in dest:
                raise ValueError('duplicate layer ID')
            def note(reason):
                issues.append(dict(id=ident,reason=reason))
            if not obj.get('isVisible',True):
                note('hidden')
                continue
            kind,frame = obj['_class'],obj['frame']
            left,top = x+frame['x'],y+frame['y']
            if obj.get('flow'):
                note('navigation omitted in single-board import')
            if obj.get('rotation') or obj.get('isFlippedHorizontal') or obj.get('isFlippedVertical'):
                note('transform omitted')
            style = obj.get('style',{})
            if style.get('shadows') or style.get('innerShadows') or obj.get('hasClippingMask') or style.get('contextSettings',{}).get('opacity',1)!=1:
                note('effects, mask or opacity simplified')
            if kind=='group':
                visit(obj['layers'],left,top,depth+1,dest,origin,overrides,stack)
                continue
            if kind=='symbolInstance':
                symbol = overrides.get(ident+'_symbolID',obj['symbolID'])
                master = masters.get(symbol)
                if not master or symbol in stack or len(stack)>=16:
                    note('missing, recursive or deeply nested symbol')
                    continue
                if any(frame[k]!=master['frame'][k] for k in ('width','height')):
                    note('resized symbol uses original dimensions')
                local = {v['overrideName']:v['value'] for v in obj.get('overrideValues',[])}
                local.update({k[len(ident)+1:]:v for k,v in overrides.items() if k.startswith(ident+'/')})
                if any(not k.endswith(('_stringValue','_symbolID')) for k in local):
                    note('only text and symbol overrides supported')
                children = {}
                visit(master['layers'],0,0,depth+1,children,
                      (origin[0]+round(left),origin[1]+round(top)),local,stack+(symbol,))
                if not children:
                    note('symbol has no supported layers')
                    continue
                # Lift text through nested instances so two uses can have distinct captions.
                args = {}
                for child in children.values():
                    fields = child['args'] if 'use' in child else child
                    for field in list(fields) if 'use' in child else ('label',):
                        if field in fields:
                            param = 'text'+str(len(args)+1)
                            args[param],fields[field] = fields[field],'$'+param
                name = 'Symbol_'+digest([symbol,children])
                components[name] = dict(params=list(args),nodes=children)
                dest[key] = dict(use=name,args=args,x=round(left),y=round(top))
                continue
            if kind not in ('rectangle','text','oval'):
                note('unsupported '+kind)
                continue
            w,h = round(frame['width']),round(frame['height'])
            px,py = round(left),round(top)
            ax,ay = origin[0]+px,origin[1]+py
            if min(w,h)<1 or min(ax,ay)<0 or ax+w>width or ay+h>height or max(w,h)>5000:
                note('outside bounds or unsupported size')
                continue
            atom = dict(x=px,y=py,w=w,h=h)
            if kind=='text':
                data = dict(obj['attributedString'])
                data['string'] = overrides.get(ident+'_stringValue',data['string'])
                runs = data['attributes']
                if not runs or not data['string'] or data['string'].startswith(('~','$','=')) or len(data['string'])>800:
                    note('unsupported text')
                    continue
                if len(runs)>1 or '\n' in data['string']:
                    note('flattened rich or multiline text')
                attrs = runs[0]['attributes']
                font = attrs['MSAttributedStringFontAttribute']['attributes']
                align = attrs.get('paragraphStyle',{}).get('alignment',0)
                atom.update(kind='text',label=' '.join(data['string'].splitlines()),
                            bold='bold' in font['name'].lower(),size=max(1,round(font['size'])),
                            align={1:'right',2:'center'}.get(align,'left'))
                if 'MSAttributedStringColorAttribute' in attrs:
                    atom['color'] = token(attrs['MSAttributedStringColorAttribute'])
            else:
                atom.update(kind='rect',radius=min(w,h)//2 if kind=='oval' else round(obj.get('fixedRadius',0)))
                for key,field in [('fills','fill'),('borders','stroke')]:
                    paints = [p for p in style.get(key,[]) if p['isEnabled']]
                    if not paints:
                        continue
                    paint = paints[-1]
                    if len(paints)>1 or paint['fillType']!=0 or paint['color']['alpha']!=1:
                        note('paint simplified')
                    if paint['fillType']==0 and paint['color']['alpha']>0:
                        atom[field] = token(paint['color'])
                if not ('fill' in atom or 'stroke' in atom):
                    note('no supported paint')
                    continue
            dest[key] = atom

    if board.get('hasBackgroundColor'):
        nodes['background'] = dict(kind='rect',x=0,y=0,w=width,h=height,fill=token(board['backgroundColor']))
    visit(board['layers'],0,0,0,nodes,(0,0),{},())
    if not set(nodes)-{'background'}:
        raise ValueError('no supported visible layers')
    raw = dict(version=1,name=board['name'],width=width,height=height,start='main',tokens=tokens,components=components,
               pages={'main':dict(title=board['name'],evidence='Sketch artboard '+board_id,nodes=nodes)})
    return Graph(raw),issues


def label_pointer(g, pid, name):
    nodes = g.raw['pages'][pid]['nodes']
    prefix = '/pages/'+pid+'/nodes/'
    args = {}
    for ident in name.split('.'):
        path = prefix+ident
        raw = nodes[ident]
        if 'use' not in raw:
            value = raw.get('label','')
            return args.get(value[1:]) if value.startswith('$') else path+'/label'
        args = {k:args.get(v[1:]) if isinstance(v,str) and v.startswith('$') else path+'/args/'+k
                for k,v in raw.get('args',{}).items()}
        prefix = '/components/'+raw['use']+'/nodes/'
        nodes = g.raw['components'][raw['use']]['nodes']


def text_patch(g, file):
    """Propose only text changes, resolving IDs against the trusted project."""
    data = pages(file)
    if len(data)!=1 or data[0].get('userInfo',{}).get('org.protoagent',{}).get('revision')!=g.rev:
        raise ValueError('missing source revision or revision conflict')
    actual = {}
    for board in data[0]['layers']:
        for obj,_,_ in walk(board.get('layers',[])):
            if obj['_class']=='text':
                key = obj['do_objectID']
                if key in actual:
                    raise ValueError('ambiguous text ID')
                actual[key] = obj['attributedString']['string']
    seen, changes = {}, []
    for pid,nodes in g.layers.items():
        for name,a in nodes.items():
            if a.kind in ('rect','icon') or not label_of(a):
                continue
            key = uid(pid+'/'+name+'/text')
            if key not in actual:
                raise ValueError('missing text: '+pid+'/'+name)
            value = actual.pop(key)
            pointer = label_pointer(g,pid,name)
            if not a.label and value == label_of(a):
                continue
            if pointer in seen and seen[pointer]!=value:
                raise ValueError('conflicting edits to shared text: '+pointer)
            seen[pointer] = value
            if value==label_of(a):
                continue
            if not a.label or not value.strip() or value.startswith(('$','~')) or len(value.splitlines())!=1 or '\n' in value or '\r' in value:
                raise ValueError('unsupported label: '+name)
            changes.append((pointer,a.label,value))
    if actual:
        raise ValueError('unmapped text layers')
    ops = []
    for pointer,old,value in dict.fromkeys(changes):
        ops.extend([dict(op='test',path=pointer,value=old),dict(op='replace',path=pointer,value=value)])
    if not ops:
        return dict(expected=g.rev,operations=[],affected=[])
    import jsonpatch
    candidate = Graph(jsonpatch.apply_patch(g.raw,ops))
    return dict(expected=g.rev,operations=ops,affected=g.diff(candidate)['affected'])
