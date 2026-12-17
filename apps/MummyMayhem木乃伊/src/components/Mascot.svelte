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
	import { SpineProvider, SpineTrack, getContextApp } from 'pixi-svelte';
	import { onMount, onDestroy } from 'svelte';
	import { getContext } from '../game/context';
	import MummyFace from './MummyFace.svelte';
	import MummyCharacterFx from './MummyCharacterFx.svelte';
	import LandDust from './LandDust.svelte';
	import MummySwirl from './MummySwirl.svelte';
	import MummyGround from './MummyGround.svelte';

	const context = getContext();

	// THE MONSTER'S PERFORMANCE.
	//
	// The rig carries the template's moves plus tools/mascot-rig/lib/acting.ts
	// (injected by tools/mascot-rig/inject_acting.mjs). What makes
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
	const DURATION: Record<string, number> = {
		wave: 1800, point: 1400, throw: 1300, cheer: 1200, laugh: 1600, disappoint: 1700,
		egypt: 3200, look: 2800, scratch: 2600, jolt: 1500, stretch: 3000, footTap: 2600, bellyScratch: 2400,
		nod: 1000, fistPump: 1500, clap: 1700, flex: 2000, sigh: 2000, shock: 1700, peek: 1200,
		// 2026-11-15: nine more moves (tools/mascot-rig/lib/acting.ts)
		hopHop: 1400, headBob: 2400, yawn: 3200, wiggle: 2200, facepalm: 1800, shrug: 1400, airGuitar: 2400, stomp: 2000, taDa: 1800,
		drumroll: 1800, knock: 1600, salute: 1300, rubHands: 1800, bow: 2000, kick: 1600, sneeze: 2200, phew: 1800, nodOff: 3200,
		runInPlace: 1800, pointUp: 1600, kneeSlap: 1800, startle: 1600, ponder: 2600, muscleKiss: 2000, waveBoth: 1800, lassoSpin: 2400, jazzHands: 1600,
		lookout: 2400, shimmy: 1800, fingerWag: 1800, robot: 2400, bellyLaugh: 2000, sideStretch: 3000, fanSelf: 2000, sideStep: 2000, cupEar: 2400,
	};
	const LOOPS = new Set(['idle', 'dance', 'dance2', 'anticipate', 'pointLoop']);
	// A reaction in this set is not cut short by a lesser one.
	const LOCKED = new Set(['cheer', 'throw', 'dance', 'dance2', 'shock', 'airGuitar', 'taDa', 'runInPlace', 'muscleKiss', 'bellyLaugh']);
	// The face each animation wears unless one of its own events says otherwise.
	const FACE: Record<string, MascotExpression> = {
		hopHop: 'laugh', headBob: 'laugh', wiggle: 'laugh', airGuitar: 'laugh', taDa: 'laugh', salute: 'laugh', rubHands: 'laugh', kick: 'laugh', runInPlace: 'laugh', shimmy: 'laugh', bellyLaugh: 'laugh', fanSelf: 'laugh', sideStep: 'laugh', pointUp: 'laugh', kneeSlap: 'laugh', muscleKiss: 'laugh', waveBoth: 'laugh', lassoSpin: 'laugh', jazzHands: 'laugh',
		laugh: 'laugh', cheer: 'laugh', dance: 'laugh', dance2: 'laugh', flex: 'laugh', clap: 'laugh',
		anticipate: 'zap', fistPump: 'laugh',
	};

	const placement = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout(), b = context.stateGameDerived.boardLayout();
		const edge = b.x + (b.width * b.scale * 1.28) / 2, gap = l.width - edge;
		if (gap < 260) return null;
		const height = Math.min((l.height - (l.height - b.y * 2)) * 0.92, (gap * 0.85 * 1296) / 785);
		return { x: edge + gap * 0.5, y: Math.min(b.y + (b.height * b.scale * 1.28) / 2, b.y * 2 - 6), scale: height / 648 };
	});

	let animationName = $state('idle'), loop = $state(true);
	// Transition timing by where the character is going (2026-11-15): snap INTO a hit (a jump, a shock, a throw) so it
	// lands with impact; ease back OUT to idle so the settle reads as relaxation, not a cut; the rest in between.
	const MIX_INTO: Record<string, number> = { idle: 0.35, cheer: 0.1, shock: 0.1, jolt: 0.1, throw: 0.12, fistPump: 0.14, flex: 0.14, laugh: 0.15, clap: 0.15, dance: 0.18, dance2: 0.18, anticipate: 0.22, sigh: 0.28, disappoint: 0.25 };
	const mixFor = (name: string) => MIX_INTO[name] ?? 0.2;
	// The cloth clip baked for this move, when the skeleton has one (write_flow.py adds flow_<move>).
	const app = getContextApp();
	let flowNames: Set<string> | null = null;
	const flowName = $derived.by(() => {
		if (!flowNames) {
			const data = (app.stateApp.loadedAssets as Record<string, { animations?: { name: string }[] }> | undefined)?.gbMonkey;
			if (data?.animations) flowNames = new Set(data.animations.map((a) => a.name));
		}
		return flowNames?.has(`flow_${animationName}`) ? `flow_${animationName}` : 'bandage_flow';
	});
	// Set by the animation's own face_* events; cleared whenever the animation changes.
	let faceEvent = $state<MascotExpression | null>(null);
	const expression = $derived<MascotExpression>(faceEvent ?? FACE[animationName] ?? 'idle');

	let after: ReturnType<typeof setTimeout> | undefined;
	let releaseTimer: ReturnType<typeof setTimeout> | undefined, releaseResolve: (() => void) | null = null;
	let lastAction = Date.now(), lastSpin = Date.now(), nextBreak = 0;
	let mounted = false, anticipating = false, celebrating = false;

	// counts landings; LandDust plays the Blender-rendered dust once per change
	let landings = $state(0);
	const between = (a: number, b: number) => a + Math.random() * (b - a);
	// This game has no clap or zap cue; those beats stay silent.
	const say = (name: 'wave' | 'cheer' | 'laugh' | 'disappoint' | 'land' | 'clap' | 'zap' | 'effort') => {
		if (name !== 'clap' && name !== 'zap') context.eventEmitter.broadcast({ type: 'soundMascotVoice', name });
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
	const idleBreak = bag(['look', 'scratch', 'bellyScratch', 'look', 'footTap', 'jolt', 'headBob', 'wiggle', 'sneeze', 'ponder', 'lassoSpin', 'startle', 'lookout', 'cupEar', 'robot']);
	const boredBreak = bag(['stretch', 'footTap', 'wave', 'egypt', 'yawn', 'headBob', 'nodOff', 'waveBoth', 'sideStretch']);
	const smallWin = bag(['nod', 'nod', 'peek', 'salute', 'phew', 'fanSelf']);
	const mediumWin = bag(['clap', 'fistPump', 'egypt', 'hopHop', 'wiggle', 'kick', 'pointUp', 'kneeSlap', 'jazzHands', 'shimmy', 'sideStep', 'robot']);
	const largeWin = bag(['laugh', 'flex', 'airGuitar', 'taDa', 'rubHands', 'runInPlace', 'muscleKiss', 'bellyLaugh']);
	const letDown = bag(['disappoint', 'sigh', 'facepalm', 'shrug', 'fingerWag']);
	const dance = bag(['dance', 'dance2']);

	function idle() {
		clearTimeout(after);
		faceEvent = null;
		animationName = 'idle';
		loop = true;
		lastAction = Date.now();
		nextBreak = lastAction + between(11000, 19000);
	}

	/** Play a move; when a one-shot ends run `then`, or return to idle. */
	function play(name: string, options: { force?: boolean; then?: () => void } = {}) {
		if (LOCKED.has(animationName) && !options.force) return false;
		clearTimeout(after);
		faceEvent = null;
		animationName = name;
		loop = LOOPS.has(name);
		lastAction = Date.now();
		if (!loop) after = setTimeout(options.then ?? idle, DURATION[name] + 30);
		return true;
	}

	function released() {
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
			releaseTimer = setTimeout(released, placement && mounted ? 650 : 420);
		});
	}

	function onSpin() {
		lastSpin = Date.now();
		// Now and then he glances at the reels as they start. Not every spin: a
		// tic repeated every two seconds is worse than none.
		if (animationName === 'idle' && Date.now() - lastAction > 7000 && Math.random() < 0.22) play(((r) => (r < 0.3 ? 'knock' : r < 0.55 ? 'lookout' : 'peek'))(Math.random()));
	}

	function onWin(total: number) {
		// `total` is in hundredths of the bet. Big-win tiers have their own cue.
		if (celebrating || anticipating || animationName !== 'idle') return;
		if (total >= 500) {
			const move = largeWin();
			play(move);
			say(move === 'laugh' ? 'laugh' : 'cheer');
		} else if (total >= 200) play(mediumWin());
		else if (total >= 100 || Math.random() < 0.45) play(smallWin());
	}

	$effect(() => {
		context.stateGame.mascotThrowOrigin = placement
			? { x: placement.x - 190 * placement.scale, y: placement.y - 410 * placement.scale }
			: null;
	});

	context.eventEmitter.subscribeOnMount({
		// The free-game trigger: the charge hits him first, then he celebrates.
		// 1.7 s + 1.2 s sits inside the 3 s bell hold.
		mascotChestBeat: () => {
			anticipating = false;
			if (play('shock', { force: true, then: () => play('cheer', { force: true }) })) say('zap');
		},
		mascotThrow: () => { play('throw'); },
		mascotGoggleTease: () => { /* A reaction never exposes the book outcome before reels stop. */ },
		// The Volt Meter is turning: point at it, then keep the pose alive until the
		// charge flies (soundWheel scarabFly) instead of freezing on one frame.
		mascotWheelLook: () => {
			play('point', { then: () => { if (play('pointLoop')) after = setTimeout(idle, 15000); } });
		},
		mascotWheelCheer: () => { /* answered by fgWheelImpact, which knows the value */ },
		fgWheelImpact: ({ value }) => {
			if (value >= 16) {
				if (play('jolt', { then: () => { if (play('laugh')) say('laugh'); } })) say('zap');
			} else if (value >= 12) {
				if (play('laugh')) say('laugh');
			} else if (animationName === 'pointLoop' || animationName === 'point') play('nod');
		},
		mascotSunThrow: sunThrow,
		soundWheel: ({ cue }) => {
			if (cue === 'scarabFly' && (animationName === 'pointLoop' || animationName === 'point')) idle();
		},
		soundReelTensionStart: () => {
			anticipating = true;
			play('drumroll', { then: () => { if (anticipating) play('anticipate'); else idle(); } });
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
			if (audible) onWin(wins.reduce((sum, line) => sum + line.win, 0));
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
			if (animationName === 'dance' || animationName === 'dance2') play('bow', { force: true });
		},
	});

	onMount(() => {
		mounted = true;
		nextBreak = Date.now() + between(9000, 14000);
		const hello = setTimeout(() => { if (play('wave')) say('wave'); }, 1200);
		const ticker = setInterval(() => {
			if (animationName !== 'idle' || Date.now() < nextBreak) return;
			// Nobody has spun for a while: he gets bored rather than fidgety.
			play(Date.now() - lastSpin > 45000 ? boredBreak() : idleBreak());
		}, 500);
		return () => { clearTimeout(hello); clearInterval(ticker); };
	});
	onDestroy(() => {
		mounted = false;
		clearTimeout(after);
		released();
		context.stateGame.mascotThrowOrigin = null;
	});

	const onSpineEvent = (name: string) => {
		if (name === 'release') released();
		else if (name === 'takeoff') say('cheer');
		else if (name === 'land') { landings += 1; say('land'); }
		else if (name === 'clap') say('clap');
		else if (name === 'face_idle') faceEvent = null;
		else if (name.startsWith('face_')) faceEvent = name.slice(5) as MascotExpression;
	};
</script>

{#if placement}
	<MummyGround layer="shadow" x={placement.x} y={placement.y} scale={placement.scale} zIndex={-1} />
	<LandDust trigger={landings} x={placement.x} y={placement.y} width={placement.scale * 700} tint={0xe2c79a} zIndex={-1} />
	<MummySwirl half="back" active={animationName === 'anticipate'} x={placement.x} y={placement.y} scale={placement.scale} zIndex={-1} />
	<SpineProvider key="gbMonkey" x={placement.x} y={placement.y} scale={placement.scale} zIndex={-1}>
		<MummyFace {animationName} {expression} />
		<MummyCharacterFx {animationName} />
		<!-- The loose bandages: Blender cloth baked against THIS body move (tools/blender-fx/cloth), so they lag,
		     whip and settle with it; crossfaded as the move changes. bandage_flow is the fallback. -->
		<SpineTrack trackIndex={1} animationName={flowName} {loop} mixDuration={Math.max(0.2, mixFor(animationName))} />
		<SpineTrack
			trackIndex={0}
			{animationName}
			{loop}
			mixDuration={mixFor(animationName)}
			listener={{ event: (_entry, event) => onSpineEvent(event.data.name) }}
		/>
	</SpineProvider>
	<MummyGround layer="haze" x={placement.x} y={placement.y} scale={placement.scale} zIndex={-1} />
	<MummySwirl half="front" active={animationName === 'anticipate'} x={placement.x} y={placement.y} scale={placement.scale} zIndex={-1} />
{/if}
