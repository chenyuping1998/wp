<script lang="ts" module>
	export type EmitterEventScoreBank = { type: 'scoreBank'; amount: number; summary?: boolean; fromCard?: boolean };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { GAME_FONT } from '../game/fonts';
	import { clamp01, ease, lerp, playMotion, reducedMotion } from '../game/motion';
	import { animationTier } from '../game/animationTier';

	const context = getContext();
	let frame = $state<{ elapsed: number; amount: number; count: number; launch: number; duration: number; travel: number; fromCard: boolean } | null>(null);
	let token = 0;
	onDestroy(() => { token++; });
	const cue = (name: string, variant?: unknown) => context.eventEmitter.broadcast({ type: 'soundCue', cue: name, variant });

	context.eventEmitter.subscribeOnMount({
		scoreBank: async ({ amount, summary = false, fromCard = false }) => {
			if (reducedMotion()) return;
			const mine = ++token;
			const tier = animationTier();
			const count = fromCard || summary ? 0 : [680, 640, 590][tier];
			const launch = count + (count ? 210 : 0);
			const travel = summary ? 480 : [420, 385, 350][tier];
			const duration = launch + travel;
			let launched = false;
			let counted = false;
			await playMotion(duration, (elapsed) => {
				if (count && !counted && elapsed >= count) {
					counted = true;
					cue('scoreSeal');
				}
				if (!launched && elapsed >= launch) {
					launched = true;
					cue(summary ? 'haulLift' : 'scoreLift');
				}
				frame = { elapsed, amount, count, launch, duration, travel, fromCard };
			}, () => mine === token);
			if (mine !== token) return;
			frame = null;
			cue(summary ? 'haulBank' : 'scoreBank');
			context.eventEmitter.broadcast({ type: 'castPlay', name: 'nod' });
		},
	});

	const pose = $derived.by(() => {
		if (!frame) return null;
		const { elapsed, amount, count, launch, duration, travel, fromCard } = frame;
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const box = context.stateLayoutDerived.mainLayoutStandard();
		const portrait = box.height > box.width;
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		const cardWidth = Math.min(860, layout.width * .90);
		const startX = count ? layout.x + (board.x - layout.width / 2) * layout.scale : width * .5;
		const startY = count ? layout.y + (board.y - layout.height / 2) * layout.scale
			: fromCard ? layout.y + (cardWidth * .054 - layout.height * .06) * layout.scale : height * .455;
		const targetY = height - box.scale * ((portrait ? 24 : 18) + (portrait ? 110 : 96) * .34);
		const flight = clamp01((elapsed - launch) / travel);
		const progress = ease(flight);
		const countProgress = count ? ease(elapsed / count) : 1;
		return {
			x: lerp(startX, width * .5, progress) + Math.sin(flight * Math.PI) * Math.min(width * .075, 62),
			y: lerp(startY, targetY, progress),
			size: lerp(Math.min(66, width * .115), (portrait ? 40 : 32) * box.scale, progress),
			alpha: 1 - .2 * clamp01((elapsed - duration + 35) / 35),
			text: '+' + bookEventAmountToCurrencyString(Math.round(amount * countProgress)),
			housing: Math.max(0, 1 - flight * 3) * (count ? .94 : 0),
			inFlight: elapsed >= launch,
		};
	});
</script>

{#if pose}
	<Container label={pose.inFlight ? 'Score flight' : 'Score countup'} x={pose.x} y={pose.y} alpha={pose.alpha}>
		{#if pose.housing > 0}
			<Graphics alpha={pose.housing} draw={(g) => {
				const width = Math.max(134, pose.size * (pose.text.length * .58 + .7));
				g.roundRect(-width / 2, -pose.size * .7, width, pose.size * 1.4, 12)
					.fill(0x0a2733).stroke({ width: 2, color: 0x6adbd2 });
			}} />
		{/if}
		<Text anchor={.5} text={pose.text}
			style={{ fontFamily: GAME_FONT, fontSize: pose.size, fill: 0xffe6a3, stroke: { color: 0x092333, width: 4 } }} />
	</Container>
{/if}
