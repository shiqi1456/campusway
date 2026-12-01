import {api,restoreSavedSession,sessionNeedsReplacement} from './api.mjs';
import {levelIndex,placeLabel,nodeInView,edgeInView,mapBounds,edgeDescription,routeClosure,
  edgeEnvironment,ENVIRONMENT_LABELS,previewView,passageLanding,passagePoints,landingLabel} from './levels.mjs';
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg',svg=$('campus-map');
const METHODS={dijkstra:'Dijkstra',astar:'A*',lpa:'LPA*',hybrid:'Hybrid'};
const ACTIONS={initialize:'Initialized',reuse:'Reused',repair:'Repaired',recompute:'Recomputed',fresh:'Fresh search'};
const formatMs=value=>value===0?'≈ 0':value.toFixed(3);
let dataset=null,datasetHash=null,nodes=[],edges=[],buildings=[],destinations=[],graph=null,conditions=new Map(),penalty=0,weather='clear',algorithm='hybrid',record=null;
let sessionId=null,revision=0,engine=null,busy=false,historyTotal=0,transport={httpMs:0,serverMs:0};
const SESSION_KEY='campusway:python-session:v1';
const routeSummary=result=>result.summary;
const DEFAULT_ORIGIN='cp-lobby',DEFAULT_DESTINATION='lockwood-services';
let origin=DEFAULT_ORIGIN,destination=DEFAULT_DESTINATION,previousRoute=null,walkIndex=null,records=[],trial=null;
let camera={x:0,y:0,s:1},drag=null,dragMoved=false,mapCatalog=[],toastTimer;
let levels=null,view={mode:'campus',buildingId:'capen',floorId:'capen:G'};
let passages=[],selectedPassage=null;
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
  const offline=$('backend-status').classList.contains('offline');
  for(const element of document.querySelectorAll('#journey-form button,#journey-form select,#algorithm,[data-weather],#close-segment,#off-route-delay,#reset-conditions,#export-session,#route-preference,#route-time,#elevator-hours,#elevator-outage'))element.disabled=value||!record||offline;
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
  const preferences=snapshot.preferences||{avoidStairs:false,preferElevators:false,atMinute:720};
  $('route-preference').value=preferences.avoidStairs?'avoid':preferences.preferElevators?'prefer':'standard';
  $('route-time').value=`${String(Math.floor(preferences.atMinute/60)).padStart(2,'0')}:${String(preferences.atMinute%60).padStart(2,'0')}`;
  record=snapshot.record;for(const result of Object.values(record.results))if(result.cost===null)result.cost=Infinity;
  transport={httpMs:response.httpMs,serverMs:response.serverMs};walkIndex=null;
  try{localStorage.setItem(SESSION_KEY,sessionId);}catch{}
  $('origin').value=origin;$('destination').value=destination;
  document.querySelectorAll('[data-weather]').forEach(b=>{b.classList.toggle('active',b.dataset.weather===weather);b.setAttribute('aria-pressed',String(b.dataset.weather===weather));});
  $('map-wrap').classList.remove('stale');$('update-banner').classList.remove('backend-error');
  if(!busy)setBackendStatus('online','Python backend connected');renderAll();if(view.mode==='floor')fitMap();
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
    record=null;previousRoute=null;walkIndex=null;
    dataset=descriptor.dataset;datasetHash=descriptor.datasetSha256;
    ({nodes,edges,buildings}=dataset);destinations=nodes.filter(n=>n.kind==='destination');
    passages=edges.filter(edge=>edge.connectionType==='building-passage');
    $('choose-passage').replaceChildren(...passages.map(edge=>new Option(edge.label,edge.id)));
    selectedPassage=null;
    graph={nodes:new Map(nodes.map(n=>[n.id,n])),edges:new Map(edges.map(e=>[e.id,e])),version:0};levels=levelIndex(dataset);
    if(levels.floors.get(view.floorId)?.buildingId!==view.buildingId)view={mode:'campus',buildingId:'capen',floorId:'capen:G'};
    populateLocations();
    const placeholder=new Option('Explore a building…','');placeholder.disabled=true;
    $('view-building').replaceChildren(placeholder,...dataset.areas.map(area=>{const group=document.createElement('optgroup');group.label=area.name;group.append(...buildings.filter(b=>b.areaId===area.id).map(b=>new Option(b.name,b.id)));return group;}));
    syncLevelControls();drawSchematic();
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
function syncLevelControls(){
  if(!levels)return;const inFloor=view.mode==='floor';
  $('view-building').value=inFloor?view.buildingId:'';
  const floorButtons=$('building-floors');
  floorButtons.hidden=!inFloor;
  if(inFloor)floorButtons.replaceChildren(...buildingFloors(view.buildingId).map(f=>{
    const button=document.createElement('button');button.type='button';
    button.textContent=f.label.replace(/^Level /,'').replace(/ \(modeled\)$/,'');
    button.setAttribute('aria-label',f.label);
    button.setAttribute('aria-pressed',String(view.floorId===f.id));
    button.onclick=()=>{
      setFloorView(f.buildingId,f.id);
      floorButtons.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
    };
    return button;
  }));
  $('campus-view').setAttribute('aria-pressed',String(!inFloor));
  $('level-context').hidden=!inFloor;
  $('level-context').textContent=inFloor?`${levels.buildings.get(view.buildingId).name} · ${levels.floors.get(view.floorId).label} schematic`:'';
  $('map-hint').textContent=inFloor?'S: stairs · E: elevator · Numbers: passage landings':'Passages on the campus map are schematic';
}
function setFloorView(buildingId,floorId){
  if(!levels)return;
  view={mode:'floor',buildingId,floorId};
  syncLevelControls();drawSchematic();syncItinerarySelection();renderPassages();fitMap();
}
$('campus-view').onclick=()=>{if(!levels)return;view.mode='campus';$('passage-panel').open=false;syncLevelControls();drawSchematic();syncItinerarySelection();renderPassages();fitMap();};
$('view-building').onchange=()=>{const b=$('view-building').value;setFloorView(b,`${b}:G`);};
$('choose-passage').onchange=()=>{selectedPassage=$('choose-passage').value;renderPassages();renderMap();};
$('show-passages').onchange=()=>renderMap();
$('passage-panel').ontoggle=()=>fitMap();

function displayedPassage(){
  return graph.edges.get(selectedPassage)??passages.find(edge=>route().edges.includes(edge.id))??passages[0];
}
function renderPassages(){
  if(!record)return;
  const campus=view.mode==='campus',chosen=displayedPassage(),panel=$('passage-panel');
  const localPassages=campus?(chosen?[chosen]:[]):passages.filter(edge=>passageLanding(levels,edge,view));
  panel.hidden=!localPassages.length&&!campus;
  $('campus-passage-controls').hidden=!campus;
  $('passage-heading').textContent=campus?`Bridges & tunnels · ${passages.length} modeled`:
    `Bridges & tunnels on this level · ${localPassages.length}`;
  if(chosen)$('choose-passage').value=chosen.id;
  const costs=new Map(record.costSnapshot.map(item=>[item.id,item.cost]));
  $('passage-landings').replaceChildren(...localPassages.map((edge,i)=>{
    const row=document.createElement('div');row.className='passage-row';
    const title=document.createElement('strong');title.textContent=campus?edge.label:`${i+1}. ${edge.label}`;row.append(title);
    const status=document.createElement('small');
    status.textContent=costs.get(edge.id)===null?'Unavailable under current simulation':
      route().edges.includes(edge.id)?'On this route':'Modeled connection';
    row.append(status);
    const landing=passageLanding(levels,edge,view);
    const targets=landing?[landing.remote]:[levels.nodes.get(edge.a),levels.nodes.get(edge.b)];
    for(const node of targets){
      const button=document.createElement('button');button.type='button';
      button.textContent=`${campus?'View':'Across to'} ${landingLabel(levels,node)}`;
      button.onclick=()=>{selectedPassage=edge.id;setFloorView(node.building,node.floorId);$('passage-heading').focus();};
      row.append(button);
    }
    const note=document.createElement('small');note.className='passage-note';
    const evidence={
      'public-reference-inferred-floor':'Landing floors and geometry are estimated.',
      'historical-reference-estimated-endpoint':'Historical source. Landing positions and geometry are estimated.'
    };
    note.textContent=edge.evidenceNote||evidence[edge.topologySource]||'Geometry and travel time are modeled.';
    if(edge.sourceUrl){
      const source=document.createElement('a');source.href=edge.sourceUrl;source.target='_blank';source.rel='noopener';
      source.textContent='Source';note.append(' · ',source);
    }
    row.append(note);
    return row;
  }));
}

function syncItinerarySelection(){
  for(const button of $('route-levels').querySelectorAll('button')){
    const selected=view.mode==='campus'?button.dataset.floor==='':button.dataset.floor===view.floorId;
    button.setAttribute('aria-pressed',String(selected));
  }
}
function renderMapItinerary(r){
  const list=$('route-levels'),groups=r.levelItinerary??[];
  $('map-itinerary').hidden=!groups.length;
  list.replaceChildren();
  let offset=0;
  for(const group of groups){
    const item=document.createElement('li');
    if(offset){
      const edge=graph.edges.get(r.edges[offset-1]);
      const transition=document.createElement('span');transition.className='level-transition';
      const type=edge.connectionType;
      const name=type==='building-passage'?(/tunnel/i.test(edge.label)?'Tunnel':/bridge/i.test(edge.label)?'Bridge':'Passage'):
        {stairs:'Stairs',elevator:'Elevator',}[type];
      transition.textContent=name?`${name} →`:'→';
      if(name)transition.title=edge.label;
      item.append(transition);
    }
    const button=document.createElement('button');button.type='button';
    button.dataset.floor=group.floorId??'';
    button.textContent=group.buildingId?`${levels.buildings.get(group.buildingId).short} · ${group.floorLabel}`:'Outdoors';
    button.onclick=()=>{if(group.buildingId)setFloorView(group.buildingId,group.floorId);else $('campus-view').click();};
    item.append(button);list.append(item);offset+=group.nodeIds.length;
  }
  syncItinerarySelection();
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
      const open=document.createElement('button');open.textContent='View level';open.onclick=()=>{setFloorView(building.id,floor.id);$('places-dialog').close();};heading.append(name,open);section.append(heading);
      const list=document.createElement('ul');
      for(const n of nodes.filter(n=>n.floorId===floor.id)){
        const item=document.createElement('li'),label=document.createElement('span');label.textContent=n.label.split(' · ').at(-1);item.append(label);
        const button=document.createElement('button');button.textContent='Route here';button.setAttribute('aria-label','Route to '+placeLabel(levels,n));button.onclick=()=>{
          if(busy){toast('Wait for the current backend calculation.');return;}
          $('places-dialog').close();$('destination').value=n.id;setFloorView(building.id,floor.id);findRoute('Destination selected from building hierarchy');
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
  if(!r||!record.agreement){card.innerHTML='<div class="route-card no-route">Unable to validate this route.</div>';return;}
  if(!Number.isFinite(r.cost)){card.innerHTML='<div class="route-card no-route"><strong>No available route</strong><p>No modeled path meets the current route conditions. Reset conditions or choose another place.</p></div>';$('directions').replaceChildren();$('step-count').textContent='';return;}
  const summary=routeSummary(r);
  const segments=r.environmentMeters??{outdoor:summary.outdoorM};
  const distanceBreakdown=Object.entries(segments).filter(([,meters])=>meters>0)
    .map(([type,meters])=>`<span class="route-context ${type}">${Math.round(meters)} m · ${ENVIRONMENT_LABELS[type]}</span>`).join('');
  const previewLabel=walkIndex===null?'Preview route':walkIndex>=r.nodes.length-1?'Finish preview':`Next segment · ${walkIndex+1} / ${r.edges.length}`;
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
    const edge=graph.edges.get(r.edges[walkIndex-1]);
    current.textContent=edge?edgeDescription(levels,edge,r.nodes[walkIndex-1],r.nodes[walkIndex]):
      `Start at ${placeLabel(levels,graph.nodes.get(origin))}`;
    card.querySelector('.preview-button').before(current);
  }
  $('preview-route').onclick=()=>{
    walkIndex=walkIndex===null?0:walkIndex>=r.nodes.length-1?null:walkIndex+1;
    if(walkIndex!==null){
      const point=graph.nodes.get(r.nodes[walkIndex]),edge=graph.edges.get(r.edges[walkIndex-1]??r.edges[0]);
      const target=previewView(point,edge);
      if(target.mode==='campus'&&view.mode!=='campus')$('campus-view').click();
      if(target.mode==='floor'&&(view.mode!=='floor'||view.floorId!==target.floorId))setFloorView(target.buildingId,target.floorId);
    }
    renderRoute();renderMap();$('preview-route').focus({preventScroll:true});
  };
  $('step-count').textContent=`${r.edges.length} segments`;
  const directions=$('directions');directions.replaceChildren();
  function step(label,detail,index,source,context){
    const li=document.createElement('li');li.className='direction-item'+(walkIndex===index?' current':'');
    if(walkIndex===index)li.setAttribute('aria-current','step');
    const main=document.createElement('span');main.textContent=label;
    const sub=document.createElement('small');
    if(context){const badge=document.createElement('b');badge.className=`route-context ${context}`;badge.textContent=ENVIRONMENT_LABELS[context];sub.append(badge,' ');}
    sub.append(detail);
    if(source){const link=document.createElement('a');link.href=source;link.target='_blank';link.rel='noopener';link.textContent='Source';sub.append(' · ',link);}
    li.append(main,sub);directions.append(li);
  }
  step(`Start at ${placeLabel(levels,graph.nodes.get(origin))}`,'Modeled place; not field-verified',0);
  r.edges.forEach((id,i)=>{const e=graph.edges.get(id);step(e.label,edgeDescription(levels,e,r.nodes[i],r.nodes[i+1]),i+1,e.sourceUrl,edgeEnvironment(e));});
  step(`Arrive at ${placeLabel(levels,graph.nodes.get(destination))}`,'End of simulated route',r.nodes.length);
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
function renderAll(){renderRoute();renderUpdate();renderMapItinerary(route());renderPassages();renderMap();renderResearch();$('penalty-note').textContent=`Outdoor penalty: ${penalty} s/m`;}
function drawSchematic(){
  const layer=$('schematic');layer.replaceChildren();
  if(!dataset)return;
  if(view.mode==='floor'){
    const b=levels.buildings.get(view.buildingId),bounds=mapBounds(dataset,view);
    layer.append(el('rect',{x:bounds.x,y:bounds.y,width:bounds.width,height:bounds.height,rx:10,fill:'#edf2f5'}));
    layer.append(el('polygon',{points:b.points,fill:'#fff',stroke:'#c2d3e5',
      'stroke-width':1.5,'stroke-dasharray':'4 3'}));
    return;
  }
  const bounds=mapBounds(dataset,view);
  layer.append(el('rect',{...bounds,fill:'#edf2f5'}));
  for(const b of buildings){const shape=el('polygon',{points:b.points,class:'building-shape','data-building':b.id,role:'button',tabindex:0,'aria-label':`Set destination to ${b.name}`});layer.append(shape);layer.append(el('text',{x:b.x,y:b.y,'text-anchor':'middle',class:'building-name','data-label-building':b.id},b.short));}
  const trees=[[900,350],[875,370],[920,335],[1630,275],[1660,270],[1690,275],[1708,280],[1555,520],[1575,531],[1600,525],[1730,530],[1760,534],[1800,530],[1270,630],[1250,646],[1287,642],[1760,740],[1795,755],[1810,735],[800,625],[830,620]];
  trees.forEach(([cx,cy],i)=>{layer.append(el('circle',{cx,cy,r:11+(i%3)*3,fill:i%2?'#c9ddcf':'#d3e3d7',opacity:.8}));});
}
function moveCamera() {
  $('map-camera').setAttribute('transform', `translate(${camera.x},${camera.y}) scale(${camera.s})`);
}
function mapEdgePoints(edge,from){
  if(edge.connectionType==='building-passage'){
    return passagePoints(levels,edge,view,from)?.map(pair=>pair.join(',')).join(' ');
  }
  return edgeInView(levels,edge,view)?polyline(edge):null;
}
function renderMap(){
  if(!record)return;const scale=camera.s,r=route();
  $('map-camera').setAttribute('transform',`translate(${camera.x},${camera.y}) scale(${scale})`);
  document.querySelectorAll('.building-shape').forEach(p=>p.classList.toggle('selected',p.dataset.building===graph.nodes.get(destination).building));
  const endpointBuildings = [graph.nodes.get(origin).building, graph.nodes.get(destination).building];
  document.querySelectorAll('.building-name').forEach(label=>{
    label.style.fontSize = `${12/scale}px`;
    label.style.display = scale < .25 && !endpointBuildings.includes(label.dataset.labelBuilding) ? 'none' : '';
  });
  const unavailable=new Set(record.costSnapshot.filter(item=>item.cost===null).map(item=>item.id));
  const network=$('network-layer');network.replaceChildren();
  for(const e of edges.filter(e=>edgeInView(levels,e,view))){const closed=unavailable.has(e.id);network.append(el('polyline',{points:polyline(e),class:'map-path',stroke:closed?'#da7770':e.geometryBasis==='osm'?'#a6bfc6':'#cedae4','stroke-width':closed?3/scale:1.6/scale,'stroke-dasharray':closed?`${4/scale} ${4/scale}`:null,opacity:closed?1:e.geometryBasis==='osm'?.85:.42,'pointer-events':'none'}));if(closed){const p=edgePoints(e)[Math.floor(edgePoints(e).length/2)],q=edgePoints(e)[0];const x=(p.x+q.x)/2,y=(p.y+q.y)/2;network.append(el('circle',{cx:x,cy:y,r:9/scale,fill:'#fff',stroke:'#dc746d','stroke-width':1.5/scale}));network.append(el('path',{d:`M${x-3/scale} ${y-3/scale}L${x+3/scale} ${y+3/scale}M${x+3/scale} ${y-3/scale}L${x-3/scale} ${y+3/scale}`,stroke:'#dc746d','stroke-width':1.5/scale}));}}
  const old=$('previous-route-layer');old.replaceChildren();const previousDiffers=previousRoute&&JSON.stringify(previousRoute.edges)!==JSON.stringify(r.edges);$('old-route-legend').hidden=!previousDiffers;
  const chosen=displayedPassage();
  const onRoute=new Set(r.edges);
  for(const edge of passages){
    if(onRoute.has(edge.id))continue;
    if(view.mode==='campus'&&!$('show-passages').checked&&
        !($('passage-panel').open&&chosen===edge))continue;
    const points=mapEdgePoints(edge);
    if(!points)continue;
    const closed=unavailable.has(edge.id);
    network.append(el('polyline',{points,class:'map-path','data-passage-id':edge.id,
      stroke:closed?'#b94e4e':'#597bbd','stroke-width':(chosen===edge?4:2.5)/scale,
      'stroke-dasharray':`${4/scale} ${3/scale}`,'pointer-events':'none'}));
  }
  if(previousDiffers)for(const id of previousRoute.edges){const e=graph.edges.get(id),points=mapEdgePoints(e);if(points)old.append(el('polyline',{points,class:'map-path',fill:'none',stroke:'#a2b2c6','stroke-width':4/scale,'stroke-dasharray':`${5/scale} ${5/scale}`,opacity:.8,'pointer-events':'none'}));}
  const layer=$('route-layer');layer.replaceChildren();
  for(const [i,id] of r.edges.entries()){
    const e=graph.edges.get(id);
    const points=mapEdgePoints(e,r.nodes[i]);
    if(!points)continue;
    const context=edgeEnvironment(e),passage=e.connectionType==='building-passage';
    layer.append(el('polyline',{points,class:'map-path',stroke:'white','stroke-width':8/scale,'pointer-events':'none'}));
    const pattern={outdoor:[7,5],covered:[9,4,2,4],entrance:[1,7]}[context];
    layer.append(el('polyline',{points,class:`map-path context-${context}`,'stroke-width':4.5/scale,
      'stroke-dasharray':pattern?.map(value=>value/scale).join(' ')??null,'pointer-events':'none',
      'data-passage-id':passage?id:null,'marker-end':passage?'url(#passage-arrow)':null}));
  }
  const places=$('places-layer');places.replaceChildren();
  const landings=passages.map(edge=>({edge,landing:passageLanding(levels,edge,view)}))
    .filter(item=>item.landing);
  const landingIds=new Set(landings.map(item=>item.landing.local.id));
  const shownPlaces=view.mode==='floor'?nodes.filter(n=>nodeInView(levels,n,view)):
    [...new Set([origin,destination])].map(id=>graph.nodes.get(id));
  for(const place of shownPlaces){
    const selected=place.id===destination,isOrigin=place.id===origin,g=el('g',{transform:`translate(${place.x} ${place.y}) scale(${1/scale})`,class:'place-button','data-destination':place.id,role:'button',tabindex:0,'aria-label':`Set destination to ${placeLabel(levels,place)}`});
    if(selected)g.append(el('circle',{cx:0,cy:0,r:18,fill:'#1761eb',opacity:.11}));
    g.append(el('circle',{cx:0,cy:0,r:selected?9:isOrigin?7:5.5,fill:selected?'#1761eb':'white',stroke:isOrigin?'#1761eb':selected?'white':'#9cb6d0','stroke-width':selected?2.5:2}));
    if(selected)g.append(el('circle',{cx:0,cy:0,r:2.8,fill:'white'}));
    const symbol={'stairs-landing':'S','elevator-landing':'E','transfer-portal':'P'}[place.spaceType];
    const label=view.mode==='floor'?place.spaceType==='stairs-landing'?'Stairs':place.spaceType==='elevator-landing'?'Elevator':place.label.split(' · ').at(-1):
      place.building?`${levels.buildings.get(place.building).short} · ${levels.floors.get(place.floorId).label}`:'Outdoors';
    if(selected||isOrigin){
      const width=label.length*6.7+19,labelY=selected?14:-39;
      g.append(el('rect',{x:-width/2,y:labelY,width,height:23,rx:6,fill:'white',stroke:'#d4e1ee','stroke-width':1}),
        el('text',{x:0,y:labelY+16,'text-anchor':'middle','font-size':12,'font-weight':600,fill:selected?'#1c5ed1':'#52769d'},label));
    }else if(view.mode==='floor'&&symbol&&!landingIds.has(place.id)){
      g.append(el('text',{x:0,y:3.5,'text-anchor':'middle','font-size':9,'font-weight':700,fill:'#65478d'},symbol));
    }
    g.append(el('title',{},label));
    places.append(g);
  }
  landings.forEach(({edge,landing},i)=>{
    const {x,y}=landing.local;
    const badge=el('g',{transform:`translate(${x} ${y}) scale(${1/scale})`,'pointer-events':'none',
      'aria-hidden':'true','data-landing-id':edge.id});
    const color=unavailable.has(edge.id)?'#a54444':'#244fa7';
    badge.append(el('circle',{cx:0,cy:0,r:9,fill:color,stroke:'white','stroke-width':2}),
      el('text',{x:0,y:3.5,'text-anchor':'middle','font-size':10,'font-weight':700,fill:'white'},i+1));
    places.append(badge);
  });
  const marker=$('walk-marker-layer');marker.replaceChildren();if(walkIndex!==null&&r.nodes[walkIndex]){const n=graph.nodes.get(r.nodes[walkIndex]);if(nodeInView(levels,n,view))marker.append(el('circle',{cx:n.x,cy:n.y,r:13/scale,fill:'#123e7c',stroke:'white','stroke-width':4/scale}));}
}
function fitMap(){if(!dataset)return;const r=svg.getBoundingClientRect();if(!r.width||!r.height)return;const b=mapBounds(dataset,view);camera.s=Math.min((r.width-40)/b.width,(r.height-60)/b.height);camera.x=(r.width-b.width*camera.s)/2-b.x*camera.s;camera.y=(r.height-b.height*camera.s)/2-b.y*camera.s;renderMap();}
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
$('floor-plans-button').onclick=async()=>{try{if(!mapCatalog.length){const response=await fetch('../editor/maps.json');if(!response.ok)throw new Error('Reference library could not be loaded.');mapCatalog=(await response.json()).maps;$('floor-building').replaceChildren(...buildings.map(b=>new Option(b.name,b.id)));}const target=graph.nodes.get(destination);const b=view.mode==='floor'?view.buildingId:target.building;const floorId=view.mode==='floor'?view.floorId:target.floorId;$('floor-building').value=b;floorChoices();const sheet=levels.floors.get(floorId)?.referenceSheetIds?.[0];if(sheet){$('floor-map').value=sheet;showFloor();}$('floor-dialog').showModal();}catch(error){toast(error.message,true);}};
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
