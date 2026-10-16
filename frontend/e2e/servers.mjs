import {spawn} from 'node:child_process';
import {resolve} from 'node:path';
const python=resolve('../backend/.venv',process.platform==='win32'?'Scripts/python.exe':'bin/python');
const backend=spawn(python,['../scripts/e2e_server.py'],{cwd:resolve('../backend'),stdio:'inherit',env:process.env});
await new Promise((done,reject)=>{let attempts=0;const timer=setInterval(async()=>{try{const response=await fetch('http://127.0.0.1:8001/readyz');if(response.ok){clearInterval(timer);done();}}catch{if(++attempts>100){clearInterval(timer);reject(new Error('Backend did not become ready'));}}},300);backend.on('exit',code=>{clearInterval(timer);reject(new Error(`Backend exited ${code}`));});});
const frontend=spawn(process.execPath,['node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port','5174','--strictPort'],{stdio:'inherit',env:{...process.env,E2E_PROXY:'http://127.0.0.1:8001'}});
for(const signal of ['SIGINT','SIGTERM','exit'])process.on(signal,()=>{backend.kill();frontend.kill();});
await new Promise(done=>frontend.on('exit',done));
