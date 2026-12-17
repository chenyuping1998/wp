import { setUiTheme } from 'components-ui-pixi';
import { stateConfig } from 'state-shared';
import SplitBar from '../components/ui/SplitBar.svelte';
import { BAR_FONT } from './fonts';

setUiTheme({
  customLayout: SplitBar,
  customLayoutOwnsReplay: true,
  betBarLayout: 'compactBottom',
  barHeight: 190,
  fontFamily: BAR_FONT,
  fontWeight: '800',
  buyBonusHideInFreeSpins: true,
});
stateConfig.explainInsufficientBalance = true;
