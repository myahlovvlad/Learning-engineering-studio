"""Pack local npm launcher, install tarball via offline npx, exercise MCP stdio."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def executable(name):
    path=shutil.which(name+'.cmd' if os.name=='nt' else name)
    if not path:raise RuntimeError('Missing '+name)
    return path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime-only',action='store_true',help='Allow partial source tree for runtime smoke');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='les-npm-') as tmp:
        folder=Path(tmp);env={**os.environ,'LES_PYTHON':sys.executable,'npm_config_cache':str(folder/'cache')}
        packed=json.loads(subprocess.check_output([executable('npm'),'pack','--json','--pack-destination',tmp],cwd=ROOT,env=env,text=True,encoding='utf-8',timeout=120))[0]
        expected={'bin/les-mcp.cjs','scripts/les_mcp.py','scripts/les_runtime.py','scripts/learner_state.py','scripts/developmental_audit.py','schemas/developmental-weights.json'}
        if not a.runtime_only:expected|={'SKILL.md','references/foundations.md','references/mcp.md','schemas/interaction-session.schema.json'}
        missing=expected-{f['path'] for f in packed['files']}
        if missing:raise RuntimeError('Missing package files: '+str(sorted(missing)))
        db=folder/'test.sqlite'
        messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'npm-test','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'les_create_session','arguments':{'session':'npm-test'}}}]
        proc=subprocess.run([executable('npx'),'--offline','--yes','--package='+str(folder/packed['filename']),'les-mcp','--db',str(db)],cwd=folder,env=env,input=''.join(json.dumps(m)+'\n' for m in messages),text=True,encoding='utf-8',capture_output=True,timeout=120)
        if proc.returncode:raise RuntimeError(proc.stderr)
        out=[json.loads(line) for line in proc.stdout.splitlines()]
        if len(out)!=3 or len(out[1]['result']['tools'])!=23 or json.loads(out[2]['result']['content'][0]['text'])['session_id']!='npm-test' or not db.is_file():raise RuntimeError('Unexpected MCP response')
        print('PASS: npm pack -> offline npx -> MCP initialize/list/call -> SQLite (23 tools)')

if __name__=='__main__':main()
