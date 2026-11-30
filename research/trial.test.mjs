import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runTrial} from './trial.mjs';
test('seed records identical graphs, updates and costs despite timing noise',()=>{const a=runTrial({size:8,updates:20,seed:42}),b=runTrial({size:8,updates:20,seed:42});assert.deepEqual(a.workload,b.workload);assert.equal(a.correctnessPassed,true);assert.equal(b.correctnessPassed,true);assert.deepEqual(a.records.map(r=>r.changes),b.records.map(r=>r.changes));assert.deepEqual(a.records.map(r=>Object.values(r.results).map(x=>x.cost)),b.records.map(r=>Object.values(r.results).map(x=>x.cost)));assert.equal(a.records[0].phase,'initial');assert.equal(a.records.slice(1).every(r=>r.phase==='update'),true);});
