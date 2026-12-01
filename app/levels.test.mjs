import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {levelIndex,mapBounds,edgeDescription,routeClosure,edgeEnvironment,orderedPoints,routeLines,routeDirections} from './levels.mjs';
const dataset=JSON.parse(readFileSync(new URL('../data/datasets/north-campus-audited-v11.json',import.meta.url)));
const index=levelIndex(dataset);
const allEdges=new Map(dataset.edges.map(edge=>[edge.id,edge]));
const routeFor=(edge,reverse=false)=>({edges:[edge.id],nodes:reverse?[edge.b,edge.a]:[edge.a,edge.b]});

test('route fitting includes the exterior extension and can focus on a local route',()=>{
  const bounds=mapBounds(dataset);
  assert.ok(bounds.y < -90);
  assert.ok(bounds.x < 510);
  assert.ok(mapBounds(dataset,[[800,450],[900,550]]).width < bounds.width);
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
});
test('published Ellicott labels distinguish the entry and Registrar floors',()=>{
  const elevator=dataset.edges.find(edge=>edge.id==='academic-center-G-1-lift');
  assert.match(edgeDescription(index,elevator,elevator.a,elevator.b),/Level 1 → Level 2/);
  assert.equal(index.floors.get(index.nodes.get('fargo-kct').floorId).label,'Level 1');
  assert.equal(index.floors.get(index.nodes.get('fargo-l2-area-office').floorId).label,'Level 2');
});
test('the same doorway gives opposite directions with the correct floor',()=>{
  const edge=dataset.edges.find(e=>e.id==='lockwood-l2-outdoor-approach');
  const {a,b}=edge;
  assert.equal(edgeEnvironment(edge),'entrance');
  assert.match(edgeDescription(index,edge,a,b),/Enter Lockwood · Level 2/);
  assert.match(edgeDescription(index,edge,b,a),/Exit Lockwood · Level 2/);
  const covered=dataset.edges.find(e=>e.environment==='covered');
  assert.equal(covered.outdoorM,0);
  assert.match(edgeDescription(index,covered,covered.a,covered.b),/Mapped covered path/);
});

test('every edge has finite ordered vertices, with only campus geometry projected',()=>{
  for(const edge of dataset.edges){
    const a=index.nodes.get(edge.a),b=index.nodes.get(edge.b);
    const points=orderedPoints(index,edge);
    assert.deepEqual(points[0],[a.x,a.y],edge.id);
    assert.deepEqual(points.at(-1),[b.x,b.y],edge.id);
    assert.ok(points.flat().every(Number.isFinite),edge.id);
    assert.deepEqual(orderedPoints(index,edge,b.id),[...points].reverse(),edge.id);
    const visible=edge.connectionType==='building-passage'||['outdoor','covered'].includes(edge.environment)||
      edge.environment==='entrance'&&edge.geometryBasis==='osm';
    const lines=routeLines(index,routeFor(edge),allEdges);
    if(points.every(point=>point[0]===a.x&&point[1]===a.y)){
      assert.equal(lines.length,0,edge.id);
      continue;
    }
    if(visible){
      assert.equal(lines.length,1,edge.id);
      for(const [i,point] of points.entries())if(i){
        assert.notDeepEqual(point,points[i-1],edge.id);
        if(i>1){
          const before=points[i-2],previous=points[i-1],a=previous.map((value,k)=>value-before[k]),b=point.map((value,k)=>value-previous[k]);
          const cosine=(a[0]*b[0]+a[1]*b[1])/Math.hypot(...a)/Math.hypot(...b);
          assert.ok(cosine>-.965,`${edge.id}, vertex ${i-1}`);
        }
      }
      assert.deepEqual(lines[0].points,points,edge.id);
    }else{
      assert.deepEqual(lines,[],edge.id);
    }
  }
});

test('a contiguous mapped leg joins at a shared vertex; an interior gap is preserved',()=>{
  const nodes=new Map(['a','b','c','d','e'].map((id,x)=>[id,{x,y:0}]));
  const edges=new Map(['ab','bc','cd','de'].map((id,i)=>[id,{
    id,a:id[0],b:id[1],environment:i===2?'indoor':'outdoor'
  }]));
  const route={edges:[...edges.keys()],nodes:[...nodes.keys()]};
  assert.deepEqual(routeLines({nodes},route,edges).map(line=>line.points),[
    [[0,0],[1,0],[2,0]],[[3,0],[4,0]]
  ]);
});

test('the Baldy sidewalk stops at the door, where the text instructions take over',()=>{
  const walk=allEdges.get('osm-w1523800603-1');
  const entry=allEdges.get('entry-baldy-osm-n2409975688');
  const route={edges:[walk.id,entry.id],nodes:[walk.a,walk.b,entry.b]};
  assert.deepEqual(routeLines(index,route,allEdges).map(line=>line.points),[walk.points]);
  assert.ok(routeDirections(index,route,allEdges).some(step=>step.title==='Enter Baldy · Ground'));
});

test('elevator instructions group consecutive landings and disappear from the polyline',()=>{
  const edges=[...allEdges.values()].filter(e=>e.id==='student_union-1-2-lift'||e.id==='student_union-2-3-lift')
    .sort((a,b)=>a.id.localeCompare(b.id));
  assert.equal(edges.length,2);
  const a=edges[0].a,b=edges[0].b,c=edges[1].b;
  assert.equal(b,edges[1].a);
  const route={edges:edges.map(e=>e.id),nodes:[a,b,c]};
  assert.deepEqual(routeLines(index,route,allEdges),[]);
  const steps=routeDirections(index,route,allEdges);
  assert.match(steps[1].title,/Student Union, take the elevator up 2 floors to Level 3/);
  assert.equal(steps.length,3);
});

for(const edge of dataset.edges.filter(item=>item.connectionType==='building-passage')){
  test(`${edge.id} keeps the connection and names its real direction in the model`,()=>{
    for(const reverse of [false,true]){
      const route=routeFor(edge,reverse);
      const [a,b]=route.nodes.map(id=>index.nodes.get(id));
      const [line]=routeLines(index,route,allEdges);
      assert.equal(line.passageId,edge.id);
      assert.deepEqual(line.points,reverse?[...edge.points].reverse():edge.points);
      const step=routeDirections(index,route,allEdges)[1];
      assert.equal(step.buildingId,a.building);
      assert.ok(step.title.startsWith(index.floors.get(a.floorId).label));
      assert.ok(step.title.endsWith(index.buildings.get(b.building).short+' '+index.floors.get(b.floorId).label));
    }
  });
}
