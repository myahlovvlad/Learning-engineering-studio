#!/usr/bin/env node
'use strict';
const {spawn, spawnSync} = require('node:child_process');
const path = require('node:path');
const candidates = process.env.LES_PYTHON ? [[process.env.LES_PYTHON]] : process.platform === 'win32' ? [['py','-3'],['python'],['python3']] : [['python3'],['python']];
let selected;
for (const [command,...prefix] of candidates) {
  const probe = spawnSync(command,[...prefix,'-c','import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'],{stdio:'ignore',timeout:5000,windowsHide:true});
  if (probe.status === 0) {selected=[command,...prefix];break;}
}
if (!selected) {console.error('LES MCP requires Python >=3.10; set LES_PYTHON to the executable path.');process.exit(2);}
const [command,...prefix]=selected;
const child=spawn(command,[...prefix,path.join(__dirname,'..','scripts','les_mcp.py'),...process.argv.slice(2)],{stdio:'inherit',windowsHide:true});
child.on('error',error=>{console.error(error.message);process.exitCode=2;});
for(const signal of ['SIGINT','SIGTERM']) process.on(signal,()=>{try{child.kill(signal);}catch{}});
child.on('exit',(code,signal)=>{process.exitCode=code??(signal?1:0);});
