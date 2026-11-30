import {api} from './api.mjs';
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg',svg=$('campus-map');
const METHODS={dijkstra:'Dijkstra',astar:'A*',lpa:'LPA*',hybrid:'Hybrid'};
const ACTIONS={initialize:'Initialized',reuse:'Reused',repair:'Repaired',recompute:'Recomputed',fresh:'Fresh search'};
const formatMs=value=>value===0?'≈ 0':value.toFixed(3);
let dataset=null,nodes=[],edges=[],buildings=[],destinations=[],graph=null,conditions=new Map(),penalty=0,weather='clear',algorithm='hybrid',record=null;
let sessionId=null,revision=0,engine=null,busy=false,historyTotal=0,transport={httpMs:0,serverMs:0};
const SESSION_KEY='campusway:python-session:v1';
const routeSummary=result=>result.summary;
let origin='cp-lobby',destination='l-lobby',previousRoute=null,walkIndex=null,records=[],trial=null;
let camera={x:0,y:0,s:1},drag=null,dragMoved=false,reference=false,mapCatalog=[],toastTimer;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function el(tag,attributes={},text){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attributes))if(v!==null)e.setAttribute(k,String(v));if(text!==undefined)e.textContent=text;return e;}
function toast(text,error=false){clearTimeout(toastTimer);$('toast').textContent=text;$('toast').classList.toggle('error',error);$('toast').hidden=false;toastTimer=setTimeout(()=>$('toast').hidden=true,error?8000:4200);}
function route(){return record?.results[algorithm];}
function duration(seconds){return `${(seconds/60).toFixed(1)} min`;}
function edgePoints(edge,from=edge.a){const points=edge.points?edge.points.map(p=>({x:p[0],y:p[1]})):[graph.nodes.get(edge.a),graph.nodes.get(edge.b)];return from===edge.a?points:[...points].reverse();}
function polyline(edge){return edgePoints(edge).map(p=>`${p.x},${p.y}`).join(' ');}
function activatePage(page){
  const research=page==='research';$('navigate-view').hidden=research;$('research-view').hidden=!research;
  for(const [id,on] of [['nav-navigate',!research],['nav-research',research]]){$(id).classList.toggle('active',on);if(on)$(id).setAttribute('aria-current','page');else $(id).removeAttribute('aria-current');}
  if(!research)fitMap();else{renderResearch();$('research-view').scrollTop=0;}
}
function setBackendStatus(kind,message){
  $('backend-status').textContent=message;$('backend-status').className='backend-status '+kind;
  $('reconnect-backend').hidden=kind!=='offline';
}
function setBusy(value){
  busy=value;
  for(const element of document.querySelectorAll('#journey-form button,#journey-form select,#algorithm,[data-weather],#close-segment,#off-route-delay,#reset-conditions,#export-session'))element.disabled=value||!record;
  $('reconnect-backend').disabled=value;
  if(value)setBackendStatus('busy','Python is computing…');
  else if(record){if(!$('backend-status').classList.contains('offline'))setBackendStatus('online','Python backend connected');renderUpdate();}
}
function applySnapshot(response){
  const snapshot=response.data;
  if(sessionId===snapshot.sessionId&&snapshot.revision<revision)return;
  const oldRoute=route(),sameQuery=origin===snapshot.origin&&destination===snapshot.destination;
  previousRoute=oldRoute&&sameQuery&&snapshot.record.phase==='update'?{nodes:[...oldRoute.nodes],edges:[...oldRoute.edges]}:null;
  sessionId=snapshot.sessionId;revision=snapshot.revision;engine=snapshot.engine;
  graph.version=snapshot.graphVersion;origin=snapshot.origin;destination=snapshot.destination;
  conditions=new Map(snapshot.conditions.map(c=>[c.id,{closed:c.closed,delayS:c.delayS}]));
  penalty=snapshot.outdoorPenalty;weather=snapshot.weather;records=snapshot.history;historyTotal=snapshot.historyTotal;
  record=snapshot.record;for(const result of Object.values(record.results))if(result.cost===null)result.cost=Infinity;
  transport={httpMs:response.httpMs,serverMs:response.serverMs};walkIndex=null;
  try{localStorage.setItem(SESSION_KEY,sessionId);}catch{}
  $('origin').value=origin;$('destination').value=destination;
  document.querySelectorAll('[data-weather]').forEach(b=>{b.classList.toggle('active',b.dataset.weather===weather);b.setAttribute('aria-pressed',String(b.dataset.weather===weather));});
  $('map-wrap').classList.remove('stale');$('update-banner').classList.remove('backend-error');
  if(!busy)setBackendStatus('online','Python backend connected');renderAll();
}
async function withCalculation(operation){
  if(busy)return;
  if(!graph){toast('Connect to the Python backend first.',true);return;}
  setBusy(true);
  try{applySnapshot(await operation());}
  catch(error){
    if(error.status===409&&sessionId){
      try{applySnapshot(await api.session(sessionId));toast('Session changed elsewhere. Loaded the confirmed state; please retry your change.',true);}
      catch{showBackendError(error);}
    }else if(error.status>=400&&error.status<500){
      $('origin').value=origin;$('destination').value=destination;setBackendStatus('online','Python backend connected');toast(error.message,true);
    }else showBackendError(error);
  }finally{setBusy(false);}
}
function showBackendError(error){
  setBackendStatus('offline','Python backend unavailable');$('map-wrap').classList.add('stale');
  $('origin').value=origin;$('destination').value=destination;
  $('update-banner').classList.add('backend-error');$('update-banner').textContent='Backend unavailable. No local route was calculated. The faded route is the last confirmed result.';
  toast(error.message,true);
}
function findRoute(description='Navigation query'){
  return withCalculation(()=>api.route({requestId:crypto.randomUUID(),sessionId,expectedRevision:sessionId?revision:null,
    origin:$('origin').value,destination:$('destination').value,description}));
}
function updateConditions(description,change){
  return withCalculation(()=>api.update({requestId:crypto.randomUUID(),sessionId,expectedRevision:revision,description,...change}));
}
async function initialize(){
  if(busy)return;setBusy(true);
  try{
    const descriptor=await api.graph();dataset=descriptor.data.dataset;engine=descriptor.data.engine;
    ({nodes,edges,buildings}=dataset);destinations=nodes.filter(n=>n.kind==='destination');
    graph={nodes:new Map(nodes.map(n=>[n.id,n])),edges:new Map(edges.map(e=>[e.id,e])),version:0};
    for(const id of ['origin','destination'])$(id).replaceChildren(...destinations.map(n=>new Option(buildings.find(b=>b.id===n.building).name,n.id)));
    drawSchematic();
    let remembered=null;try{remembered=localStorage.getItem(SESSION_KEY);}catch{}
    if(remembered){
      try{applySnapshot(await api.session(remembered));}
      catch(error){if(error.status!==404&&error.status!==409)throw error;sessionId=null;revision=0;}
    }
    if(!sessionId){$('origin').value=origin;$('destination').value=destination;}
    applySnapshot(await api.route({requestId:crypto.randomUUID(),sessionId,expectedRevision:sessionId?revision:null,
      origin:$('origin').value,destination:$('destination').value,description:'Browser connected; compute navigation query'}));
    fitMap();
  }catch(error){showBackendError(error);}
  finally{setBusy(false);}
}
$('reconnect-backend').onclick=initialize;
function renderRoute(){
  const r=route(),card=$('route-card');
  if(!r||!record.agreement){card.innerHTML='<div class="route-card no-route">Unable to validate this route.</div>';return;}
  if(!Number.isFinite(r.cost)){card.innerHTML='<div class="route-card no-route"><strong>No available route</strong><p>These simulated closures disconnect your destination. Reset conditions or choose another place.</p></div>';$('directions').replaceChildren();$('step-count').textContent='';return;}
  const summary=routeSummary(r,conditions),action=r.action||'fresh';
  const previewLabel=walkIndex===null?'Preview route':walkIndex>=r.nodes.length-1?'Finish preview':`Next segment · ${walkIndex+1} / ${r.edges.length}`;
  card.innerHTML=`<div class="route-card"><div class="route-card-top"><span>WALKING · SIMULATED ROUTE</span><span class="walk-icon">⌁</span></div><div class="route-time">${duration(summary.walkS)} <small>modeled walk</small></div><div class="route-stats"><span>${Math.round(summary.distanceM)} m modeled</span><span>${Math.round(summary.outdoorM)} m outdoors</span></div><div class="cost-line"><span>Combined route cost</span><strong>${r.cost.toFixed(1)} s-eq</strong></div><button id="preview-route" class="preview-button">${previewLabel}</button></div>`;
  $('preview-route').onclick=()=>{walkIndex=walkIndex===null?0:walkIndex>=r.nodes.length-1?null:walkIndex+1;renderRoute();renderMap();};
  $('step-count').textContent=`${r.edges.length} segments`;
  const directions=$('directions');directions.replaceChildren();
  function step(label,detail,index){const li=document.createElement('li');li.className='direction-item'+(walkIndex===index?' current':'');const main=document.createElement('span');main.textContent=label;const sub=document.createElement('small');sub.textContent=detail;li.append(main,sub);directions.append(li);}
  step(`Start at ${graph.nodes.get(origin).label.split(' · ')[0]}`,'Modeled lobby position',0);
  r.edges.forEach((id,i)=>{const e=graph.edges.get(id);step(e.label,`${e.outdoorM?'Outdoor':'Indoor hypothesis'} · ${Math.round(e.lengthM)} m modeled`,i+1);});
  step(`Arrive at ${graph.nodes.get(destination).label.split(' · ')[0]}`,'End of simulated route',r.nodes.length);
}
function renderUpdate(){
  const chosen=record.results[algorithm],action=chosen.action||'fresh';
  const reason=chosen.reason||(algorithm==='lpa'?'Repair the saved LPA* state after applying the update.':'Run a fresh shortest-path search on the updated graph.');
  $('update-banner').innerHTML=`<span class="action-chip ${esc(action)}">${METHODS[algorithm].toUpperCase()} · ${esc(ACTIONS[action].toUpperCase())}</span><span>${record.phase==='initial'?'Your route is ready. Change a condition to explore replanning.':`${record.changes.length} edge${record.changes.length===1?'':'s'} changed · ${esc(reason)}`}</span><button id="inspect-update">Inspect in Research</button>`;
  $('inspect-update').onclick=()=>activatePage('research');
  if($('backend-status').classList.contains('offline')){$('update-banner').textContent='Backend unavailable. No local route was calculated. The faded route is the last confirmed result.';return;}
  $('close-segment').disabled=busy||!Number.isFinite(route().cost)||!route().edges.length;
  $('off-route-delay').disabled=busy||!Number.isFinite(route().cost);
}
function renderResearch(){
  if(!record)return;const r=record.results.hybrid;
  $('backend-trace').textContent=`Python ${record.computedBy.pythonVersion} · PID ${record.computedBy.pid} · revision ${revision} · request ${record.requestId.slice(0,8)} · HTTP ${transport.httpMs.toFixed(1)} ms / server ${transport.serverMs.toFixed(1)} ms${record.cacheRebuilt?' · cold-cache initialization included':''}`;
  $('research-summary').innerHTML=`<div class="summary-card"><h3>HYBRID DECISION</h3><strong>${esc(ACTIONS[r.action])}</strong><p>${esc(r.reason)}</p></div><div class="summary-card"><h3>GRAPH VERSION</h3><strong>v${graph.version}</strong><p>${nodes.length} nodes · ${edges.length} undirected edges<br>${record.changes.length} changed in this event</p></div><div class="summary-card"><h3>QUERY PHASE</h3><strong>${record.phase==='initial'?'Initial':'Update'}</strong><p>Graph update: ${record.graphUpdateMs.toFixed(3)} ms<br>Validation: ${record.validationMs.toFixed(3)} ms</p></div>`;
  $('agreement-badge').textContent=record.agreement?'All costs agree with Dijkstra':'Agreement check failed';$('agreement-badge').classList.toggle('fail',!record.agreement);
  $('comparison-body').innerHTML=Object.entries(record.results).map(([id,r])=>`<tr class="${id===algorithm?'highlight':''}"><td>${METHODS[id]}${id==='hybrid'?' · proposed':''}</td><td>${ACTIONS[r.action||'fresh']}</td><td>${Number.isFinite(r.cost)?r.cost.toFixed(1):'Unreachable'}</td><td>${r.expanded}</td><td>${formatMs(r.runtimeMs)}</td><td>${r.stateEntries}</td></tr>`).join('');
  $('history-count').textContent=historyTotal>records.length?`Latest ${records.length} of ${historyTotal} events`:`${records.length} recorded events`;
  $('event-history').innerHTML=[...records].reverse().map(event=>`<div class="event"><span class="version">v${event.version}</span><span class="action-chip ${esc(event.results.hybrid.action)}">${ACTIONS[event.results.hybrid.action].toUpperCase()}</span><div><strong>${esc(event.description)}</strong><small>${event.phase} · ${event.changes.length} changed edges · ${event.agreement?'minimum-cost agreement':'FAILED'}</small></div></div>`).join('');
}
function renderAll(){renderRoute();renderUpdate();renderMap();renderResearch();$('penalty-note').textContent=`Outdoor penalty: ${penalty} s/m`;}
function drawSchematic(){
  const layer=$('schematic');layer.replaceChildren();
  layer.append(el('rect',{x:500,y:100,width:1700,height:850,fill:'#edf2f5'}));
  for(const points of ['650,238 1050,238 1160,215 1370,135 1920,135 2090,240 2120,630','650,666 1030,666 1100,616 1200,645 1300,685 2060,685']){
    layer.append(el('polyline',{points,fill:'none',stroke:'#dbe3e9','stroke-width':40,'stroke-linejoin':'round'}));layer.append(el('polyline',{points,fill:'none',stroke:'#f9fbfc','stroke-width':28,'stroke-linejoin':'round'}));
  }
  layer.append(el('text',{x:1440,y:117,'font-size':15,'letter-spacing':3,fill:'#a6b4c1'},'MARY TALBERT WAY'));
  layer.append(el('text',{x:1680,y:706,'font-size':15,'letter-spacing':3,fill:'#a6b4c1'},'MARY TALBERT WAY'));
  layer.append(el('rect',{x:1155,y:490,width:155,height:110,rx:35,fill:'#dceae2'}));
  layer.append(el('text',{x:1207,y:550,'font-size':14,'text-anchor':'middle',fill:'#8bab96'},'FOUNDERS'));
  layer.append(el('text',{x:1207,y:571,'font-size':14,'text-anchor':'middle',fill:'#8bab96'},'PLAZA'));
  // Context buildings are schematic silhouettes, not new floor-plan data.
  for(const [x,y,w,h,label] of [[1320,165,170,100,'BONNER'],[1600,170,150,95,'BELL'],[1605,555,225,100,'BALDY'],[510,420,200,145,'NSC']]){layer.append(el('rect',{x,y,width:w,height:h,rx:6,fill:'#e1e7ee',stroke:'#d3dde7','stroke-width':2}));layer.append(el('text',{x:x+w/2,y:y+h/2,'text-anchor':'middle','font-size':18,fill:'#a7b7c6'},label));}
  for(const b of buildings){const shape=el('polygon',{points:b.points,class:'building-shape','data-building':b.id,role:'button',tabindex:0,'aria-label':`Set destination to ${b.name}`});layer.append(shape);layer.append(el('text',{x:b.x,y:b.y,'text-anchor':'middle',class:'building-name'},b.short));}
  const trees=[[900,350],[875,370],[920,335],[1630,275],[1660,270],[1690,275],[1708,280],[1555,520],[1575,531],[1600,525],[1730,530],[1760,534],[1800,530],[1270,630],[1250,646],[1287,642],[1760,740],[1795,755],[1810,735],[800,625],[830,620]];
  trees.forEach(([cx,cy],i)=>{layer.append(el('circle',{cx,cy,r:11+(i%3)*3,fill:i%2?'#c9ddcf':'#d3e3d7',opacity:.8}));});
}
function renderMap(){
  if(!record)return;const scale=camera.s,r=route();
  $('map-camera').setAttribute('transform',`translate(${camera.x},${camera.y}) scale(${scale})`);
  $('reference-image').setAttribute('visibility',reference?'visible':'hidden');$('schematic').setAttribute('visibility',reference?'hidden':'visible');
  document.querySelectorAll('.building-shape').forEach(p=>p.classList.toggle('selected',p.dataset.building===graph.nodes.get(destination).building));
  const network=$('network-layer');network.replaceChildren();
  for(const e of edges){const closed=conditions.get(e.id).closed;network.append(el('polyline',{points:polyline(e),class:'map-path',stroke:closed?'#da7770':'#cedae4','stroke-width':closed?3/scale:1.6/scale,'stroke-dasharray':closed?`${4/scale} ${4/scale}`:null,opacity:closed?1:.5,'pointer-events':'none'}));if(closed){const p=edgePoints(e)[Math.floor(edgePoints(e).length/2)],q=edgePoints(e)[0];const x=(p.x+q.x)/2,y=(p.y+q.y)/2;network.append(el('circle',{cx:x,cy:y,r:9/scale,fill:'#fff',stroke:'#dc746d','stroke-width':1.5/scale}));network.append(el('path',{d:`M${x-3/scale} ${y-3/scale}L${x+3/scale} ${y+3/scale}M${x+3/scale} ${y-3/scale}L${x-3/scale} ${y+3/scale}`,stroke:'#dc746d','stroke-width':1.5/scale}));}}
  const old=$('previous-route-layer');old.replaceChildren();const previousDiffers=previousRoute&&JSON.stringify(previousRoute.edges)!==JSON.stringify(r.edges);$('old-route-legend').hidden=!previousDiffers;
  if(previousDiffers)for(const id of previousRoute.edges)old.append(el('polyline',{points:polyline(graph.edges.get(id)),class:'map-path',fill:'none',stroke:'#a2b2c6','stroke-width':4/scale,'stroke-dasharray':`${5/scale} ${5/scale}`,opacity:.8,'pointer-events':'none'}));
  const layer=$('route-layer');layer.replaceChildren();
  for(const id of r.edges){const e=graph.edges.get(id),points=polyline(e);layer.append(el('polyline',{points,class:'map-path',stroke:'white','stroke-width':8/scale,'pointer-events':'none'}));layer.append(el('polyline',{points,class:'map-path',stroke:e.outdoorM?'#18a38e':'#1761eb','stroke-width':4.5/scale,'stroke-dasharray':e.outdoorM?`${7/scale} ${4/scale}`:null,'pointer-events':'none'}));}
  const places=$('places-layer');places.replaceChildren();
  for(const place of destinations){
    const selected=place.id===destination,isOrigin=place.id===origin,g=el('g',{transform:`translate(${place.x} ${place.y}) scale(${1/scale})`,class:'place-button','data-destination':place.id,role:'button',tabindex:0,'aria-label':`Set destination to ${buildings.find(b=>b.id===place.building).name}`});
    if(selected)g.append(el('circle',{cx:0,cy:0,r:18,fill:'#1761eb',opacity:.11}));
    g.append(el('circle',{cx:0,cy:0,r:selected?9:isOrigin?7:5.5,fill:selected?'#1761eb':'white',stroke:isOrigin?'#1761eb':selected?'white':'#9cb6d0','stroke-width':selected?2.5:2}));
    if(selected)g.append(el('circle',{cx:0,cy:0,r:2.8,fill:'white'}));
    const label=buildings.find(b=>b.id===place.building).short;
    if(selected||isOrigin){const width=label.length*6.7+19;g.append(el('rect',{x:-width/2,y:-39,width,height:23,rx:6,fill:'white',stroke:'#d4e1ee','stroke-width':1}));g.append(el('text',{x:0,y:-23,'text-anchor':'middle','font-size':12,'font-weight':600,fill:selected?'#1c5ed1':'#52769d'},label));}
    else{const title=el('title',{},label);g.append(title);}
    places.append(g);
  }
  const marker=$('walk-marker-layer');marker.replaceChildren();if(walkIndex!==null&&r.nodes[walkIndex]){const n=graph.nodes.get(r.nodes[walkIndex]);marker.append(el('circle',{cx:n.x,cy:n.y,r:13/scale,fill:'#123e7c',stroke:'white','stroke-width':4/scale}));}
}
function fitMap(){const r=svg.getBoundingClientRect();if(!r.width||!r.height)return;camera.s=Math.min((r.width-65)/1390,(r.height-95)/640);camera.x=(r.width-1390*camera.s)/2-710*camera.s;camera.y=(r.height-640*camera.s)/2-205*camera.s;renderMap();}
function point(event){const r=svg.getBoundingClientRect();return {x:event.clientX-r.left,y:event.clientY-r.top};}
function zoom(factor,at){const r=svg.getBoundingClientRect();at=at||{x:r.width/2,y:r.height/2};const next=Math.max(.12,Math.min(3.5,camera.s*factor)),ratio=next/camera.s;camera.x=at.x-(at.x-camera.x)*ratio;camera.y=at.y-(at.y-camera.y)*ratio;camera.s=next;renderMap();}
svg.addEventListener('pointerdown',event=>{if(event.button!==0)return;drag={...point(event),cx:camera.x,cy:camera.y,target:event.target};dragMoved=false;svg.setPointerCapture(event.pointerId);});
svg.addEventListener('pointermove',event=>{if(!drag)return;const p=point(event);if(!dragMoved&&Math.hypot(p.x-drag.x,p.y-drag.y)<4)return;dragMoved=true;svg.classList.add('dragging');camera.x=drag.cx+p.x-drag.x;camera.y=drag.cy+p.y-drag.y;renderMap();});
svg.addEventListener('pointerup',event=>{if(!drag)return;const clicked=drag.target;drag=null;svg.classList.remove('dragging');if(svg.hasPointerCapture(event.pointerId))svg.releasePointerCapture(event.pointerId);if(!dragMoved)setMapDestination(clicked);});
svg.addEventListener('pointercancel',()=>{drag=null;dragMoved=false;svg.classList.remove('dragging');});
function setMapDestination(target){if(busy||!record)return;const b=target.closest('[data-building]')?.dataset.building,id=target.closest('[data-destination]')?.dataset.destination||destinations.find(n=>n.building===b)?.id;if(!id)return;$('destination').value=id;findRoute('Destination selected on map');}
svg.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();setMapDestination(event.target);}});
svg.addEventListener('wheel',event=>{event.preventDefault();zoom(Math.exp(-event.deltaY*.0012),point(event));},{passive:false});
new ResizeObserver(fitMap).observe($('map-wrap'));
$('zoom-in').onclick=()=>zoom(1.25);$('zoom-out').onclick=()=>zoom(.8);$('fit-map').onclick=fitMap;
$('map-style').onclick=()=>{reference=!reference;$('map-style').classList.toggle('active',reference);$('map-style').setAttribute('aria-pressed',String(reference));$('map-style').textContent=reference?'Campus schematic':'Reference map';renderMap();};
$('nav-navigate').onclick=()=>activatePage('navigate');$('nav-research').onclick=()=>activatePage('research');
$('journey-form').onsubmit=event=>{event.preventDefault();try{findRoute();}catch(error){toast(error.message,true);}};
for(const id of ['origin','destination'])$(id).onchange=()=>findRoute('Start–destination selection changed');
$('swap').onclick=()=>{const old=$('origin').value;$('origin').value=$('destination').value;$('destination').value=old;findRoute('Start and destination swapped');};
$('algorithm').onchange=()=>{algorithm=$('algorithm').value;walkIndex=null;renderAll();};
document.querySelectorAll('[data-weather]').forEach(button=>button.onclick=()=>{
  updateConditions(`Simulated ${button.dataset.weather} conditions`,{weather:button.dataset.weather});
});
$('close-segment').onclick=()=>{const ids=route().edges;if(!ids.length)return;const id=ids[Math.floor(ids.length/2)];updateConditions(`Closed ${graph.edges.get(id).label}`,{edgeUpdates:[{edgeId:id,closed:true}]});};
$('off-route-delay').onclick=()=>{const used=new Set(route().edges),edge=edges.find(e=>!used.has(e.id)&&!conditions.get(e.id).closed);if(!edge){toast('No open off-route edge is available.');return;}updateConditions(`Added 60 s off-route delay: ${edge.label}`,{edgeUpdates:[{edgeId:edge.id,delayS:conditions.get(edge.id).delayS+60}]});};
$('reset-conditions').onclick=()=>updateConditions('Reset closures, delays and outdoor penalty',{reset:true});
function download(data,filename){const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
$('export-session').onclick=async()=>{if(!sessionId)return;try{const response=await api.exportSession(sessionId);download(response.data,`campusway-python-session-${Date.now()}.json`);}catch(error){toast(error.message,true);}};
function openAbout(){$('dataset-counts').textContent=`${nodes.length} nodes · ${edges.length} undirected edges`;$('about-dialog').showModal();}
$('about-button').onclick=openAbout;$('data-info').onclick=openAbout;
document.querySelectorAll('[data-close-dialog]').forEach(b=>b.onclick=()=>$(b.dataset.closeDialog).close());
function floorVersion(m){if(m.id.includes('2020'))return '2020 construction guide';if(m.id.includes('1991'))return '1991 historical plan';if(m.id.startsWith('student-union'))return '2025 event guide';if(m.id.startsWith('knox'))return 'Historical simplified diagram';return m.vintage.match(/\d{4}[-/]\d{2}[-/]\d{2}/)?.[0]||'Public reference';}
function showFloor(){const m=mapCatalog.find(m=>m.id===$('floor-map').value);if(!m)return;$('floor-image').src='../'+m.preview;$('floor-pdf').href='../'+m.pdf;$('floor-caption').textContent=`${floorVersion(m)} · ${m.source_pdf_page?`Source PDF page ${m.source_pdf_page} · `:''}${m.id==='obrian-4'?'Closure outline only; no detailed interior plan. ':''}Drawing conditions and connections have not been field-verified. Images are references, not navigable floor data.`;}
function floorChoices(){const list=mapCatalog.filter(m=>m.building_ids.includes($('floor-building').value));$('floor-map').replaceChildren(...list.map(m=>new Option(`Floor ${m.floor} · ${floorVersion(m)}`,m.id)));showFloor();}
$('floor-building').onchange=floorChoices;$('floor-map').onchange=showFloor;
$('floor-plans-button').onclick=async()=>{try{if(!mapCatalog.length){const response=await fetch('../editor/maps.json');if(!response.ok)throw new Error('Reference library could not be loaded.');mapCatalog=(await response.json()).maps;$('floor-building').replaceChildren(...buildings.map(b=>new Option(b.name,b.id)));}const b=graph.nodes.get(destination).building;$('floor-building').value=b;floorChoices();$('floor-dialog').showModal();}catch(error){toast(error.message,true);}};
$('run-trial').onclick=async()=>{
  const seed=Number($('trial-seed').value),size=Number($('trial-size').value);if(!Number.isInteger(seed)||seed<1||seed>2147483647){toast('Enter an integer seed between 1 and 2147483647.',true);return;}
  $('run-trial').disabled=true;$('export-trial').disabled=true;$('trial-result').textContent='Submitting an isolated Python backend experiment…';
  try{
    const submitted=await api.submitTrial({requestId:crypto.randomUUID(),seed,size,updates:40});const id=submitted.data.id;
    const deadline=Date.now()+120000;let job;
    do{job=(await api.trial(id)).data;if(!['queued','running'].includes(job.status))break;await new Promise(resolve=>setTimeout(resolve,350));}while(Date.now()<deadline);
    if(job.status!=='completed')throw new Error(job.error||`Experiment is ${job.status}. Its ID is ${id}; results remain on the backend.`);
    trial=(await api.trialResult(id)).data;$('export-trial').disabled=false;
    $('trial-result').innerHTML=`<strong>${trial.correctnessPassed?'Every query passed minimum-cost agreement.':'Correctness failure detected.'}</strong><br>Python worker PID ${trial.engine.pid} · seed ${trial.seed} · ${trial.nodes} nodes · ${trial.edges} edges · ${trial.updates} update batches<br>`+Object.entries(trial.summary).map(([method,s])=>`${METHODS[method]}: initial ${formatMs(s.initialMs)} ms · median update ${formatMs(s.medianUpdateMs)} ms · ${s.totalExpanded} total expansions`).join('<br>')+'<br><span class="subtle">One seed, one Python run; not a speedup claim. This workload is stored on the backend.</span>';
  }catch(error){$('trial-result').textContent=error.message;toast(error.message,true);}
  finally{$('run-trial').disabled=false;}
};
$('export-trial').onclick=()=>{if(trial)download(trial,`campusway-python-trial-seed-${trial.seed}.json`);};
initialize();
