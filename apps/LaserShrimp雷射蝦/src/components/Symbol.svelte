<script lang="ts">
	import { onDestroy, untrack } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import type { RawSymbol, SymbolState } from '../game/types';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE, SYMBOL_SCALE } from '../game/constants';
	import { cellKey, stateGame, symbolContact } from '../game/stateGame.svelte';
	import { clamp01, ease, materialOf, playMotion, reducedMotion, restPose, samplePose } from '../game/motion';
	import { accentSymbol, symbolActing } from '../game/symbolActing';
	import { drawFactorPlate, factorTextStyle, WILD_BADGE_Y } from '../game/factorBadge';
	import { animationTier } from '../game/animationTier';
	import { drawSymbolMaterial } from '../game/symbolMaterial';

	type Props = { rawSymbol: RawSymbol; state: SymbolState; reel: number; row: number; oncomplete: () => void };
	const props: Props = $props();
	const name = $derived(props.rawSymbol.name);
	const size = $derived(SYMBOL_SIZE * (SYMBOL_SCALE[name] ?? .9));
	const activeHit = $derived(stateGame.shotPose?.key === cellKey(props) ? stateGame.shotPose : null);
	const wildFactor = $derived.by(() => {
		if (name !== 'W' || props.state === 'spin' || props.row < 1 || props.row > BOARD_DIMENSIONS.y) return 0;
		const key = cellKey(props);
		if (stateGame.flightKey === key) return 0;
		return stateGame.cellFactors[key] ?? props.rawSymbol.multiplier ?? 0;
	});
	const colors = { H1: 0x90fff1, H2: 0x52d8ff, H3: 0xffe9a5, L1: 0xa8ff87, L2: 0xff97c5, E: 0xdcb5ff, S: 0xffce84, W: 0xffce79 };
	const cycles = { H1: 4240, H2: 3480, H3: 3970, L1: 3050, L2: 3610, E: 3210, S: 4470, W: 3940 };

	let pose = $state(restPose);
	let contactAge = $state(-1);
	let seatAge = $state(-1);
	let shimmer = $state(0);
	let winPhase = $state(0);
	let idleSince = $state(0);
	let token = 0;
	onDestroy(() => { token++; });

	$effect(() => {
		const state = props.state;
		const symbol = name;
		const mine = ++token;
		pose = restPose;
		contactAge = seatAge = -1;
		shimmer = winPhase = 0;
		if (state === 'static' || state === 'postWinStatic') idleSince = untrack(() => stateGame.idleTime);
		if (state === 'land' || state === 'win') {
			const reel = props.reel;
			const row = props.row;
			const clip = materialOf(symbol)[state === 'land' ? 'settle' : 'signal'];
			const tier = untrack(animationTier);
			const reduced = reducedMotion();
			const weighted = untrack(() => stateGame.weightedLanding);
			const rate = state === 'win' ? [.92, .72, .62][tier]
				: tier === 2 ? .41 : tier === 1 ? .56 : weighted ? .97 : .83;
			const delay = state === 'land' && !reduced ? Math.max(0, row - 1) * 11 * rate : 0;
			const acting = symbolActing[symbol];
			const gain = (state === 'land' ? acting.land + (weighted ? .19 : 0) : acting.win) - (tier ? .05 : 0);
			const contactAt = clip.contact ?? 100;
			const artSize = size;
			let contact = false;
			let seat = false;
			const duration = reduced ? 1 : clip.duration * rate + delay;
			void playMotion(duration, (elapsed) => {
				const age = reduced ? clip.duration : Math.max(0, elapsed - delay) / rate;
				const after = age - contactAt;
				if (!reduced) {
					const next = samplePose(clip, age, artSize, gain);
					if (state === 'land' && age < contactAt) {
						// The shared reel has already arrived. Start the local compression from
						// its actual position and let the authored clip supply the rebound.
						const entry = 1 - clamp01(age / contactAt);
						next.y += -clip.frames[0][1] * artSize * .01 * gain * entry ** 2;
						next.sx += (1 - clip.frames[0][2]) * gain * entry ** 2;
						next.sy += (1 - clip.frames[0][3]) * gain * entry ** 2;
					}
					accentSymbol(symbol, next, age / clip.duration, state === 'land' ? .60 : 1, reel % 2 ? -1 : 1);
					pose = next;
					contactAge = after;
					seatAge = clip.seat ? age - clip.seat : -1;
					winPhase = state === 'win' ? clamp01(age / clip.duration) : 0;
					shimmer = Math.sin(Math.PI * winPhase);
				}
				if (state === 'land' && after >= 0 && !contact) {
					contact = true;
					symbolContact(symbol, reel, row, false);
				}
				if (state === 'land' && !reduced && clip.seat && age >= clip.seat && !seat) {
					seat = true;
					symbolContact(symbol, reel, row, true);
				}
			}, () => mine === token).then(() => {
				if (mine === token) props.oncomplete();
			});
		}
	});
	const material = $derived.by(() => {
		if (activeHit) return { phase: activeHit.wake ?? .62, strength: Math.min(.9, activeHit.glow + .2) };
		if (winPhase > 0 && winPhase < 1) return { phase: winPhase, strength: .85 };
		if (contactAge > 0 && contactAge < 265) return { phase: contactAge / 265, strength: .63 };
		if (!stateGame.idleTime || (props.state !== 'static' && props.state !== 'postWinStatic')) return null;
		const p = (stateGame.idleTime + props.reel * 521 + props.row * 701) % cycles[name];
		return p < 560 ? { phase: p / 560, strength: .26 } : null;
	});

	const idlePose = () => {
		const p = (stateGame.idleTime / cycles[name] + props.reel * .173 + props.row * .297) % 1;
		const wave = Math.sin(p * 2 * Math.PI);
		const peak = (mid: number, radius: number) => ease(1 - Math.abs(p - mid) / radius);
		switch (name) {
			case 'H1': {
				const pounce = peak(.73, .16);
				const catchup = peak(.91, .088);
				return { ...restPose, x: 3.5 * pounce, y: -13 * pounce - 4.5 * catchup, sy: 1 + pounce * .093, rotation: -.098 * pounce + .062 * catchup };
			}
			case 'H2':
				return { ...restPose, x: 4.4 * wave, y: -3.6 * Math.abs(wave), rotation: .185 * wave + .039 * Math.sin(p * 4 * Math.PI) };
			case 'H3': {
				const press = peak(.46, .15);
				const pop = peak(.65, .16);
				return { ...restPose, y: 6.1 * press - 10.4 * pop, sx: 1 + .108 * press, sy: 1 - .138 * press + .086 * pop };
			}
			case 'L1':
				return { ...restPose, x: 3.3 * Math.cos(p * 2 * Math.PI), y: -4.6 - 7.3 * wave, rotation: -.103 * wave };
			case 'L2':
				return { ...restPose, x: 3.2 * wave, sy: 1 + .058 * wave, rotation: .159 * wave + .042 * Math.sin(p * 6 * Math.PI) };
			case 'E': {
				const signal = peak(.35, .15) + .62 * peak(.59, .13);
				return { ...restPose, y: -6.2 * signal, sx: 1 + .110 * signal, sy: 1 + .114 * signal };
			}
			case 'S': {
				const nod = peak(.67, .14) - .67 * peak(.84, .13);
				return { ...restPose, y: -8.6 * Math.max(0, nod), rotation: .183 * nod };
			}
			case 'W':
				return { ...restPose, y: -4.3 * peak(.53, .25), sx: 1 + .073 * peak(.51, .32), sy: 1 + .084 * peak(.51, .32) };
		}
	};
	const transform = $derived.by(() => {
		if (activeHit) return activeHit.pose;
		if ((props.state !== 'static' && props.state !== 'postWinStatic') || !stateGame.idleTime) return pose;
		const next = idlePose();
		const blend = ease((stateGame.idleTime - idleSince) / 355);
		return {
			x: next.x * blend, y: next.y * blend,
			sx: 1 + (next.sx - 1) * blend, sy: 1 + (next.sy - 1) * blend,
			rotation: next.rotation * blend,
		};
	});
	const drawWake = (g: PixiGraphics) => {
		const color = colors[name];
		const glow = Math.max(shimmer * .61, activeHit?.glow ?? 0);
		if (glow > 0) {
			for (let i = 4; i > 0; i--) g.ellipse(transform.x, transform.y, size * (.27 + i * .042), size * (.24 + i * .049))
				.fill({ color, alpha: glow * .09 });
		}
		const progress = activeHit?.wake ?? (shimmer ? clamp01(shimmer * .6) : 0);
		if (progress > 0 && progress < 1) {
			const strength = Math.sin(Math.PI * progress) * (activeHit ? .95 : .57);
			for (let i = 0; i < 8; i++) {
				const angle = i * Math.PI / 4 + (name === 'H2' || name === 'E' ? progress * 2.3 : .45);
				const radius = size * (.24 + .43 * progress + (i % 3) * .028);
				const x = transform.x + Math.cos(angle) * radius;
				const y = transform.y + Math.sin(angle) * radius * .73 - progress * (name === 'L1' ? 24 : 8);
				const r = (4 + i % 3) * (1 - progress * .45);
				if (name === 'H1' || name === 'W') {
					g.poly([x - r, y + r, x, y - r * 1.55, x + r, y + r * .5]).fill({ color, alpha: strength });
				} else if (name === 'H2' || name === 'E') {
					g.moveTo(x - r, y + r).lineTo(x, y-r).lineTo(x + r * 1.8, y-r * .6)
						.stroke({ color, width: 2.3, alpha: strength });
				} else if (name === 'L2') {
					g.moveTo(x - r,y+r).quadraticCurveTo(x+r*1.7,y+r,x,y-r).stroke({ color, width: 2.5, alpha: strength });
				} else {
					g.ellipse(x,y,r*.8,r*1.05).stroke({ color, width: 1.9, alpha: strength });
					g.circle(x-r*.24,y-r*.28,r*.18).fill({ color: 0xffffff, alpha: strength });
				}
			}
		}
		for (const age of [contactAge, seatAge]) {
			if (age < 0 || age >= 185) continue;
			const p = age / 185;
			const spread = ease(p);
			const alpha = (1 - p) ** 1.4;
			g.ellipse(0, size * .38, size * (.13 + spread * .43), size * (.105 - p * .049))
				.stroke({ color, width: 3, alpha: alpha * .86 });
			for (let i = 0; i < 5; i++) {
				const direction = i % 2 ? -1 : 1;
				const x = direction * size * (.17 + spread * (.14 + i * .048));
				const y = size * (.36 - Math.sin(p * Math.PI) * (.040 + .014 * i));
				g.ellipse(x, y, 2 + i * .26, 1.15 + .36 * p).fill({ color, alpha: alpha * .86 });
			}
		}
	};
</script>

<Graphics blendMode="add" draw={drawWake} />
<Sprite
	key={(props.state === 'spin' ? 'trail' : 'sym') + name}
	anchor={{ x: .5, y: .64 }}
	x={transform.x}
	y={transform.y + size * .14}
	width={size * transform.sx}
	height={size * transform.sy}
	rotation={transform.rotation}
/>
{#if material}
	<Container label="Symbol material" x={transform.x} y={transform.y + size * .14}
		rotation={transform.rotation} scale={{ x: transform.sx, y: transform.sy }}>
		<Graphics blendMode="add" draw={(g) => material && drawSymbolMaterial(g, name, size, material.phase, material.strength)} />
	</Container>
{/if}
{#if wildFactor >= 4}
	<Container label="Wild inlay" x={transform.x} y={transform.y + size * .14}
		rotation={transform.rotation} scale={{ x: transform.sx, y: transform.sy }}>
		<Container y={WILD_BADGE_Y}>
			<Graphics draw={(g) => drawFactorPlate(g, wildFactor)} />
			<Text anchor={.5} text={'×' + wildFactor} style={factorTextStyle(wildFactor)} />
		</Container>
	</Container>
{/if}

