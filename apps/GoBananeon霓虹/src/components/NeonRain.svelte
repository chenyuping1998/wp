<script lang="ts">
 // Rain over the wet street, rendered in Blender (wp/tools/blender-fx/render_feature_fx.py rain): two depths on a
 // slant, near drops falling twice as fast; 24 frames that loop seamlessly, played at 20 fps over the whole plate.
 import { BaseSprite, getContextApp } from 'pixi-svelte';
 import { Rectangle, Texture } from 'pixi.js';

 const props: { x: number; y: number; width: number; height: number; timeMs: number } = $props();
 const app = getContextApp();
 const frames = $derived.by(() => {
  const sheet = app.stateApp.loadedAssets?.neonRain as Texture | undefined;
  if (!sheet) return [] as Texture[];
  return Array.from({ length: 24 }, (_, i) => new Texture({ source: sheet.source, frame: new Rectangle((i % 6) * 480, Math.floor(i / 6) * 270, 480, 270) }));
 });
</script>

{#if frames.length}
 <BaseSprite texture={frames[Math.floor(props.timeMs / 50) % 24]} x={props.x} y={props.y} width={props.width} height={props.height} tint={0xc4ccff} alpha={0.42} blendMode="add" />
{/if}
