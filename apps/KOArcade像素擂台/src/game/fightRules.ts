import type { HeroId } from './featureRules';

/**
 * KO Arcade's fight numbers (proposals/KOArcade像素擂台/SPEC.md §4-2). Mirrors
 * math-sdk/games/KOArcade像素擂台/game_config.py: OPP_HP, CHALLENGER_HP, LADDER, KO_SPINS, SFG_START_RUNG.
 * The book carries every hp / multiplier the game shows; these are for the HUD's bar length and the rules copy.
 */
export const OPP_HP = [12, 18, 24, 30, 40] as const;
export const CHALLENGER_HP = 25;
export const LADDER = [1, 2, 3, 5, 8, 10, 15, 25, 50, 100, 200] as const;
export const KO_SPINS = 2;
export const SFG_START_MULT = LADDER[3];
/** ultra_bonus (500x, 12-18): the same fight from x8 (UFG_START_RUNG 4); the book's bonusType is still SFG */
export const UFG_START_MULT = LADDER[4];
/** active mode fight_chance: the free game 4x as often as in the base game (game_config ACTIVE) */
export const FIGHT_CHANCE_FACTOR = 4;
export const BOSS_INDEX = OPP_HP.length - 1;
/** a SUPER MOVE throws 1..SUPER_MAX_HITS punches; super_move always SUPER_BUY_HITS (game_config.features) */
export const SUPER_MAX_HITS = 3;
export const SUPER_BUY_HITS = 3;
/** active modes super_every / double_super: every spin a SUPER MOVE of this many punches */
export const SUPER_ONE_HITS = 1;
export const SUPER_TWO_HITS = 2;
/**
 * 12-21: the multipliers a SUPER MOVE can carry in the one-spin super modes (super_move, super_every,
 * double_super; game_config.SUPER_MULT). It multiplies the whole spin; the base game and the free games have none.
 */
export const SUPER_POWERS = [2, 3, 5, 10, 25, 50, 100] as const;

/** full hp of opponent `index` (0-based; past the boss every challenger has CHALLENGER_HP) */
export const hpOf = (index: number) => (index < OPP_HP.length ? OPP_HP[index] : CHALLENGER_HP);
export const isChallenger = (index: number) => index >= OPP_HP.length;

/** the opponents' names (美術需求單 §3, English in every language) */
export const OPPONENT_NAMES = ['STREET PUNK', 'SUMO KING', 'SHADOW NINJA', 'CHAMP', 'MECHA TITAN'] as const;
export const opponentName = (index: number) =>
	index < OPPONENT_NAMES.length ? OPPONENT_NAMES[index] : `CHALLENGER ${index - OPPONENT_NAMES.length + 1}`;

/**
 * The player's fighter. The pick keeps Hero Squad's three slot ids (heroPick.svelte.ts, localStorage) so the
 * pick plumbing is untouched; each slot is now a fighter (美術需求單 §2-1).
 */
export type FighterId = 'master' | 'wrestler' | 'robot';
export const FIGHTER_OF_PICK: Record<HeroId, FighterId> = { knight: 'master', archer: 'wrestler', mage: 'robot' };
export const FIGHTER_NAME: Record<FighterId, string> = { master: 'DRUNKEN MASTER', wrestler: 'WRESTLER', robot: 'BOXING ROBOT' };
export const FIGHTER_SUPER: Record<FighterId, string> = {
	master: 'DRUNKEN SWEEP',
	wrestler: 'CLOTHESLINE CRASH',
	robot: 'ROCKET UPPERCUT',
};
/** each fighter's colour (美術需求單 §1-2 專屬色, palette_koarcade.json) */
export const FIGHTER_COLOUR: Record<FighterId, number> = { master: 0xfc8703, wrestler: 0xf03d8a, robot: 0x35f4f5 };
/** placeholder art (batch 0 direction sheets, design/cels/ko_batch0.py) until the drawn frames arrive */
export const FIGHTER_ART: Record<FighterId, string> = { master: 'koMaster', wrestler: 'koWrestler', robot: 'koRobot' };
export const OPPONENT_ART = 'koBoss';
/** art canvases (art px) and where the feet stand, so every figure stands on one line */
export const FIGURE_CANVAS = { fighter: { size: 160, foot: 150 }, opponent: { size: 240, foot: 230 } } as const;
