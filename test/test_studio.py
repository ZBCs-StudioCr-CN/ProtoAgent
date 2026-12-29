import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from engine.studio import ROOT, Workspace, initialize, snapshot, read, dump, import_component, list_components


@unittest.skipUnless((ROOT / 'node_modules/zod').exists(), "run npm ci for Studio")
class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'project.json'
        self.rev = initialize(self.path)['revision']
        self.ws = Workspace(self.path)
        self.ops = read(ROOT / 'studio/compat/rename.json')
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

    def test_delivery_is_a_single_editable_snapshot(self):
        from zipfile import ZipFile
        from engine.delivery import deliver
        def verify(path,raw,compare):
            self.assertEqual(compare,self.ws.raw)
            for name in ('index.html','THIRD-PARTY.txt','normal-1440.png','report.json'):
                (path.parent/name).write_bytes(b'test')
            return dict(file=str(path.parent/'index.html'),cases=['rename'])
        with patch('engine.studio.evaluate',verify):
            result=deliver(self.path,changes=self.ops,expected=self.rev,allowed_pages=['kb'],
                           allowed_nodes=['title'],allowed_fields=['props.button'])
        self.assertEqual(result['revision'],self.ws.patch(*self.args)['after'])
        self.assertEqual(Workspace(self.path).rev,self.rev)
        with ZipFile(result['handoff']) as archive:
            import json
            meta=json.loads(archive.read('handoff.json'))
            self.assertEqual(meta['kind'],'studio')
            self.assertEqual(meta['revision'],result['revision'])
            self.assertIn(meta['snapshot']['page'],archive.namelist())
            self.assertEqual(meta['screenshots'],['screenshots/normal-1440.png'])
            self.assertNotIn('report.json',archive.namelist())
        with ZipFile(result['bundle']) as archive:
            self.assertNotIn('report.json',archive.namelist())
            self.assertIn('THIRD-PARTY.txt',archive.namelist())
            folder=self.path.parent/'copy'
            archive.extractall(folder)
        copy=Workspace(folder/'project.json')
        self.assertEqual(copy.rev,result['revision'])
        self.assertEqual(copy.index['archived'],[])
        self.assertFalse(snapshot(copy.path,self.rev).exists())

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

    def test_shared_component_is_pinned_and_restorable(self):
        with tempfile.TemporaryDirectory() as library, patch.dict(os.environ, PROTO_COMPONENT_LIBRARY=library):
            item = import_component(ROOT / 'example/course-notice.json')
            conflict = read(ROOT / 'example/course-notice.json')
            conflict['description'] = '不同的内容'
            conflict_file = Path(library) / 'conflict.json'
            dump(conflict_file, conflict)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                import_component(conflict_file)
            self.assertEqual(len(list_components('课程')['matches']), 1)
            dump(Path(library)/'Invalid'/'1.0.0.json',dict(type='Invalid',version='1.0.0'))
            self.assertEqual(len(list_components()['matches']),1)
            props = read(ROOT / 'example/course-notice-props.json')
            preview = self.ws.use_component('CourseNotice', '1.0.0', 'notice', props, self.rev)
            self.assertEqual(preview['nodes'], ['notice', 'workspace'])
            self.assertEqual(read(self.path)['revision'], self.rev)
            with patch('engine.studio.evaluate', return_value={'passed': True}):
                applied = self.ws.use_component('CourseNotice', '1.0.0', 'notice', props, self.rev, False)
            current = Workspace(self.path)
            self.assertEqual(current.rev, applied['after'])
            self.assertEqual(current.resolve('notice')['contract']['type'], 'CourseNotice')
            second = self.path.parent / 'other' / 'project.json'
            other_rev = initialize(second)['revision']
            other = Workspace(second)
            self.assertNotEqual(other.rev, current.rev)
            with patch('engine.studio.evaluate', return_value={'passed': True}):
                other.use_component('CourseNotice', '1.0.0', 'notice', props, other_rev, False)
            Path(item['file']).unlink()
            self.assertEqual(Workspace(second).raw['custom'], current.raw['custom'])
            with patch('engine.studio.evaluate', return_value={'passed': True}):
                current.restore(self.rev, current.rev, False)
            self.assertNotIn('notice', Workspace(self.path).nodes)

    def test_mcp(self):
        with tempfile.TemporaryDirectory() as library, patch.dict(os.environ, PROTO_COMPONENT_LIBRARY=library):
            asyncio.run(self.mcp_round_trip())

    async def mcp_round_trip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        server = StdioServerParameters(command=sys.executable,args=[str(ROOT/'proto.py'),'mcp',str(self.path)],
                                       env={'PROTO_COMPONENT_LIBRARY':os.environ['PROTO_COMPONENT_LIBRARY']})
        async with stdio_client(server) as (reader,writer):
            async with ClientSession(reader,writer) as client:
                await client.initialize()
                async def call(name,**args):
                    result = await client.call_tool(name,args)
                    self.assertFalse(result.isError,str(result.content)[:250])
                    return result.structuredContent
                self.assertEqual((await call('check'))['revision'],self.rev)
                self.assertEqual(len((await call('catalog_search'))['matches']),6)
                await call('component_import',file=str(ROOT/'example/course-notice.json'))
                self.assertEqual(len((await call('component_list',query='课程'))['matches']),1)
                addition = await call('component_use',kind='CourseNotice',version='1.0.0',node='notice',
                                      props=read(ROOT/'example/course-notice-props.json'),expected=self.rev)
                self.assertEqual(addition['nodes'],['notice','workspace'])
                self.assertEqual((await call('resolve',node='title'))['references'],['workspace'])
                report = await call('patch',operations=self.ops,expected=self.rev,allowed_pages=['kb'],
                                    allowed_nodes=['title'],allowed_fields=['props.button'])
                self.assertEqual(report['nodes'],['title'])
                self.assertEqual((await call('history'))['current'],self.rev)
