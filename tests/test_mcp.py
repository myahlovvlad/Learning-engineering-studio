import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class MCPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'author.sqlite'
    def tearDown(self):
        self.tmp.cleanup()
    def run_messages(self, messages, learner=False, modern=False):
        args = [sys.executable, str(ROOT/'scripts/les_mcp.py'), '--db', str(self.db)]
        if learner:
            args += ['--learner-db', str(Path(self.tmp.name)/'learner.sqlite')]
        start = [{'jsonrpc':'2.0','id':0,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}}, {'jsonrpc':'2.0','method':'notifications/initialized'}]
        p = subprocess.run(args, input=''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in (messages if modern else start+messages)), text=True, encoding='utf-8', capture_output=True, timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        return {r['id']:r for r in map(json.loads,p.stdout.splitlines())}
    @staticmethod
    def call(i,name,**args):
        return {'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':name,'arguments':args}}
    @staticmethod
    def data(response):
        return json.loads(response['result']['content'][0]['text'])
    def test_discovery(self):
        r=self.run_messages([{'jsonrpc':'2.0','id':1,'method':'tools/list'}]);self.assertEqual(r[0]['result']['protocolVersion'],'2025-11-25')
        tools=r[1]['result']['tools'];self.assertIn('les_create_session',{t['name'] for t in tools});self.assertNotIn('les_record_attempt',{t['name'] for t in tools})
    def test_roundtrip(self):
        r=self.run_messages([self.call(1,'les_create_session',session='demo'),self.call(2,'les_transition',session='demo',base=0,stage='ALIGN')]);self.assertEqual(self.data(r[2])['stage'],'ALIGN')
        r=self.run_messages([self.call(1,'les_get_session',session='demo')]);self.assertEqual(self.data(r[1])['revision'],1)
    def test_lock_and_dependency(self):
        r=self.run_messages([self.call(1,'les_create_session',session='demo'),self.call(2,'les_add_block',session='demo',base=0,id='B1',text='one'),self.call(3,'les_add_block',session='demo',base=1,id='B2',text='two',depends=['B1']),self.call(4,'les_control_block',session='demo',base=2,id='B2',operation='lock'),self.call(5,'les_edit_block',session='demo',base=3,id='B2',text='no'),self.call(6,'les_edit_block',session='demo',base=3,id='B1',text='new',semantic=True)])
        self.assertTrue(r[5]['result']['isError']);self.assertTrue(self.data(r[6])['blocks']['B2']['review_required']);self.assertEqual(self.data(r[6])['blocks']['B2']['text'],'two')
    def test_invalid_args(self):
        r=self.run_messages([self.call(1,'les_create_session',session='demo'),self.call(2,'les_transition',session='demo',base=True,stage='ALIGN'),self.call(3,'les_transition',session='demo',base=0,stage='RELEASE'),self.call(4,'les_get_session',session='demo')]);self.assertTrue(r[2]['result']['isError']);self.assertTrue(r[3]['result']['isError']);self.assertEqual(self.data(r[4])['revision'],0)
    def test_learner_opt_in(self):
        r=self.run_messages([self.call(1,'les_record_attempt',learner='L',task='T',actual=60)],True);self.assertEqual(self.data(r[1])['calibration_n'],0)
        r=self.run_messages([self.call(1,'les_learner_summary',learner='L')],True);self.assertEqual(len(self.data(r[1])['attempts']),1)
    def test_preview(self):
        opts=[{'id':'A','purpose':'direct','example':'Definition','tradeoff':'brief'},{'id':'B','purpose':'inquiry','example':'Predict then explain','tradeoff':'more time'}]
        r=self.run_messages([self.call(1,'les_preview_options',question='Choose method',options=opts,recommended='B',reason='Practice'),self.call(2,'les_preview_options',question='Choose method',options=opts,recommended='X',reason='Practice')]);self.assertEqual(self.data(r[1])['recommended'],'B');self.assertTrue(r[2]['result']['isError'])
    def test_modern_discovery_and_call(self):
        meta={'io.modelcontextprotocol/protocolVersion':'2026-07-28','io.modelcontextprotocol/clientCapabilities':{}}
        call=self.call(2,'les_create_session',session='modern');call['params']['_meta']=meta
        r=self.run_messages([{'jsonrpc':'2.0','id':1,'method':'server/discover','params':{'_meta':meta}},call],modern=True)
        self.assertIn('2026-07-28',r[1]['result']['supportedVersions']);self.assertEqual(r[2]['result']['resultType'],'complete');self.assertEqual(self.data(r[2])['session_id'],'modern')
    def test_question_cap_and_stale(self):
        calls=[self.call(1,'les_create_session',session='demo')]+[self.call(i+2,'les_add_question',session='demo',base=i,text=f'Q{i}') for i in range(6)]
        calls += [self.call(8,'les_transition',session='demo',base=5,stage='ALIGN'),self.call(9,'les_resolve_questions',session='demo',base=5),self.call(10,'les_transition',session='demo',base=5,stage='ALIGN'),self.call(11,'les_transition',session='demo',base=6,stage='ALIGN')]
        r=self.run_messages(calls);self.assertTrue(r[7]['result']['isError']);self.assertTrue(r[8]['result']['isError']);self.assertTrue(r[10]['result']['isError']);self.assertEqual(self.data(r[11])['stage'],'ALIGN')
    def test_unicode_and_guidance_boundary(self):
        r=self.run_messages([self.call(1,'les_create_session',session='урок'),self.call(2,'les_add_block',session='урок',base=0,id='B1',text='Оптическая плотность'),self.call(3,'les_render',session='урок'),self.call(4,'les_guidance',module='../secret')]);self.assertEqual(r[3]['result']['content'][0]['text'],'Оптическая плотность');self.assertTrue(r[4]['result']['isError'])
    def test_developmental_audit_tools(self):
        r=self.run_messages([{'jsonrpc':'2.0','id':1,'method':'tools/list'},self.call(2,'les_audit_create',audit='A',artifact='lesson',scope='whole',source='Original.'),self.call(3,'les_audit_evidence',audit='A',base=0,phase='before',indicator='A1.1',level='partial',locator='p1',observation='observed',rationale='reason'),self.call(4,'les_audit_score',audit='A'),self.call(5,'les_audit_export',audit='A')])
        self.assertEqual(len([t for t in r[1]['result']['tools'] if t['name'].startswith('les_audit_')]),8)
        self.assertEqual(self.data(r[4])['before']['earned'],2.5)
        self.assertEqual(self.data(r[5])['state']['revision'],1)
    def test_unknown_tool(self):
        r=self.run_messages([self.call(1,'missing')]);self.assertEqual(r[1]['error']['code'],-32602)

if __name__=='__main__':unittest.main()
