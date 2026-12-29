import unittest,sys,tempfile,asyncio
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from engine.delivery import deliver
from engine.model import Graph,read,update
from engine.export import hitboxes
from proto import init,ROOT,export

class Tests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.p=Path(td.name)/'project.json'
        self.rev=init(self.p)['revision']
    def test_init_no_overwrite(self):
        with self.assertRaises(FileExistsError):init(self.p)

    def test_only_local_formats(self):
        from engine.delivery import FORMATS
        self.assertEqual(set(FORMATS),{'pdf','svg','dev'})
        out=self.p.parent/'invalid'
        with self.assertRaises(ValueError):
            export(Graph(read(self.p)),out,'external')
        self.assertFalse(out.exists())

    def test_delivery_revision_and_scope(self):
        target=self.p.parent/'result'
        edit=[dict(op='replace',path='/pages/home/nodes/name/label',value='新名称')]
        for rev,scope in [('old',['home']),(self.rev,None),(self.rev,['details'])]:
            with self.assertRaises(ValueError):
                deliver(self.p,target,changes=edit,expected=rev,allowed_pages=scope)
        with self.assertRaises(ValueError):
            deliver(self.p,target,formats=['../other'])
        self.assertFalse(target.exists())
        self.assertEqual(Graph(read(self.p)).rev,self.rev)

    def test_portrait_reuses_content_and_tracks_layout_scope(self):
        from engine.delivery import player_data
        raw=read(self.p)
        raw['portrait']=dict(width=420,height=740,pages={'home':{'name':{'w':300}}},
                             components={'Go':{'press':{'w':250}}})
        g=Graph(raw)
        self.assertEqual(g.resolve('details','back.press')['portrait']['w'],250)
        self.assertNotIn('field',player_data(g)['portrait']['pages']['home'][1])
        def edit(path,value):
            return g.patched([dict(op='replace',path=path,value=value)])
        named=edit('/pages/home/nodes/name/label','更新')
        self.assertEqual(named.portrait.layers['home']['name'].label,'更新')
        self.assertEqual(g.diff(named)['affected'],['home'])
        resized=edit('/portrait/components/Go/press/w',200)
        self.assertEqual(g.diff(resized)['affected'],['details','home'])
        with self.assertRaisesRegex(ValueError,'unexpected change'):
            g.diff(resized,['home'])
        for bad in ({'label':'替换'},{'to':'home'},{'w':500}):
            with self.assertRaises(ValueError):
                edit('/portrait/pages/home/name',bad)
        self.assertEqual(g.portrait.layers['home']['name'].w,300)
    def test_delivery_patch_copy(self):
        original=self.p.read_bytes()
        edits=[dict(op='replace',path='/pages/home/nodes/open/args/caption',value='查看介绍')]
        with self.assertRaises(ValueError):
            deliver(self.p,changes={'notes':[]},expected=self.rev,allowed_pages=['home'])
        def verify(graph,html,cover):
            self.assertEqual(graph.layers['home']['open.press'].label,'查看介绍')
            html.write_bytes(b'page')
            cover.write_bytes(b'image')
            folder = cover.parent/'screenshots'/'cover'
            folder.mkdir(parents=True)
            for index, page in enumerate(graph.order):
                (folder/f'{index:04}-{page}.png').write_bytes(b'image')
            return dict(pages=2,flows=1,clicks=2)
        with patch('engine.delivery.export'), patch('engine.journeys.verify_presentation',verify):
            result=deliver(self.p,changes=edits,expected=self.rev,allowed_pages=['home'])
        self.assertEqual(result['affected'],['home'])
        self.assertNotIn('notes',result)
        from engine.handoff import read_spec
        import json
        self.assertEqual(read_spec(result['handoff']),read(result['project']))
        with ZipFile(result['handoff']) as archive:
            meta=json.loads(archive.read('handoff.json'))
            self.assertEqual(meta['revision'],result['revision'])
            self.assertEqual(meta['flows'],read(self.p)['flows'])
            pages=meta['layouts']['main']['pages']
            nodes=json.loads(archive.read(pages['home']['layers']))
            self.assertEqual(nodes[-1]['label'],'查看介绍')
            self.assertEqual(nodes[-1]['to'],'details')
            self.assertIn(nodes[0]['asset'],archive.namelist())
            self.assertNotIn('index.html',archive.namelist())
            self.assertEqual(archive.read(pages['details']['screenshot']),b'image')
            bad=self.p.parent/'bad.zip'
            with ZipFile(bad,'w') as changed:
                for name in archive.namelist():
                    changed.writestr(name,b'{}' if name=='project.json' else archive.read(name))
        with self.assertRaisesRegex(ValueError,'checksum mismatch'):
            read_spec(bad)
        self.assertEqual(Graph(read(result['project'])).rev,result['revision'])
        self.assertEqual(self.p.read_bytes(),original)
        with ZipFile(result['bundle']) as bundle:
            self.assertEqual(set(bundle.namelist()),{'project.json','index.html','cover.png'})
            self.assertNotIn(b'private comment',bundle.read('project.json'))
        with self.assertRaises(FileExistsError):
            deliver(self.p,Path(result['file']).parent)

    def test_delivery_failure_and_concurrent_change(self):
        out=self.p.parent/'result'
        with patch('engine.delivery.export'),patch('engine.journeys.verify_presentation') as verify:
            verify.side_effect=ValueError('blocked link')
            with self.assertRaisesRegex(ValueError,'blocked link'):
                deliver(self.p,out)
            self.assertFalse(out.exists())
            def edit(graph,html,cover):
                update(self.p,[dict(op='replace',path='/name',value='New')],self.rev)
            verify.side_effect=edit
            with self.assertRaisesRegex(ValueError,'revision conflict'):
                deliver(self.p,out)
        self.assertFalse(out.exists())
        self.assertEqual(read(self.p)['name'],'New')

    def test_material_transfer(self):
        from engine.materials import place
        from engine.model import dump
        src=self.p.with_name('source.json')
        source=Graph(read(self.p)).patched(read(ROOT/'example/nav-card.json'))
        dump(src,source.raw)
        target=read(self.p)
        target['components']={}
        target.pop('tokens')
        for k,other in [('home','details'),('details','home')]:
            target['pages'][k]['nodes']={'next':dict(kind='button',label='切换',x=5,y=5,w=80,h=40,to=other)}
        dump(self.p,target)
        base=Graph(target)
        slot=dict(use='NavCard',x=20,y=100,args=dict(title='摄影',caption='查看',target='details'))
        def use(rev=source.rev,dry=True):
            return place(self.p,src,rev,'home','course',slot,base.rev,dry)
        with self.assertRaisesRegex(ValueError,'source revision conflict'):
            use('old')
        r=use()
        self.assertEqual(r['components'],['NavCard','Go'])
        self.assertEqual(r['tokens'],['accent'])
        self.assertEqual(read(self.p),target)
        self.assertEqual(use(dry=False)['after'],r['after'])
        src.unlink()
        g=Graph(read(self.p))
        self.assertEqual(g.resolve('home','course.action.press')['labelPath'],'/pages/home/nodes/course/args/caption')
        self.assertEqual(g.find('摄影')['matches'][0]['node'],'course.title')
        self.assertEqual(g.diff(base)['affected'],['home'])

    def test_material_conflict(self):
        from engine.materials import place
        from engine.model import dump
        src=self.p.with_name('other.json')
        raw=read(self.p)
        raw['tokens']['accent']='#111111'
        dump(src,raw)
        instance=raw['pages']['home']['nodes']['open']
        for node,error in [('open','existing node'),('extra','conflicting tokens')]:
            with self.assertRaisesRegex(ValueError,error):
                place(self.p,src,Graph(raw).rev,'home',node,instance,self.rev,False)
        self.assertEqual(Graph(read(self.p)).rev,self.rev)

    def test_incremental_validation(self):
        import jsonpatch
        g=Graph(read(self.p))
        for path,value in [('/pages/home/nodes/name/label','课程'),('/components/Go/nodes/press/size',18),
                           ('/tokens/accent','#101010'),('/pages/home/title','课程中心')]:
            ops=[dict(op='add',path=path,value=value)]
            full=Graph(jsonpatch.apply_patch(g.raw,ops))
            candidate=g.patched(ops)
            self.assertEqual(full.manifest(),candidate.manifest())
            self.assertEqual(g.diff(full),g.diff(candidate))
            self.assertEqual(full.dev(),candidate.dev())
            self.assertEqual(g.raw,read(self.p))
        with self.assertRaises(ValueError):
            g.patched([dict(op='remove',path='/pages/details')])

    def test_session_scope_and_external_rewrite(self):
        from engine.session import ArtboardSession
        import os
        session=ArtboardSession(self.p)
        g=session()
        ops=[dict(op='replace',path='/pages/home/nodes/name/label',value='课程')]
        update(self.p,ops,g.rev,['home'],dry=True,session=session)
        with self.assertRaisesRegex(ValueError,'unexpected change'):
            update(self.p,ops,g.rev,['details'],session=session)
        stat=self.p.stat()
        self.p.write_bytes(self.p.read_bytes().replace('首页'.encode(),'主页'.encode()))
        os.utime(self.p,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        self.assertEqual(session().layers['home']['name'].label,'主页')
        with self.assertRaisesRegex(ValueError,'revision conflict'):
            update(self.p,ops,g.rev,['home'],session=session)

    def test_spec_is_not_restyled(self):
        from engine.delivery import player_data
        from PIL import Image
        spec=dict(version=1,name='体验',width=540,height=280,start='one',
                  tokens={'ink':'#A03519'},pages={'one':dict(title='原文',
                  nodes={'line':dict(kind='text',label='保留标点。',x=0,y=0,w=200,h=32,color='~ink')})},
                  portrait=dict(width=280,height=540))
        p=self.p.parent/'custom'/'project.json'
        result=init(p,spec)
        self.assertEqual(read(p),spec)
        self.assertEqual(player_data(Graph(read(p)))['pages']['one'][0]['color'],'#A03519')
        for side,size in [('main',(540,280)),('portrait',(280,540))]:
            with Image.open(result['screenshots'][side]['one']) as img:
                self.assertEqual(img.size,size)
        bad=p.with_name('bad.json')
        with self.assertRaises(ValueError):
            init(bad,{**spec,'start':'absent'})
        self.assertFalse(bad.exists())

    def test_external_component(self):
        from engine.materials import import_block
        data=read(ROOT/'example/component.json')
        def invoke(item,dry=True):
            return import_block(self.p,item,'home','imported',self.rev,dry)
        change=invoke(data)
        self.assertEqual(change['affected'],['home'])
        self.assertNotIn('screenshots',change)
        for extra in [dict(script='run()'),dict(tokens={})]:
            with self.assertRaises(ValueError):invoke({**data,**extra})
        with patch('engine.export.render_png',side_effect=RuntimeError('no renderer')):
            with self.assertRaises(RuntimeError):invoke(data,False)
        self.assertEqual(Graph(read(self.p)).rev,self.rev)
        done=invoke(data,False)
        self.assertEqual(change['after'],done['after'])
        self.assertTrue(Path(done['screenshots']['main']['home']).is_file())
        self.assertEqual(Graph(read(self.p)).layers['home']['imported.link'].color,'#222222')

    def test_session_preview_follows_page(self):
        from engine import export as renderer
        from engine.session import ArtboardSession
        from unittest.mock import patch
        session=ArtboardSession(self.p)
        with patch.object(renderer,'render_png',side_effect=[b'home',b'details-shot',b'home-shot',b'new']) as draw:
            self.assertEqual(session.preview('home',renderer),b'home')
            for page,text,expected in [('details','改详情',b'home'),('home','改首页',b'new')]:
                ops=[dict(op='replace',path='/pages/'+page+'/title',value=text)]
                update(self.p,ops,session().rev,[page],session=session)
                self.assertEqual(session.preview('home',renderer),expected)
            self.assertEqual([call.args[1] for call in draw.call_args_list],['home','details','home','home'])
    def test_changes(self):
        ops=[dict(op="replace",path="/tokens/accent",value="#000000")]
        self.assertEqual(update(self.p,ops,self.rev,dry=True)['affected'],['details','home'])
        with self.assertRaisesRegex(ValueError,"unexpected change"):update(self.p,ops,self.rev,['home'])
        result=update(self.p,[dict(op='replace',path='/pages/home/nodes/name/label',value='测试')],self.rev,['home'])
        self.assertEqual(result['affected'],['home'])
        self.assertTrue((self.p.parent/'.history'/(self.rev+'.json')).is_file())
        with self.assertRaisesRegex(ValueError,'revision conflict'):update(self.p,ops,self.rev)
    def test_reject_broken(self):
        for path,v in [('/pages/home/nodes/name/to','bad'),('/pages/home/nodes/logo/icon','missing'),('/pages/home/nodes/logo/x',-8),('/flows/roundtrip',['details','details']),('/pages/details/nodes/back/args/target','details'),('/components/Go/nodes/press',{'use':'Go','args':{'caption':'Go','target':'home'}})]:
            with self.assertRaises(ValueError):update(self.p,[dict(op='replace',path=path,value=v)],self.rev)
            self.assertFalse(self.p.with_suffix('.lock').exists())
            self.assertEqual(Graph(read(self.p)).rev,self.rev)
    def test_hitboxes(self):
        r=read(self.p)
        r['pages']['home']['nodes']['extra']=dict(kind='rect',x=40,y=100,w=14,h=28,to='home',fill='#FF0000')
        g=Graph(r)
        self.assertEqual([t for t,(x,y,X,Y) in hitboxes(g.layers['home']) if x<=43<X and y<=114<Y],['home'])
    def test_pdf_stable(self):
        d=self.p.parent
        for sub in ['a','b']:export(Graph(read(self.p)),d/sub,'pdf')
        self.assertEqual((d/'a/review.pdf').read_bytes(),(d/'b/review.pdf').read_bytes())
    def test_mcp(self):asyncio.run(self.do_mcp())
    async def do_mcp(self):
        from mcp import ClientSession,StdioServerParameters
        from mcp.client.stdio import stdio_client
        path=self.p.with_name('mcp.json')
        server=StdioServerParameters(command=sys.executable,args=[str(ROOT/'proto.py'),'mcp',str(path)])
        async with stdio_client(server) as (reader,writer):
            async with ClientSession(reader,writer) as sess:
                await sess.initialize()
                self.assertEqual({t.name for t in (await sess.list_tools()).tools},set(
                    'create_project describe check history patch restore preview publish deliver component_import catalog_search component_use'.split()))
                async def call(tool,**args):
                    r=await sess.call_tool(tool,args)
                    self.assertFalse(r.isError,str(r.content)[:180])
                    return r
                before=(await call('catalog_search',kind='atom')).structuredContent
                self.assertIsNone(before['revision'])
                for section in ('schema','atom','component_file'):
                    self.assertIn('properties',(await call('describe',section=section)).structuredContent)
                self.assertEqual((await call('create_project')).structuredContent['revision'],self.rev)
                await call('describe',section='page',key='home')
                hit=(await call('describe',section='search',key='进入详情')).structuredContent['matches'][0]
                self.assertEqual(hit['node'],'open.press')
                single=await call('describe',section='node',key=hit['node'],page=hit['page'])
                self.assertEqual(single.structuredContent['labelPath'],'/pages/home/nodes/open/args/caption')
                self.assertEqual((await call('catalog_search')).structuredContent['matches'][0]['type'],'Go')
                other=self.p.with_name('source.json')
                init(other,Graph(read(self.p)).patched(read(ROOT/'example/nav-card.json')).raw)
                external=await call('catalog_search',source=str(other),query='NavCard')
                self.assertEqual(external.structuredContent['matches'][0]['type'],'NavCard')
                if (ROOT/'node_modules/lucide-static/tags.json').is_file():
                    icons=await call('catalog_search',kind='icon',query='搜索',limit=1)
                    self.assertEqual(icons.structuredContent['matches'],['search'])
                    self.assertEqual(icons.structuredContent['next'],1)
                material=await call('component_use',source=str(self.p),revision=self.rev,page='home',node='extra',
                                    instance=read(self.p)['pages']['home']['nodes']['open'],expected=self.rev)
                self.assertEqual(material.structuredContent['affected'],['home'])
                atoms=(await call('catalog_search',kind='atom')).structuredContent
                self.assertEqual(atoms['total'],7)
                self.assertIn('button',atoms['matches'])
                plan=await call('component_import',package=read(ROOT/'example/component.json'),
                                page='home',node='imported',expected=self.rev)
                self.assertEqual(plan.structuredContent['affected'],['home'])
                kw=dict(operations=[dict(op='replace',path='/pages/home/nodes/name/label',value='课程资源')],expected=self.rev,allowed_pages=['home'])
                self.assertEqual((await call('patch',**kw)).structuredContent['affected'],['home'])
                self.assertEqual((await call('check')).structuredContent['revision'],self.rev)
                rev=(await call('patch',**kw,dry_run=False)).structuredContent['after']
                self.assertIn(self.rev,(await call('history')).structuredContent['archived'])
                self.assertEqual((await call('preview',page='home')).content[0].mimeType,'image/png')
                self.assertTrue(Path((await call('publish',format='dev')).structuredContent['file']).is_file())
                self.assertEqual((await call('restore',revision=self.rev,expected=rev,dry_run=False)).structuredContent['after'],self.rev)
if __name__=='__main__':unittest.main()
