import { stateUrlDerived } from 'state-shared';
import config from './config';
import assets from './assets';
import { socialTerms } from './socialTerms';
import { AMMO } from './ammoFx';

// The short Game Info panel: core play, modes, RTP and the top result. The
// full pay table keeps its own entry (ui/GameInfo tab).
export function createGameInfo() {
	const T = socialTerms();
	const zh = stateUrlDerived.lang() === 'zh' && !T.social;
	const pick = (en: string, cn: string) => (zh ? cn : en);
	const spins = config.betModes.base.startSpins;
	const labels: Record<string, [string, string]> = {
		H1: ['Crystal Cluster', '能量晶簇'],
		H2: ['Sonar Coil', '聲納線圈'],
		H3: ['Golden Shell', '黃金貝殼'],
		L1: ['Sample Capsule', '樣本膠囊'],
		L2: ['Glow Coral', '發光珊瑚'],
	};
	const tiers = [3, 4, 5, 6];
	const tierLabels = tiers.map(String);
	const entries = config.symbols as unknown as Record<string, { paytable: Record<string, number>[] | null }>;
	const symbols = Object.entries(labels).map(([name, label]) => ({
		label: pick(label[0], label[1]),
		src: assets[('sym' + name) as keyof typeof assets].src,
		values: tiers.map((n) => entries[name].paytable?.find((p) => n in p)?.[n] ?? 0),
	}));
	const sections = [
		{
			src: assets.symH1.src,
			title: pick('36 lines', '36 條線'),
			body: pick(
				'3 to 6 matching symbols from the left reel pay along any of 36 fixed lines. Wilds substitute for paying symbols. Each line pays its best result.',
				'從最左軸起連續 3 到 6 個同款獎圖，沿 36 條固定線給分。Wild 可替代普通獎圖。每條線取最高結果。',
			),
		},
		{
			src: assets.symE.src,
			title: pick('Twin blasters', '雙槍'),
			body: pick(
				'In Standard mode, an Energy Cell fires two shots. Two or more Cells add a third shot at the first target. Activated spins use a fixed shot count. Extra contacts belong to the original shot.',
				'標準模式中，一枚能源芯觸發兩發。兩枚以上讓第三發打回第一發目標。啟用模式固定開槍發數，彈種的追加命中算同一發。',
			),
		},
		{
			src: assets.symE.src,
			title: pick('Ammunition', '彈種'),
			body: pick(
				'Standard hits one target. Echo hits it again. Pierce continues along its row. Split hits above and below. Arc jumps to an already charged cell. Free Spins add Sonar (charges up to two uncharged neighbors), Magnet (can replace the lowest lock when creating a Wild), and Overload (rises two steps on a charged cell).',
				'普通彈打單格，回波彈回打原格，穿透彈沿列前進，分裂彈打上下鄰格，導電彈跳至已充能格。免費轉另有聲納彈（充能最多兩個鄰格）、磁鎖彈（形成 Wild 時可換下最低鎖格）及過載彈（已充能格升兩階）。',
			),
		},
		{
			src: assets.symW.src,
			title: pick('Overcharge', '加乘'),
			body: pick(
				'A standard hit gives ×2, then ×4 Wild, ×8 and ×16. A winning line adds the multipliers on its cells. Main-game multipliers reset every spin.',
				'普通命中依序給 ×2、×4 Wild、×8、×16。得分線加總線上格子的倍率，主遊戲倍率每轉重置。',
			),
		},
		{
			src: assets.symS.src,
			title: pick('Free Spins', '免費遊戲'),
			body: pick(
				`4 Beacons award ${spins} Free Spins. Every spin fires at least two shots. Wilds made in Free Spins lock with their multiplier until the end, up to ${config.maxLocks}. Every 3 Beacons add 2 more spins.`,
				`4 枚訊標開 ${spins} 次免費遊戲。每轉至少兩發。免費遊戲中形成的 Wild 連同倍率鎖到結束，最多 ${config.maxLocks} 格。每累積 3 枚訊標加 2 轉。`,
			),
		},
	];
	const rtp = (value: number) => (value * 100).toFixed(2) + '%';
	const max = (value: number) => new Intl.NumberFormat(zh ? 'zh-TW' : 'en-US').format(value) + '×';
	const base = config.betModes.base;
	const modeLabels: Record<keyof typeof config.betModes, string> = {
		base: pick('Standard', '標準'),
		activate5: pick('Signal Boost', '訊號增強'),
		activate10: pick('Signal Surge', '訊號激增'),
		bonus200: pick('Deep Salvage', '深海打撈'),
		bonus300: pick('Overdrive', '超載'),
	};
	const modes = (Object.keys(config.betModes) as (keyof typeof config.betModes)[]).map((key) => {
		const mode = config.betModes[key];
		const detail = mode.buyBonus
			? pick(`${mode.startSpins} Free Spins, 3 lock shots`, `${mode.startSpins} 次免費遊戲，前三轉鎖格射擊`)
			: mode.activation
				? pick(
					`${mode.guaranteedShots} laser shots every main-game spin. A spin can return zero.`,
					`主遊戲每轉固定 ${mode.guaranteedShots} 發雷射，仍可能得 0 分。`,
				)
				: '';
		return { label: modeLabels[key], detail, entry: mode.cost };
	});
	// Front of the info page: hero card, three-step quick guide, and the ammunition as chips.
	const hero = { bg: assets.bgBase.src, cast: assets.captain.src, tagline: pick('Aim · Fire · Salvage', '瞄準 · 開火 · 打撈') };
	const quickLabel = pick('Quick guide', '三步上手');
	const jumpLabel = pick('Jump to', '快速跳轉');
	const quick = [
		{ src: assets.symH1.src, title: pick('3+ in a line', '連線 3 個以上'), text: pick('3 to 6 from the left, on 36 lines.', '從左起 3 到 6 個，36 條線。') },
		{ src: assets.symE.src, title: pick('Fire!', '開火！'), text: pick('Energy Cells fire. Hits charge ×2 up to ×16.', '能源芯開槍，命中從 ×2 升到 ×16。') },
		{ src: assets.symS.src, title: pick('Free Spins', '免費遊戲'), text: pick(`4 Beacons = ${spins} spins. Wilds lock.`, `4 枚訊標 = ${spins} 轉，Wild 鎖格。`) },
	];
	const hex = (n: number) => '#' + n.toString(16).padStart(6, '0');
	const ammoNames: Record<string, string> = { standard: '普通', echo: '回波', pierce: '穿透', split: '分裂', arc: '導電', sonar: '聲納', magnet: '磁鎖', overload: '過載' };
	const chips: Record<number, { label: string; color: string }[]> = {
		2: Object.entries(AMMO).map(([key, value]) => ({ label: zh ? ammoNames[key] : value.title[0] + value.title.slice(1).toLowerCase(), color: hex(value.color) })),
	};
	return {
		hero, quick, quickLabel, jumpLabel, chips,
		title: 'LASER SHRIMP',
		rulesLabel: pick('Game rules', '遊戲說明'),
		tableLabel: T.social ? 'Win table' : pick('Pay table', '賠率表'),
		navLabel: pick('Game information', '遊戲資訊'),
		closeLabel: pick('Close information', '關閉資訊'),
		boardLabel: pick('Board', '盤面'),
		board: '6 × 4',
		rtp: rtp(base.rtp),
		max: max(base.max_win),
		maxLabel: pick('Maximum result', '最高結果'),
		multipleNote: pick('Pay-table and maximum results use multiples of the base amount.', '賠率表與最高結果以基本金額的倍數表示。'),
		symbolLabel: pick('Symbol', '獎圖'),
		tierLabels,
		symbols,
		sections: sections as { src: string; title: string; body: string; example?: string }[],
		modes,
		modesLabel: pick('Game modes', '遊戲模式'),
		modeLabel: pick('Mode', '模式'),
		entryLabel: pick('Entry multiple', '入場倍數'),
	};
}
