<script lang="ts">
 import { Container, Sprite, Matrix, Mesh, MeshGeometry, type Texture } from 'pixi.js';
 import { getContextApp, getContextParent } from 'pixi-svelte';
 import { onDestroy } from 'svelte';
 import { createSumoMotionScene, type SumoCast } from '../game/sumoMotionScene';
 type Props = { x?: number; y?: number; height: number; cast?: SumoCast; animation?: string; loop?: boolean; mirror?: boolean; animationTime?: number; duration?: number; restart?: number; visible?: boolean; oncomplete?: () => void; rest?: number; restMix?: number; restFreeze?: boolean };
 const props: Props = $props();
 const app = getContextApp(), parent = getContextParent();
 const root = new Container(); root.label = 'SumoFigure spine-motion4.3'; root.eventMode = 'none'; parent.addToParent(root);
 let scene = $state.raw<ReturnType<typeof createSumoMotionScene> | null>(null);
 let parts: { source: ReturnType<typeof createSumoMotionScene>['parts'][number]; display: Sprite | Mesh; geometry?: MeshGeometry }[] = [];
 let finished = false;
 const matrix = new Matrix();
 $effect(() => {
  const cast = props.cast ?? 'mg', loaded = app.stateApp.loadedAssets;
  if (!loaded) return;
  for (const part of parts) { part.display.destroy(); part.geometry?.destroy(); } parts = [];
  const next = createSumoMotionScene(cast);
  for (const source of next.parts) {
   const texture = loaded[`sumo_${cast}_${source.name}` as keyof typeof loaded] as Texture | undefined;
   if (!texture) continue;
   if (source.mesh) {
    const geometry = new MeshGeometry({ positions: source.vertices, uvs: new Float32Array(source.uvs), indices: new Uint32Array(source.indices) });
    const display = new Mesh({ geometry, texture }); display.label = `sumo ${source.name} weighted shoulder`;
    root.addChild(display); parts.push({ source, display, geometry });
   } else {
    const display = new Sprite(texture); display.label = `sumo ${source.name}`; display.visible = source.visible;
    root.addChild(display); parts.push({ source, display });
   }
  }
  scene = next;
 });
 $effect(() => { props.restart; scene?.play(props.animation ?? 'idle', props.loop ?? true, props.duration); finished = false; });
 // the drawn moves' hand-over (Mascot / CastFrames): back to the idle's first frame
 $effect(() => { if (props.rest) scene?.toRest(props.restMix ?? 0, props.restFreeze ?? false); });
 $effect(() => { root.visible = props.visible ?? true; });
 $effect(() => { root.position.set(props.x ?? 0, props.y ?? 0); root.scale.set((props.mirror ? -1 : 1) * props.height / 1400, props.height / 1400); });
 const tick = (ticker: { deltaMS: number }) => {
  if (!scene) return;
  if (props.animationTime === undefined) scene.update(ticker.deltaMS / 1000);
  else scene.seek(props.animation ?? 'idle', props.animationTime, props.loop ?? true);
  for (const { source, display, geometry } of parts) {
   display.visible = source.visible;
   if (geometry) geometry.getBuffer('aPosition').update();
   else { const v = source.matrix; matrix.set(v[0], v[1], v[2], v[3], v[4], v[5]); display.setFromMatrix(matrix); }
  }
  if (scene.finished && !finished) { finished = true; props.oncomplete?.(); }
  // the clip on show, for the motion probes (design/qa/review_1124b): a label only, set when it changes
  const label = `SumoFigure spine-motion4.3 ${scene.animation}`; if (root.label !== label) root.label = label;
 };
 $effect(() => { const ticker = app.stateApp.pixiApplication?.ticker; ticker?.add(tick); return () => ticker?.remove(tick); });
 onDestroy(() => { root.destroy({ children: true }); for (const part of parts) part.geometry?.destroy(); });
</script>
