<script lang="ts" module>
	export type EmitterEventCast =
		| { type: 'castPlay'; name: 'idle' | 'nod' | 'cheer' | 'crouch' | 'sigh' | 'lookout'; hold?: boolean };
</script>

<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onMount } from 'svelte';
	import ShrimpHead from './ShrimpHead.svelte';
	import { getContext } from '../game/context';
	import { BREATH_MS, CAPTAIN, CHEST_PIVOT, PISTOL, rig, shrimpLayout, shrimpStage, armTransform, bodyOffset, breathLift, chestTransform } from '../game/shrimpRig.svelte';
	import { clamp01, ease, lerp, reducedMotion } from '../game/motion';

	const { eventEmitter, stateGame } = getContext();
	const shape = {
		hips: [0,62,24,62,34,69,45,68,68,65,100,69,100,70.5,69,71,54,75,44,72,34,72,30,83,0,85],
		legA: [31,68,49,68,49,76,46,85,25,89,24,82,30,74],
		legB: [50,67,69,67,71,82,67,88,53,88,49,77],
		footA: [0,82,49,82,49,100,0,100],
		footB: [49,82,100,82,100,100,49,100],
		belt: [33.7,52.5,64,52.5,65,58,67,61,66,65,70,70.8,54,72,43,70,29,71,30,69,34,67,37.5,62,37,57],
		chest: [31,41,37,35,49,35,58,36,64.5,43,66.5,48,63.5,54.6,51,54.8,43,53.5,34,54,33,51,27.8,48,27.8,44],
		pack: [15,33,34,33,39,37,39,39,34.4,42,28,45,25.6,48,22,49,18,48,15,44],
		head: [0,-6,100,-6,100,35,66,35,58,38.5,45,37.5,37,35,0,35],
	};
	const mask = (g: PixiGraphics, points: number[]) => {
		g.poly(points.map((value, index) => value * (index % 2 ? CAPTAIN.height : CAPTAIN.width) / 100)).fill(0xffffff);
	};
	const stage = $derived(shrimpStage());
	const ground = $derived(shrimpLayout());
	const body = $derived(bodyOffset());
	const breath = $derived(breathLift(rig.breathe));
	const chest = $derived(chestTransform());
	const headBreath = $derived(breathLift(rig.breathe - .065));
	const legA = $derived(breathLift(rig.breathe - .04));
	const legB = $derived(breathLift(rig.breathe - .29));
	const catchA = $derived(Math.sin(Math.PI * clamp01(rig.landing / .48)));
	const catchB = $derived(Math.sin(Math.PI * clamp01((rig.landing - .11) / .46)));
	const kneeA = $derived(rig.recoil[0] * .38 + rig.recoil[1] * .89 + rig.crouch * .72 + rig.brace * .72 + .47 * rig.air + .25 * catchA);
	const kneeB = $derived(rig.recoil[0] * .85 + rig.recoil[1] * .39 + rig.crouch * .63 + rig.brace * .55 + .76 * rig.air + .30 * rig.lean + .19 * catchB);
	const blink = $derived(Math.max(rig.squint * .54, rig.reveal * .78, rig.peer * .42, rig.slump * .55,
		Math.max(0, 1 - Math.abs((rig.breathe % 1) - .94) / .023)));
	let gesture = { name: 'idle', at: 0, hold: false };
	let release = { crouch: 0, nod: 0, cheer: 0 };
	let glanceAt = -1e9;
	let nextGlance = 0;
	eventEmitter.subscribeOnMount({
		castPlay: ({ name, hold }) => {
			const { crouch, nod, cheer } = rig;
			release = { crouch, nod, cheer };
			// Character foley: a bubbly chirp on a fresh cheer, a deflating sigh on a dead spin.
			if (name === 'cheer' && gesture.name !== 'cheer') eventEmitter.broadcast({ type: 'soundCue', cue: 'cheerFoley' });
			if (name === 'sigh') eventEmitter.broadcast({ type: 'soundCue', cue: 'sigh' });
			gesture = { name, hold: Boolean(hold), at: performance.now() };
		},
	});
	onMount(() => {
		let frame = 0;
		let prior = performance.now();
		const tick = (now: number) => {
			const dt = Math.min(42, now - prior);
			prior = now;
			if (!reducedMotion()) {
				stateGame.idleTime = Math.floor(now / 40) * 40;
				if (rig.target === null) rig.breathe = (rig.breathe + dt / BREATH_MS) % 1;
				const age = now - gesture.at;
				const progress = ease(age / 150);
				const press = 1.24 * (1 - ease((age - 112) / 306)) - .18 * Math.sin(Math.PI * clamp01((age - 263) / 232));
				const bob = 1.23 * Math.sin(Math.PI * clamp01(age / 290))
					- .35 * Math.sin(Math.PI * clamp01((age - 218) / 166))
					+ .49 * Math.sin(Math.PI * clamp01((age - 345) / 248));
				const pump = .30 * Math.sin(Math.PI * clamp01((age - 115) / 236))
					+ .19 * Math.sin(Math.PI * clamp01((age - 356) / 220));
				// A held cheer (big win card) keeps bouncing on a ~104 BPM beat instead of freezing.
				const beat = gesture.hold && age > 640 ? .17 * (.5 - .5 * Math.cos(2 * Math.PI * (age - 640) / 577)) : 0;
				const cheer = (gesture.hold ? 1 : 1 - ease((age - 212) / 429)) + pump - beat;
				// Lean in while the fourth beacon reel spins (with a slight tremble), and now and then
				// while idle glance at the board for a moment.
				if (gesture.name === 'idle' && age > 6000 && now >= nextGlance) {
					glanceAt = now;
					nextGlance = now + 9000 + Math.random() * 6000;
				}
				const glance = .42 * Math.sin(Math.PI * clamp01((now - glanceAt) / 1700));
				const peerTarget = gesture.name === 'lookout' ? .9 + .05 * Math.sin(now / 70) : Math.max(0, glance);
				rig.peer += (peerTarget - rig.peer) * Math.min(1, dt / (peerTarget > rig.peer ? 140 : 260));
				// Dead spin: sink over 0.3 s, hold, then straighten up by 1.2 s.
				rig.slump = gesture.name === 'sigh' ? Math.sin(Math.PI * clamp01(age / 1200)) ** .6 : rig.slump * Math.max(0, 1 - dt / 160);
				rig.crouch = lerp(release.crouch, gesture.name === 'crouch' ? press : 0, progress);
				rig.nod = lerp(release.nod, gesture.name === 'nod' ? bob : 0, progress);
				rig.cheer = lerp(release.cheer, gesture.name === 'cheer' ? cheer : 0, progress);
			} else {
				stateGame.idleTime = 0;
				rig.breathe = rig.crouch = rig.nod = rig.cheer = rig.peer = rig.slump = 0;
			}
			frame = requestAnimationFrame(tick);
		};
		frame = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(frame);
	});

	function drawLanding(g: PixiGraphics) {
		const p = rig.landing;
		for (const side of [-1, 1]) {
			for (let i = 0; i < 5; i++) {
				const age = clamp01((p - i * .045 - (side > 0 ? .10 : 0)) / .70);
				if (age <= 0 || age >= 1) continue;
				const travel = ease(age);
				const x = side * (317 + (i - 2) * 40 + 43 * travel);
				const y = (side > 0 ? -14 : 12) - (25 + i * 15) * travel;
				const r = (9 + i % 3 * 5) * (.88 + .20 * travel);
				const alpha = Math.sin(Math.PI * age) * .63;
				g.ellipse(x, y, r, r * 1.08).stroke({ color: 0x9ff9ec, alpha, width: 4.5 });
				g.circle(x - r * .33, y - r * .38, r * .22).fill({ color: 0xeaffff, alpha: alpha * .83 });
			}
		}
	}
</script>

{#snippet layer(points: number[])}
	<Graphics isMask draw={(g) => mask(g, points)} />
	<Sprite key="captain" />
{/snippet}

{#snippet arm(index: number)}
	{@const pose = armTransform(index, stage)}
	<Sprite key="upperArm" x={pose.shoulder.x} y={pose.shoulder.y} width={266} height={155} anchor={{ x: .22, y: .51 }} rotation={pose.upper} />
	<Sprite key="foreArm" x={pose.elbow.x} y={pose.elbow.y} width={259} height={120} anchor={{ x: .12, y: .50 }} rotation={pose.fore} />
	<Sprite key="pistol" x={pose.grip.x} y={pose.grip.y} width={PISTOL.width} height={PISTOL.height} anchor={PISTOL.grip} rotation={pose.rotation} />
{/snippet}

{#if rig.landing >= 0}
	<Container x={ground.x} y={ground.footY} scale={ground.scale}>
		<Graphics label="Hop touchdown bubbles" draw={drawLanding} />
	</Container>
{/if}
<Container x={stage.x} y={stage.footY} scale={stage.scale} rotation={stage.rotation} pivot={{ x: CAPTAIN.centerX, y: CAPTAIN.footY }}>
	<Container>{@render layer(shape.hips)}</Container>
	<Container x={373 + 5 * legA} y={1090 + 7 * kneeA} pivot={{ x: 373, y: 1090 }}
		rotation={-.062 * kneeA + .063 * legA} scale={{ x: 1, y: 1 + .045 * legA - .057 * kneeA }}>
		{@render layer(shape.legA)}
	</Container>
	<Container x={732 - 5 * legB} y={1080 + 6 * kneeB} pivot={{ x: 732, y: 1080 }}
		rotation={.055 * kneeB - .068 * legB} scale={{ x: 1, y: 1 + .043 * legB - .050 * kneeB }}>
		{@render layer(shape.legB)}
	</Container>
	<Container x={245} y={1290} pivot={{ x: 245, y: 1290 }} rotation={-.079 * legA - .055 * rig.recoil[1] - .030 * rig.brace - .13 * rig.air + .066 * catchA}>
		{@render layer(shape.footA)}
	</Container>
	<Container x={970} y={1258} pivot={{ x: 970, y: 1258 }} rotation={.071 * legB + .052 * rig.recoil[0] + .024 * rig.brace + .17 * rig.air - .073 * catchB}>
		{@render layer(shape.footB)}
	</Container>
	{@render arm(0)}
	<Container x={chest.x} y={chest.y - 4 * breath}>
		<Sprite key="tank" x={156} y={425} width={336} height={525} />
		<Container>{@render layer(shape.pack)}</Container>
	</Container>
	<Container x={body.x * .20} y={4 * rig.crouch}>{@render layer(shape.belt)}</Container>
	<Container x={CHEST_PIVOT.x + chest.x} y={CHEST_PIVOT.y + chest.y} pivot={CHEST_PIVOT} scale={{ x: chest.sx, y: chest.sy }}>
		{@render layer(shape.chest)}
	</Container>
	<Container x={635 + chest.x} y={483 + chest.y - 21 * headBreath} pivot={{ x: 635, y: 483 }}
		rotation={.157 * rig.nod + .074 * rig.squint - .091 * rig.reveal - .052 * headBreath - .055 * rig.cheer}>
		<Container>
			<Graphics isMask draw={(g) => mask(g, shape.head)} />
			<ShrimpHead />
		</Container>
		{#if blink > .04}
			<Graphics draw={(g) => {
				const eye = clamp01(blink);
				g.ellipse(651, 168, 44, 54 * eye).fill({ color: 0xf0a44b, alpha: eye * .94 }).stroke({ color: 0x381f26, width: 4, alpha: eye });
				g.ellipse(793, 164, 35, 51 * eye).fill({ color: 0xf0a44b, alpha: eye * .94 }).stroke({ color: 0x381f26, width: 4, alpha: eye });
			}} />
		{/if}
	</Container>
	{@render arm(1)}
</Container>

