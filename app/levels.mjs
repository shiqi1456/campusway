// Presentation helpers only. No route search or cost calculation runs here.
export function levelIndex(dataset){
  return {nodes:new Map(dataset.nodes.map(n=>[n.id,n])),floors:new Map(dataset.floors.map(f=>[f.id,f])),
    buildings:new Map(dataset.buildings.map(b=>[b.id,b]))};
}
export function placeLabel(index,node){
  if(!node.building)return node.label;
  const building=index.buildings.get(node.building),floor=index.floors.get(node.floorId);
  return `${building.short} › ${floor.label} › ${node.label.split(' · ').at(-1)}`;
}
export const ENVIRONMENT_LABELS={indoor:'Indoors',outdoor:'Outdoors',covered:'Covered walkway',entrance:'Doorway transition'};
export const edgeEnvironment=edge=>edge.environment??(edge.outdoorM?'outdoor':'indoor');
export function orderedPoints(index,edge,from=edge.a){
  const a=index.nodes.get(edge.a),b=index.nodes.get(edge.b);
  const points=edge.points??[[a.x,a.y],[b.x,b.y]];
  return from===edge.a?points:[...points].reverse();
}
const samePoint=(a,b)=>a[0]===b[0]&&a[1]===b[1];
export function routeLines(index,route,edges){
  const lines=[];
  let current=null;
  for(const [i,id] of route.edges.entries()){
    const edge=edges.get(id),context=edgeEnvironment(edge);
    const passage=edge.connectionType==='building-passage';
    if((context==='indoor'&&!passage)||(context==='entrance'&&edge.geometryBasis!=='osm')){
      // Hidden interior movement is a break in the campus projection.
      current=null;
      continue;
    }
    const points=orderedPoints(index,edge,route.nodes[i]).filter((point,j,all)=>!j||!samePoint(point,all[j-1]));
    if(points.length<2)continue;
    const steps=edge.connectionType==='outdoor-steps';
    if(!passage&&current?.context===context&&current.steps===steps&&samePoint(current.points.at(-1),points[0])){
      current.points.push(...points.slice(1));
    }else{
      const line={context,points,passageId:passage?id:null,steps};
      lines.push(line);
      current=passage?null:line;
    }
  }
  return lines;
}
export function routeClosure(edgeIds,edgeIndex){
  const passages=edgeIds.filter(id=>edgeIndex.get(id).connectionType==='building-passage');
  if(passages.length)return {edges:passages,label:passages.length===1?'Close building passage':'Close building passages'};
  return {edges:edgeIds.length?[edgeIds[Math.floor(edgeIds.length/2)]]:[],label:'Close a route segment'};
}
export function mapBounds(dataset,routePoints=[]){
  const points=routePoints.length?routePoints:dataset.buildings.flatMap(b=>b.points.split(' ').map(p=>p.split(',').map(Number)));
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const padding=60;
  return {x:Math.min(...xs)-padding,y:Math.min(...ys)-padding,
    width:Math.max(...xs)-Math.min(...xs)+padding*2,height:Math.max(...ys)-Math.min(...ys)+padding*2};
}
export function edgeDescription(index,edge,fromId,toId){
  const from=index.nodes.get(fromId),to=index.nodes.get(toId);
  if(edge.connectionType==='building-passage'){
    const label=node=>`${index.buildings.get(node.building).short} ${index.floors.get(node.floorId).label}`;
    const evidence={
      'historical-reference-estimated-endpoint':'historical reference, estimated endpoint',
      'public-reference-inferred-floor':'estimated landing floor, distance and time',
    }[edge.topologySource]??'estimated distance and time';
    return `Building passage · ${label(from)} → ${label(to)} · ${evidence}${edge.evidenceNote?' · '+edge.evidenceNote:''}`;
  }
  if(edge.connectionType==='outdoor-steps')return `Mapped outdoor steps · ${Math.round(edge.lengthM)} m · estimated time`;
  if(['stairs','elevator'].includes(edge.connectionType))
    return `${edge.connectionType==='stairs'?'Stairs':'Elevator'} · ${index.floors.get(from.floorId).label} → ${index.floors.get(to.floorId).label} · modeled`;
  if(edge.environment==='entrance'){
    const arriving=to.routeContext==='indoor'||from.routeContext==='outdoor';
    const target=arriving?to:from;
    return `${arriving?'Enter':'Exit'} ${index.buildings.get(target.building).short} · ${index.floors.get(target.floorId).label} · estimated approach`;
  }
  if(edge.environment==='covered')return `Mapped covered path · ${Math.round(edge.lengthM)} m · estimated time`;
  if(edge.geometryBasis==='osm')return `${edge.pathType==='crossing'?'Mapped crossing':'Mapped walk'} · ${Math.round(edge.lengthM)} m · estimated time`;
  return `${edge.outdoorM?'Estimated outdoor link':'Estimated indoor link'}${from.floorId===to.floorId&&from.floorId?' · '+index.floors.get(from.floorId).label:''} · ${Math.round(edge.lengthM)} m modeled`;
}

export function routeDirections(index,route,edges){
  const start=index.nodes.get(route.nodes[0]),end=index.nodes.get(route.nodes.at(-1));
  if(!start||!end)return [];
  const steps=[{title:`Start at ${placeLabel(index,start)}`}];
  const floor=node=>index.floors.get(node.floorId);
  const building=node=>index.buildings.get(node.building)?.short;
  for(let i=0;i<route.edges.length;){
    const edge=edges.get(route.edges[i]),type=edge.connectionType,context=edgeEnvironment(edge);
    const from=index.nodes.get(route.nodes[i]),to=index.nodes.get(route.nodes[i+1]);
    const detail=edgeDescription(index,edge,from.id,to.id);
    if(type==='building-passage'||context==='entrance'){
      const kind=/tunnel/i.test(edge.label)?'Tunnel':/bridge/i.test(edge.label)?'Bridge':'Passage';
      const mapLabel=type==='building-passage'?`${floor(from).label} ${kind.toLowerCase()} → ${building(to)} ${floor(to).label}`:null;
      steps.push({title:mapLabel??detail.split(' · estimated approach')[0],detail:mapLabel?detail:'',
        context,buildingId:from.building,mapLabel,source:edge.sourceUrl});
      i++;
      continue;
    }
    if(type==='stairs'||type==='elevator'){
      const startLevel=floor(from).level,sign=Math.sign(floor(to).level-startLevel);
      let j=i+1,arrival=to;
      while(j<route.edges.length&&edges.get(route.edges[j]).connectionType===type){
        const next=index.nodes.get(route.nodes[j+1]);
        if(next.building!==from.building||Math.sign(floor(next).level-floor(arrival).level)!==sign)break;
        arrival=next;j++;
      }
      const count=Math.abs(floor(arrival).level-startLevel),mode=type==='stairs'?'stairs':'elevator';
      const direction=sign>0?'up':'down',label=floor(arrival).label;
      steps.push({title:`In ${building(from)}, take the ${mode} ${direction} ${count} ${count===1?'floor':'floors'} to ${label}`,
        context,buildingId:from.building,mapLabel:`${type==='stairs'?'Stairs':'Elevator'} ${direction} to ${label}`});
      i=j;
      continue;
    }
    const walkType=item=>item.connectionType==='outdoor-steps'?'outdoor-steps':edgeEnvironment(item);
    const category=walkType(edge);
    let j=i+1,length=edge.lengthM;
    while(j<route.edges.length){
      const next=edges.get(route.edges[j]);
      if(['building-passage','stairs','elevator'].includes(next.connectionType)||walkType(next)!==category)break;
      length+=next.lengthM;j++;
    }
    const where=context==='indoor'?`Walk inside ${building(from)} on ${floor(from).label}`:
      category==='outdoor-steps'?'Take the outdoor steps':context==='covered'?'Follow the covered walkway':'Follow the outdoor path';
    steps.push({title:where,detail:`${Math.round(length)} m modeled`,context});
    i=j;
  }
  steps.push({title:`Arrive at ${placeLabel(index,end)}`});
  return steps;
}
