import { CELLS_PER_SECOND, FIRST_STOP_LEAD } from './constants';
import _ from 'lodash';
import { Tween } from 'svelte/motion';
import { sineOut, backIn, linear } from 'svelte/easing';

import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { createInterruptible } from 'utils-shared/interruptible';

import type { SpinningReelCreateOptions, SpinningReelSpinOptions, SpinType } from 'utils-slots/src/types';

export type SpinningReelMotion = 'spinning' | 'bouncing' | 'stopped';

/**
 * Extra travel (cells) on the first reel of a normal spin; the later reels
 * inherit it through the accumulating padding, so the 0.3 s cadence is
 * unchanged and only the first stop moves (SPEC §2.1: about 1.0 s).
 */
const LEAD_CELLS = FIRST_STOP_LEAD * CELLS_PER_SECOND;
export type SpinningReelSymbolState = 'static' | 'land' | 'spin';

/**
 * The shared spinning reel (utils-slots createReelForSpinning) with four local
 * changes: the stop squash on impact (landOnImpact), the landed board swapped in
 * before the land state goes out (so padding scatters never 'land'),
 * LEAD_CELLS on reel 1, and (review-1211) a strip exchange that keeps the cells
 * on screen mounted (addPadding, renewKeysAtRest; BoardBase keys its list by
 * `id`). Books carry one padding row above and below.
 */
export function createBountyReel<TRawSymbol extends object, TSymbolState extends string>(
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

	// review-1211 (jank/): the frame in which the reels reach full speed took ~100 ms at CPU x4. In it every reel
	// exchanged its strip once or twice (the pre-spin loop's next 7 cells, then the book's strip), and BoardBase's
	// UNKEYED list handed each cell on screen to a different list slot: 50-55 symbol subtrees (SymbolWrap ->
	// SymbolSprite and its parts) torn down and mounted again in that one frame, for cells that did not move.
	// BoardBase now keys the list by `id`, so a cell that stays on screen keeps its instance. That needs the
	// exchange and the new strip position to land in ONE synchronous step: they were two awaited steps (addPadding,
	// then placeY), and Svelte flushes in the microtask between them, with the new indices at the old reel Y, which
	// would tear every kept cell down and mount it again a microtask later. Measured on the packaged build: 50-55
	// mounts in that frame -> 25-35 (the cells the strip still brings in), and that frame back to v12's cost.
	//
	// A stopped board is the exception (renewKeysAtRest): when it goes back into motion its cells get new ids, so
	// they are drawn by fresh instances exactly as the unkeyed list drew them at the press or the free spin's start
	// (whatever a cell had running, a landing squash or act, an idle act, a dim easing back, ends there as before).
	let atRest = true;
	const renewKeysAtRest = () => {
		if (!atRest) return;
		atRest = false;
		reelState.symbols.forEach((symbol) => (symbol.id = {}));
	};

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
		// the new strip's position in the same step as the strip (see above); Tween.set with duration 0 is synchronous
		reelY.set(topY, { duration: 0 });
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

		await reelY.set(targetY, { duration, easing });
	};

	const placeY = (targetY: number) => reelY.set(targetY, { duration: 0 });

	const removePaddingAndBounceBack = async () => {
		reelState.symbols = [...targetSymbols];
		const amplitude = reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;
		await placeY(defaultY + amplitude);
		// Sumo Monkey's stop (12-14, Stone 「轉輪動態像相撲猴那樣」): the strip comes in slowed (reelSpinSpeedBeforeBounce),
		// overshoots by reelBounceSizeMulti and eases back at reelBounceBackSpeed — the shared engine's settle. It was the
		// reference's kick: a full cell past, then 0.22 of a cell back up, over a fixed 280 ms.
		if (amplitude > 0) await slideY({ reelY: defaultY, speed: reelState.spinOptions().reelBounceBackSpeed, easing: sineOut });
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
		// already placed by addPadding; kept so the await sequence (and the order of the pre-spin loop against
		// spin()) is the one it always was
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
		while (isPreSpinning) {
			const speed = started
				? reelState.spinOptions().reelSpinSpeed
				: reelState.spinOptions().reelPreSpinSpeed;
			const easing = started || isTurboBeforeAll ? linear : backIn;
			await slideY({ reelY: defaultY, speed, easing });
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
		renewKeysAtRest();
		await preSpinPadding({ preSpinPaddingRawReel });
		if (!isTurboBeforeAll || reelState.spinOptions().reelStaggerInTurbo) {
			await delaySpinByReelIndex();
		}
		preSpinSlideDownLoop({ isTurboBeforeAll, preSpinPaddingRawReel });
	};

	const generalSpinWith = async ({ slideDown }: { slideDown: () => Promise<void> }) => {
		const isSpinning = reelState.motion === 'spinning';

		// a free spin (no pre-spin) starts from the stopped board here
		renewKeysAtRest();
		const topY = await addPadding(paddingSize);
		// already placed by addPadding; kept for the same await sequence as before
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
		onSpinFinishing();
		// The impact is the START of the bounce, not the end of it. With
		// `landOnImpact` the symbols squash as the reel hits, in the same frame as
		// the reel-stop click that onSpinFinishing just played; without it they
		// wait out the whole bounce-back first (236ms on a 118px cell) and the
		// sound leads the picture by a quarter of a second.
		//
		// Swap the strip for the landed board BEFORE the land state goes out: the
		// first six symbols of the strip are the board, so nothing moves on
		// screen, and the padding (which carries Scatters from the padding reel)
		// no longer "lands" — it used to fire the scatter counter sound on every
		// stop. The shared engine does this swap inside removePaddingAndBounceBack.
		reelState.symbols = [...targetSymbols];
		if (reelState.spinOptions().landOnImpact) updateAllReelSymbolState('land');
		await removePaddingAndBounceBack();
		reelState.motion = 'stopped';
		// Not repeated when it has already been done: 'land' resolves back to
		// 'static' after the landing motion, so setting it a second time here
		// would run the whole squash again from the top.
		if (!reelState.spinOptions().landOnImpact) updateAllReelSymbolState('land');
	};

	const fastSpin = () =>
		generalSpinWith({
			slideDown: async () => {
				const bounceSize = reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;

				await slideY({
					reelY: defaultY + bounceSize,
					speed: reelState.spinOptions().reelSpinSpeed,
				});
			},
		});

	const normalSpin = () =>
		generalSpinWith({
			slideDown: async () => {
				const bounceSize = reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;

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
				const bounceSize = reelOptions.symbolHeight * reelState.spinOptions().reelBounceSizeMulti;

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
		if (prepareToSpinOptions.spinType !== 'fast' && reelOptions.reelIndex === 0) paddingSize += LEAD_CELLS;

		return paddingSize;
	};

	const spin = async () => {
		isPreSpinning = false;

		await SPIN_MAP[reelState.spinType]();

		interruptible.clear();
	};

	const setSymbolsWithReelSymbols = (reelSymbols?: ReelSymbol[]) => {
		reelState.motion = 'stopped';
		atRest = true;
		placeY(defaultY);
		if (reelSymbols) {
			prevSymbols = [...reelSymbols];
			targetSymbols = [...reelSymbols];
			paddingRawReel = reelOptions.initialSymbols;
			reelState.symbols = [...reelSymbols];
		}
	};

	const setSymbolsWithRawSymbols = (rawSymbols?: TRawSymbol[]) => {
		// a refused bet settles the board in the middle of the pre-spin: its loop must not take another turn
		isPreSpinning = false;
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
