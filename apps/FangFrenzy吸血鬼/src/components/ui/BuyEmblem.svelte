<script lang="ts">
 import { base } from '$app/paths';
 import { liteUrl } from '../../game/liteTextures';
 const { kind, accent }: {kind:'coins'|'arch'|'scarab'|'sure'|'sun';accent:string}=$props();
 const names={coins:'holdandspin',arch:'bonus',scarab:'scarab5',sure:'scarab10',sun:'sunboost'};
</script>
<img src={liteUrl(`${base}/assets/sprites/fangUi/buy_art_${names[kind]}_v2.webp`)} alt="" class="scene-art" />
<style>.scene-art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;}</style>
