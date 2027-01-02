<script lang="ts">
	// The gunslinger beside the board. Every shot the board shows is hers: she draws so that the barrel is level as the
	// book's first shot breaks, kicks once per poster (or per nail), then holsters. Wins get a gun in the air, a big
	// win keeps it there. Smaller things get smaller answers (a nod, a bounce on the beat); while a last reel is still
	// turning she leans toward it, and lets go when it stops. Between rounds she sways, looks along the reels, throws her
	// hair, and now and then gives you a sly look or tips the barrel up to let the smoke out. The hand on the hip stays there. When she speaks, her mouth and head go with it.
	// One clip into the next, breath, recoil and hair are castMotion.ts; `mix` here is how long a clip takes to take her over.
	import { Container, Graphics, SpineProvider, SpineTrack, Sprite } from 'pixi-svelte';
	import { onDestroy, onMount, untrack } from 'svelte';
	import HostessMotion from './HostessMotion.svelte';
	import HostessPropFx from './HostessPropFx.svelte';
	import HostessVoice from './HostessVoice.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { canOpenHostessPick, openHostessPick } from '../game/hostessPlay.svelte';
	import { getContext } from '../game/context';
	import type { CastMotion } from '../game/castMotion';
	import { musicClock } from '../game/musicClock';
	import { CAST, CLIP_MS, EXPORT_SCALE, SKELETON_HEIGHT, castPlacement, sideArea, type CastClip } from '../game/castRig';

	const props: { entryLight?: number } = $props();
	const context = getContext();

	const canChoose = $derived(canOpenHostessPick(context.stateXstateDerived.isIdle()));
	const choose = () => {
		if (openHostessPick(context.stateXstateDerived.isIdle())) {
			context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		}
	};

	const who = $derived(context.stateGame.hostess);
	const rig = $derived(CAST[who]);
	const torsoHit = $derived(rig.hit.map((point, i) => (point - (i % 2 === 0 ? rig.origin.x : rig.origin.y)) * EXPORT_SCALE));

	// Right of the board, hat under the top edge, the bet bar in front of her thighs.
	const placement = $derived.by(() => {
		const area = sideArea(context.stateLayoutDerived.mainLayout(), context.stateGameDerived.boardLayout());
		return area && castPlacement(rig, area);
	});

	let clip = $state.raw<{ name: CastClip; loop: boolean; speed: number; mix: number }>({ name: 'idle', loop: true, speed: 1, mix: 0.6 });
	let motion: CastMotion | undefined;
	const talk = { open: 0, wide: 0 };
	// 0 = idle, 1 = a small move with both hands at rest (anything bigger may cut in), 2 = drawing, firing, gun up
	let busy: 0 | 1 | 2 = 0, celebrating = false;
	/** leaning toward a reel that is still turning */
	let waiting = false;
	const SMALL: readonly CastClip[] = ['watch', 'nod', 'ease', 'glance', 'toss', 'cheer'];
	let timers: ReturnType<typeof setTimeout>[] = [];
	let restless: ReturnType<typeof setTimeout> | undefined;

	const clear = () => { timers.forEach(clearTimeout); timers = []; };
	const later = (ms: number, run: () => void) => { timers.push(setTimeout(run, Math.max(0, ms))); };
	let shownAt = 0;
	const show = (name: CastClip, { loop = false, speed = 1, mix = 0.3 } = {}) => { clip = { name, loop, speed, mix }; shownAt = performance.now(); };

	function idle() {
		clear();
		busy = 0;
		show('idle', { loop: true, mix: 0.6 });
	}
	/** one clip, then `next` (idle unless told otherwise) */
	function once(name: CastClip, { speed = 1, mix = 0.3, next = idle }: { speed?: number; mix?: number; next?: () => void } = {}) {
		clear();
		waiting = false;
		busy = SMALL.includes(name) ? 1 : 2;
		show(name, { speed, mix });
		later(CLIP_MS[who][name] / speed, next);
	}
	// where her gun goes off in the clips that fire into the air (build_cast.py); the clip's speed is trimmed so that it
	// does so on the music
	const WIN_SHOT_MS = 860, BIGWIN_SHOT_MS = 300, BIGWIN_BETWEEN_MS = 1200;
	const answer = (name: 'win' | 'flirt' | 'blow', stayUp = false) => {
		if (busy === 2 || celebrating) return false;
		const now = performance.now();
		once(name, { mix: 0.42, speed: name === 'win' ? Math.min(1.2, WIN_SHOT_MS / (musicClock.nextAt(0.5, now + 730) - now)) : 1 });
		// a big win is on its way: her arm stays up until it is there
		if (stayUp) {
			clear();
			later(1600 / clip.speed, () => show('hold', { loop: true, mix: 0.5 }));
			later(7000, () => once('lower', { mix: 0.45 }));
		}
		return true;
	};
	/** a small move; `over`: also when another small one is still on */
	function small(name: 'nod' | 'ease' | 'glance' | 'toss' | 'cheer', { over = false, next = idle }: { over?: boolean; next?: () => void } = {}) {
		if (busy === 2 || (busy === 1 && !over) || celebrating) return false;
		const beat = musicClock.beat();
		if (name !== 'cheer' || beat === null) { once(name, { mix: 0.5, next }); return true; }
		// her two bounces (.3 s and .8 s into the clip) go on two beats
		const speed = Math.max(0.78, Math.min(1.2, 0.5 / beat)), now = performance.now();
		const start = musicClock.nextAt(0.5, now + 300 / speed) - 300 / speed;
		clear();
		busy = 1;
		later(start - now, () => once('cheer', { mix: 0.36, speed, next }));
		return true;
	}

	// the last reel is still turning: she leans in, and lets go of it when it stops
	const teased = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating));
	const scattersShown = () => context.stateGame.board.reduce((sum, reel) =>
		sum + reel.reelState.symbols.slice(1, -1).filter((symbol) => symbol.rawSymbol.name === 'S').length, 0);
	function lean() {
		if (busy === 2 || celebrating) return;
		clear();
		busy = 1;
		waiting = true;
		show('watch', { loop: true, mix: 0.6 });
		later(9000, settle); // a skipped round must not leave her leaning
	}
	function settle() {
		if (!waiting) return;
		waiting = false;
		if (busy === 2 || celebrating) return;
		if (scattersShown() >= 3) answer('win');
		else small('ease', { over: true });
	}
	$effect(() => {
		if (!teased) return;
		untrack(() => {
			lean();
			if (Math.random() < 0.6) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'teaseDialogue', delay: 0.25 });
		});
		return () => untrack(() => { later(140, settle); });
	});

	// a cast starts: she draws, level exactly on the release
	$effect(() => {
		const cast = bloomBoard.cast;
		if (!cast) return;
		untrack(() => {
			clear();
			busy = 2;
			waiting = false;
			show('draw', { speed: cast.speed, mix: 0.34 / cast.speed });
			// level: she holds the aim, breathing; the shots are laid over it
			later(CLIP_MS[who].draw / cast.speed - 15, () => show('aim', { loop: true }));
			// a cast that never fires (skipped) must not leave her standing with the gun out
			later(3000, () => once('holster'));
		});
	});
	// the release: one kick per poster shot / nailed; the handlers write those times right after it
	$effect(() => {
		if (bloomBoard.cast?.releaseAt == null) return;
		untrack(() => {
			clear();
			if (clip.name !== 'aim') show('aim', { loop: true, mix: 0.12 });
			motion?.kick();
			later(0, () => {
				const now = performance.now();
				const times = (bloomBoard.collect?.posters.map((p) => p.hitAt) ?? bloomBoard.nails.map((n) => n.at)).slice(1);
				let last = now;
				for (const at of times) {
					if (at - last < 85) continue;
					last = at;
					motion?.kick(at);
				}
				// every stamp on the plate is one more bullet of hers: she keeps her aim through the count, and only then puts up
				const collect = bloomBoard.collect;
				for (const at of collect ? (collect.steps.length ? collect.steps.map((s) => s.at) : [collect.sealAt]) : []) {
					last = at;
					motion?.kick(at);
				}
				later(last - now + (collect ? 430 : 900), () => {
					// (after nails she waits a little longer: the next shot may follow, and down and straight up again looks nervous)
					// the gun clicks home on a sixteenth: the move is stretched or hurried a little to make it
					const click = CLIP_MS[who].holster - 220, from = performance.now(), at = musicClock.nextAt(0.25, from + click / 1.15);
					once('holster', { mix: 0.3, speed: Math.max(0.8, Math.min(1.15, click / (at - from))) });
					context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'holster', at });
				});
			});
		});
	});

	$effect(() => {
		const p = placement;
		context.stateGame.mascotThrowOrigin = p
			? { x: p.x + (rig.hand.x - rig.origin.x) * EXPORT_SCALE * p.scale, y: p.y + (rig.hand.y - rig.origin.y) * EXPORT_SCALE * p.scale }
			: null;
	});

	onMount(() => {
		// two small things, then a big one; never the same twice running
		let turn = 0, before = '';
		const plan = () => {
			restless = setTimeout(() => {
				if (!busy && !document.hidden && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
					const pool = (turn % 3 === 2 ? ['flirt', 'flirt', 'blow'] : ['glance', 'toss', 'nod']).filter((name) => name !== before);
					const name = (pool[Math.floor(Math.random() * pool.length)] ?? 'flirt') as 'flirt' | 'blow' | 'glance' | 'toss' | 'nod';
					if (name === 'flirt' || name === 'blow' ? answer(name) : small(name)) { turn++; before = name; }
				}
				plan();
			}, 7500 + Math.random() * 6500);
		};
		plan();
	});

	context.eventEmitter.subscribeOnMount({
		// two Scatters held, the other reels go again: a nod on the lock, then she watches them
		mascotChestBeat: () => {
			small('nod', { over: true, next: lean });
		},
		// every reel is down, teased or not
		soundScatterCounterClear: () => { later(140, settle); },
		// a round starts: now and then she looks along the reels with you
		soundBloom: ({ cue }) => {
			if ((cue === 'spinChatter' || cue === 'featureChatter') && Math.random() < 0.3) small('glance');
			else if (cue === 'cylinderUp') small('cheer', { over: true });
		},
		// an older wheel throw still awaits this; she answers with her win move and lets it go at once
		mascotSunThrow: () => { answer('win'); },
		winLinesShow: ({ wins, audible, big: plaque }) => {
			// the idle replay of the last win lines re-broadcasts without `audible`: ignore it
			if (!audible) return;
			const total = wins.reduce((sum, line) => sum + line.win, 0); // hundredths of the bet
			const big = plaque || total >= 200;
			if (big ? answer('win', plaque) : small(total >= 60 ? 'cheer' : 'nod', { over: true })) {
				if (big) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'hostessWin', at: musicClock.nextAt(0.5, performance.now() + 120) });
				if (total >= 500 || (total >= 100 && Math.random() < 0.35)) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'niceDialogue', delay: 0.55 });
			}
		},
		soundLoop: ({ name, at }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = true;
			waiting = false;
			// already up there from the win just before: she keeps it up instead of bringing it down and round again
			const now = performance.now(), upAt = clip.name === 'hold' ? now : shownAt + CLIP_MS[who].raise / clip.speed;
			const up = clip.name === 'hold' || (clip.name === 'win' && now < shownAt + 2150 / clip.speed);
			if (!bloomBoard.offStage) {
				if (!up) context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'gunUp', at: musicClock.nextAt(0.25, now + 220) });
				// over the tail of the brass, not on its hit
				context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'bigDialogue', delay: Math.max(0, (at ?? performance.now()) - performance.now()) / 1000 + 1.5 });
			}
			// two shots a loop, two beats apart, the first on the earliest beat her arm can make
			const beat = (musicClock.beat() ?? 0.6) * 1000, speed = Math.max(0.8, Math.min(1.35, BIGWIN_BETWEEN_MS / (2 * beat)));
			const lead = BIGWIN_SHOT_MS / speed;
			const start = musicClock.nextAt(1, Math.max((up ? Math.max(now, upAt) + 120 : now + 640) + lead, (at ?? now) + beat)) - lead;
			const shooting = () => show('bigwin', { loop: true, mix: 0.4, speed });
			if (up) {
				clear();
				busy = 2;
				if (clip.name !== 'hold') later(upAt - now, () => show('hold', { loop: true, mix: 0.5 }));
				later(start - now, shooting);
				return;
			}
			once('raise', { mix: 0.36, speed: Math.min(1.3, CLIP_MS[who].raise / (start - now)), next: shooting });
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop' || !celebrating) return;
			celebrating = false;
			once('lower', { mix: 0.45 });
		},
	});

	onDestroy(() => {
		clear();
		clearTimeout(restless);
		context.stateGame.mascotThrowOrigin = null;
	});
</script>

{#if placement}
	<Container x={placement.x} y={placement.y} scale={placement.scale} visible={!bloomBoard.offStage}>
		{#key rig.key}
			<SpineProvider key={rig.key}>
				<HostessMotion hostess={who} mix={clip.mix} {talk} onready={(ready) => { motion = ready; }} />
				<!-- Spine itself cuts; HostessMotion makes the change -->
				<SpineTrack trackIndex={0} animationName={clip.name} loop={clip.loop} timeScale={clip.speed} mixDuration={0.000001} />
				<HostessPropFx {placement} hostess={who} />
				<HostessVoice {talk} />
			</SpineProvider>
		{/key}
		{#if props.entryLight}
			<Sprite key="bloomGlow" anchor={.5} x={20} y={-SKELETON_HEIGHT * .68}
				width={465} height={SKELETON_HEIGHT * .88} rotation={.24}
				tint={0xffdcae} blendMode="add" alpha={props.entryLight * .33} eventMode="none" />
		{/if}
		{#if canChoose}
			<Graphics eventMode="static" cursor="pointer" onpointertap={choose} draw={(g) => {
				g.clear();
				g.poly(torsoHit).fill({ color: 0x000000, alpha: .001 });
			}} />
		{/if}
	</Container>
{/if}
