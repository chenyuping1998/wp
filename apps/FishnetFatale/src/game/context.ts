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
import { MEDUSA_GAZE_BET_MODE_META } from './betModeMeta';
import { i18nDerived } from '../i18n/i18nDerived';

export const setContext = () => {
	// Engine [77]: social wording when the RGS says the jurisdiction is a social casino, not only with ?social=true
	// (12-13 self-check; Tunnel Teller / Starboard set it the same way)
	stateConfig.useJurisdictionSocial = true;
	setContextEventEmitter<EmitterEvent>({ eventEmitter });
	setContextXstate({ stateXstate, stateXstateDerived });
	setContextLayout({ stateLayout, stateLayoutDerived });
	setContextApp({ stateApp });

	// Restrict the buy screen to the modes the Medusa Gaze math supports
	// (base + 200x bonus); otherwise the shared template defaults expose extra
	// unplayable buy options.
	stateMeta.betModeMeta = MEDUSA_GAZE_BET_MODE_META;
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
