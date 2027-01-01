// One command validates the actual Compose build, HTTP contract, and headless UI.
import {spawnSync} from 'node:child_process';
import {mkdirSync,writeFileSync} from 'node:fs';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..');process.chdir(root);mkdirSync('evidence',{recursive:true});
const pythonCandidates=[process.argv[2],path.join(process.env.USERPROFILE??'','/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'),'python3','python'].filter(Boolean);
let python;for(const candidate of pythonCandidates){const r=spawnSync(candidate,['--version'],{encoding:'utf8'});if(r.status===0&&/Python 3\.12\./.test(r.stdout+r.stderr)){python=candidate;break}}
if(!python)throw Error('Python 3.12 is required for local contract tests');
const results=[];
function run(label,command,args){const start=Date.now(),r=spawnSync(command,args,{encoding:'utf8',maxBuffer:8*1024*1024,windowsHide:true});const result={label,command:[command,...args],exit_code:r.status,duration_ms:Date.now()-start,stdout:r.stdout??'',stderr:r.stderr??''};results.push(result);writeFileSync('evidence/verification.json',JSON.stringify({at:new Date().toISOString(),scope:'this delivery only',results},null,2));process.stdout.write(label+': '+r.status+'\n'+result.stdout);if(r.status!==0){process.stderr.write(result.stderr);throw Error(label+' failed')}}
run('compose-config','docker',['compose','config','--quiet']);
run('compose-up','docker',['compose','up','--build','-d','--wait','--wait-timeout','120']);
run('contracts',python,['-I','-B','-X','utf8','tests/test_api.py','http://127.0.0.1:5187']);
run('persistence','node',['scripts/persistence.mjs']);
run('e2e','node',['tests/e2e.mjs','http://127.0.0.1:5187']);
run('license-inventory','node',['scripts/licenses.mjs']);
console.log('Functional checks passed. Strict license whitelist remains a separate gate; read evidence/dependency-licenses.json.');
