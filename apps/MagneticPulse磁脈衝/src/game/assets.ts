import { assets as assetBase } from '$app/paths';
import { castTextureFile } from './castRig';
import { FRACTURE_SYMBOLS } from './clearMotion';

const sprite = (file: string, preload=false) => ({
 type: 'sprite' as const,
 src: assetBase+'/assets/pulse/'+file+'.webp',
 preload,
});
const effect = (file:string) => ({
 type:'sprite' as const,
 src:assetBase+'/assets/pulse/effekseer/'+file+'.png',
 preload:false,
});
const symbol = (file:string) => sprite('symbols-v2/'+file);

const assets = {
 mgBgBase: sprite('reactor-deck',true), mgBgFree: sprite('coolant-deck'),
 mgH1: symbol('h1'), mgH2: symbol('h2'), mgH3: symbol('h3'), mgH4: symbol('h4'),
 mgL1: symbol('l1'), mgL2: symbol('l2'), mgL3: symbol('l3'), mgL4: symbol('l4'),
 mgS: symbol('s'), mgP: symbol('p'),
 mgLogo: sprite('p'), mgLoader: sprite('p'), mgBuyTile: sprite('p'),
 mgFsPanel: sprite('p'), mgFsSign: sprite('s'),
 gyroOuter: symbol('gyro-outer'), gyroInner: symbol('gyro-inner'), gyroBall: symbol('gyro-ball'),
 coilWarm: symbol('coil-warm'), coilCold: symbol('coil-cold'), coilLock: symbol('coil-lock'),
 pressureRing:effect('pressure-ring'), windRibbon:effect('wind-ribbon'), contactSpark:effect('contact-spark'),
 pulseImpactRim:effect('pulse-impact-rim'),
 clearField:effect('clear-field'),
 clearChips:{type:'spriteSheet' as const,src:assetBase+'/assets/pulse/effekseer/clear-chips.json'},
 'cast-operator-body': sprite(castTextureFile('operator','body')),
 'cast-operator-head': sprite('cast-operator-head'),
 'cast-operator-sleeve': sprite('cast-operator-sleeve'),
 'cast-operator-gauntlet': sprite(castTextureFile('operator','gauntlet')),
 'cast-supervisor-body': sprite(castTextureFile('supervisor','body')),
 'cast-supervisor-head': sprite('cast-supervisor-head'),
 'cast-supervisor-sleeve': sprite('cast-supervisor-sleeve'),
 'cast-supervisor-gauntlet': sprite(castTextureFile('supervisor','gauntlet')),
 ...Object.fromEntries(FRACTURE_SYMBOLS.map(name=>['fracture-'+name,{
  type:'spriteSheet' as const,
  src:assetBase+'/assets/pulse/fracture/'+name.toLowerCase()+'.json',
 }])),
};
export default assets;
