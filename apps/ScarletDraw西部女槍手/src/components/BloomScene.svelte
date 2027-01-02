<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';

	const props: { mode: 'base' | 'feature'; x: number; y: number; width: number; height: number; active: boolean } = $props();
	const context = getContext();
	const PW = 1672, PH = 941;
	const k = $derived(props.width / PW);
	const at = (x: number, y: number) => ({ x: x * k, y: y * props.height / PH });

	type Fixture = { x: number; y: number; size: number; phase: number; flip?: boolean };
	type Scene = {
		key: string;
		lantern: Fixture;
		branches: Fixture[];
		flowers: Fixture[];
		flasks: Fixture[];
		mist: number;
	};
	const MAIN: Scene = {
		key: 'bloomBgMain',
		lantern: { x: 240, y: -14, size: 320, phase: 0 },
		branches: [
			{ x: 142, y: -14, size: 278, phase: 1.2 },
			{ x: 1526, y: -17, size: 251, phase: 2.6, flip: true },
		],
		flowers: [{ x: 131, y: 813, size: 248, phase: .7 }],
		flasks: [{ x: 1602, y: 635, size: 171, phase: .6 }],
		mist: 0xc8c4df,
	};
	const SCARLETT: Scene = {
		key: 'bloomBgFgScarlett',
		lantern: { x: 246, y: -14, size: 298, phase: .6 },
		branches: [
			{ x: 142, y: -13, size: 330, phase: .6 },
			{ x: 1508, y: -16, size: 350, phase: 2.8, flip: true },
		],
		flowers: [
			{ x: 146, y: 848, size: 317, phase: .3 },
			{ x: 1567, y: 826, size: 252, phase: 3.2, flip: true },
		],
		flasks: [],
		mist: 0xe7b2d4,
	};
	const DELILAH: Scene = {
		key: 'bloomBgFgDelilah',
		lantern: { x: 248, y: -18, size: 286, phase: 1 },
		branches: [{ x: 74, y: -14, size: 248, phase: 1.9, flip: true }],
		flowers: [],
		flasks: [
			{ x: 228, y: 617, size: 298, phase: .3 },
			{ x: 1637, y: 626, size: 199, phase: 2.1 },
		],
		mist: 0xbde6ba,
	};
	const scene = $derived(props.mode === 'base' ? MAIN : context.stateGame.hostess === 'delilah' ? DELILAH : SCARLETT);

	let seconds = $state(0);
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		let previous = performance.now();
		const clock = setInterval(() => {
			const now = performance.now();
			if (props.active && !reduced && !document.hidden) seconds += Math.min(now - previous, 80) / 1000;
			previous = now;
		}, 32);
		return () => {
			clearInterval(clock);
			preference.removeEventListener('change', update);
		};
	});
	const lantern = $derived.by(() => {
		const f = scene.lantern;
		const time = seconds + f.phase;
		const tintMix = .5 + .5 * Math.sin(time * .82);
		const tint = (255 << 16) | (Math.round(137 + 64 * tintMix) << 8) | Math.round(165 - 58 * tintMix);
		const flicker = .69 + .12 * Math.sin(time * 4.3) + .08 * Math.sin(time * 9.2 + 1.1);
		return {
			...at(f.x, f.y),
			h: f.size * k,
			angle: reduced ? 0 : .196 * Math.sin(time * 1.05) + .035 * Math.sin(time * 2.15),
			tint,
			flicker,
		};
	});
	const petalTime = (phase: number, n: number) => ((seconds + phase + n * .66) % 4.62) / 4.62;
	const bubbleTime = (phase: number, n: number) => ((seconds * 1.18 + phase + n * .35) % 2.45) / 2.45;
</script>

<Container x={props.x} y={props.y}>
	<Sprite key={scene.key} width={props.width} height={props.height} />

	{#each scene.branches as branch, i (i)}
		{@const p = at(branch.x, branch.y)}
		{@const h = branch.size * k}
		{@const wave = reduced ? 0 : Math.sin(seconds * 1.23 + branch.phase)}
		<Container x={p.x} y={p.y} rotation={wave * .21} scale={{ x: branch.flip ? -1 : 1, y: 1 }}>
			<Sprite key="bloomGardenBranch" anchor={{ x: .65, y: 0 }} width={h * .82} height={h * (1 + wave * .05)} />
		</Container>
	{/each}

	<Container x={lantern.x} y={lantern.y} rotation={lantern.angle}>
		<Sprite key="bloomGlow" anchor={.5} y={lantern.h * .64}
			width={lantern.h * 1.24} height={lantern.h * 1.18} tint={lantern.tint}
			alpha={lantern.flicker * .39} blendMode="add" />
		<Sprite key="bloomGardenLantern" anchor={{ x: .5, y: 0 }} width={lantern.h * .38} height={lantern.h} />
		<Sprite key="bloomGlow" anchor={.5} y={lantern.h * .68}
			width={lantern.h * .32} height={lantern.h * .42} tint={lantern.tint}
			alpha={lantern.flicker * .56} />
	</Container>

	{#each scene.flasks as flask, i (i)}
		{@const p = at(flask.x, flask.y)}
		{@const h = flask.size * k}
		{@const beat = reduced ? 0 : Math.sin(seconds * 2.08 + flask.phase)}
		<Sprite key="bloomGlow" anchor={.5} x={p.x} y={p.y} width={h * .59} height={h * .10}
			tint={0x726759} alpha={.26} />
		<Container x={p.x} y={p.y} rotation={beat * .078} scale={{ x: 1 + beat * .034, y: 1 - beat * .045 }}>
			<Sprite key="bloomGlow" anchor={.5} x={h * .08} y={-h * .33} width={h * 1.14} height={h * .83}
				tint={0xa5ef77} alpha={.19 + beat * .085} blendMode="add" />
			<Sprite key="bloomGardenFlask" anchor={{ x: .5, y: 1 }} width={h * .73} height={h} />
			{#if !reduced}
				{#each [0, 1, 2, 3, 4, 5, 6] as n (n)}
					{@const t = bubbleTime(flask.phase, n)}
					{@const size = h * (.042 + .045 * t + .011 * (n % 3))}
					<Sprite key={`bloomBubble${n % 4}`} anchor={.5}
						x={h * (.15 - .16 * t) * Math.sin(t * 8 + n * 2.4)}
						y={-h * (.24 + .98 * t)} width={size} height={size}
						alpha={Math.sin(t * Math.PI) * .88} />
				{/each}
				{@const t = bubbleTime(flask.phase, 0)}
				<Sprite key="bloomMist" anchor={.5} x={h * (.08 + t * .12)} y={-h * (1 + t * .34)}
					width={h * (.20 + .46 * t)} height={h * (.10 + .12 * t)} tint={0xdcffb5}
					alpha={Math.sin(t * Math.PI) * .57} rotation={-.17 - t * .14} />
			{/if}
		</Container>
	{/each}

	{#each [0, 1] as side (side)}
		{@const drift = reduced ? 0 : 76 * Math.sin(seconds * .57 + side * 2.8)}
		{@const p = at((side ? 1440 : 210) + drift, 905)}
		<Sprite key="bloomMist" anchor={.5} x={p.x} y={p.y} width={520 * k} height={116 * k}
			tint={scene.mist} alpha={.22 + (reduced ? 0 : .09 * Math.sin(seconds * .95 + side))} />
	{/each}

	{#each scene.flowers as flower, i (i)}
		{@const p = at(flower.x, flower.y)}
		{@const h = flower.size * k}
		{@const gust = reduced ? 0 : Math.sin(seconds * 1.41 + flower.phase)}
		{@const breathe = reduced ? 0 : Math.sin(seconds * 2.3 + flower.phase - .6)}
		<Container x={p.x} y={p.y} rotation={gust * .145}
			scale={{ x: (flower.flip ? -1 : 1) * (1 + .11 * breathe), y: 1 - .055 * breathe }}>
			<Sprite key="bloomGardenFlower" anchor={{ x: .5, y: 1 }} width={h * .74} height={h} />
		</Container>
		{#if !reduced}
			{#each [0, 1, 2, 3, 4, 5, 6] as n (n)}
				{@const t = petalTime(flower.phase, n)}
				{@const a = Math.sin(t * Math.PI)}
				{@const x = (.09 + t * .53) * Math.sin(n * 2.41 + t * 6) + t * .33}
				{@const y = -.67 - Math.sin(t * Math.PI * .92) * .82 + t * .30}
				{@const r = h * (.024 + (n % 3) * .006)}
				<Graphics x={p.x + h * x * (flower.flip ? -1 : 1)} y={p.y + h * y}
					rotation={n * 1.24 + t * 8.2} draw={(g) => {
						g.clear();
						g.ellipse(0, 0, r, r * .46).fill({ color: n % 2 ? 0xffd5f0 : 0xf4e4ff, alpha: a * .88 });
						g.ellipse(-r * .14, -r * .13, r * .56, r * .15).fill({ color: 0xfff5f9, alpha: a * .82 });
					}} />
			{/each}
		{/if}
	{/each}
</Container>
