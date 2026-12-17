<script lang="ts">
 import { onDestroy } from 'svelte';
 import { Mesh, MeshGeometry, Texture } from 'pixi.js';
 import { getContextApp, getContextParent } from 'pixi-svelte';
 import { curtainOffset } from '../game/introMotion';

 const props: { x: number; y: number; width: number; height: number; seconds: number; side: number } = $props();
 const app = getContextApp();
 const parent = getContextParent();
 const cols = 8, rows = 30;
 const geometry = (() => {
  const positions = new Float32Array((cols + 1) * (rows + 1) * 2);
  const uvs = new Float32Array(positions.length);
  const indices: number[] = [];
  for (let r = 0; r <= rows; r++) for (let c = 0; c <= cols; c++) {
   const i = (r * (cols + 1) + c) * 2;
   uvs[i] = c / cols; uvs[i + 1] = r / rows;
  }
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
   const a = r * (cols + 1) + c, b = a + cols + 1;
   indices.push(a, a + 1, b, a + 1, b + 1, b);
  }
  return new MeshGeometry({ positions, uvs, indices: new Uint32Array(indices) });
 })();
 const mesh = new Mesh({ geometry, texture: Texture.EMPTY });
 parent.addToParent(mesh);
 onDestroy(() => geometry.destroy());
 $effect(() => { mesh.texture = (app.stateApp.loadedAssets?.fangIntroCurtain as Texture | undefined) ?? Texture.EMPTY; });
 function update() {
  mesh.position.set(props.x, props.y);
  const vertices = geometry.positions;
  for (let r = 0; r <= rows; r++) for (let c = 0; c <= cols; c++) {
   const u = c / cols, v = r / rows, i = (r * (cols + 1) + c) * 2;
   const dx = curtainOffset(u, v, props.seconds, props.side) * props.width;
   vertices[i] = (props.side < 0 ? 1 - u : u) * props.width + dx;
   vertices[i + 1] = v * props.height;
  }
  geometry.getBuffer('aPosition').update();
 }
 $effect(() => { props.x; props.y; props.width; props.height; props.seconds; update(); });
</script>
