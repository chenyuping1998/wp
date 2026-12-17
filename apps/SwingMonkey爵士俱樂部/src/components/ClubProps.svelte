<script lang="ts">
	/**
	 * THE CLUB PLAYS ALONG (2026-12-12, "需要強烈動態感的配件").
	 *
	 * The redrawn rubber-hose backdrop (design/背景動態_20261212) comes as a
	 * clean plate plus every prop that moves, cut on the same 1920x1080 canvas;
	 * pack_club.py bakes the still ones into bg_base / bg_feature and puts the
	 * rest, with the band and mirror-ball cels, in clubProps/club_<v>.webp.
	 *
	 * Everything keeps the band's beat (musicClock) and has three gears:
	 *
	 *   quiet  the mirror ball turns slowly, the fan idles, the cone gives the
	 *          downbeat a nudge; the drum kit plays a short idle lick now and
	 *          then, the neon flickers once in a long while
	 *   win    the band plays a bar (15 cels), the notes on the sign light one
	 *          per beat, the ball swings on its chain, the follow-spot swings
	 *          onto the board, the cone pumps every beat
	 *   big    (a big-win tier, or free spins arriving) the band loops its
	 *          16-cel chorus, the fan spins flat out, the ball swings hard and
	 *          spins fast, the sign chases on the half beat and blinks on the
	 *          bar, the cocktail glass hops and its drink sloshes
	 *
	 * Cartoon rule: nothing wobbles all the time. Turning things turn; the rest
	 * hit on the beat and settle back.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContext } from '../game/context';
	import { beatMs, beatsHeard } from '../game/musicClock';
	import data from '../game/clubProps.json';

	type Props = {
		/** the backdrop sprite's box this frame */
		x: number;
		y: number;
		width: number;
		height: number;
		feature?: boolean;
		/** the loading screen: no game events, just the quiet gear */
		still?: boolean;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const context = getContext();

	type Variant = (typeof data.variants)['base'];
	const variant: Variant = data.variants[props.feature ? 'feature' : 'base'];
	const atlasKey = props.feature ? 'clubFeature' : 'clubBase';
	const P = data.pivots;

	// ── gears ────────────────────────────────────────────────────────────────
	const WIN_HOLD_MS = 2600;
	let winUntil = -Infinity;
	let bigOn = false;
	let bigUntil = -Infinity;
	let bandWinAt = -Infinity;
	const win = () => {
		winUntil = performance.now() + WIN_HOLD_MS;
		bandWinAt = performance.now();
	};
	const big = (ms = 0) => {
		if (ms) bigUntil = Math.max(bigUntil, performance.now() + ms);
		else bigOn = true;
	};
	if (!props.still) {
		context.eventEmitter.subscribeOnMount({
			winLinesShow: ({ audible, wins }) => { if (audible && wins.length) win(); },
			backgroundWin: ({ amount }) => { if (amount > 0) win(); },
			winUpdate: ({ winLevelData }) => { if (winLevelData?.type === 'big') big(); },
			winHide: () => { bigOn = false; },
			freeSpinIntroShow: () => big(4200),
			soundSpinCut: () => { winUntil = -Infinity; bigOn = false; bigUntil = -Infinity; },
		});
	}

	// ── the stage graph ──────────────────────────────────────────────────────
	const root = new Container({ label: `club props ${props.feature ? 'feature' : 'base'}`, eventMode: 'none' });
	const frameTex = new Map<string, Texture>();

	$effect(() => {
		root.position.set(props.x, props.y);
		root.scale.set(props.width / data.canvas[0], props.height / data.canvas[1]);
	});

	onMount(() => {
		const atlas = app.stateApp.loadedAssets?.[atlasKey] as Texture | undefined;
		if (!atlas) return;
		const tex = (name: string) => {
			let t = frameTex.get(name);
			if (!t) {
				const [x, y, w, h] = (variant.frames as Record<string, number[]>)[name];
				t = new Texture({ source: atlas.source, frame: new Rectangle(x, y, w, h) });
				frameTex.set(name, t);
			}
			return t;
		};
		const layers = variant.layers as Record<string, number[]>;
		/** a prop on its own pivot (plate px); its art stays exactly where it was drawn */
		const piece = (name: string, pivot?: number[], into: Container = root) => {
			const s = new Sprite(tex(name));
			const [lx, ly] = layers[name];
			const [px, py] = pivot ?? [lx + s.width / 2, ly + s.height / 2];
			s.pivot.set(px - lx, py - ly);
			s.position.set(px, py);
			into.addChild(s);
			return s;
		};

		// back to front, as drawn
		const band = new Sprite();
		band.position.set(variant.cels.band_idle.x, variant.cels.band_idle.y);
		root.addChild(band);
		const speaker = piece('speaker', [
			layers.speaker[0] + tex('speaker').width / 2,
			layers.speaker[1] + tex('speaker').height,
		]);
		const cone = piece('speaker_cone', P.speaker_cone);
		piece('table_lamp_shade');
		const drink = new Container();
		root.addChild(drink);
		const glass = piece('table_glass', undefined, drink);
		const liquid = piece('table_liquid', undefined, drink);
		const hanger = new Container();
		hanger.pivot.set(P.mirrorball_hanger[0], P.mirrorball_hanger[1]);
		hanger.position.set(P.mirrorball_hanger[0], P.mirrorball_hanger[1]);
		root.addChild(hanger);
		piece('mirror_chain', undefined, hanger);
		const ball = new Sprite();
		ball.position.set(variant.cels.mirrorball.x, variant.cels.mirrorball.y);
		hanger.addChild(ball);
		const blades = piece('fan_blades', P.fan);
		piece('fan_motor');
		const spot = piece('spot_head', P.followspot);
		piece('neon_off');
		const neon = ['neon_sax', 'neon_note1', 'neon_note2', 'neon_note3'].map((n) => piece(n));

		const cels = (mode: keyof Variant['cels']) => variant.cels[mode].frames.map(tex);
		const idleCels = cels('band_idle');
		const winCels = cels('band_win');
		const bigCels = cels('band_big');
		const ballCels = cels('mirrorball');
		band.texture = idleCels[0];
		ball.texture = ballCels[0];
		parent.addToParent(root);

		// ── the clock ────────────────────────────────────────────────────────
		const started = performance.now();
		let last = started;
		let gear = 0; // 0 quiet .. 1 win .. 2 big, eased
		let fanAngle = 0;
		let fanSpeed = 1.2;
		let ballPhase = 0;
		let lastBeat = -1;
		let swingKick = 0; // the ball's swing, kicked on the beat
		let hopAt = -Infinity;
		let nextIdleLick = started + 5000 + Math.random() * 6000;
		let idleLickAt = -Infinity;
		let nextFlicker = started + 9000 + Math.random() * 6000;
		let flickerAt = -Infinity;
		let flickerSeg = 0;
		let spotFrom = 0;
		let spotTo = 0;
		let spotAt = started;

		const tick = () => {
			const now = performance.now();
			const dt = Math.min(0.1, (now - last) / 1000);
			last = now;
			const isBig = bigOn || now < bigUntil;
			const isWin = now < winUntil;
			const want = isBig ? 2 : isWin ? 1 : 0;
			gear += (want - gear) * (1 - Math.exp(-dt / (want > gear ? 0.12 : 0.7)));

			// the beat: the band's clock while it plays, a steady 128 when it does not
			const heard = beatsHeard();
			const beats = heard >= 0 ? heard : (now - started) / beatMs();
			const inBeat = beats - Math.floor(beats);
			const strong = Math.floor(beats) % 2 === 0;
			const hit = Math.exp(-inBeat * 7); // 1 on the beat, gone by its end
			const newBeat = Math.floor(beats) !== lastBeat;
			lastBeat = Math.floor(beats);

			// fan: idles, spins flat out on a big win
			const fanWant = 1.2 + 5 * Math.min(1, gear) + 14 * Math.max(0, gear - 1);
			fanSpeed += (fanWant - fanSpeed) * (1 - Math.exp(-dt / 0.45));
			fanAngle = (fanAngle + fanSpeed * dt) % (Math.PI * 2);
			blades.rotation = fanAngle;

			// speaker: the cone pumps, the cabinet squashes on the big ones
			const pump = hit * (strong ? 1 : 0.55);
			const coneAmp = 0.04 + 0.08 * Math.min(1, gear) + 0.1 * Math.max(0, gear - 1);
			cone.scale.set(1 + coneAmp * pump);
			const squash = 0.035 * Math.max(0, gear - 0.5) * pump;
			speaker.scale.set(1 + squash * 0.6, 1 - squash);

			// mirror ball: turns all the time; swings on its chain when the room plays
			ballPhase += dt * (5 + 7 * Math.min(1, gear) + 10 * Math.max(0, gear - 1));
			ball.texture = ballCels[Math.floor(ballPhase) % ballCels.length];
			if (newBeat && gear > 0.3) swingKick = Math.min(0.2, swingKick + 0.035 * gear);
			swingKick *= Math.exp(-dt / 1.1);
			hanger.rotation = swingKick * Math.sin((beats * Math.PI) / 1);

			// follow-spot: a slow pan now and then; onto the board on a win; sweeps on a big one
			if (gear < 0.5) {
				if (now - spotAt > 7000) {
					spotFrom = spot.rotation;
					spotTo = (Math.random() - 0.5) * 0.16;
					spotAt = now;
				}
				const u = Math.min(1, (now - spotAt) / 1400);
				spot.rotation = spotFrom + (spotTo - spotFrom) * (u * u * (3 - 2 * u));
			} else {
				const aim = -0.18 * Math.min(1, gear);
				const sweep = 0.26 * Math.max(0, gear - 1) * Math.sin(beats * Math.PI);
				spot.rotation += (aim + sweep + 0.05 * hit * Math.min(1, gear) - spot.rotation) * (1 - Math.exp(-dt / 0.09));
				spotFrom = spotTo = spot.rotation;
				spotAt = now;
			}

			// neon: lit; flickers once in a while; chases the beat when the room plays
			let lit = [1, 1, 1, 1];
			if (gear >= 1.5) {
				const half = Math.floor(beats * 2);
				lit = [1, ...[0, 1, 2].map((i) => (half % 4 === i || half % 4 === 3 ? 1 : 0))];
				if (Math.floor(beats) % 4 === 0 && inBeat < 0.12) lit = [0, 0, 0, 0];
			} else if (gear >= 0.5) {
				// one more note per beat; the bar's downbeat has them all
				const b = Math.floor(beats) % 4;
				lit = [1, ...[1, 2, 3].map((i) => (b === 0 || i <= b ? 1 : 0))];
			} else {
				if (now > nextFlicker) {
					flickerAt = now;
					flickerSeg = Math.floor(Math.random() * 4);
					nextFlicker = now + 9000 + Math.random() * 8000;
				}
				const f = now - flickerAt;
				if (f < 260 && (f < 60 || (f > 120 && f < 170))) lit[flickerSeg] = 0;
			}
			neon.forEach((s, i) => { s.visible = lit[i] > 0; });

			// the cocktail: hops on the strong beats of a big win, the drink sloshes
			if (newBeat && strong && gear > 1.4) hopAt = now;
			const hopT = (now - hopAt) / 1000;
			const hop = hopT < 0.22 ? Math.sin((Math.PI * hopT) / 0.22) : 0;
			drink.y = -9 * hop;
			liquid.rotation = hopT < 1.2 ? 0.22 * Math.exp(-hopT * 3.5) * Math.sin(hopT * 22) : 0;

			// the band: a bar on a win, the chorus on a big one, a lick now and then
			if (gear >= 1.5) {
				band.texture = bigCels[Math.floor(beats * 4) % bigCels.length];
			} else if (now - bandWinAt < winCels.length * 72) {
				band.texture = winCels[Math.floor((now - bandWinAt) / 72)];
			} else {
				if (now > nextIdleLick && !props.still) {
					idleLickAt = now;
					nextIdleLick = now + 9000 + Math.random() * 7000;
				}
				const k = Math.floor((now - idleLickAt) / 110);
				band.texture = k >= 0 && k < idleCels.length ? idleCels[k] : idleCels[0];
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		tick();
		ticker.add(tick);
		return () => {
			ticker.remove(tick);
			root.destroy({ children: true });
			for (const t of frameTex.values()) t.destroy(false);
		};
	});
</script>
