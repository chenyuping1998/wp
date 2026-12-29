import { stateUrlDerived } from 'state-shared';

import { forPlay } from './socialCopy';
import copy from './swanCopy.json';

/**
 * The game's own words, in the player's language (design/sync_copy.py writes swanCopy.json from
 * new-games/early-bid/i18n). `{name}` placeholders are filled from `vars`: every number comes from the maths config.
 * Social play is English (stateUrlDerived.lang() says so already), without the pay-words (socialCopy.ts).
 */
export type CopyKey = keyof (typeof copy)['en'];
const TABLES = copy as Record<string, Record<CopyKey, string>>;

export const sayIn = (lang: string, key: CopyKey, vars?: Record<string, string | number>) => {
	const text = TABLES[lang]?.[key] ?? TABLES.en[key];
	return vars ? text.replace(/\{(\w+)\}/g, (hole, name) => (name in vars ? String(vars[name]) : hole)) : text;
};
export const say = (key: CopyKey, vars?: Record<string, string | number>) => forPlay(sayIn(stateUrlDerived.lang(), key, vars));
