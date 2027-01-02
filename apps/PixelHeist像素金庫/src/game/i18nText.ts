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
	youHaveWon: {
		ar: 'لقد ربحت', de: 'DU HAST GEWONNEN', en: 'YOU HAVE WON', es: 'HAS GANADO', fr: 'VOUS AVEZ GAGNÉ',
		id: 'ANDA MEMENANGKAN', ja: '獲得', ko: '획득', pl: 'WYGRYWASZ', pt: 'VOCÊ GANHOU',
		ru: 'ВЫ ВЫИГРАЛИ', tr: 'KAZANDINIZ', vi: 'BẠN ĐÃ THẮNG', zh: '您贏得了', fi: 'VOITIT', hi: 'आपने जीता',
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
	// crew cards (components/ui/HeroPickCards.svelte), the intro card and Settings' change button.
	heroPickTitle: {
		ar: 'اختر عضو فريقك',
		de: 'WÄHLE DEIN CREWMITGLIED',
		en: 'CHOOSE YOUR CREW MEMBER',
		es: 'ELIGE A TU CÓMPLICE',
		fr: 'CHOISISSEZ VOTRE COMPLICE',
		id: 'PILIH ANGGOTA TIMMU',
		ja: '仲間を選ぼう',
		ko: '동료를 고르세요',
		pl: 'WYBIERZ WSPÓLNIKA',
		pt: 'ESCOLHA O SEU CÚMPLICE',
		ru: 'ВЫБЕРИТЕ НАПАРНИКА',
		tr: 'EKİP ÜYENİ SEÇ',
		vi: 'CHỌN ĐỒNG ĐỘI CỦA BẠN',
		zh: '選擇你的成員',
		fi: 'VALITSE RIKOSKUMPPANISI',
		hi: 'अपना साथी चुनें',
	},
	heroPickNote: {
		ar: "عضو الفريق يغيّر المظهر فقط. النتائج والاحتمالات وRTP متطابقة للثلاثة.",
		de: "DAS CREWMITGLIED ÄNDERT NUR DAS AUSSEHEN. ERGEBNISSE, CHANCEN UND RTP SIND BEI ALLEN DREI GLEICH.",
		en: "YOUR CREW MEMBER CHANGES LOOKS ONLY. RESULTS, ODDS AND RTP ARE THE SAME FOR ALL THREE.",
		es: "EL CÓMPLICE SOLO CAMBIA EL ASPECTO. RESULTADOS, PROBABILIDADES Y RTP SON IGUALES PARA LOS TRES.",
		fr: "LE COMPLICE NE CHANGE QUE L’APPARENCE. RÉSULTATS, PROBABILITÉS ET RTP SONT IDENTIQUES POUR LES TROIS.",
		id: "ANGGOTA TIM HANYA MENGUBAH TAMPILAN. HASIL, PELUANG, DAN RTP SAMA UNTUK KETIGANYA.",
		ja: "仲間で変わるのは見た目だけ。結果・確率・RTPは3人とも同じです。",
		ko: "동료는 외형만 바꿉니다. 결과, 확률, RTP는 세 명 모두 같습니다.",
		pl: "WSPÓLNIK ZMIENIA TYLKO WYGLĄD. WYNIKI, SZANSE I RTP SĄ TAKIE SAME DLA CAŁEJ TRÓJKI.",
		pt: "O CÚMPLICE SÓ MUDA O ASPETO. RESULTADOS, PROBABILIDADES E RTP SÃO IGUAIS PARA OS TRÊS.",
		ru: "НАПАРНИК МЕНЯЕТ ТОЛЬКО ВНЕШНИЙ ВИД. РЕЗУЛЬТАТЫ, ВЕРОЯТНОСТИ И RTP У ВСЕХ ТРОИХ ОДИНАКОВЫ.",
		tr: "EKİP ÜYESİ YALNIZCA GÖRÜNÜMÜ DEĞİŞTİRİR. SONUÇLAR, OLASILIKLAR VE RTP ÜÇÜNDE DE AYNIDIR.",
		vi: "ĐỒNG ĐỘI CHỈ ĐỔI NGOẠI HÌNH. KẾT QUẢ, XÁC SUẤT VÀ RTP GIỐNG NHAU CHO CẢ BA.",
		zh: "成員只改變外觀與動畫，三位成員的結果、機率與 RTP 完全相同。",
		fi: "RIKOSKUMPPANI MUUTTAA VAIN ULKONÄKÖÄ. TULOKSET, TODENNÄKÖISYYDET JA RTP OVAT SAMAT KAIKILLA KOLMELLA.",
		hi: "साथी केवल रूप बदलता है। तीनों के लिए परिणाम, संभावनाएँ और RTP एक जैसे हैं।",
	},
	heroChange: {
		ar: 'تغيير العضو',
		de: 'CREW WECHSELN',
		en: 'CHANGE CREW',
		es: 'CAMBIAR CÓMPLICE',
		fr: 'CHANGER DE COMPLICE',
		id: 'GANTI ANGGOTA',
		ja: '仲間を変更',
		ko: '동료 변경',
		pl: 'ZMIEŃ WSPÓLNIKA',
		pt: 'TROCAR CÚMPLICE',
		ru: 'СМЕНИТЬ НАПАРНИКА',
		tr: 'ÜYE DEĞİŞTİR',
		vi: 'ĐỔI ĐỒNG ĐỘI',
		zh: '更換成員',
		fi: 'VAIHDA KUMPPANIA',
		hi: 'साथी बदलें',
	},
	// ── Pixi loading screen (components/LoadingScreen.svelte): the line under
	// the logo, the progress label and the cycling tips. No restricted words, so
	// social play (English) reads the en entries as they are.
	loadLines: {
		ar: '{lines} خطاً', de: '{lines} LINIEN', en: '{lines} LINES', es: '{lines} LÍNEAS', fr: '{lines} LIGNES',
		id: '{lines} GARIS', ja: '{lines}ライン', ko: '{lines}라인', pl: '{lines} LINII', pt: '{lines} LINHAS',
		ru: '{lines} ЛИНИЙ', tr: '{lines} ÇİZGİ', vi: '{lines} ĐƯỜNG', zh: '{lines} 線', fi: '{lines} LINJAA', hi: '{lines} लाइनें',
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
	// 12-18 active modes (KO Arcade's generic keys) and this game's own mode summaries
	activeHead: {
		ar: "دورات مفعّلة",
		de: "AKTIVE DREHUNGEN",
		en: "ACTIVE SPINS",
		es: "GIROS ACTIVOS",
		fr: "TOURS ACTIFS",
		id: "PUTARAN AKTIF",
		ja: "アクティブスピン",
		ko: "액티브 스핀",
		pl: "AKTYWNE SPINY",
		pt: "GIROS ATIVOS",
		ru: "АКТИВНЫЕ ВРАЩЕНИЯ",
		tr: "AKTİF DÖNÜŞLER",
		vi: "LƯỢT QUAY KÍCH HOẠT",
		zh: "啟用模式",
		fi: "AKTIIVISET KIERROKSET",
		hi: "सक्रिय स्पिन",
	},

	activeButton: {
		ar: "تفعيل",
		de: "AKTIVIEREN",
		en: "ACTIVATE",
		es: "ACTIVAR",
		fr: "ACTIVER",
		id: "AKTIFKAN",
		ja: "有効にする",
		ko: "활성화",
		pl: "WŁĄCZ",
		pt: "ATIVAR",
		ru: "ВКЛЮЧИТЬ",
		tr: "ETKİNLEŞTİR",
		vi: "KÍCH HOẠT",
		zh: "啟用",
		fi: "AKTIVOI",
		hi: "सक्रिय करें",
	},

	activeOn: {
		ar: "مفعّل",
		de: "AKTIV",
		en: "ACTIVE",
		es: "ACTIVO",
		fr: "ACTIF",
		id: "AKTIF",
		ja: "有効中",
		ko: "활성 중",
		pl: "WŁĄCZONY",
		pt: "ATIVO",
		ru: "ВКЛЮЧЕНО",
		tr: "AKTİF",
		vi: "ĐANG BẬT",
		zh: "啟用中",
		fi: "PÄÄLLÄ",
		hi: "सक्रिय",
	},

	activeTicker: {
		ar: "{title} مفعّل",
		de: "{title} IST AKTIV",
		en: "{title} IS ACTIVE",
		es: "{title} ACTIVO",
		fr: "{title} ACTIF",
		id: "{title} AKTIF",
		ja: "{title} 有効中",
		ko: "{title} 활성 중",
		pl: "{title} WŁĄCZONY",
		pt: "{title} ATIVO",
		ru: "{title} ВКЛЮЧЕНО",
		tr: "{title} AKTİF",
		vi: "{title} ĐANG BẬT",
		zh: "{title} 啟用中",
		fi: "{title} PÄÄLLÄ",
		hi: "{title} सक्रिय",
	},

	activeDialog: {
		ar: "تكلفة كل دورة {times}× من رهانك ({value})، بنسبة RTP تبلغ {rtp}. {summary} يبقى {title} مفعّلًا دورة بعد دورة حتى توقفه. الحد الأقصى للربح: {max}× من رهانك.",
		de: "Jede Drehung kostet {times}× deinen Einsatz ({value}), bei einem RTP von {rtp}. {summary} {title} bleibt Drehung für Drehung aktiv, bis du es ausschaltest. Maximalgewinn: {max}× deines Einsatzes.",
		en: "Each spin is played at {times}× your amount ({value}), at an RTP of {rtp}. {summary} {title} stays on, spin after spin, until you switch it off. Maximum win: {max}× your amount.",
		es: "Cada giro cuesta {times}× tu apuesta ({value}), con un RTP de {rtp}. {summary} {title} permanece activo, giro tras giro, hasta que lo desactives. Ganancia máxima: {max}× tu apuesta.",
		fr: "Chaque tour coûte {times}× votre mise ({value}), pour un RTP de {rtp}. {summary} {title} reste actif, tour après tour, jusqu'à ce que vous le désactiviez. Gain maximal : {max}× votre mise.",
		id: "Setiap putaran berbiaya {times}× taruhan Anda ({value}), dengan RTP {rtp}. {summary} {title} tetap aktif, putaran demi putaran, sampai Anda mematikannya. Kemenangan maksimum: {max}× taruhan Anda.",
		ja: "1スピンの費用はベットの{times}倍（{value}）、RTPは{rtp}です。{summary}{title}はオフにするまで毎スピン有効です。最大配当：ベットの{max}倍。",
		ko: "스핀당 비용은 베팅의 {times}배({value})이며 RTP는 {rtp}입니다. {summary} {title}은(는) 끌 때까지 매 스핀 유지됩니다. 최대 당첨: 베팅의 {max}배.",
		pl: "Każdy spin kosztuje {times}× zakładu ({value}), przy RTP {rtp}. {summary} {title} pozostaje włączony, spin po spinie, dopóki go nie wyłączysz. Maksymalna wygrana: {max}× zakładu.",
		pt: "Cada giro custa {times}× sua aposta ({value}), com RTP de {rtp}. {summary} {title} permanece ativo, giro após giro, até você desativá-lo. Ganho máximo: {max}× sua aposta.",
		ru: "Каждое вращение стоит {times}× ставки ({value}), RTP {rtp}. {summary} {title} действует вращение за вращением, пока вы его не отключите. Максимальный выигрыш: {max}× ставки.",
		tr: "Her dönüşün maliyeti bahsinizin {times}× katıdır ({value}), RTP {rtp}. {summary} {title}, siz kapatana kadar her dönüşte açık kalır. Maksimum kazanç: bahsinizin {max}× katı.",
		vi: "Mỗi lượt quay tốn {times}× tiền cược ({value}), với RTP {rtp}. {summary} {title} duy trì qua từng lượt quay cho đến khi bạn tắt. Thắng tối đa: {max}× tiền cược.",
		zh: "每轉花費押注的 {times} 倍（{value}），RTP 為 {rtp}。{summary}{title} 開啟後每轉持續生效，直到你關閉為止。最高獎金：押注的 {max} 倍。",
		fi: "Jokainen kierros maksaa {times}× panoksesi ({value}), RTP {rtp}. {summary} {title} pysyy päällä kierros kierrokselta, kunnes kytket sen pois. Suurin voitto: {max}× panoksesi.",
		hi: "हर स्पिन की कीमत आपके दांव का {times}× ({value}) है, RTP {rtp}। {summary} {title} हर स्पिन चालू रहता है जब तक आप इसे बंद न करें। अधिकतम जीत: आपके दांव का {max}×।",
	},

	activePerSpin: {
		ar: "{times}× / دورة",
		de: "{times}× / Drehung",
		en: "{times}× / spin",
		es: "{times}× / giro",
		fr: "{times}× / tour",
		id: "{times}× / putaran",
		ja: "{times}× / スピン",
		ko: "{times}× / 스핀",
		pl: "{times}× / spin",
		pt: "{times}× / giro",
		ru: "{times}× / вращение",
		tr: "{times}× / dönüş",
		vi: "{times}× / lượt",
		zh: "{times}× / 每轉",
		fi: "{times}× / kierros",
		hi: "{times}× / स्पिन",
	},

	activeLede: {
		ar: "يبقى مفعّلًا حتى توقفه، دورة بعد دورة.",
		de: "Bleibt Drehung für Drehung aktiv, bis du es ausschaltest.",
		en: "Stays on, spin after spin, until you switch it off.",
		es: "Permanece activo, giro tras giro, hasta que lo desactives.",
		fr: "Reste actif, tour après tour, jusqu’à ce que vous le désactiviez.",
		id: "Tetap aktif, putaran demi putaran, sampai Anda mematikannya.",
		ja: "オフにするまで毎スピン有効です。",
		ko: "끌 때까지 매 스핀 유지됩니다.",
		pl: "Pozostaje włączony, spin po spinie, dopóki go nie wyłączysz.",
		pt: "Fica ativo, giro após giro, até você desativá-lo.",
		ru: "Действует вращение за вращением, пока вы его не отключите.",
		tr: "Siz kapatana kadar her dönüşte açık kalır.",
		vi: "Duy trì qua từng lượt quay cho đến khi bạn tắt.",
		zh: "開啟後每轉持續生效，直到你關閉為止。",
		fi: "Pysyy päällä kierros kierrokselta, kunnes kytket sen pois.",
		hi: "बंद करने तक हर स्पिन चालू रहता है।",
	},

	activeSumHeat: {
		en: 'More vaults on the reels: Hold & Spin comes about {n}× as often.',
		zh: '轉輪上的金庫變多：Hold & Spin 約 {n} 倍頻率出現。',
		ja: 'リールの金庫が増加：ホールド＆スピンが約{n}倍の頻度で発生します。',
		ko: '릴 위 금고 증가: 홀드 앤 스핀이 약 {n}배 자주 나옵니다.',
		de: 'Mehr Tresore auf den Walzen: Hold & Spin kommt etwa {n}× so oft.',
		es: 'Más cajas fuertes en los rodillos: Hold & Spin llega unas {n}× más a menudo.',
		fr: 'Plus de coffres sur les rouleaux : le Hold & Spin arrive environ {n}× plus souvent.',
		id: 'Lebih banyak brankas di gulungan: Hold & Spin muncul sekitar {n}× lebih sering.',
		pl: 'Więcej sejfów na bębnach: Hold & Spin pojawia się około {n}× częściej.',
		pt: 'Mais cofres nos rolos: o Hold & Spin aparece cerca de {n}× mais vezes.',
		ru: 'Больше сейфов на барабанах: Hold & Spin выпадает примерно в {n}× чаще.',
		tr: 'Makaralarda daha fazla kasa: Hold & Spin yaklaşık {n}× daha sık gelir.',
		vi: 'Nhiều két sắt hơn trên cuộn: Hold & Spin xuất hiện thường xuyên hơn khoảng {n}×.',
		fi: 'Enemmän holveja rullilla: Hold & Spin tulee noin {n}× useammin.',
		hi: 'रीलों पर ज़्यादा तिजोरियाँ: होल्ड एंड स्पिन लगभग {n}× बार ज़्यादा आता है।',
		ar: 'خزائن أكثر على البكرات: يأتي Hold & Spin أكثر بنحو {n}× مرة.',
	},

	activeSumInside: {
		en: 'Vaults crowd the reels: Hold & Spin about once every {n} spins.',
		zh: '金庫擠滿轉輪：Hold & Spin 約每 {n} 轉出現一次。',
		ja: '金庫がリールに集結：ホールド＆スピンが約{n}スピンに1回発生します。',
		ko: '금고가 릴을 가득 채움: 홀드 앤 스핀이 약 {n}스핀마다 한 번 나옵니다.',
		de: 'Tresore füllen die Walzen: Hold & Spin etwa einmal alle {n} Drehungen.',
		es: 'Las cajas fuertes llenan los rodillos: Hold & Spin cerca de una vez cada {n} giros.',
		fr: 'Les coffres envahissent les rouleaux : un Hold & Spin environ tous les {n} tours.',
		id: 'Brankas memenuhi gulungan: Hold & Spin sekitar sekali setiap {n} putaran.',
		pl: 'Sejfy wypełniają bębny: Hold & Spin mniej więcej raz na {n} spinów.',
		pt: 'Cofres lotam os rolos: Hold & Spin cerca de uma vez a cada {n} giros.',
		ru: 'Сейфы заполняют барабаны: Hold & Spin примерно раз в {n} вращений.',
		tr: 'Kasalar makaraları doldurur: Hold & Spin yaklaşık her {n} dönüşte bir.',
		vi: 'Két sắt chen kín cuộn: Hold & Spin khoảng mỗi {n} lượt quay một lần.',
		fi: 'Holvit täyttävät rullat: Hold & Spin noin kerran {n} kierroksessa.',
		hi: 'तिजोरियाँ रीलों पर भर जाती हैं: होल्ड एंड स्पिन लगभग हर {n} स्पिन में एक बार।',
		ar: 'الخزائن تملأ البكرات: Hold & Spin مرة كل {n} دورة تقريبًا.',
	},

	buySumHs: {
		en: 'Hold & Spin with {r} respins: vaults lock in, and keys, dynamite and alarms can land.',
		zh: 'Hold & Spin，{r} 次重轉：金庫鎖定，還可能落下鑰匙、炸藥和警報。',
		ja: 'リスピン{r}回のホールド＆スピン：金庫が固定され、鍵・ダイナマイト・警報も出現します。',
		ko: '리스핀 {r}회 홀드 앤 스핀: 금고가 고정되고 열쇠, 다이너마이트, 경보가 나올 수 있습니다.',
		de: 'Hold & Spin mit {r} Respins: Tresore rasten ein, und Schlüssel, Dynamit und Alarme können landen.',
		es: 'Hold & Spin con {r} re-giros: las cajas se fijan y pueden caer llaves, dinamita y alarmas.',
		fr: 'Hold & Spin avec {r} relances : les coffres se verrouillent, et clés, dynamite et alarmes peuvent tomber.',
		id: 'Hold & Spin dengan {r} putaran ulang: brankas terkunci, dan kunci, dinamit, serta alarm bisa muncul.',
		pl: 'Hold & Spin z {r} respinami: sejfy się blokują, mogą wypaść klucze, dynamit i alarmy.',
		pt: 'Hold & Spin com {r} re-giros: os cofres travam, e chaves, dinamite e alarmes podem cair.',
		ru: 'Hold & Spin с {r} повторными вращениями: сейфы фиксируются, могут выпасть ключи, динамит и сигнализация.',
		tr: '{r} yeniden dönüşlü Hold & Spin: kasalar kilitlenir; anahtar, dinamit ve alarm düşebilir.',
		vi: 'Hold & Spin với {r} lượt quay lại: két sắt được giữ, có thể rơi chìa khóa, thuốc nổ và báo động.',
		fi: 'Hold & Spin {r} uusintakierroksella: holvit lukittuvat, ja avaimia, dynamiittia ja hälytyksiä voi pudota.',
		hi: '{r} रीस्पिन वाला होल्ड एंड स्पिन: तिजोरियाँ लॉक होती हैं, और चाबी, डायनामाइट व अलार्म आ सकते हैं।',
		ar: 'Hold & Spin مع {r} دورات إعادة: تُقفل الخزائن، ويمكن أن تظهر مفاتيح وديناميت وإنذارات.',
	},

	buySumRich: {
		en: 'Hold & Spin with vault values from {v}× and more keys and dynamite.',
		zh: 'Hold & Spin，金庫金額從 {v}× 起，鑰匙和炸藥更多。',
		ja: '金庫の金額が{v}倍から、鍵とダイナマイトが多いホールド＆スピン。',
		ko: '금고 금액이 {v}배부터 시작하고 열쇠와 다이너마이트가 더 많은 홀드 앤 스핀.',
		de: 'Hold & Spin mit Tresorwerten ab {v}× und mehr Schlüsseln und Dynamit.',
		es: 'Hold & Spin con valores de caja desde {v}× y más llaves y dinamita.',
		fr: 'Hold & Spin avec des coffres à partir de {v}× et plus de clés et de dynamite.',
		id: 'Hold & Spin dengan nilai brankas mulai {v}× serta lebih banyak kunci dan dinamit.',
		pl: 'Hold & Spin z wartościami sejfów od {v}× i większą liczbą kluczy oraz dynamitu.',
		pt: 'Hold & Spin com cofres a partir de {v}× e mais chaves e dinamite.',
		ru: 'Hold & Spin со значениями сейфов от {v}× и большим числом ключей и динамита.',
		tr: '{v}× ile başlayan kasa değerleri, daha fazla anahtar ve dinamitle Hold & Spin.',
		vi: 'Hold & Spin với giá trị két từ {v}× cùng nhiều chìa khóa và thuốc nổ hơn.',
		fi: 'Hold & Spin, jossa holvien arvot alkavat {v}× ja avaimia sekä dynamiittia on enemmän.',
		hi: '{v}× से शुरू होने वाली तिजोरी राशि और ज़्यादा चाबी व डायनामाइट वाला होल्ड एंड स्पिन।',
		ar: 'Hold & Spin بقيم خزائن تبدأ من {v}× ومزيد من المفاتيح والديناميت.',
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
