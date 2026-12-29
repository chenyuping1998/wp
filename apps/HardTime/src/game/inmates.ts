import type { Inmate } from './stateGame.svelte';
import config from './config';

/**
 * The three inmates the player can pick between (SPEC「選角：三位囚犯」).
 *
 * Each one is a base-play mode of its own with its own maths, all at 1.0x. The
 * boss IS the maths that has always shipped (`base`); the digger's and the
 * bruiser's do not exist yet, so everything about them that the maths decides
 * is read from config.betModes and shown as a dash until it is there. Never
 * type a number for them here.
 */
export type InmateSpec = {
	id: Inmate;
	/** the maths mode in config.betModes, and the key the bet machine sends */
	configKey: keyof typeof config.inmates;
	mode: string;
	/** a proper name: the same in every language, like Lockdown / Riot / Breakout */
	name: string;
	/** 1 low, 2 medium, 3 high */
	volatility: 1 | 2 | 3;
};

export const INMATE_SPECS: InmateSpec[] = [
	{ id: 'prisoner', configKey: 'base', mode: 'BASE', name: 'THE BOSS', volatility: 1 },
	{ id: 'digger', configKey: 'digger', mode: 'DIGGER', name: 'THE DIGGER', volatility: 2 },
	{ id: 'bruiser', configKey: 'bruiser', mode: 'BRUISER', name: 'THE BRUISER', volatility: 3 },
];

type ModeNumbers = { cost: number; rtp: number; max_win: number };
const betModes = config.betModes as unknown as Record<string, ModeNumbers | undefined>;

export const inmateSpec = (id: Inmate): InmateSpec => INMATE_SPECS.find((spec) => spec.id === id) ?? INMATE_SPECS[0];

/** The maths' own numbers for an inmate, or undefined while his mode is not built. */
export const inmateNumbers = (spec: InmateSpec) => betModes[spec.configKey];

/** Whose base mode this is, or null for a feature buy (all three share those). */
export const inmateOfMode = (mode: string | undefined): Inmate | null =>
	INMATE_SPECS.find((spec) => spec.mode === mode?.toUpperCase())?.id ?? null;

/** What the bet machine should send for him; the boss's mode until his own exists. */
export const modeOfInmate = (id: Inmate): string => {
	const spec = inmateSpec(id);
	return inmateNumbers(spec) ? spec.mode : 'BASE';
};

/** Every inmate has his maths: the pick screen can be shown to players. */
export const inmateMathsReady = INMATE_SPECS.every((spec) => inmateNumbers(spec) !== undefined);
