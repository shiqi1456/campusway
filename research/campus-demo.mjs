// Synthetic routing network positioned on a real UB campus reference.
// Building positions follow the official basemap. ALL graph connections,
// distances and travel times below are unverified simulation assumptions.
// This dataset must never be relabeled as the verified campus pilot graph.
const n=(id,label,building,x,y,kind='junction')=>({id,label,building,x,y,kind});
export const nodes=[
  n('cp-lobby','Capen Hall · lobby','capen',1020,450,'destination'),n('cp-east','Capen · east connector','capen',1128,417,'entrance'),n('cp-south','Capen · south entrance','capen',1045,563,'entrance'),n('cp-west','Capen · west connector','capen',953,500,'entrance'),
  n('t-lobby','Talbert Hall · lobby','talbert',800,510,'destination'),n('t-east','Talbert · east connector','talbert',896,500,'entrance'),n('t-south','Talbert · south entrance','talbert',820,563,'entrance'),
  n('n-west','Norton · west connector','norton',1130,360,'entrance'),n('n-lobby','Norton Hall · lobby','norton',1250,360,'destination'),n('n-south','Norton · south connector','norton',1250,430,'entrance'),n('n-east','Norton · east connector','norton',1395,360,'entrance'),
  n('k-west','Knox · west connector','knox',1425,360,'entrance'),n('k-lobby','Knox Hall · lobby','knox',1480,375,'destination'),n('k-east','Knox · east connector','knox',1555,410,'entrance'),
  n('su-west','Student Union · west connector','student_union',1756,410,'entrance'),n('su-lobby','Student Union · lobby','student_union',1860,390,'destination'),n('su-south','Student Union · south connector','student_union',1920,445,'entrance'),
  n('o-north','O’Brian · north entrance','obrian',1390,525,'entrance'),n('o-lobby','O’Brian Hall · lobby','obrian',1420,590,'destination'),n('o-east','O’Brian · east entrance','obrian',1545,590,'entrance'),
  n('l-north','Lockwood · north connector','lockwood',1900,620,'entrance'),n('l-lobby','Lockwood Library · lobby','lockwood',1930,710,'destination'),
  n('p-west','West promenade junction',null,900,580),n('p-talbert','Talbert promenade junction',null,820,580),n('p-capen','Capen plaza junction',null,1145,580),n('p-plaza','Founders Plaza junction',null,1270,565),n('p-obrian','O’Brian promenade junction',null,1370,490),n('p-mid','Central promenade junction',null,1600,490),n('p-east','East promenade junction',null,1780,490),n('p-su','Union walkway junction',null,1870,550),n('p-lockwood','Lockwood walkway junction',null,1850,620)
];
const edge=(id,a,b,label,seconds,meters,outdoorM=0,points=null)=>({id,a,b,label,baseTimeS:seconds,lengthM:meters,outdoorM,points,verification:'unverified',weightSource:'synthetic-assumption',floor:null,direction:'both'});
export const edges=[
  edge('cp-inner-east','cp-lobby','cp-east','Capen east corridor',30,38),edge('cp-inner-south','cp-lobby','cp-south','Capen south corridor',30,38),edge('cp-inner-west','cp-lobby','cp-west','Capen west corridor',26,34),
  edge('talbert-link','t-east','cp-west','Talbert–Capen connector',24,30),edge('talbert-east','t-lobby','t-east','Talbert east corridor',24,32),edge('talbert-south','t-lobby','t-south','Talbert south corridor',20,26),
  edge('capen-norton','cp-east','n-west','Capen–Norton connector',25,32),edge('norton-west','n-west','n-lobby','Norton west corridor',35,45),edge('norton-east','n-lobby','n-east','Norton east corridor',35,45),edge('norton-south','n-lobby','n-south','Norton south corridor',25,32),
  edge('norton-knox','n-east','k-west','Norton–Knox connector',10,13),edge('knox-west','k-west','k-lobby','Knox west corridor',24,31),edge('knox-east','k-lobby','k-east','Knox east corridor',26,33),
  edge('knox-union','k-east','su-west','Knox–Union connector',100,120,0,[[1555,410],[1640,445],[1756,445],[1756,410]]),edge('union-west','su-west','su-lobby','Union west corridor',30,39),edge('union-south','su-lobby','su-south','Union south corridor',20,27),
  edge('union-lockwood','su-south','l-north','Union–Lockwood connector',90,110,0,[[1920,445],[1975,480],[2030,535],[1975,590],[1900,620]]),edge('lockwood-inner','l-north','l-lobby','Lockwood entry corridor',30,39),
  edge('norton-obrian','n-south','o-north','Norton–O’Brian connector',85,100,0,[[1250,430],[1340,430],[1340,525],[1390,525]]),edge('obrian-north','o-north','o-lobby','O’Brian north corridor',25,33),edge('obrian-east','o-lobby','o-east','O’Brian east corridor',30,40),
  edge('capen-exit','cp-south','p-capen','Capen south approach',12,16,16,[[1045,563],[1045,580],[1145,580]]),edge('capen-west-exit','cp-west','p-west','Capen west approach',22,30,30,[[953,500],[930,500],[930,580],[900,580]]),
  edge('talbert-exit','t-south','p-talbert','Talbert south approach',8,11,11),edge('west-walk','p-talbert','p-west','West promenade',20,27,27),edge('capen-walk','p-west','p-capen','Capen promenade',50,67,67),
  edge('plaza-west','p-capen','p-plaza','Founders Plaza · west',20,27,27),edge('plaza-east','p-plaza','p-obrian','Founders Plaza · east',18,24,24,[[1270,565],[1270,490],[1370,490]]),
  edge('promenade-central','p-obrian','p-mid','Founders Promenade · central',42,57,57),edge('promenade-east','p-mid','p-east','Founders Promenade · east',38,51,51),edge('union-walk','p-east','p-su','Union south walkway',21,28,28,[[1780,490],[1870,490],[1870,550]]),
  edge('lockwood-approach','p-su','l-north','Lockwood north approach',22,30,30),edge('union-entry','p-east','su-west','Union west approach',24,32,32,[[1780,490],[1720,490],[1720,410],[1756,410]]),edge('obrian-entry','p-obrian','o-north','O’Brian north approach',10,14,14),
  edge('obrian-walk','o-east','p-mid','O’Brian east walkway',22,30,30,[[1545,590],[1570,590],[1570,490],[1600,490]]),edge('lockwood-west-walk','p-mid','p-lockwood','Library west walkway',58,78,78,[[1600,490],[1800,490],[1850,540],[1850,620]]),edge('lockwood-west-entry','p-lockwood','l-north','Library north approach',15,20,20)
];
export const buildings=[
  {id:'capen',name:'Capen Hall',short:'Capen',x:1037,y:392,points:'954,300 1130,300 1130,563 954,563'},
  {id:'talbert',name:'Talbert Hall',short:'Talbert',x:814,y:467,points:'750,416 815,416 815,447 897,447 897,503 870,503 870,563 750,563'},
  {id:'norton',name:'Norton Hall',short:'Norton',x:1255,y:320,points:'1130,300 1394,300 1394,358 1366,358 1366,420 1190,420 1190,476 1130,476'},
  {id:'knox',name:'Knox Hall',short:'Knox',x:1480,y:325,points:'1425,296 1548,296 1562,314 1562,432 1542,462 1400,462 1370,434 1370,420 1394,420 1394,358 1425,358'},
  {id:'student_union',name:'Student Union',short:'Student Union',x:1885,y:320,points:'1760,200 1890,200 1890,221 1947,221 2010,266 2040,316 2040,445 1757,445 1757,313 1760,313'},
  {id:'obrian',name:'O’Brian Hall',short:'O’Brian',x:1425,y:558,points:'1364,516 1507,516 1507,546 1545,546 1545,650 1310,650 1310,590 1335,590 1335,540 1364,540'},
  {id:'lockwood',name:'Lockwood Library',short:'Lockwood',x:1954,y:752,points:'1856,535 2032,535 2032,780 1856,780'}
];
export const destinations=nodes.filter(n=>n.kind==='destination');
export const dataset={id:'capen-area-synthetic-demo-v1',name:'Capen-area research simulation',status:'synthetic-unverified',nodes,edges,buildings,
  provenance:{basemap:'data/derived/ub_north_capen/capen_centered_study_area_basemap.png',basemapSource:'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html',floorPlanIndex:'editor/maps.json',note:'Approximate building placement follows the official basemap. All node locations, connectivity, lengths, walking times and indoor classifications are synthetic hypotheses, not field-verified campus data. The diagram is not a floor plan.'}};
export function initialConditions(){return new Map(edges.map(e=>[e.id,{closed:false,delayS:0}]));}
export function costUpdates(conditions,penalty){return edges.map(e=>({id:e.id,cost:conditions.get(e.id).closed?Infinity:e.baseTimeS+conditions.get(e.id).delayS+penalty*e.outdoorM}));}
export function routeSummary(route,conditions){const selected=route.edges.map(id=>edges.find(e=>e.id===id));return {walkS:selected.reduce((s,e)=>s+e.baseTimeS+conditions.get(e.id).delayS,0),distanceM:selected.reduce((s,e)=>s+e.lengthM,0),outdoorM:selected.reduce((s,e)=>s+e.outdoorM,0)};}
