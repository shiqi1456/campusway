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
export function nodeInView(index,node,view){
  return view.mode==='campus'?node.floorId===null||index.floors.get(node.floorId)?.level===0:
    node.building===view.buildingId&&node.floorId===view.floorId;
}
export const ENVIRONMENT_LABELS={indoor:'Indoors',outdoor:'Outdoors',covered:'Covered walkway',entrance:'Doorway transition'};
export const edgeEnvironment=edge=>edge.environment??(edge.outdoorM?'outdoor':'indoor');
export function previewView(node,edge){
  const environment=edge&&edgeEnvironment(edge);
  if(!node.building||node.routeContext==='outdoor'||environment==='outdoor'||environment==='covered')return {mode:'campus'};
  return {mode:'floor',buildingId:node.building,floorId:node.floorId};
}
export function edgeInView(index,edge,view){
  if(edge.connectionType==='building-passage')return false;
  const a=index.nodes.get(edge.a),b=index.nodes.get(edge.b);
  if(view.mode==='campus'&&edgeEnvironment(edge)!=='indoor'&&[a,b].some(n=>n.building===null))return true;
  return nodeInView(index,a,view)&&nodeInView(index,b,view);
}
export function passageLanding(index,edge,view){
  if(view.mode!=='floor'||edge.connectionType!=='building-passage')return null;
  const a=index.nodes.get(edge.a),b=index.nodes.get(edge.b);
  if(nodeInView(index,a,view))return {local:a,remote:b};
  if(nodeInView(index,b,view))return {local:b,remote:a};
  return null;
}
export function passagePoints(index,edge,view,from=edge.a){
  const a=index.nodes.get(edge.a),b=index.nodes.get(edge.b);
  let points=edge.points??[[a.x,a.y],[b.x,b.y]];
  if(view.mode==='floor'){
    const landing=passageLanding(index,edge,view);
    if(!landing)return null;
    const {local,remote}=landing;
    // The floor only shows a cue toward the other building.
    const next=(local===a?points.slice(1):points.slice(0,-1).reverse())
      .find(([x,y])=>x!==local.x||y!==local.y)??[remote.x,remote.y];
    const dx=next[0]-local.x,dy=next[1]-local.y;
    const length=Math.hypot(dx,dy);
    if(!length)return null;
    const fraction=Math.min(26,length/2)/length;
    points=[[local.x,local.y],[local.x+dx*fraction,local.y+dy*fraction]];
    return from===local.id?points:points.reverse();
  }
  return from===edge.a?points:[...points].reverse();
}
export function landingLabel(index,node){
  return `${index.buildings.get(node.building).short} · ${index.floors.get(node.floorId).label}`;
}
export function routeClosure(edgeIds,edgeIndex){
  const passages=edgeIds.filter(id=>edgeIndex.get(id).connectionType==='building-passage');
  if(passages.length)return {edges:passages,label:passages.length===1?'Close building passage':'Close building passages'};
  return {edges:edgeIds.length?[edgeIds[Math.floor(edgeIds.length/2)]]:[],label:'Close a route segment'};
}
export function mapBounds(dataset,view){
  const selected=view.mode==='floor'?dataset.buildings.filter(b=>b.id===view.buildingId):dataset.buildings;
  const points=selected.flatMap(b=>b.points.split(' ').map(p=>p.split(',').map(Number)));
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const padding=view.mode==='floor'?40:60;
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
