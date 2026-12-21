<script lang="ts" module>
	export type EmitterEventMascot =
		| { type: 'mascotChestBeat' }
		| { type: 'mascotThrow' }
		| { type: 'mascotGoggleTease' }
		| { type: 'mascotWheelLook' }
		| { type: 'mascotWheelCheer' }
		| { type: 'mascotSunThrow' };

	export type MascotExpression = 'idle' | 'blink' | 'laugh' | 'zap' | 'shock';
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';
	import { onMount, onDestroy } from 'svelte';
	import { getContext } from '../game/context';
	import CountActor from './CountActor.svelte';
	import LandDust from './LandDust.svelte';
	import { COUNT_CLIPS, ACTING_CLIPS } from '../game/countPerformance';
	import { COUNT_ACCENT } from '../game/countAccents';
	import { COUNT_FOLEY, type CountFoleyCue } from '../game/countFoley';
	import { stateBet } from 'state-shared';
	import { musicClock } from '../game/musicClock';

	const context = getContext();

	// THE MONSTER'S PERFORMANCE.
	//
	// The rig carries the Count's own re-baked clips (countPerformance.ts) plus
	// tools/mascot-rig/lib/acting.ts (injected by tools/mascot-rig/inject_acting.mjs). What makes
	// them read as a character rather than a clip player is decided here:
	//
	// - idle is a long loop that is nearly still; every 11–19 s ONE idle break
	//   plays (drawn from a bag, so the same one never comes twice running) and he
	//   goes back to standing. Long stillness between small acts, never a
	//   constant sway.
	// - a win is answered by its size, and the same size is not answered the same
	//   way twice in a row.
	// - waiting states are loops (anticipate, pointLoop), never a frozen frame.
	// - only a real result is reacted to. The idle replay of the last win lines
	//   re-broadcasts winLinesShow every couple of seconds; it carries no
	//   `audible` flag and is ignored, or he would laugh at the same win forever.
	const DURATION: Record<string, number> = Object.fromEntries(Object.entries({ ...COUNT_CLIPS, ...ACTING_CLIPS }).map(([name, seconds]) => [name, seconds * 1000]));
	const EXPECTANT = new Set(['rubHands', 'steeple', 'peek', 'cupEar', 'lookout', 'drumroll']);
	const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'point_hold', 'waltz']);
	// A reaction in this set is not cut short by a lesser one.
	const LOCKED = new Set(['capeReveal', 'batSummon', 'cheer', 'throw', 'dance', 'dance2', 'waltz', 'shock', 'taDa', 'bellyLaugh', 'capeSwirl', 'toastMoon', 'draculaBow', 'nailBuff']);
	const placement = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout(), b = context.stateGameDerived.boardLayout();
		const edge = b.x + (b.width * b.scale * 1.28) / 2, gap = l.width - edge;
		if (gap < 230) return null;
		const height = Math.min(l.height * 0.7, gap * 1.62);
		const scale = height / 630;
		const x = edge + gap * 0.39;
		const y = Math.min(b.y + (b.height * b.scale * 1.28) / 2, l.height * 0.80);
		return { x, y, scale };
	});
	// Where the thrown charge leaves his hand, sampled from the rig by CountActor.
	let releaseOrigin = $state<{ x: number; y: number } | null>(null);

	let animationName = $state('idle'), loop = $state(true);

	let after: ReturnType<typeof setTimeout> | undefined;
	let releaseTimer: ReturnType<typeof setTimeout> | undefined, releaseResolve: (() => void) | null = null;
	let lastAction = Date.now(), lastSpin = Date.now(), nextBreak = 0;
	let mounted = false, anticipating = false, celebrating = false;
	let idleAct = false;

	// counts landings; LandDust plays the Blender-rendered dust once per change
	let landings = $state(0);
	const between = (a: number, b: number) => a + Math.random() * (b - a);
	// This game has no clap or zap cue; those beats stay silent.
	// the voice lands on the accent of the move that was just started (play sets it; 0 when nothing is pending)
	let voiceDelay = 0;
	const say = (name: 'wave' | 'cheer' | 'laugh' | 'disappoint' | 'land' | 'clap' | 'zap' | 'effort') => {
		if (name !== 'clap' && name !== 'zap') context.eventEmitter.broadcast({ type: 'soundMascotVoice', name, delay: voiceDelay });
		voiceDelay = 0;
	};

	// Draw without replacement, refill when empty, and never open a new bag with
	// the move that closed the last one.
	function bag<T>(items: T[]) {
		let left: T[] = [], last: T | undefined;
		return () => {
			if (!left.length) left = items.filter((item) => items.length < 2 || item !== last);
			last = left.splice(Math.floor(Math.random() * left.length), 1)[0];
			return last;
		};
	}
	// 12-12 (user: the Count's moves must be in the game's style): the generic gym / party moves (air guitar, robot,
	// muscle kiss, running on the spot, high kicks, jazz hands, lasso…) are gone from every bag; a vain, timid vampire
	// grins over his fingertips, toasts the moon, whirls his cape, bows like a courtier and waltzes through a big win
	// 12-12 batch 3: he studies and buffs his nails, and sniffs the night air until he catches garlic
	const idleBreak = bag(['look', 'nailBuff', 'hiss', 'ponder', 'sniffAir', 'lookout', 'cupEar', 'levitate', 'collarFix', 'nailBuff', 'steeple', 'peek', 'sniffAir', 'startle', 'scratch', 'sneeze']);
	const boredBreak = bag(['stretch', 'footTap', 'nailBuff', 'yawn', 'nodOff', 'collarFix', 'levitate', 'footTap']);
	const smallWin = bag(['nod', 'steeple', 'peek', 'collarFix', 'phew', 'steeple', 'fanSelf', 'nod']);
	const mediumWin = bag(['toastMoon', 'rubHands', 'clap', 'capeSwirl', 'taDa', 'steeple', 'toastMoon', 'laugh']);
	const largeWin = bag(['capeSwirl', 'batSummon', 'bellyLaugh', 'toastMoon', 'laugh', 'capeReveal']);
	const letDown = bag(['disappoint', 'sigh', 'cowerCape', 'facepalm', 'shrug', 'fingerWag']);
	const dance = bag(['waltz', 'waltz', 'dance']);
	// the Wild is the Count himself: when he pays, he preens
	const vanity = bag(['collarFix', 'nailBuff', 'toastMoon', 'steeple']);

	function idle() {
		clearTimeout(after);
		clearTimeout(pendingMove);
		animationName = 'idle';
		loop = true;
		idleAct = false;
		lastAction = Date.now();
		nextBreak = lastAction + between(11000, 19000);
	}

	/** Play a move; when a one-shot ends run `then`, or return to idle. */
	// foley for the Count's own moves (lib/acting.ts GAME_ONLY), at the beat of the move; the bats are CountBatBurst's
	// 12-12: every foley sits on the move's ACCENT (countAccents.ts, measured from the clip), not on a hand-set time;
	// the big gestures that had none now swish the cape on their hit
	const MOVE_FOLEY: Record<string, CountFoleyCue> = {
		hiss: 'hiss', capeReveal: 'cape', batSummon: 'cape', cowerCape: 'tremble',
		cheer: 'cape', bow: 'cape', draculaBow: 'cape', capeSwirl: 'cape', taDa: 'cape', throw: 'cape', point: 'cape', levitate: 'cape',
		startle: 'tremble', shock: 'tremble', disappoint: 'tremble',
	};
	/**
	 * 12-12 (user: the sounds must sit on the beat, the Count's moves included): a one-shot move is started late by up
	 * to one eighth note so that its accent (COUNT_ACCENT) lands on the BGM's eighth-note grid (musicClock.shiftFor);
	 * its foley and the voice said with it are played on that accent. Loops, turbo and silence start at once.
	 */
	let pendingMove: ReturnType<typeof setTimeout> | undefined;
	function play(name: string, options: { force?: boolean; then?: () => void; now?: boolean } = {}) {
		if (LOCKED.has(animationName) && !idleAct && !options.force) return false;
		const accent = COUNT_ACCENT[name] ?? 0;
		// an idle fidget starts at once (playIdleAct marks it interruptible right after), its foley still on its accent
		const shift = options.now || LOOPS.has(name) || stateBet.isTurbo ? 0 : musicClock.shiftFor(1 / 3, accent);
		clearTimeout(pendingMove);
		if (shift > 0) pendingMove = setTimeout(() => playMove(name, { ...options, force: true }), shift * 1000);
		else playMove(name, options);
		// 12-12 batch 3: a hit that the cut move had not reached yet is called off; then this move's hits (claps, knocks,
		// steps, the goblet…) at their contacts, all shifted with the move, or its one foley on the accent
		context.eventEmitter.broadcast({ type: 'soundCountCancel' });
		const hits = COUNT_FOLEY[name];
		if (hits) hits.forEach(([t, cue], n) => context.eventEmitter.broadcast({ type: 'soundCount', cue, delay: shift + t, n }));
		else if (MOVE_FOLEY[name]) context.eventEmitter.broadcast({ type: 'soundCount', cue: MOVE_FOLEY[name], delay: shift + accent });
		voiceDelay = LOOPS.has(name) ? 0 : shift + accent;
		return true;
	}
	function playMove(name: string, options: { force?: boolean; then?: () => void } = {}) {
		if (LOCKED.has(animationName) && !idleAct && !options.force) return false;
		clearTimeout(after);
		animationName = name;
		loop = LOOPS.has(name);
		idleAct = false;
		lastAction = Date.now();
		if (!loop) after = setTimeout(options.then ?? idle, DURATION[name] + 30);
		return true;
	}

	function playIdleAct(name: string) {
		idleAct = play(name, { now: true });
	}

	function released(point?: { x: number; y: number }) {
		if (point && placement) context.stateGame.mascotThrowOrigin = { x: placement.x + point.x * placement.scale, y: placement.y + point.y * placement.scale };
		if (!releaseResolve) return;
		const done = releaseResolve;
		releaseResolve = null;
		clearTimeout(releaseTimer);
		done();
	}
	function sunThrow() {
		released();
		play('throw', { force: true });
		return new Promise<void>((resolve) => {
			releaseResolve = resolve;
			// The Spine release event owns timing. A hidden canvas / portrait has no advancing track.
			releaseTimer = setTimeout(() => released(), placement && mounted ? 650 : 420);
		});
	}

	// The rig's `point` event marks the frame the arm arrives: from there the pose
	// is kept alive by the point_hold loop instead of playing out and returning.
	let pointing = false;
	function holdPoint() {
		if (!pointing || animationName !== 'point') return;
		pointing = false;
		if (play('point_hold')) after = setTimeout(idle, 15000);
	}

	// 2026-12-19 (user: when spin is pressed the Count must start to look expectant, face and body): every spin he
	// turns to the reels hoping - rubs his hands, steeples his fingers with a grin, cups an ear, peers out, drums his
	// fingers - drawn from a bag so two spins in a row never get the same one. Played at once (on the press, not on
	// the beat) and interruptible like an idle act, so the result (a win, the tension hiss) takes over cleanly. A move
	// still running from the last spin is left to finish rather than restarted.
	const expectant = bag(['rubHands', 'steeple', 'peek', 'cupEar', 'rubHands', 'lookout', 'drumroll', 'steeple', 'peek']);
	function onSpin() {
		lastSpin = Date.now();
		if (celebrating || anticipating) return;
		if (animationName !== 'idle' && !(idleAct && !EXPECTANT.has(animationName))) return;
		playIdleAct(expectant());
	}

	function onWin(total: number, wild = false) {
		// `total` is in hundredths of the bet. Big-win tiers have their own cue.
		if (celebrating || anticipating || (animationName !== 'idle' && !idleAct)) return;
		if (total >= 500) {
			const move = largeWin();
			play(move);
			say(move === 'laugh' ? 'laugh' : 'cheer');
		} else if (total >= 200) play(wild ? vanity() : mediumWin());
		else if (total >= 100 || Math.random() < 0.45) play(wild && Math.random() < 0.6 ? vanity() : smallWin());
	}

	$effect(() => {
		context.stateGame.mascotThrowOrigin = placement
			? { x: placement.x + (releaseOrigin?.x ?? -190) * placement.scale, y: placement.y + (releaseOrigin?.y ?? -410) * placement.scale }
			: null;
	});

	context.eventEmitter.subscribeOnMount({
		// The free-game trigger: he hides behind the cape, flings it open and the bats burst out
		// (capeReveal 2.2 s, inside the 3 s bell hold).
		mascotChestBeat: () => {
			anticipating = false;
			if (play('capeReveal', { force: true })) say('laugh');
		},
		mascotThrow: () => { play('throw'); },
		mascotGoggleTease: () => { /* A reaction never exposes the book outcome before reels stop. */ },
		// The Volt Meter is turning: point at it, then keep the pose alive until the
		// charge flies (soundWheel scarabFly) instead of freezing on one frame.
		mascotWheelLook: () => {
			pointing = true;
			play('point');
		},
		mascotWheelCheer: () => { /* answered by fgWheelImpact, which knows the value */ },
		fgWheelImpact: ({ value }) => {
			if (value >= 16) {
				if (play('batSummon')) say('cheer');
			} else if (value >= 12) {
				if (play('laugh')) say('laugh');
			} else if (animationName === 'point_hold' || animationName === 'point') play('nod');
		},
		mascotSunThrow: sunThrow,
		soundWheel: ({ cue }) => {
			if (cue === 'scarabFly' && (animationName === 'point_hold' || animationName === 'point')) idle();
		},
		soundReelTensionStart: () => {
			anticipating = true;
			// a hiss at the reels first (his own move), then the nervous loop
			play('hiss', { then: () => { if (anticipating) play('anticipate'); else idle(); } });
		},
		soundReelTensionStop: () => {
			if (!anticipating) return;
			anticipating = false;
			if (context.stateGame.scatterCounter < 3) {
				if (play(letDown())) say('disappoint');
			} else if (animationName === 'anticipate' || animationName === 'drumroll') idle();
		},
		soundPressBet: onSpin,
		soundOnce: ({ name }) => { if (name === 'sfx_btn_spin') onSpin(); },
		winLinesShow: ({ wins, audible }) => {
			if (!audible) return;
			// Garlic on a paying line: he hides behind his cape and trembles, whatever it paid.
			if (wins.some((line) => line.symbol === 'H3') && (animationName === 'idle' || idleAct) && !celebrating && !anticipating) { play('cowerCape'); return; }
			onWin(wins.reduce((sum, line) => sum + line.win, 0), wins.some((line) => line.symbol === 'W' || line.positions.some((p) => context.stateGame.board[p.reel]?.reelState.symbols[p.row]?.rawSymbol.name === 'W')));
		},
		// A big-win tier: one jump, then a dance for as long as the count runs.
		soundLoop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = true;
			play('cheer', { force: true, then: () => { if (celebrating) play(dance(), { force: true }); else idle(); } });
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = false;
			if (animationName === 'dance' || animationName === 'dance2' || animationName === 'waltz') play('draculaBow', { force: true });
		},
	});

	onMount(() => {
		mounted = true;
		nextBreak = Date.now() + between(9000, 14000);
		const hello = setTimeout(() => { if (play('wave')) say('wave'); }, 1200);
		const ticker = setInterval(() => {
			if (animationName !== 'idle' || Date.now() < nextBreak) return;
			// Nobody has spun for a while: he gets bored rather than fidgety.
			playIdleAct(Date.now() - lastSpin > 45000 ? boredBreak() : idleBreak());
		}, 500);
		return () => { clearTimeout(hello); clearInterval(ticker); };
	});
	onDestroy(() => {
		mounted = false;
		clearTimeout(after);
		released();
		context.stateGame.mascotThrowOrigin = null;
	});

</script>

{#if placement}
	<LandDust trigger={landings} x={placement.x} y={placement.y} width={placement.scale * 700} tint={0xb9a8cc} />
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		<CountActor
			{animationName}
			{loop}
			onorigin={(point) => (releaseOrigin = point)}
			onrelease={released}
			onpoint={holdPoint}
			ontakeoff={() => say('cheer')}
			onland={() => { landings += 1; say('land'); }}
		/>
	</Container>
{/if}
