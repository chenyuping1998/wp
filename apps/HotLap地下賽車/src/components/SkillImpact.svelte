<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	const hit: { x: number; y: number; size: number; t: number; nitro: boolean; heavy: boolean } = $props();
	const color = $derived(hit.nitro ? 0x38bcff : 0xff6917);
	const core = $derived(hit.nitro ? 0xeaffff : 0xfff1ab);
	const unit = $derived(hit.size*(hit.heavy ? 1.13 : .98));
	const flash = $derived(Math.max(0, 1-hit.t/.35)**2);
	function fracture(g: PixiGraphics) {
		g.clear();
		const { t, nitro } = hit;
		const out = 1-(1-t)**3, fade = (1-t)**1.6;
		// Split the pressure rim at the two exhaust ports. The centre is
		// left open so the multiplier and WILD survive even a heavy hit.
		for (const side of [-1,1]) {
			const r = (.26+.45*out)*unit;
			for (let i=0; i<2; i++) {
				const a = side === 1 ? 0 : Math.PI;
				const sweep = (1-t)*(.98-i*.31);
				g.arc(0,0,r*(1+i*.1),a-sweep,a+sweep)
					.stroke({width: (i ? .013 : .046)*unit*fade, color: i ? core : color, alpha: fade});
			}
			for (let i=0; i<(hit.heavy ? 9 : 6); i++) {
				const v = t-(i%3)*.036;
				if (v <= 0) continue;
				const n = ((i*11+(side+1)*3)%17)/17, s = 1-(1-v)**2;
				const x = side*unit*(nitro ? .15+(.48+.57*n)*s : .22+(.09+.39*n)*s);
				const y = unit*(nitro ? (i%2 ? -1 : 1)*(.12+.45*(1-n))*s+.18*v*v
					: .34-(.75+.69*n)*s + .35*v*v);
				const dx = unit*side*(nitro ? .27 : .044)*(1-v), dy = unit*(nitro ? .12*(i%2 ? -1 : 1) : -.35)*(1-v);
				const w = (.009+.017*n)*unit*(1-v);
				g.moveTo(x,y).lineTo(x-dx-dy*.09,y-dy+dx*.09).lineTo(x-dx*.7,y-dy*.7)
					.closePath().fill({ color, alpha: fade });
				g.moveTo(x,y).lineTo(x-dx*.49,y-dy*.49)
					.stroke({width:w,color:i%3 ? core : color,alpha:1-v,cap:'round'});
			}
		}
	}
</script>

<Container x={hit.x} y={hit.y}>
	{#if flash > 0}
		<Sprite key="fxGlow" tint={color} anchor={.5} width={unit*1.9} height={unit*1.32}
			alpha={flash*.84} blendMode="add" />
		<Sprite key="hlLightTrail" tint={core} anchor={.5} width={unit*(hit.nitro ? 2.36 : 1.54)}
			height={unit*.21} rotation={hit.nitro ? -.08 : -.23} alpha={flash} blendMode="add" />
	{/if}
	<Container scale={{ x:1, y:hit.nitro ? .6 : 1.12 }}>
		<Graphics draw={fracture} blendMode="add" />
	</Container>
</Container>
