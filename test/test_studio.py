import asyncio
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from engine.studio import ROOT, Workspace, initialize, snapshot, read, dump


@unittest.skipUnless((ROOT / 'node_modules/zod').exists(), "run npm ci for Studio")
class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'project.json'
        self.rev = initialize(self.path)['revision']
        self.ws = Workspace(self.path)
        self.ops = read(ROOT / 'studio/rename.json')
        self.args = [self.ops, self.rev, ['kb'], ['title'], ['props.button']]

    def test_scope(self):
        for index, bad in [(1,'old'),(2,[]),(2,['other']),(3,['create']),(4,['props.title'])]:
            args = self.args.copy()
            args[index] = bad
            with self.assertRaises(ValueError):
                self.ws.patch(*args)
        for path in ('/page/elements/create/props/title','/page/elements/title/on/press/action','/page','/lock'):
            with self.assertRaises(ValueError):
                self.ws.patch([dict(op='replace',path=path,value='x')], *self.args[1:])
        self.assertEqual(read(self.path)['revision'],self.rev)

    def test_global_change(self):
        ops = [dict(op='replace',path='/theme/accent',value='#326757')]
        with self.assertRaises(ValueError):
            self.ws.patch(ops,self.rev,['kb'],['title'],['theme.accent'])
        change = self.ws.patch(ops,self.rev,['kb'],list(self.ws.nodes),['theme.accent'])
        self.assertEqual(change['nodes'],sorted(self.ws.nodes))
        self.assertEqual(read(self.path)['revision'],self.rev)

    def test_rollback_and_conflict(self):
        result = self.ws.patch(*self.args)
        self.assertEqual(result['nodes'],['title'])
        self.assertEqual(len(result['unchanged']),5)
        with patch('engine.studio.evaluate',side_effect=RuntimeError('failed candidate')):
            with self.assertRaises(RuntimeError):
                self.ws.patch(*self.args,dry_run=False)
        self.assertEqual(self.ws.index, read(self.path))
        with patch('engine.studio.evaluate',return_value={'passed':True}):
            applied = self.ws.patch(*self.args,dry_run=False)
            self.assertEqual(result['after'],applied['after'])
            with self.assertRaisesRegex(ValueError,'conflict'):
                self.ws.patch(*self.args,dry_run=False)
            current = Workspace(self.path)
            self.assertEqual(current.nodes['create'],self.ws.nodes['create'])
            current.restore(self.rev,current.rev,dry_run=False)
            self.assertEqual(self.ws.raw, Workspace(self.path).raw)

    def test_detect_damaged_snapshot(self):
        dump(snapshot(self.path,self.rev)/'theme/tokens.json',{})
        with self.assertRaisesRegex(ValueError,'digest'):
            Workspace(self.path)

    def test_mcp(self):
        asyncio.run(self.mcp_round_trip())

    async def mcp_round_trip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        server = StdioServerParameters(command=sys.executable,args=[str(ROOT/'proto.py'),'mcp',str(self.path)])
        async with stdio_client(server) as (reader,writer):
            async with ClientSession(reader,writer) as client:
                await client.initialize()
                async def call(name,**args):
                    result = await client.call_tool(name,args)
                    self.assertFalse(result.isError,str(result.content)[:250])
                    return result.structuredContent
                self.assertEqual((await call('check'))['revision'],self.rev)
                self.assertEqual(len((await call('catalog_search'))['matches']),6)
                self.assertEqual((await call('resolve',node='title'))['references'],['workspace'])
                report = await call('patch',operations=self.ops,expected=self.rev,allowed_pages=['kb'],
                                    allowed_nodes=['title'],allowed_fields=['props.button'])
                self.assertEqual(report['nodes'],['title'])
                self.assertEqual((await call('history'))['current'],self.rev)
