<script lang="ts">
 // Moonlight and candlelight on the castle hall (the base backdrop, also behind the loading screen), rendered in
 // Blender (wp/tools/blender-fx/render_bglight.py fang_shafts / fang_candles):
 //  - shafts: the moon through the tall left window into a hazy hall, the tracery and candelabra casting real
 //    shafts; cloud drifting past the moon makes them breathe. 32 looping frames, cross-faded so the slow drift has
 //    no steps. The right window gets the same light mirrored, half a loop apart and dimmer (the moon is on the left).
 //  - candles: the stone round each candelabra relit by its three flames, 24 looping frames, tinted warm.
 // Free spins (the balcony): the painting relit by its own moon (a halo and moonlight on the stone facing it),
 // breathing slowly, and the two wall lanterns' light on their pillars. Hold and spin: the three candle sconces and
 // the crystal ball's violet glow. (fang_moonwash / fang_glow)
 // Everything is add-blended in the painting's 1672x941 space, scaled to the scene.
 import { onDestroy } from 'svelte';
 import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
 import { getContextApp, getContextParent } from 'pixi-svelte';

 const props: { mode?: 'base' | 'feature' | 'hold'; width: number; height: number; seconds: number; reduced?: boolean } = $props();
 const app = getContextApp(), parent = getContextParent();
 const root = new Container(); root.label = 'Fang moonlight and candlelight (Blender)'; root.eventMode = 'none';
 parent.addToParent(root);

 type Layer = { frames: Texture[]; a: Sprite; b: Sprite; fps: number; offset: number; strength: number; box: [number, number, number, number]; mirror: boolean; breathe?: number };
 const layers: Layer[] = [];
 const cut = (sheet: Texture, cols: number, w: number, h: number, n: number) =>
  Array.from({ length: n }, (_, i) => new Texture({ source: sheet.source, frame: new Rectangle((i % cols) * w, Math.floor(i / cols) * h, w, h) }));
 function layer(key: string, cols: number, fw: number, fh: number, n: number, opts: Omit<Layer, 'frames' | 'a' | 'b'> & { tint: number }) {
  const sheet = app.stateApp.loadedAssets?.[key] as Texture | undefined;
  if (!sheet) return;
  const frames = n === 1 ? [sheet] : cut(sheet, cols, fw, fh, n);
  const [a, b] = [0, 1].map(() => { const s = new Sprite(frames[0]); s.blendMode = 'add'; s.tint = opts.tint; root.addChild(s); return s; });
  layers.push({ frames, a, b, ...opts });
 }
 // boxes are [x, y, w, h] in painting px (the renders' crop borders). Built once the atlases are in (the loading
 // screen can mount before they are).
 let built = false;
 const WARM = 0xffa860;
 function build() {
  const mode = props.mode ?? 'base';
  if (mode === 'base') {
   // only the moon's side: the right window has no moon, so it casts no shafts (user, 2026-11-14), and softer
   layer('fangMoonShafts', 8, 258, 298, 32, { fps: 4, offset: 0, strength: 0.34, box: [0, 60, 760, 881], mirror: false, tint: 0xc9d2ff });
   layer('fangCandlesL', 6, 300, 290, 24, { fps: 12, offset: 0, strength: 0.45, box: [0, 430, 300, 290], mirror: false, tint: WARM });
   layer('fangCandlesR', 6, 300, 290, 24, { fps: 12, offset: 7, strength: 0.45, box: [1372, 430, 300, 290], mirror: false, tint: WARM });
  } else if (mode === 'feature') {
   // one still that breathes over ~12 s, never fully off
   layer('fangFeatureMoon', 1, 0, 0, 1, { fps: 0, offset: 0, strength: 0.2, box: [2, 0, 1670, 940], mirror: false, tint: 0x9dfff0, breathe: 0.52 });
   layer('fangFeatureLanternL', 6, 280, 280, 24, { fps: 12, offset: 0, strength: 0.5, box: [20, 300, 280, 280], mirror: false, tint: WARM });
   layer('fangFeatureLanternR', 6, 280, 280, 24, { fps: 12, offset: 9, strength: 0.5, box: [1372, 300, 280, 280], mirror: false, tint: WARM });
  } else {
   layer('fangHoldSconceL', 6, 290, 290, 24, { fps: 12, offset: 0, strength: 0.5, box: [0, 170, 290, 290], mirror: false, tint: WARM });
   layer('fangHoldSconceM', 6, 290, 290, 24, { fps: 12, offset: 5, strength: 0.5, box: [185, 40, 290, 290], mirror: false, tint: WARM });
   layer('fangHoldSconceR', 6, 272, 290, 24, { fps: 12, offset: 11, strength: 0.5, box: [1400, 170, 272, 290], mirror: false, tint: WARM });
   layer('fangHoldOrb', 6, 212, 230, 24, { fps: 6, offset: 0, strength: 0.65, box: [1460, 470, 212, 230], mirror: false, tint: 0xc890ff });
  }
  built = true;
 }

 $effect(() => {
  const firstKey = { base: 'fangMoonShafts', feature: 'fangFeatureMoon', hold: 'fangHoldSconceL' }[props.mode ?? 'base'];
  if (!built && app.stateApp.loadedAssets?.[firstKey]) build();
  const sx = props.width / 1672, sy = props.height / 941, t = props.reduced ? 0 : props.seconds;
  for (const l of layers) {
   const n = l.frames.length, f = t * l.fps + l.offset, i = Math.floor(f) % n, frac = props.reduced ? 0 : f - Math.floor(f);
   const [x, y, w, h] = l.box;
   for (const [s, k, alpha] of [[l.a, i, 1 - frac], [l.b, (i + 1) % n, frac]] as const) {
    s.texture = l.frames[k];
    s.setSize(w * sx, h * sy);
    if (l.mirror) { s.scale.x = -Math.abs(s.scale.x); s.position.set(props.width - x * sx, y * sy); }
    else s.position.set(x * sx, y * sy);
    s.alpha = l.strength * alpha * (l.breathe ? 0.78 + 0.22 * Math.sin(t * l.breathe) : 1);
   }
  }
 });
 onDestroy(() => {
  root.removeFromParent();
  for (const l of layers) if (l.frames.length > 1) for (const t of l.frames) t.destroy(false);
  root.destroy({ children: true });
 });
</script>
