<script lang="ts">
 import { Container, Sprite, Graphics, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
 import config from '../game/config';
 import { BAT_STRIP, introPoseAt, mod } from '../game/introMotion';

 const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
 const pose = $derived(introPoseAt(props.elapsed, props.reducedMotion));
 const u = $derived(Math.min(props.width / 1.18, props.height));
 const moonPalette = [0x9bcbd7, 0xac7bd3, 0xe67391, 0xffd34e];
 const phaseNames = ['NEW MOON', 'HALF MOON', 'WAXING MOON', 'FULL MOON'];
 const segments = $derived(config.rouletteSegments[pose.moonDiscLevel as 1 | 2 | 3 | 4]);
 const stone = 0x20152f, silver = 0xc9d0e4, teal = 0x7fe0d8;
 const labelStyle = { fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, stroke: { color: 0x150e21, width: 2 } };
 const bat = $derived.by(() => {
  const r = u * 0.53, inner = r * 0.67, cy = u * 0.13;
  const center = Math.round(pose.batPosition);
  const step = Math.PI / 7;
  const tiles = Array.from({ length: 9 }, (_, i) => center + i - 4).flatMap((index) => {
   const angle = Math.PI / 2 - (index - pose.batPosition) * step;
   const a0 = Math.max(0, angle - step * 0.48), a1 = Math.min(Math.PI, angle + step * 0.48);
   if (a1 <= a0) return [];
   const points: number[] = [];
   for (let k = 0; k <= 16; k++) {
    const a = a0 + (a1 - a0) * k / 16;
    points.push(Math.cos(a) * r, cy - Math.sin(a) * r);
   }
   for (let k = 16; k >= 0; k--) {
    const a = a0 + (a1 - a0) * k / 16;
    points.push(Math.cos(a) * inner, cy - Math.sin(a) * inner);
   }
   const middle = (r + inner) / 2;
   return [{ index, value: BAT_STRIP[mod(index, BAT_STRIP.length)], points, angle,
    x: Math.cos(angle) * middle, y: cy - Math.sin(angle) * middle,
    visibleLabel: angle > 0.04 && angle < Math.PI - 0.04 }];
  });
  return { r, inner, cy, tiles };
 });
 function drawBat(g: PixiGraphics) {
  g.clear();
  g.arc(0, bat.cy, bat.r * 1.03, Math.PI, Math.PI * 2);
  g.stroke({ color: silver, width: u * 0.055 });
  g.arc(0, bat.cy, bat.inner * 0.97, Math.PI, Math.PI * 2);
  g.stroke({ color: 0x79718b, width: u * 0.027 });
  for (const t of bat.tiles) {
   const selected = Math.abs(t.index - pose.batPosition) < 0.5;
   g.poly(t.points).fill({ color: selected && pose.batHit > 0 ? teal : t.value === 32 ? 0x743c8d : t.value >= 12 ? 0x8b2948 : 0x3e345d });
   g.poly(t.points).stroke({ color: 0x140e22, width: u * 0.008 });
  }
  g.circle(0, bat.cy, u * 0.24).fill({ color: stone });
  g.circle(0, bat.cy, u * 0.24).stroke({ color: silver, width: u * 0.026 });
  g.circle(0, bat.cy, u * 0.205).stroke({ color: teal, width: u * 0.006, alpha: 0.65 });
  g.poly([0, bat.cy - bat.r * 0.82, -u * 0.052, bat.cy - bat.r * 1.16, u * 0.052, bat.cy - bat.r * 1.16]);
  g.fill({ color: 0xb3203a }).stroke({ color: silver, width: u * 0.009 });
 }
 function drawMoon(g: PixiGraphics) {
  g.clear();
  const r = u * 0.43, step = Math.PI * 2 / 12;
  const accent = moonPalette[pose.moonDiscLevel - 1];
  for (let i = 0; i < 12; i++) {
   const a = -Math.PI / 2 + (i - 0.5) * step;
   g.moveTo(0, 0).arc(0, 0, r, a, a + step).closePath();
   g.fill({ color: i === 0 && pose.moonDiscLevel < 4 ? accent : i % 2 ? 0x392344 : 0x241932 });
   g.moveTo(0, 0).lineTo(Math.cos(a) * r, Math.sin(a) * r);
   g.stroke({ color: accent, alpha: 0.65, width: u * 0.005 });
  }
  g.circle(0, 0, r * 1.075).stroke({ color: silver, width: u * 0.023 });
  g.circle(0, 0, r * 1.02).stroke({ color: accent, width: u * 0.008 });
  for (let i = 0; i < 12; i++) {
   const a = i * step, da = 0.105;
   g.moveTo(Math.sin(a - da) * r * 1.04, -Math.cos(a - da) * r * 1.04);
   g.lineTo(Math.sin(a) * r * 1.17, -Math.cos(a) * r * 1.17);
   g.lineTo(Math.sin(a + da) * r * 1.04, -Math.cos(a + da) * r * 1.04);
   g.stroke({ color: accent, width: u * 0.01, alpha: 0.9 });
  }
 }
 function drawNeedle(g: PixiGraphics) {
  g.clear();
  g.poly([0, -u * 0.38, -u * 0.065, -u * 0.20, -u * 0.018, -u * 0.23,
   -u * 0.025, u * 0.09, u * 0.025, u * 0.09, u * 0.018, -u * 0.23, u * 0.065, -u * 0.20]);
  g.fill({ color: 0xb3203a }).stroke({ color: silver, width: u * 0.009 });
  g.circle(0, 0, u * 0.07).fill({ color: 0x5a2a82 }).stroke({ color: silver, width: u * 0.014 });
 }
</script>

{#snippet wings(size: number, root: number, y: number, flap: number)}
 <Container x={-root} {y} rotation={flap}>
  <Sprite key="fangIntroWing" anchor={{ x: 0.9, y: 0.58 }} width={size} height={size} />
 </Container>
 <Container x={root} {y} scale={{ x: -1, y: 1 }} rotation={-flap}>
  <Sprite key="fangIntroWing" anchor={{ x: 0.9, y: 0.58 }} width={size} height={size} />
 </Container>
{/snippet}

<Container x={props.width / 2} y={props.height / 2}>
 {#if props.index === 0}
  <Container y={pose.scatterLift * u}>
   {@render wings(u * 0.63, u * 0.17, -u * 0.03, pose.flap)}
   <Sprite key="fangIntroMoon" anchor={0.5} width={u * 0.78} height={u * 0.78} rotation={pose.flap * 0.035} />
  </Container>
 {:else if props.index === 1}
  {@render wings(u * 0.64, u * 0.18, u * 0.12, pose.batFlap)}
  <Graphics draw={drawBat} />
  {#each bat.tiles as tile (tile.index)}
   {#if tile.visibleLabel}
    <Text text={`${tile.value}X`} anchor={0.5} x={tile.x} y={tile.y} rotation={Math.PI / 2 - tile.angle}
     style={{ ...labelStyle, fontSize: u * 0.067, fill: 0xf0e9f5 }} />
   {/if}
  {/each}
  <Text text={`${pose.batShown}X`} anchor={0.5} y={bat.cy} scale={1 + pose.batHit * 0.12}
   style={{ ...labelStyle, fontSize: u * 0.16, fill: teal }} />
  <Text text={pose.newFeature ? 'NEW FEATURE' : pose.batSpinning ? 'SPINNING' : 'MULTIPLIER STAYS'} anchor={0.5} y={u * 0.45}
   style={{ fontFamily: BODY_FONT, fontSize: u * 0.05, fontWeight: '700', letterSpacing: 1, fill: silver }} />
 {:else}
  <Graphics draw={drawMoon} />
  {#each segments as value, i (i)}
   {@const a = i * Math.PI * 2 / 12}
   <Text text={value === 'UP' ? 'UP' : `${value}`} anchor={0.5} x={Math.sin(a) * u * 0.33} y={-Math.cos(a) * u * 0.33}
    style={{ ...labelStyle, fontSize: u * (value === 'UP' ? 0.055 : 0.042), fill: i === 0 && value === 'UP' ? 0x231a3a : 0xf2e8f4, stroke: { color: 0x150e21, width: value === 'UP' ? 0 : 1 } }} />
  {/each}
  <Container rotation={pose.moonRotation}><Graphics draw={drawNeedle} /></Container>
  <Text text={phaseNames[pose.moonLevel - 1]} anchor={0.5} y={u * 0.58}
   style={{ fontFamily: BODY_FONT, fontSize: u * 0.052, fontWeight: '700', letterSpacing: 1, fill: moonPalette[pose.moonLevel - 1] }} />
  {#if pose.moonBanner > 0}
   <Container alpha={Math.min(1, pose.moonBanner * 2)} y={u * 0.03}>
    <Graphics draw={(g) => { g.clear(); g.roundRect(-u * 0.44, -u * 0.085, u * 0.88, u * 0.17, 5).fill({ color: 0x5a2a82 }).stroke({ color: 0xffd34e, width: 2 }); }} />
    <Text text="LEVEL UP" anchor={0.5} style={{ ...labelStyle, fontSize: u * 0.09, fill: 0xffd34e }} />
   </Container>
  {/if}
 {/if}
</Container>
