<script lang="ts">
	import { onDestroy, tick } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as Pen } from 'pixi.js';
	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { heroPick } from '../game/heroPick.svelte';
	import { musicClock } from '../game/musicClock';
	import { featureTimeScale } from '../game/timeScale';
	import { stateBet } from 'state-shared';
	import type { Position } from '../game/types';
	import type { HeroId } from '../game/featureRules';
	import { BOARD_ART_DOT as U, reelCenterX, rowCenterY } from '../game/constants';
	import { pixelPen, sight, type Point } from '../game/heistFx';
	import { keyHome, link, LOOSE_MS, mark, muzzle, planLegs, throwTool, type Leg } from '../game/crewTricks';
	import { kickAround } from '../game/cellKick.svelte';
	import { strikeHits } from '../game/strikeHits';

	/**
	 * The crew at work (game/crewTricks.ts draws it, BoardBlasts shows the rendered hits). Unmasked and in board space, so the
	 * throw can come from either side or below. `crewStrike` resolves on the first hit; the rest of the group is reached
	 * within half a second, each cell's win act starting as it is (game/strikeHits.ts). `crewChain` is the same without the
	 * throw: the next symbol's group, reached from the one just paid.
	 */
	const context = getContext();
	type Strike = {
		hero: HeroId;
		skill: 'key' | 'dynamite' | 'collect';
		cells: Point[];
		lead: Point;
		legs: Leg[];
		/** the throw; a chain has none */
		throws: boolean;
		aim: number;
		launch: number;
		hit: number;
		/** ms of this strike per ms on the clock */
		speed: number;
		end: number;
	};
	let strikes: Strike[] = [];
	let time = $state(0);
	let frame = 0;
	let cancelled = 0;
	let release: (() => void) | undefined;
	const stop = () => {
		++cancelled;
		cancelAnimationFrame(frame);
		frame = 0;
		strikes = [];
		strikeHits.clear();
		release?.();
		release = undefined;
	};
	onDestroy(stop);
	const run = (now: number) => {
		time = now;
		strikes = strikes.filter((s) => now < s.end);
		frame = strikes.length ? requestAnimationFrame(run) : 0;
	};
	const play = (s: Strike) => {
		strikes = [...strikes, s];
		time = performance.now();
		if (!frame) frame = requestAnimationFrame(run);
	};
	const centre = (p: Position): Point => ({ x: reelCenterX(p.reel) / U, y: rowCenterY(p.row) / U });
	const cellOf = (p: Point) => ({ reel: Math.round(p.x / 64 - 0.5), row: Math.round(p.y / 48 + 0.5) });
	const far = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);

	/** everything the hits set off: rendered effects, knocked neighbours, sounds, and when each cell's act may start */
	const schedule = (s: Strike) => {
		const { hero, lead, legs, hit, speed, skill } = s;
		const blast = (name: 'hack' | 'clash' | 'boom' | 'bang', p: Point, at: number, flip = false) =>
			context.eventEmitter.broadcast({ type: 'boardBlast', name, x: p.x * U, y: p.y * U, at, rate: speed, flip });
		const strike = (p: Point, at: number, first: boolean, i: number) => {
			const { reel, row } = cellOf(p);
			strikeHits.set(`${reel}:${row}`, at + LOOSE_MS[hero] / speed);
			if (hero === 'hacker') {
				if (first) blast('hack', p, at);
			} else if (hero === 'locksmith') blast('clash', p, at, i % 2 === 1);
			// HOLD & SPIN's dynamite tile has its own blast (HoldSpinStage)
			// a single key in HOLD & SPIN: the small one, clear of its figure
			else if (first && skill !== 'dynamite') blast(skill === 'key' && s.cells.length === 1 ? 'bang' : 'boom', p, at);
			else if (!first && (legs.length < 8 || i % 2 === 0)) blast('bang', p, at, i % 2 === 1);
			if (first || hero === 'demolition') {
				const power = hero === 'demolition' ? (first ? 1 : 0.5) : 0.45;
				kickAround(reel, row, { power, reach: hero === 'demolition' && first ? 3.2 : 1.3, at, speed });
			}
		};
		if (s.throws) strike(lead, hit, true, 0);
		legs.forEach((leg, i) => strike(leg.to, hit + leg.arrive / speed, false, i + 1));
		// one tick for each moment something is reached, not one a cell
		let last = -Infinity;
		legs.forEach((leg, i) => {
			if (leg.arrive - last < 70) return;
			last = leg.arrive;
			context.eventEmitter.broadcast({
				type: 'soundCue', name: `hit_${hero}`, volume: hero === 'demolition' ? 0.5 : 0.42, rate: 1 + 0.06 * (i % 6),
				delay: Math.max(0, (hit + leg.arrive / speed - performance.now()) / 1000),
			});
		});
	};

	context.eventEmitter.subscribeOnMount({
		crewStrike: async ({ skill, targets }) => {
			stop();
			const id = cancelled;
			const speed = featureTimeScale();
			const hero = heroPick.hero;
			const cells = targets.map(centre);
			if (!cells.length) return;
			// Keep the main flash off the amount strip on a priced door.
			if (skill === 'key') for (const cell of cells) cell.y -= 6;
			// The hero strikes an actual winning cell near the centre of the group.
			const mid = { x: cells.reduce((n, p) => n + p.x, 0) / cells.length, y: cells.reduce((n, p) => n + p.y, 0) / cells.length };
			cells.sort((a, b) => far(a, mid) - far(b, mid));
			const [lead, ...others] = cells;
			stateGame.castSkillRelease = 0;
			stateGame.castReaction = { kind: skill, seq: stateGame.castReaction.seq + 1 };
			// Allow the figure to publish the release, including its watch exit.
			await tick();
			if (id !== cancelled) return;
			const start = performance.now();
			const launch = stateGame.castSkillRelease || start + 200 / speed;
			// Land the first hit on the nearest subdivision, without delaying the gesture.
			const flight = (skill === 'collect' ? 300 : 320) / speed;
			const hit = launch + flight + musicClock.snapMs(launch - start + flight, speed > 1 ? 16 : 8);
			const legs = planLegs(hero, lead, others);
			play({
				hero, skill, cells, lead, legs, throws: true, aim: Math.max(start, launch - 175 / speed), launch, hit, speed,
				end: hit + (Math.max(0, ...legs.map((leg) => leg.arrive)) + 620) / speed,
			});
			const until = (at: number) => new Promise<void>((resolve) => setTimeout(resolve, Math.max(0, at - performance.now())));
			const landed = new Promise<void>((resolve) => (release = resolve));
			void (async () => {
				await until(launch);
				if (id !== cancelled) return;
				// (the key is followed at once by the line at the lobby doors)
				if (skill !== 'key') context.eventEmitter.broadcast({ type: 'crewVoice', hero, line: 'hit' });
				context.eventEmitter.broadcast({
					type: 'soundCue', name: hero === 'hacker' ? 'arc_data' : hero === 'locksmith' ? 'arc_brass' : 'arc_fuse',
					volume: skill === 'dynamite' ? 0.6 : 0.52, rate: speed > 1 ? 1.36 : 1, duration: (hit - launch) / 1000,
				});
				schedule(strikes.at(-1)!);
				await until(hit);
				if (id !== cancelled) return;
				if (skill === 'collect')
					context.eventEmitter.broadcast({ type: 'soundCue', name: hero === 'demolition' ? 'blast' : `hit_${hero}`, volume: hero === 'demolition' ? 0.6 : 0.7, rate: hero === 'demolition' ? 1.25 : 0.84 });
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: (hero === 'demolition' ? 1 : 0.5) * (skill === 'collect' ? 1 : 1.3) });
				release?.();
				release = undefined;
			})();
			await landed;
		},
		crewChain: ({ from, targets, at }) => {
			const speed = stateBet.isTurbo ? 2 : 1;
			const hero = heroPick.hero;
			const cells = targets.map(centre);
			const sources = from.map(centre);
			if (!cells.length || !sources.length) return;
			// out of the paid cell nearest to the new group
			const reach = (p: Point) => Math.min(...cells.map((c) => far(c, p)));
			const lead = sources.sort((a, b) => reach(a) - reach(b))[0];
			const legs = planLegs(hero, lead, cells.filter((c) => far(c, lead) > 1));
			for (const c of cells) strikeHits.set(`${cellOf(c).reel}:${cellOf(c).row}`, at + LOOSE_MS[hero] / speed);
			if (!legs.length) return;
			// the nearest one is reached on the beat the group is due
			const first = Math.min(...legs.map((leg) => leg.arrive));
			const hit = at - first / speed;
			const s: Strike = { hero, skill: 'collect', cells, lead, legs, throws: false, aim: hit, launch: hit, hit, speed, end: hit + (Math.max(...legs.map((leg) => leg.arrive)) + 620) / speed };
			play(s);
			schedule(s);
		},
		winLinesHide: stop,
	});

	const handAt = (): Point => {
		const board = context.stateGameDerived.boardLayout();
		const hand = stateGame.castHand;
		if (!hand.show) return { x: 160, y: 196 };
		return {
			x: ((hand.x - board.x) / board.scale + board.pivot.x) / U,
			y: ((hand.y - board.y) / board.scale + board.pivot.y) / U,
		};
	};
	const draw = (g: Pen) => {
		const now = time;
		g.clear();
		if (!strikes.length) return;
		const pen = pixelPen(g, U);
		for (const s of strikes) {
			const { hero, lead, legs, launch, hit, speed } = s;
			const since = (now - hit) * speed;
			// a vault's amount strip (from 12 dots under the aim) stays readable while its door is worked on
			const clear = (at: Point): typeof pen => (s.skill !== 'key' ? pen : (x, y, w, h, color, alpha) => void (y + h <= at.y + 12 && pen(x, y, w, h, color, alpha)));
			if (s.throws) {
				const hand = handAt();
				const focus = (now - s.aim) / (hit - s.aim);
				if (now >= s.aim && now < hit) sight(pen, hero, s.skill === 'key' ? { x: lead.x, y: lead.y + 6 } : lead, focus, true);
				throwTool(pen, hero, hand, lead, (now - launch) / (hit - launch));
				muzzle(pen, hero, hand, lead, ((now - launch) * speed) / 170);
				mark(clear(lead), hero, lead, since, 0);
				if (hero === 'locksmith' && s.skill === 'collect') {
					const last = legs.at(-1);
					keyHome(pen, last?.to ?? lead, hand, (since - (last?.arrive ?? 0) - 40) / 340);
				}
			}
			for (const leg of legs) link(pen, hero, leg, since);
			for (const leg of legs) mark(clear(leg.to), hero, leg.to, since - leg.arrive, leg.seed + 1);
		}
	};
</script>

<BoardContainer>
	<Graphics label="crew-strike" {draw} />
</BoardContainer>
