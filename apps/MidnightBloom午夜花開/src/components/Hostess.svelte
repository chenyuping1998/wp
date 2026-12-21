<script lang="ts">
	import { Container, Graphics, SpineProvider, SpineTrack, Sprite } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import HostessPropFx from './HostessPropFx.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { canOpenHostessPick, openHostessPick } from '../game/hostessPlay.svelte';
	import { getContext } from '../game/context';

	const props: { entryLight?: number } = $props();
	const context = getContext();

	const RIG = {
		vesper: { key: 'vesperHostess', origin: { x: 520, y: 1536 }, hand: { x: 265, y: 140 }, hit: [424, 335, 565, 335, 558, 404, 532, 476, 565, 553, 642, 610, 657, 679, 627, 716, 381, 716, 361, 666, 391, 548, 414, 487, 391, 436] },
		isolde: { key: 'isoldeHostess', origin: { x: 500, y: 1536 }, hand: { x: 211, y: 237 }, hit: [437, 366, 635, 368, 663, 410, 643, 477, 598, 520, 582, 569, 601, 645, 604, 731, 579, 755, 328, 732, 338, 658, 386, 595, 428, 555, 438, 503, 420, 450] },
	} as const;
	const EXPORT_SCALE = 0.6; // skeleton units per canvas px (build_hostess_rig.py SCALE)
	const SKELETON_HEIGHT = 1536 * EXPORT_SCALE;
	const canChoose = $derived(canOpenHostessPick(context.stateXstateDerived.isIdle()));
	const choose = () => {
		if (openHostessPick(context.stateXstateDerived.isIdle())) {
			context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		}
	};
	const DURATION: Record<string, number> = { win: 2200, cast: 1250 };

	const rig = $derived(RIG[context.stateGame.hostess]);
	const torsoHit = $derived(rig.hit.map((point, i) =>
		(point - (i % 2 === 0 ? rig.origin.x : rig.origin.y)) * EXPORT_SCALE));

	// Right of the board, feet below the screen: the figure reads from the hat / hair down to the thighs, and the
	// bet bar covers the rest. The canvas top (hair) sits a little under the top edge.
	const placement = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout(), b = context.stateGameDerived.boardLayout();
		const edge = b.x + (b.width * b.scale * 1.28) / 2, gap = l.width - edge;
		if (gap < 230) return null;
		const height = Math.min(l.height * 1.3, gap * 2.6);
		const scale = height / SKELETON_HEIGHT;
		const x = edge + gap * 0.46 - (512 - rig.origin.x) * EXPORT_SCALE * scale;
		const y = l.height * 0.06 + height;
		return { x, y, scale };
	});

	let animationName = $state('idle'), loop = $state(true);
	let after: ReturnType<typeof setTimeout> | undefined;
	let celebrating = false;
	let castSpeed = $state(1);
	let pulseAt = $state(-Infinity);

	function idle() {
		clearTimeout(after);
		animationName = 'idle';
		loop = true;
	}
	function play(name: 'win' | 'bigwin' | 'cast', force = false) {
		if (!force && (celebrating || animationName !== 'idle')) return false;
		clearTimeout(after);
		animationName = name;
		loop = name === 'bigwin';
		if (!loop) after = setTimeout(idle, DURATION[name] / (name === 'cast' ? castSpeed : 1) + 30);
		return true;
	}

	$effect(() => {
		const cast = bloomBoard.cast;
		if (!cast) return;
		castSpeed = cast.speed;
		play('cast', true);
	});

	// where the hand (flower / vial) is, for effects that fly from her
	$effect(() => {
		const p = placement;
		context.stateGame.mascotThrowOrigin = p
			? {
				x: p.x + (rig.hand.x - rig.origin.x) * EXPORT_SCALE * p.scale,
				y: p.y + (rig.hand.y - rig.origin.y) * EXPORT_SCALE * p.scale,
			}
			: null;
	});

	context.eventEmitter.subscribeOnMount({
		// free games triggered
		mascotChestBeat: () => {
			pulseAt = performance.now();
			play('win', true);
		},
		// the old Fang wheel throw still awaits this; she answers with her win move and lets it go at once
		mascotSunThrow: () => { play('win'); },
		winLinesShow: ({ wins, audible }) => {
			// the idle replay of the last win lines re-broadcasts without `audible`: ignore it
			if (!audible) return;
			const total = wins.reduce((sum, line) => sum + line.win, 0); // hundredths of the bet
			// her own little answer (silk and flowers / a flask) only when she actually turns to it
			if ((total >= 100 || Math.random() < 0.4) && play('win')) {
				context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'hostessWin', delay: 0.15 });
			}
		},
		soundLoop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = true;
			play('bigwin', true);
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = false;
			play('win', true);
		},
	});

	onDestroy(() => {
		clearTimeout(after);
		context.stateGame.mascotThrowOrigin = null;
	});
</script>

{#if placement}
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		{#key rig.key}
			<SpineProvider key={rig.key}>
				<SpineTrack trackIndex={0} {animationName} {loop} timeScale={animationName === 'cast' ? castSpeed : 1} mixDuration={animationName === 'idle' ? 0.35 : 0.15} />
				<HostessPropFx {placement} {pulseAt} hostess={context.stateGame.hostess} />
			</SpineProvider>
		{/key}
		{#if props.entryLight}
			<Sprite key="bloomGlow" anchor={.5} x={-50} y={-SKELETON_HEIGHT * .68}
				width={465} height={SKELETON_HEIGHT * .88} rotation={.24}
				tint={0xd7e7ff} blendMode="add" alpha={props.entryLight * .33} eventMode="none" />
		{/if}
		{#if canChoose}
			<Graphics eventMode="static" cursor="pointer" onpointertap={choose} draw={(g) => {
				g.clear();
				g.poly(torsoHit).fill({ color: 0x000000, alpha: .001 });
			}} />
		{/if}
	</Container>
{/if}
