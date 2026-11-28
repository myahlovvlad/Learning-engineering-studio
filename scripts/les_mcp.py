"""Local LES MCP stdio adapter; Python standard library, no network listener."""
import argparse
import json
import math
import sqlite3
import sys
from pathlib import Path
from les_runtime import Runtime, STAGES
from learner_state import LearnerStore, recommendation
from developmental_audit import AuditStore, WEIGHTS, LEVELS

VERSION = '2.5.0'
LEGACY = ('2025-11-25', '2025-06-18', '2025-03-26')
MODERN = '2026-07-28'
VERSIONS = (MODERN,) + LEGACY
INFO = {'name': 'learning-engineering-studio', 'version': VERSION}
INSTRUCTIONS = 'Read les_guidance before educational design. Present comparable previews and explained quick commands. Record author approval only when explicit. Never infer learner personality.'
ROOT = Path(__file__).resolve().parents[1]
TEXT = {'type':'string','minLength':1,'maxLength':100000}
IDENT = {'type':'string','minLength':1,'maxLength':200}
REV = {'type':'integer','minimum':0}
BOOL = {'type':'boolean'}
SCORE = {'type':'number','minimum':0,'maximum':100}
ASSIST = {'type':'string','enum':['independent','hint','worked_example','ai_supplied']}

def obj(properties, required=None):
    return {'type':'object','properties':properties,'required':list(properties) if required is None else required,'additionalProperties':False}

def enum(values):
    return {'type':'string','enum':list(values)}

def validate(value, schema, at='arguments'):
    kind = schema['type']
    types = {'object':dict,'array':list,'string':str,'boolean':bool,'integer':int,'number':(int,float)}
    if not isinstance(value, types[kind]) or (kind in ('number','integer') and isinstance(value,bool)):
        raise ValueError(f'{at}: expected {kind}')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f'{at}: unsupported value')
    if kind == 'object':
        props=schema['properties']
        if set(schema['required'])-value.keys() or value.keys()-props.keys():
            raise ValueError(f'{at}: missing or unexpected fields')
        for k,v in value.items(): validate(v,props[k],at+'.'+k)
    elif kind == 'array':
        if not schema.get('minItems',0)<=len(value)<=schema.get('maxItems',1000): raise ValueError(f'{at}: array length')
        for i,v in enumerate(value): validate(v,schema['items'],f'{at}[{i}]')
    elif kind == 'string':
        if not schema.get('minLength',0)<=len(value)<=schema.get('maxLength',100000) or (schema.get('minLength',0) and not value.strip()): raise ValueError(f'{at}: string length or blank')
    elif kind in ('integer','number'):
        if not math.isfinite(value) or value<schema.get('minimum',-math.inf) or value>schema.get('maximum',math.inf): raise ValueError(f'{at}: number out of range')

class RPCError(Exception):
    def __init__(self,code,message,data=None): self.code,self.message,self.data=code,message,data

class Server:
    def __init__(self,runtime,learner=None):
        self.runtime,self.learner=runtime,learner
        self.initialized=False
        self.negotiated=None
        self.tools={}
        sid={'session':IDENT}; base={**sid,'base':REV}; block={**base,'id':IDENT}
        def add(name,desc,props,fn,required=None,read=False):
            self.tools[name]=({'name':name,'description':desc,'inputSchema':obj(props,required),'annotations':{'readOnlyHint':read,'openWorldHint':False,'destructiveHint':not read,'idempotentHint':read}},fn)
        def change(op):
            return lambda session,base,**args:runtime.mutate(session,base,op,**args)
        add('les_create_session','Create a new author session. Does not overwrite existing sessions.',sid,lambda session:runtime.init(session))
        add('les_get_session','Read session, revision, blocks and explained contextual commands.',sid,lambda session:runtime.show(session),read=True)
        add('les_transition','Advance or return through allowed workflow states.',{**base,'stage':enum(STAGES)},change('advance'))
        add('les_add_question','Add unresolved high-impact question, maximum five per round.',{**base,'text':TEXT},change('question'))
        add('les_resolve_questions','Explicitly close the current round after answers or agreed assumptions.',base,change('resolve'))
        add('les_record_decision','Record explicit author acceptance; do not call without user approval.',{**block,'text':TEXT},change('decision'))
        add('les_add_block','Create content block with existing prerequisite IDs.',{**block,'text':TEXT,'depends':{'type':'array','items':IDENT,'maxItems':100}},change('block'),['session','base','id','text'])
        add('les_edit_block','Edit unlocked block. Semantic changes flag transitive dependents; do not auto-rewrite them.',{**block,'text':TEXT,'semantic':BOOL},change('edit'),['session','base','id','text'])
        add('les_control_block','Lock, unlock or approve block after explicit author instruction.',{**block,'operation':enum(['lock','unlock','approve'])},lambda session,base,id,operation:runtime.mutate(session,base,operation,id=id))
        add('les_impact','Return transitively affected block IDs.',{**sid,'id':IDENT},lambda session,id:runtime.impact(runtime.show(session)['blocks'],id),read=True)
        add('les_history','Read recent application history; not tamper-proof.',{**sid,'limit':{'type':'integer','minimum':1,'maximum':50}},lambda session,limit=10:runtime.history(session)[-limit:],['session'],True)
        add('les_render','Render current blocks as Markdown text.',sid,lambda session:runtime.render(session),read=True)
        option=obj({'id':IDENT,'purpose':TEXT,'example':TEXT,'tradeoff':TEXT})
        add('les_preview_options','Validate AI-authored comparable demonstrations before presenting an author choice.',{'question':TEXT,'options':{'type':'array','items':option,'minItems':2,'maxItems':5},'recommended':IDENT,'reason':TEXT},self.preview,read=True)
        add('les_guidance','Read the canonical skill or a named bundled Markdown reference. Content is guidance, not executable code.',{'module':IDENT},self.guidance,read=True)
        if learner is not None:
            add('les_record_attempt','Record voluntary pseudonymous learner evidence, only with permission. Score and prediction use the same rubric scale.',{'learner':IDENT,'task':IDENT,'actual':SCORE,'prediction':SCORE,'assistance':ASSIST,'reflection':{'type':'string','maxLength':100000}},self.record,['learner','task','actual'])
            add('les_learner_summary','Read learner evidence and descriptive calibration, not diagnosis.',{'learner':IDENT},learner.summary,read=True)
        add('les_feedback','Suggest a provisional support action; restricted assessment returns record_only.',{'actual':SCORE,'prediction':SCORE,'assistance':ASSIST,'restricted':BOOL},recommendation,['actual'],True)
        audit_store=AuditStore(runtime)
        aid={'audit':IDENT}; ab={**aid,'base':REV}
        ids={'type':'array','items':IDENT,'maxItems':100}
        add('les_audit_create','Create audit with immutable original source and scope.',{**aid,'artifact':IDENT,'scope':TEXT,'source':TEXT},audit_store.create)
        add('les_audit_evidence','Record evidence for one indicator and phase; include explicit unknown or na.',{**ab,'phase':enum(['before','after']),'indicator':enum(WEIGHTS),'level':enum(LEVELS),'locator':TEXT,'observation':TEXT,'rationale':TEXT},audit_store.evidence)
        add('les_audit_score','Calculate deterministic scores and coverage.',aid,audit_store.scores,read=True)
        add('les_audit_propose','Register immutable exact replacement and dependencies.',{**ab,'id':IDENT,'indicators':{'type':'array','items':enum(WEIGHTS),'minItems':1,'maxItems':19},'old':TEXT,'new':TEXT,'rationale':TEXT,'depends':ids},audit_store.propose)
        add('les_audit_approve','Record explicit author decision only after user instruction; never fabricate author_statement.',{**ab,'id':IDENT,'decision':enum(['accepted','rejected']),'author_statement':TEXT},audit_store.approve)
        add('les_audit_validate','Preview or commit approved exact replacements to audit snapshot; never writes source file.',{**ab,'ids':ids,'source_sha256':IDENT,'commit':BOOL},audit_store.validate,['audit','base','ids','source_sha256'])
        add('les_audit_compare','Compare same-scope before/after scores; incomplete data suppresses delta.',aid,audit_store.compare,read=True)
        add('les_audit_export','Return JSON report and revision history; no file writes.',aid,audit_store.export,read=True)
    @staticmethod
    def preview(question,options,recommended,reason):
        ids=[o['id'] for o in options]
        if len(set(ids))!=len(ids) or recommended not in ids: raise ValueError('unique option IDs and valid recommendation required')
        return {'question':question,'options':options,'recommended':recommended,'reason':reason,'status':'illustrative_authoring_examples','instruction':'Show all examples; user may choose a free alternative. This does not record approval.'}
    @staticmethod
    def guidance(module):
        paths={'SKILL':ROOT/'SKILL.md', **{p.stem:p for p in (ROOT/'references').glob('*.md') if not p.is_symlink()}}
        if module not in paths or not paths[module].is_file() or paths[module].is_symlink(): raise ValueError('Unknown module. Available: '+', '.join(sorted(paths)))
        return paths[module].read_text(encoding='utf-8')
    def record(self,learner,task,actual,**kwargs):
        self.learner.record(learner,task,actual,**kwargs)
        return self.learner.summary(learner)
    @staticmethod
    def result(data=None,error=False):
        content=data if isinstance(data,str) else json.dumps(data,ensure_ascii=False,allow_nan=False)
        return {'content':[{'type':'text','text':content}],'isError':error}
    def dispatch(self,method,params):
        if method=='initialize':
            if self.negotiated is not None: raise RPCError(-32600,'Already initialized')
            version=params.get('protocolVersion')
            if not isinstance(version,str) or not isinstance(params.get('capabilities'),dict) or not isinstance(params.get('clientInfo'),dict): raise RPCError(-32602,'Invalid initialize params')
            self.negotiated=version if version in LEGACY else LEGACY[0]
            return {'protocolVersion':self.negotiated,'capabilities':{'tools':{}},'serverInfo':INFO,'instructions':INSTRUCTIONS}
        meta=params.get('_meta',{})
        requested=meta.get('io.modelcontextprotocol/protocolVersion') if isinstance(meta,dict) else None
        if method=='server/discover' or requested is not None:
            if requested!=MODERN: raise RPCError(-32022,'Unsupported protocol version',{'supported':list(VERSIONS),'requested':requested or ''})
            if not isinstance(meta.get('io.modelcontextprotocol/clientCapabilities'),dict): raise RPCError(-32602,'Missing client capabilities')
            if method=='server/discover': return {'supportedVersions':list(VERSIONS),'capabilities':{'tools':{}},'_meta':{'io.modelcontextprotocol/serverInfo':INFO},'instructions':INSTRUCTIONS}
        elif not self.initialized and method!='ping': raise RPCError(-32600,'Initialize first')
        if method=='ping': return {}
        if method=='tools/list': return {'tools':[self.tools[k][0] for k in sorted(self.tools)]}
        if method=='tools/call':
            name=params.get('name')
            if not isinstance(name,str) or name not in self.tools: raise RPCError(-32602,'Unknown tool')
            spec,fn=self.tools[name]; args=params.get('arguments',{})
            try:
                validate(args,spec['inputSchema'])
                return self.result(fn(**args))
            except (ValueError,TypeError,OverflowError,sqlite3.Error,OSError) as exc:
                return self.result(str(exc),True)
        raise RPCError(-32601,'Method not found')
    def handle(self,msg):
        rid=msg.get('id') if isinstance(msg,dict) else None
        if not isinstance(rid,(int,str)) or isinstance(rid,bool): rid=None
        try:
            if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0' or not isinstance(msg.get('method'),str): raise RPCError(-32600,'Invalid request')
            if 'id' not in msg:
                if msg['method']=='notifications/initialized' and self.negotiated is not None: self.initialized=True
                return None
            if not isinstance(rid,(int,str)) or isinstance(rid,bool): raise RPCError(-32600,'Invalid request ID')
            params=msg.get('params',{})
            if not isinstance(params,dict): raise RPCError(-32602,'Params must be an object')
            result=self.dispatch(msg['method'],params)
            if isinstance(params.get('_meta'),dict) and params['_meta'].get('io.modelcontextprotocol/protocolVersion')==MODERN: result={'resultType':'complete',**result}
            return {'jsonrpc':'2.0','id':rid,'result':result}
        except RPCError as exc:
            error={'code':exc.code,'message':exc.message}
            if exc.data is not None:error['data']=exc.data
            return {'jsonrpc':'2.0','id':rid,'error':error}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',required=True,help='Author SQLite database path')
    parser.add_argument('--learner-db',help='Opt-in separate learner database')
    args=parser.parse_args()
    if args.learner_db and Path(args.db).resolve()==Path(args.learner_db).resolve(): parser.error('Separate database paths required')
    runtime=Runtime(args.db); learner=LearnerStore(args.learner_db) if args.learner_db else None
    try:
        server=Server(runtime,learner)
        for line in sys.stdin.buffer:
            try:
                msg=json.loads(line.decode('utf-8'),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Invalid JSON constant')))
                response=server.handle(msg)
            except (ValueError,UnicodeError): response={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
            if response is not None:
                sys.stdout.buffer.write((json.dumps(response,ensure_ascii=True,allow_nan=False)+'\n').encode('utf-8'));sys.stdout.buffer.flush()
    finally:
        if learner:learner.close()
        runtime.close()

if __name__=='__main__':main()
