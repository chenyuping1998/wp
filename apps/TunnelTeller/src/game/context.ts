import { setContextEventEmitter, getContextEventEmitter } from 'utils-event-emitter';
import { setContextXstate, getContextXstate } from 'utils-xstate';
import { setContextLayout, getContextLayout } from 'utils-layout';
import { setContextApp, getContextApp } from 'pixi-svelte';
import { stateMeta, stateConfig } from 'state-shared';

import { eventEmitter, type EmitterEvent } from './eventEmitter';
import { stateXstate, stateXstateDerived } from './stateXstate';
import { stateLayout, stateLayoutDerived } from './stateLayout';
import { stateApp } from './stateApp';

import { stateGame, stateGameDerived } from './stateGame.svelte';
import { TUNNEL_TELLER_BET_MODE_META } from './betModeMeta';
import { i18nDerived } from '../i18n/i18nDerived';

export const setContext = () => {
	stateConfig.useJurisdictionSocial = true;
	stateConfig.explainInsufficientBalance = true;
	stateConfig.replayAmountFallback = 1_000_000;
	setContextEventEmitter<EmitterEvent>({ eventEmitter });
	setContextXstate({ stateXstate, stateXstateDerived });
	setContextLayout({ stateLayout, stateLayoutDerived });
	setContextApp({ stateApp });

	// The buy screen offers exactly the maths' modes (betModeMeta.ts); the shared
	// template's defaults would expose buys this game does not have.
	stateMeta.betModeMeta = TUNNEL_TELLER_BET_MODE_META;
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
