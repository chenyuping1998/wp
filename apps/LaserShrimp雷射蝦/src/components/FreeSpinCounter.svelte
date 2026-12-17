<script lang="ts" module>
	import type { Position } from '../game/types';

	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number }
		| { type: 'freeSpinCounterAward'; extra: number }
		| { type: 'beaconCollect'; positions: Position[]; bank: number; award: boolean };
</script>

<script lang="ts">
	// Free-game readout on the bezel's top rail: spins played / total, and the
	// beacon bank — three slots; the third beacon cashes the bank for +2 spins.
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onDestroy } from 'svelte';
	import { waitForTimeout } from 'utils-shared/wait';
	import { getContext } from '../game/context';
	import { BOARD_SIZES } from '../game/constants';
	import { GAME_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { clamp01, ease, lerp, playMotion, reducedMotion } from '../game/motion';
	import { cellCenter } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	let show = $state(false);
	let current = $state(0);
	let total = $state(0);
	let award = $state<{ extra: number; age: number; still: boolean } | null>(null);
	let flight = $state<{ start: ReturnType<typeof cellCenter>; slot: number; age: number } | null>(null);
	let lit = $state(0);
	let flashSlot = $state(-1);
	let holdFull = $state(false);
	let token = 0;
	onDestroy(() => { token++; });

	const px = BOARD_SIZES.width * 0.5;
	const py = -58;
	const slotX = (slot: number) => 88 + slot * 34;
	const style = (fill: number, size: number) => ({ fontFamily: GAME_FONT, fontSize: size, fill, stroke: { color: 0x061a22, width: 5 } });
	const cue = (name: string, variant?: number) => context.eventEmitter.broadcast({ type: 'soundCue', cue: name, variant });
	const travel = 440;
	const landing = 150;
	const awardHold = 930;
	const awardDock = awardHold + 320;

	const drawPlate = (g: PixiGraphics, flash: number) => {
		g.clear();
		g.roundRect(-190, -24, 380, 48, 14).fill({ color: 0x0a2a33, alpha: 0.95 }).stroke({ color: 0xd9a531, width: 3 });
		g.roundRect(-185, -19, 370, 38, 10).stroke({ color: 0x4ff0e0, width: 1.5, alpha: 0.35 });
		if (flash > 0) g.roundRect(-194, -28, 388, 56, 17).stroke({ color: 0x9ffcff, width: 4, alpha: flash });
	};

	const drawAward = (g: PixiGraphics, pulse: number) => {
		g.poly([-224,-36,-201,-61,201,-61,224,-36,224,36,201,61,-201,61,-224,36])
			.fill(0x0a121e).stroke({ color: 0x090a13, width: 8 });
		g.poly([-218,-34,-197,-54,197,-54,218,-34,218,34,197,54,-197,54,-218,34])
			.fill(0xbb8047).stroke({ color: 0xffe4a4, width: 2.4 });
		g.poly([-207,-30,-191,-45,191,-45,207,-30,207,30,191,45,-191,45,-207,30])
			.fill(0x17283e).stroke({ color: 0x573541, width: 3 });
		g.roundRect(-154, -37, 308, 74, 12).fill(0x0c162a).stroke({ color: 0x9773e3, width: 2 });
		for (const side of [-1, 1]) {
			for (let i = 0; i < 3; i++) {
				const x = side * (170 + i * 11);
				g.moveTo(x - 4, -12).lineTo(x + 3, 12)
					.stroke({ color: 0xd3afff, width: 3.6, alpha: pulse, cap: 'round' });
			}
		}
	};

	const pointOnFlight = (item: NonNullable<typeof flight>, p: number) => ({
		x: lerp(item.start.x, px + slotX(item.slot), p),
		y: lerp(item.start.y, py, p) - Math.sin(Math.PI * p) * 46,
	});
	const flightPose = $derived(flight && pointOnFlight(flight, ease(flight.age / travel)));
	const awardPose = $derived.by(() => {
		if (!award) return null;
		const enter = award.still ? 1 : ease(award.age / 225);
		const dock = ease((award.age - awardHold) / (awardDock - awardHold));
		return {
			y: lerp(BOARD_SIZES.height * .42 + (1 - enter) * 28, py, dock),
			alpha: enter * (1 - .65 * dock),
			scale: lerp(.84 + .16 * enter + .07 * Math.sin(enter * Math.PI), .22, dock),
			pulse: .78 + .18 * Math.sin(award.age / 125),
		};
	});

	$effect(() => {
		if (!show || holdFull) return;
		lit = context.stateGame.beaconBank;
	});

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => {
			token++;
			show = false;
			award = flight = null;
			lit = 0;
			flashSlot = -1;
			holdFull = false;
		},
		freeSpinCounterUpdate: ({ current: index, total: count }) => {
			if (index !== undefined) current = index;
			if (count !== undefined) total = count;
		},
		freeSpinCounterAward: async ({ extra: count }) => {
			const mine = ++token;
			const still = reducedMotion();
			award = { extra: count, age: 0, still };
			if (still) await waitForTimeout(700);
			else await playMotion(awardDock, (age) => {
				award = { extra: count, age, still };
			}, () => mine === token);
			if (mine !== token) return;
			award = null;
			holdFull = false;
			lit = context.stateGame.beaconBank;
			cue('scoreSeal');
		},
		beaconCollect: async ({ positions, bank, award: addsSpins }) => {
			const mine = ++token;
			const before = context.stateGame.beaconBank;
			const still = reducedMotion();
			for (const [i, point] of positions.entries()) {
				const slot = (before + i) % 3;
				if (slot === 0) lit = 0;
				if (still) {
					lit = slot + 1;
					cue('gateContact', slot + 1);
					continue;
				}
				context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: [point] });
				cue('beaconLink', slot);
				const start = cellCenter(point);
				let docked = false;
				await playMotion(travel + landing, (age) => {
					flight = { start, slot, age };
					if (!docked && age >= travel) {
						docked = true;
						lit = slot + 1;
						flashSlot = slot;
						cue('gateContact', slot + 1);
					}
				}, () => mine === token);
				if (mine !== token) return;
				flight = null;
				flashSlot = -1;
			}
			holdFull = addsSpins && bank === 0;
			lit = holdFull ? 3 : bank;
		},
	});
</script>

{#if show}
	<BoardContainer>
		{@const glow = flashSlot >= 0 ? .75 : award ? .50 : 0}
		<Container label="Free spin meter" x={px} y={py}>
			<Graphics draw={(g) => drawPlate(g, glow)} />
			<Text anchor={{ x: 0, y: 0.5 }} x={-172} text={gameText('freeSpins') + ' ' + current + ' / ' + total} style={style(0xbaf7ff, 24)} />
			{#each [0, 1, 2] as slot (slot)}
				<Container x={slotX(slot)}>
					<Graphics
						draw={(g) => {
							g.circle(0, 0, 14).fill({ color: 0x041318 }).stroke({ color: slot === flashSlot ? 0xfff2a6 : 0x7a6420, width: 2.5 });
							if (slot === flashSlot) g.circle(0, 0, 19).stroke({ color: 0xffd881, width: 3, alpha: .65 });
						}}
					/>
					{#if slot < lit}
						<Sprite key="symS" anchor={0.5} width={30} height={30} />
					{/if}
				</Container>
			{/each}
		</Container>
		{#if flight && flightPose && flight.age < travel}
			{@const f = flight}
			<Graphics blendMode="add" draw={(g) => {
				for (let i = 1; i <= 6; i++) {
					const p = clamp01((f.age - i * 20) / travel);
					const { x, y } = pointOnFlight(f, ease(p));
					g.circle(x, y, 16 - i * 2).fill({ color: i < 3 ? 0xffd674 : 0xffa761, alpha: .46 - i * .06 });
				}
			}} />
			<Container label="Beacon flight" x={flightPose.x} y={flightPose.y}>
				<Sprite key="symS" anchor={.5} width={lerp(82, 30, ease(flight.age / travel))} height={lerp(82, 30, ease(flight.age / travel))} />
			</Container>
		{/if}
		{#if award && awardPose}
			<Container label="Extra free spins plaque" x={px} y={awardPose.y} scale={awardPose.scale} alpha={awardPose.alpha}>
				<Graphics draw={(g) => drawAward(g, awardPose?.pulse ?? .78)} />
				<Text anchor={.5} text={`+${award.extra} FREE SPINS`} style={style(0xffe6a0, 44)} />
			</Container>
		{/if}
	</BoardContainer>
{/if}
