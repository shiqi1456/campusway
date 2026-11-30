// Pure graph-data rules. No DOM, browser storage or source-file mutation here.
export const SCHEMA = 'ub-route-annotations/v1';
export const NODE_TYPES = {entrance:'建筑入口',junction:'走廊交叉口',turn:'通道转折点',stairs:'楼梯端点',elevator:'电梯端点',transition:'室内外转换点',door:'公共区域门口'};
export const EDGE_KINDS = {indoor:'室内通道',outdoor:'室外通道',mixed:'室内外混合',bridge:'连接桥 / 连廊'};
export const DIRECTIONS = {both:'双向',forward:'起点至终点单向'};
export const VERIFICATIONS = {pending:'待核实',verified:'连接已核实'};
export const AVAILABILITY = {unknown:'当前状态未知',open:'开放',closed:'关闭'};
export const WEIGHT_SOURCES = {unknown:'未知',measured:'现场测量',scaled:'经标定测量',estimate:'估计值',assumption:'实验假设'};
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
  if(!project || project.schema !== SCHEMA || !Array.isArray(project.nodes) || !Array.isArray(project.edges)) return ['文件格式不正确，需要本工作台导出的 v1 路网标注 JSON。'];
  if(project.nodes.length > 10000 || project.edges.length > 20000) return ['文件超过第一版支持的规模（10,000 节点 / 20,000 通道）。'];
  const maps = new Map(catalog.map(m=>[m.id,m]));
  const ids = new Set(); const nodes = new Map();
  function idOK(id){if(!textOK(id,100) || !id || ids.has(id))return false;ids.add(id);return true;}
  for(const n of project.nodes){
    if(!n || !idOK(n.id)){errors.push('节点 ID 缺失或重复。');continue;}
    nodes.set(n.id,n);
    const m=maps.get(n.mapId);
    if(!m || !m.building_ids.includes(n.buildingId) || n.floor !== m.floor)errors.push(`${n.id}：图纸、建筑或楼层不匹配。`);
    if(!pointOK(n))errors.push(`${n.id}：节点坐标须在 0–1 之间。`);
    if(!Object.hasOwn(NODE_TYPES,n.type) || !textOK(n.label,160) || !n.label.trim() || !textOK(n.notes))errors.push(`${n.id}：节点属性不正确。`);
  }
  for(const e of project.edges){
    if(!e || !idOK(e.id)){errors.push('通道 ID 缺失或与已有对象重复。');continue;}
    const a=nodes.get(e.from),b=nodes.get(e.to);
    if(!a || !b || e.from === e.to){errors.push(`${e.id}：通道需要两个不同且存在的端点。`);continue;}
    if(!maps.has(e.mapId) || a.mapId !== e.mapId || b.mapId !== e.mapId)errors.push(`${e.id}：第一版只支持同一图纸内连接。`);
    if(!Array.isArray(e.points) || e.points.length<2 || e.points.length>1000 || !e.points.every(pointOK) || !near(e.points[0],a) || !near(e.points.at(-1),b))errors.push(`${e.id}：折线坐标错误，或未与端点对齐。`);
    if(!Object.hasOwn(EDGE_KINDS,e.kind) || !Object.hasOwn(DIRECTIONS,e.direction) || !Object.hasOwn(VERIFICATIONS,e.connectionVerification) || !Object.hasOwn(AVAILABILITY,e.availability) || !Object.hasOwn(WEIGHT_SOURCES,e.weightSource))errors.push(`${e.id}：通道状态值不正确。`);
    if(!textOK(e.label,160) || !e.label.trim() || !textOK(e.notes) || !textOK(e.evidence) || !textOK(e.verifiedAt,10) || !textOK(e.weightEvidence))errors.push(`${e.id}：文字属性不正确或过长。`);
    if(e.verifiedAt && !dateOK(e.verifiedAt))errors.push(`${e.id}：核实日期不正确。`);
    if(e.connectionVerification === 'verified' && (!e.evidence?.trim() || !dateOK(e.verifiedAt)))errors.push(`${e.id}：标为已核实前，请填写依据与有效日期。`);
    for(const key of ['lengthM','baseTimeS','outdoorLengthM'])if(e[key] !== null && (!Number.isFinite(e[key]) || e[key]<0 || (key !== 'outdoorLengthM' && e[key] === 0)))errors.push(`${e.id}：长度与时间需要有效的正数，未知应留空；室外长度可为 0。`);
    if(e.lengthM !== null && e.outdoorLengthM !== null && e.outdoorLengthM > e.lengthM)errors.push(`${e.id}：室外长度不能大于总长度。`);
    if(e.kind === 'indoor' && e.outdoorLengthM !== null && e.outdoorLengthM !== 0)errors.push(`${e.id}：纯室内通道的室外长度只能为 0 或未知。`);
    if([e.lengthM,e.baseTimeS,e.outdoorLengthM].some(v=>v!==null) && (e.weightSource === 'unknown' || !e.weightEvidence?.trim()))errors.push(`${e.id}：已填写长度或时间，请同时选择权重来源并填写依据。`);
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
  if(data?.coordinateSystem !== 'normalized-per-map-image')errors.push('坐标系统不匹配。');
  if(!Array.isArray(data?.maps))errors.push('缺少来源图纸信息。');
  else {
    const known=new Map(catalog.map(m=>[m.id,m])); const supplied=new Map();
    for(const m of data.maps){const original=known.get(m?.id);if(!original || supplied.has(m.id) || ['floor','source_path','source_url','source_pdf_page','preview','vintage','additional_rotation_degrees','crop_fractions','source_sha256','preview_sha256','image_width','image_height'].some(k=>JSON.stringify(m[k])!==JSON.stringify(original[k])))errors.push('图纸来源或版本不匹配，不能把不同图纸版本的坐标混合使用。');else supplied.set(m.id,m);}
    if(data.nodes?.some(n=>!supplied.has(n.mapId)))errors.push('部分节点缺少来源图纸。');
  }
  if(errors.length)throw new Error([...new Set(errors)].join('\n'));
  // Never read URLs, HTML, filesystem paths, or rendering instructions from an import.
  return {schema:SCHEMA,nodes:copy(data.nodes),edges:copy(data.edges)};
}
