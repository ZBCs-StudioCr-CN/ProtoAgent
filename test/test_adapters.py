import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adapters.exchange import convert
from adapters.sketch import text_patch
from engine.model import Graph, ROOT, dump, read


class AdapterTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.p=Path(td.name)/'project.json'
        self.spec=read(ROOT/'example/project.json')
        dump(self.p,self.spec)

    def test_sketch_shapes(self):
        from adapters.sketch import write_sketch,inspect_sketch,import_board
        self.spec['pages']['home']['nodes']['line'] = dict(kind='rect',x=1,y=1,w=100,h=2,fill='#111111')
        g=Graph(self.spec)
        file=write_sketch(g,self.p.with_suffix('.sketch'))
        board=inspect_sketch(file)['artboards'][0]
        imported,_=import_board(file,board['id'])
        shapes=[a for n,a in imported.layers['main'].items() if a.kind=='rect' and n!='background']
        self.assertEqual(len(shapes),board['layers']['rectangle'])


    def test_portrait_and_source_revision(self):
        self.spec['portrait']=dict(width=420,height=740,pages={'home':{'name':{'w':300}}})
        dump(self.p,self.spec)
        out=self.p.parent/'portrait'
        sketch=convert(self.p,'sketch',out,'portrait')
        self.assertEqual(text_patch(Graph(self.spec),Path(sketch['file']))['operations'],[])
        with self.assertRaises(FileExistsError):
            convert(self.p,'sketch',out)

    def test_adapter_mcp(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            server = StdioServerParameters(command=sys.executable, cwd=str(ROOT),
                                            args=['-m','adapters','mcp',str(self.p)])
            async with stdio_client(server) as (reader,writer):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    names = {t.name for t in (await session.list_tools()).tools}
                    self.assertEqual(names, {'rp_inspect','rp_verify','sketch_inspect','sketch_import',
                                             'sketch_text_patch','export_format'})
                    result = await session.call_tool('export_format',
                        {'format':'sketch','out':str(self.p.parent/'files')})
                    self.assertFalse(result.isError, result.content)
                    check = await session.call_tool('sketch_inspect',{'file':result.structuredContent['file']})
                    self.assertEqual(len(check.structuredContent['artboards']),2)
        asyncio.run(run())

    def test_offline_formats(self):
        with patch.dict(os.environ,{'PROTO_RP_COMPILER':''}):
            recipe=read(convert(self.p,'figma',self.p.parent/'recipe')['file'])
            home=recipe['frames'][0]
            self.assertEqual(home['children'][-1]['onClick']['destinationFrame'],'details')
            self.assertEqual(home['sourceNodes']['open']['use'],'Go')
            self.assertTrue((self.p.parent/'recipe'/home['children'][0]['imageFill']).is_file())
            rp1=Path(convert(self.p,'rp1',self.p.parent/'text')['file'])
            self.assertIn('goto="details"',rp1.read_text('utf-8'))
            with self.assertRaisesRegex(RuntimeError,'PROTO_RP_COMPILER'):
                convert(self.p,'rp',self.p.parent/'native')
            self.assertFalse((self.p.parent/'native').exists())
        self.assertEqual(read(self.p),self.spec)
