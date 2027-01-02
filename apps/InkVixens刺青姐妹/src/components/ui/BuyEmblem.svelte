<script lang="ts" module>
 export type BuyArt='bonus'|'half'|'full'|'scarab5'|'scarab10'|'sunboost';
</script>
<script lang="ts">
 import { base } from '$app/paths';
 import { liteUrl } from '../../game/liteTextures';
 // placeholder art until this game's own feature cards are painted
 const FILE:Record<BuyArt,string>={bonus:'bonus',half:'bonus',full:'holdandspin',scarab5:'scarab5',scarab10:'scarab10',sunboost:'sunboost'};
 const { kind }: {kind:BuyArt;accent?:string}=$props();
</script>
<img src={liteUrl(`${base}/assets/sprites/fangUi/buy_art_${FILE[kind]}_v2.webp`)} alt="" class="scene-art" />
<style>.scene-art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;}</style>
