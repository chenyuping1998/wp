<script lang="ts">
	/**
	 * HE SWAYS WITH THE BAND (2026-11-06, adapted from Go Bananeon).
	 *
	 * jazzIdle (4.8 s / 6 s) and jazzGroove (the conducting phrase, authored on a
	 * 0.58 s beat) used to run at their own speed and whatever phase they started
	 * in, so the bandleader conducted a tempo the band was not playing. This is a
	 * small phase-locked loop on track 0:
	 *
	 *   - jazzIdle is stretched to a whole, even number of the band's beats and
	 *     its loop is kept on the bar: the breath and the arm sway turn over with
	 *     the music instead of against it;
	 *   - jazzGroove runs at the band's tempo with each downstroke (the peak of
	 *     its authored beat) on a heard beat.
	 *
	 * The idle loop can take its bar phase during mix-in. A conducting phrase
	 * always starts on its first pose, so it keeps the wind-up and first step.
	 * Changes in playback speed are eased as the band and pose fall into phase.
	 */
	import { getContextSpine } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { beatsHeard, musicBpm } from '../game/musicClock';

	const spine = getContextSpine();

	/** jazzGroove's authored beat (design/build_jazz_performance.mjs) and where its stroke peaks */
	const GROOVE_BEAT = 0.58;
	const GROOVE_PEAK = GROOVE_BEAT / 4;
	/** the tap dancer's acts are written on whole beats of the free game (design/build_dancer_acts.mjs) */
	const ACT_BEAT = 0.375;
	const ACTS = ['cheer', 'jazzFinale', 'tada', 'conduct', 'nod', 'jazzListen'];
	const { dancer = false }: { dancer?: boolean } = $props();
	const GAIN = 1.2; // speed correction per second of phase error
	const MAX_NUDGE = 0.25;
	const SPEED_EASE_SECONDS = 0.10;

	const seated = new WeakSet<object>();
	const wrap = (v: number, span: number) => ((v % span) + span) % span;

	const lock = (dt: number) => {
		const entry = spine.state.tracks[0];
		const name = entry?.animation?.name;
		const act = dancer && !!name && ACTS.includes(name);
		if (!entry || (name !== 'jazzIdle' && name !== 'jazzGroove' && !act)) return;
		const blend = 1 - Math.exp(-dt / SPEED_EASE_SECONDS);
		const beats = beatsHeard();
		if (beats < 0) {
			entry.timeScale += (1 - entry.timeScale) * blend;
			return;
		}
		const beatS = 60 / musicBpm();
		let tempo: number, span: number, want: number;
		if (name === 'jazzIdle') {
			const length = entry.animation!.duration;
			const n = Math.max(4, 2 * Math.round(length / beatS / 2));
			tempo = length / (n * beatS);
			span = length;
			want = (wrap(beats, n) / n) * length;
		} else if (act) {
			// an act has to be on the beat by its first accent, one beat in: it may hurry or wait harder than a loop
			tempo = ACT_BEAT / beatS;
			span = ACT_BEAT;
			want = wrap(beats, 1) * ACT_BEAT;
		} else {
			tempo = GROOVE_BEAT / beatS;
			span = GROOVE_BEAT;
			want = GROOVE_PEAK + wrap(beats, 1) * GROOVE_BEAT;
		}
		if (!seated.has(entry)) {
			seated.add(entry);
			if (name === 'jazzIdle' && entry.mixingFrom && entry.mixTime < Math.min(0.035, entry.mixDuration * 0.25)) {
				entry.trackTime = want;
			}
		}
		const now = wrap(entry.trackTime, span);
		const error = wrap(want - now + span / 2, span) - span / 2;
		const reach = act ? 0.5 : MAX_NUDGE;
		const target = tempo * (1 + Math.max(-reach, Math.min(reach, (act ? 8 : GAIN) * error)));
		entry.timeScale += (target - entry.timeScale) * blend;
	};

	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			lock(Math.min(0.05, Math.max(0, (now - last) / 1000)));
			last = now;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>
