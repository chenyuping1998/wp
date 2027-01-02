<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import { MECH_FX } from '../game/mechFx';
	import { MECH_BODY, MECH_FRAMES } from '../game/mechSheets';

	/**
	 * The robot on a full screen (the big win): it comes down, its feet on the floor at `landsAt`, and cheers on the
	 * beats it is given. `merge`: three robots on their burners meet there instead and the titan stands in the white of
	 * it. `beamAt`: its chest lamp fires up off the screen then. `age` ms on the screen, `k` screen px per art px; its drawings are the board's own.
	 */
	type Props = { body: string; x: number; y: number; k: number; age: number; landsAt: number; cheersAt: readonly number[]; cheerMs: number; merge?: boolean; beamAt?: number };
	const props: Props = $props();
	const app = getContextApp();

	const FALL_MS = 260;
	const LAND_MS = 420;
	const at = $derived.by(() => {
		const { body, age, landsAt } = props;
		const n = (act: string) => MECH_FRAMES[`${body}_${act}`] ?? 1;
		const key = (act: string, u: number) => `msMech${body}_${act}${Math.min(n(act) - 1, Math.floor(u * n(act)))}`;
		if (props.merge && age < landsAt) return { key: key('land', 0), up: 0, hidden: true };
		const fall = (age - landsAt) / FALL_MS + 1;
		if (fall < 1) return { key: key('hop', 0.45), up: fall < 0 ? 1 : 1 - fall * fall, hidden: false };
		if (age < landsAt + LAND_MS) return { key: key('land', (age - landsAt) / LAND_MS), up: 0, hidden: false };
		const cheer = Math.max(-Infinity, ...props.cheersAt.filter((t) => t <= age && t >= landsAt + LAND_MS));
		if (age - cheer < props.cheerMs) return { key: key('win', (age - cheer) / props.cheerMs), up: 0, hidden: false };
		return { key: key('idle', (age / 1600) % 1), up: 0, hidden: false };
	});
	const found = $derived((app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[at.key]);
	const anchor = $derived((found instanceof PIXI.Texture && found.defaultAnchor) || { x: 0.5, y: 1 });
	const shown = (key: string) => {
		const t = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		const a = (t instanceof PIXI.Texture && t.defaultAnchor) || { x: 0.5, y: 0.5 };
		return { key, anchor: { x: a.x, y: a.y } };
	};
	const jet = $derived(shown(`msFx_jet${Math.floor(props.age / 45) % MECH_FX.jet.frames}`));
	/** the three of them, art px off the meeting point; every sprite is there from the start, or a late one would cover the word */
	const FLYERS = [
		{ body: 'R2', from: [-190, -40], via: [-60, 60] },
		{ body: 'F2', from: [30, -230], via: [70, -90] },
		{ body: 'T2', from: [230, 30], via: [110, 40] },
	];
	const flyers = $derived(
		FLYERS.map(({ body, from, via }, i) => {
			const u = Math.max(0, Math.min(1, props.age / props.landsAt));
			const on = !!props.merge && props.age < props.landsAt;
			const e = u * u * (1.6 - 0.6 * u);
			const v = 1 - e;
			const x = Math.round(v * v * from[0] + 2 * v * e * via[0]);
			const y = Math.round(v * v * from[1] + 2 * v * e * via[1] - 30);
			return { ...shown(`msMech${body}_hop${4 + (Math.floor(props.age / 80) % 4)}`), on, x, y, flip: i === 2 ? -1 : 1, white: u > 0.86 };
		}),
	);
	/** the white they meet in, and the chest's beam */
	const draw = (g: PIXI.Graphics) => {
		g.clear();
		const { k, age, landsAt, beamAt } = props;
		const x = Math.round(props.x / k);
		const foot = Math.round(props.y / k);
		const chest = foot - Math.round(MECH_BODY[props.body][2] * 0.5);
		const bar = (half: number, top: number, end: number, color: number) => half >= 1 && g.rect(Math.round(x - half) * k, top * k, Math.round(2 * half) * k, (end - top) * k).fill(color);
		if (beamAt !== undefined && age >= beamAt && age < beamAt + 900) {
			const u = (age - beamAt) / 900;
			const wide = u < 0.06 ? 4 : u < 0.12 ? 16 : u < 0.7 ? 12 + (Math.floor(age / 45) % 2) * 2 : Math.round(12 * (1 - (u - 0.7) / 0.3));
			if (wide >= 1) for (const [grow, color] of [[6, 0x6a1a5c], [3, 0xd0389c], [0, 0xff94d4], [-4, 0xfdfdfd]]) bar(wide / 2 + grow, -20, chest, color);
		}
		const flash = props.merge ? age - landsAt : -1;
		if (flash >= 0 && flash < 200) {
			const step = Math.floor(flash / 40);
			const half = [46, 62, 40, 20, 8][step];
			bar(half, chest - [40, 60, 90, 120, 150][step], chest + [40, 50, 50, 50, 50][step], step < 2 ? 0xfdfdfd : 0xff94d4);
			bar(half * 2.2, chest - [14, 10, 6, 3, 1][step], chest + [14, 10, 6, 3, 1][step], step < 2 ? 0xfdfdfd : 0xff94d4);
		}
	};
	const y = $derived(Math.round((props.y - at.up * (props.y + MECH_BODY[props.body][2] * props.k)) / props.k) * props.k);
</script>

<Container>
	{#each [-11, 11] as side (side)}
		<Sprite key={jet.key} anchor={jet.anchor} x={Math.round(props.x) + side * props.k} y={y - 18 * props.k} scale={props.k} alpha={at.up > 0 && at.up < 1 ? 1 : 0} />
	{/each}
	{#each flyers as f, i (i)}
		<Container x={Math.round(props.x) + f.x * props.k} y={Math.round(props.y) + f.y * props.k} alpha={f.on ? 1 : 0}>
			{#each [-11, 11] as side (side)}
				<Sprite key={jet.key} anchor={jet.anchor} x={side * props.k} y={-18 * props.k} scale={props.k} />
			{/each}
			<Sprite key={f.key} anchor={f.anchor} scale={{ x: f.flip * props.k, y: props.k }} tint={f.white ? 0xff94d4 : 0xffffff} />
		</Container>
	{/each}
	<Sprite key={at.key} anchor={{ x: anchor.x, y: anchor.y }} x={Math.round(props.x)} {y} scale={props.k} alpha={at.hidden ? 0 : 1} />
	<!-- over the body: the beam leaves the chest lamp, and the white covers the change -->
	<Graphics {draw} />
</Container>
