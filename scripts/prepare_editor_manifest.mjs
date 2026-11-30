import {readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const index=JSON.parse(await readFile(path.join(root,'data/derived/ub_north_capen/indoor_index.json'),'utf8'));
const sources=JSON.parse(await readFile(path.join(root,'data/raw/ub_north_capen/sources.json'),'utf8'));
for(const map of index.maps){
  const bytes=await readFile(path.join(root,map.preview));
  if(bytes.subarray(0,8).toString('hex')!=='89504e470d0a1a0a')throw new Error(`Not a PNG: ${map.id}`);
  const original=sources.find(s=>s.path===map.source_path&&s.status==='downloaded');
  if(!original)throw new Error(`Missing provenance: ${map.id}`);
  map.preview_sha256=createHash('sha256').update(bytes).digest('hex');map.source_sha256=original.sha256;
  map.image_width=bytes.readUInt32BE(16);map.image_height=bytes.readUInt32BE(20);
}
await writeFile(path.join(root,'editor/maps.json'),JSON.stringify(index,null,2)+'\n');
console.log(`Prepared ${index.maps.length} source-linked map images with dimensions and SHA-256.`);
