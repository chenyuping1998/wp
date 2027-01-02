<script lang="ts" module>
 export type BuyArt='bonus'|'outlaw'|'legend'|'scarab5'|'scarab10'|'sunboost';
</script>
<script lang="ts">
 import { base } from '$app/paths';
 import { liteUrl } from '../../game/liteTextures';
 const { kind }: {kind:BuyArt;accent?:string}=$props();
</script>
<img src={liteUrl(`${base}/assets/sprites/scarlet/buy/${kind}.webp`)} alt="" class="scene-art" />
<style>.scene-art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;}</style>
