<script lang="ts">
 import {SpineProvider,SpineTrack} from 'pixi-svelte';
 import CountFace from './CountFace.svelte';import CountCape from './CountCape.svelte';import CountRigBridge from './CountRigBridge.svelte';
 import CountShadow from './CountShadow.svelte';
 import CountBatBurst from './CountBatBurst.svelte';
 import CountShoulderCaps from './CountShoulderCaps.svelte';
 const props:{animationName:string;loop?:boolean;previewTime?:number;onorigin?:(point:{x:number;y:number})=>void;onrelease?:(point:{x:number;y:number})=>void;onpoint?:()=>void;ontakeoff?:()=>void;onland?:()=>void}=$props();

// Transition timing by where the Count is going (2026-11-15): snap into a hit, ease back out to idle.
const MIX_INTO:Record<string,number>={idle:.35,cheer:.1,shock:.1,jolt:.1,throw:.12,fistPump:.14,flex:.14,laugh:.15,clap:.15,dance:.18,dance2:.18,anticipate:.22,sigh:.28,disappoint:.25,
 // 12-12 batch 3: the frights snap in, the vain acts and the waltz ease in
 cowerCape:.1,startle:.08,hiss:.12,nailBuff:.26,collarFix:.24,waltz:.3,draculaBow:.22};
const mixFor=(name:string)=>MIX_INTO[name]??.2;
</script>
<SpineProvider key="gbMonkey">
 <CountShadow/>
 <SpineTrack trackIndex={0} animationName={props.animationName} loop={props.loop??false} timeScale={props.previewTime===undefined?1:0} trackTime={props.previewTime} mixDuration={mixFor(props.animationName)}/>
 <CountFace animationName={props.animationName}/>
 <CountShoulderCaps/>
 <CountCape animationName={props.animationName} previewTime={props.previewTime}/>
 {#if props.previewTime===undefined}<CountBatBurst animationName={props.animationName}/>{/if}
 <CountRigBridge enabled={props.previewTime===undefined} onorigin={props.onorigin} onrelease={props.onrelease} onpoint={props.onpoint} ontakeoff={props.ontakeoff} onland={props.onland}/>
</SpineProvider>
