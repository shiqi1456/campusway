import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {levelIndex,nodeInView,edgeInView,mapBounds,edgeDescription,routeClosure,edgeEnvironment,previewView} from './levels.mjs';
const dataset=JSON.parse(readFileSync(new URL('../data/datasets/north-campus-context-v10.json',import.meta.url)));
const index=levelIndex(dataset),campus={mode:'campus'},floor={mode:'floor',buildingId:'jarvis',floorId:'jarvis:2'};
test('campus and floor views show only their own topology',()=>{
  assert.equal(nodeInView(index,index.nodes.get('jarvis-2-study'),campus),false);
  assert.equal(nodeInView(index,index.nodes.get('jarvis-2-study'),floor),true);
  assert.equal(nodeInView(index,index.nodes.get('furnas-2-study'),floor),false);
  assert.equal(nodeInView(index,dataset.nodes.find(n=>n.spaceType==='crossing'),campus),true);
  assert.equal(edgeInView(index,dataset.edges.find(e=>e.id==='jarvis-2-study-access'),floor),true);
  assert.equal(edgeInView(index,dataset.edges.find(e=>e.id==='jarvis-1-2-stairs'),floor),false);
});
test('transfer directions and the upper-level public entrance render in their intended views',()=>{
  const passage=dataset.edges.find(e=>e.id==='baldy-lockwood-l1');
  assert.match(edgeDescription(index,passage,passage.a,passage.b),/Baldy Level 1 → Lockwood Level 1/);
  assert.match(edgeDescription(index,passage,passage.b,passage.a),/Lockwood Level 1 → Baldy Level 1/);
  assert.equal(edgeInView(index,passage,campus),false);
  const approach=dataset.edges.find(e=>e.id==='lockwood-l2-outdoor-approach');
  assert.equal(edgeInView(index,approach,campus),true);
});
test('stairs instructions follow the traveled direction and map bounds include the extension',()=>{
  const edge=dataset.edges.find(e=>e.id==='jarvis-1-2-stairs');
  assert.match(edgeDescription(index,edge,edge.b,edge.a),/Level 2 → Level 1/);
  const bounds=mapBounds(dataset,campus);
  assert.ok(bounds.y < -90);
  assert.ok(bounds.x < 510);
  assert.ok(mapBounds(dataset,floor).width < bounds.width);
});
test('the closure control groups both Union passages and labels their floors',()=>{
  const edges=new Map(dataset.edges.map(edge=>[edge.id,edge]));
  const tunnel=edges.get('knox-union-g-l1'),bridge=edges.get('union-lockwood-l3-l2');
  const stairs='student_union-1-2-stairs';
  assert.match(edgeDescription(index,tunnel,tunnel.a,tunnel.b),/Knox Ground → Student Union Level 1.*estimated landing floor/);
  assert.match(edgeDescription(index,bridge,bridge.a,bridge.b),/Student Union Level 3 → Lockwood Level 2/);
  assert.deepEqual(routeClosure([tunnel.id,stairs,bridge.id],edges),{edges:[tunnel.id,bridge.id],label:'Close building passages'});
  assert.deepEqual(routeClosure([stairs],edges).edges,[stairs]);
  assert.deepEqual(routeClosure([],edges).edges,[]);
});
test('Commons, Bell and Furnas expose their distinct floor labels and closure batch',()=>{
  const edges=new Map(dataset.edges.map(edge=>[edge.id,edge]));
  const ids=['union-commons-l2','union-bell-l2','bell-furnas-l3-l2'];
  const commons=edges.get(ids[0]),furnas=edges.get(ids[2]);
  assert.match(edgeDescription(index,commons,commons.b,commons.a),/UB Commons Level 2 → Student Union Level 2.*availability is unverified/);
  assert.match(edgeDescription(index,furnas,furnas.a,furnas.b),/Bell Level 3 → Furnas Level 2/);
  assert.deepEqual(routeClosure([...ids,'bell-2-3-lift'],edges).edges,ids);
});
test('the Slee bridge points to Level 2 and the CFA kiosk retains its basement scope',()=>{
  const passage=dataset.edges.find(edge=>edge.id==='baird-slee-l2');
  assert.match(edgeDescription(index,passage,passage.a,passage.b),/Baird Hall Level 2 → Slee Hall Level 2/);
  assert.equal(index.nodes.get('cfa-b-print-kiosk').floorId,'cfa:B');
  assert.equal(nodeInView(index,index.nodes.get('cfa-b-print-kiosk'),campus),false);
});
test('published Ellicott labels distinguish the entry and Registrar floors',()=>{
  const elevator=dataset.edges.find(edge=>edge.id==='academic-center-G-1-lift');
  assert.match(edgeDescription(index,elevator,elevator.a,elevator.b),/Level 1 → Level 2/);
  assert.equal(index.floors.get(index.nodes.get('fargo-kct').floorId).label,'Level 1');
  assert.equal(index.floors.get(index.nodes.get('fargo-l2-area-office').floorId).label,'Level 2');
});
test('the same doorway gives opposite directions and previews the correct floor',()=>{
  const edge=dataset.edges.find(e=>e.id==='lockwood-l2-outdoor-approach');
  const {a,b}=edge;
  assert.equal(edgeEnvironment(edge),'entrance');
  assert.match(edgeDescription(index,edge,a,b),/Enter Lockwood · Level 2/);
  assert.match(edgeDescription(index,edge,b,a),/Exit Lockwood · Level 2/);
  assert.deepEqual(previewView(index.nodes.get(a),edge),{mode:'campus'});
  assert.deepEqual(previewView(index.nodes.get(b),edge),{mode:'floor',buildingId:'lockwood',floorId:'lockwood:2'});
  const covered=dataset.edges.find(e=>e.environment==='covered');
  assert.equal(covered.outdoorM,0);
  assert.match(edgeDescription(index,covered,covered.a,covered.b),/Mapped covered path/);
});
