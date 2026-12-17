/**
 * The game's own emitter events. The presentation is state-driven
 * (stateGame / stateFx) and the book handlers own the clock, so what is left
 * here are the sound cues (named, muted in the grey interim: Sound.svelte) and
 * the board's stop / settle controls.
 */
export type EmitterEventSound =
	| { type: 'soundOnce'; name: string; forcePlay?: boolean }
	| { type: 'soundLoop'; name: string }
	| { type: 'soundStop'; name: string }
	| { type: 'soundMusic'; name: string }
	| { type: 'soundUiHover' };

export type EmitterEventBoard = { type: 'boardSettle'; board: import('./types').RawSymbol[][] };

export type EmitterEventGame = EmitterEventSound | EmitterEventBoard | { type: 'buyBonusConfirm' };
