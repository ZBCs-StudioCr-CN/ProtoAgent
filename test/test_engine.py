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
        from engine.review import review_data
        from engine.sketch import text_patch
        raw=read(self.p)
        raw['portrait']=dict(width=420,height=740,pages={'home':{'name':{'w':300}}},
                             components={'Go':{'press':{'w':250}}})
        g=Graph(raw)
        self.assertEqual(g.resolve('details','back.press')['portrait']['w'],250)
        self.assertNotIn('portrait',review_data(g))
        self.assertNotIn('field',review_data(g,present=True)['portrait']['pages']['home'][1])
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
        sketch=export(g.portrait,self.p.parent/'portrait','sketch',source_revision=g.rev)
        self.assertEqual(text_patch(g,Path(sketch['file']))['operations'],[])

    def test_delivery_feedback_copy(self):
        original=self.p.read_bytes()
        feedback=dict(kind='protoagent.review/1',revision=self.rev,
                      changes=[dict(page='home',node='open.press',before='进入详情',after='查看介绍')],
                      notes=[dict(page='home',body='private comment')])
        def verify(graph,html,cover):
            self.assertEqual(graph.layers['home']['open.press'].label,'查看介绍')
            html.write_bytes(b'page')
            cover.write_bytes(b'image')
            return dict(pages=2,flows=1,clicks=2)
        with patch('engine.delivery.export'), patch('engine.journeys.verify_presentation',verify):
            result=deliver(self.p,changes=feedback,expected=self.rev,allowed_pages=['home'])
        self.assertEqual(result['affected'],['home'])
        self.assertEqual(len(result['notes']),1)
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

    def test_sketch_shapes(self):
        from engine.sketch import write_sketch,inspect_sketch,import_board
        g=Graph(read(ROOT/'example/tide/project.json'))
        file=write_sketch(g,self.p.with_suffix('.sketch'))
        board=inspect_sketch(file)['artboards'][0]
        imported,_=import_board(file,board['id'])
        shapes=[a for n,a in imported.layers['main'].items() if a.kind=='rect' and n!='background']
        self.assertEqual(len(shapes),board['layers']['rectangle'])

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
        self.p.write_bytes(self.p.read_bytes().replace('知识库'.encode(),'资料库'.encode()))
        os.utime(self.p,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        self.assertEqual(session().layers['home']['name'].label,'资料库')
        with self.assertRaisesRegex(ValueError,'revision conflict'):
            update(self.p,ops,g.rev,['home'],session=session)

    def test_review_shared_text(self):
        from engine.review import proposal
        g=Graph(read(ROOT/'example/tide/project.json'))
        change=dict(page='program',node='poster.title',before='海岸线以南',after='海岸线以北')
        data=dict(kind='protoagent.review/1',revision=g.rev,changes=[change],notes=[])
        r=proposal(g,data)
        self.assertEqual(r['affected'],sorted(g.order))
        self.assertEqual(len(r['nodes']),7)
        self.assertEqual(r['operations'][1]['path'],'/components/Poster/nodes/title/label')
        for bad in [dict(revision='old'),dict(changes=[change,dict(change,page='letter')]),
                    dict(changes=[dict(change,before='其他')]),dict(changes=[dict(change,after='$title')]),
                    dict(changes=[dict(change,path='/tokens/ink')]),dict(notes=[dict(page='bad',body='修改')])]:
            with self.assertRaises(ValueError):
                proposal(g,{**data,**bad})
        self.assertEqual(proposal(g,{**data,'changes':[]})['operations'],[])

    def test_session_preview_follows_page(self):
        from engine import export as renderer
        from engine.session import ArtboardSession
        from unittest.mock import patch
        session=ArtboardSession(self.p)
        with patch.object(renderer,'render_png',side_effect=[b'home',b'new']) as draw:
            self.assertEqual(session.preview('home',renderer),b'home')
            for page,text,expected in [('details','改详情',b'home'),('home','改首页',b'new')]:
                ops=[dict(op='replace',path='/pages/'+page+'/title',value=text)]
                update(self.p,ops,session().rev,[page],session=session)
                self.assertEqual(session.preview('home',renderer),expected)
            self.assertEqual(draw.call_count,2)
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
                    'create_project describe check history patch restore preview publish deliver sketch_inspect sketch_import sketch_text_patch review_patch catalog_search component_use'.split()))
                async def call(tool,**args):
                    r=await sess.call_tool(tool,args)
                    self.assertFalse(r.isError,str(r.content)[:180])
                    return r
                self.assertEqual((await call('create_project')).structuredContent['revision'],self.rev)
                await call('describe',section='page',key='home')
                hit=(await call('describe',section='search',key='进入详情')).structuredContent['matches'][0]
                self.assertEqual(hit['node'],'open.press')
                single=await call('describe',section='node',key=hit['node'],page=hit['page'])
                self.assertEqual(single.structuredContent['labelPath'],'/pages/home/nodes/open/args/caption')
                self.assertEqual((await call('catalog_search')).structuredContent['matches'][0]['type'],'Go')
                external=await call('catalog_search',source=str(ROOT/'example/tide/project.json'),query='Show')
                self.assertEqual(external.structuredContent['matches'][0]['type'],'Show')
                if (ROOT/'node_modules/lucide-static/tags.json').is_file():
                    icons=await call('catalog_search',kind='icon',query='搜索',limit=1)
                    self.assertEqual(icons.structuredContent['matches'],['search'])
                    self.assertEqual(icons.structuredContent['next'],1)
                material=await call('component_use',source=str(self.p),revision=self.rev,page='home',node='extra',
                                    instance=read(self.p)['pages']['home']['nodes']['open'],expected=self.rev)
                self.assertEqual(material.structuredContent['affected'],['home'])
                feedback=dict(kind='protoagent.review/1',revision=self.rev,notes=[],
                              changes=[dict(page='home',node='open.press',before='进入详情',after='查看详情')])
                proposal=(await call('review_patch',feedback=feedback)).structuredContent
                self.assertEqual(proposal['affected'],['home'])
                self.assertEqual(proposal['operations'][0]['path'],'/pages/home/nodes/open/args/caption')
                kw=dict(operations=[dict(op='replace',path='/pages/home/nodes/name/label',value='课程资源')],expected=self.rev,allowed_pages=['home'])
                self.assertEqual((await call('patch',**kw)).structuredContent['affected'],['home'])
                self.assertEqual((await call('check')).structuredContent['revision'],self.rev)
                rev=(await call('patch',**kw,dry_run=False)).structuredContent['after']
                self.assertIn(self.rev,(await call('history')).structuredContent['archived'])
                self.assertEqual((await call('preview',page='home')).content[0].mimeType,'image/png')
                self.assertTrue(Path((await call('publish',format='dev')).structuredContent['file']).is_file())
                self.assertEqual((await call('restore',revision=self.rev,expected=rev,dry_run=False)).structuredContent['after'],self.rev)
if __name__=='__main__':unittest.main()
