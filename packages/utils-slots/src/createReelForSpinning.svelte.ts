import _ from 'lodash';
import { Tween } from 'svelte/motion';
import { sineOut, backIn, backOut, linear } from 'svelte/easing';

import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { createInterruptible } from 'utils-shared/interruptible';

import { reelOvershootMotion } from './sprayReelFx';
import type { SpinningReelCreateOptions, SpinningReelSpinOptions, SpinType } from './types';

export type SpinningReelMotion = 'spinning' | 'bouncing' | 'stopped';
export type SpinningReelSymbolState = 'static' | 'land' | 'spin';

export function createReelForSpinning<TRawSymbol extends object, TSymbolState extends string>(
	reelOptions: SpinningReelCreateOptions<TRawSymbol, TSymbolState>,
) {
	// reelSymbols
	const createReelSymbol = (reelSymbolOptions: { rawSymbol: TRawSymbol; symbolIndex: number }) => {
		const rawSymbol = reelSymbolOptions.rawSymbol;
		const symbolIndex = reelSymbolOptions.symbolIndex;
		const symbolState = reelOptions.initialSymbolState;
		const symbolY = () => reelY.current + (reelSymbol.symbolIndex + 0.5) * reelOptions.symbolHeight;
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

	// Reel FX v1 start: ramp the SPEED with back.in instead of a fixed-distance
	// position tween. Position is the integral of the speed curve, normalised so
	// the tween ends exactly where a reel at full speed would be - no jump when the
	// linear slide takes over. Returns false when there is not enough strip above
	// the window for the ramp (the caller then uses the original slide).
	const rampStart = async (ramp: { durationMs: number; back?: number }) => {
		const v = reelState.spinOptions().reelSpinSpeed;
		const s = ramp.back ?? 1.25;
		const area = (s + 1) / 4 - s / 3; // integral of back.in over 0..1
		const distance = v * ramp.durationMs * area;
		const available = defaultY - reelY.current;
		if (area <= 0 || distance <= 0 || distance > available) return false;
		await reelY.set(reelY.current + distance, {
			duration: ramp.durationMs,
			easing: (t: number) => ((s + 1) * t ** 4) / 4 / area - (s * t ** 3) / 3 / area,
		});
		lastSlideSpeed = v;
		await slideY({ reelY: defaultY, speed: v, easing: linear });
		return true;
	};

	const placeY = (targetY: number) => reelY.set(targetY, { duration: 0 });

	const removePaddingAndBounceBack = async () => {
		reelState.symbols = [...targetSymbols];
		placeY(defaultY + reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti);
		await slideY({
			reelY: defaultY,
			speed: reelState.spinOptions().reelBounceBackSpeed,
			easing: sineOut,
		});
		setSymbolsWithReelSymbols(targetSymbols);
	};

	// Target strips already carry one hidden row. Add enough extra material
	// above it to cover the mask at full compression.
	const removePaddingAndOvershoot = async (
		overshoot: NonNullable<SpinningReelSpinOptions['reelLandOvershoot']>,
		onPeak: () => void,
	) => {
		const speed = lastSlideSpeed || reelState.spinOptions().reelSpinSpeed;
		const { end, peakMs, peakY, bufferRows } = reelOvershootMotion(reelOptions.symbolHeight, speed, overshoot);
		const extra = Math.max(0, bufferRows - 1);
		const buffers = Array.from({ length: extra }, (_, i) => {
			const symbolIndex = i - extra;
			return createReelSymbol({
				rawSymbol: getPaddingRawSymbol({ paddingRawReel, index: targetPaddingPosition + symbolIndex }),
				symbolIndex,
			});
		});
		reelState.symbols = [...targetSymbols, ...buffers];
		placeY(defaultY);
		await reelY.set(defaultY + peakY, { duration: peakMs, easing: (t) => 1 - (1 - t) ** 2 });
		onPeak();
		await reelY.set(defaultY + end, { duration: overshoot.outMs - peakMs, easing: (t) => t * t });
		await reelY.set(defaultY, { duration: overshoot.returnMs, easing: backOut });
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
			const easing = started || isTurboBeforeAll ? linear : backIn;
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

		reelState.motion = 'bouncing';
		const { landOnImpact, reelLandOvershoot } = reelState.spinOptions();
		const hit = () => {
			onSpinFinishing();
			if (landOnImpact) updateAllReelSymbolState('land');
		};
		if (reelLandOvershoot) {
			reelState.symbols = [...targetSymbols];
			const heavy = reelOptions.heavyLanding?.();
			if (!heavy) hit();
			await removePaddingAndOvershoot(reelLandOvershoot, () => {
				if (heavy) hit();
				if (!landOnImpact) updateAllReelSymbolState('land');
			});
		} else {
			hit();
			await removePaddingAndBounceBack();
			if (!landOnImpact) updateAllReelSymbolState('land');
		}
		reelState.motion = 'stopped';
	};

	// With reelLandOvershoot the reel arrives AT rest and the overshoot does the
	// rest; the old bounceSize placement would add a second, unrelated bounce.
	const getBounceSize = () =>
		reelState.spinOptions().reelLandOvershoot
			? 0
			: reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;

	// With reelStopSchedule the padding was sized so that ONE constant-speed slide
	// takes the scheduled time; the two-stage slide below assumes padding of at
	// least basePaddingSize and would run backwards on a short schedule.
	const scheduledSlide = async () => {
		const speed = reelState.spinOptions().reelSpinSpeed;
		const land = reelState.spinOptions().reelLandOvershoot;
		const targetY = defaultY + getBounceSize();
		const planned = Math.abs(targetY - reelY.current) / speed;
		const landAt = reelState.spinOptions().reelStopSchedule?.landAt;
		// An appointment (see types.ts landAt) is kept from wherever the clock is now;
		// one that has all but passed still gets a slide, at about three times the speed.
		const T = landAt === undefined ? planned : Math.max(planned * 0.35, landAt - performance.now());
		const launch = reelState.spinOptions().reelLaunch;
		const launchDelay = launch?.delayMs ?? 0;
		// Start from rest (see types.ts reelLaunch): nothing for `delayMs`, then the
		// speed ramps with back.in, then a constant speed that arrives on time.
		if (launch && T > (launchDelay + launch.ms) * 1.05) {
			const s = launch.back ?? 1.25;
			const area = (s + 1) / 4 - s / 3; // integral of back.in over 0..1
			const distance = Math.abs(targetY - reelY.current);
			const cruise = distance / (T - launchDelay - launch.ms * (1 - area));
			const travelled = (ms: number) => {
				if (ms <= 0) return 0;
				if (ms >= launch.ms) return cruise * (launch.ms * area + ms - launch.ms);
				const u = ms / launch.ms;
				return cruise * launch.ms * (((s + 1) * u ** 4) / 4 - (s * u ** 3) / 3);
			};
			lastSlideSpeed = cruise;
			await reelY.set(targetY, { duration: T, easing: (t) => travelled(t * T - launchDelay) / distance });
			return;
		}
		const ratio = land?.approachSpeedRatio;
		// Brake into the landing (see types.ts reelLandOvershoot.approachMs). Same
		// distance, same duration: speed c (relative to the average) until t1, then
		// a linear ramp down to `ratio`. Skipped when the slide is too short.
		if (land?.approachMs && ratio !== undefined && ratio < 1 && T > land.approachMs * 1.6) {
			const tau = land.approachMs / T;
			const c = (1 - (ratio * tau) / 2) / (1 - tau / 2);
			const t1 = 1 - tau;
			const easing = (t: number) => {
				if (t <= t1) return c * t;
				const u = t - t1;
				const k = (ratio - c) / tau;
				return c * t1 + c * u + (k * u * u) / 2;
			};
			await reelY.set(targetY, { duration: T, easing });
			lastSlideSpeed = speed * ratio;
			return;
		}
		await slideY({ reelY: targetY, speed: landAt === undefined ? speed : (speed * planned) / T });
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
				if (reelState.spinOptions().reelStopSchedule?.anticipated) return scheduledSlide();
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

		paddingSize = GET_PADDING_SIZE_MAP[prepareToSpinOptions.spinType];

		// Reel FX v1: a time table instead of accumulated distance. The scheduled
		// slide travels (reelLength + padding) cells at reelSpinSpeed, so padding is
		// whatever is left of the scheduled time after the reel's own length.
		const schedule = reelState.spinOptions().reelStopSchedule;
		if (schedule && (schedule.anticipated || prepareToSpinOptions.spinType !== 'anticipated')) {
			const cellsPerMs = reelState.spinOptions().reelSpinSpeed / reelOptions.symbolHeight;
			const scheduled =
				cellsPerMs * (schedule.firstMs + schedule.gapMs * reelOptions.reelIndex) -
				getReelLength();
			const afterPrevious =
				reelOptions.reelIndex > 0
					? prepareToSpinOptions.previousPaddingSize + cellsPerMs * schedule.gapMs
					: 0;
			paddingSize = Math.max(0, Math.round(Math.max(scheduled, afterPrevious)));
		}

		return paddingSize;
	};

	const spin = async () => {
		isPreSpinning = false;
		reelState.fakeSpin = false;

		await SPIN_MAP[reelState.spinType]();

		interruptible.clear();
	};

	const setSymbolsWithReelSymbols = (reelSymbols?: ReelSymbol[]) => {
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
