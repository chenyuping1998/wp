import { stateUrlDerived } from 'state-shared';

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
	// Sits under the "FREE SPINS" title and the count, i.e. the panel reads
	// "FREE SPINS / 12 / AWARDED". It used to say "SPINS AWARDED", which
	// repeated the word already in the title — "FREE SPINS 12 SPINS AWARDED".
	spinsAwarded: {
		ar: 'ممنوحة',
		de: 'GEWONNEN',
		en: 'AWARDED',
		es: 'OTORGADOS',
		fr: 'ATTRIBUÉS',
		id: 'DIBERIKAN',
		ja: '獲得',
		ko: '획득',
		pl: 'PRZYZNANE',
		pt: 'CONCEDIDAS',
		ru: 'НАЧИСЛЕНО',
		tr: 'KAZANILDI',
		vi: 'ĐƯỢC TRAO',
		zh: '已獲得',
		fi: 'MYÖNNETTY',
		hi: 'प्रदान किए गए',
	},
	respins: {
		ar: 'دورات متبقية',
		de: 'RESPINS',
		en: 'RESPINS',
		es: 'RESPINS',
		fr: 'RESPINS',
		id: 'RESPIN',
		ja: 'リスピン',
		ko: '리스핀',
		pl: 'RESPINY',
		pt: 'RESPINS',
		ru: 'РЕСПИНЫ',
		tr: 'YENİDEN ÇEVİRME',
		vi: 'QUAY LẠI',
		zh: '重轉次數',
		fi: 'UUSINTAKIERROKSET',
		hi: 'रीस्पिन',
	},
	// Feature panels (SPEC §3.3): CONGRATULATIONS / YOU HAVE WON N FREE SPINS /
	// START on entry; CONGRATULATIONS / YOU HAVE WON <amount> / IN N FREE SPINS /
	// BACK on exit. Both panels run on their own clock and also take a tap.
	congratulations: {
		ar: 'تهانينا', de: 'GLÜCKWUNSCH', en: 'CONGRATULATIONS', es: '¡FELICIDADES!', fr: 'FÉLICITATIONS',
		id: 'SELAMAT', ja: 'おめでとう', ko: '축하합니다', pl: 'GRATULACJE', pt: 'PARABÉNS',
		ru: 'ПОЗДРАВЛЯЕМ', tr: 'TEBRİKLER', vi: 'CHÚC MỪNG', zh: '恭喜', fi: 'ONNITTELUT', hi: 'बधाई हो',
	},
	youHaveWon: {
		ar: 'لقد ربحت', de: 'DU HAST GEWONNEN', en: 'YOU HAVE WON', es: 'HAS GANADO', fr: 'VOUS AVEZ GAGNÉ',
		id: 'ANDA MEMENANGKAN', ja: '獲得', ko: '획득', pl: 'WYGRYWASZ', pt: 'VOCÊ GANHOU',
		ru: 'ВЫ ВЫИГРАЛИ', tr: 'KAZANDINIZ', vi: 'BẠN ĐÃ THẮNG', zh: '您贏得了', fi: 'VOITIT', hi: 'आपने जीता',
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
	back: {
		ar: 'رجوع', de: 'ZURÜCK', en: 'BACK', es: 'VOLVER', fr: 'RETOUR',
		id: 'KEMBALI', ja: '戻る', ko: '돌아가기', pl: 'WRÓĆ', pt: 'VOLTAR',
		ru: 'НАЗАД', tr: 'GERİ', vi: 'QUAY LẠI', zh: '返回', fi: 'TAKAISIN', hi: 'वापस',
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
	totalWin: {
		ar: 'إجمالي الربح',
		de: 'GESAMTGEWINN',
		en: 'TOTAL WIN',
		es: 'GANANCIA TOTAL',
		fr: 'GAIN TOTAL',
		id: 'TOTAL KEMENANGAN',
		ja: '合計勝利金',
		ko: '총 상금',
		pl: 'ŁĄCZNA WYGRANA',
		pt: 'GANHO TOTAL',
		ru: 'ОБЩИЙ ВЫИГРЫШ',
		tr: 'TOPLAM KAZANÇ',
		vi: 'TỔNG THẮNG',
		zh: '總贏分',
		fi: 'KOKONAISVOITTO',
		hi: 'कुल जीत',
	},
	// Opening card (IntroFeatures.svelte), 2026-10-10. Social play keeps the
	// card's own English, worded through socialTerms, and never reads these.
	introVolatility: {
		ar: 'التقلب',
		de: 'VOLATILITÄT',
		en: 'VOLATILITY',
		es: 'VOLATILIDAD',
		fr: 'VOLATILITÉ',
		id: 'VOLATILITAS',
		ja: 'ボラティリティ',
		ko: '변동성',
		pl: 'ZMIENNOŚĆ',
		pt: 'VOLATILIDADE',
		ru: 'ВОЛАТИЛЬНОСТЬ',
		tr: 'OYNAKLIK',
		vi: 'ĐỘ BIẾN ĐỘNG',
		zh: '波動性',
		fi: 'VOLATILITEETTI',
		hi: 'अस्थिरता',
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
	// from game/config + game/featureRules (featureTextVars). Feature names
	// (featureRules FEATURE_NAMES) stay in English in every language, as on the intro card.
	buyMenuTitle: {
		ar: 'اشترِ ميزة', de: 'FEATURE KAUFEN', en: 'BUY A FEATURE', es: 'COMPRA UNA FUNCIÓN', fr: 'ACHETER UNE FONCTION',
		id: 'BELI FITUR', ja: '機能を購入', ko: '기능 구매', pl: 'KUP FUNKCJĘ', pt: 'COMPRAR UM RECURSO',
		ru: 'КУПИТЬ ФУНКЦИЮ', tr: 'ÖZELLİK SATIN AL', vi: 'MUA TÍNH NĂNG', zh: '購買特色遊戲', fi: 'OSTA OMINAISUUS', hi: 'फ़ीचर खरीदें',
	},
	// what each card gives, in a line (2027-01-01: the menu stands on one page); the whole of it is in the confirm dialog and the rules
	buyLineCar: {
		ar: 'دورة واحدة مع {buyCars} من فرسان الاندفاع',
		de: '1 Dreh mit {buyCars} Sturmrittern',
		en: '1 spin with {buyCars} Dash Knights',
		es: '1 tirada con {buyCars} Caballeros de carga',
		fr: '1 tour avec {buyCars} Chevaliers de charge',
		id: '1 putaran dengan {buyCars} Ksatria penerjang',
		ja: '突撃騎士{buyCars}体が確定の1スピン',
		ko: '돌격 기사 {buyCars}명이 나오는 1회 스핀',
		pl: '1 obrót z {buyCars} Rycerzami szarży',
		pt: '1 rodada com {buyCars} Cavaleiros de investida',
		ru: '1 вращение с {buyCars} Рыцарями-рывками',
		tr: '{buyCars} Hücum şövalyesiyle 1 dönüş',
		vi: '1 lượt quay với {buyCars} Hiệp sĩ xung kích',
		zh: '一轉，必出 {buyCars} 位衝刺騎士',
		fi: '1 pyöräytys, {buyCars} Rynnäkkö\u00ADritaria',
		hi: '{buyCars} धावा शूरवीरों वाला 1 स्पिन',
	},
	buyLineDuel: {
		ar: 'دورة واحدة مع {buyDuels} من رموز {duel}',
		de: '1 Dreh mit {buyDuels} {duel}-Symbolen',
		en: '1 spin with {buyDuels} {duel} symbols',
		es: '1 tirada con {buyDuels} símbolos {duel}',
		fr: '1 tour avec {buyDuels} symboles {duel}',
		id: '1 putaran dengan {buyDuels} simbol {duel}',
		ja: '{duel}{buyDuels}個が確定の1スピン',
		ko: '{duel} 심볼 {buyDuels}개가 나오는 1회 스핀',
		pl: '1 obrót z {buyDuels} symbolami {duel}',
		pt: '1 rodada com {buyDuels} símbolos {duel}',
		ru: '1 вращение с {buyDuels} символами {duel}',
		tr: '{buyDuels} {duel} sembolüyle 1 dönüş',
		vi: '1 lượt quay với {buyDuels} biểu tượng {duel}',
		zh: '一轉，必出 {buyDuels} 個 {duel}',
		fi: '1 pyöräytys, {buyDuels} {duel}-symbolia',
		hi: '{buyDuels} {duel} प्रतीकों वाला 1 स्पिन',
	},
	buyLineFg: {
		ar: '{fs} دورات مجانية مع المزيد من فرسان الاندفاع',
		de: '{fs} Freispiele mit mehr Sturmrittern',
		en: '{fs} free spins with more Dash Knights',
		es: '{fs} tiradas gratis con más Caballeros de carga',
		fr: '{fs} tours gratuits avec plus de Chevaliers de charge',
		id: '{fs} putaran gratis, Ksatria penerjang lebih sering',
		ja: '突撃騎士が増えるフリースピン{fs}回',
		ko: '돌격 기사가 더 많이 나오는 무료 스핀 {fs}회',
		pl: '{fs} darmowych obrotów, więcej Rycerzy szarży',
		pt: '{fs} rodadas grátis com mais Cavaleiros de investida',
		ru: '{fs} бесплатных вращений, больше Рыцарей-рывков',
		tr: 'Daha çok Hücum şövalyesiyle {fs} ücretsiz dönüş',
		vi: '{fs} vòng quay miễn phí với nhiều Hiệp sĩ xung kích hơn',
		zh: '{fs} 局免費遊戲，衝刺騎士更多',
		fi: '{fs} ilmais\u00ADkierrosta, enemmän Rynnäkkö\u00ADritareita',
		hi: 'ज़्यादा धावा शूरवीरों वाले {fs} मुफ़्त स्पिन',
	},
	buyLineSfg: {
		ar: '{fs} دورات مجانية. كل {step} مفاتيح تفتح {extra}',
		de: '{fs} Freispiele. Je {step} Schlüssel: eine {extra}',
		en: '{fs} free spins. Every {step} keys: a {extra}',
		es: '{fs} tiradas gratis. Cada {step} llaves: una {extra}',
		fr: '{fs} tours gratuits. Toutes les {step} clés : un {extra}',
		id: '{fs} putaran gratis. Setiap {step} kunci: satu {extra}',
		ja: 'フリースピン{fs}回。鍵{step}本ごとに{extra}',
		ko: '무료 스핀 {fs}회. 열쇠 {step}개마다 {extra}',
		pl: '{fs} darmowych obrotów. Co {step} kluczy: {extra}',
		pt: '{fs} rodadas grátis. A cada {step} chaves: uma {extra}',
		ru: '{fs} бесплатных вращений. За каждые {step} ключей: {extra}',
		tr: '{fs} ücretsiz dönüş. Her {step} anahtarda bir {extra}',
		vi: '{fs} vòng quay miễn phí. Mỗi {step} chìa khóa: một {extra}',
		zh: '{fs} 局免費遊戲，每 {step} 把鑰匙開一次 {extra}',
		fi: '{fs} ilmais\u00ADkierrosta. Joka {step} avainta: {extra}',
		hi: '{fs} मुफ़्त स्पिन। हर {step} चाबियों पर एक {extra}',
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

	// Title of the opening card's fourth panel: the buy control's name.
	introBuyTitle: {
		ar: 'شراء المكافأة', de: 'BONUS KAUFEN', en: 'BUY BONUS', es: 'COMPRAR BONO', fr: 'ACHETER BONUS', id: 'BELI BONUS',
		ja: 'ボーナス購入', ko: '보너스 구매', pl: 'KUP BONUS', pt: 'COMPRAR BÔNUS', ru: 'КУПИТЬ БОНУС', tr: 'BONUS SATIN AL',
		vi: 'MUA THƯỞNG', zh: '購買獎勵', fi: 'OSTA BONUS', hi: 'बोनस खरीदें',
	},
	// Loading-screen tips (2026-11-14). Feature names stay in English.
	tipLines: {
		ar: '{grid}، {lines} خطًا ثابتًا، من اليسار إلى اليمين', de: '{grid}, {lines} FESTE LINIEN, VON LINKS NACH RECHTS', en: '{grid}, {lines} FIXED LINES, LEFT TO RIGHT',
		es: '{grid}, {lines} LÍNEAS FIJAS, DE IZQUIERDA A DERECHA', fr: '{grid}, {lines} LIGNES FIXES, DE GAUCHE À DROITE', id: '{grid}, {lines} GARIS TETAP, KIRI KE KANAN',
		ja: '{grid}、固定{lines}ライン、左から右', ko: '{grid}, 고정 {lines}라인, 왼쪽에서 오른쪽', pl: '{grid}, {lines} STAŁYCH LINII, OD LEWEJ DO PRAWEJ',
		pt: '{grid}, {lines} LINHAS FIXAS, DA ESQUERDA PARA A DIREITA', ru: '{grid}, {lines} ФИКСИРОВАННЫХ ЛИНИЙ, СЛЕВА НАПРАВО', tr: '{grid}, {lines} SABİT ÇİZGİ, SOLDAN SAĞA',
		vi: '{grid}, {lines} DÒNG CỐ ĐỊNH, TỪ TRÁI SANG PHẢI', zh: '{grid}，{lines} 條固定線，由左至右', fi: '{grid}, {lines} KIINTEÄÄ LINJAA, VASEMMALTA OIKEALLE', hi: '{grid}, {lines} स्थिर लाइनें, बाएँ से दाएँ',
	},
	// Loot Knight 12-05: the Dash Knight (DASH STRIKE) — was Hairpin's racing car. Names and figures are {placeholders} from featureTextVars.
	tipCar: {
		ar: '{car}: يندفع الفارس إلى أسفل بكرته ويترك خانات WILD بمضاعف واحد مشترك',
		de: '{car}: DER RITTER STÜRMT SEINE WALZE HINUNTER UND HINTERLÄSST WILD-FELDER MIT EINEM GEMEINSAMEN MULTIPLIKATOR',
		en: '{car}: THE KNIGHT DASHES DOWN HIS REEL AND LEAVES WILD TILES WITH ONE SHARED MULTIPLIER',
		es: '{car}: EL CABALLERO CARGA POR SU RODILLO Y DEJA CASILLAS WILD CON UN MULTIPLICADOR COMPARTIDO',
		fr: '{car} : LE CHEVALIER FONCE LE LONG DE SON ROULEAU ET LAISSE DES CASES WILD AVEC UN MULTIPLICATEUR COMMUN',
		id: '{car}: KSATRIA MENERJANG KE BAWAH GULUNGANNYA DAN MENINGGALKAN SEL WILD DENGAN SATU PENGALI BERSAMA',
		ja: '{car}：騎士がリールを下まで突進し、共通倍率付きのWILDマスを残す',
		ko: '{car}: 기사가 릴 아래까지 돌진해 공통 배수가 붙은 WILD 칸을 남깁니다',
		pl: '{car}: RYCERZ SZARŻUJE W DÓŁ BĘBNA I ZOSTAWIA POLA WILD ZE WSPÓLNYM MNOŻNIKIEM',
		pt: '{car}: O CAVALEIRO INVESTE PELO ROLO E DEIXA CASAS WILD COM UM MULTIPLICADOR PARTILHADO',
		ru: '{car}: РЫЦАРЬ МЧИТСЯ ВНИЗ ПО БАРАБАНУ И ОСТАВЛЯЕТ ЯЧЕЙКИ WILD С ОБЩИМ МНОЖИТЕЛЕМ',
		tr: '{car}: ŞÖVALYE MAKARADAN AŞAĞI ATILIR VE ORTAK ÇARPANLI WILD HÜCRELER BIRAKIR',
		vi: '{car}: HIỆP SĨ LAO XUỐNG ĐÁY GUỒNG VÀ ĐỂ LẠI CÁC Ô WILD VỚI MỘT HỆ SỐ CHUNG',
		zh: '{car}：騎士向下衝刺，沿路鋪出共用倍數的 WILD',
		fi: '{car}: RITARI SYÖKSYY KELAN ALAS JA JÄTTÄÄ WILD-RUUDUT YHTEISELLÄ KERTOIMELLA',
		hi: '{car}: शूरवीर अपनी रील पर नीचे तक धावा बोलता है और एक साझा गुणक वाले WILD खाने छोड़ता है',
	},
	tipDuel: {
		ar: '{duel}: عندما يصله خط رابح يُطبَّق مضاعف الفائز', de: '{duel}: ERREICHT IHN EINE GEWINNLINIE, GILT DER MULTIPLIKATOR DES SIEGERS', en: '{duel}: WHEN A WINNING LINE REACHES IT, THE WINNER’S MULTIPLIER APPLIES',
		es: '{duel}: CUANDO UNA LÍNEA GANADORA LO ALCANZA, SE APLICA EL MULTIPLICADOR DEL VENCEDOR', fr: '{duel} : QUAND UNE LIGNE GAGNANTE L’ATTEINT, LE MULTIPLICATEUR DU VAINQUEUR S’APPLIQUE', id: '{duel}: SAAT GARIS MENANG MENCAPAINYA, PENGALI PEMENANG BERLAKU',
		ja: '{duel}：当選ラインが届くと、勝者の倍率が適用される', ko: '{duel}: 당첨 라인이 닿으면 승자의 배수가 적용됩니다', pl: '{duel}: GDY DOCIERA DO NIEGO WYGRYWAJĄCA LINIA, DZIAŁA MNOŻNIK ZWYCIĘZCY',
		pt: '{duel}: QUANDO UMA LINHA VENCEDORA O ALCANÇA, APLICA-SE O MULTIPLICADOR DO VENCEDOR', ru: '{duel}: КОГДА ДО НЕГО ДОХОДИТ ВЫИГРЫШНАЯ ЛИНИЯ, ДЕЙСТВУЕТ МНОЖИТЕЛЬ ПОБЕДИТЕЛЯ', tr: '{duel}: KAZANAN BİR ÇİZGİ ULAŞTIĞINDA KAZANANIN ÇARPANI GEÇERLİ OLUR',
		vi: '{duel}: KHI DÒNG THẮNG CHẠM TỚI, HỆ SỐ CỦA NGƯỜI THẮNG ĐƯỢC ÁP DỤNG', zh: '{duel}：得分線連到它時，套用勝者的倍數', fi: '{duel}: KUN VOITTOLINJA YLTÄÄ SIIHEN, VOITTAJAN KERROIN ON VOIMASSA', hi: '{duel}: जीतने वाली लाइन पहुँचने पर विजेता का गुणक लागू होता है',
	},
	tipAdd: {
		ar: 'المضاعفات على الخط الرابح الواحد تُجمع',
		de: 'MULTIPLIKATOREN AUF EINER GEWINNLINIE WERDEN ADDIERT',
		en: 'MULTIPLIERS ON ONE WINNING LINE ADD UP',
		es: 'LOS MULTIPLICADORES DE UNA MISMA LÍNEA GANADORA SE SUMAN',
		fr: 'LES MULTIPLICATEURS D’UNE MÊME LIGNE GAGNANTE S’ADDITIONNENT',
		id: 'PENGALI PADA SATU GARIS MENANG DIJUMLAHKAN',
		ja: '同じ当選ライン上の倍率は合算',
		ko: '한 당첨 라인 위의 배수는 더해집니다',
		pl: 'MNOŻNIKI NA JEDNEJ WYGRYWAJĄCEJ LINII SIĘ SUMUJĄ',
		pt: 'OS MULTIPLICADORES NUMA MESMA LINHA VENCEDORA SOMAM-SE',
		ru: 'МНОЖИТЕЛИ НА ОДНОЙ ВЫИГРЫШНОЙ ЛИНИИ СКЛАДЫВАЮТСЯ',
		tr: 'AYNI KAZANAN ÇİZGİDEKİ ÇARPANLAR TOPLANIR',
		vi: 'CÁC HỆ SỐ TRÊN CÙNG MỘT DÒNG THẮNG ĐƯỢC CỘNG LẠI',
		zh: '同一條得分線上的倍數相加',
		fi: 'SAMAN VOITTOLINJAN KERTOIMET LASKETAAN YHTEEN',
		hi: 'एक जीतने वाली लाइन के गुणक जुड़ जाते हैं',
	},
	tipScatter: {
		ar: '{sc} Scatter: {fg} · {ssc} Scatter: {sfg}', de: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}', en: '{sc} SCATTERS: {fg} · {ssc} SCATTERS: {sfg}',
		es: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}', fr: '{sc} SCATTER : {fg} · {ssc} SCATTER : {sfg}', id: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}',
		ja: 'Scatter{sc}個：{fg} · {ssc}個：{sfg}', ko: 'Scatter {sc}개: {fg} · {ssc}개: {sfg}', pl: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}',
		pt: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}', ru: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}', tr: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}',
		vi: '{sc} SCATTER: {fg} · {ssc} SCATTER: {sfg}', zh: '{sc} 個 Scatter：{fg} · {ssc} 個：{sfg}', fi: '{sc} SCATTERIA: {fg} · {ssc} SCATTERIA: {sfg}', hi: '{sc} Scatter: {fg} · {ssc} Scatter: {sfg}',
	},
	// Loot Knight 12-05: keys collected by the Dash Knights, not cells driven
	tipExtraLap: {
		ar: '{sfg}: كل {step} مفاتيح تفتح {extra}',
		de: '{sfg}: JE {step} SCHLÜSSEL SCHALTEN EINE {extra} FREI',
		en: '{sfg}: EVERY {step} KEYS UNLOCK A {extra}',
		es: '{sfg}: CADA {step} LLAVES DESBLOQUEAN UNA {extra}',
		fr: '{sfg} : TOUTES LES {step} CLÉS, UN {extra} EST DÉBLOQUÉ',
		id: '{sfg}: SETIAP {step} KUNCI MEMBUKA {extra}',
		ja: '{sfg}：鍵{step}本ごとに{extra}解放',
		ko: '{sfg}: 열쇠 {step}개마다 {extra}이 열립니다',
		pl: '{sfg}: CO {step} KLUCZY ODBLOKOWUJE {extra}',
		pt: '{sfg}: A CADA {step} CHAVES DESBLOQUEIA-SE UMA {extra}',
		ru: '{sfg}: КАЖДЫЕ {step} КЛЮЧЕЙ ОТКРЫВАЮТ {extra}',
		tr: '{sfg}: HER {step} ANAHTAR BİR {extra} AÇAR',
		vi: '{sfg}: CỨ {step} CHÌA KHÓA MỞ MỘT {extra}',
		zh: '{sfg}：每經過一格收集一把鑰匙，集滿 {step} 把解鎖 {extra}',
		fi: '{sfg}: JOKA {step}. AVAIN AVAA {extra} -KIERROKSEN',
		hi: '{sfg}: हर {step} चाबियाँ एक {extra} खोलती हैं',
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
	menuTitle: {
		ar: 'القائمة',
		de: 'MENÜ',
		en: 'MENU',
		es: 'MENÚ',
		fr: 'MENU',
		id: 'MENU',
		ja: 'メニュー',
		ko: '메뉴',
		pl: 'MENU',
		pt: 'MENU',
		ru: 'МЕНЮ',
		tr: 'MENÜ',
		vi: 'MENU',
		zh: '選單',
		fi: 'VALIKKO',
		hi: 'मेनू',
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
	// ui/ModalError.svelte (self-check 2026-11-14 [274]): what a player reads when
	// the game cannot reach its server, instead of the browser's raw error text.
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
	return vars ? text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m)) : text;
};

/**
 * Pixi Text draws on a canvas whose base direction is the page's (left to
 * right), so an Arabic line is wrapped in a right-to-left isolate
 * (U+2067…U+2069) to lay out as one right-to-left paragraph.
 */
/** the English text, whatever ?lang= says: the loading page and its feature cards are English throughout
 *  (workspace rule 12-12: progress, cards, the continue prompt and their labels stay English in every locale) */
export const gameTextEn = (key: TextKey, vars?: Record<string, string | number>): string => {
	const text = (TEXTS[key] as Record<string, string>).en;
	return vars ? text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m)) : text;
};

export const canvasLine = (text: string): string =>
	stateUrlDerived.lang() === 'ar' ? `\u2067${text}\u2069` : text;

/**
 * Letter-spacing makes the canvas draw glyph by glyph: Arabic and Devanagari
 * lose their joins (and Arabic its order — the loading prompt rendered
 * reversed and unjoined), CJK just gaps. Tracked caps stay for Latin/Cyrillic.
 */
export const trackingFor = (spacing: number): number =>
	['ar', 'hi', 'ja', 'ko', 'zh'].includes(stateUrlDerived.lang()) ? 0 : spacing;
