import { setContextEventEmitter } from 'utils-event-emitter';
import { setContextXstate } from 'utils-xstate';
import { setContextLayout } from 'utils-layout';
import { setContextApp } from 'pixi-svelte';
import { stateMeta } from 'state-shared';
import { BET_MODES, MAX_WIN_MULTIPLIER } from './math-config';
import { stateLayout, stateLayoutDerived } from './stateLayout';
import { stateXstate, stateXstateDerived } from './stateXstate';
import { stateApp } from './stateApp';
import { eventEmitter } from './eventEmitter';

export function setContext() {
  setContextApp({ stateApp });
  setContextLayout({ stateLayout, stateLayoutDerived });
  setContextXstate({ stateXstate, stateXstateDerived });
  setContextEventEmitter({ eventEmitter });
  stateMeta.betModeMeta = Object.fromEntries(BET_MODES.map(({ name, label, cost, startingScans }) => [
    name.toUpperCase(),
    {
      mode: name.toUpperCase(), costMultiplier: cost, type: startingScans ? 'buy' : cost > 1 ? 'activate' : 'default',
      parent: '', children: '', maxWin: MAX_WIN_MULTIPLIER,
      assets: { icon: '', button: '', volatility: '', dialogImage: '', dialogVolatility: '' },
      text: { title: label, dialog: '', description: '', button: label, tickerIdle: label, tickerSpin: label },
    },
  ]));
}

export const getContext = () => ({ eventEmitter, stateLayout, stateLayoutDerived, stateXstateDerived, stateApp });
