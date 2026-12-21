/**
 * KO Arcade 12-19 (動畫需求單 §4 ②): the KO slow motion. A game clock that runs at `scale` × real time; the fight
 * figures (FightFigure) and HeroStage's effects read it instead of performance.now() / the raw ticker, so a KO can
 * drop them to 0.3× and bring them back without a jump (the clock stays continuous; afterwards it simply runs a
 * little behind real time). Anything published to the rest of the game in real time converts with `toReal`.
 */
let scale = 1;
let realAt = typeof performance !== 'undefined' ? performance.now() : 0;
let gameAt = realAt;

/** the game clock now (ms) */
export const gameNow = () => gameAt + (performance.now() - realAt) * scale;

/** the game clock at real time `real` (ms), for tickers that hand in their own timestamp */
export const gameAtReal = (real: number) => gameAt + (real - realAt) * scale;

/** a game-clock time (ms) as the real time it will be reached */
export const toReal = (game: number) => performance.now() + (game - gameNow()) / scale;

export const timeScale = () => scale;

export const setTimeScale = (next: number) => {
	const now = performance.now();
	gameAt = gameAt + (now - realAt) * scale;
	realAt = now;
	scale = Math.max(0.05, next);
};
