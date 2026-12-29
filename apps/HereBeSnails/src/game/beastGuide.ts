import { symbolName } from './betModeMeta';
import config from './config';
import { BOSS_STAGES, formatNumberIn, rangeIn } from './featureRules';
import { say, type CopyKey } from './say';

/**
 * Who sits in the margin, as the rules page prints it: what each beast fears, its health, and what it gives when it is
 * defeated, in the base game and in HEAD COUNT. All of it is read from the maths' own rewards table (config.feature).
 */
const { beasts, rewards, transform } = config.feature;
type Game = keyof typeof rewards;

/** every reward this beast can give there: one of them is drawn */
const rewardLines = (lang: string, game: Game, beast: string): string[] => {
	const row = rewards[game].find((reward) => reward.beast === beast);
	if (!row) return [];
	// the snail's is the feature; what a second one gives in the same spin is told in `rules.snail`
	if (beast === 'SNAIL' && game === 'basegame') return [say('reward.feature')];
	const become = (range: readonly number[], symbol: string) => say('reward.become', { n: rangeIn(lang, range), symbol: symbolName(symbol) });
	return [
		...(row.wilds[1] ? [become(row.wilds, 'W')] : []),
		...(row.symbols[1] ? [become(row.symbols, (transform as Record<string, string>)[beast])] : []),
		...(row.bigWild ? [say('reward.block')] : []),
		say('reward.amount', { n: rangeIn(lang, row.prize) }),
		...(row.addSpins ? [say('reward.spins', { n: row.addSpins })] : []),
	];
};

export const stageLines = (lang: string) => BOSS_STAGES.map(({ damage, prize }) => say('stage.line', { damage, prize: formatNumberIn(lang, prize) }));

export type GuideRow = { key: string; name: string; fears: { symbol: string; name: string }; health: number; base: string[]; season: string[]; prize: string[] };
export const beastGuide = (lang: string): GuideRow[] =>
	beasts.map((beast) => {
		const base = rewardLines(lang, 'basegame', beast.name);
		return {
			key: beast.name.toLowerCase(),
			name: say(`beast.${beast.name}` as CopyKey),
			fears: { symbol: beast.symbol, name: symbolName(beast.symbol) },
			health: beast.hp,
			base,
			season: rewardLines(lang, 'season', beast.name),
			// The Lion and The Owl give no reward: a prize for the damage they took
			prize: base.length ? [] : stageLines(lang),
		};
	});
