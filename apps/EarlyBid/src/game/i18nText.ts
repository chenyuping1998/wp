import { stateUrlDerived } from 'state-shared';

import { forPlay } from './socialCopy';

// Player-facing strings drawn as pixi Text (replacing the template's
// per-language PNG art). Covers every locale in config-lingui — the same 16
// the template spritesheets shipped. Rendered with canvas fillText, so RTL
// (ar) and complex scripts (hi) shape correctly via the browser.
// NOTE: only ever render these with <Text> — the gold BitmapText font has no
// CJK/Arabic/Devanagari glyphs (numbers are safe).
const TEXTS = {
	pressToContinue: {
		ar: 'اضغط في أي مكان للمتابعة',
		de: 'ZUM FORTFAHREN BELIEBIG TIPPEN',
		en: 'PRESS ANYWHERE TO CONTINUE',
		es: 'PULSA EN CUALQUIER LUGAR PARA CONTINUAR',
		fr: "APPUYEZ N'IMPORTE OÙ POUR CONTINUER",
		id: 'TEKAN DI MANA SAJA UNTUK MELANJUTKAN',
		ja: '画面をタップして続行',
		ko: '계속하려면 아무 곳이나 누르세요',
		pl: 'NACIŚNIJ W DOWOLNYM MIEJSCU, ABY KONTYNUOWAĆ',
		pt: 'TOQUE EM QUALQUER LUGAR PARA CONTINUAR',
		ru: 'НАЖМИТЕ В ЛЮБОМ МЕСТЕ, ЧТОБЫ ПРОДОЛЖИТЬ',
		tr: 'DEVAM ETMEK İÇİN HERHANGİ BİR YERE DOKUNUN',
		vi: 'NHẤN VÀO BẤT KỲ ĐÂU ĐỂ TIẾP TỤC',
		zh: '點擊任意處繼續',
		fi: 'JATKA PAINAMALLA MITÄ TAHANSA KOHTAA',
		hi: 'जारी रखने के लिए कहीं भी दबाएँ',
	},
	freeSpins: {
		ar: 'دورات مجانية',
		de: 'FREISPIELE',
		en: 'FREE SPINS',
		es: 'GIROS GRATIS',
		fr: 'TOURS GRATUITS',
		id: 'PUTARAN GRATIS',
		ja: 'フリースピン',
		ko: '무료 스핀',
		pl: 'DARMOWE OBROTY',
		pt: 'RODADAS GRÁTIS',
		ru: 'БЕСПЛАТНЫЕ ВРАЩЕНИЯ',
		tr: 'ÜCRETSİZ DÖNÜŞLER',
		vi: 'VÒNG QUAY MIỄN PHÍ',
		zh: '免費遊戲',
		fi: 'ILMAISKIERROKSET',
		hi: 'फ्री स्पिन',
	},
	inFreeSpins: {
		ar: 'في {n} لفات مجانية', de: 'IN {n} FREISPIELEN', en: 'IN {n} FREE SPINS', es: 'EN {n} GIROS GRATIS', fr: 'EN {n} TOURS GRATUITS',
		id: 'DALAM {n} PUTARAN GRATIS', ja: 'フリースピン{n}回で', ko: '무료 스핀 {n}회에서', pl: 'W {n} DARMOWYCH SPINACH', pt: 'EM {n} RODADAS GRÁTIS',
		ru: 'ЗА {n} БЕСПЛАТНЫХ ВРАЩЕНИЙ', tr: '{n} ÜCRETSİZ ÇEVİRMEDE', vi: 'TRONG {n} VÒNG QUAY MIỄN PHÍ', zh: '於 {n} 次免費遊戲', fi: '{n} ILMAISKIERROKSELLA', hi: '{n} फ्री स्पिन में',
	},
	start: {
		ar: 'ابدأ', de: 'START', en: 'START', es: 'EMPEZAR', fr: 'DÉMARRER',
		id: 'MULAI', ja: 'スタート', ko: '시작', pl: 'START', pt: 'INICIAR',
		ru: 'СТАРТ', tr: 'BAŞLA', vi: 'BẮT ĐẦU', zh: '開始', fi: 'ALOITA', hi: 'शुरू करें',
	},
	// Big-win tier titles (Win.svelte), set on the blank title plate at runtime.
	winBig: {
		ar: 'فوز كبير', de: 'GROSSER GEWINN', en: 'BIG WIN', es: 'GRAN GANANCIA', fr: 'GROS GAIN',
		id: 'MENANG BESAR', ja: 'ビッグウィン', ko: '빅 윈', pl: 'DUŻA WYGRANA', pt: 'GRANDE GANHO',
		ru: 'БОЛЬШОЙ ВЫИГРЫШ', tr: 'BÜYÜK KAZANÇ', vi: 'THẮNG LỚN', zh: '大獎', fi: 'ISO VOITTO', hi: 'बड़ी जीत',
	},
	winSuper: {
		ar: 'فوز سوبر', de: 'SUPERGEWINN', en: 'SUPER WIN', es: 'SÚPER GANANCIA', fr: 'SUPER GAIN',
		id: 'MENANG SUPER', ja: 'スーパーウィン', ko: '슈퍼 윈', pl: 'SUPER WYGRANA', pt: 'SUPER GANHO',
		ru: 'СУПЕРВЫИГРЫШ', tr: 'SÜPER KAZANÇ', vi: 'THẮNG SIÊU LỚN', zh: '超級大獎', fi: 'SUPERVOITTO', hi: 'सुपर जीत',
	},
	winMega: {
		ar: 'فوز ضخم', de: 'MEGAGEWINN', en: 'MEGA WIN', es: 'MEGA GANANCIA', fr: 'MÉGA GAIN',
		id: 'MENANG MEGA', ja: 'メガウィン', ko: '메가 윈', pl: 'MEGA WYGRANA', pt: 'MEGA GANHO',
		ru: 'МЕГАВЫИГРЫШ', tr: 'MEGA KAZANÇ', vi: 'THẮNG KHỦNG', zh: '巨獎', fi: 'MEGAVOITTO', hi: 'मेगा जीत',
	},
	winEpic: {
		ar: 'فوز أسطوري', de: 'EPISCHER GEWINN', en: 'EPIC WIN', es: 'GANANCIA ÉPICA', fr: 'GAIN ÉPIQUE',
		id: 'MENANG EPIK', ja: 'エピックウィン', ko: '에픽 윈', pl: 'EPICKA WYGRANA', pt: 'GANHO ÉPICO',
		ru: 'ЭПИЧЕСКИЙ ВЫИГРЫШ', tr: 'EFSANE KAZANÇ', vi: 'THẮNG HUYỀN THOẠI', zh: '史詩大獎', fi: 'EEPPINEN VOITTO', hi: 'महाकाव्य जीत',
	},
	winMax: {
		ar: 'الحد الأقصى للفوز', de: 'MAXIMALGEWINN', en: 'MAX WIN', es: 'GANANCIA MÁXIMA', fr: 'GAIN MAXIMUM',
		id: 'MENANG MAKSIMAL', ja: '最大配当', ko: '최대 당첨', pl: 'MAKSYMALNA WYGRANA', pt: 'GANHO MÁXIMO',
		ru: 'МАКСИМАЛЬНЫЙ ВЫИГРЫШ', tr: 'MAKSİMUM KAZANÇ', vi: 'THẮNG TỐI ĐA', zh: '最高獎金', fi: 'MAKSIMIVOITTO', hi: 'अधिकतम जीत',
	},
	introPaylines: {
		ar: '{lines} خط دفع',
		de: '{lines} GEWINNLINIEN',
		en: '{lines} PAYLINES',
		es: '{lines} LÍNEAS DE PAGO',
		fr: '{lines} LIGNES DE PAIEMENT',
		id: '{lines} GARIS PEMBAYARAN',
		ja: '{lines}ペイライン',
		ko: '{lines}개 페이라인',
		pl: '{lines} LINII WYPŁAT',
		pt: '{lines} LINHAS DE PAGAMENTO',
		ru: '{lines} ЛИНИЙ ВЫПЛАТ',
		tr: '{lines} ÖDEME ÇİZGİSİ',
		vi: '{lines} ĐƯỜNG THANH TOÁN',
		zh: '{lines} 條賠付線',
		fi: '{lines} VOITTOLINJAA',
		hi: '{lines} पेलाइन',
	},
	introMaxWin: {
		ar: 'أقصى ربح {max}×',
		de: 'MAX. GEWINN {max}×',
		en: 'MAX WIN {max}×',
		es: 'GANANCIA MÁX. {max}×',
		fr: 'GAIN MAX {max}×',
		id: 'MENANG MAKS {max}×',
		ja: '最大配当 {max}×',
		ko: '최대 당첨 {max}×',
		pl: 'MAKS. WYGRANA {max}×',
		pt: 'GANHO MÁX. {max}×',
		ru: 'МАКС. ВЫИГРЫШ {max}×',
		tr: 'MAKS. KAZANÇ {max}×',
		vi: 'THẮNG TỐI ĐA {max}×',
		zh: '最高贏分 {max}×',
		fi: 'MAKSIMIVOITTO {max}×',
		hi: 'अधिकतम जीत {max}×',
	},
	introTap: {
		ar: 'انقر للمتابعة',
		de: 'TIPPEN ZUM FORTFAHREN',
		en: 'TAP TO CONTINUE',
		es: 'TOCA PARA CONTINUAR',
		fr: 'TOUCHEZ POUR CONTINUER',
		id: 'KETUK UNTUK LANJUT',
		ja: 'タップして続行',
		ko: '탭하여 계속',
		pl: 'DOTKNIJ, ABY KONTYNUOWAĆ',
		pt: 'TOQUE PARA CONTINUAR',
		ru: 'НАЖМИТЕ, ЧТОБЫ ПРОДОЛЖИТЬ',
		tr: 'DEVAM ETMEK İÇİN DOKUNUN',
		vi: 'CHẠM ĐỂ TIẾP TỤC',
		zh: '點擊繼續',
		fi: 'JATKA NAPAUTTAMALLA',
		hi: 'जारी रखने के लिए टैप करें',
	},
	introLoading: {
		ar: 'جارٍ التحميل…',
		de: 'LÄDT…',
		en: 'LOADING…',
		es: 'CARGANDO…',
		fr: 'CHARGEMENT…',
		id: 'MEMUAT…',
		ja: '読み込み中…',
		ko: '로딩 중…',
		pl: 'ŁADOWANIE…',
		pt: 'CARREGANDO…',
		ru: 'ЗАГРУЗКА…',
		tr: 'YÜKLENİYOR…',
		vi: 'ĐANG TẢI…',
		zh: '載入中…',
		fi: 'LADATAAN…',
		hi: 'लोड हो रहा है…',
	},

	// ── Feature-buy menu (components/ui/ModalBuyBonus.svelte) and its confirm
	// dialog (betModeMeta.ts → shared ModalBuyBonusConfirm), 2026-11-11.
	// Real-money play only: social play is English and keeps socialTerms /
	// betModeMeta's own social wording. Every figure is a {placeholder} filled
	// from game/config + game/featureRules (featureTextVars). The feature
	// names stay in English in every language, as on the intro card.
	buyMenuTitle: {
		ar: 'اشترِ ميزة', de: 'FEATURE KAUFEN', en: 'BUY A FEATURE', es: 'COMPRA UNA FUNCIÓN', fr: 'ACHETER UNE FONCTION',
		id: 'BELI FITUR', ja: '機能を購入', ko: '기능 구매', pl: 'KUP FUNKCJĘ', pt: 'COMPRAR UM RECURSO',
		ru: 'КУПИТЬ ФУНКЦИЮ', tr: 'ÖZELLİK SATIN AL', vi: 'MUA TÍNH NĂNG', zh: '購買特色遊戲', fi: 'OSTA OMINAISUUS', hi: 'फ़ीचर खरीदें',
	},
	buyMenuLede: {
		ar: 'ادخل مباشرةً إحدى الميزات الـ{n} مقابل مضاعف رهانك الظاهر على بطاقتها.',
		de: 'Steigen Sie direkt in eines der {n} Features ein – zum Vielfachen Ihres Einsatzes, das auf seiner Karte steht.',
		en: 'Enter one of the {n} features directly, for the multiple of your bet shown on its card.',
		es: 'Entra directamente en una de las {n} funciones por el múltiplo de tu apuesta que indica su tarjeta.',
		fr: "Accédez directement à l'une des {n} fonctions pour le multiple de votre mise indiqué sur sa carte.",
		id: 'Masuk langsung ke salah satu dari {n} fitur dengan kelipatan taruhan yang tertera di kartunya.',
		ja: '{n}種類の機能のいずれかに、カードに表示されたベット倍率で直接入れます。',
		ko: '{n}가지 기능 중 하나에 카드에 표시된 베팅 배수로 바로 들어갑니다.',
		pl: 'Wejdź bezpośrednio do jednej z {n} funkcji za wielokrotność zakładu podaną na jej karcie.',
		pt: 'Entre diretamente num dos {n} recursos pelo múltiplo da sua aposta indicado no cartão.',
		ru: 'Войдите сразу в одну из {n} функций за кратную ставку, указанную на её карточке.',
		tr: '{n} özellikten birine, kartında yazan bahis katıyla doğrudan girin.',
		vi: 'Vào thẳng một trong {n} tính năng với bội số mức cược ghi trên thẻ.',
		zh: '直接進入 {n} 種特色遊戲之一，費用為卡片上標示的押注倍數。',
		fi: 'Siirry suoraan yhteen {n} ominaisuudesta korttiin merkityllä panoksen kerrannaisella.',
		hi: '{n} फ़ीचर में से किसी एक में सीधे प्रवेश करें, उसके कार्ड पर दिखाए गए दांव के गुणक पर।',
	},
	buyButton: {
		ar: 'شراء {cost}×', de: 'KAUFEN {cost}×', en: 'BUY {cost}×', es: 'COMPRAR {cost}×', fr: 'ACHETER {cost}×',
		id: 'BELI {cost}×', ja: '購入 {cost}×', ko: '구매 {cost}×', pl: 'KUP {cost}×', pt: 'COMPRAR {cost}×',
		ru: 'КУПИТЬ {cost}×', tr: 'SATIN AL {cost}×', vi: 'MUA {cost}×', zh: '購買 {cost}×', fi: 'OSTA {cost}×', hi: 'खरीदें {cost}×',
	},
	buyShort: {
		ar: 'الرصيد غير كافٍ لهذه الميزة.', de: 'Guthaben reicht für dieses Feature nicht aus.', en: 'Balance too low for this feature.',
		es: 'Saldo insuficiente para esta función.', fr: 'Solde insuffisant pour cette fonction.', id: 'Saldo tidak cukup untuk fitur ini.',
		ja: '残高が不足しています。', ko: '잔액이 부족합니다.', pl: 'Za niskie saldo na tę funkcję.', pt: 'Saldo insuficiente para este recurso.',
		ru: 'Недостаточно баланса для этой функции.', tr: 'Bu özellik için bakiye yetersiz.', vi: 'Số dư không đủ cho tính năng này.',
		zh: '餘額不足，無法進入此功能。', fi: 'Saldo ei riitä tähän ominaisuuteen.', hi: 'इस फ़ीचर के लिए बैलेंस कम है।',
	},
	buyDialog: {
		ar: 'ادخل {title} مباشرةً مقابل {cost}× رهانك، بنسبة RTP تبلغ {rtp}. {summary} أقصى ربح: {max}× رهانك.',
		de: 'Starten Sie {title} direkt für {cost}× Ihres Einsatzes, bei einem RTP von {rtp}. {summary} Maximalgewinn: {max}× Ihres Einsatzes.',
		en: 'Enter {title} directly for {cost}× your bet, at an RTP of {rtp}. {summary} Maximum win: {max}× your bet.',
		es: 'Entra en {title} directamente por {cost}× tu apuesta, con un RTP del {rtp}. {summary} Ganancia máxima: {max}× tu apuesta.',
		fr: 'Accédez directement à {title} pour {cost}× votre mise, avec un RTP de {rtp}. {summary} Gain maximal : {max}× votre mise.',
		id: 'Masuk langsung ke {title} seharga {cost}× taruhan Anda, dengan RTP {rtp}. {summary} Kemenangan maksimal: {max}× taruhan Anda.',
		ja: '{title}にベットの{cost}×で直接入れます（RTP {rtp}）。{summary}最大配当はベットの{max}×です。',
		ko: '{title}에 베팅의 {cost}×로 바로 들어갑니다(RTP {rtp}). {summary} 최대 당첨: 베팅의 {max}×.',
		pl: 'Wejdź bezpośrednio do {title} za {cost}× zakładu, przy RTP {rtp}. {summary} Maksymalna wygrana: {max}× zakładu.',
		pt: 'Entre diretamente em {title} por {cost}× a sua aposta, com RTP de {rtp}. {summary} Ganho máximo: {max}× a sua aposta.',
		ru: 'Войдите в {title} сразу за {cost}× ставки, RTP {rtp}. {summary} Максимальный выигрыш: {max}× ставки.',
		tr: '{title} özelliğine bahsinizin {cost}× katıyla doğrudan girin, RTP {rtp}. {summary} Maksimum kazanç: bahsinizin {max}× katı.',
		vi: 'Vào thẳng {title} với giá {cost}× mức cược, RTP {rtp}. {summary} Thắng tối đa: {max}× mức cược.',
		zh: '以押注的 {cost}× 直接進入 {title}，RTP 為 {rtp}。{summary}最高贏分：押注的 {max}×。',
		fi: 'Siirry suoraan {title} -tilaan hintaan {cost}× panoksesi, RTP {rtp}. {summary} Maksimivoitto: {max}× panoksesi.',
		hi: '{title} में अपने दांव के {cost}× पर सीधे प्रवेश करें, RTP {rtp}। {summary} अधिकतम जीत: आपके दांव का {max}×।',
	},
	// Leads the buy confirm paragraph: the multiple in the copy below is
	// abstract, this is what leaves the balance (QA 11-11). {amount} is the
	// formatted currency string (two decimals, the currency's own symbol).
	buyTotal: {
		ar: 'التكلفة الإجمالية: {amount}.', de: 'Gesamtkosten: {amount}.', en: 'Total cost: {amount}.', es: 'Coste total: {amount}.',
		fr: 'Coût total : {amount}.', id: 'Total biaya: {amount}.', ja: '合計金額：{amount}。', ko: '총 비용: {amount}.',
		pl: 'Łączny koszt: {amount}.', pt: 'Custo total: {amount}.', ru: 'Общая стоимость: {amount}.', tr: 'Toplam tutar: {amount}.',
		vi: 'Tổng chi phí: {amount}.', zh: '總金額：{amount}。', fi: 'Kokonaishinta: {amount}.', hi: 'कुल लागत: {amount}।',
	},
	anteDialog: {
		ar: 'تكلفة {title} هي {cost}× من رهانك، بنسبة RTP تبلغ {rtp}. {summary} تُحسب الأرباح ومستويات الفوز الكبير على رهانك الأساسي. يبقى {title} مفعَّلاً حتى توقفه.',
		de: '{title} kostet {cost}× Ihres Einsatzes, bei einem RTP von {rtp}. {summary} Gewinne und Großgewinn-Stufen werden weiterhin auf Ihren Grundeinsatz berechnet. {title} bleibt aktiv, bis Sie es ausschalten.',
		en: '{title} costs {cost}× your bet, at an RTP of {rtp}. {summary} Wins and big-win levels are still counted on your base bet. {title} stays on until you turn it off.',
		es: '{title} cuesta {cost}× tu apuesta, con un RTP del {rtp}. {summary} Las ganancias y los niveles de gran premio se siguen calculando sobre tu apuesta base. {title} sigue activo hasta que lo desactives.',
		fr: '{title} coûte {cost}× votre mise, avec un RTP de {rtp}. {summary} Les gains et les niveaux de gros gain restent calculés sur votre mise de base. {title} reste actif jusqu’à ce que vous le désactiviez.',
		id: '{title} seharga {cost}× taruhan Anda, dengan RTP {rtp}. {summary} Kemenangan dan tingkat kemenangan besar tetap dihitung dari taruhan dasar Anda. {title} tetap aktif sampai Anda mematikannya.',
		ja: '{title}はベットの{cost}×です（RTP {rtp}）。{summary}配当とビッグウィンの段階は基本ベットで計算されます。{title}はオフにするまで続きます。',
		ko: '{title}은(는) 베팅의 {cost}×입니다(RTP {rtp}). {summary} 당첨금과 빅윈 단계는 기본 베팅 기준으로 계산됩니다. {title}은(는) 끌 때까지 켜져 있습니다.',
		pl: '{title} kosztuje {cost}× zakładu, przy RTP {rtp}. {summary} Wygrane i poziomy dużych wygranych liczone są nadal od zakładu podstawowego. {title} działa, dopóki go nie wyłączysz.',
		pt: '{title} custa {cost}× a sua aposta, com RTP de {rtp}. {summary} Os ganhos e os níveis de grande ganho continuam a ser calculados sobre a aposta base. {title} fica ativo até o desligar.',
		ru: '{title} стоит {cost}× ставки, RTP {rtp}. {summary} Выигрыши и уровни крупного выигрыша по-прежнему считаются от базовой ставки. {title} действует, пока вы его не выключите.',
		tr: '{title} bahsinizin {cost}× katıdır, RTP {rtp}. {summary} Kazançlar ve büyük kazanç seviyeleri yine temel bahsinize göre hesaplanır. {title} siz kapatana kadar açık kalır.',
		vi: '{title} có giá {cost}× mức cược, RTP {rtp}. {summary} Tiền thắng và các mức thắng lớn vẫn tính theo mức cược gốc. {title} bật cho đến khi bạn tắt.',
		zh: '{title} 為押注的 {cost}×，RTP 為 {rtp}。{summary}贏分與大獎等級仍以基本押注計算。{title} 會一直開著，直到你關掉。',
		fi: '{title} maksaa {cost}× panoksesi, RTP {rtp}. {summary} Voitot ja suurvoittotasot lasketaan edelleen peruspanoksesta. {title} pysyy päällä, kunnes kytket sen pois.',
		hi: '{title} की कीमत आपके दांव का {cost}× है, RTP {rtp}। {summary} जीत और बड़ी जीत के स्तर अब भी आपके मूल दांव पर गिने जाते हैं। {title} तब तक चालू रहता है जब तक आप इसे बंद न करें।',
	},
	turnOn: {
		ar: 'تشغيل',
		de: 'EINSCHALTEN',
		en: 'TURN ON',
		es: 'ACTIVAR',
		fr: 'ACTIVER',
		id: 'AKTIFKAN',
		ja: 'オンにする',
		ko: '켜기',
		pl: 'WŁĄCZ',
		pt: 'LIGAR',
		ru: 'ВКЛЮЧИТЬ',
		tr: 'AÇ',
		vi: 'BẬT',
		zh: '開啟',
		fi: 'PÄÄLLE',
		hi: 'चालू करें',
	},
	turnOff: {
		ar: 'إيقاف',
		de: 'AUSSCHALTEN',
		en: 'TURN OFF',
		es: 'DESACTIVAR',
		fr: 'DÉSACTIVER',
		id: 'MATIKAN',
		ja: 'オフにする',
		ko: '끄기',
		pl: 'WYŁĄCZ',
		pt: 'DESLIGAR',
		ru: 'ВЫКЛЮЧИТЬ',
		tr: 'KAPAT',
		vi: 'TẮT',
		zh: '關閉',
		fi: 'POIS',
		hi: 'बंद करें',
	},
	anteMenuTitle: {
		ar: 'تعزيز كل دورة',
		de: 'JEDEN SPIN VERSTÄRKEN',
		en: 'BOOST EVERY SPIN',
		es: 'POTENCIA CADA GIRO',
		fr: 'BOOSTEZ CHAQUE TOUR',
		id: 'PERKUAT SETIAP PUTARAN',
		ja: '毎回のスピンを強化',
		ko: '매 회전 강화',
		pl: 'WZMOCNIJ KAŻDY OBRÓT',
		pt: 'REFORCE CADA RODADA',
		ru: 'УСИЛЬТЕ КАЖДОЕ ВРАЩЕНИЕ',
		tr: 'HER DÖNÜŞÜ GÜÇLENDİR',
		vi: 'TĂNG SỨC MỖI LƯỢT',
		zh: '每一局加強',
		fi: 'TEHOSTA JOKAINEN KIERROS',
		hi: 'हर स्पिन को बढ़ाएँ',
	},

	// ── Replay start card (components/ui/ReplayIntro.svelte). Social play keeps
	// the card's own English with Stake.US naming.
	replayBadge: {
		ar: 'إعادة', de: 'WIEDERGABE', en: 'REPLAY', es: 'REPETICIÓN', fr: 'RELECTURE',
		id: 'TAYANGAN ULANG', ja: 'リプレイ', ko: '리플레이', pl: 'POWTÓRKA', pt: 'REPETIÇÃO',
		ru: 'ПОВТОР', tr: 'TEKRAR', vi: 'PHÁT LẠI', zh: '重播', fi: 'UUSINTA', hi: 'रीप्ले',
	},
	replayTitle: {
		ar: 'إعادة جولة رهان', de: 'Einsatz-Wiedergabe', en: 'Bet Replay', es: 'Repetición de apuesta', fr: 'Relecture de la mise',
		id: 'Tayangan Ulang Taruhan', ja: 'ベットのリプレイ', ko: '베팅 리플레이', pl: 'Powtórka zakładu', pt: 'Repetição da aposta',
		ru: 'Повтор ставки', tr: 'Bahis Tekrarı', vi: 'Phát lại lượt cược', zh: '押注重播', fi: 'Panoksen uusinta', hi: 'दांव रीप्ले',
	},
	replayMode: {
		ar: 'الوضع', de: 'Modus', en: 'Mode', es: 'Modo', fr: 'Mode', id: 'Mode', ja: 'モード', ko: '모드',
		pl: 'Tryb', pt: 'Modo', ru: 'Режим', tr: 'Mod', vi: 'Chế độ', zh: '模式', fi: 'Tila', hi: 'मोड',
	},
	replayBaseBet: {
		ar: 'الرهان الأساسي', de: 'Grundeinsatz', en: 'Base Bet', es: 'Apuesta base', fr: 'Mise de base',
		id: 'Taruhan Dasar', ja: '基本ベット', ko: '기본 베팅', pl: 'Zakład podstawowy', pt: 'Aposta base',
		ru: 'Базовая ставка', tr: 'Temel Bahis', vi: 'Cược cơ bản', zh: '基本押注', fi: 'Peruspanos', hi: 'बेस दांव',
	},
	replayCostMult: {
		ar: 'مضاعف التكلفة', de: 'Kostenmultiplikator', en: 'Cost Multiplier', es: 'Multiplicador de coste', fr: 'Multiplicateur de coût',
		id: 'Pengali Biaya', ja: 'コスト倍率', ko: '비용 배수', pl: 'Mnożnik kosztu', pt: 'Multiplicador de custo',
		ru: 'Множитель стоимости', tr: 'Maliyet Çarpanı', vi: 'Hệ số chi phí', zh: '費用倍數', fi: 'Hintakerroin', hi: 'लागत गुणक',
	},
	replayTotalCost: {
		ar: 'إجمالي تكلفة الرهان', de: 'Gesamtkosten', en: 'Total Bet Cost', es: 'Coste total de la apuesta', fr: 'Coût total de la mise',
		id: 'Total Biaya Taruhan', ja: 'ベット総額', ko: '총 베팅 비용', pl: 'Łączny koszt zakładu', pt: 'Custo total da aposta',
		ru: 'Общая стоимость ставки', tr: 'Toplam Bahis Tutarı', vi: 'Tổng chi phí cược', zh: '押注總費用', fi: 'Panoksen kokonaishinta', hi: 'कुल दांव लागत',
	},
	replayPayoutMult: {
		ar: 'مضاعف الدفع', de: 'Auszahlungsmultiplikator', en: 'Payout Multiplier', es: 'Multiplicador de pago', fr: 'Multiplicateur de gain',
		id: 'Pengali Pembayaran', ja: '配当倍率', ko: '지급 배수', pl: 'Mnożnik wypłaty', pt: 'Multiplicador de pagamento',
		ru: 'Множитель выплаты', tr: 'Ödeme Çarpanı', vi: 'Hệ số trả thưởng', zh: '派彩倍數', fi: 'Voittokerroin', hi: 'भुगतान गुणक',
	},
	replayTotalWin: {
		ar: 'إجمالي الربح', de: 'Gesamtgewinn', en: 'Total Win', es: 'Ganancia total', fr: 'Gain total',
		id: 'Total Kemenangan', ja: '合計勝利金', ko: '총 상금', pl: 'Łączna wygrana', pt: 'Ganho total',
		ru: 'Общий выигрыш', tr: 'Toplam Kazanç', vi: 'Tổng thắng', zh: '總贏分', fi: 'Kokonaisvoitto', hi: 'कुल जीत',
	},
	replayStart: {
		ar: 'بدء الإعادة', de: 'Wiedergabe starten', en: 'Start Replay', es: 'Iniciar repetición', fr: 'Lancer la relecture',
		id: 'Mulai Tayangan Ulang', ja: 'リプレイ開始', ko: '리플레이 시작', pl: 'Rozpocznij powtórkę', pt: 'Iniciar repetição',
		ru: 'Начать повтор', tr: 'Tekrarı Başlat', vi: 'Bắt đầu phát lại', zh: '開始重播', fi: 'Aloita uusinta', hi: 'रीप्ले शुरू करें',
	},
	replayFoot: {
		ar: 'هذه إعادة لجولة رهان سابقة. لن يُوضع أي رهان.',
		de: 'Dies ist die Wiedergabe einer früheren Einsatzrunde. Es werden keine Einsätze platziert.',
		en: 'This is a replay of a previous bet round. No bets will be placed.',
		es: 'Esta es la repetición de una ronda de apuesta anterior. No se realizará ninguna apuesta.',
		fr: "Ceci est la relecture d'une manche précédente. Aucune mise ne sera placée.",
		id: 'Ini adalah tayangan ulang ronde taruhan sebelumnya. Tidak ada taruhan yang dipasang.',
		ja: 'これは過去のベットラウンドのリプレイです。ベットは行われません。',
		ko: '이전 베팅 라운드의 리플레이입니다. 베팅은 이루어지지 않습니다.',
		pl: 'To powtórka wcześniejszej rundy. Żadne zakłady nie zostaną postawione.',
		pt: 'Esta é a repetição de uma ronda de aposta anterior. Nenhuma aposta será feita.',
		ru: 'Это повтор предыдущего раунда. Ставки не делаются.',
		tr: 'Bu, önceki bir bahis turunun tekrarıdır. Bahis yapılmayacaktır.',
		vi: 'Đây là phát lại một vòng cược trước. Sẽ không có cược nào được đặt.',
		zh: '這是先前押注回合的重播，不會進行任何押注。',
		fi: 'Tämä on uusinta aiemmasta panoskierroksesta. Panoksia ei aseteta.',
		hi: 'यह पिछले दांव राउंड का रीप्ले है। कोई दांव नहीं लगाया जाएगा।',
	},
	modeBase: {
		ar: 'اللعبة الأساسية', de: 'Basisspiel', en: 'Base Game', es: 'Juego base', fr: 'Jeu de base',
		id: 'Permainan Dasar', ja: '通常ゲーム', ko: '기본 게임', pl: 'Gra podstawowa', pt: 'Jogo base',
		ru: 'Основная игра', tr: 'Ana Oyun', vi: 'Trò chơi cơ bản', zh: '主遊戲', fi: 'Peruspeli', hi: 'बेस गेम',
	},

	// ── Pixi loading screen (components/LoadingScreen.svelte): the line under
	// the logo, the progress label and the cycling tips. No restricted words, so
	// social play (English) reads the en entries as they are.
	loadLines: {
		ar: '{lines} خطاً', de: '{lines} LINIEN', en: '{lines} LINES', es: '{lines} LÍNEAS', fr: '{lines} LIGNES',
		id: '{lines} GARIS', ja: '{lines}ライン', ko: '{lines}라인', pl: '{lines} LINII', pt: '{lines} LINHAS',
		ru: '{lines} ЛИНИЙ', tr: '{lines} ÇİZGİ', vi: '{lines} ĐƯỜNG', zh: '{lines} 線', fi: '{lines} LINJAA', hi: '{lines} लाइनें',
	},
	loadProgress: {
		ar: 'جارٍ التحميل {pct}%', de: 'LÄDT {pct}%', en: 'LOADING {pct}%', es: 'CARGANDO {pct}%', fr: 'CHARGEMENT {pct}%',
		id: 'MEMUAT {pct}%', ja: '読み込み中 {pct}%', ko: '로딩 중 {pct}%', pl: 'ŁADOWANIE {pct}%', pt: 'CARREGANDO {pct}%',
		ru: 'ЗАГРУЗКА {pct}%', tr: 'YÜKLENİYOR %{pct}', vi: 'ĐANG TẢI {pct}%', zh: '載入中 {pct}%', fi: 'LADATAAN {pct}%', hi: 'लोड हो रहा है {pct}%',
	},
	// Settings volume toggles (components/ui/ModalSettingsSound.svelte).
	soundOn: {
		ar: 'تشغيل', de: 'AN', en: 'ON', es: 'SÍ', fr: 'OUI', id: 'NYALA', ja: 'オン', ko: '켜짐',
		pl: 'WŁ.', pt: 'LIG.', ru: 'ВКЛ', tr: 'AÇIK', vi: 'BẬT', zh: '開', fi: 'PÄÄLLÄ', hi: 'चालू',
	},
	soundOff: {
		ar: 'إيقاف', de: 'AUS', en: 'OFF', es: 'NO', fr: 'NON', id: 'MATI', ja: 'オフ', ko: '꺼짐',
		pl: 'WYŁ.', pt: 'DESL.', ru: 'ВЫКЛ', tr: 'KAPALI', vi: 'TẮT', zh: '關', fi: 'POIS', hi: 'बंद',
	},
	// The notification panel's (ModalMessage) dismiss button.
	msgOk: {
		ar: 'حسنًا', de: 'OK', en: 'OK', es: 'ACEPTAR', fr: 'OK', id: 'OKE', ja: 'OK', ko: '확인',
		pl: 'OK', pt: 'OK', ru: 'ОК', tr: 'TAMAM', vi: 'ĐỒNG Ý', zh: '確定', fi: 'OK', hi: 'ठीक है',
	},
	// The stake list bar v3 opens beside its BET box (ui/InlineBetMenu.svelte).
	// Social play reads socialTerms-safe English there instead of betBase/betTotal.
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
	betScroll: {
		ar: 'مرّر لعرض المزيد', de: 'FÜR MEHR SCROLLEN', en: 'SCROLL FOR MORE', es: 'DESLIZA PARA VER MÁS', fr: 'FAITES DÉFILER POUR PLUS',
		id: 'GULIR UNTUK LAINNYA', ja: 'スクロールで他を表示', ko: '스크롤하여 더 보기', pl: 'PRZEWIŃ, ABY ZOBACZYĆ WIĘCEJ', pt: 'ROLE PARA VER MAIS',
		ru: 'ПРОКРУТИТЕ, ЧТОБЫ УВИДЕТЬ ЕЩЁ', tr: 'DAHA FAZLASI İÇİN KAYDIRIN', vi: 'CUỘN ĐỂ XEM THÊM', zh: '捲動查看更多', fi: 'VIERITÄ NÄHDÄKSESI LISÄÄ', hi: 'और देखने के लिए स्क्रॉल करें',
	},
	betDone: {
		ar: 'تم', de: 'FERTIG', en: 'DONE', es: 'LISTO', fr: 'TERMINÉ', id: 'SELESAI', ja: '完了', ko: '완료',
		pl: 'GOTOWE', pt: 'CONCLUÍDO', ru: 'ГОТОВО', tr: 'TAMAM', vi: 'XONG', zh: '完成', fi: 'VALMIS', hi: 'हो गया',
	},
	// aria-label on the panel's × (screen readers; not drawn)
	close: {
		ar: 'إغلاق', de: 'Schließen', en: 'Close', es: 'Cerrar', fr: 'Fermer', id: 'Tutup', ja: '閉じる', ko: '닫기',
		pl: 'Zamknij', pt: 'Fechar', ru: 'Закрыть', tr: 'Kapat', vi: 'Đóng', zh: '關閉', fi: 'Sulje', hi: 'बंद करें',
	},
	// The error notice (components/ui/ModalError.svelte): what the player reads in place of an error code.
	errorTitle: {
		ar: 'تعذّر الاتصال', de: 'Keine Verbindung', en: 'Connection problem', es: 'Problema de conexión', fr: 'Problème de connexion',
		id: 'Masalah koneksi', ja: '接続できません', ko: '연결 문제', pl: 'Problem z połączeniem', pt: 'Problema de conexão',
		ru: 'Нет соединения', tr: 'Bağlantı sorunu', vi: 'Lỗi kết nối', zh: '無法連線', fi: 'Yhteysongelma', hi: 'कनेक्शन समस्या',
	},
	errorConnection: {
		ar: 'تعذّر على اللعبة الاتصال بالخادم. تحقّق من اتصالك ثم أعد تحميل اللعبة.',
		de: 'Das Spiel konnte seinen Server nicht erreichen. Bitte prüfen Sie Ihre Verbindung und laden Sie das Spiel neu.',
		en: 'The game could not reach its server. Please check your connection and reload the game.',
		es: 'El juego no pudo conectar con su servidor. Comprueba tu conexión y vuelve a cargar el juego.',
		fr: "Le jeu n'a pas pu joindre son serveur. Vérifiez votre connexion et rechargez le jeu.",
		id: 'Game tidak dapat terhubung ke servernya. Periksa koneksi Anda lalu muat ulang game.',
		ja: 'ゲームサーバーに接続できませんでした。接続を確認して、ゲームを再読み込みしてください。',
		ko: '게임 서버에 연결할 수 없습니다. 연결 상태를 확인한 후 게임을 다시 불러오세요.',
		pl: 'Gra nie mogła połączyć się ze swoim serwerem. Sprawdź połączenie i załaduj grę ponownie.',
		pt: 'O jogo não conseguiu se conectar ao servidor. Verifique sua conexão e recarregue o jogo.',
		ru: 'Игре не удалось связаться с сервером. Проверьте подключение и перезагрузите игру.',
		tr: 'Oyun sunucusuna bağlanamadı. Lütfen bağlantınızı kontrol edip oyunu yeniden yükleyin.',
		vi: 'Trò chơi không thể kết nối tới máy chủ. Vui lòng kiểm tra kết nối và tải lại trò chơi.',
		zh: '遊戲無法連上伺服器。請檢查網路連線後重新載入遊戲。',
		fi: 'Peli ei saanut yhteyttä palvelimeensa. Tarkista yhteys ja lataa peli uudelleen.',
		hi: 'गेम अपने सर्वर से कनेक्ट नहीं हो सका। कृपया अपना कनेक्शन जाँचें और गेम को फिर से लोड करें।',
	},
	errorServer: {
		ar: 'أبلغ خادم اللعبة عن خطأ. يُرجى إعادة تحميل اللعبة.',
		de: 'Der Spielserver hat einen Fehler gemeldet. Bitte laden Sie das Spiel neu.',
		en: 'The game server reported an error. Please reload the game.',
		es: 'El servidor del juego informó de un error. Vuelve a cargar el juego.',
		fr: 'Le serveur du jeu a signalé une erreur. Veuillez recharger le jeu.',
		id: 'Server game melaporkan kesalahan. Silakan muat ulang game.',
		ja: 'ゲームサーバーでエラーが発生しました。ゲームを再読み込みしてください。',
		ko: '게임 서버에서 오류가 발생했습니다. 게임을 다시 불러오세요.',
		pl: 'Serwer gry zgłosił błąd. Załaduj grę ponownie.',
		pt: 'O servidor do jogo informou um erro. Recarregue o jogo.',
		ru: 'Сервер игры сообщил об ошибке. Перезагрузите игру.',
		tr: 'Oyun sunucusu bir hata bildirdi. Lütfen oyunu yeniden yükleyin.',
		vi: 'Máy chủ trò chơi báo lỗi. Vui lòng tải lại trò chơi.',
		zh: '遊戲伺服器回報錯誤。請重新載入遊戲。',
		fi: 'Pelipalvelin ilmoitti virheestä. Lataa peli uudelleen.',
		hi: 'गेम सर्वर ने एक त्रुटि बताई। कृपया गेम को फिर से लोड करें।',
	},
	errorReplay: {
		ar: 'لا يمكن إعادة عرض هذه الجولة. يُرجى التحقق من رابط الإعادة.',
		de: 'Diese Runde kann nicht wiedergegeben werden. Bitte prüfen Sie den Wiedergabe-Link.',
		en: 'This round cannot be replayed. Please check the replay link.',
		es: 'Esta ronda no se puede repetir. Comprueba el enlace de repetición.',
		fr: 'Cette partie ne peut pas être rejouée. Veuillez vérifier le lien de relecture.',
		id: 'Ronde ini tidak dapat diputar ulang. Periksa tautan putar ulang.',
		ja: 'このラウンドはリプレイできません。リプレイのリンクをご確認ください。',
		ko: '이 라운드는 다시 볼 수 없습니다. 다시보기 링크를 확인하세요.',
		pl: 'Tej rundy nie można odtworzyć. Sprawdź link do powtórki.',
		pt: 'Esta rodada não pode ser repetida. Verifique o link de repetição.',
		ru: 'Этот раунд нельзя воспроизвести. Проверьте ссылку на повтор.',
		tr: 'Bu tur tekrar oynatılamaz. Lütfen tekrar bağlantısını kontrol edin.',
		vi: 'Không thể phát lại vòng này. Vui lòng kiểm tra liên kết phát lại.',
		zh: '這一局無法重播。請檢查重播連結。',
		fi: 'Tätä kierrosta ei voi toistaa. Tarkista toistolinkki.',
		hi: 'इस राउंड को दोबारा नहीं चलाया जा सकता। कृपया रीप्ले लिंक जांचें।',
	},
	errorReload: {
		ar: 'إعادة التحميل', de: 'NEU LADEN', en: 'RELOAD', es: 'RECARGAR', fr: 'RECHARGER', id: 'MUAT ULANG', ja: '再読み込み', ko: '다시 불러오기',
		pl: 'ZAŁADUJ PONOWNIE', pt: 'RECARREGAR', ru: 'ПЕРЕЗАГРУЗИТЬ', tr: 'YENİDEN YÜKLE', vi: 'TẢI LẠI', zh: '重新載入', fi: 'LATAA UUDELLEEN', hi: 'फिर से लोड करें',
	},
} as const;

type TextKey = keyof typeof TEXTS;

// `{name}` placeholders are filled from `vars`, so numbers that come from the
// maths config (buy costs, max win, line count) stay out of the translations.
export const gameText = (key: TextKey, vars?: Record<string, string | number>): string => {
	const table = TEXTS[key] as Record<string, string>;
	const text = table[stateUrlDerived.lang()] ?? table.en;
	return forPlay(vars ? text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m)) : text);
};

/**
 * Pixi Text draws on a canvas whose base direction is the page's (left to
 * right), so an Arabic line is wrapped in a right-to-left isolate
 * (U+2067…U+2069) to lay out as one right-to-left paragraph.
 */
export const canvasLine = (text: string): string =>
	stateUrlDerived.lang() === 'ar' ? `\u2067${text}\u2069` : text;

/**
 * Letter-spacing makes the canvas draw glyph by glyph: Arabic and Devanagari
 * lose their joins (and Arabic its order — the loading prompt rendered
 * reversed and unjoined), CJK just gaps. Tracked caps stay for Latin/Cyrillic.
 */
export const trackingFor = (spacing: number): number =>
	['ar', 'hi', 'ja', 'ko', 'zh'].includes(stateUrlDerived.lang()) ? 0 : spacing;
