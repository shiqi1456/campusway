// Pure graph-data rules. No DOM, browser storage or source-file mutation here.
export const SCHEMA = 'ub-route-annotations/v1';
export const NODE_TYPES = {entrance:'Building entrance',junction:'Corridor junction',turn:'Passage bend',stairs:'Stair landing',elevator:'Elevator landing',transition:'Indoor/outdoor transition',door:'Public-area door'};
export const EDGE_KINDS = {indoor:'Indoor passage',outdoor:'Outdoor passage',mixed:'Mixed indoor/outdoor',bridge:'Bridge / Connector'};
export const DIRECTIONS = {both:'Both directions',forward:'Start to end only'};
export const VERIFICATIONS = {pending:'Pending verification',verified:'Connection verified'};
export const AVAILABILITY = {unknown:'Current status unknown',open:'Open',closed:'Closed'};
export const WEIGHT_SOURCES = {unknown:'Unknown',measured:'Field measurement',scaled:'Calibrated measurement',estimate:'Estimate',assumption:'Experimental assumption'};
export const BUILDINGS = {capen:'Capen Hall',talbert:'Talbert Hall',norton:'Norton Hall',knox:'Knox Hall',student_union:'Student Union',obrian:'O’Brian Hall',lockwood:'Lockwood'};
export function emptyProject(){return {schema:SCHEMA,nodes:[],edges:[]};}
export function copy(value){return structuredClone(value);}
export function uid(prefix){return `${prefix}-${globalThis.crypto.randomUUID()}`;}
const pointOK = p => p && Number.isFinite(p.x) && Number.isFinite(p.y) && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;
const near = (a,b) => Math.abs(a.x-b.x) < 1e-8 && Math.abs(a.y-b.y) < 1e-8;
const textOK = (s,max=2000) => typeof s === 'string' && s.length <= max;
const dateOK = s => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0,10) === s;
export function validateProject(project, catalog){
  const errors=[];
  if(!project || project.schema !== SCHEMA || !Array.isArray(project.nodes) || !Array.isArray(project.edges)) return ['Invalid file format; use an exported v1 route annotation JSON. '];
  if(project.nodes.length > 10000 || project.edges.length > 20000) return ['File exceeds supported limits (10,000 Node / 20,000 Passage). '];
  const maps = new Map(catalog.map(m=>[m.id,m]));
  const ids = new Set(); const nodes = new Map();
  function idOK(id){if(!textOK(id,100) || !id || ids.has(id))return false;ids.add(id);return true;}
  for(const n of project.nodes){
    if(!n || !idOK(n.id)){errors.push('Node ID is missing or duplicated.');continue;}
    nodes.set(n.id,n);
    const m=maps.get(n.mapId);
    if(!m || !m.building_ids.includes(n.buildingId) || n.floor !== m.floor)errors.push(`${n.id}: Map, building or floor does not match.`);
    if(!pointOK(n))errors.push(`${n.id}: Node coordinates must be within 0–1 .`);
    if(!Object.hasOwn(NODE_TYPES,n.type) || !textOK(n.label,160) || !n.label.trim() || !textOK(n.notes))errors.push(`${n.id}: Invalid node properties.`);
  }
  for(const e of project.edges){
    if(!e || !idOK(e.id)){errors.push('Passage ID is missing or conflicts with another object.');continue;}
    const a=nodes.get(e.from),b=nodes.get(e.to);
    if(!a || !b || e.from === e.to){errors.push(`${e.id}: A passage needs two distinct existing endpoints.`);continue;}
    if(!maps.has(e.mapId) || a.mapId !== e.mapId || b.mapId !== e.mapId)errors.push(`${e.id}: Only same-map connections are supported.`);
    if(!Array.isArray(e.points) || e.points.length<2 || e.points.length>1000 || !e.points.every(pointOK) || !near(e.points[0],a) || !near(e.points.at(-1),b))errors.push(`${e.id}: Invalid polyline coordinates or endpoint alignment.`);
    if(!Object.hasOwn(EDGE_KINDS,e.kind) || !Object.hasOwn(DIRECTIONS,e.direction) || !Object.hasOwn(VERIFICATIONS,e.connectionVerification) || !Object.hasOwn(AVAILABILITY,e.availability) || !Object.hasOwn(WEIGHT_SOURCES,e.weightSource))errors.push(`${e.id}: Invalid passage status.`);
    if(!textOK(e.label,160) || !e.label.trim() || !textOK(e.notes) || !textOK(e.evidence) || !textOK(e.verifiedAt,10) || !textOK(e.weightEvidence))errors.push(`${e.id}: Invalid or excessively long text.`);
    if(e.verifiedAt && !dateOK(e.verifiedAt))errors.push(`${e.id}: Invalid verification date.`);
    if(e.connectionVerification === 'verified' && (!e.evidence?.trim() || !dateOK(e.verifiedAt)))errors.push(`${e.id}: Provide evidence and a valid date before marking verified.`);
    for(const key of ['lengthM','baseTimeS','outdoorLengthM'])if(e[key] !== null && (!Number.isFinite(e[key]) || e[key]<0 || (key !== 'outdoorLengthM' && e[key] === 0)))errors.push(`${e.id}: Lengths and times must be positive; leave unknown values blank. Outdoor length may be 0. `);
    if(e.lengthM !== null && e.outdoorLengthM !== null && e.outdoorLengthM > e.lengthM)errors.push(`${e.id}: Outdoor length cannot exceed total length.`);
    if(e.kind === 'indoor' && e.outdoorLengthM !== null && e.outdoorLengthM !== 0)errors.push(`${e.id}: Indoor passages must have outdoor length 0 or unknown.`);
    if([e.lengthM,e.baseTimeS,e.outdoorLengthM].some(v=>v!==null) && (e.weightSource === 'unknown' || !e.weightEvidence?.trim()))errors.push(`${e.id}: Provide a weight source and evidence for length or time values.`);
  }
  return [...new Set(errors)].slice(0,12);
}
export function makeNode(map,buildingId,x,y,label){return {id:uid('n'),mapId:map.id,buildingId,floor:map.floor,x,y,type:'junction',label,notes:''};}
export function makeEdge(mapId,from,to,points,label){return {id:uid('e'),mapId,from,to,points:copy(points),label,kind:'indoor',direction:'both',connectionVerification:'pending',evidence:'',verifiedAt:'',availability:'unknown',lengthM:null,baseTimeS:null,outdoorLengthM:null,weightSource:'unknown',weightEvidence:'',notes:''};}
export function moveNode(project,id,x,y){
  const n=project.nodes.find(n=>n.id===id);if(!n)return;n.x=x;n.y=y;
  for(const e of project.edges){if(e.from===id)e.points[0]={x,y};if(e.to===id)e.points[e.points.length-1]={x,y};}
}
export function removeNode(project,id){project.nodes=project.nodes.filter(n=>n.id!==id);project.edges=project.edges.filter(e=>e.from!==id && e.to!==id);}
export function exportProject(project,catalog){
  const used=new Set([...project.nodes.map(n=>n.mapId),...project.edges.map(e=>e.mapId)]);
  return {...copy(project),exportedAt:new Date().toISOString(),coordinateSystem:'normalized-per-map-image',maps:catalog.filter(m=>used.has(m.id)).map(m=>({id:m.id,label:m.label,floor:m.floor,source_path:m.source_path,source_url:m.source_url,source_pdf_page:m.source_pdf_page,crop_fractions:m.crop_fractions,additional_rotation_degrees:m.additional_rotation_degrees,preview:m.preview,vintage:m.vintage,source_sha256:m.source_sha256,preview_sha256:m.preview_sha256,image_width:m.image_width,image_height:m.image_height})),notes:'Annotations are drafts unless individually verified. Map coordinates are not measured distances.'};
}
export function readProject(data,catalog){
  const errors=validateProject(data,catalog);
  if(data?.coordinateSystem !== 'normalized-per-map-image')errors.push('Coordinate system mismatch.');
  if(!Array.isArray(data?.maps))errors.push('Missing source-map metadata.');
  else {
    const known=new Map(catalog.map(m=>[m.id,m])); const supplied=new Map();
    for(const m of data.maps){const original=known.get(m?.id);if(!original || supplied.has(m.id) || ['floor','source_path','source_url','source_pdf_page','preview','vintage','additional_rotation_degrees','crop_fractions','source_sha256','preview_sha256','image_width','image_height'].some(k=>JSON.stringify(m[k])!==JSON.stringify(original[k])))errors.push('Map source or version mismatch; do not mix coordinates from different revisions.');else supplied.set(m.id,m);}
    if(data.nodes?.some(n=>!supplied.has(n.mapId)))errors.push('Some nodes have no source map.');
  }
  if(errors.length)throw new Error([...new Set(errors)].join('\n'));
  // Never read URLs, HTML, filesystem paths, or rendering instructions from an import.
  return {schema:SCHEMA,nodes:copy(data.nodes),edges:copy(data.edges)};
}
