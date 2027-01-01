import {createServer} from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve('dist');
const server=createServer(async(req,res)=>{try{
  if(req.url.startsWith('/api/')){const chunks=[];for await(const chunk of req)chunks.push(chunk);const upstream=await fetch('http://127.0.0.1:8187'+req.url,{method:req.method,headers:{'Content-Type':'application/json','X-Session-Token':req.headers['x-session-token']??''},...(['GET','HEAD'].includes(req.method)?{}:{body:Buffer.concat(chunks)}),signal:AbortSignal.timeout(10000)});res.writeHead(upstream.status,Object.fromEntries(upstream.headers));res.end(Buffer.from(await upstream.arrayBuffer()));return}
  const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname);let file=path.resolve(root,'.'+name);
  if(!file.startsWith(root+path.sep)&&file!==root)throw Error('path');
  if(name==='/'||!(await stat(file).catch(()=>null))?.isFile())file=path.join(root,'index.html');
  res.writeHead(200,{'Content-Type':({'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8'})[path.extname(file)]??'application/octet-stream','Cache-Control':'no-store'});res.end(await readFile(file));
}catch{res.writeHead(502,{'Content-Type':'application/json'});res.end(JSON.stringify({code:'LOCAL_SERVER_ERROR',message:'本地服务尚未就绪。'}))}});
const port=Number(process.argv[2]??5187);
server.listen(port,'127.0.0.1',()=>console.log('Local H5 http://127.0.0.1:'+port));
