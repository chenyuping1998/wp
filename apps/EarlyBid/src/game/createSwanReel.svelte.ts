import _ from 'lodash';
import { Tween } from 'svelte/motion';
import { sineOut, sineInOut, backIn, linear, quadIn } from 'svelte/easing';

import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';
import { createInterruptible } from 'utils-shared/interruptible';

import type { SpinningReelCreateOptions, SpinningReelSpinOptions, SpinType } from 'utils-slots/src/types';

import { REEL } from './showTiming';
import { showTier } from './showClock';
import { BOUNCE_BACK_MS } from './constants';

export type SpinningReelMotion = 'spinning' | 'bouncing' | 'stopped';
export type SpinningReelSymbolState = 'static' | 'land' | 'spin';

/** seconds for each part of a push (game/showTiming.ts PUSH), already picked for the tier */
export type PushBeat = { hop: number; pause: number; fall: number; delay: number };

/**
 * One reel. The shared spinning reel (utils-slots createReelForSpinning) with these local changes:
 *
 *   - no padding rows: the engine's -1 cell rest offset is taken back in `symbolY`;
 *   - the stop squash starts on impact, with the landed board already swapped in, so cells of the blur strip never "land";
 *   - the strip and its position change in ONE synchronous step, and BoardBase keys its list by `id`: a cell that stays on
 *     screen keeps its component (Hairpin Heat review-1211: 50-55 subtrees were rebuilt in the frame a spin sped up);
 *   - `pushDown`: the board moves down one row and a new cell enters on top (rowPush). Kept cells keep their component.
 */
export function createSwanReel<TRawSymbol extends object, TSymbolState extends string>(
	reelOptions: SpinningReelCreateOptions<TRawSymbol, TSymbolState>,
) {
	const HEIGHT = reelOptions.symbolHeight;
	let nextId = 0;

	const createReelSymbol = ({ rawSymbol, symbolIndex }: { rawSymbol: TRawSymbol; symbolIndex: number }) => {
		const reelSymbol = $state({
			id: nextId++,
			rawSymbol,
			symbolIndex,
			symbolState: reelOptions.initialSymbolState,
			symbolY: () => reelY.current + (reelSymbol.symbolIndex + 1.5) * HEIGHT,
			oncomplete: () => {},
		});
		return reelSymbol;
	};
	type ReelSymbol = ReturnType<typeof createReelSymbol>;

	const createReelSymbols = (rawSymbols: TRawSymbol[]): ReelSymbol[] =>
		rawSymbols.map((rawSymbol, symbolIndex) => createReelSymbol({ rawSymbol, symbolIndex }));

	const setState = (value: SpinningReelSymbolState) =>
		reelState.symbols.forEach((reelSymbol) => (reelSymbol.symbolState = value as TSymbolState));
	const land = () => {
		reelState.symbols.forEach((reelSymbol) => {
			reelSymbol.symbolState = 'land' as TSymbolState;
			reelOptions.onSymbolLand({ rawSymbol: reelSymbol.rawSymbol, symbolIndex: reelSymbol.symbolIndex });
		});
	};

	const defaultY = -HEIGHT;
	const length = reelOptions.initialSymbols.length;
	const interruptible = createInterruptible();

	const reelY = new Tween(defaultY);
	const reelState = $state({
		symbols: createReelSymbols(reelOptions.initialSymbols),
		motion: 'stopped' as SpinningReelMotion,
		spinType: 'normal' as SpinType,
		anticipating: false,
		/** the board is moving down one row (rowPush); not a spin: no blur, and nothing dims or idles */
		pushing: false,
		readyToSpin: () => {},
		spinOptions: () => ({}) as SpinningReelSpinOptions,
	});

	let isPreSpinning = false;
	let targetPaddingPosition = length - 1;
	let prevSymbols: ReelSymbol[] = createReelSymbols(reelOptions.initialSymbols);
	let targetSymbols: ReelSymbol[] = createReelSymbols(reelOptions.initialSymbols);
	let paddingRawReel: TRawSymbol[] = reelOptions.initialSymbols;
	let onSpinFinishing: () => void = () => {};
	let paddingSize = 0;

	// When a stopped board goes back into motion its cells get new ids, so they are drawn by fresh components: whatever a
	// cell had running (a landing squash, an idle act, a dim easing back) ends there.
	let atRest = true;
	const renewKeysAtRest = () => {
		if (!atRest) return;
		atRest = false;
		reelState.symbols.forEach((symbol) => (symbol.id = nextId++));
	};

	const cyclic = (strip: TRawSymbol[], index: number) => strip[((index % strip.length) + strip.length) % strip.length];

	/** target on top, then the blur cells, then what is on the board now; the strip and its position in one step */
	const addPadding = (cells: number) => {
		const blur = _.range(cells).map((index) => cyclic(paddingRawReel, targetPaddingPosition + index));
		const strip = [...targetSymbols, ...createReelSymbols(blur), ...prevSymbols];
		strip.forEach((symbol, index) => (symbol.symbolIndex = index));
		reelState.symbols = strip;
		const topY = defaultY - (strip.length - length) * HEIGHT;
		reelY.set(topY, { duration: 0 });
		return topY;
	};

	const slideY = async ({ to, speed, easing }: { to: number; speed: number; easing?: (value: number) => number }) => {
		await reelY.set(to, { duration: Math.abs(to - reelY.current) / speed, easing });
	};
	const placeY = (to: number) => reelY.set(to, { duration: 0 });

	const preSpinPadding = ({ strip }: { strip: TRawSymbol[] }) => {
		const start = Math.floor(Math.random() * strip.length);
		prevSymbols = targetSymbols;
		targetSymbols = createReelSymbols(_.range(length).map((index) => cyclic(strip, start + index)));
		return addPadding(0);
	};

	const preSpinSlideDownLoop = async ({ isTurbo, strip }: { isTurbo: boolean; strip: TRawSymbol[] }) => {
		let started = false;
		while (isPreSpinning) {
			await slideY({
				to: defaultY,
				speed: started ? reelState.spinOptions().reelSpinSpeed : reelState.spinOptions().reelPreSpinSpeed,
				easing: started || isTurbo ? linear : backIn,
			});
			// spin() may have taken over while this slide ran: its strip must not be replaced
			if (!isPreSpinning) return;
			await placeY(preSpinPadding({ strip }));
			if (!started) {
				reelState.motion = 'spinning';
				setState('spin');
				started = true;
			}
		}
	};

	const preSpin = async ({
		isTurboBeforeAll,
		preSpinPaddingReel,
	}: {
		isTurboBeforeAll: boolean;
		preSpinPaddingReel: TRawSymbol[];
	}) => {
		isPreSpinning = true;
		reelState.spinType = isTurboBeforeAll ? 'fast' : 'normal';
		renewKeysAtRest();
		await placeY(preSpinPadding({ strip: preSpinPaddingReel }));
		const delay = reelState.spinOptions().reelSpinDelay * reelOptions.reelIndex;
		if (delay > 0) await waitForTimeout(delay);
		preSpinSlideDownLoop({ isTurbo: isTurboBeforeAll, strip: preSpinPaddingReel });
	};

	const prepareToSpin = (options: {
		noStop: boolean;
		spinType: SpinType;
		isTurboOverride?: boolean;
		symbols: TRawSymbol[];
		paddingPosition: number;
		paddingReel: TRawSymbol[];
		onSpinFinishing: () => void;
		previousPaddingSize: number;
	}) => {
		reelState.spinType = options.spinType;
		prevSymbols = targetSymbols;
		targetPaddingPosition = options.paddingPosition ?? 0;
		targetSymbols = createReelSymbols(options.symbols);
		paddingRawReel = options.paddingReel;
		onSpinFinishing = options.onSpinFinishing;
		const { reelPaddingMultiplierNormal, reelPaddingMultiplierAnticipated } = reelState.spinOptions();
		// Each reel travels as far as the one before it plus its own share: that is what makes them stop one after another.
		const own = options.spinType === 'anticipated' ? reelPaddingMultiplierAnticipated : reelPaddingMultiplierNormal;
		paddingSize =
			options.previousPaddingSize + (reelOptions.reelIndex === 0 ? REEL.firstStopCells[showTier()] : Math.round(length * own));
		return paddingSize;
	};

	const spin = async () => {
		isPreSpinning = false;
		const wasSpinning = reelState.motion === 'spinning';
		renewKeysAtRest(); // a free spin has no pre-spin: it starts from the stopped board here
		await placeY(addPadding(paddingSize));
		if (!wasSpinning) {
			reelState.motion = 'spinning';
			setState('spin');
		}
		const { reelSpinSpeed, reelBounceSizeMulti } = reelState.spinOptions();
		const overshoot = HEIGHT * reelBounceSizeMulti;
		// the stop button ends every slide, a tease included
		await interruptible.add(() => slideY({ to: defaultY + overshoot, speed: reelSpinSpeed }));

		reelState.motion = 'bouncing';
		reelState.anticipating = false;
		onSpinFinishing();
		// The impact is the START of the bounce: the cells squash in the frame of the click, not after the way back.
		reelState.symbols = [...targetSymbols];
		land();
		await placeY(defaultY + overshoot);
		await reelY.set(defaultY, { duration: BOUNCE_BACK_MS[showTier()], easing: sineOut });
		rest(targetSymbols);
		interruptible.clear();
	};

	/** everything standing still on `symbols` */
	const rest = (symbols: ReelSymbol[]) => {
		atRest = true;
		reelState.motion = 'stopped';
		reelState.anticipating = false;
		reelState.pushing = false;
		placeY(defaultY);
		prevSymbols = [...symbols];
		targetSymbols = [...symbols];
		paddingRawReel = reelOptions.initialSymbols;
		reelState.symbols = [...symbols];
	};

	const setSymbolsWithRawSymbols = (rawSymbols?: TRawSymbol[]) => rest(createReelSymbols(rawSymbols ?? []));

	/**
	 * rowPush: the whole reel gives a small hop, then drops one cell. The bottom cell leaves under the mask, `rawSymbol`
	 * comes in from above it. Resolves when the cells stand in their new rows. The tweens race a timer, so a background
	 * tab (no animation frames) still ends on the right board.
	 */
	const pushDown = async (rawSymbol: TRawSymbol, beat: PushBeat) => {
		const strip = [createReelSymbol({ rawSymbol, symbolIndex: 0 }), ...reelState.symbols.slice(0, length)];
		strip.forEach((symbol, index) => (symbol.symbolIndex = index));
		const from = defaultY - HEIGHT;
		reelState.symbols = strip;
		reelY.set(from, { duration: 0 });
		reelState.pushing = true;
		const move = (to: number, ms: number, easing: (value: number) => number) =>
			ms > 0 ? Promise.race([reelY.set(to, { duration: ms, easing }), waitForTimeout(ms + 250)]) : placeY(to);
		if (beat.delay > 0) await waitForTimeout(beat.delay * 1000);
		if (beat.hop > 0) await move(from - HEIGHT * 0.07, beat.hop * 1000, sineInOut);
		if (beat.pause > 0) await waitForTimeout(beat.pause * 1000);
		await move(defaultY, beat.fall * 1000, quadIn);
		rest(strip.slice(0, length));
		setState('land');
	};

	const stop = () => interruptible.interrupt();

	const readyToSpinEffect = () => {
		$effect(() => {
			if (reelY.current === defaultY) reelState.readyToSpin();
		});
	};

	return {
		reelIndex: reelOptions.reelIndex,
		symbolHeight: HEIGHT,
		onReelStopping: reelOptions.onReelStopping,
		reelLength: length,
		reelState,
		preSpin,
		prepareToSpin,
		spin,
		stop,
		pushDown,
		setSymbolsWithRawSymbols,
		readyToSpinEffect,
	};
}
