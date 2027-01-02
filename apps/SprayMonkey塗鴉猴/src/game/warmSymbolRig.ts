import { handheldTexture } from './handheldAssets';
import {Assets, type Texture} from 'pixi.js';
import manifest from './artBriefSymbols.json';
const warming=new Map<string,Promise<unknown>>();
/** Warm only symbols actually visible on a reel, before their first win gesture. */
export function warmSymbolRig(id:string):Promise<unknown>{
 const rig=(manifest.rigs as Record<string,{plate:string;parts:{file:string}[];mask:string|null;frame:string|null}>)[id];
 if(!rig)return Promise.resolve();
 let pending=warming.get(id);
 if(!pending){const prefix=`${import.meta.env.BASE_URL}assets/artBriefSymbols/`;const files=[rig.plate,...rig.parts.map(p=>p.file),...(rig.mask?[rig.mask]:[]),...(rig.frame?[rig.frame]:[])];pending=Promise.all(files.map(file=>Assets.load<Texture>(handheldTexture(prefix+file)))).catch(error=>{warming.delete(id);throw error;});warming.set(id,pending);}
 return pending;
}
