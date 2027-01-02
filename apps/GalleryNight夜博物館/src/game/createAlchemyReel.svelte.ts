import { REF_TIMING } from './refTiming';
import { reelOvershootMotion } from 'utils-slots';
import _ from 'lodash';
import { Tween } from 'svelte/motion';
import { sineOut, backOut, linear } from 'svelte/easing';

// 11-27 (user: the reels should start with more spring): the first slide winds up harder before it drops —
// svelte's backIn (overshoot 1.70158) pulled the strip back ~10% of the slide; 2.3 pulls ~16%, so the reels
// visibly kick up and snap down into the spin. Turbo still starts linear.
const BACK = 2.3;
const backInStrong = (t: number) => t * t * ((BACK + 1) * t - BACK);

import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { createInterruptible } from 'utils-shared/interruptible';

import type { SpinningReelCreateOptions, SpinningReelSpinOptions, SpinType } from 'utils-slots/src/types';

export type SpinningReelMotion = 'spinning' | 'bouncing' | 'stopped';

/**
 * Extra travel (cells) on the first reel of an ordinary or merging spin (the
 * later reels inherit it through the accumulating padding). With the padding
 * alone the first reel hits 0.61 s after the spin starts on a warm page; the
 * reference hits at 1.0 s (SPEC §2.1). Headless measurements (qa/runs): 0.77 s
 * with 0.16 s of lead, 1.26-1.46 s with 0.39 s (a longer strip also costs CPU
 * there), so 0.25 s is the compromise until the GPU pane confirms it; the
 * first spin after a page load is ~0.4 s slower while the strip textures build.
 */
const LEAD_CELLS = 0.25 * (REF_TIMING.reelSpeed / REF_TIMING.refCell.height);
export type SpinningReelSymbolState = 'static' | 'land' | 'spin';

export function createAlchemyReel<TRawSymbol extends object, TSymbolState extends string>(
	reelOptions: SpinningReelCreateOptions<TRawSymbol, TSymbolState> & {
		heavyLanding?: () => boolean;
		/** 12-25: called once per spin, on the first reel, as every slide is about to start: fix the board's landings on the music */
		planLandings?: () => void;
		/** 12-25: performance.now() at which this reel must be HEARD landing; null keeps v1's own table */
		landingAt?: () => number | null;
		/** 12-25: ms the picture is aimed ahead of that moment (the audio clock closes the gap) */
		aimEarlyMs?: number;
		/**
		 * 12-25: a spin whose result is already here (every free spin) has no pre-spin, so its reels used to be at full
		 * speed in one frame. With this they wind up first: `rampMs` of the same back.in start the press has.
		 */
		coldStart?: () => { rampMs: number; back: number; delayMs: number };
	},
) {
	// reelSymbols
	const createReelSymbol = (reelSymbolOptions: { rawSymbol: TRawSymbol; symbolIndex: number }) => {
		const rawSymbol = reelSymbolOptions.rawSymbol;
		const symbolIndex = reelSymbolOptions.symbolIndex;
		const symbolState = reelOptions.initialSymbolState;
		const symbolY = () => reelY.current + (reelSymbol.symbolIndex + 1.5) * reelOptions.symbolHeight;
		const oncomplete = () => {};

		const reelSymbol = $state({
			id: {},
			rawSymbol,
			symbolIndex,
			symbolState,
			symbolY,
			oncomplete,
		});

		return reelSymbol;
	};

	type ReelSymbol = ReturnType<typeof createReelSymbol>;

	const createReelSymbols: (value: TRawSymbol[]) => ReelSymbol[] = (rawSymbols) => {
		const reelSymbols = rawSymbols.map((rawSymbol, symbolIndex) =>
			createReelSymbol({ rawSymbol, symbolIndex }),
		);

		return reelSymbols;
	};

	const updateAllReelSymbolState = (value: SpinningReelSymbolState) => {
		reelState.symbols.forEach((reelSymbol) => {
			if (value === 'land' && reelSymbol.symbolIndex < 0) return;
			reelSymbol.symbolState = value as TSymbolState;
			if (value === 'land') {
				reelOptions.onSymbolLand({
					rawSymbol: reelSymbol.rawSymbol,
					symbolIndex: reelSymbol.symbolIndex,
				});
			}
		});
	};

	// constants
	const defaultY = -reelOptions.symbolHeight;
	// Padding-inclusive symbols per reel. Fixed for every game that does not pass
	// getReelLength, which is all of them except Margin Call - its feature board
	// grows two rows, and the padding maths below has to follow it or the reel
	// spins a 5-symbol strip into a 7-symbol window.
	//
	// Never call this during creation. A caller's getter typically reads the
	// game's own module-scope state, and reels are built at module scope too - so
	// calling it here can touch that state inside its temporal dead zone and throw
	// a ReferenceError while the module is still being evaluated. That takes the
	// whole game down before anything renders, and `ssr = false` means the build
	// never evaluates these modules, so nothing catches it before the browser.
	const getReelLength = reelOptions.getReelLength ?? (() => reelOptions.initialSymbols.length);

	// Off unless the game asks for it: a reel that knows nothing about this keeps
	// running its tease to the end, exactly as before.
	const getAnticipationIsStoppable = reelOptions.getAnticipationIsStoppable ?? (() => false);

	// interruptible
	const interruptible = createInterruptible();

	// reactive states
	const reelY = new Tween(defaultY);
	const reelState = $state({
		symbols: createReelSymbols(reelOptions.initialSymbols),
		motion: 'stopped' as SpinningReelMotion,
		fakeSpin: false,
		spinType: 'normal' as SpinType,
		anticipating: false,
		readyToSpin: () => {},
		spinOptions: () => ({}) as SpinningReelSpinOptions,
	});
	const basePaddingSize = () =>
		getReelLength() * reelState.spinOptions().reelPaddingMultiplierNormal;
	const anticipatedPaddingSize = () =>
		getReelLength() * reelState.spinOptions().reelPaddingMultiplierAnticipated;

	// internal states
	let isPreSpinning = false;
	// initialSymbols, not getReelLength(): at creation the reel holds exactly the
	// symbols it was handed, and this is overwritten by prepareToSpin on every
	// spin anyway. Same value as before for every caller - and it keeps creation
	// free of any call into the caller's state.
	let targetPaddingPosition = reelOptions.initialSymbols.length - 1;
	let prevSymbols: ReelSymbol[] = createReelSymbols(reelOptions.initialSymbols);
	let targetSymbols: ReelSymbol[] = createReelSymbols(reelOptions.initialSymbols);
	let paddingRawReel: TRawSymbol[] = reelOptions.initialSymbols;
	let onSpinFinishing: () => void = () => {};
	let noStop = false;
	let paddingSize = 0;
	/** 12-25: when this spin's landing must be heard (reelRhythm), null = v1's table */
	let landing: number | null = null;
	/** 12-25: this spin starts from standstill (no pre-spin): how it winds up */
	let cold: { rampMs: number; back: number; delayMs: number } | null = null;
	/** the slide in progress; a stop press leaves the rest of its chain without effect */
	let slideToken = 0;
	// 轉輪效果 v1：落地過衝要從撞擊當下的速度開始減速
	let lastSlideSpeed = 0;

	const getPaddingRawSymbol = ({
		paddingRawReel,
		index,
	}: {
		paddingRawReel: TRawSymbol[];
		index: number;
	}) => {
		const length = paddingRawReel.length;
		if (index >= length) return paddingRawReel[index % length];
		if (index <= -1) return paddingRawReel[length + index];
		return paddingRawReel[index];
	};

	const getPaddingRawSymbols = ({
		paddingRawReel,
		start,
		length,
	}: {
		paddingRawReel: TRawSymbol[];
		start: number;
		length: number;
	}) =>
		_.range(length).map((index) => {
			const targetIndex = start + index;
			return getPaddingRawSymbol({ paddingRawReel, index: targetIndex });
		});

	const addPadding = async (paddingSizeValue: number) => {
		const paddingRawSymbols = getPaddingRawSymbols({
			paddingRawReel,
			start: targetPaddingPosition,
			length: paddingSizeValue,
		});
		const paddingSymbols = createReelSymbols(paddingRawSymbols);
		const symbolsForSpin: ReelSymbol[] = [...targetSymbols, ...paddingSymbols, ...prevSymbols];
		symbolsForSpin.forEach((symbol, newSymbolIndex) => (symbol.symbolIndex = newSymbolIndex));
		reelState.symbols = [...symbolsForSpin];

		const topY =
			defaultY -
			symbolsForSpin.length * reelOptions.symbolHeight +
			getReelLength() * reelOptions.symbolHeight;
		return topY;
	};

	const slideY = async ({
		reelY: targetY,
		speed,
		easing = undefined,
	}: {
		reelY: number;
		speed: number;
		easing?: (value: number) => number;
	}) => {
		const currentY = reelY.current;
		const distance = Math.abs(targetY - currentY);
		const duration = distance / speed; // (speed unit: pixel / ms)
		lastSlideSpeed = speed;

		await reelY.set(targetY, { duration, easing });
	};

	// ── 轉輪效果 v1（wp/tools/reel-fx-v1，Silver Ricochet；與 utils-slots 同一套）──
	// 啟動：速度用 back.in 從 0 漲到全速，位置是速度的積分，所以會先往上回拉約 0.23 格
	// 再衝下去，接上等速時不跳速。轉輪上方的 strip 不夠長就回到原本的滑動。
	/** share of the full-speed distance a back.in(s) ramp covers, and its position curve (the speed's integral) */
	const rampArea = (s: number) => (s + 1) / 4 - s / 3;
	const rampCurve = (s: number) => (t: number) => (((s + 1) * t ** 4) / 4 - (s * t ** 3) / 3) / rampArea(s);
	const rampStart = async (ramp: { durationMs: number; back?: number }) => {
		const v = reelState.spinOptions().reelSpinSpeed;
		const s = ramp.back ?? 1.25;
		const area = rampArea(s);
		const distance = v * ramp.durationMs * area;
		const available = defaultY - reelY.current;
		if (area <= 0 || distance <= 0 || distance > available) return false;
		await reelY.set(reelY.current + distance, { duration: ramp.durationMs, easing: rampCurve(s) });
		lastSlideSpeed = v;
		await slideY({ reelY: defaultY, speed: v, easing: linear });
		return true;
	};

	// Keep the landing column first for row lookups. The off-board fillers
	// are ordered top-to-bottom so wide strips can group them consistently.
	const removePaddingAndOvershoot = async (
		overshoot: { size: number; outMs: number; returnMs: number },
		onImpact: () => void,
	) => {
		const speed = lastSlideSpeed || reelState.spinOptions().reelSpinSpeed;
		const { end, peakMs, peakY, bufferRows } = reelOvershootMotion(reelOptions.symbolHeight, speed, overshoot);
		const buffers = Array.from({ length: bufferRows }, (_, i) => {
			const symbolIndex = i - bufferRows;
			return createReelSymbol({
				rawSymbol: getPaddingRawSymbol({ paddingRawReel, index: targetPaddingPosition + symbolIndex }),
				symbolIndex,
			});
		});
		reelState.symbols = [...targetSymbols, ...buffers];
		placeY(defaultY);

		// Two halves of the same constant-deceleration curve. An exact
		// boundary lets the heavy stop sound, kick and dust share the low point.
		await reelY.set(defaultY + peakY, { duration: peakMs, easing: (t) => 1 - (1 - t) ** 2 });
		onImpact();
		await reelY.set(defaultY + end, { duration: overshoot.outMs - peakMs, easing: (t) => t * t });
		await reelY.set(defaultY, { duration: overshoot.returnMs, easing: backOut });
		setSymbolsWithReelSymbols(targetSymbols);
	};

	const getBounceSize = () =>
		reelState.spinOptions().reelLandOvershoot
			? 0
			: reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;
	/** how long after crossing rest the hit itself comes: 0, or the overshoot's low point for a heavy landing */
	const hitAfterRest = () => {
		const { reelLandOvershoot: overshoot, reelSpinSpeed } = reelState.spinOptions();
		if (!overshoot || !reelOptions.heavyLanding?.()) return 0;
		return reelOvershootMotion(reelOptions.symbolHeight, reelSpinSpeed, overshoot).peakMs;
	};
	const scheduledSlide = async () => {
		const target = defaultY + getBounceSize();
		if (landing === null) return slideY({ reelY: target, speed: reelState.spinOptions().reelSpinSpeed });
		const token = ++slideToken;
		if (cold) {
			if (cold.delayMs > 0) await waitForTimeout(cold.delayMs);
			if (token !== slideToken) return;
			const distance = reelState.spinOptions().reelSpinSpeed * cold.rampMs * rampArea(cold.back);
			await reelY.set(reelY.current + distance, { duration: cold.rampMs, easing: rampCurve(cold.back) });
			if (token !== slideToken) return;
		}
		// 12-25：滑行剛好在音樂的拍點結束。padding 是整數格，剩下不到半格的差用速度補（差幾個百分點，看不出來）。
		// A heavy landing goes through two tweens, each rounded up to a frame, so it is aimed a frame earlier still.
		const lead = hitAfterRest();
		const aim = (reelOptions.aimEarlyMs ?? 0) * (lead > 0 ? 2 : 1);
		const duration = Math.max(60, landing - lead - aim - performance.now());
		lastSlideSpeed = Math.abs(target - reelY.current) / duration;
		await reelY.set(target, { duration });
	};

	const placeY = (targetY: number) => reelY.set(targetY, { duration: 0 });

	// Local adapter: Wild Alchemy books have no padding rows. Keep the shared
	// engine untouched; its -one-cell rest offset is compensated in symbolY.
	const removePaddingAndBounceBack = async () => {
		reelState.symbols = [...targetSymbols];
		const amplitude = reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;
		await placeY(defaultY + amplitude);
		if (amplitude > 0) {
			const frames = [[0, 1], [0.083, -0.064], [0.14, -0.22], [0.28, 0]];
			await reelY.set(defaultY, {
				duration: 280,
				easing: (progress) => {
					const t = progress * 0.28;
					const end = frames.findIndex((frame) => frame[0] >= t);
					if (end <= 0) return progress >= 1 ? 1 : 0;
					const [a, b] = [frames[end - 1], frames[end]];
					const y = a[1] + (b[1] - a[1]) * ((t - a[0]) / (b[0] - a[0]));
					return 1 - y;
				},
			});
		}
		setSymbolsWithReelSymbols(targetSymbols);
	};

	const preSpinPadding = async ({
		preSpinPaddingRawReel,
	}: {
		preSpinPaddingRawReel: TRawSymbol[];
	}) => {
		const randomStart = Math.floor(Math.random() * preSpinPaddingRawReel.length);
		prevSymbols = targetSymbols;
		const targetRawSymbols = getPaddingRawSymbols({
			paddingRawReel: preSpinPaddingRawReel,
			start: randomStart,
			length: getReelLength(),
		});
		targetSymbols = createReelSymbols(targetRawSymbols);
		const topY = await addPadding(0);
		await placeY(topY);
	};

	const preSpinSlideDownLoop = async ({
		isTurboBeforeAll,
		preSpinPaddingRawReel,
	}: {
		isTurboBeforeAll: boolean;
		preSpinPaddingRawReel: TRawSymbol[];
	}) => {
		let started = false;
		reelState.fakeSpin = isPreSpinning;
		while (isPreSpinning) {
			const speed = started
				? reelState.spinOptions().reelSpinSpeed
				: reelState.spinOptions().reelPreSpinSpeed;
			const easing = started || isTurboBeforeAll ? linear : backInStrong;
			const ramp = reelState.spinOptions().reelStartRamp;
			if (started || !ramp || !(await rampStart(ramp))) {
				await slideY({ reelY: defaultY, speed, easing });
			}
			if (!isPreSpinning) break;
			await preSpinPadding({ preSpinPaddingRawReel });
			if (!started) {
				reelState.motion = 'spinning';
				updateAllReelSymbolState('spin');
				started = true;
			}
		}
	};

	const delaySpinByReelIndex = async () => {
		await waitForTimeout(reelState.spinOptions().reelSpinDelay * reelOptions.reelIndex);
	};

	const preSpin = async ({
		isTurboBeforeAll,
		preSpinPaddingReel,
	}: {
		isTurboBeforeAll: boolean; // To avoid previous spinType has effect on "getSpinOption" in "preSpinSlideDownLoop"
		preSpinPaddingReel: TRawSymbol[];
	}) => {
		const preSpinPaddingRawReel = preSpinPaddingReel;

		isPreSpinning = true;
		reelState.spinType = isTurboBeforeAll ? 'fast' : 'normal';
		await preSpinPadding({ preSpinPaddingRawReel });
		if (!isTurboBeforeAll || reelState.spinOptions().reelStaggerInTurbo) {
			await delaySpinByReelIndex();
		}
		preSpinSlideDownLoop({ isTurboBeforeAll, preSpinPaddingRawReel });
	};

	const generalSpinWith = async ({ slideDown }: { slideDown: () => Promise<void> }) => {
		const isSpinning = reelState.motion === 'spinning';

		const topY = await addPadding(paddingSize);
		await placeY(topY);

		if (!isSpinning) {
			reelState.motion = 'spinning';
			updateAllReelSymbolState('spin');
		}

		// Q: When to skip the slideDown?
		// A: When it's preSpinning(isSpinning) and stop button is clicked(isTurbo) and is noStop is false
		if (noStop) {
			// `noStop` means this reel is part of an anticipation tease and must not
			// be cut short by the turbo/pre-spin path above. It used to also mean the
			// stop button could not reach it, because the slide was awaited directly
			// rather than through the interruptible - so a long tease was a stretch of
			// the round with no working control on screen. Going through the
			// interruptible keeps the tease (nothing else shortens it) while leaving
			// the player a way out of it.
			if (getAnticipationIsStoppable()) {
				await interruptible.add(slideDown);
			} else {
				await slideDown();
			}
		} else if (
			(turboOverride ?? stateBet.isTurbo) &&
			isSpinning &&
			// opt-in: a game can keep its reels staggered in turbo instead of
			// snapping them all at once (uiTheme-independent, see types.ts)
			!reelState.spinOptions().reelStaggerInTurbo
		) {
			// skip
		} else {
			await interruptible.add(slideDown);
		}

		slideToken += 1;
		reelState.motion = 'bouncing';
		reelState.symbols = [...targetSymbols];
		const { landOnImpact, reelLandOvershoot: overshoot } = reelState.spinOptions();
		const impactAtLowPoint = Boolean(overshoot && reelOptions.heavyLanding?.());
		const impact = () => {
			onSpinFinishing();
			if (landOnImpact) updateAllReelSymbolState('land');
		};

		if (!impactAtLowPoint) impact();
		if (overshoot) {
			await removePaddingAndOvershoot(overshoot, () => {
				if (impactAtLowPoint) impact();
				if (!landOnImpact) updateAllReelSymbolState('land');
			});
		} else {
			await removePaddingAndBounceBack();
			if (!landOnImpact) updateAllReelSymbolState('land');
		}
		reelState.motion = 'stopped';
	};

	const fastSpin = () =>
		generalSpinWith({
			slideDown: async () => {
				if (reelState.spinOptions().reelStopSchedule) return scheduledSlide();
				const bounceSize = getBounceSize();

				await slideY({
					reelY: defaultY + bounceSize,
					speed: reelState.spinOptions().reelSpinSpeed,
				});
			},
		});

	const normalSpin = () =>
		generalSpinWith({
			slideDown: async () => {
				if (reelState.spinOptions().reelStopSchedule) return scheduledSlide();
				const bounceSize = getBounceSize();

				await slideY({
					reelY: defaultY * basePaddingSize(),
					speed: reelState.spinOptions().reelSpinSpeed,
				});
				await slideY({
					reelY: defaultY + bounceSize,
					speed: reelState.spinOptions().reelSpinSpeedBeforeBounce,
				});
			},
		});

	const anticipatedSpin = () =>
		generalSpinWith({
			slideDown: async () => {
				// a merged block spins on in the same single slide, to its own beat
				if (landing !== null) return scheduledSlide();
				const bounceSize = getBounceSize();

				await slideY({
					reelY: defaultY * basePaddingSize(),
					// Slower than an ordinary reel where the app asks for it. Falls
					// back to the ordinary speed, so nothing changes for an app that
					// does not set it.
					speed:
						reelState.spinOptions().reelSpinSpeedAnticipated ??
						reelState.spinOptions().reelSpinSpeed,
				});
				await slideY({
					reelY: defaultY + bounceSize,
					speed: reelState.spinOptions().reelSpinSpeedBeforeBounce,
				});
			},
		});

	const SPIN_MAP = {
		fast: fastSpin,
		normal: normalSpin,
		anticipated: anticipatedSpin,
	};

	// Per-spin opt-out of turbo, set by prepareToSpin. See createEnhanceBoardSpin.
	let turboOverride: boolean | undefined;

	const prepareToSpin = (prepareToSpinOptions: {
		noStop: boolean;
		spinType: SpinType;
		isTurboOverride?: boolean;
		symbols: TRawSymbol[];
		paddingPosition: number;
		paddingReel: TRawSymbol[];
		onSpinFinishing: () => void;
		previousPaddingSize: number;
	}) => {
		reelState.spinType = prepareToSpinOptions.spinType;
		turboOverride = prepareToSpinOptions.isTurboOverride;

		noStop = prepareToSpinOptions.noStop;
		prevSymbols = targetSymbols;
		targetPaddingPosition = prepareToSpinOptions.paddingPosition;
		targetSymbols = createReelSymbols(prepareToSpinOptions.symbols);
		paddingRawReel = prepareToSpinOptions.paddingReel;
		onSpinFinishing = prepareToSpinOptions.onSpinFinishing;

		const GET_PADDING_SIZE_MAP = {
			// The +0 is what makes turbo land as a block: every reel travels the
			// same distance, so they all arrive together. reelStaggerInTurbo opts
			// back into the accumulating padding the normal spin uses, which is
			// where the reel-by-reel arrival actually comes from - the start delay
			// above only offsets the beginning.
			fast: reelState.spinOptions().reelStaggerInTurbo
				? prepareToSpinOptions.previousPaddingSize + basePaddingSize()
				: prepareToSpinOptions.previousPaddingSize + 0,
			normal: prepareToSpinOptions.previousPaddingSize + basePaddingSize(),
			anticipated: prepareToSpinOptions.previousPaddingSize + anticipatedPaddingSize(),
		};

		// 12-25：整盤的落點在滑行開始這一刻排定（六軸同一個 tick），第一軸負責排、其他軸只讀自己的
		if (reelOptions.reelIndex === 0) reelOptions.planLandings?.();
		landing = reelOptions.landingAt?.() ?? null;
		if (landing !== null) {
			cold = reelState.motion === 'spinning' ? null : (reelOptions.coldStart?.() ?? null);
			const cellsPerMs = reelState.spinOptions().reelSpinSpeed / reelOptions.symbolHeight;
			// a wind-up covers only part of the distance full speed would have in the same time
			const windUp = cold ? cold.delayMs + cold.rampMs * (1 - rampArea(cold.back)) : 0;
			const travelMs = Math.max(0, landing - hitAfterRest() - windUp - performance.now());
			paddingSize = Math.max(0, Math.round(cellsPerMs * travelMs) - getReelLength());
			return paddingSize;
		}

		paddingSize = GET_PADDING_SIZE_MAP[prepareToSpinOptions.spinType];
		// On the first reel only: every later reel's padding is built on the
		// previous reel's (createEnhanceBoardSpin), so the lead carries through
		// the whole board and the 0.2 s cadence is unchanged (measured with
		// new-games/wild-alchemy/qa/replay_cdp.mjs --probe: 0.84 s -> 1.0 s).
		const schedule = reelState.spinOptions().reelStopSchedule;
		if (schedule && prepareToSpinOptions.spinType !== 'anticipated') {
			// v1：照時間表停輪（拿到結果後第 i 軸在 firstMs + gapMs·i 落地）。單段等速滑行
			// 走 (reelLength + padding) 格，padding 就是扣掉自身長度後剩下的格數。
			// 合併大格的軸走 anticipated（mergePath），不套表，後面的軸至少晚 gapMs。
			const cellsPerMs = reelState.spinOptions().reelSpinSpeed / reelOptions.symbolHeight;
			const scheduled =
				cellsPerMs * (schedule.firstMs + schedule.gapMs * reelOptions.reelIndex) - getReelLength();
			const afterPrevious =
				reelOptions.reelIndex > 0 ? prepareToSpinOptions.previousPaddingSize + cellsPerMs * schedule.gapMs : 0;
			paddingSize = Math.max(0, Math.round(Math.max(scheduled, afterPrevious)));
		} else if (prepareToSpinOptions.spinType !== 'fast' && reelOptions.reelIndex === 0) paddingSize += LEAD_CELLS;

		return paddingSize;
	};

	const spin = async () => {
		isPreSpinning = false;
		reelState.fakeSpin = false;

		await SPIN_MAP[reelState.spinType]();

		interruptible.clear();
	};

	const setSymbolsWithReelSymbols = (reelSymbols?: ReelSymbol[]) => {
		isPreSpinning = false;
		reelState.fakeSpin = false;
		reelState.motion = 'stopped';
		placeY(defaultY);
		if (reelSymbols) {
			prevSymbols = [...reelSymbols];
			targetSymbols = [...reelSymbols];
			paddingRawReel = reelOptions.initialSymbols;
			reelState.symbols = [...reelSymbols];
		}
	};

	const setSymbolsWithRawSymbols = (rawSymbols?: TRawSymbol[]) => {
		const newSymbols = rawSymbols ? createReelSymbols(rawSymbols) : undefined;
		setSymbolsWithReelSymbols(newSymbols);
	};

	const stop = () => {
		interruptible.interrupt();
	};

	const readyToSpinEffect = () => {
		$effect(() => {
			if (reelY.current === defaultY) {
				reelState.readyToSpin();
			}
		});
	};

	return {
		// from options
		reelIndex: reelOptions.reelIndex,
		symbolHeight: reelOptions.symbolHeight,
		onReelStopping: reelOptions.onReelStopping,
		get reelLength() {
			return getReelLength();
		},
		// reactive states
		reelState,
		// methods
		preSpin,
		prepareToSpin,
		spin,
		stop,
		setSymbolsWithRawSymbols,
		readyToSpinEffect,
	};
}
