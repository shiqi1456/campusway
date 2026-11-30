import {Graph,RoutingExperiment,equalCost,validRoute} from './routing.mjs';
import {readFile} from 'node:fs/promises';
const file=process.argv[2];if(!file)throw new Error('Usage: node research/replay-session.mjs path/to/campusway-session.json');
const saved=JSON.parse(await readFile(file,'utf8'));
if(saved.schema!=='campusway-session/v1'||!Array.isArray(saved.records))throw new Error('Not a CampusWay session export.');
const graph=new Graph(saved.dataset);let experiment=null,checked=0;
for(const event of saved.records){
  const updates=event.costSnapshot.map(({id,cost})=>({id,cost:cost===null?Infinity:cost}));let actual;
  if(event.phase==='initial'){graph.update(updates);experiment=new RoutingExperiment(graph,event.origin,event.destination);actual=experiment.initialize();}
  else{if(!experiment||event.origin!==experiment.start||event.destination!==experiment.goal)throw new Error('Update without matching query initialization.');actual=experiment.update(updates);}
  if(!actual.agreement)throw new Error('Replayed methods disagree.');
  for(const method of ['dijkstra','astar','lpa','hybrid']){const expected={...event.results[method],cost:event.results[method].cost===null?Infinity:event.results[method].cost};if(!equalCost(actual.results[method].cost,expected.cost)||!validRoute(graph,event.origin,event.destination,expected))throw new Error(`Replayed result differs at event ${checked}, ${method}.`);}
  checked++;
}
console.log(JSON.stringify({file,replayedEvents:checked,allCostsAndRecordedPathsValid:true},null,2));
