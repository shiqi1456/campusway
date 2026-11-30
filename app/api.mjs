// Transport only. This module contains no route-search or weight-update code.
export class ApiError extends Error {
  constructor(message,status=0){super(message);this.status=status;}
}
export function sessionNeedsReplacement(error){
  return error.status===404||error.status===409;
}
export async function restoreSavedSession(id,loadSession){
  if(!id)return {snapshot:null,replaced:false};
  try{return {snapshot:await loadSession(id),replaced:false};}
  catch(error){
    if(!sessionNeedsReplacement(error))throw error;
    return {snapshot:null,replaced:true};
  }
}
async function request(path,{method='GET',body,timeout=15000}={}){
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),timeout);
  const started=performance.now();
  try{
    const response=await fetch(path,{method,headers:body?{'Content-Type':'application/json'}:{},
      body:body?JSON.stringify(body):undefined,signal:controller.signal,cache:'no-store'});
    let data;try{data=await response.json();}catch{throw new ApiError('Python API returned an invalid response. Start the FastAPI backend.',response.status);}
    if(!response.ok){const detail=Array.isArray(data.detail)?data.detail.map(e=>e.msg).join('; '):data.detail;throw new ApiError(detail||`Request failed (${response.status}).`,response.status);}
    if(response.headers.get('X-CampusWay-Engine')!=='Python')throw new ApiError('The Python computation backend is not connected.');
    return {data,httpMs:performance.now()-started,serverMs:Number(response.headers.get('X-Server-Time-Ms')||0)};
  }catch(error){if(error instanceof ApiError)throw error;throw new ApiError(error.name==='AbortError'?'Python backend timed out. Reconnect to load its confirmed state.':'Python backend unavailable. Start the service, then reconnect.');}
  finally{clearTimeout(timer);}
}
export const api={
  graph:()=>request('/api/graph'),
  session:id=>request(`/api/sessions/${encodeURIComponent(id)}`),
  route:body=>request('/api/routes',{method:'POST',body}),
  update:body=>request('/api/graph/updates',{method:'POST',body}),
  exportSession:id=>request(`/api/sessions/${encodeURIComponent(id)}/export`),
  submitTrial:body=>request('/api/experiments',{method:'POST',body}),
  trial:id=>request(`/api/experiments/${encodeURIComponent(id)}`),
  trialResult:id=>request(`/api/experiments/${encodeURIComponent(id)}/result`),
};
