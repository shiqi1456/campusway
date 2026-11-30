// Independent routing core. All search, decision and cache work is timed here;
// DOM rendering and the separate correctness comparison are outside these timers.
export const equalCost=(a,b)=>a===b || (Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-7);
const cmp=(a,b)=>a===b?0:a<b?-1:1;
const keyCmp=(a,b)=>cmp(a[0],b[0])||cmp(a[1],b[1]);
export class Heap{
  constructor(compare){this.values=[];this.compare=compare;}
  push(item){const a=this.values;a.push(item);let i=a.length-1;while(i){const p=(i-1)>>1;if(this.compare(a[p],item)<=0)break;a[i]=a[p];i=p;}a[i]=item;}
  pop(){const a=this.values;if(!a.length)return null;const top=a[0],last=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let c=i*2+1;if(c+1<a.length&&this.compare(a[c+1],a[c])<0)c++;if(this.compare(last,a[c])<=0)break;a[i]=a[c];i=c;}a[i]=last;}return top;}
  peek(){return this.values[0]||null;}
}
class KeyQueue{
  constructor(){this.active=new Map();this.stamp=0;this.heap=new Heap((a,b)=>keyCmp(a.key,b.key)||cmp(a.id,b.id));}
  set(id,key){const entry={id,key,stamp:++this.stamp};this.active.set(id,entry);this.heap.push(entry);if(this.heap.values.length>Math.max(64,this.active.size*4))this.compact();}
  delete(id){this.active.delete(id);}
  clean(){while(this.heap.peek()&&this.active.get(this.heap.peek().id)!==this.heap.peek())this.heap.pop();}
  top(){this.clean();return this.heap.peek()?.key||[Infinity,Infinity];}
  pop(){this.clean();const v=this.heap.pop();if(v)this.active.delete(v.id);return v;}
  compact(){this.heap=new Heap((a,b)=>keyCmp(a.key,b.key)||cmp(a.id,b.id));for(const item of this.active.values())this.heap.push(item);}
}
export class Graph{
  constructor(data){
    this.nodes=new Map();this.edges=new Map();this.out=new Map();this.in=new Map();this.costs=new Map();this.version=0;this.alpha=Infinity;
    for(const node of data.nodes){if(this.nodes.has(node.id)||!Number.isFinite(node.x)||!Number.isFinite(node.y))throw new Error('Invalid or duplicate node.');this.nodes.set(node.id,node);this.out.set(node.id,[]);this.in.set(node.id,[]);}
    for(const edge of data.edges){
      if(this.edges.has(edge.id)||!this.nodes.has(edge.a)||!this.nodes.has(edge.b)||!Number.isFinite(edge.baseTimeS)||edge.baseTimeS<0)throw new Error('Invalid edge.');
      this.edges.set(edge.id,edge);this.costs.set(edge.id,edge.baseTimeS);
      this.out.get(edge.a).push({to:edge.b,id:edge.id});this.in.get(edge.b).push({from:edge.a,id:edge.id});
      if(edge.direction!=='forward'){this.out.get(edge.b).push({to:edge.a,id:edge.id});this.in.get(edge.a).push({from:edge.b,id:edge.id});}
      const a=this.nodes.get(edge.a),b=this.nodes.get(edge.b),d=Math.hypot(a.x-b.x,a.y-b.y);if(d)this.alpha=Math.min(this.alpha,edge.baseTimeS/d);
    }
    if(!Number.isFinite(this.alpha))this.alpha=0;
  }
  heuristic(goal){const target=this.nodes.get(goal);if(!target)throw new Error('Unknown destination.');return id=>{const n=this.nodes.get(id);return this.alpha*Math.hypot(n.x-target.x,n.y-target.y);};}
  update(updates){
    const changed=[];const seen=new Set();
    for(const {id,cost} of updates){const edge=this.edges.get(id);if(!edge||seen.has(id)||cost!==Infinity&&(!Number.isFinite(cost)||cost<edge.baseTimeS))throw new Error('Updates require existing edge IDs and costs at least their fixed baseline.');seen.add(id);if(this.costs.get(id)!==cost)changed.push({id,oldCost:this.costs.get(id),newCost:cost,a:edge.a,b:edge.b,direction:edge.direction});}
    for(const c of changed)this.costs.set(c.id,c.newCost);if(changed.length)this.version++;
    return changed;
  }
}
function checkQuery(graph,start,goal){if(!graph.nodes.has(start)||!graph.nodes.has(goal))throw new Error('Unknown start or destination.');}
function routeFromParents(start,goal,parents,cost){
  if(!Number.isFinite(cost))return {cost:Infinity,nodes:[],edges:[]};
  const nodes=[goal],edges=[],seen=new Set([goal]);let v=goal;
  while(v!==start){const p=parents.get(v);if(!p||seen.has(p.from))throw new Error('Invalid shortest-path parent chain.');edges.push(p.id);nodes.push(p.from);seen.add(p.from);v=p.from;}
  return {cost,nodes:nodes.reverse(),edges:edges.reverse()};
}
export function freshSearch(graph,start,goal,{astar=false,full=false}={}){
  checkQuery(graph,start,goal);const h=astar?graph.heuristic(goal):()=>0;
  const distances=new Map([[start,0]]),parents=new Map(),closed=new Set(),heap=new Heap((a,b)=>cmp(a.f,b.f)||cmp(a.g,b.g)||cmp(a.id,b.id));
  let expanded=0,relaxations=0,peakQueue=1;heap.push({id:start,g:0,f:h(start)});
  while(heap.peek()){
    const u=heap.pop();if(closed.has(u.id)||u.g!==distances.get(u.id))continue;closed.add(u.id);expanded++;
    if(u.id===goal&&!full)break;
    for(const e of graph.out.get(u.id)){const c=graph.costs.get(e.id);if(!Number.isFinite(c))continue;relaxations++;const d=u.g+c;
      if(d<(distances.get(e.to)??Infinity)){distances.set(e.to,d);parents.set(e.to,{from:u.id,id:e.id});heap.push({id:e.to,g:d,f:d+h(e.to)});peakQueue=Math.max(peakQueue,heap.values.length);}}
  }
  return {...routeFromParents(start,goal,parents,distances.get(goal)??Infinity),expanded,relaxations,peakQueue,stateEntries:distances.size+parents.size+closed.size+heap.values.length,distances,visited:[...closed]};
}
export class LPAStar{
  constructor(graph,start,goal){
    checkQuery(graph,start,goal);this.graph=graph;this.start=start;this.goal=goal;this.h=graph.heuristic(goal);this.g=new Map();this.rhs=new Map();this.queue=new KeyQueue();this.rhs.set(start,0);this.queue.set(start,this.key(start));this.stateVersion=graph.version;
  }
  gv(id){return this.g.get(id)??Infinity;}
  rv(id){return this.rhs.get(id)??Infinity;}
  key(id){const m=Math.min(this.gv(id),this.rv(id));return [m+this.h(id),m];}
  updateVertex(id){
    if(id!==this.start){let best=Infinity;for(const e of this.graph.in.get(id))best=Math.min(best,this.gv(e.from)+this.graph.costs.get(e.id));this.rhs.set(id,best);}
    this.queue.delete(id);if(!equalCost(this.gv(id),this.rv(id)))this.queue.set(id,this.key(id));
  }
  notify(changes){const affected=new Set();for(const c of changes){affected.add(c.b);if(c.direction!=='forward')affected.add(c.a);}for(const id of affected)this.updateVertex(id);this.stateVersion=this.graph.version;}
  stateEntries(){return this.g.size+this.rhs.size+this.queue.active.size+this.queue.heap.values.length;}
  compute(){
    if(this.stateVersion!==this.graph.version)throw new Error('LPA* state version is stale; notify every graph update before reuse.');
    let expanded=0,relaxations=0,peakQueue=this.queue.active.size;const visited=[];
    while(keyCmp(this.queue.top(),this.key(this.goal))<0 || !equalCost(this.rv(this.goal),this.gv(this.goal))){
      const item=this.queue.pop();if(!item)throw new Error('LPA* queue invariant violated.');const u=item.id;expanded++;visited.push(u);
      if(this.gv(u)>this.rv(u)){this.g.set(u,this.rv(u));for(const e of this.graph.out.get(u)){this.updateVertex(e.to);relaxations++;}}
      else{this.g.set(u,Infinity);this.updateVertex(u);for(const e of this.graph.out.get(u)){this.updateVertex(e.to);relaxations++;}}
      peakQueue=Math.max(peakQueue,this.queue.active.size);
    }
    return {...this.route(),expanded,relaxations,peakQueue,stateEntries:this.stateEntries(),visited};
  }
  route(){
    const cost=this.gv(this.goal);if(!Number.isFinite(cost))return {cost:Infinity,nodes:[],edges:[]};
    // Search the tight predecessor graph, rather than greedily following ties;
    // the visited set also makes reconstruction safe with zero-cost cycles.
    const work=[this.goal],seen=new Set(work),next=new Map();
    for(let i=0;i<work.length&&!seen.has(this.start);i++)for(const e of this.graph.in.get(work[i])){
      const c=this.graph.costs.get(e.id);if(!seen.has(e.from)&&Number.isFinite(c)&&Number.isFinite(this.gv(e.from))&&equalCost(this.gv(e.from)+c,this.gv(work[i]))){seen.add(e.from);next.set(e.from,{to:work[i],id:e.id});work.push(e.from);}
    }
    if(!seen.has(this.start))throw new Error('LPA* could not reconstruct a tight path.');
    const nodes=[this.start],edges=[];let v=this.start;while(v!==this.goal){const e=next.get(v);edges.push(e.id);nodes.push(e.to);v=e.to;}return {cost,nodes,edges};
  }
  rebuild(fullResult){this.g=new Map(fullResult.distances);this.rhs=new Map(fullResult.distances);this.rhs.set(this.start,0);this.queue=new KeyQueue();this.stateVersion=this.graph.version;}
}
export function safeReuse(previous,changes){
  if(!previous||!Number.isFinite(previous.cost))return false;
  const route=new Set(previous.edges);
  return changes.every(c=>c.newCost>=c.oldCost && (!route.has(c.id)||c.oldCost===c.newCost));
}
export class HybridPlanner{
  constructor(graph,start,goal,{restartFraction=.25}={}){this.graph=graph;this.start=start;this.goal=goal;this.lpa=new LPAStar(graph,start,goal);this.previous=null;this.restartFraction=restartFraction;}
  run(changes,initial=false){
    if(initial){const result=this.lpa.compute();this.previous=result;return {...result,action:'initialize',reason:'New start–destination query; build search state.'};}
    // Apply every update even when reusing the route. Queue maintenance is timed.
    this.lpa.notify(changes);
    if(safeReuse(this.previous,changes))return {...this.previous,expanded:0,relaxations:0,peakQueue:this.lpa.queue.active.size,stateEntries:this.lpa.stateEntries(),visited:[],action:'reuse',reason:'No cost decreases; every edge on the old optimal route is unchanged.'};
    let result;
    if(changes.length>=3&&changes.length/this.graph.edges.size>=this.restartFraction){result=freshSearch(this.graph,this.start,this.goal,{full:true});this.lpa.rebuild(result);result={...result,stateEntries:this.lpa.g.size+this.lpa.rhs.size,action:'recompute',reason:'Update batch reached the exploratory restart threshold; a full Dijkstra tree rebuilt the cache.'};}
    else result={...this.lpa.compute(),action:'repair',reason:'Safe reuse does not apply; repair inconsistent LPA* states.'};
    this.previous=result;return result;
  }
}
function measured(fn){const t=performance.now(),result=fn();return {...result,runtimeMs:performance.now()-t};}
export class RoutingExperiment{
  constructor(graph,start,goal,options={}){checkQuery(graph,start,goal);this.graph=graph;this.start=start;this.goal=goal;this.options=options;this.lpa=null;this.hybrid=null;this.history=[];}
  initialize(){
    return this.run([],true);
  }
  update(updates){const t=performance.now(),changes=this.graph.update(updates),graphUpdateMs=performance.now()-t;return this.run(changes,false,graphUpdateMs);}
  run(changes,initial=false,graphUpdateMs=0){
    const g=this.graph,s=this.start,t=this.goal;
    const results={dijkstra:measured(()=>freshSearch(g,s,t)),astar:measured(()=>freshSearch(g,s,t,{astar:true})),
      lpa:measured(()=>{if(initial)this.lpa=new LPAStar(g,s,t);else this.lpa.notify(changes);return {...this.lpa.compute(),action:initial?'initialize':'repair'};}),
      hybrid:measured(()=>{if(initial)this.hybrid=new HybridPlanner(g,s,t,this.options);return this.hybrid.run(changes,initial);})};
    const validationStart=performance.now(),reference=results.dijkstra.cost;
    const agreement=Object.values(results).every(r=>equalCost(reference,r.cost)&&validRoute(g,s,t,r));
    const validationMs=performance.now()-validationStart;
    const record={phase:initial?'initial':'update',version:g.version,changes,graphUpdateMs,validationMs,agreement,results};this.history.push(record);return record;
  }
}
export function validRoute(graph,start,goal,result){
  if(!Number.isFinite(result.cost))return result.nodes.length===0&&result.edges.length===0;
  if(result.nodes[0]!==start||result.nodes.at(-1)!==goal||result.edges.length!==result.nodes.length-1)return false;
  let cost=0;for(let i=0;i<result.edges.length;i++){const e=graph.edges.get(result.edges[i]),a=result.nodes[i],b=result.nodes[i+1];if(!e||!(e.a===a&&e.b===b||e.direction!=='forward'&&e.a===b&&e.b===a))return false;cost+=graph.costs.get(e.id);}return equalCost(cost,result.cost);
}
export function serializableRecord(record){
  return {...record,changes:record.changes.map(c=>({...c,oldCost:Number.isFinite(c.oldCost)?c.oldCost:null,newCost:Number.isFinite(c.newCost)?c.newCost:null})),results:Object.fromEntries(Object.entries(record.results).map(([k,r])=>[k,{cost:Number.isFinite(r.cost)?r.cost:null,nodes:r.nodes,edges:r.edges,runtimeMs:r.runtimeMs,expanded:r.expanded,relaxations:r.relaxations,peakQueue:r.peakQueue,stateEntries:r.stateEntries,action:r.action||'fresh',reason:r.reason||''}]))};
}
