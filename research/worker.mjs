import {runTrial} from './trial.mjs';
self.onmessage=event=>{try{self.postMessage({result:runTrial(event.data)});}catch(error){self.postMessage({error:error.message});}};
