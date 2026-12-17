import assets from './assets';
import type { BetModeData } from 'state-shared';
import config from './config';

const titles={base:'BASE',bonus:'FREE SPINS',super:'SUPER FREE SPINS',ultra:'ULTRA FREE SPINS',
 charge:'MAGNETIC CHARGE',overdrive:'MAGNETIC OVERDRIVE'} as const;

function mode(key:keyof typeof config.betModes):BetModeData {
 const settings=config.betModes[key];
 const {cost,startSpins,startMeter,activation,buyBonus}=settings;
 const dialog=buyBonus
  ? `Play ${startSpins} free spins with a starting multiplier of ×${startMeter}. The multiplier carries between free spins.`
  : key==='overdrive'
   ? 'Each spin lands a Pulse Core. Pulses favor more conductive cells and have a higher chance of a ×3 column hit.'
   : 'Each spin lands a Pulse Core.';
 return {
  mode:key.toUpperCase(),costMultiplier:cost,type:activation?'activate':buyBonus?'buy':'default',parent:'',children:'',
  maxWin:settings.max_win,
  assets:{icon:buyBonus?assets.mgS.src:assets.mgP.src,button:assets.mgP.src,volatility:'',dialogImage:assets.mgP.src,dialogVolatility:''},
  text:{
   title:titles[key],
   dialog:activation?`${dialog} Each spin costs ${cost}× the base amount until you turn the mode off.`:dialog,
   description:buyBonus?`${startSpins} SPINS · START ×${startMeter}`:key==='overdrive'?'PULSE CORE · STRONGER PULSE':'PULSE CORE EACH SPIN',
   button:(activation?'ACTIVATE ':'PLAY ')+cost+'×',
   tickerIdle:titles[key],tickerSpin:titles[key],
  },
 };
}
export const MAGNETIC_PULSE_BET_MODES:Record<string,BetModeData>=Object.fromEntries(
 (Object.keys(config.betModes) as (keyof typeof config.betModes)[]).map(key=>[key.toUpperCase(),mode(key)]),
);
