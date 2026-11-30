import {BUILDINGS,NODE_TYPES,EDGE_KINDS,DIRECTIONS,VERIFICATIONS,AVAILABILITY,WEIGHT_SOURCES,emptyProject,copy,makeNode,makeEdge,moveNode,removeNode,validateProject,exportProject,readProject} from './model.mjs';

const $=id=>document.getElementById(id), svg=$('canvas'), NS='http://www.w3.org/2000/svg';
const STORAGE='ub-route-workbench:v1';
let catalog=[], project=emptyProject(), map=null, tool='select', selected=null, draft=null, pointer=null;
let camera={x:0,y:0,scale:1}, imageSize={width:1800,height:1200}, imageReady=false, drag=null;
let history=[], formDirty=false, imageToken=0, toastTimer, started=false, currentImageURL=null;
const escape=s=>String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const options=(values,current)=>Object.entries(values).map(([id,label])=>`<option value="${escape(id)}"${id===current?' selected':''}>${escape(label)}</option>`).join('');
const field=(label,name,value,extra='')=>`<label class="field">${label}<input name="${name}" value="${escape(value)}" ${extra}></label>`;
const selectField=(label,name,values,value)=>`<label class="field">${label}<select name="${name}">${options(values,value)}</select></label>`;
function toast(message,error=false){clearTimeout(toastTimer);$('toast').textContent=message;$('toast').classList.toggle('error',error);$('toast').hidden=false;toastTimer=setTimeout(()=>$('toast').hidden=true,error?9000:4500);}
function guardForm(){if(!formDirty)return true;toast('Unsaved properties: save or discard changes first.',true);return false;}
function confirmAction(title,body,label='Confirm'){
  return new Promise(resolve=>{const d=$('confirm-dialog');$('dialog-title').textContent=title;$('dialog-body').textContent=body;$('dialog-confirm').textContent=label;d.returnValue='';d.addEventListener('close',()=>resolve(d.returnValue==='confirm'),{once:true});d.showModal();});
}
function saveLocal(){
  try{localStorage.setItem(STORAGE,JSON.stringify(exportProject(project,catalog)));$('save-state').textContent='Draft saved automatically';}
  catch{$('save-state').textContent='Local save failed · Please export';toast('Browser storage is unavailable or full. Export JSON. ',true);}
}
function commit(before=copy(project)){
  if(JSON.stringify(before)===JSON.stringify(project))return;
  const errors=validateProject(project,catalog);
  if(errors.length){project=before;toast(errors.join('\n'),true);renderAll();return false;}
  history.push(before);if(history.length>60)history.shift();$('undo').disabled=false;saveLocal();renderAnnotations();renderList();return true;
}
function mutate(fn){const before=copy(project);fn();return commit(before);}
function activeNodes(){return project.nodes.filter(n=>n.mapId===map?.id);}
function activeEdges(){return project.edges.filter(e=>e.mapId===map?.id);}
function getSelected(){return selected ? project[selected.type==='node'?'nodes':'edges'].find(v=>v.id===selected.id):null;}
function element(tag,attrs={},text){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))if(v!==null)e.setAttribute(k,String(v));if(text!==undefined)e.textContent=text;return e;}
function toImage(p){return {x:p.x*imageSize.width,y:p.y*imageSize.height};}
function pointsString(points){return points.map(p=>{const q=toImage(p);return `${q.x},${q.y}`;}).join(' ');}
function screenPoint(event){const r=svg.getBoundingClientRect();return {x:event.clientX-r.left,y:event.clientY-r.top};}
function mapPoint(event){const p=screenPoint(event);return {x:(p.x-camera.x)/camera.scale/imageSize.width,y:(p.y-camera.y)/camera.scale/imageSize.height};}
function inside(p){return p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;}
function clamped(p){return {x:Math.max(0,Math.min(1,p.x)),y:Math.max(0,Math.min(1,p.y))};}
function renderCamera(){
  $('viewport').setAttribute('transform',`translate(${camera.x} ${camera.y}) scale(${camera.scale})`);
  $('zoom-value').value=`${Math.round(camera.scale*100)}%`;
  renderAnnotations();
}
function fitMap(){if(!imageReady)return;const r=svg.getBoundingClientRect();camera.scale=Math.max(.02,Math.min((r.width-50)/imageSize.width,(r.height-50)/imageSize.height));camera.x=(r.width-imageSize.width*camera.scale)/2;camera.y=(r.height-imageSize.height*camera.scale)/2;renderCamera();}
function zoom(factor,anchor){if(!imageReady)return;const r=svg.getBoundingClientRect();const at=anchor||{x:r.width/2,y:r.height/2};const next=Math.min(8,Math.max(.015,camera.scale*factor));const ratio=next/camera.scale;camera.x=at.x-(at.x-camera.x)*ratio;camera.y=at.y-(at.y-camera.y)*ratio;camera.scale=next;renderCamera();}
function renderAnnotations(){
  const edgeLayer=$('edge-layer'),nodeLayer=$('node-layer');edgeLayer.replaceChildren();nodeLayer.replaceChildren();
  if(!map)return;
  const scale=camera.scale;
  for(const e of activeEdges()){
    const chosen=selected?.id===e.id;
    const color=e.availability==='closed'?'#bd3e3e':e.connectionVerification==='verified'?'#16816b':'#b77b19';
    const points=pointsString(e.points);
    if(chosen)edgeLayer.append(element('polyline',{points,fill:'none',stroke:'#7799f9','stroke-width':9/scale,opacity:.4,'pointer-events':'none','stroke-linejoin':'round'}));
    edgeLayer.append(element('polyline',{points,fill:'none',stroke:color,'stroke-width':2.5/scale,'stroke-linejoin':'round','stroke-dasharray':e.connectionVerification==='pending'?`${7/scale} ${5/scale}`:null,'pointer-events':'none','marker-end':e.direction==='forward'?'url(#oneway)':null}));
    edgeLayer.append(element('polyline',{points,fill:'none',stroke:'transparent','stroke-width':17/scale,'data-id':e.id,'data-type':'edge',class:'edge-hit'}));
  }
  for(const n of activeNodes()){
    const p=toImage(n),chosen=selected?.id===n.id;
    const group=element('g',{'data-id':n.id,'data-type':'node'});
    if(chosen)group.append(element('circle',{cx:p.x,cy:p.y,r:12/scale,fill:'#2b5ce5',opacity:.18,'pointer-events':'none'}));
    group.append(element('circle',{cx:p.x,cy:p.y,r:6/scale,fill:chosen?'#2855d9':'#fff',stroke:'#2855d9','stroke-width':2/scale,class:'node-shape'}));
    group.append(element('circle',{cx:p.x,cy:p.y,r:12/scale,fill:'transparent',class:'node-shape'}));
    group.append(element('text',{x:p.x+11/scale,y:p.y-10/scale,'font-size':12/scale,fill:'#123460',class:'node-label'},n.label||NODE_TYPES[n.type]));
    nodeLayer.append(group);
  }
  renderDraft();
}
function renderDraft(){
  const layer=$('draft-layer');layer.replaceChildren();if(!draft)return;
  const start=project.nodes.find(n=>n.id===draft.from);if(!start){draft=null;return;}
  const points=[{x:start.x,y:start.y},...draft.bends];if(pointer&&inside(pointer))points.push(pointer);
  layer.append(element('polyline',{points:pointsString(points),fill:'none',stroke:'#2855d9','stroke-width':2/camera.scale,'stroke-dasharray':`${5/camera.scale} ${4/camera.scale}`,'pointer-events':'none'}));
  for(const p of points.slice(0,-1)){const q=toImage(p);layer.append(element('circle',{cx:q.x,cy:q.y,r:3/camera.scale,fill:'#2855d9','pointer-events':'none'}));}
}
function renderList(){
  const nodes=activeNodes(),edges=activeEdges();$('node-count').textContent=nodes.length;$('edge-count').textContent=edges.length;
  $('project-count').textContent=`Total ${project.nodes.length} / ${project.edges.length}`;
  const list=$('annotation-list');list.replaceChildren();
  if(!nodes.length&&!edges.length){const p=document.createElement('p');p.className='empty-list';p.textContent='No annotations yet. Choose Add node and mark a location.';list.append(p);return;}
  for(const [type,items] of [['node',nodes],['edge',edges]])for(const item of items){
    const button=document.createElement('button');button.className='annotation-row'+(selected?.id===item.id?' active':'');
    const icon=document.createElement('i');icon.className=type==='node'?'row-dot':'row-edge';button.append(icon,document.createTextNode(item.label||(type==='node'?'Node':'Passage')));button.title=type==='node'?`${BUILDINGS[item.buildingId]} · ${NODE_TYPES[item.type]}`:`${VERIFICATIONS[item.connectionVerification]} · ${AVAILABILITY[item.availability]}`;
    button.onclick=()=>{if(!guardForm())return;cancelDraft();selectObject(type,item.id);};list.append(button);
  }
}
function selectObject(type,id){selected=id?{type,id}:null;formDirty=false;renderAll();}
function renderInspector(){
  const item=getSelected();$('selection-tag').textContent=item?(selected.type==='node'?'Node':'Passage'):'No selection';
  if(!item){$('inspector-content').innerHTML=`<div class="empty-inspector"><div class="empty-symbol">+</div><h2>Start with a short passage</h2><p>Locate entrances or junctions on the source image, then connect them.</p><ol class="intro-steps"><li>Add two or more nodes</li><li>Connect nodes; click empty space to add bends</li><li>Fill in properties and export a backup</li></ol><p>Select an annotation to inspect and edit it.</p></div>`;return;}
  let content=`<div class="object-id">${escape(item.id)}</div>`;
  if(selected.type==='node'){
    const buildings=Object.fromEntries(map.building_ids.map(id=>[id,BUILDINGS[id]]));
    content+=field('Node name','label',item.label,'maxlength="160" required')+selectField('Node type','type',NODE_TYPES,item.type)+selectField('Building','buildingId',buildings,item.buildingId)+`<div class="form-note">Floor:${escape(item.floor)}<br>Image coordinates:${item.x.toFixed(4)}, ${item.y.toFixed(4)}<br>In Select / Move mode, drag a node to adjust its position.</div>`;
  }else{
    const a=project.nodes.find(n=>n.id===item.from),b=project.nodes.find(n=>n.id===item.to);
    content+=field('Passage name','label',item.label,'maxlength="160" required')+`<div class="form-note">Start:${escape(a.label)}<br>End:${escape(b.label)}<br>Polyline points:${item.points.length}(including endpoints)</div>`+selectField('Passage type','kind',EDGE_KINDS,item.kind)+selectField('Direction','direction',DIRECTIONS,item.direction)+selectField('Connection verification','connectionVerification',VERIFICATIONS,item.connectionVerification)+selectField('Current availability','availability',AVAILABILITY,item.availability)+field('Verification date','verifiedAt',item.verifiedAt,'type="date"')+`<label class="field">Connection evidence<textarea name="evidence" maxlength="2000" placeholder="For example: a dated walkthrough or reliable current evidence">${escape(item.evidence)}</textarea><small>A verified connection does not establish measured length. Historical drawings do not prove current availability.</small></label>`+
    field('Passage length (m)','lengthM',item.lengthM,'type="number" min="0.001" step="any" placeholder="Unknown; leave blank"')+field('Baseline walking time (s)','baseTimeS',item.baseTimeS,'type="number" min="0.001" step="any" placeholder="Unknown; leave blank"')+field('Outdoor length (m)','outdoorLengthM',item.outdoorLengthM,'type="number" min="0" step="any" placeholder="Unknown; leave blank"')+selectField('Length / time source','weightSource',WEIGHT_SOURCES,item.weightSource)+`<label class="field">Length / time evidence<textarea name="weightEvidence" maxlength="2000" placeholder="Record the measurement method, calibration basis or explicit experimental assumption">${escape(item.weightEvidence)}</textarea><small>This tool does not infer real distances from pixel lengths.</small></label>`;
  }
  content+=`<label class="field">Notes<textarea name="notes" maxlength="2000" placeholder="Record questions to verify">${escape(item.notes)}</textarea></label><p class="form-error" id="form-error" role="alert" hidden></p><div class="form-actions"><button type="submit" class="primary">Save properties</button><button type="button" id="delete-object" class="danger">Delete</button></div><button type="button" id="discard-form" class="text-button" hidden style="margin-top:14px">Discard changes</button>`;
  $('inspector-content').innerHTML=`<form id="properties-form">${content}</form>`;
  $('properties-form').oninput=()=>{formDirty=true;$('selection-tag').textContent='Unsaved';$('discard-form').hidden=false;};
  $('properties-form').onsubmit=saveProperties;
  $('discard-form').onclick=()=>{formDirty=false;renderInspector();};
  $('delete-object').onclick=deleteSelection;
}
function saveProperties(event){
  event.preventDefault();const item=getSelected();if(!item)return;
  const data=Object.fromEntries(new FormData(event.currentTarget));const next={...item,...data};
  if(selected.type==='edge')for(const key of ['lengthM','baseTimeS','outdoorLengthM'])next[key]=data[key].trim()===''?null:Number(data[key]);
  const before=copy(project),fieldName=selected.type==='node'?'nodes':'edges';const index=project[fieldName].findIndex(o=>o.id===item.id);project[fieldName][index]=next;
  const errors=validateProject(project,catalog);
  if(errors.length){project=before;$('form-error').textContent=errors.join('\n');$('form-error').hidden=false;return;}
  commit(before);formDirty=false;renderInspector();toast('Properties saved.');
}
async function deleteSelection(){
  const item=getSelected();if(!item)return;
  const linked=selected.type==='node'?project.edges.filter(e=>e.from===item.id||e.to===item.id).length:0;
  if(!await confirmAction('Delete this annotation?',`Delete annotation: ${item.label}". ${linked?`Also remove its ${linked} connected passages.`:''}\nUndo can restore this deletion.`,'Delete'))return;
  mutate(()=>{if(selected.type==='node')removeNode(project,item.id);else project.edges=project.edges.filter(e=>e.id!==item.id);});selected=null;formDirty=false;cancelDraft();renderAll();toast('Deleted; Undo is available.');
}
function renderAll(){renderAnnotations();renderList();renderInspector();$('undo').disabled=!history.length;}
function updateHint(){
  const hints={select:'Select a node or passage to edit properties; drag nodes to move them.',node:`Click the map to add a node. Default building: ${BUILDINGS[$('building-select').value]}; For shared maps, edit the building in Properties.`,edge:draft?'Click empty space to add bends, then another node to finish;Esc to cancel.':'Click the start node, add bends along the passage, then click the end node.',pan:'Drag to pan, scroll to zoom, or choose Fit to show the whole map.'};
  $('tool-hint').textContent=hints[tool];$('cancel-draft').hidden=!draft;
}
function cancelDraft(){draft=null;pointer=null;renderDraft();updateHint();}
function setTool(next){if(!guardForm())return;cancelDraft();tool=next;svg.dataset.tool=tool;document.querySelectorAll('[data-tool]').forEach(b=>{b.classList.toggle('active',b.dataset.tool===tool);b.setAttribute('aria-pressed',String(b.dataset.tool===tool));});updateHint();}
function renderMapChoices(preferred){
  const building=$('building-select').value, maps=catalog.filter(m=>m.building_ids.includes(building));
  $('map-select').replaceChildren(...maps.map(m=>new Option(`${m.floor} Floor · ${m.vintage}`,m.id)));
  $('map-select').value=maps.some(m=>m.id===preferred)?preferred:maps[0].id;
  loadMap($('map-select').value);
}
async function loadMap(id){
  const token=++imageToken;map=catalog.find(m=>m.id===id);selected=null;formDirty=false;imageReady=false;cancelDraft();
  $('map-title').textContent=map.label;$('floor-tag').textContent=`${map.floor} Floor`;
  $('source-info').textContent=`${map.vintage}. ${map.kind}. ${map.source_pdf_page?`Source PDF page ${map.source_pdf_page} .`:''}`;
  $('source-pdf').href='../'+map.pdf;$('source-web').href=map.source_url;
  $('map-notice').textContent=/2020|1991/.test(map.vintage)?'Historical drawing. Construction areas and connections are historical references; annotations remain unverified.':map.id==='obrian-4'?'This sheet contains only a CLOSED outline notice, insufficient for detailed indoor passages.':'Public reference guide; current conditions are unverified. Old construction or closure notices are not current status.';
  $('floor-image').removeAttribute('href');$('edge-layer').replaceChildren();$('node-layer').replaceChildren();$('loading').hidden=false;$('loading').textContent='Loading source floor reference…';renderList();renderInspector();
  const imageMap=map;let nextImageURL=null;
  try{
    const response=await fetch('../'+imageMap.preview);if(!response.ok)throw new Error('Could not load the image.');
    const bytes=await response.arrayBuffer();const digest=await crypto.subtle.digest('SHA-256',bytes);
    const hash=[...new Uint8Array(digest)].map(v=>v.toString(16).padStart(2,'0')).join('');
    if(token!==imageToken)return;
    if(hash!==imageMap.preview_sha256)throw new Error('Map hash differs from the manifest. Update maps.json and migrate old annotations first.');
    const image=new Image();nextImageURL=URL.createObjectURL(new Blob([bytes],{type:'image/png'}));image.src=nextImageURL;await image.decode();
    if(token!==imageToken){URL.revokeObjectURL(nextImageURL);return;}
    if(image.naturalWidth!==imageMap.image_width||image.naturalHeight!==imageMap.image_height)throw new Error('Image dimensions differ from the manifest.');
    if(currentImageURL)URL.revokeObjectURL(currentImageURL);currentImageURL=nextImageURL;
    imageSize={width:image.naturalWidth,height:image.naturalHeight};$('floor-image').setAttribute('href',image.src);$('floor-image').setAttribute('width',imageSize.width);$('floor-image').setAttribute('height',imageSize.height);imageReady=true;$('loading').hidden=true;fitMap();
  }catch(error){if(nextImageURL)URL.revokeObjectURL(nextImageURL);if(token!==imageToken)return;$('loading').textContent=`Could not load floor reference:${error.message}`;toast(error.message,true);}
}

svg.addEventListener('pointerdown',event=>{
  if(!imageReady || (event.button!==0&&event.button!==1) || !guardForm())return;
  if(event.button===1 || tool==='pan'){
    event.preventDefault();drag={kind:'pan',start:screenPoint(event),x:camera.x,y:camera.y};svg.setPointerCapture(event.pointerId);svg.classList.add('dragging');return;
  }
  const hit=event.target.closest('[data-id]'),point=mapPoint(event);
  if(tool==='node'){
    if(hit){toast('Choose empty space or switch to Select / Move.');return;}if(!inside(point))return;
    const node=makeNode(map,$('building-select').value,point.x,point.y,`Node ${activeNodes().length+1}`);
    mutate(()=>project.nodes.push(node));selectObject('node',node.id);return;
  }
  if(tool==='edge'){
    if(hit?.dataset.type==='node'){
      const node=project.nodes.find(n=>n.id===hit.dataset.id);
      if(!draft){draft={from:node.id,bends:[]};pointer={x:node.x,y:node.y};updateHint();renderDraft();}
      else if(draft.from===node.id){toast('Choose a different end node.');}
      else{const start=project.nodes.find(n=>n.id===draft.from);const edge=makeEdge(map.id,start.id,node.id,[{x:start.x,y:start.y},...draft.bends,{x:node.x,y:node.y}],`Passage ${activeEdges().length+1}`);mutate(()=>project.edges.push(edge));cancelDraft();selectObject('edge',edge.id);toast('Passage created; verification is pending.');}
    }else if(draft&&inside(point)){draft.bends.push(point);renderDraft();}else if(!draft)toast('Choose an existing node as the start.');
    return;
  }
  if(hit){
    selectObject(hit.dataset.type,hit.dataset.id);
    if(hit.dataset.type==='node'){drag={kind:'node',id:hit.dataset.id,start:screenPoint(event),before:copy(project),moved:false};svg.setPointerCapture(event.pointerId);}
  }else selectObject(null,null);
});
svg.addEventListener('pointermove',event=>{
  if(!imageReady)return;
  if(drag?.kind==='pan'){const p=screenPoint(event);camera.x=drag.x+p.x-drag.start.x;camera.y=drag.y+p.y-drag.start.y;renderCamera();return;}
  if(drag?.kind==='node'){
    const p=screenPoint(event);if(!drag.moved&&Math.hypot(p.x-drag.start.x,p.y-drag.start.y)<3)return;
    drag.moved=true;const q=clamped(mapPoint(event));moveNode(project,drag.id,q.x,q.y);renderAnnotations();return;
  }
  if(draft){pointer=mapPoint(event);renderDraft();}
});
function finishDrag(event){if(!drag)return;const previous=drag;drag=null;svg.classList.remove('dragging');if(svg.hasPointerCapture(event.pointerId))svg.releasePointerCapture(event.pointerId);if(previous.kind==='node'&&previous.moved){commit(previous.before);renderInspector();}}
svg.addEventListener('pointerup',finishDrag);
svg.addEventListener('pointercancel',event=>{if(drag?.kind==='node')project=drag.before;drag=null;svg.classList.remove('dragging');renderAll();});
svg.addEventListener('wheel',event=>{if(!imageReady)return;event.preventDefault();zoom(Math.exp(-event.deltaY*.0014),screenPoint(event));},{passive:false});
svg.addEventListener('contextmenu',event=>event.preventDefault());
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>setTool(b.dataset.tool));
$('fit').onclick=fitMap;$('zoom-in').onclick=()=>zoom(1.25);$('zoom-out').onclick=()=>zoom(.8);$('cancel-draft').onclick=cancelDraft;
$('building-select').onchange=()=>{if(!guardForm()){$('building-select').value=map.building_ids.includes(previousBuilding)?previousBuilding:map.building_ids[0];return;}previousBuilding=$('building-select').value;renderMapChoices(map.id);};
let previousBuilding='capen';
$('map-select').onchange=()=>{if(!guardForm()){$('map-select').value=map.id;return;}loadMap($('map-select').value);};
$('undo').onclick=()=>{if(!history.length||!guardForm())return;project=history.pop();selected=null;formDirty=false;cancelDraft();saveLocal();renderAll();toast('Last change undone.');};
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!$('confirm-dialog').open){cancelDraft();return;}const editing=/INPUT|TEXTAREA|SELECT/.test(event.target.tagName);if(!editing&&(event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='z'){event.preventDefault();$('undo').click();}});
window.addEventListener('beforeunload',event=>{if(formDirty){event.preventDefault();event.returnValue='';}});
$('export-button').onclick=()=>{
  if(!started||!guardForm())return;const errors=validateProject(project,catalog);if(errors.length){toast(errors.join('\n'),true);return;}
  const blob=new Blob([JSON.stringify(exportProject(project,catalog),null,2)+'\n'],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download=`ub-route-annotations-${new Date().toISOString().replace(/[:.]/g,'-')}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);toast('Exported JSON, including nodes, passages and source metadata.');
};
$('import-button').onclick=()=>{if(started&&guardForm())$('import-file').click();};
$('import-file').onchange=async event=>{
  const file=event.target.files[0];event.target.value='';if(!file)return;
  if(file.size>8*1024*1024){toast('File exceeds 8 MiB, Split the project first.',true);return;}
  try{
    const incoming=readProject(JSON.parse(await file.text()),catalog);
    if(!await confirmAction('Import and replace the current draft?',`The file contains ${incoming.nodes.length} nodes and${incoming.edges.length} connected passages.\nThis replaces the current draft; Undo remains available. Export a backup first.`,'Import and replace'))return;
    mutate(()=>project=incoming);selected=null;formDirty=false;cancelDraft();
    const firstMap=catalog.find(m=>m.id===project.nodes[0]?.mapId);if(firstMap){$('building-select').value=firstMap.building_ids[0];previousBuilding=$('building-select').value;renderMapChoices(firstMap.id);}else renderAll();toast('Imported; source-version and structure checks passed.');
  }catch(error){toast(`Import failed:${error.message}`,true);}
};
new ResizeObserver(()=>{if(imageReady)fitMap();}).observe($('canvas-wrap'));

async function start(){
  try{
    if(location.protocol==='file:')throw new Error('Use Start Annotation Editor.cmd", Do not open HTML. ');
    const response=await fetch('./maps.json');if(!response.ok)throw new Error('Could not read the map index. Run scripts/prepare_editor_manifest.mjs. ');const index=await response.json();catalog=index.maps;
    $('building-select').replaceChildren(...index.primary_building_ids.map(id=>new Option(BUILDINGS[id],id)));
    try{const saved=localStorage.getItem(STORAGE);if(saved){project=readProject(JSON.parse(saved),catalog);$('save-state').textContent='Local draft restored';}else $('save-state').textContent='New draft · No annotations';}
    catch(error){$('save-state').textContent='Local draft not restored';toast(`Could not read the existing draft; it was preserved:${error.message}`,true);}
    started=true;svg.dataset.tool=tool;renderMapChoices('complex-1-2020');
  }catch(error){$('loading').textContent=error.message;$('save-state').textContent='Loading failed';$('import-button').disabled=true;$('export-button').disabled=true;toast(error.message,true);}
}
start();
