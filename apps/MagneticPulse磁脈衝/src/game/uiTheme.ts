import { setUiTheme } from 'components-ui-pixi';
import { stateConfig } from 'state-shared';
import MummyBar from '../components/ui/MummyBar.svelte';
import { BAR_FONT } from './fonts';

setUiTheme({
 customLayout: MummyBar,
 barHeight: 190,
 betBarLayout: 'compactBottom',
 fontFamily: BAR_FONT,
 fontWeight: '800',
 buyBonusHideInFreeSpins: true,
 turboTiers: 2,
 platformUx: {
  betRepeatMs: 0, betToSpinCooldownMs: 500, idleReminderMs: 0, idlePulseMs: 2000,
  shortcuts: true, keybindThrottleMs: 100, closePanelsOnSpin: true,
 },
});
stateConfig.explainInsufficientBalance = true;
