import { stateUrlDerived } from 'state-shared';

/** The words of the bet bar's own panels (ui/GlassSheet.svelte and what stands in it), in the game's 16 languages. */
const TEXTS = {
	start: {
		ar: 'ابدأ', de: 'START', en: 'START', es: 'EMPEZAR', fr: 'DÉMARRER',
		id: 'MULAI', ja: 'スタート', ko: '시작', pl: 'START', pt: 'INICIAR',
		ru: 'СТАРТ', tr: 'BAŞLA', vi: 'BẮT ĐẦU', zh: '開始', fi: 'ALOITA', hi: 'शुरू करें',
	},
	back: {
		ar: 'رجوع', de: 'ZURÜCK', en: 'BACK', es: 'VOLVER', fr: 'RETOUR',
		id: 'KEMBALI', ja: '戻る', ko: '돌아가기', pl: 'WRÓĆ', pt: 'VOLTAR',
		ru: 'НАЗАД', tr: 'GERİ', vi: 'QUAY LẠI', zh: '返回', fi: 'TAKAISIN', hi: 'वापस',
	},
	betBase: {
		ar: 'الرهان الأساسي', de: 'GRUNDEINSATZ', en: 'BASE BET', es: 'APUESTA BASE', fr: 'MISE DE BASE',
		id: 'TARUHAN DASAR', ja: '基本ベット', ko: '기본 베팅', pl: 'ZAKŁAD PODSTAWOWY', pt: 'APOSTA BASE',
		ru: 'БАЗОВАЯ СТАВКА', tr: 'TEMEL BAHİS', vi: 'CƯỢC CƠ BẢN', zh: '基本投注', fi: 'PERUSPANOS', hi: 'मूल दांव',
	},
	betTotal: {
		ar: 'الإجمالي لكل دورة', de: 'GESAMT PRO SPIN', en: 'TOTAL PER SPIN', es: 'TOTAL POR GIRO', fr: 'TOTAL PAR TOUR',
		id: 'TOTAL PER PUTARAN', ja: '1スピンあたりの合計', ko: '스핀당 합계', pl: 'ŁĄCZNIE NA OBRÓT', pt: 'TOTAL POR RODADA',
		ru: 'ИТОГО ЗА ВРАЩЕНИЕ', tr: 'DÖNÜŞ BAŞINA TOPLAM', vi: 'TỔNG MỖI LƯỢT QUAY', zh: '每局合計', fi: 'YHTEENSÄ PER KIERROS', hi: 'प्रति स्पिन कुल',
	},
	betDone: {
		ar: 'تم', de: 'FERTIG', en: 'DONE', es: 'LISTO', fr: 'TERMINÉ', id: 'SELESAI', ja: '完了', ko: '완료',
		pl: 'GOTOWE', pt: 'CONCLUÍDO', ru: 'ГОТОВО', tr: 'TAMAM', vi: 'XONG', zh: '完成', fi: 'VALMIS', hi: 'हो गया',
	},
	close: {
		ar: 'إغلاق', de: 'Schließen', en: 'Close', es: 'Cerrar', fr: 'Fermer', id: 'Tutup', ja: '閉じる', ko: '닫기',
		pl: 'Zamknij', pt: 'Fechar', ru: 'Закрыть', tr: 'Kapat', vi: 'Đóng', zh: '關閉', fi: 'Sulje', hi: 'बंद करें',
	},
	msgOk: {
		ar: 'حسنًا', de: 'OK', en: 'OK', es: 'ACEPTAR', fr: 'OK', id: 'OKE', ja: 'OK', ko: '확인',
		pl: 'OK', pt: 'OK', ru: 'ОК', tr: 'TAMAM', vi: 'ĐỒNG Ý', zh: '確定', fi: 'OK', hi: 'ठीक है',
	},
	buyShort: {
		ar: 'الرصيد غير كافٍ لهذه الميزة.', de: 'Guthaben reicht für dieses Feature nicht aus.', en: 'Balance too low for this feature.',
		es: 'Saldo insuficiente para esta función.', fr: 'Solde insuffisant pour cette fonction.', id: 'Saldo tidak cukup untuk fitur ini.',
		ja: '残高が不足しています。', ko: '잔액이 부족합니다.', pl: 'Za niskie saldo na tę funkcję.', pt: 'Saldo insuficiente para este recurso.',
		ru: 'Недостаточно баланса для этой функции.', tr: 'Bu özellik için bakiye yetersiz.', vi: 'Số dư không đủ cho tính năng này.',
		zh: '餘額不足，無法進入此功能。', fi: 'Saldo ei riitä tähän ominaisuuteen.', hi: 'इस फ़ीचर के लिए बैलेंस कम है।',
	},
} as const;

export const barText = (key: keyof typeof TEXTS): string => {
	const row = TEXTS[key] as Record<string, string>;
	return row[stateUrlDerived.lang()] ?? row.en;
};

// Spaced letters lose their joins (Arabic, Hindi) and only leave gaps in Chinese, Japanese and Korean
export const trackingFor = (spacing: number): number =>
	['ar', 'hi', 'ja', 'ko', 'zh'].includes(stateUrlDerived.lang()) ? 0 : spacing;
