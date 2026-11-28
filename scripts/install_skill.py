"""Vercel Skills CLI wrapper: preflight, discovery, explicit install, isolated smoke test."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NAME='learning-engineering-studio'
SOURCE='myahlovvlad/Learning-engineering-studio'
PACKAGE='skills@1.5.22'
ROOT=Path(__file__).resolve().parents[1]
AGENTS={'codex':('.agents/skills','.codex/skills'), 'claude-code':('.claude/skills',), 'qwen-code':('.qwen/skills',)}
REQUIRED=('scripts/developmental_audit.py','schemas/developmental-weights.json','schemas/developmental-audit-report.schema.json','SKILL.md','references/foundations.md','references/demonstration-protocol.md','references/mcp.md','scripts/les_runtime.py','scripts/learner_state.py','scripts/les_mcp.py','schemas/interaction-session.schema.json')

def node_supported(version):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',version.strip())
    return bool(m and tuple(map(int,m.groups()))>=(22,20,0))

def check_layout(root,required=REQUIRED):
    root=Path(root); missing=[]
    for path in required:
        if not (root/path).is_file():missing.append(path)
    skill=root/'SKILL.md'
    if not skill.is_file():return sorted(set(missing+['SKILL.md']))
    text=skill.read_text(encoding='utf-8')
    if not re.match(r'^---\s*\nname:\s*learning-engineering-studio\s*\n',text):missing.append('Invalid skill name/frontmatter')
    for path in re.findall(r'(?:references|scripts|schemas)/[A-Za-z0-9._/-]+\.(?:md|py|json|txt)',text):
        if not (root/path).is_file():missing.append(path)
    return sorted(set(missing))

def build_command(npx,package,source,agents,global_scope=False,discover=False):
    command=[npx,'--yes',package,'add',source]
    if discover:return command+['--list']
    command+=['--skill',NAME,'--copy','--yes','--agent',*agents]
    if global_scope:command.append('-g')
    return command

def run(command,cwd=None,env=None):
    print('> '+subprocess.list2cmdline(command),flush=True)
    return subprocess.run(command,cwd=cwd,env=env,check=True,timeout=240)

def preflight():
    node=shutil.which('node');npx=shutil.which('npx.cmd' if os.name=='nt' else 'npx')
    if not node or not npx:raise ValueError('Install Node.js >=22.20 and npm/npx first')
    version=subprocess.check_output([node,'--version'],text=True,timeout=15).strip()
    if not node_supported(version):raise ValueError(f'Node {version} is below required >=22.20.0')
    print('Node:',version)
    return npx

def smoke(npx,package,source,agents):
    with tempfile.TemporaryDirectory(prefix='les-install-') as tmp:
        base=Path(tmp);work=base/'project';work.mkdir();home=base/'home';home.mkdir()
        env={**os.environ,'HOME':str(home),'USERPROFILE':str(home),'XDG_CONFIG_HOME':str(home/'.config'),'XDG_DATA_HOME':str(home/'.local/share'),'APPDATA':str(home/'AppData/Roaming'),'LOCALAPPDATA':str(home/'AppData/Local'),'npm_config_cache':str(base/'npm-cache'),'CI':'true','DISABLE_TELEMETRY':'1'}
        run(build_command(npx,package,source,agents,discover=True),work,env)
        run(build_command(npx,package,source,agents),work,env)
        for agent in agents:
            candidates=[work/p/NAME for p in AGENTS[agent]]
            good=[p for p in candidates if not check_layout(p)]
            if not good:raise ValueError('Missing or incomplete skill for '+agent+': '+str([str(p) for p in candidates]))
            print('Installed:',agent,good[0])
            run([sys.executable,str(good[0]/'scripts/les_mcp.py'),'--help'],work,env)
        print('PASS: Vercel discovery, project installation, required files, MCP entrypoint. Agent model activation not tested.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group();modes.add_argument('--layout-only',action='store_true');modes.add_argument('--discover',action='store_true');modes.add_argument('--install',action='store_true');modes.add_argument('--smoke',action='store_true')
    p.add_argument('--source',default=SOURCE);p.add_argument('--cli-package',default=PACKAGE);p.add_argument('--agents',nargs='+',choices=tuple(AGENTS),default=list(AGENTS));p.add_argument('--global',dest='global_scope',action='store_true')
    a=p.parse_args()
    if a.global_scope and not a.install:p.error('--global requires --install')
    if not re.fullmatch(r'skills(?:@\d+\.\d+\.\d+)?',a.cli_package):p.error('Use skills or skills@X.Y.Z')
    source=str(Path(a.source).resolve()) if Path(a.source).exists() else a.source
    try:
        if a.layout_only:
            errors=check_layout(ROOT)
            if errors:raise ValueError('Incomplete skill: '+', '.join(errors))
            print('PASS: skill layout (offline)');return
        npx=preflight()
        if a.smoke:smoke(npx,a.cli_package,source,a.agents)
        elif a.discover or a.install:run(build_command(npx,a.cli_package,source,a.agents,a.global_scope,a.discover))
        else:print('PASS: local prerequisites; use --discover, --install or --smoke for network operations')
    except (ValueError,OSError,subprocess.SubprocessError) as exc:p.exit(2,str(exc)+'\n')

if __name__=='__main__':main()
