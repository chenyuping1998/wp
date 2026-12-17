import { setContextEventEmitter, getContextEventEmitter } from 'utils-event-emitter';
import { setContextXstate, getContextXstate } from 'utils-xstate';
import { setContextLayout, getContextLayout } from 'utils-layout';
import { setContextApp, getContextApp } from 'pixi-svelte';
import { stateConfig, stateMeta } from 'state-shared';

import { eventEmitter, type EmitterEvent } from './eventEmitter';
import { stateXstate, stateXstateDerived } from './stateXstate';
import { stateLayout, stateLayoutDerived } from './stateLayout';
import { stateApp } from './stateApp';

import { stateGame, stateGameDerived } from './stateGame.svelte';
import { TAN_LINES_BET_MODE_META } from './betModeMeta';
import { i18nDerived } from '../i18n/i18nDerived';

export const setContext = () => {
	// Engine [77]: social wording when the RGS says the jurisdiction is a social casino, not only with ?social=true
	// (12-17 self-check; Fishnet Fatale / Tunnel Teller set it the same way)
	stateConfig.useJurisdictionSocial = true;
	setContextEventEmitter<EmitterEvent>({ eventEmitter });
	setContextXstate({ stateXstate, stateXstateDerived });
	setContextLayout({ stateLayout, stateLayoutDerived });
	setContextApp({ stateApp });

	// Restrict the bet modes to the seven the Tan Lines math has (base, two
	// antes, four buys); otherwise the shared template defaults expose extra
	// unplayable buy options.
	stateMeta.betModeMeta = TAN_LINES_BET_MODE_META;
};

export const getContext = () => ({
	...getContextEventEmitter<EmitterEvent>(),
	...getContextLayout(),
	...getContextXstate(),
	...getContextApp(),
	stateGame,
	stateGameDerived,
	i18nDerived,
});
