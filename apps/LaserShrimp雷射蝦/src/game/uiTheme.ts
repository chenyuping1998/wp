import { setUiTheme } from 'components-ui-pixi';
import { stateConfig } from 'state-shared';
import SplitBar from '../components/ui/SplitBar.svelte';
import { BAR_FONT } from './fonts';

// Bar v4 (components/ui/SplitBar, from wp/tools/ui-bar-v4): info + buy in the
// bottom-left corner, bet controls bottom-right, WIN alone at the foot centre.
// Palette from the salvage bezel: deep teal plates, brass trim, cyan readouts.
setUiTheme({
	customLayout: SplitBar,
	barHeight: 190,
	betBarLayout: 'compactBottom',
	fontFamily: BAR_FONT,
	fontWeight: '800',
	buyBonusHideInFreeSpins: true,
	turboTiers: 2,
	buttonFill: 0x123842,
	buttonFillLight: 0x5ff6ff,
	buttonFillActive: 0x1e6a70,
	buttonFillDisabled: 0x123842,
	buttonBorder: 0xd9a531,
	buttonIconFill: 0xf2fbfa,
	buttonIconStroke: 0x061a22,
	betFill: 0x0a2a33,
	betBorder: 0xd9a531,
	panelFill: 0x0a2a33,
	panelBorder: 0xd9a531,
	labelFill: 0x5ff6ff,
	balanceLabelFill: 0xd6eef0,
	valueFill: 0xf4fbfb,
	valueStroke: 0x061a22,
	valueShadow: 0x020c10,
	winAccent: { border: 0x5ff6ff, label: 0x5ff6ff },
	betAccent: { border: 0xd9a531, label: 0xffd36a },
	platformUx: {
		betRepeatMs: 0,
		betToSpinCooldownMs: 500,
		idleReminderMs: 0,
		idlePulseMs: 2000,
		shortcuts: true,
		keybindThrottleMs: 100,
		closePanelsOnSpin: true,
	},
});

// A player who cannot afford the bet is told so (paired with ModalMessage).
stateConfig.explainInsufficientBalance = true;
