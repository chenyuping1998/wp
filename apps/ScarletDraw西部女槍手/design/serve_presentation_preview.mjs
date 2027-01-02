import {createServer} from 'vite';
import {svelte} from '@sveltejs/vite-plugin-svelte';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const fixture=path.join(root,'design/qa_presentation');
const contextFile=path.join(root,'src/game/context').replaceAll('\\','/');
const spineRuntime=path.resolve(root,'../../packages/pixi-svelte/node_modules/@esotericsoftware/spine-pixi-v8/dist/index.js');
const server=await createServer({root,configFile:false,cacheDir:path.join(root,'node_modules/.cache/fang-presentation-vite'),plugins:[{
 name:'fang-loading-preview',enforce:'pre',resolveId(s,importer){
  if(s==='utils-shared/amount')return path.join(fixture,'fixture.svelte.ts');
  if(importer&&s.includes('stateGame.svelte'))return path.join(fixture,'fixture.svelte.ts');
  if(s==='components-pixi') return '\0fang-fade';
  if(importer&&s.startsWith('.')&&path.resolve(path.dirname(importer),s).replaceAll('\\','/').replace(/\.ts$/,'')===contextFile)return path.join(fixture,'fixture.svelte.ts');
 },load(id){if(id==='\0fang-fade')return `export {default as FadeContainer} from ${JSON.stringify(path.resolve(root,'../../packages/components-pixi/src/components/FadeContainer.svelte').replaceAll('\\','/'))};`;}
},svelte({configFile:false})],resolve:{alias:{'@esotericsoftware/spine-pixi-v8':spineRuntime,'pixi-svelte':path.join(fixture,'pixi.ts'),'components-layout':path.join(fixture,'layout.ts'),'components-shared':path.join(fixture,'shared.ts'),'state-shared':path.join(fixture,'fixture.svelte.ts')}},optimizeDeps:{entries:['design/qa_presentation/index.html'],include:['pixi.js','svelte']},server:{host:'127.0.0.1',port:4355,strictPort:true,fs:{allow:[root,path.resolve(root,'../..')]}}});
await server.listen();console.log('FANG PRESENTATION http://127.0.0.1:4355/design/qa_presentation/index.html');
