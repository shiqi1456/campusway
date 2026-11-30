import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {levelIndex,nodeInView,edgeInView,mapBounds,edgeDescription} from './levels.mjs';
const dataset=JSON.parse(readFileSync(new URL('../data/datasets/north-campus-mapped-v4.json',import.meta.url)));
const index=levelIndex(dataset),campus={mode:'campus'},floor={mode:'floor',buildingId:'jarvis',floorId:'jarvis:2'};
test('campus and floor views show only their own topology',()=>{
  assert.equal(nodeInView(index,index.nodes.get('jarvis-2-study'),campus),false);
  assert.equal(nodeInView(index,index.nodes.get('jarvis-2-study'),floor),true);
  assert.equal(nodeInView(index,index.nodes.get('furnas-2-study'),floor),false);
  assert.equal(nodeInView(index,dataset.nodes.find(n=>n.spaceType==='crossing'),campus),true);
  assert.equal(edgeInView(index,dataset.edges.find(e=>e.id==='jarvis-2-study-access'),floor),true);
  assert.equal(edgeInView(index,dataset.edges.find(e=>e.id==='jarvis-1-2-stairs'),floor),false);
});
test('stairs instructions follow the traveled direction and map bounds include the extension',()=>{
  const edge=dataset.edges.find(e=>e.id==='jarvis-1-2-stairs');
  assert.match(edgeDescription(index,edge,edge.b,edge.a),/Level 2 → Level 1/);
  const bounds=mapBounds(dataset,campus);
  assert.ok(bounds.y < -90);
  assert.ok(bounds.x < 510);
  assert.ok(mapBounds(dataset,floor).width < bounds.width);
});
