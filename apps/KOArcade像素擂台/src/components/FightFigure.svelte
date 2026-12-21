<script lang="ts">
	import { gameNow, toReal } from '../game/slowmo';
	import { onMount } from 'svelte';
	import { Texture } from 'pixi.js';
	import { BaseSprite, Container, getContextApp } from 'pixi-svelte';

	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import type { FighterId } from '../game/fightRules';
	import { sheetDrawingAt, sheetFrames, type SheetTable } from '../game/heroSheetTables';
	import { FIGHTER_IDLE, FIGHTER_ONCE, FIGHTER_RELEASE, FIGHTER_WATCH, fighterSheetKey, framesTo, type FighterClip } from '../game/fighterSheets';
	import { OPPONENT_TABLES, opponentSheetKey, type OpponentArt, type OpponentClip } from '../game/fighterSheets';

	/**
	 * KO Arcade's fighter and opponent, STAND-INS (2026-12-18): the batch 0 direction sheet (design/cels/ko_batch0.py)
	 * moved by code until the drawn frames (美術需求單 §2-2, §3) arrive. Pixel-art rules (frame-animation
	 * references/pixel-art.md): one art pixel = a whole number of screen pixels, moves in whole art pixels, no
	 * rotation, no non-integer scale; flashes are hard steps.
	 *
	 *   fighter  cue (stateGame.castReaction): idle breath, watch lean, skill (crouch -> lunge at the release, which it
	 *            publishes as stateGame.castSkillRelease so HeroStage launches the punch on it), win hops, sigh.
	 *   opponent hitSeq: knocked back and flashed; koSeq: thrown back, drops and blinks out; enterSeq: slides in.
	 */
	type Props = {
		art: string;
		/** foot centre and foot line, MainContainer px */
		x: number;
		y: number;
		/** the art canvas (square) and its foot row, art px */
		canvas: number;
		foot: number;
		/** on-screen height of the drawn figure (canvas top to foot), MainContainer px; snapped to whole pixels */
		height: number;
		/** MainContainer -> canvas px (the snap is in canvas px) */
		mainScale: number;
		/** +1 the figure moves toward +x when it attacks / is knocked back to -x; -1 mirrored behaviour */
		toward: 1 | -1;
		role: 'fighter' | 'opponent';
		cue?: CastCue;
		cueSeq?: number;
		rate?: number;
		hitSeq?: number;
		hitStrong?: boolean;
		koSeq?: number;
		enterSeq?: number;
		ontap?: () => void;
		/** 12-18: the fighter's drawn sheets (batch 2); without them (or before they load) the stand-in moves by code */
		fighter?: FighterId;
		/** portrait with little room above: win_big plays its low version */
		low?: boolean;
		/** 12-18 batch 3: the opponent's drawn sheets (enter / idle / hit_small / hit_big / ko) */
		opponent?: OpponentArt;
		/** challengers: the same drawings in a stronger colour */
		recolour?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const texture = $derived.by(() => {
		const t = (app.stateApp.loadedAssets?.[props.art] as Texture | undefined) ?? Texture.EMPTY;
		if (t !== Texture.EMPTY) t.source.scaleMode = 'nearest';
		return t;
	});

	// ── 12-18 the drawn fighter: one clip at a time on the brief's hold tables ──────────────────────────
	const sheetOf = (clip: FighterClip) =>
		props.fighter ? ((app.stateApp.loadedAssets?.[fighterSheetKey(props.fighter, clip)] as Texture[] | undefined) ?? []) : [];
	type Play = { clip: FighterClip; table: SheetTable; at: number; loop: boolean; next?: 'idle' | 'watchLoop' };
	const IDLE: Play = { clip: 'idle', table: FIGHTER_IDLE, at: 0, loop: true };
	let play = $state<Play>(IDLE);
	const drawn = $derived(props.role === 'fighter' && sheetOf('idle').length > 0);
	const start = (clip: FighterClip, table: SheetTable, loop = false, next: Play['next'] = 'idle') => {
		const at = gameNow();
		play = { clip, table, at, loop, next };
		const rel = FIGHTER_RELEASE[clip];
		if (rel !== undefined) stateGame.castSkillRelease = toReal(at + (framesTo(table, rel) / 60 / (props.rate ?? 1)) * 1000);
	};
	const onCue = (kind: CastCue) => {
		const watching = play.clip === 'watch' && play.table !== FIGHTER_WATCH.exit;
		switch (kind) {
			case 'watch':
				if (!watching) start('watch', FIGHTER_WATCH.enter, false, 'watchLoop');
				return;
			case 'watchEnd':
				if (watching) start('watch', FIGHTER_WATCH.exit);
				return;
			case 'skill':
			case 'skillCol':
				return start('super_col', FIGHTER_ONCE.super_col);
			case 'skillRow':
				return start('super_row', FIGHTER_ONCE.super_row);
			case 'jab':
				return start('jab', FIGHTER_ONCE.jab);
			case 'finisher':
				return start('finisher', FIGHTER_ONCE.finisher);
			case 'winSmall':
				return start('win_small', FIGHTER_ONCE.win_small);
			case 'winBig':
				return props.low ? start('win_big_low', FIGHTER_ONCE.win_big_low) : start('win_big', FIGHTER_ONCE.win_big);
			case 'sigh':
				return start('sigh', FIGHTER_ONCE.sigh);
			default:
				play = { ...IDLE, at: gameNow() };
		}
	};
	/**
	 * A finished clip hands over to idle (or the watch breath). 12-19: this runs from the frame loop, NOT inside the
	 * `frame` derived — it used to reassign `play` there, which Svelte 5 refuses (state_unsafe_mutation), so the first
	 * clip to end froze the fighter on its last drawing: crouched in the watch pose after the reels, no idle breath,
	 * and no super move on a buy (施工記錄 12-19 #2).
	 */
	const advanceClips = (t: number) => {
		if (drawn) {
			const f = ((t - play.at) / 1000) * 60 * (play.clip === 'idle' ? 1 : (props.rate ?? 1));
			if (!play.loop && f >= sheetFrames(play.table)) {
				if (play.next === 'watchLoop') play = { clip: 'watch', table: FIGHTER_WATCH.loop, at: t, loop: true };
				else play = { ...IDLE, at: t };
			}
		}
		if (oppDrawn) {
			const table = OPPONENT_TABLES[oplay.clip];
			const loop = oplay.clip === 'idle';
			const f = ((t - oplay.at) / 1000) * 60 * (loop ? 1 : (props.rate ?? 1));
			if (!loop && oplay.clip !== 'ko' && f >= sheetFrames(table)) oplay = { clip: 'idle', at: t };
		}
	};
	/** the texture now (pure: a finished one-shot holds its last drawing until advanceClips swaps it) */
	const frame = $derived.by(() => {
		if (!drawn) return null;
		const f = ((now - play.at) / 1000) * 60 * (play.clip === 'idle' ? 1 : (props.rate ?? 1));
		const frames = sheetOf(play.clip);
		const list = frames.length ? frames : sheetOf('idle');
		const at = play.loop ? f : Math.min(f, sheetFrames(play.table) - 1);
		const t = list[sheetDrawingAt(play.table, at, play.loop) % list.length] ?? Texture.EMPTY;
		if (t !== Texture.EMPTY) t.source.scaleMode = 'nearest';
		return t;
	});

	// ── 12-18 the drawn opponent: enter on enterSeq, hit_small / hit_big on hitSeq, ko on koSeq, else idle ────
	const oppSheet = (clip: OpponentClip) =>
		props.opponent ? ((app.stateApp.loadedAssets?.[opponentSheetKey(props.opponent, clip)] as Texture[] | undefined) ?? []) : [];
	const oppDrawn = $derived(props.role === 'opponent' && oppSheet('idle').length > 0);
	let oplay = $state<{ clip: OpponentClip; at: number }>({ clip: 'idle', at: 0 });
	const oppStart = (clip: OpponentClip) => (oplay = { clip, at: gameNow() });
	/** ms the ko clip takes at this rate (then the figure blinks out) */
	const koMs = $derived(((OPPONENT_TABLES.ko.holds.reduce((a, b) => a + b, 0) / 60) * 1000) / (props.rate ?? 1));
	const oppFrame = $derived.by(() => {
		if (!oppDrawn) return null;
		const table = OPPONENT_TABLES[oplay.clip];
		const loop = oplay.clip === 'idle';
		const f = Math.min(((now - oplay.at) / 1000) * 60 * (loop ? 1 : (props.rate ?? 1)), loop ? Infinity : sheetFrames(table) - 1);
		const list = oppSheet(oplay.clip).length ? oppSheet(oplay.clip) : oppSheet('idle');
		const i = oplay.clip === 'ko' ? Math.min(list.length - 1, sheetDrawingAt(table, Math.min(f, sheetFrames(table) - 1), false)) : sheetDrawingAt(table, f, loop);
		const t = list[i % list.length] ?? Texture.EMPTY;
		if (t !== Texture.EMPTY) t.source.scaleMode = 'nearest';
		return t;
	});

	/** one art px in MainContainer px, a whole number of canvas px */
	const px = $derived.by(() => {
		const raw = (props.height / props.foot) * props.mainScale;
		return Math.max(1, Math.floor(raw)) / props.mainScale;
	});

	let now = $state(gameNow());
	onMount(() => {
		let id = 0;
		const loop = () => {
			now = gameNow();
			advanceClips(now);
			id = requestAnimationFrame(loop);
		};
		id = requestAnimationFrame(loop);
		return () => cancelAnimationFrame(id);
	});

	// ── when each reaction started ───────────────────────────────────────────
	let cueAt = 0;
	let cueKind: CastCue = 'idle';
	let hitAt = -1e9;
	let koAt = -1e9;
	let enterAt = -1e9;
	let lastCue = -1;
	let lastHit = -1;
	let lastKo = -1;
	let lastEnter = -1;
	/** skill: crouch until the release, then the lunge */
	const RELEASE_MS = 300;
	$effect(() => {
		const seq = props.cueSeq ?? 0;
		if (seq === lastCue) return;
		const first = lastCue < 0;
		lastCue = seq;
		if (first) return;
		cueKind = props.cue ?? 'idle';
		cueAt = gameNow();
		if (drawn) onCue(cueKind);
		else if (props.role === 'fighter' && (cueKind === 'skill' || cueKind === 'skillCol' || cueKind === 'skillRow' || cueKind === 'jab' || cueKind === 'finisher'))
			stateGame.castSkillRelease = toReal(cueAt + RELEASE_MS / (props.rate ?? 1));
	});
	$effect(() => {
		const h = props.hitSeq ?? 0;
		if (h !== lastHit) {
			if (lastHit >= 0) {
				hitAt = gameNow();
				if (props.role === 'opponent') oppStart(props.hitStrong ? 'hit_big' : 'hit_small');
			}
			lastHit = h;
		}
		const k = props.koSeq ?? 0;
		if (k !== lastKo) {
			if (lastKo >= 0) {
				koAt = gameNow();
				if (props.role === 'opponent') oppStart('ko');
			}
			lastKo = k;
		}
		const e = props.enterSeq ?? 0;
		if (e !== lastEnter) {
			// the first entrance too: the opponent figure mounts with the fight
			enterAt = gameNow();
			if (props.role === 'opponent') oppStart('enter');
			lastEnter = e;
		}
	});

	/** offset (art px), tint, alpha now */
	const pose = $derived.by(() => {
		const r = props.rate ?? 1;
		let dx = 0;
		let dy = 0;
		let tint = 0xffffff;
		let alpha = 1;
		const t = (now - cueAt) * r;
		if (oppDrawn) {
			// the drawings carry the recoil and the fall; code adds the hit flash and the blink-out after the KO
			const h = (now - hitAt) * r;
			if (h < 70 && oplay.clip !== 'ko') tint = 0xff7a7a;
			const k = now - koAt;
			if (koAt > enterAt && k >= 0) {
				if (k < 90) tint = 0xff7a7a;
				const out = k - koMs;
				alpha = out < 300 ? 1 : out < 700 ? 1 - Math.ceil(((out - 300) / 400) * 4) / 4 : 0;
			}
		} else if (drawn) {
			// the drawings carry the acting; only the entry slide stays in code
			if (cueKind === 'enter') dx -= Math.max(0, Math.round(40 * (1 - t / 350)));
		} else if (props.role === 'fighter') {
			// stand-in breath: the chest rises one art px for a beat every 1.2 s
			dy -= Math.floor((now / 600) % 2) === 0 ? 0 : 1;
			if (cueKind === 'watch') dx += Math.min(2, Math.floor(t / 60));
			else if (cueKind === 'skill' || cueKind === 'skillCol' || cueKind === 'skillRow' || cueKind === 'jab' || cueKind === 'finisher') {
				if (t < RELEASE_MS) dx -= Math.min(3, Math.floor(t / 70));
				else if (t < RELEASE_MS + 90) dx += 12;
				else if (t < RELEASE_MS + 400) dx += Math.round(12 * (1 - (t - RELEASE_MS - 90) / 310));
			} else if (cueKind === 'winBig' || cueKind === 'winSmall') {
				const hop = cueKind === 'winBig' ? 10 : 5;
				const period = 380;
				const n = cueKind === 'winBig' ? 2 : 1;
				if (t < period * n) {
					const u = (t % period) / period;
					dy -= Math.round(hop * 4 * u * (1 - u));
				}
			} else if (cueKind === 'sigh') dy += t < 1200 ? 2 : 0;
			else if (cueKind === 'enter') dx -= Math.max(0, Math.round(40 * (1 - t / 350)));
		} else {
			// the opponent stand-in's breath
			dy -= Math.floor((now / 600) % 2) === 0 ? 0 : 1;
			const h = (now - hitAt) * r;
			if (h < 240) {
				const back = props.hitStrong ? 8 : 4;
				dx -= h < 60 ? back : Math.round(back * (1 - (h - 60) / 180));
				if (h < 70) tint = 0xff7a7a;
			}
			const k = (now - koAt) * r;
			const e = (now - enterAt) * r;
			if (k >= 0 && k < 1e8 && koAt > enterAt) {
				// thrown back and up, drops, blinks out in four hard steps
				const u = Math.min(1, k / 700);
				dx -= Math.round(40 * u);
				dy += Math.round(-14 * 4 * Math.min(u, 0.5) * (1 - Math.min(u, 0.5)) + (u > 0.5 ? 20 * (u - 0.5) : 0));
				alpha = k < 700 ? 1 : k < 1100 ? 1 - Math.ceil(((k - 700) / 400) * 4) / 4 : 0;
				tint = k < 90 ? 0xff7a7a : 0xffffff;
			} else if (e < 450) {
				// the next one slides in from behind (the screen edge it stands nearest)
				dx -= Math.round(60 * (1 - e / 450));
			}
		}
		return { dx: dx * props.toward, dy, tint, alpha };
	});
</script>

<Container x={Math.round((props.x + pose.dx * px) * props.mainScale) / props.mainScale} y={Math.round((props.y + pose.dy * px) * props.mainScale) / props.mainScale} alpha={pose.alpha}>
	<BaseSprite
		texture={oppFrame ?? frame ?? texture}
		roundPixels
		anchor={{ x: 0.5, y: props.foot / props.canvas }}
		width={props.canvas * px}
		height={props.canvas * px}
		tint={pose.tint === 0xffffff && props.recolour !== undefined ? props.recolour : pose.tint}
		eventMode={props.ontap ? 'static' : 'auto'}
		cursor={props.ontap ? 'pointer' : 'default'}
		onpointertap={() => props.ontap?.()}
	/>
</Container>
