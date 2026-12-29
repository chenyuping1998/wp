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
import { PICKLE_PANIC_BET_MODE_META } from './betModeMeta';
import { i18nDerived } from '../i18n/i18nDerived';

export const setContext = () => {
	setContextEventEmitter<EmitterEvent>({ eventEmitter });
	setContextXstate({ stateXstate, stateXstateDerived });
	setContextLayout({ stateLayout, stateLayoutDerived });
	setContextApp({ stateApp });

	// Restrict the buy screen to the modes the Go Bananas math supports
	// (base + 200x bonus + 500x superbonus + 50x hold and spin); otherwise the shared template
	// defaults expose extra unplayable buy options.
	stateMeta.betModeMeta = PICKLE_PANIC_BET_MODE_META;

	// 12-29 (Engine [77], preflight A26): social play may be named only by authenticate's jurisdiction.socialCasino, with
	// no ?social=true in the address. Every reader of social() mounts after Authenticate has answered.
	stateConfig.useJurisdictionSocial = true;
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
