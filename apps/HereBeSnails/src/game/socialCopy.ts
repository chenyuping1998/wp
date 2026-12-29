import { stateUrlDerived } from 'state-shared';

import table from './socialCopy.json';

/**
 * The tables of words (snailCopy.json, i18nText.ts) are written for real-money play. In social play, which is always English,
 * the pay-words in them are replaced on the way out: socialCopy.json, first match first, capitals kept. The guard
 * (design/check_social_words.mjs) reads every English line through the same list.
 */
const RULES = table.map(([from, to]) => [new RegExp(from, 'gi'), to] as const);

export const socialWords = (text: string) =>
	RULES.reduce((line, [from, to]) => line.replace(from, (was) => (was.length > 1 && was === was.toUpperCase() ? to.toUpperCase() : to)), text);

export const forPlay = (text: string) => (stateUrlDerived.social() ? socialWords(text) : text);
