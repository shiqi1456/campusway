// One-time data migration. Runtime Python never invokes JavaScript algorithms.
import {dataset} from '../research/campus-demo.mjs';
import {mkdir,writeFile} from 'node:fs/promises';
const directory=new URL('../data/datasets/',import.meta.url);
await mkdir(directory,{recursive:true});
await writeFile(new URL('capen-area-demo-v1.json',directory),JSON.stringify(dataset,null,2)+'\n');
console.log('Exported the explicitly synthetic demonstration dataset.');
