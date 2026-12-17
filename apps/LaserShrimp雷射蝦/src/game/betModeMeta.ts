import assets from './assets';
import type { BetModeData } from 'state-shared';
import config from './config';

type ModeKey = keyof typeof config.betModes;

const titles: Record<ModeKey, string> = {
	base: 'STANDARD',
	activate5: 'SIGNAL BOOST',
	activate10: 'SIGNAL SURGE',
	bonus200: 'DEEP SALVAGE',
	bonus300: 'OVERDRIVE',
};

const dialogs: Record<ModeKey, string> = {
	base: 'Standard spins.',
	activate5: '',
	activate10: '',
	bonus200: 'Start 12 Free Spins. The first three spins fire both shots at the same symbol to lock a Wild.',
	bonus300: 'Start 16 Free Spins. The first three spins fire both shots at the same symbol to lock a Wild.',
};

const descriptions: Record<ModeKey, string> = {
	base: 'STANDARD SPINS',
	activate5: '',
	activate10: '',
	bonus200: '12 FREE SPINS · 3 LOCK SHOTS',
	bonus300: '16 FREE SPINS · 3 LOCK SHOTS',
};

function mode(key: ModeKey): BetModeData {
	const settings = config.betModes[key];
	const { cost, activation, buyBonus, guaranteedShots } = settings;
	const icon = buyBonus ? assets.symW.src : activation ? assets.symE.src : assets.symS.src;
	return {
		mode: key.toUpperCase(),
		costMultiplier: cost,
		type: activation ? 'activate' : buyBonus ? 'buy' : 'default',
		parent: '',
		children: '',
		maxWin: settings.max_win,
		assets: { icon, button: icon, volatility: '', dialogImage: icon, dialogVolatility: '' },
		text: {
			title: titles[key],
			dialog: activation
				? `Exactly ${guaranteedShots} laser shots on every main-game spin, even without an Energy Cell. A spin can still return zero. Each spin costs ${cost}× the base amount until you turn the mode off.`
				: dialogs[key],
			description: activation ? `${guaranteedShots} LASER SHOTS PER SPIN` : descriptions[key],
			button: (activation ? 'ACTIVATE ' : 'PLAY ') + cost + '×',
			tickerIdle: titles[key],
			tickerSpin: titles[key],
		},
	};
}

export const LASER_SHRIMP_BET_MODES: Record<string, BetModeData> = Object.fromEntries(
	(Object.keys(config.betModes) as ModeKey[]).map((key) => [key.toUpperCase(), mode(key)]),
);
