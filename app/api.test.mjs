import test from 'node:test';
import assert from 'node:assert/strict';
import {ApiError,restoreSavedSession} from './api.mjs';

test('a compatible session restores the existing confirmed snapshot',async()=>{
  const snapshot={data:{sessionId:'existing',revision:5}};
  const result=await restoreSavedSession('existing',async id=>{
    assert.equal(id,'existing');
    return snapshot;
  });
  assert.deepEqual(result,{snapshot,replaced:false});
});

test('a missing or incompatible session starts a replacement',async()=>{
  for(const status of [404,409]){
    const load=async()=>{throw new ApiError('Saved session unavailable',status);};
    assert.deepEqual(await restoreSavedSession('existing',load),{snapshot:null,replaced:true});
    assert.deepEqual(await restoreSavedSession(null,load),{snapshot:null,replaced:false});
  }
});

test('network and server errors still surface as connection failures',async()=>{
  for(const status of [0,500]){
    const error=new ApiError('Service unavailable',status);
    await assert.rejects(restoreSavedSession('existing',async()=>{throw error;}),error);
  }
});
