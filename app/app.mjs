import {api,restoreSavedSession,sessionNeedsReplacement} from './api.mjs';
import {levelIndex,placeLabel,mapBounds,routeClosure,ENVIRONMENT_LABELS,routeLines,routeDirections} from './levels.mjs';
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg',svg=$('campus-map');
const METHODS={dijkstra:'Dijkstra',astar:'A*',lpa:'LPA*',hybrid:'Hybrid'};
const ACTIONS={initialize:'Initialized',reuse:'Reused',repair:'Repaired',recompute:'Recomputed',fresh:'Fresh search'};
const formatMs=value=>value===0?'≈ 0':value.toFixed(3);
let dataset=null,datasetHash=null,nodes=[],edges=[],buildings=[],destinations=[],graph=null,conditions=new Map(),penalty=0,weather='clear',algorithm='hybrid',record=null;
let sessionId=null,revision=0,engine=null,busy=false,historyTotal=0,transport={httpMs:0,serverMs:0};
const SESSION_KEY='campusway:python-session:v1';
const routeSummary=result=>result.summary;
const DEFAULT_ORIGIN='cp-lobby',DEFAULT_DESTINATION='lockwood-services';
let origin=DEFAULT_ORIGIN,destination=DEFAULT_DESTINATION,walkIndex=null,records=[],trial=null;
let camera={x:0,y:0,s:1},drag=null,dragMoved=false,mapCatalog=[],toastTimer;
let levels=null,displayLines=[],displaySteps=[];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function el(tag,attributes={},text){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attributes))if(v!==null)e.setAttribute(k,String(v));if(text!==undefined)e.textContent=text;return e;}
function toast(text,error=false){clearTimeout(toastTimer);$('toast').textContent=text;$('toast').classList.toggle('error',error);$('toast').hidden=false;toastTimer=setTimeout(()=>$('toast').hidden=true,error?8000:4200);}
function route(){return record?.results[algorithm];}
function duration(seconds){return `${(seconds/60).toFixed(1)} min`;}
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
  const offline=$('backend-status').classList.contains('offline');
  for(const element of document.querySelectorAll('#journey-form button,#journey-form select,#algorithm,[data-weather],#close-segment,#off-route-delay,#reset-conditions,#export-session,#route-preference,#route-time,#elevator-hours,#elevator-outage'))element.disabled=value||!record||offline;
  $('reconnect-backend').disabled=value;
  if(value)setBackendStatus('busy','Python is computing…');
  else if(record){if(!$('backend-status').classList.contains('offline'))setBackendStatus('online','Python backend connected');renderUpdate();}
}
function applySnapshot(response){
  const snapshot=response.data;
  if(sessionId===snapshot.sessionId&&snapshot.revision<revision)return;
  sessionId=snapshot.sessionId;revision=snapshot.revision;engine=snapshot.engine;
  graph.version=snapshot.graphVersion;origin=snapshot.origin;destination=snapshot.destination;
  conditions=new Map(snapshot.conditions.map(c=>[c.id,{closed:c.closed,delayS:c.delayS}]));
  penalty=snapshot.outdoorPenalty;weather=snapshot.weather;records=snapshot.history;historyTotal=snapshot.historyTotal;
  const preferences=snapshot.preferences||{avoidStairs:false,preferElevators:false,atMinute:720};
  $('route-preference').value=preferences.avoidStairs?'avoid':preferences.preferElevators?'prefer':'standard';
  $('route-time').value=`${String(Math.floor(preferences.atMinute/60)).padStart(2,'0')}:${String(preferences.atMinute%60).padStart(2,'0')}`;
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
    if(sessionId&&sessionNeedsReplacement(error)){
      try{
        const saved=await restoreSavedSession(sessionId,api.session);
        if(saved.snapshot){
          applySnapshot(saved.snapshot);
          toast('Session changed elsewhere. Loaded the confirmed state; please retry your change.');
        }else await connect({replaceSession:true});
      }catch(recoveryError){showBackendError(recoveryError);}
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
async function connect({replaceSession=false}={}){
  const descriptor=(await api.graph()).data;
  const preferences=record?.preferences;
  if(datasetHash!==descriptor.datasetSha256){
    record=null;walkIndex=null;
    dataset=descriptor.dataset;datasetHash=descriptor.datasetSha256;
    ({nodes,edges,buildings}=dataset);destinations=nodes.filter(n=>n.kind==='destination');
    graph={nodes:new Map(nodes.map(n=>[n.id,n])),edges:new Map(edges.map(e=>[e.id,e])),version:0};levels=levelIndex(dataset);
    populateLocations();
    drawSchematic();
  }
  let remembered=sessionId;
  if(!remembered){try{remembered=localStorage.getItem(SESSION_KEY);}catch{}}
  const saved=replaceSession?{snapshot:null,replaced:true}:await restoreSavedSession(remembered,api.session);
  if(saved.snapshot){
    applySnapshot(saved.snapshot);
  }else{
    sessionId=null;revision=0;
    origin=graph.nodes.has(origin)?origin:DEFAULT_ORIGIN;
    destination=graph.nodes.has(destination)?destination:DEFAULT_DESTINATION;
    applySnapshot(await api.route({requestId:crypto.randomUUID(),origin,destination,preferences,
      description:saved.replaced?'Start a new routing session on the active campus graph':'Browser connected; compute navigation query'}));
    if(saved.replaced)toast('Started a new routing session on the active campus map.');
  }
  fitMap();
}
async function initialize(){
  if(busy)return;setBusy(true);
  try{await connect();}
  catch(error){showBackendError(error);}
  finally{setBusy(false);}
}
$('reconnect-backend').onclick=initialize;
function buildingFloors(id){return dataset.floors.filter(f=>f.buildingId===id).sort((a,b)=>a.level-b.level);}
function floorTitle(f){return f.labelBasis==='public-reference'?f.label+' (published label)':f.label;}
function populateLocations(){
  for(const id of ['origin','destination']){
    const groups=[];
    for(const b of buildings)for(const f of buildingFloors(b.id)){
      const group=document.createElement('optgroup');group.label=`${b.short} › ${floorTitle(f)}`;
      const members=nodes.filter(n=>n.floorId===f.id).sort((a,b)=>(b.kind==='destination')-(a.kind==='destination'));
      group.append(...members.map(n=>new Option(placeLabel(levels,n),n.id)));groups.push(group);
    }
    $(id).replaceChildren(...groups);
  }
}
function renderPlaces(){
  if(!levels)return;const tree=$('building-tree');tree.replaceChildren();
  $('hierarchy-counts').textContent=`${buildings.length} buildings · ${dataset.floors.length} modeled levels · ${nodes.length} nodes · ${edges.length} edges`;
  const area=$('browse-area').value;
  for(const building of buildings.filter(b=>!area||b.areaId===area)){
    const details=document.createElement('details');details.open=graph.nodes.get(destination).building===building.id;
    const summary=document.createElement('summary');summary.textContent=`${building.name} · ${building.coverage==='public-approach'?'Outdoor arrival':buildingFloors(building.id).length+' levels'}`;details.append(summary);
    for(const floor of buildingFloors(building.id)){
      const section=document.createElement('section');section.className='tree-floor';
      const heading=document.createElement('div');heading.className='tree-floor-heading';
      const name=document.createElement('strong');name.textContent=floorTitle(floor);
      heading.append(name);section.append(heading);
      const list=document.createElement('ul');
      for(const n of destinations.filter(n=>n.floorId===floor.id)){
        const item=document.createElement('li'),label=document.createElement('span');label.textContent=n.label.split(' · ').at(-1);item.append(label);
        const button=document.createElement('button');button.textContent='Route here';button.setAttribute('aria-label','Route to '+placeLabel(levels,n));button.onclick=()=>{
          if(busy){toast('Wait for the current backend calculation.');return;}
          $('places-dialog').close();$('destination').value=n.id;findRoute('Destination selected from building hierarchy');
        };item.append(button);list.append(item);
      }
      section.append(list);details.append(section);
    }
    tree.append(details);
  }
}
$('browse-area').onchange=renderPlaces;
$('browse-places').onclick=()=>{
  if(!levels)return;
  const picker=$('browse-area');const selected=picker.value;
  picker.replaceChildren(new Option('All campus areas',''),...dataset.areas.map(area=>new Option(area.name,area.id)));
  picker.value=selected;renderPlaces();$('places-dialog').showModal();
};
function renderRoute(){
  const r=route(),card=$('route-card');
  if(!r||!record.agreement){card.innerHTML='<div class="route-card no-route">Unable to validate this route.</div>';$('directions').replaceChildren();$('step-count').textContent='';return;}
  if(!Number.isFinite(r.cost)){card.innerHTML='<div class="route-card no-route"><strong>No available route</strong><p>No modeled path meets the current route conditions. Reset conditions or choose another place.</p></div>';$('directions').replaceChildren();$('step-count').textContent='';return;}
  const summary=routeSummary(r);
  const segments=r.environmentMeters??{outdoor:summary.outdoorM};
  const distanceBreakdown=Object.entries(segments).filter(([,meters])=>meters>0)
    .map(([type,meters])=>`<span class="route-context ${type}">${Math.round(meters)} m · ${ENVIRONMENT_LABELS[type]}</span>`).join('');
  const previewLabel=walkIndex===null?'Preview route':walkIndex>=displaySteps.length-1?'Finish preview':'Next instruction';
  const passageCount=r.edges.filter(id=>graph.edges.get(id).connectionType==='building-passage').length;
  const transferStats=[
    summary.floorChanges&&`${summary.floorChanges} stairs/lift transfers`,
    passageCount&&`${passageCount} building passage${passageCount===1?'':'s'}`
  ].filter(Boolean).map(label=>`<span>${label}</span>`).join('');
  card.innerHTML=`<div class="route-card"><div class="route-card-top"><span>WALKING · SIMULATED ROUTE</span><span class="walk-icon">⌁</span></div><div class="route-time">${duration(summary.walkS)} <small>modeled walk</small></div><div class="route-stats"><span>${Math.round(summary.distanceM)} m modeled</span>${transferStats}</div><div class="route-context-list">${distanceBreakdown}</div><p class="route-levels">${esc(placeLabel(levels,graph.nodes.get(origin)))}<br>→ ${esc(placeLabel(levels,graph.nodes.get(destination)))}</p><div class="cost-line"><span>Combined route cost</span><strong>${r.cost.toFixed(1)} s-eq</strong></div><button id="preview-route" class="preview-button">${previewLabel}</button></div>`;
  if(walkIndex!==null){
    const current=document.createElement('p');
    current.className='preview-instruction';
    current.setAttribute('aria-live','polite');
    current.textContent=displaySteps[walkIndex].title;
    card.querySelector('.preview-button').before(current);
  }
  $('preview-route').onclick=()=>{
    walkIndex=walkIndex===null?0:walkIndex>=displaySteps.length-1?null:walkIndex+1;
    renderRoute();renderMapNotes();$('preview-route').focus({preventScroll:true});
  };
  $('step-count').textContent=`${displaySteps.length} instructions`;
  const directions=$('directions');directions.replaceChildren();
  displaySteps.forEach(({title,detail,source,context},i)=>{
    const li=document.createElement('li');li.className='direction-item'+(walkIndex===i?' current':'');
    if(walkIndex===i)li.setAttribute('aria-current','step');
    const main=document.createElement('span');main.textContent=title;li.append(main);
    const sub=document.createElement('small');
    if(context){const badge=document.createElement('b');badge.className=`route-context ${context}`;badge.textContent=ENVIRONMENT_LABELS[context];sub.append(badge,' ');}
    if(detail)sub.append(detail);
    if(source){const link=document.createElement('a');link.href=source;link.target='_blank';link.rel='noopener';link.textContent='Source';sub.append(' ',link);}
    if(sub.hasChildNodes())li.append(sub);
    directions.append(li);
  });
}
function renderUpdate(){
  const chosen=record.results[algorithm],action=chosen.action||'fresh';
  const reason=chosen.reason||(algorithm==='lpa'?'Repair the saved LPA* state after applying the update.':'Run a fresh shortest-path search on the updated graph.');
  $('update-banner').innerHTML=`<span class="action-chip ${esc(action)}">${METHODS[algorithm].toUpperCase()} · ${esc(ACTIONS[action].toUpperCase())}</span><span>${record.phase==='initial'?'Your route is ready. Change a condition to explore replanning.':`${record.changes.length} edge${record.changes.length===1?'':'s'} changed · ${esc(reason)}`}</span><button id="inspect-update">Inspect in Research</button>`;
  $('inspect-update').onclick=()=>activatePage('research');
  if($('backend-status').classList.contains('offline')){$('update-banner').textContent='Backend unavailable. No local route was calculated. The faded route is the last confirmed result.';return;}
  const closeButton=$('close-segment');
  closeButton.disabled=busy||!Number.isFinite(route().cost)||!route().edges.length;
  closeButton.querySelector('strong').textContent=routeClosure(route().edges,graph.edges).label;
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
function renderAll(){
  const result=route();
  displaySteps=record.agreement?routeDirections(levels,result,graph.edges):[];
  displayLines=record.agreement?routeLines(levels,result,graph.edges):[];
  renderRoute();renderUpdate();fitMap();renderResearch();
  $('penalty-note').textContent=`Outdoor penalty: ${penalty} s/m`;
}
function drawSchematic(){
  const layer=$('schematic');layer.replaceChildren();
  for(const building of buildings){
    const shape=el('polygon',{points:building.points,class:'building-shape','data-building':building.id,
      role:'button',tabindex:0,'aria-label':`Set destination to ${building.name}`});
    shape.append(el('title',{},building.name));
    layer.append(shape);
  }
}
function moveCamera(){
  $('map-camera').setAttribute('transform', `translate(${camera.x},${camera.y}) scale(${camera.s})`);
  renderMapNotes();
}
function renderMapNotes(){
  const layer=$('map-notes');layer.replaceChildren();
  const groups=new Map();
  for(const [i,step] of displaySteps.entries()){
    if(!step.mapLabel)continue;
    const group=groups.get(step.buildingId)??[];
    group.push({label:step.mapLabel,active:walkIndex===i});
    groups.set(step.buildingId,group);
  }
  if(displaySteps.length){
    for(const id of [origin,destination]){
      const {building}=graph.nodes.get(id);
      if(building&&!groups.has(building))groups.set(building,[]);
    }
  }
  const {clientWidth:width,clientHeight:height}=$('map-wrap');
  const used=[];
  const sorted=[...groups].sort((a,b)=>Number(b[1].some(note=>note.active))-Number(a[1].some(note=>note.active)));
  for(const [id,notes] of sorted){
    const building=levels.buildings.get(id);
    const x=building.x*camera.s+camera.x,y=building.y*camera.s+camera.y;
    if(x<0||x>width||y<0||y>height)continue;
    const desiredWidth=Math.min(244,Math.max(building.short.length*7,...notes.map(note=>note.label.length*6))+22);
    const boxWidth=Math.min(desiredWidth,width-92),boxHeight=notes.length?29+notes.length*17:25;
    if(boxWidth<50)continue;
    const positions=[[x+18,y-boxHeight-17],[x-boxWidth-18,y-boxHeight-17],
      [x+18,y+17],[x-boxWidth-18,y+17],[x-boxWidth/2,y-boxHeight-52],[x-boxWidth/2,y+52]];
    const box=positions.map(([left,top])=>({
      left:Math.max(8,Math.min(left,width-boxWidth-48)),top:Math.max(12,Math.min(top,height-boxHeight-55))
    })).find(({left,top})=>used.every(other=>left+boxWidth+6<other.left||left>other.left+other.width+6||
      top+boxHeight+7<other.top||top>other.top+other.height+7));
    if(!box)continue;
    used.push({...box,width:boxWidth,height:boxHeight});
    const {left,top}=box;
    layer.append(el('line',{x1:x,y1:y,x2:Math.max(left,Math.min(x,left+boxWidth)),
      y2:Math.max(top,Math.min(y,top+boxHeight)),class:'note-leader'}));
    const group=el('g',{transform:`translate(${left},${top})`});
    group.append(el('rect',{width:boxWidth,height:boxHeight,rx:7,class:'note-card'}));
    group.append(el('text',{x:10,y:17,class:'note-title'},building.short));
    layer.append(group);
    notes.forEach(({label,active},i)=>{
      const text=el('text',{x:10,y:35+i*17,class:active?'note-text active':'note-text'},label);
      group.append(text);
      if(text.getComputedTextLength()>boxWidth-20){
        text.setAttribute('textLength',String(boxWidth-20));
        text.setAttribute('lengthAdjust','spacingAndGlyphs');
      }
    });
  }
}
function renderMap(){
  if(!record)return;
  const scale=camera.s,r=route();
  const selectedBuildings=new Set(r.nodes.map(id=>graph.nodes.get(id).building));
  document.querySelectorAll('.building-shape').forEach(p=>p.classList.toggle('selected',selectedBuildings.has(p.dataset.building)));
  const layer=$('route-layer');layer.replaceChildren();
  const strokes=displayLines.map(line=>{
    const points=line.points.map(pair=>pair.join(',')).join(' ');
    return {...line,points};
  });
  for(const {points} of strokes)layer.append(el('polyline',{points,class:'map-path',stroke:'white','stroke-width':8/scale}));
  for(const {points,context,passageId} of strokes){
    const pattern=passageId?[5,3]:{outdoor:[9,4],covered:[9,4,2,4],entrance:[1,6]}[context];
    layer.append(el('polyline',{points,class:`map-path context-${context}`,'stroke-width':4.5/scale,
      'stroke-dasharray':pattern?.map(value=>value/scale).join(' ')??null,'data-passage-id':passageId}));
  }
  const places=$('places-layer');places.replaceChildren();
  const endpoints=displaySteps.length?[...new Set([origin,destination])]:[];
  for(const [i,id] of endpoints.entries()){
    const node=graph.nodes.get(id);
    const marker=el('g',{transform:`translate(${node.x},${node.y}) scale(${1/scale})`,class:'route-endpoint'});
    marker.append(el('circle',{r:8,fill:i?'#1761eb':'white',stroke:i?'white':'#1761eb','stroke-width':2.5}),
      el('title',{},`${i?'Destination':'Start'} · ${placeLabel(levels,node)}`));
    places.append(marker);
  }
  moveCamera();
}
function fitMap(){
  if(!dataset)return;
  const {width,height}=svg.getBoundingClientRect();
  if(width<=40||height<=60)return;
  const points=displayLines.flatMap(line=>line.points);
  if(record&&Number.isFinite(route().cost))for(const id of [origin,destination]){
    const node=graph.nodes.get(id);points.push([node.x,node.y]);
  }
  const b=mapBounds(dataset,points);
  camera.s=Math.min(2.2,(width-40)/b.width,(height-66)/b.height);
  camera.x=(width-b.width*camera.s)/2-b.x*camera.s;
  camera.y=(height-b.height*camera.s)/2-b.y*camera.s;
  renderMap();
}
function point(event){const r=svg.getBoundingClientRect();return {x:event.clientX-r.left,y:event.clientY-r.top};}
function zoom(factor,at){const r=svg.getBoundingClientRect();at=at||{x:r.width/2,y:r.height/2};const next=Math.max(.035,Math.min(3.5,camera.s*factor)),ratio=next/camera.s;camera.x=at.x-(at.x-camera.x)*ratio;camera.y=at.y-(at.y-camera.y)*ratio;camera.s=next;renderMap();}
svg.addEventListener('pointerdown',event=>{if(event.button!==0)return;drag={...point(event),cx:camera.x,cy:camera.y,target:event.target};dragMoved=false;svg.setPointerCapture(event.pointerId);});
svg.addEventListener('pointermove',event=>{if(!drag)return;const p=point(event);if(!dragMoved&&Math.hypot(p.x-drag.x,p.y-drag.y)<4)return;dragMoved=true;svg.classList.add('dragging');camera.x=drag.cx+p.x-drag.x;camera.y=drag.cy+p.y-drag.y;moveCamera();});
svg.addEventListener('pointerup',event=>{if(!drag)return;const clicked=drag.target;drag=null;svg.classList.remove('dragging');if(svg.hasPointerCapture(event.pointerId))svg.releasePointerCapture(event.pointerId);if(!dragMoved)setMapDestination(clicked);});
svg.addEventListener('pointercancel',()=>{drag=null;dragMoved=false;svg.classList.remove('dragging');});
function setMapDestination(target){if(busy||!record)return;const b=target.closest('[data-building]')?.dataset.building,id=target.closest('[data-destination]')?.dataset.destination||destinations.find(n=>n.building===b)?.id;if(!id)return;$('destination').value=id;findRoute('Destination selected on map');}
svg.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();setMapDestination(event.target);}});
svg.addEventListener('wheel',event=>{event.preventDefault();zoom(Math.exp(-event.deltaY*.0012),point(event));},{passive:false});
new ResizeObserver(fitMap).observe($('map-wrap'));
$('zoom-in').onclick=()=>zoom(1.25);$('zoom-out').onclick=()=>zoom(.8);$('fit-map').onclick=fitMap;
$('nav-navigate').onclick=()=>activatePage('navigate');$('nav-research').onclick=()=>activatePage('research');
$('journey-form').onsubmit=event=>{event.preventDefault();try{findRoute();}catch(error){toast(error.message,true);}};
for(const id of ['origin','destination'])$(id).onchange=()=>findRoute('Start–destination selection changed');
$('swap').onclick=()=>{const old=$('origin').value;$('origin').value=$('destination').value;$('destination').value=old;findRoute('Start and destination swapped');};
$('algorithm').onchange=()=>{algorithm=$('algorithm').value;walkIndex=null;renderAll();};
document.querySelectorAll('[data-weather]').forEach(button=>button.onclick=()=>{
  updateConditions(`Simulated ${button.dataset.weather} conditions`,{weather:button.dataset.weather});
});
$('close-segment').onclick=()=>{
  const {edges:ids}=routeClosure(route().edges,graph.edges);
  if(!ids.length)return;
  const description=ids.length===1?`Closed ${graph.edges.get(ids[0]).label}`:`Closed ${ids.length} building passages together`;
  updateConditions(description,{edgeUpdates:ids.map(edgeId=>({edgeId,closed:true}))});
};
$('off-route-delay').onclick=()=>{const used=new Set(route().edges),edge=edges.find(e=>!used.has(e.id)&&!conditions.get(e.id).closed);if(!edge){toast('No open off-route edge is available.');return;}updateConditions(`Added 60 s off-route delay: ${edge.label}`,{edgeUpdates:[{edgeId:edge.id,delayS:conditions.get(edge.id).delayS+60}]});};
$('reset-conditions').onclick=()=>updateConditions('Reset closures, delays and outdoor penalty',{reset:true});
function selectedPreferences(){const [hour,minute]=$('route-time').value.split(':').map(Number);return {avoidStairs:$('route-preference').value==='avoid',preferElevators:$('route-preference').value==='prefer',atMinute:hour*60+minute};}
for(const id of ['route-preference','route-time'])$(id).onchange=()=>{if(!$('route-time').value){toast('Choose a simulated local time.',true);return;}updateConditions('Updated routing preferences and simulated time',{preferences:selectedPreferences()});};
$('elevator-hours').onclick=()=>updateConditions('Set simulated elevator service hours to 08:00–20:00',{edgeUpdates:edges.filter(e=>e.connectionType==='elevator').map(e=>({edgeId:e.id,openingHours:[[480,1200]]}))});
$('elevator-outage').onclick=()=>updateConditions('Simulated outage of all modeled elevators',{edgeUpdates:edges.filter(e=>e.connectionType==='elevator').map(e=>({edgeId:e.id,closed:true}))});
function download(data,filename){const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
$('export-session').onclick=async()=>{if(!sessionId)return;try{const response=await api.exportSession(sessionId);download(response.data,`campusway-python-session-${Date.now()}.json`);}catch(error){toast(error.message,true);}};
function openAbout(){$('dataset-counts').textContent=`${buildings.length} buildings · ${dataset.floors.length} modeled levels · ${nodes.length} nodes · ${edges.length} edges`;$('about-dialog').showModal();}
$('about-button').onclick=openAbout;$('data-info').onclick=openAbout;
document.querySelectorAll('[data-close-dialog]').forEach(b=>b.onclick=()=>$(b.dataset.closeDialog).close());
function floorVersion(m){if(m.id.includes('2020'))return '2020 construction guide';if(m.id.includes('1991'))return '1991 historical plan';if(m.id.startsWith('student-union'))return '2025 event guide';if(m.id.startsWith('knox'))return 'Historical simplified diagram';return m.vintage.match(/\d{4}[-/]\d{2}[-/]\d{2}/)?.[0]||'Public reference';}
function showFloor(){const m=mapCatalog.find(m=>m.id===$('floor-map').value);if(!m)return;$('floor-image').src='../'+m.preview;$('floor-pdf').href='../'+m.pdf;$('floor-caption').textContent=`${floorVersion(m)} · ${m.source_pdf_page?`Source PDF page ${m.source_pdf_page} · `:''}${m.id==='obrian-4'?'Closure outline only; no detailed interior plan. ':''}Drawing conditions and connections have not been field-verified. Images are references, not navigable floor data.`;}
function floorChoices(){const list=mapCatalog.filter(m=>m.building_ids.includes($('floor-building').value));$('floor-map').replaceChildren(...list.map(m=>new Option(`Floor ${m.floor} · ${floorVersion(m)}`,m.id)));$('floor-map').disabled=!list.length;$('floor-image').hidden=!list.length;$('floor-pdf').hidden=!list.length;if(!list.length){$('floor-image').removeAttribute('src');$('floor-pdf').removeAttribute('href');$('floor-caption').textContent='No archived reference sheets are available for this building. Modeled levels and outdoor arrivals remain available in Browse places.';return;}showFloor();}
$('floor-building').onchange=floorChoices;$('floor-map').onchange=showFloor;
$('floor-plans-button').onclick=async()=>{try{if(!mapCatalog.length){const response=await fetch('../editor/maps.json');if(!response.ok)throw new Error('Reference library could not be loaded.');mapCatalog=(await response.json()).maps;$('floor-building').replaceChildren(...buildings.map(b=>new Option(b.name,b.id)));}const target=graph.nodes.get(destination);const b=target.building||buildings[0].id;const floorId=target.floorId;$('floor-building').value=b;floorChoices();const sheet=levels.floors.get(floorId)?.referenceSheetIds?.[0];if(sheet){$('floor-map').value=sheet;showFloor();}$('floor-dialog').showModal();}catch(error){toast(error.message,true);}};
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
