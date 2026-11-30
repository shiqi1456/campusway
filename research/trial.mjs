import {Graph,RoutingExperiment,serializableRecord} from './routing.mjs';
export function rng(seed){let state=seed>>>0;return ()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};}
export function gridDataset(size,random){
  const nodes=[],edges=[];for(let y=0;y<size;y++)for(let x=0;x<size;x++)nodes.push({id:`${x}:${y}`,x,y});
  const add=(a,b)=>edges.push({id:`${a}|${b}`,a,b,baseTimeS:8+Math.floor(random()*7),direction:'both',outdoorM:random()<.4?12:0});
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){if(x+1<size)add(`${x}:${y}`,`${x+1}:${y}`);if(y+1<size)add(`${x}:${y}`,`${x}:${y+1}`);}
  return {id:`synthetic-grid-${size}`,nodes,edges};
}
function median(values){const v=[...values].sort((a,b)=>a-b);return v.length%2?v[(v.length-1)/2]:(v[v.length/2-1]+v[v.length/2])/2;}
export function runTrial({seed=7,size=20,updates=40}={}){
  if(!Number.isInteger(seed)||!Number.isInteger(size)||!Number.isInteger(updates)||size<2||size>100||updates<1||updates>1000)throw new Error('Invalid trial configuration.');
  const random=rng(seed),data=gridDataset(size,random),graph=new Graph(data),session=new RoutingExperiment(graph,'0:0',`${size-1}:${size-1}`),records=[];
  records.push({...serializableRecord(session.initialize()),scenario:'initial'});
  for(let i=0;i<updates;i++){
    const type=i%4;let batch,scenario;
    if(type===3){const lambda=[0,.5,1,2][Math.floor(random()*4)];batch=data.edges.filter(e=>e.outdoorM).map(e=>({id:e.id,cost:e.baseTimeS+lambda*e.outdoorM}));scenario=`global-outdoor-${lambda}`;}
    else{const selected=data.edges[Math.floor(random()*data.edges.length)];batch=[{id:selected.id,cost:type===0?Infinity:type===1?selected.baseTimeS+30+Math.floor(random()*60):selected.baseTimeS}];scenario=['local-closure','congestion-increase','reopen-or-decrease'][type];}
    records.push({...serializableRecord(session.update(batch)),scenario});
  }
  const summary={};for(const method of ['dijkstra','astar','lpa','hybrid']){const initialMs=records[0].results[method].runtimeMs,updateTimes=records.slice(1).map(r=>r.results[method].runtimeMs);summary[method]={initialMs,medianUpdateMs:median(updateTimes),totalUpdateMs:updateTimes.reduce((s,t)=>s+t,0),totalExpanded:records.reduce((s,r)=>s+r.results[method].expanded,0),maxStoredEntries:Math.max(...records.map(r=>r.results[method].stateEntries))};}
  return {schema:'campusway-synthetic-trial/v1',recordedAt:new Date().toISOString(),seed,size,nodes:data.nodes.length,edges:data.edges.length,updates,correctnessPassed:records.every(r=>r.agreement),workload:data,query:{start:session.start,goal:session.goal},policy:{restartFraction:.25,minRestartEdges:3},notes:['Synthetic grid; not campus data.','All methods receive the same ordered cost updates.','null costs represent infinity / closure / unreachable.','Initial and update timers are separated. Rendering and validation are excluded from algorithm timers.','State entries are record counts, not peak memory measurements.','One run is diagnostic, not evidence of a general speedup.'],summary,records};
}
