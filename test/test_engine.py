import unittest,sys,tempfile,asyncio
from pathlib import Path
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
                    'create_project describe check history patch restore preview publish sketch_inspect sketch_import sketch_text_patch'.split()))
                async def call(tool,**args):
                    r=await sess.call_tool(tool,args)
                    self.assertFalse(r.isError,str(r.content)[:180])
                    return r
                self.assertEqual((await call('create_project')).structuredContent['revision'],self.rev)
                await call('describe',section='page',key='home')
                kw=dict(operations=[dict(op='replace',path='/pages/home/nodes/name/label',value='课程资源')],expected=self.rev,allowed_pages=['home'])
                self.assertEqual((await call('patch',**kw)).structuredContent['affected'],['home'])
                self.assertEqual((await call('check')).structuredContent['revision'],self.rev)
                rev=(await call('patch',**kw,dry_run=False)).structuredContent['after']
                self.assertIn(self.rev,(await call('history')).structuredContent['archived'])
                self.assertEqual((await call('preview',page='home')).content[0].mimeType,'image/png')
                self.assertTrue(Path((await call('publish',format='dev')).structuredContent['file']).is_file())
                self.assertEqual((await call('restore',revision=self.rev,expected=rev,dry_run=False)).structuredContent['after'],self.rev)
if __name__=='__main__':unittest.main()
