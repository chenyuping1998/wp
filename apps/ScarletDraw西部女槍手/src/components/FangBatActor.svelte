<script lang="ts">
 import {Container} from 'pixi-svelte';import FangRigidPart from './FangRigidPart.svelte';import {batAct} from '../game/fangActing';
 const props:{width:number;height:number;time:number;energy?:number;blink?:boolean;alpha?:number;tint?:number}=$props();
 const act=$derived(batAct(props.time,props.energy??1));
</script>
<Container y={act.lift*props.height} alpha={props.alpha??1}>
 <FangRigidPart assetKey="fangBatWingL" width={props.width} height={props.height} pivotX={103} pivotY={146} pose={act.left} tint={props.tint}/>
 <FangRigidPart assetKey="fangBatWingR" width={props.width} height={props.height} pivotX={153} pivotY={146} pose={act.right} tint={props.tint}/>
 <FangRigidPart assetKey={props.blink?'fangBatBlink':'fangBatBody'} width={props.width} height={props.height} tint={props.tint}/>
</Container>
