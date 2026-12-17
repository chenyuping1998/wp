// Resolve installed tool bins without coupling scripts to pnpm's store hash.
import { createRequire } from 'node:module';
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {spawnSync} from 'node:child_process';
const req=createRequire(import.meta.url),root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const [name,...args]=process.argv.slice(2);let pkg;
try{pkg=req.resolve(name+'/package.json');}catch{
 const store=path.resolve(root,'../../node_modules/.pnpm');
 const candidates=fs.readdirSync(store).filter(n=>n.startsWith(name+'@'));
 pkg=candidates.map(n=>path.join(store,n,'node_modules',name,'package.json')).find(p=>fs.existsSync(p));
}
if(!pkg)throw Error('Installed tool not found: '+name);
const meta=JSON.parse(fs.readFileSync(pkg,'utf8'));const bin=typeof meta.bin==='string'?meta.bin:meta.bin[name];
const result=spawnSync(process.execPath,[path.resolve(path.dirname(pkg),bin),...args],{cwd:root,stdio:'inherit'});
if(result.error)throw result.error;process.exit(result.status??1);
