<script lang="ts">
 import {setContextApp,createContextParent} from 'pixi-svelte';
 import LoadingScreen from '../../src/components/LoadingScreen.svelte';
 const {app,assets,onloaded}:{app:any;assets:any;onloaded:()=>void}=$props();
 setContextApp({stateApp:{pixiApplication:app,loadedAssets:assets,loaded:true}} as any);
 createContextParent(app.stage);
</script>
<LoadingScreen {onloaded}/>
