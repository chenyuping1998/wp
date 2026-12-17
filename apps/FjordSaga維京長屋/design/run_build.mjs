// Execute the package's complete build pipeline without a package-manager install.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {spawnSync} from 'node:child_process';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');const script=JSON.parse(fs.readFileSync(path.join(root,'package.json'),'utf8')).scripts.build;
for(const command of script.split(' && ')){
 const [bin,...args]=command.split(/\s+/);console.log('\n> '+command);
 const result=spawnSync(bin==='node'?process.execPath:bin,args,{cwd:root,stdio:'inherit'});
 if(result.error)throw result.error;if(result.status!==0)process.exit(result.status??1);
}
console.log('Complete package build pipeline passed.');
