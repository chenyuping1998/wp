<script lang="ts">
	import { accents } from '../game/skillTiming';
	import { finish } from '../game/reelFinish';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { name: string; phase: number; size: number; landing: boolean } = $props();
	// what each symbol throws off in its win act: rubber smoke, turbo heat, visor glints, brake sparks
	const palette: Record<string, number> = {
		H1: 0xd8d0c8, H2: 0xff8a3c, H3: 0xffe0b0, H4: 0xffb23c, S: 0xff4a36,
	};
	const tint = $derived(props.name === 'W' ? (stateGame.hostess === 'jade' ? 0x7fd4f5 : 0xff7a1a) : palette[props.name] ?? finish(props.name));
	const smoky = $derived(props.name === 'H1' || props.name === 'H2');
	// Use the same 1.7-second rig clock in both speeds. Brake dust starts as the
	// disc bites, and the visor glints just as it shuts, never while it is raised.
	const impact = $derived(props.name === 'H1' ? .79 : accents[props.name]?.[0] ?? .34);
	const elapsed = $derived(props.phase * 1.7 - impact);
	// Follow the individual parts. The wheel locks later than the turbine,
	// and the headlight catches the lens just before the car lunges.
	const gleam = $derived.by(() => {
		const sec = props.phase * 1.7;
		if (props.name === 'H1') return { x: -.265, y: .012, t: (sec-.87)/.31, tint: 0xffe8ae };
		const wheel = props.name === 'H4';
		if (!wheel && props.name !== 'H2') return;
		const t = (sec-(wheel ? .78 : .41))/(wheel ? .35 : .47);
		const a = -2.85 + 3.72*t;
		return { x: (wheel ? -.05 : .18) + Math.cos(a)*(wheel ? .31 : .19),
			y: (wheel ? 0 : .035) + Math.sin(a)*(wheel ? .34 : .20), t, tint: wheel ? 0xffd493 : 0xc8efff };
	});
	const particles = $derived.by(() => {
		const low = props.name.startsWith('L'), count = low ? 5 : smoky ? 3 : 14;
		return Array.from({ length: count }, (_, i) => {
			const seed = Math.sin(i * 57.3) * .5 + .5;
			const t = (elapsed - (i % 4) * (smoky ? .09 : .034)) / (smoky ? .61 : .48);
			if (t <= 0 || t >= 1) return null;
			const out = 1 - (1 - t) ** 2, side = i % 2 ? 1 : -1;
			if (smoky) {
				// H1: from the rear tyres along the ground; H2: out of the exhaust, upwards
				const up = props.name === 'H2';
				return { i, t, side, x: (up ? .22 + seed * .1 : .25 + .25 * out) * props.size, y: (up ? -.28 - .2 * out : .28 - .12 * out) * props.size,
					w: props.size * (up ? .42 + .14 * out : .5 + .2 * out), a: .55 * Math.min(1, (1 - t) * 3), dx: 0, dy: 0 };
			}
			// grinding sparks: a flat fan from the lower edge, falling
			const v = .25 + .36 * seed, x = side * v * out, y = .22 - (.5 * seed + .1) * t + .62 * t * t;
			return { i, t, side, x: x * props.size, y: y * props.size, w: 0, a: 1 - t, dx: side * v * .1 * props.size, dy: (.75 * t - .3 * seed) * .1 * props.size };
		}).filter((p) => p !== null);
	});
	// A headlamp pair pulses with the two existing light bones. The turbine
	// keeps turning through blow-off. The brake disc stops under its caliper.
	function optics(g: PixiGraphics) {
		g.clear();
		const s = props.size, sec = props.phase*1.7;
		const pulse = (centre:number, span:number) => Math.max(0, 1-Math.abs(sec-centre)/span);
		if (props.name === 'H1') {
			const a = pulse(.42,.12)+pulse(.71,.15);
			for (const x of [-.35,.065]) {
				const y = x < 0 ? .058 : .016;
				g.moveTo(s*x,s*y).lineTo(s*(x-.34),s*(y+.18)).lineTo(s*(x-.38),s*(y+.05))
					.closePath().fill({color:0xffcf72,alpha:a*.28});
				g.moveTo(s*(x-.116),s*(y+.021)).lineTo(s*(x+.085),s*(y-.015))
					.stroke({width:s*.023,color:0xfff2c9,alpha:a,cap:'round'});
			}
		} else if (props.name === 'H2' || props.name === 'H4') {
			const brake = props.name === 'H4', a = brake ? pulse(1,.37) : pulse(.85,.56);
			const u = Math.max(0, Math.min(1,(sec-.05)/1.6));
			const phase = brake ? Math.min(1,sec)*9 : 14*Math.PI*u*u*(3-2*u);
			const r = brake ? .267 : .176;
			for (let j=0; j<3; j++) {
				const start = phase+2*Math.PI*j/3;
				for (let i=0; i<=9; i++) {
					const q=start+i*.089;
					const x=s*((brake ? -.079 : .15)+.84*r*Math.cos(q));
					const y=s*((brake ? .01 : .03)+r*Math.sin(q));
					if (!i) g.moveTo(x,y); else g.lineTo(x,y);
				}
				g.stroke({width:s*(j===0?.019:.012),color:brake?0xff8835:0xa4eaff,alpha:.82*a,cap:'round'});
			}
		} else if (props.name === 'W') {
			const a = pulse(.61,.57);
			for (let i=0; i<13; i++) {
				const q = Math.PI*(1.14+i*.06), x=s*Math.cos(q), y=s*Math.sin(q);
				g.moveTo(x*.405,y*.405).lineTo(x*.455,y*.455)
					.stroke({color:i>9?0xff5940:tint,width:s*.022,alpha:i<sec*23?a:0});
			}
		}
	}
	function drawSparks(g: PixiGraphics) {
		g.clear();
		if (smoky) return;
		for (const p of particles) g.moveTo(p.x - p.dx, p.y - p.dy).lineTo(p.x, p.y).stroke({ color: tint, width: props.size * .014, alpha: p.a, cap: 'round' });
	}
</script>

{#if ['H1','H2','H4','W'].includes(props.name)}
	<Graphics draw={optics} blendMode="add" alpha={props.landing ? .76 : 1} />
{/if}
{#if gleam && gleam.t>0 && gleam.t<1}
	<Container x={props.size*gleam.x} y={props.size*gleam.y} rotation={-.21}
		alpha={Math.sin(Math.PI*gleam.t)**2*(props.landing ? .68 : 1)}>
		<Sprite key="fxGlow" anchor={.5} width={props.size*.43} height={props.size*.31} tint={gleam.tint} blendMode="add" />
		<Sprite key="hlLightTrail" anchor={.5} width={props.size*.56} height={props.size*.085} blendMode="add" />
		<Sprite key="hlLightTrail" anchor={.5} width={props.size*.23} height={props.size*.043} rotation={Math.PI/2} blendMode="add" />
	</Container>
{/if}

{#if props.name === 'H3'}
	{#if elapsed >= 0 && elapsed < .42}
		{@const u = elapsed / .42}
		{@const x = (u - .5) * .52 * props.size}
		<Graphics draw={g => {
			g.clear();
			const r = Math.sin(Math.PI*u) * props.size * .115;
			const y = -.055 * props.size - .19 * x;
			for (const d of [0,.056]) {
				const offset = x+(d-.07)*props.size;
				const w = props.size*(d ? .013 : .044);
				g.moveTo(offset-r*.45,y+r*.93).lineTo(offset+r*.23,y-r*.68)
					.lineTo(offset+r*.23+w,y-r*.68).lineTo(offset-r*.45+w,y+r*.93)
					.closePath().fill({ color:d ? 0xb8efff : 0xffedb3, alpha:.63*Math.sin(Math.PI*u) });
			}
			g.moveTo(x-r,y+.25*r).lineTo(x+r,y-.25*r).moveTo(x-.16*r,y-.6*r).lineTo(x+.16*r,y+.6*r)
				.stroke({ color: 0xffedc6, width: props.size * .022, alpha: Math.sin(Math.PI*u), cap: 'round' });
		}} />
	{/if}
{:else if smoky && !props.landing}
	{#each particles as p (p.i)}
		<Cel key2="hlSmoke" frame={Math.floor(p.t * 16)} x={p.x} y={p.y} width={p.w} flip={p.side < 0} tint={0xe6ddd4} alpha={p.a} />
	{/each}
{:else if !props.landing}
	<Graphics draw={drawSparks} />
{/if}
