// Local, read-only HTTP server. Only loopback is exposed; no upload/write API.
import http from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const port=Number(process.env.UB_EDITOR_PORT||8765);
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.png':'image/png','.jpg':'image/jpeg','.pdf':'application/pdf','.md':'text/plain; charset=utf-8'};
const server=http.createServer(async(req,res)=>{
  try{
    if(!['GET','HEAD'].includes(req.method)){res.writeHead(405);res.end();return;}
    const url=new URL(req.url,'http://localhost');
    if(url.pathname==='/__ub_editor_health'){res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({app:'ub-route-workbench',version:1}));return;}
    if(url.pathname==='/'){res.writeHead(302,{Location:'/app/'});res.end();return;}
    const decoded=decodeURIComponent(url.pathname);if(decoded.includes('\\')||decoded.includes('\0'))throw new Error('Invalid path');
    let target=path.resolve(root,'.'+decoded);const relative=path.relative(root,target);
    if(relative.startsWith('..')||path.isAbsolute(relative)||relative.split(path.sep).some(p=>p.startsWith('.'))){res.writeHead(403);res.end('Forbidden');return;}
    if((await stat(target)).isDirectory())target=path.join(target,'index.html');
    const bytes=await readFile(target);res.writeHead(200,{'Content-Type':mime[path.extname(target).toLowerCase()]||'application/octet-stream','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(req.method==='HEAD'?undefined:bytes);
  }catch{res.writeHead(404,{'Content-Type':'text/plain; charset=utf-8'});res.end('Not found');}
});
server.on('error',error=>{console.error(`UB editor could not start: ${error.message}`);process.exitCode=1;});
server.listen(port,'127.0.0.1',()=>console.log(`CampusWay: http://127.0.0.1:${port}/app/\nProject: ${root}\nPress Ctrl+C to stop.`));
