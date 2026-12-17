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
	buyMenuLede: {
		// 2026-11-14: four buys, two of them single spins (STRAIGHT DASH, WHEEL TO WHEEL), so the lede no longer says "free-spin features"
		ar: 'ادخل مباشرةً إحدى الميزات الـ{n} مقابل مضاعف رهانك الظاهر على بطاقتها.',
		de: 'Steigen Sie direkt in eines der {n} Features ein – zum Vielfachen Ihres Einsatzes, das auf seiner Karte steht.',
		en: 'Go straight to one of the {n} features, for the multiple of your bet shown on its card.',
		es: 'Entra directamente en una de las {n} funciones por el múltiplo de tu apuesta que indica su tarjeta.',
		fr: "Accédez directement à l'une des {n} fonctions pour le multiple de votre mise indiqué sur sa carte.",
		id: 'Masuk langsung ke salah satu dari {n} fitur dengan kelipatan taruhan yang tertera di kartunya.',
		ja: '{n}種類の機能のいずれかに、カードに表示されたベット倍率で直接入れます。',
		ko: '{n}가지 기능 중 하나에 카드에 표시된 베팅 배수로 바로 들어갑니다.',
		pl: 'Wejdź bezpośrednio do jednej z {n} funkcji za wielokrotność zakładu podaną na jej karcie.',
		pt: 'Entre diretamente numa das {n} funcionalidades pelo múltiplo da sua aposta indicado no cartão.',
		ru: 'Войдите сразу в одну из {n} функций за кратную ставку, указанную на её карточке.',
		tr: '{n} özellikten birine, kartında yazan bahis katıyla doğrudan girin.',
		vi: 'Vào thẳng một trong {n} tính năng với bội số mức cược ghi trên thẻ.',
		zh: '直接進入 {n} 種特色玩法之一，費用為卡片上標示的押注倍數。',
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
	// Hero Squad 12-06: HERO STRIKE / free games / super free games. Names and figures are {placeholders} from featureTextVars.
	tipCar: {
		ar: '{car}: يضع كل بطل WILD في عمود أو صف أو صليب بمضاعف مشترك واحد',
		de: '{car}: JEDER HELD LEGT WILD IN EINER SPALTE, REIHE ODER EINEM KREUZ MIT EINEM GEMEINSAMEN MULTIPLIKATOR',
		en: '{car}: EVERY HERO LAYS WILD IN A COLUMN, ROW OR CROSS WITH ONE SHARED MULTIPLIER',
		es: '{car}: CADA HÉROE COLOCA WILD EN COLUMNA, FILA O CRUZ CON UN MULTIPLICADOR COMPARTIDO',
		fr: '{car} : CHAQUE HÉROS POSE DES WILD EN COLONNE, EN RANGÉE OU EN CROIX AVEC UN MULTIPLICATEUR COMMUN',
		id: '{car}: SETIAP PAHLAWAN MEMASANG WILD DALAM KOLOM, BARIS, ATAU SILANG DENGAN SATU PENGALI BERSAMA',
		ja: '{car}：ヒーローが縦・横・十字にWILDを置き、倍率を共有',
		ko: '{car}: 영웅이 세로, 가로, 십자로 WILD를 놓고 배수를 공유합니다',
		pl: '{car}: KAŻDY BOHATER KŁADZIE WILD W KOLUMNIE, RZĘDZIE LUB KRZYŻU ZE WSPÓLNYM MNOŻNIKIEM',
		pt: '{car}: CADA HERÓI COLOCA WILD EM COLUNA, LINHA OU CRUZ COM UM MULTIPLICADOR PARTILHADO',
		ru: '{car}: КАЖДЫЙ ГЕРОЙ КЛАДЁТ WILD СТОЛБЦОМ, РЯДОМ ИЛИ КРЕСТОМ С ОБЩИМ МНОЖИТЕЛЕМ',
		tr: '{car}: HER KAHRAMAN SÜTUN, SATIR VEYA HAÇ ŞEKLİNDE ORTAK ÇARPANLI WILD YERLEŞTİRİR',
		vi: '{car}: MỖI ANH HÙNG ĐẶT WILD THEO CỘT, HÀNG HOẶC CHỮ THẬP VỚI MỘT HỆ SỐ CHUNG',
		zh: '{car}：英雄以直排、橫排或十字鋪出 WILD，共用一個倍數',
		fi: '{car}: JOKAINEN SANKARI ASETTAA WILDIN SARAKKEESEEN, RIVIIN TAI RISTIIN YHTEISELLÄ KERTOIMELLA',
		hi: '{car}: हर नायक कॉलम, पंक्ति या क्रॉस में एक साझा गुणक वाले WILD रखता है',
	},
	tipDuel: {
		ar: '{fg}: يبقى الأبطال ويمشون يسارًا ويرتفعون مستوى',
		de: '{fg}: HELDEN BLEIBEN, GEHEN NACH LINKS UND STEIGEN AUF',
		en: '{fg}: HEROES STAY, WALK LEFT AND LEVEL UP',
		es: '{fg}: LOS HÉROES SE QUEDAN, AVANZAN A LA IZQUIERDA Y SUBEN DE NIVEL',
		fr: '{fg} : LES HÉROS RESTENT, AVANCENT VERS LA GAUCHE ET MONTENT DE NIVEAU',
		id: '{fg}: PAHLAWAN TETAP, BERJALAN KE KIRI, DAN NAIK LEVEL',
		ja: '{fg}：ヒーローが残り、左へ歩き、レベルアップ',
		ko: '{fg}: 영웅이 남아 왼쪽으로 걷고 레벨이 오릅니다',
		pl: '{fg}: BOHATEROWIE ZOSTAJĄ, IDĄ W LEWO I AWANSUJĄ',
		pt: '{fg}: OS HERÓIS FICAM, ANDAM PARA A ESQUERDA E SOBEM DE NÍVEL',
		ru: '{fg}: ГЕРОИ ОСТАЮТСЯ, ИДУТ ВЛЕВО И ПОВЫШАЮТ УРОВЕНЬ',
		tr: '{fg}: KAHRAMANLAR KALIR, SOLA YÜRÜR VE SEVİYE ATLAR',
		vi: '{fg}: ANH HÙNG Ở LẠI, ĐI SANG TRÁI VÀ LÊN CẤP',
		zh: '{fg}：英雄留在盤面、往左走並升級',
		fi: '{fg}: SANKARIT JÄÄVÄT, KÄVELEVÄT VASEMMALLE JA NOUSEVAT TASOLLA',
		hi: '{fg}: नायक रहते हैं, बाईं ओर चलते हैं और स्तर बढ़ाते हैं',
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
	tipExtraLap: {
		ar: '{sfg}: يبدأ كل بطل جديد من المستوى {sfgLevel}',
		de: '{sfg}: JEDER NEUE HELD BEGINNT AUF STUFE {sfgLevel}',
		en: '{sfg}: EVERY NEW HERO STARTS AT LEVEL {sfgLevel}',
		es: '{sfg}: CADA HÉROE NUEVO EMPIEZA EN EL NIVEL {sfgLevel}',
		fr: '{sfg} : CHAQUE NOUVEAU HÉROS COMMENCE AU NIVEAU {sfgLevel}',
		id: '{sfg}: SETIAP PAHLAWAN BARU MULAI DI LEVEL {sfgLevel}',
		ja: '{sfg}：新しいヒーローはレベル{sfgLevel}から',
		ko: '{sfg}: 새 영웅은 레벨 {sfgLevel}에서 시작합니다',
		pl: '{sfg}: KAŻDY NOWY BOHATER ZACZYNA OD POZIOMU {sfgLevel}',
		pt: '{sfg}: CADA NOVO HERÓI COMEÇA NO NÍVEL {sfgLevel}',
		ru: '{sfg}: КАЖДЫЙ НОВЫЙ ГЕРОЙ НАЧИНАЕТ С УРОВНЯ {sfgLevel}',
		tr: '{sfg}: HER YENİ KAHRAMAN SEVİYE {sfgLevel} İLE BAŞLAR',
		vi: '{sfg}: MỖI ANH HÙNG MỚI BẮT ĐẦU Ở CẤP {sfgLevel}',
		zh: '{sfg}：每位新英雄從 {sfgLevel} 級開始',
		fi: '{sfg}: JOKAINEN UUSI SANKARI ALOITTAA TASOLTA {sfgLevel}',
		hi: '{sfg}: हर नया नायक स्तर {sfgLevel} से शुरू होता है',
	},
	// Hero Squad pick cards (components/ui/HeroPickCards.svelte), the intro card and Settings' change button.
	heroPickTitle: {
		ar: 'اختر بطلك',
		de: 'WÄHLE DEINEN HELDEN',
		en: 'CHOOSE YOUR HERO',
		es: 'ELIGE TU HÉROE',
		fr: 'CHOISISSEZ VOTRE HÉROS',
		id: 'PILIH PAHLAWANMU',
		ja: 'ヒーローを選ぼう',
		ko: '영웅을 고르세요',
		pl: 'WYBIERZ BOHATERA',
		pt: 'ESCOLHA O SEU HERÓI',
		ru: 'ВЫБЕРИТЕ ГЕРОЯ',
		tr: 'KAHRAMANINI SEÇ',
		vi: 'CHỌN ANH HÙNG CỦA BẠN',
		zh: '選擇你的英雄',
		fi: 'VALITSE SANKARISI',
		hi: 'अपना नायक चुनें',
	},
	heroPickNote: {
		ar: 'البطل يغيّر المظهر فقط. النتائج والاحتمالات وRTP متطابقة للثلاثة.',
		de: 'DER HELD ÄNDERT NUR DAS AUSSEHEN. ERGEBNISSE, CHANCEN UND RTP SIND BEI ALLEN DREI GLEICH.',
		en: 'YOUR HERO CHANGES LOOKS ONLY. RESULTS, ODDS AND RTP ARE THE SAME FOR ALL THREE.',
		es: 'EL HÉROE SOLO CAMBIA EL ASPECTO. RESULTADOS, PROBABILIDADES Y RTP SON IGUALES PARA LOS TRES.',
		fr: 'LE HÉROS NE CHANGE QUE L’APPARENCE. RÉSULTATS, PROBABILITÉS ET RTP SONT IDENTIQUES POUR LES TROIS.',
		id: 'PAHLAWAN HANYA MENGUBAH TAMPILAN. HASIL, PELUANG, DAN RTP SAMA UNTUK KETIGANYA.',
		ja: 'ヒーローで変わるのは見た目だけ。結果・確率・RTPは3人とも同じです。',
		ko: '영웅은 외형만 바꿉니다. 결과, 확률, RTP는 세 영웅 모두 같습니다.',
		pl: 'BOHATER ZMIENIA TYLKO WYGLĄD. WYNIKI, SZANSE I RTP SĄ TAKIE SAME DLA CAŁEJ TRÓJKI.',
		pt: 'O HERÓI SÓ MUDA O ASPETO. RESULTADOS, PROBABILIDADES E RTP SÃO IGUAIS PARA OS TRÊS.',
		ru: 'ГЕРОЙ МЕНЯЕТ ТОЛЬКО ВНЕШНИЙ ВИД. РЕЗУЛЬТАТЫ, ВЕРОЯТНОСТИ И RTP У ВСЕХ ТРОИХ ОДИНАКОВЫ.',
		tr: 'KAHRAMAN YALNIZCA GÖRÜNÜMÜ DEĞİŞTİRİR. SONUÇLAR, OLASILIKLAR VE RTP ÜÇÜNDE DE AYNIDIR.',
		vi: 'ANH HÙNG CHỈ ĐỔI NGOẠI HÌNH. KẾT QUẢ, XÁC SUẤT VÀ RTP GIỐNG NHAU CHO CẢ BA.',
		zh: '英雄只改變外觀與動畫，三位英雄的結果、機率與 RTP 完全相同。',
		fi: 'SANKARI MUUTTAA VAIN ULKONÄKÖÄ. TULOKSET, TODENNÄKÖISYYDET JA RTP OVAT SAMAT KAIKILLA KOLMELLA.',
		hi: 'नायक केवल रूप बदलता है। तीनों के लिए परिणाम, संभावनाएँ और RTP एक जैसे हैं।',
	},
	heroChange: {
		ar: 'تغيير البطل',
		de: 'HELD WECHSELN',
		en: 'CHANGE HERO',
		es: 'CAMBIAR DE HÉROE',
		fr: 'CHANGER DE HÉROS',
		id: 'GANTI PAHLAWAN',
		ja: 'ヒーロー変更',
		ko: '영웅 변경',
		pl: 'ZMIEŃ BOHATERA',
		pt: 'TROCAR DE HERÓI',
		ru: 'СМЕНИТЬ ГЕРОЯ',
		tr: 'KAHRAMAN DEĞİŞTİR',
		vi: 'ĐỔI ANH HÙNG',
		zh: '更換英雄',
		fi: 'VAIHDA SANKARIA',
		hi: 'नायक बदलें',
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
/** the English line whatever ?lang= says: the loading screen and its intro card stay English (wp/AGENTS.md 讀取頁) */
export const gameTextEn = (key: TextKey, vars?: Record<string, string | number>): string => {
	const text = (TEXTS[key] as Record<string, string>).en;
	return vars ? text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m)) : text;
};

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
export const canvasLine = (text: string): string =>
	stateUrlDerived.lang() === 'ar' ? `\u2067${text}\u2069` : text;

/**
 * Letter-spacing makes the canvas draw glyph by glyph: Arabic and Devanagari
 * lose their joins (and Arabic its order — the loading prompt rendered
 * reversed and unjoined), CJK just gaps. Tracked caps stay for Latin/Cyrillic.
 */
export const trackingFor = (spacing: number): number =>
	['ar', 'hi', 'ja', 'ko', 'zh'].includes(stateUrlDerived.lang()) ? 0 : spacing;
