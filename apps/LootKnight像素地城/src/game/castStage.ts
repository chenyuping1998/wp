import type { CastAct, CastWho } from './castActs';

/**
 * Who stands beside the board right now (12-25). The figure on the board (PixelFigure, `fx`) signs in when it mounts and
 * out when it goes: the win phrase asks how long its wind-up takes from the pose it is in, and the lines ask where the
 * blade (the staff's orb) is when they leave it. Nobody there (portrait phones without room, a card on screen): null,
 * and the lines start by themselves.
 */
export type CastStage = {
	who: CastWho;
	/** ms from now to the act's key if it were cued now */
	leadMs(act: Exclude<CastAct, 'rest'>, quick: boolean): number;
	/** where the lines leave the figure on the cut, in global (stage) coordinates */
	hand(): { x: number; y: number } | null;
};

export const castStage: { current: CastStage | null } = { current: null };
