"""Offline construction instructions for an agent. This is not a binary .fig file."""
from engine.export import glyph
from engine.model import dump


def paint(value):
    return {'type':'SOLID', 'color':{k:int(value[i:i+2],16)/255 for k,i in zip('rgb',(1,3,5))}}


def write_recipe(graph, folder, revision):
    frames = []
    for page in graph.order:
        children = []
        for name, a in graph.layers[page].items():
            node = dict(name=name, role=a.kind, x=a.x, y=a.y, width=a.w, height=a.h,
                        cornerRadius=a.radius, fills=[paint(a.fill)] if a.fill else [],
                        strokes=[paint(a.stroke)] if a.stroke else [],
                        create='createRectangle' if a.kind in ('icon','rect') and not a.text else 'createFrame')
            if a.kind=='icon':
                asset = f'assets/{a.icon}-{a.color[1:]}.png'
                path = folder/asset
                if not path.is_file():
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(glyph(a.icon,a.color))
                node['imageFill'] = asset
            if a.text:
                color = a.hintColor if a.kind=='input' and not a.label and a.hintColor else a.color
                node['text'] = dict(create='createText', characters=a.text, fontSize=a.size,
                                    fontWeight=700 if a.bold else 400, fills=[paint(color)],
                                    textAlignHorizontal=a.align.upper(), textAlignVertical='CENTER')
            if a.kind in ('input','select','check'):
                node['control'] = dict(bind=a.bind or name, checked=a.checked, options=a.options,
                                       hint=a.hint, color=a.controlColor or a.color)
            if a.to:
                node['onClick'] = dict(action='NAVIGATE', destinationFrame=a.to)
            if a.event:
                node['event'] = a.event
            children.append(node)
        frames.append(dict(create='createFrame', id=page, name=graph.model.pages[page].title,
                           width=graph.model.width, height=graph.model.height,
                           sourceNodes=graph.raw['pages'][page]['nodes'], children=children))
    target = folder/'figma.recipe.json'
    dump(target,dict(format='ProtoAgent.figma.recipe/1', sourceRevision=revision,
                     start=graph.model.start, frames=frames, tokens=graph.model.tokens,
                     fontFamily='Microsoft YaHei', components=graph.raw.get('components',{}),
                     events=graph.model.events, flows=graph.model.flows))
    return target
