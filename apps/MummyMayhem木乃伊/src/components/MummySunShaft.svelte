<script lang="ts">
 // The sun through the gap between the pillars in the free-spins hall, rendered in Blender as a volumetric shaft
 // (wp/tools/blender-fx/render_bglight.py mummy_sun): passing cloud and drifting dust make it breathe. 32 looping
 // frames over the left of the painting (x 0-1100 of 1920, full height), cross-faded at 4 fps, add-blended warm.
 import { onMount } from 'svelte';
 import { BaseSprite, Container, getContextApp } from 'pixi-svelte';
 import { Rectangle, Texture } from 'pixi.js';

 const props: { x: number; y: number; width: number; height: number; active: boolean } = $props();
 const app = getContextApp();
 const frames = $derived.by(() => {
  const sheet = app.stateApp.loadedAssets?.mummySunShaft as Texture | undefined;
  if (!sheet) return [] as Texture[];
  return Array.from({ length: 32 }, (_, i) => new Texture({ source: sheet.source, frame: new Rectangle((i % 8) * 330, Math.floor(i / 8) * 324, 330, 324) }));
 });
 let seconds = $state(0), reduced = $state(false);
 onMount(() => {
  reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const start = performance.now();
  const id = setInterval(() => { if (props.active && !reduced && !document.hidden) seconds = (performance.now() - start) / 1000; }, 40);
  return () => clearInterval(id);
 });
 const f = $derived(seconds * 4);
 const i = $derived(Math.floor(f) % 32);
 const frac = $derived(reduced ? 0 : f - Math.floor(f));
 const sx = $derived(props.width / 1920), sy = $derived(props.height / 1080);
</script>

{#if frames.length}
 <Container x={props.x} y={props.y}>
  <BaseSprite texture={frames[i]} width={1100 * sx} height={1080 * sy} tint={0xffe0a8} alpha={0.42 * (1 - frac)} blendMode="add" />
  <BaseSprite texture={frames[(i + 1) % 32]} width={1100 * sx} height={1080 * sy} tint={0xffe0a8} alpha={0.42 * frac} blendMode="add" />
 </Container>
{/if}
