import { stateUrlDerived } from 'state-shared';

import copy from './snailCopy.json';
import { forPlay } from './socialCopy';

/**
 * The game's own words, in the player's language (snailCopy.json, design/sync_copy.py). `{name}` placeholders are filled
 * from `vars`: every number comes from the maths config. A language or a line that is not there yet reads English.
 * Social play is English (stateUrlDerived.lang() says so already), without the pay-words (socialCopy.ts).
 */
export type CopyKey = keyof (typeof copy)['en'];
const TABLES: Record<string, Partial<Record<CopyKey, string>>> = copy;

export const sayIn = (lang: string, key: CopyKey, vars?: Record<string, string | number>) => {
	const text = TABLES[lang]?.[key] ?? copy.en[key];
	return vars ? text.replace(/\{(\w+)\}/g, (hole, name) => (name in vars ? String(vars[name]) : hole)) : text;
};
export const say = (key: CopyKey, vars?: Record<string, string | number>) => forPlay(sayIn(stateUrlDerived.lang(), key, vars));
