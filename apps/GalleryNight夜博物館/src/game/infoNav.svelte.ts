/**
 * 12-11 Game Info 分頁（照 Benthic Bounty：一排分頁＋底部 ◀ ● ● ● n/N ▶，不再一路長捲動）。
 * 獎表與規則是兩個 modal，但分頁列是同一排：點到另一邊的分頁就換 modal，並在這裡記下要開哪一頁。
 */
import { stateModal } from 'state-shared';
import { i18nDerived } from 'components-ui-pixi';
import { getSocialTerms } from './socialTerms';
import { commonText, rulesLang } from './rulesCommon';
import { gameText, gameTextEn } from './i18nText';
import { stateUrlDerived } from 'state-shared';
import config from './config';

export type InfoTab = { id: string; label: string; modal: 'payTable' | 'gameRules' };

export const infoNav = $state({ page: '' });

export const infoTabs = (): InfoTab[] => {
	const social = stateUrlDerived.social();
	const C = commonText(rulesLang(), getSocialTerms(), social);
	const t = (k: 'tabFeatures' | 'tabModes' | 'gameInfo') => (social ? gameTextEn(k) : gameText(k));
	return [
		{ id: 'symbols', label: i18nDerived.payTable(), modal: 'gameRules' },
		{ id: 'lines', label: C.ptLinesTitle(Object.keys(config.paylines).length), modal: 'gameRules' },
		{ id: 'features', label: t('tabFeatures'), modal: 'gameRules' },
		{ id: 'modes', label: t('tabModes'), modal: 'gameRules' },
		{ id: 'how', label: C.howTitle, modal: 'gameRules' },
		{ id: 'controls', label: C.controlsTitle, modal: 'gameRules' },
	];
};

export const openInfoTab = (tab: InfoTab) => {
	infoNav.page = tab.id;
	if (stateModal.modal?.name !== tab.modal) stateModal.modal = { name: tab.modal };
};

/** 12-11：info 與 paytable 合成一個 GAME INFO（使用者），標題與選單列用這個 */
export const gameInfoLabel = () => (stateUrlDerived.social() ? gameTextEn('gameInfo') : gameText('gameInfo'));
