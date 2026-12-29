import { REF_TIMING } from './refTiming';
import _ from 'lodash';
import { Tween } from 'svelte/motion';
import { sineOut, backIn, linear } from 'svelte/easing';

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
	reelOptions: SpinningReelCreateOptions<TRawSymbol, TSymbolState>,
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
		/**
		 * What stands past the two ends of the strip (12-29). The pre-spin winds up first (backIn lifts the board about
		 * half a cell) and the stop swings a cell low, then 0.22 of a cell high: all three showed bare board. Drawn by ReelStrip only; never part of the board, never lands.
		 */
		above: undefined as ReelSymbol | undefined,
		below: undefined as ReelSymbol | undefined,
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
	// the very cells on show, so the first spin does not build the board again either (12-29)
	let prevSymbols: ReelSymbol[] = [...reelState.symbols];
	let targetSymbols: ReelSymbol[] = [...reelState.symbols];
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

	/** new cards past both ends of the strip (reelState.above / below) */
	const placeBeyond = (raw: TRawSymbol[], position: number) => {
		const at = (index: number) => raw[((index % raw.length) + raw.length) % raw.length];
		const letters = _.range(raw.length)
			.map((back) => at(position - 1 - back))
			.filter((symbol) => /^L\d$/.test((symbol as { name?: string })?.name ?? ''));
		const card = (rawSymbol: TRawSymbol | undefined, symbolIndex: number) => {
			if (!rawSymbol) return undefined;
			const symbol = createReelSymbol({ rawSymbol, symbolIndex });
			symbol.symbolState = 'spin' as TSymbolState;
			return symbol;
		};
		reelState.above = card(letters[0], -1);
		reelState.below = card(letters[1], reelState.symbols.length);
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
		if (reelState.below) reelState.below.symbolIndex = symbolsForSpin.length;
		reelState.symbols = [...symbolsForSpin];

		const topY =
			defaultY -
			symbolsForSpin.length * reelOptions.symbolHeight +
			getReelLength() * reelOptions.symbolHeight;
		// 12-29 (Hairpin Heat review-1211): the strip and its new position land in ONE synchronous step. They were two
		// awaited steps and Svelte flushes in between, with the new indices at the old reel Y: every cell on screen was
		// torn down and built again for a cell that had not moved (36 cells, 34 ms at the press and 26 ms at the book).
		// ReelStrip keys its cells by `id`, so what stays on screen now keeps its instance. The callers' placeY(topY)
		// is kept for the await sequence.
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
		if (reelState.motion === 'stopped') placeBeyond(preSpinPaddingRawReel, randomStart);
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
		if (reelState.below) reelState.below.symbolIndex = targetSymbols.length;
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
		// a plain letter, never a Scatter or a person: it shows for a tenth of a second and must not promise anything
		placeBeyond(paddingRawReel, targetPaddingPosition);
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
		// On the first reel only: every later reel's padding is built on the
		// previous reel's (createEnhanceBoardSpin), so the lead carries through
		// the whole board and the 0.2 s cadence is unchanged (measured with
		// new-games/wild-alchemy/qa/replay_cdp.mjs --probe: 0.84 s -> 1.0 s).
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
		// the same board with other cards (the WILD conversion): each cell keeps its instance and swaps its picture
		if (newSymbols && newSymbols.length === reelState.symbols.length)
			newSymbols.forEach((symbol, index) => (symbol.id = reelState.symbols[index].id));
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
