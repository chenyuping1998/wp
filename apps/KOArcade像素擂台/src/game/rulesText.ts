import config from './config';
import { FEATURE_NAMES, featureTextVars, multiplierList } from './featureRules';
import { CHALLENGER_HP, FIGHTER_NAME, KO_SPINS, LADDER, OPP_HP, SFG_START_MULT, SUPER_BUY_HITS, SUPER_MAX_HITS, SUPER_POWERS, UFG_START_MULT } from './fightRules';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * This game's own sentences for the rules page, the pay table and the feature
 * cards, in every UI language. Every figure is a {placeholder} filled from
 * config.ts or featureRules.ts (featureTextVars), so a math change never needs
 * a hunt through sixteen languages. Feature names ({car} SUPER MOVE, {fg} SURVIVAL,
 * {sfg} SUPER SURVIVAL; featureRules FEATURE_NAMES), fighter names, WILD
 * and Scatter stay in English in every language, as on the board and the intro card.
 *
 * English is the master (brief 1123E). English is also what social play reads,
 * so it avoids the restricted words (no bet / buy / pay / cost): awards and
 * results only (design/check_social_words.mjs rule 6 scans it).
 */
export type RulesSection = { title: string; body: readonly string[] };
export type GameText = {
	/** the WILD section's text */
	wild: string;
	/** feature sections of the rules page, in reading order */
	sections: readonly RulesSection[];
	/** the Scatter line (pay table and rules) */
	scatter: (n?: number) => string;
	/** one line per feature card: SURVIVAL, SUPER SURVIVAL, SUPER MOVE spin */
	/** [3] ULTRA SURVIVAL (12-18, the 500x buy) */
	tiers: readonly [string, string, string, string];
	/** the one-spin super modes' multiplier, one short line (their cards) */
	power: string;
	/** how many spins each feature can add (replaces the shared "no limit" sentence) */
	limits: string;
	/** short pay-table lines of the special symbols that have no payout of their own */
	special: Record<'HERO', string>;
	symbols: Record<string, string>;
	/** title of the fighter pick section (pick cards, intro card) */
	pickTitle: string;
	ptFoot: (max: string) => string;
};

type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'HERO' | 'S';
// Names of the picture symbols, from KO Arcade's art brief (proposals/KOArcade像素擂台/KOARCADE_美術需求單.md §4):
// belt, trophy, gloves, fight poster, energy drink, the ring bell Scatter; the four low symbols are arcade buttons.
// HERO is kept as the key of the SUPER MOVE line (pay table / intro card plumbing from Hero Squad).
const GEM_NAMES: Record<RulesLang, Record<'L1' | 'L2' | 'L3' | 'L4', string>> = {
	en: { L1: "Red Star Button", L2: "Blue Circle Button", L3: "Green Triangle Button", L4: "Yellow Square Button" },
	zh: { L1: "紅星按鈕", L2: "藍圓按鈕", L3: "綠三角按鈕", L4: "黃方按鈕" },
	de: { L1: "Roter Sternknopf", L2: "Blauer Kreisknopf", L3: "Grüner Dreieckknopf", L4: "Gelber Quadratknopf" },
	fr: { L1: "Bouton étoile rouge", L2: "Bouton rond bleu", L3: "Bouton triangle vert", L4: "Bouton carré jaune" },
	es: { L1: "Botón estrella roja", L2: "Botón círculo azul", L3: "Botón triángulo verde", L4: "Botón cuadrado amarillo" },
	pt: { L1: "Botão estrela vermelha", L2: "Botão círculo azul", L3: "Botão triângulo verde", L4: "Botão quadrado amarelo" },
	ja: { L1: "赤い星ボタン", L2: "青い丸ボタン", L3: "緑の三角ボタン", L4: "黄色い四角ボタン" },
	ko: { L1: "빨간 별 버튼", L2: "파란 원 버튼", L3: "초록 삼각 버튼", L4: "노란 사각 버튼" },
	id: { L1: "Tombol bintang merah", L2: "Tombol lingkaran biru", L3: "Tombol segitiga hijau", L4: "Tombol kotak kuning" },
	vi: { L1: "Nút sao đỏ", L2: "Nút tròn xanh dương", L3: "Nút tam giác xanh lá", L4: "Nút vuông vàng" },
	tr: { L1: "Kırmızı yıldız düğmesi", L2: "Mavi daire düğmesi", L3: "Yeşil üçgen düğmesi", L4: "Sarı kare düğmesi" },
	ru: { L1: "Красная кнопка-звезда", L2: "Синяя круглая кнопка", L3: "Зелёная кнопка-треугольник", L4: "Жёлтая квадратная кнопка" },
	pl: { L1: "Czerwony przycisk gwiazda", L2: "Niebieski przycisk koło", L3: "Zielony przycisk trójkąt", L4: "Żółty przycisk kwadrat" },
	fi: { L1: "Punainen tähtinappi", L2: "Sininen ympyränappi", L3: "Vihreä kolmionappi", L4: "Keltainen neliönappi" },
	hi: { L1: "लाल तारा बटन", L2: "नीला गोल बटन", L3: "हरा त्रिकोण बटन", L4: "पीला चौकोर बटन" },
	ar: { L1: "زر النجمة الأحمر", L2: "زر الدائرة الأزرق", L3: "زر المثلث الأخضر", L4: "زر المربع الأصفر" },
};

const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: "Champion Belt", H2: "Trophy", H3: "Red Gloves", H4: "Fight Poster", H5: "Energy Drink", HERO: "Super Move", S: "Ring Bell — Scatter" },
	zh: { H1: "冠軍金腰帶", H2: "獎盃", H3: "紅拳套", H4: "對戰海報", H5: "能量飲料", HERO: "必殺技", S: "擂台鈴 — Scatter" },
	de: { H1: "Meistergürtel", H2: "Pokal", H3: "Rote Handschuhe", H4: "Kampfplakat", H5: "Energydrink", HERO: "Spezialangriff", S: "Ringglocke — Scatter" },
	fr: { H1: "Ceinture de champion", H2: "Trophée", H3: "Gants rouges", H4: "Affiche de combat", H5: "Boisson énergisante", HERO: "Coup spécial", S: "Cloche du ring — Scatter" },
	es: { H1: "Cinturón de campeón", H2: "Trofeo", H3: "Guantes rojos", H4: "Cartel del combate", H5: "Bebida energética", HERO: "Golpe especial", S: "Campana del ring — Scatter" },
	pt: { H1: "Cinturão de campeão", H2: "Troféu", H3: "Luvas vermelhas", H4: "Cartaz da luta", H5: "Bebida energética", HERO: "Golpe especial", S: "Sino do ringue — Scatter" },
	ja: { H1: "チャンピオンベルト", H2: "トロフィー", H3: "赤いグローブ", H4: "対戦ポスター", H5: "エナジードリンク", HERO: "必殺技", S: "リングのゴング — Scatter" },
	ko: { H1: "챔피언 벨트", H2: "트로피", H3: "빨간 글러브", H4: "대전 포스터", H5: "에너지 드링크", HERO: "필살기", S: "링 벨 — Scatter" },
	id: { H1: "Sabuk juara", H2: "Trofi", H3: "Sarung tinju merah", H4: "Poster pertarungan", H5: "Minuman energi", HERO: "Jurus pamungkas", S: "Lonceng ring — Scatter" },
	vi: { H1: "Đai vô địch", H2: "Cúp", H3: "Găng đỏ", H4: "Áp phích trận đấu", H5: "Nước tăng lực", HERO: "Tuyệt chiêu", S: "Chuông võ đài — Scatter" },
	tr: { H1: "Şampiyonluk kemeri", H2: "Kupa", H3: "Kırmızı eldivenler", H4: "Maç afişi", H5: "Enerji içeceği", HERO: "Özel hamle", S: "Ring zili — Scatter" },
	ru: { H1: "Чемпионский пояс", H2: "Кубок", H3: "Красные перчатки", H4: "Афиша боя", H5: "Энергетик", HERO: "Суперприём", S: "Гонг ринга — Scatter" },
	pl: { H1: "Pas mistrzowski", H2: "Puchar", H3: "Czerwone rękawice", H4: "Plakat walki", H5: "Napój energetyczny", HERO: "Cios specjalny", S: "Gong ringu — Scatter" },
	fi: { H1: "Mestaruusvyö", H2: "Pokaali", H3: "Punaiset hanskat", H4: "Ottelujuliste", H5: "Energiajuoma", HERO: "Erikoisliike", S: "Kehän kello — Scatter" },
	hi: { H1: "चैंपियन बेल्ट", H2: "ट्रॉफ़ी", H3: "लाल दस्ताने", H4: "मुकाबले का पोस्टर", H5: "एनर्जी ड्रिंक", HERO: "सुपर मूव", S: "रिंग की घंटी — Scatter" },
	ar: { H1: "حزام البطل", H2: "الكأس", H3: "القفازات الحمراء", H4: "ملصق النزال", H5: "مشروب الطاقة", HERO: "الحركة الخارقة", S: "جرس الحلبة — Scatter" },
};

/**
 * Per language (KO Arcade 2026-12-18, SPEC §4; {car} SUPER MOVE, {fg} SURVIVAL, {sfg} SUPER SURVIVAL):
 *  0 WILD                1 SUPER MOVE            2 the fighter pick (looks only)   3 title of the pick section
 *  4 Scatter             5 the fight: opponents, damage, overflow
 *  6 knockouts: spins and the multiplier ladder, when it applies      7 challengers after the boss
 *  8 no Scatter in free spins, no limit on added spins              9 {sfg}
 * 10 super_move card     11 pay-table foot        12 {fg} card line    13 {sfg} card line
 * 14 {ufg}  15 {ufg} card line  16 the multiplier of the one-spin super modes (12-21)  17 the same, short, on their cards
 * Figures come from featureTextVars / fightRules.ts (mirrors math-sdk/games/KOArcade像素擂台/game_config.py).
 * The pick is front end only (heroPick.svelte.ts), never in a book: results, odds and RTP are the same for all three.
 * English avoids the social restricted words (design/check_social_words.mjs rule 6).
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		"WILD replaces every symbol except Scatter. WILD does not land from the reels: only a {car} lays it down. Five WILD on a line award {w5}×.",
		"On any spin your fighter can throw a {car}: 1 to {superMax} punches, each turning a whole reel or a whole row into WILD before wins are counted. A {car} never comes on the same spin as Scatter. The base game has no multiplier, and nothing carries over to the next spin.",
		"Before the first spin, choose {fA}, {fB} or {fC}. Your choice changes only which fighter stands beside the board and how it moves. It does not change any result, the odds or the RTP. Use the button on the bottom bar between spins.",
		"Choose your fighter",
		"{sc} or more Scatters award {fg} with {fs} free spins. Scatter has no award of its own.",
		"Your fighter takes on {opps} opponents in turn, with {hpList} health. Every winning line lands a punch: 1 damage, or 2 when the line holds a WILD. Damage left over after a knockout carries on to the next opponent, so one spin can knock out several.",
		"Each knockout adds {koSpins} free spins and moves the multiplier up one step: {ladder}. Once at ×{ladderMax} it stays there. A new multiplier applies from the next spin on; the spin that scores the knockout keeps the old one. The multiplier multiplies the total win of each free spin.",
		"After the last opponent, challengers with {chHp} health keep coming for as long as free spins remain. Each knockout still adds {koSpins} spins and a step.",
		"No Scatter lands in free spins. Knockouts are the only way to add free spins, and there is no limit on how many they add.",
		"Plays like {fg}, against the same opponents, but the multiplier starts at ×{sfgMult}.",
		"One spin with a guaranteed {car} of {buyHits} punches.",
		"Only the highest result on each line counts. Maximum total award: {max}×.",
		"{fs} free spins against {opps} opponents. Each knockout adds {koSpins} spins and raises the multiplier.",
		"{fs} free spins against the same opponents, with the multiplier from ×{sfgMult}.",
		"Plays like {fg}, against the same opponents, but the multiplier starts at ×{ufgMult}.",
		"{fs} free spins against the same opponents, with the multiplier from ×{ufgMult}.",
		"A {car} played from the {car} entry, {ready} or {double} can also carry a multiplier: {powers}. It multiplies the total win of that spin, and a spin with a multiplier always wins. A {car} in the base game or in free spins carries none.",
		"It can carry a multiplier of up to ×{powerMax}.",
	],
	zh: [
		"WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由 {car} 鋪出。一條線 5 個 WILD 獎勵 {w5} 倍。",
		"每一轉你的格鬥家都可能使出 {car}：打出 1 到 {superMax} 拳，每一拳在結算前把一整輪或一整列變成 WILD。{car} 不會與 Scatter 出現在同一轉。主遊戲沒有倍數，也不會把任何進度帶到下一轉。",
		"第一次轉動前，從 {fA}、{fB}、{fC} 中選一位。選擇只改變站在盤面旁的格鬥家與他的動作，不改變任何結果、機率或 RTP。兩次轉動之間可點下方操作列的按鈕更換。",
		"選擇你的格鬥家",
		"{sc} 個或以上 Scatter 進入 {fg}，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。",
		"你的格鬥家依序挑戰 {opps} 位對手，血量分別是 {hpList}。每條中獎線打出一拳：扣 1 點血，線上有 WILD 則扣 2 點。打倒對手後剩下的傷害會打在下一位身上，所以一轉可能連續打倒好幾位。",
		"每打倒一位對手加 {koSpins} 局免費遊戲，倍數升一階：{ladder}。倍數到 ×{ladderMax} 後維持不變。新倍數從下一轉開始生效，打倒對手的那一轉仍用原本的倍數。倍數乘在每一局免費遊戲的總獎金上。",
		"打倒最後一位對手後，血量 {chHp} 的挑戰者會一位接一位出場，直到免費遊戲用完。每打倒一位一樣加 {koSpins} 局並升一階。",
		"免費遊戲中不會出現 Scatter。打倒對手是增加局數的唯一方式，加局沒有上限。",
		"玩法同 {fg}，對手相同，但倍數從 ×{sfgMult} 開始。",
		"一轉，保證使出 {buyHits} 拳的 {car}。",
		"每條線只取最高獎金，整局累計最高 {max} 倍。",
		"{fs} 局免費遊戲，挑戰 {opps} 位對手。每打倒一位加 {koSpins} 局、倍數升級。",
		"{fs} 局免費遊戲，對手相同，倍數從 ×{sfgMult} 開始。",
		"玩法同 {fg}，對手相同，但倍數從 ×{ufgMult} 開始。",
		"{fs} 局免費遊戲，對手相同，倍數從 ×{ufgMult} 開始。",
		"從 {car} 直接進入、{ready} 或 {double} 打出的 {car}，還可能帶有倍數：{powers}。倍數乘在該轉的總獎金上，帶倍數的那一轉一定中獎。主遊戲與免費遊戲中的 {car} 沒有這個倍數。",
		"可能帶有最高 ×{powerMax} 的倍數。",
	],
	de: [
		"WILD ersetzt alle Symbole außer Scatter. WILD landet nicht von den Walzen: nur ein {car} legt es. Fünf WILD auf einer Linie bringen {w5}×.",
		"In jeder Drehung kann dein Kämpfer einen {car} auslösen: 1 bis {superMax} Schläge, und jeder verwandelt vor der Auswertung eine ganze Walze oder eine ganze Reihe in WILD. Ein {car} kommt nie in derselben Drehung wie Scatter. Das Basisspiel hat keinen Multiplikator, und nichts wird in die nächste Drehung übernommen.",
		"Wähle vor der ersten Drehung {fA}, {fB} oder {fC}. Die Wahl ändert nur, welcher Kämpfer neben dem Spielfeld steht und wie er sich bewegt. Sie ändert keine Ergebnisse, Chancen oder den RTP. Zwischen den Drehungen über die Schaltfläche in der unteren Leiste wechseln.",
		"Wähle deinen Kämpfer",
		"{sc} oder mehr Scatter bringen {fg} mit {fs} Freispielen. Scatter hat keinen eigenen Gewinn.",
		"Dein Kämpfer tritt nacheinander gegen {opps} Gegner mit {hpList} Lebenspunkten an. Jede Gewinnlinie ist ein Schlag: 1 Schaden, oder 2, wenn die Linie ein WILD enthält. Schaden, der nach einem K.o. übrig bleibt, trifft den nächsten Gegner, so kann eine Drehung mehrere ausschalten.",
		"Jedes K.o. bringt {koSpins} Freispiele und hebt den Multiplikator um eine Stufe: {ladder}. Bei ×{ladderMax} bleibt er stehen. Ein neuer Multiplikator gilt ab der nächsten Drehung; die Drehung mit dem K.o. behält den alten. Der Multiplikator gilt für den Gesamtgewinn jedes Freispiels.",
		"Nach dem letzten Gegner kommen Herausforderer mit {chHp} Lebenspunkten, solange Freispiele übrig sind. Jedes K.o. bringt weiter {koSpins} Drehungen und eine Stufe.",
		"In Freispielen landet kein Scatter. Nur K.o.s bringen zusätzliche Freispiele, ohne Obergrenze.",
		"Wie {fg}, gegen dieselben Gegner, aber der Multiplikator beginnt bei ×{sfgMult}.",
		"Eine Drehung mit garantiertem {car} aus {buyHits} Schlägen.",
		"Pro Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.",
		"{fs} Freispiele gegen {opps} Gegner. Jedes K.o.: +{koSpins} Drehungen und ein höherer Multiplikator.",
		"{fs} Freispiele gegen dieselben Gegner, Multiplikator ab ×{sfgMult}.",
		"Wie {fg}, gegen dieselben Gegner, aber der Multiplikator beginnt bei ×{ufgMult}.",
		"{fs} Freispiele gegen dieselben Gegner, Multiplikator ab ×{ufgMult}.",
		"Ein {car} über den direkten {car}-Einstieg, {ready} oder {double} kann zusätzlich einen Multiplikator tragen: {powers}. Er gilt für den Gesamtgewinn dieser Drehung, und eine Drehung mit Multiplikator gewinnt immer. Im Basisspiel und in Freispielen trägt der {car} keinen.",
		"Er kann einen Multiplikator bis ×{powerMax} tragen.",
	],
	fr: [
		"Le WILD remplace tous les symboles sauf le Scatter. Le WILD ne tombe pas des rouleaux : seul un {car} le pose. Cinq WILD sur une ligne rapportent {w5}×.",
		"À chaque tour, votre combattant peut lancer un {car} : de 1 à {superMax} coups, chacun transformant un rouleau entier ou une rangée entière en WILD avant le calcul des gains. Un {car} n’arrive jamais au même tour qu’un Scatter. Le jeu de base n’a pas de multiplicateur et rien n’est reporté au tour suivant.",
		"Avant le premier tour, choisissez {fA}, {fB} ou {fC}. Ce choix ne change que le combattant à côté de la grille et ses mouvements. Il ne change ni les résultats, ni les chances, ni le RTP. Changez-le entre deux tours avec le bouton de la barre du bas.",
		"Choisissez votre combattant",
		"{sc} Scatter ou plus offrent {fg} avec {fs} tours gratuits. Le Scatter n’a pas de gain propre.",
		"Votre combattant affronte {opps} adversaires l’un après l’autre, avec {hpList} points de vie. Chaque ligne gagnante porte un coup : 1 dégât, ou 2 si la ligne contient un WILD. Les dégâts restants après un K.O. touchent l’adversaire suivant : un seul tour peut en mettre plusieurs K.O.",
		"Chaque K.O. ajoute {koSpins} tours gratuits et monte le multiplicateur d’un cran : {ladder}. Arrivé à ×{ladderMax}, il y reste. Le nouveau multiplicateur s’applique dès le tour suivant ; le tour du K.O. garde l’ancien. Le multiplicateur s’applique au gain total de chaque tour gratuit.",
		"Après le dernier adversaire, des challengers avec {chHp} points de vie arrivent tant qu’il reste des tours gratuits. Chaque K.O. ajoute toujours {koSpins} tours et un cran.",
		"Aucun Scatter ne tombe pendant les tours gratuits. Seuls les K.O. ajoutent des tours, sans limite.",
		"Comme {fg}, contre les mêmes adversaires, mais le multiplicateur commence à ×{sfgMult}.",
		"Un tour avec un {car} garanti de {buyHits} coups.",
		"Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×.",
		"{fs} tours gratuits contre {opps} adversaires. Chaque K.O. : +{koSpins} tours et un multiplicateur plus élevé.",
		"{fs} tours gratuits contre les mêmes adversaires, multiplicateur dès ×{sfgMult}.",
		"Comme {fg}, contre les mêmes adversaires, mais le multiplicateur commence à ×{ufgMult}.",
		"{fs} tours gratuits contre les mêmes adversaires, multiplicateur dès ×{ufgMult}.",
		"Un {car} lancé par l’accès direct {car}, {ready} ou {double} peut aussi porter un multiplicateur : {powers}. Il s’applique au gain total de ce tour, et un tour avec multiplicateur est toujours gagnant. Dans le jeu de base et les tours gratuits, le {car} n’en porte pas.",
		"Il peut porter un multiplicateur jusqu’à ×{powerMax}.",
	],
	es: [
		"El WILD sustituye a todos los símbolos excepto al Scatter. El WILD no cae de los rodillos: solo un {car} lo coloca. Cinco WILD en una línea otorgan {w5}×.",
		"En cada giro tu luchador puede lanzar un {car}: de 1 a {superMax} golpes, y cada uno convierte un rodillo entero o una fila entera en WILD antes de contar los premios. Un {car} nunca sale en el mismo giro que un Scatter. El juego base no tiene multiplicador y nada pasa al giro siguiente.",
		"Antes del primer giro, elige a {fA}, {fB} o {fC}. Tu elección solo cambia qué luchador está junto al tablero y cómo se mueve. No cambia ningún resultado, las probabilidades ni el RTP. Cámbialo entre giros con el botón de la barra inferior.",
		"Elige a tu luchador",
		"{sc} o más Scatter otorgan {fg} con {fs} giros gratis. El Scatter no tiene premio propio.",
		"Tu luchador se enfrenta a {opps} rivales por turnos, con {hpList} de vida. Cada línea ganadora es un golpe: 1 de daño, o 2 si la línea tiene un WILD. El daño que sobra tras un K.O. pasa al siguiente rival, así que un giro puede noquear a varios.",
		"Cada K.O. añade {koSpins} giros gratis y sube el multiplicador un escalón: {ladder}. Al llegar a ×{ladderMax} se queda ahí. El nuevo multiplicador se aplica desde el giro siguiente; el giro del K.O. mantiene el anterior. El multiplicador se aplica al premio total de cada giro gratis.",
		"Tras el último rival, llegan aspirantes con {chHp} de vida mientras queden giros gratis. Cada K.O. sigue añadiendo {koSpins} giros y un escalón.",
		"En los giros gratis no cae ningún Scatter. Solo los K.O. añaden giros, sin límite.",
		"Como {fg}, contra los mismos rivales, pero el multiplicador empieza en ×{sfgMult}.",
		"Un giro con un {car} garantizado de {buyHits} golpes.",
		"Solo cuenta el resultado más alto de cada línea. Premio total máximo: {max}×.",
		"{fs} giros gratis contra {opps} rivales. Cada K.O.: +{koSpins} giros y un multiplicador mayor.",
		"{fs} giros gratis contra los mismos rivales, multiplicador desde ×{sfgMult}.",
		"Como {fg}, contra los mismos rivales, pero el multiplicador empieza en ×{ufgMult}.",
		"{fs} giros gratis contra los mismos rivales, multiplicador desde ×{ufgMult}.",
		"Un {car} lanzado desde la entrada directa {car}, {ready} o {double} también puede llevar un multiplicador: {powers}. Se aplica al premio total de ese giro, y un giro con multiplicador siempre tiene premio. En el juego base y en los giros gratis, el {car} no lleva ninguno.",
		"Puede llevar un multiplicador de hasta ×{powerMax}.",
	],
	pt: [
		"O WILD substitui todos os símbolos exceto o Scatter. O WILD não cai dos rolos: só um {car} o coloca. Cinco WILD numa linha dão {w5}×.",
		"Em cada giro o seu lutador pode lançar um {car}: de 1 a {superMax} golpes, e cada um transforma um rolo inteiro ou uma linha inteira em WILD antes de contar os prêmios. Um {car} nunca vem no mesmo giro que um Scatter. O jogo base não tem multiplicador e nada passa para o giro seguinte.",
		"Antes do primeiro giro, escolha {fA}, {fB} ou {fC}. A escolha muda apenas o lutador ao lado do tabuleiro e como ele se move. Não muda nenhum resultado, as probabilidades nem o RTP. Troque entre giros pelo botão da barra inferior.",
		"Escolha o seu lutador",
		"{sc} ou mais Scatters dão {fg} com {fs} giros grátis. O Scatter não tem prêmio próprio.",
		"O seu lutador enfrenta {opps} adversários, um de cada vez, com {hpList} de vida. Cada linha vencedora é um golpe: 1 de dano, ou 2 se a linha tiver um WILD. O dano que sobra depois de um K.O. atinge o adversário seguinte, então um giro pode nocautear vários.",
		"Cada K.O. adiciona {koSpins} giros grátis e sobe o multiplicador um degrau: {ladder}. Ao chegar a ×{ladderMax}, fica aí. O novo multiplicador vale a partir do giro seguinte; o giro do K.O. mantém o anterior. O multiplicador se aplica ao prêmio total de cada giro grátis.",
		"Depois do último adversário, desafiantes com {chHp} de vida continuam chegando enquanto houver giros grátis. Cada K.O. ainda adiciona {koSpins} giros e um degrau.",
		"Nenhum Scatter cai nos giros grátis. Só os K.O. adicionam giros, sem limite.",
		"Como {fg}, contra os mesmos adversários, mas o multiplicador começa em ×{sfgMult}.",
		"Um giro com um {car} garantido de {buyHits} golpes.",
		"Só conta o resultado mais alto de cada linha. Prêmio total máximo: {max}×.",
		"{fs} giros grátis contra {opps} adversários. Cada K.O.: +{koSpins} giros e um multiplicador maior.",
		"{fs} giros grátis contra os mesmos adversários, multiplicador a partir de ×{sfgMult}.",
		"Como {fg}, contra os mesmos adversários, mas o multiplicador começa em ×{ufgMult}.",
		"{fs} giros grátis contra os mesmos adversários, multiplicador a partir de ×{ufgMult}.",
		"Um {car} lançado pela entrada direta {car}, {ready} ou {double} também pode trazer um multiplicador: {powers}. Ele se aplica ao prêmio total desse giro, e um giro com multiplicador sempre premia. No jogo base e nos giros grátis, o {car} não traz nenhum.",
		"Pode trazer um multiplicador de até ×{powerMax}.",
	],
	ja: [
		"WILD は Scatter 以外のすべてのシンボルの代わりになります。WILD はリールから出ず、{car} だけが置きます。1 ラインに WILD 5 つで {w5} 倍。",
		"どのスピンでもファイターが {car} を放つことがあります。1〜{superMax} 発のパンチで、1 発ごとにリール 1 列または横 1 行をまるごと WILD に変えてから配当を計算します。{car} は Scatter と同じスピンには出ません。ベースゲームには倍率がなく、次のスピンに何も持ち越しません。",
		"最初のスピンの前に {fA}、{fB}、{fC} から 1 人選びます。変わるのは盤面の横に立つファイターと動きだけで、結果・確率・RTP は変わりません。スピンの合間に下のバーのボタンで変更できます。",
		"ファイターを選ぶ",
		"Scatter {sc} 個以上で {fg}、フリースピン {fs} 回。Scatter 自体に配当はありません。",
		"ファイターは {opps} 人の対戦相手と順番に戦います。体力は {hpList}。当たりライン 1 本がパンチ 1 発で 1 ダメージ、WILD を含むラインは 2 ダメージ。KO 後に余ったダメージは次の相手に入るので、1 スピンで何人も倒せます。",
		"KO するたびにフリースピン +{koSpins} 回、倍率が 1 段上がります：{ladder}。×{ladderMax} に達するとそのままです。新しい倍率は次のスピンから適用され、KO したスピンは元の倍率のままです。倍率は各フリースピンの合計配当にかかります。",
		"最後の相手を倒すと、体力 {chHp} の挑戦者がフリースピンが残る限り次々に現れます。KO するたびに +{koSpins} 回と倍率 1 段は変わりません。",
		"フリースピン中は Scatter が出ません。回数を増やせるのは KO だけで、上限はありません。",
		"{fg} と同じ相手と戦いますが、倍率は ×{sfgMult} から始まります。",
		"{buyHits} 発のパンチの {car} が確定する 1 スピン。",
		"各ラインは最も高い結果のみ。最大合計配当：{max} 倍。",
		"フリースピン {fs} 回、{opps} 人の相手と対戦。KO ごとに +{koSpins} 回、倍率アップ。",
		"フリースピン {fs} 回、同じ相手、倍率 ×{sfgMult} から。",
		"{fg} と同じ相手と戦いますが、倍率は ×{ufgMult} から始まります。",
		"フリースピン {fs} 回、同じ相手、倍率 ×{ufgMult} から。",
		"直接入場の {car}、{ready}、{double} で出る {car} には倍率が付くことがあります：{powers}。倍率はそのスピンの合計配当にかかり、倍率付きのスピンは必ず当たります。ベースゲームとフリースピンの {car} には付きません。",
		"最大 ×{powerMax} の倍率が付くことがあります。",
	],
	ko: [
		"WILD는 Scatter를 제외한 모든 심볼을 대신합니다. WILD는 릴에서 나오지 않고 {car}만 깔 수 있습니다. 한 라인에 WILD 5개면 {w5}배.",
		"모든 스핀에서 파이터가 {car}을(를) 쓸 수 있습니다. 1~{superMax}번의 펀치가 각각 릴 한 줄 전체나 가로 한 줄 전체를 WILD로 바꾼 뒤 당첨을 계산합니다. {car}은(는) Scatter와 같은 스핀에 나오지 않습니다. 베이스 게임에는 배수가 없고 다음 스핀으로 넘어가는 것도 없습니다.",
		"첫 스핀 전에 {fA}, {fB}, {fC} 중 한 명을 고르세요. 바뀌는 것은 보드 옆에 선 파이터와 동작뿐이며 결과, 확률, RTP는 바뀌지 않습니다. 스핀 사이에 하단 바의 버튼으로 바꿀 수 있습니다.",
		"파이터 선택",
		"Scatter {sc}개 이상이면 {fg}, 프리 스핀 {fs}회. Scatter 자체에는 상금이 없습니다.",
		"파이터는 {opps}명의 상대와 차례로 싸웁니다. 체력은 {hpList}입니다. 당첨 라인 하나가 펀치 한 방으로 1 데미지, WILD가 있는 라인은 2 데미지입니다. KO 후 남은 데미지는 다음 상대에게 들어가므로 한 스핀에 여러 명을 쓰러뜨릴 수 있습니다.",
		"KO할 때마다 프리 스핀 {koSpins}회가 추가되고 배수가 한 단계 오릅니다: {ladder}. ×{ladderMax}에 도달하면 그대로 유지됩니다. 새 배수는 다음 스핀부터 적용되며 KO한 스핀은 이전 배수를 씁니다. 배수는 각 프리 스핀의 총 당첨금에 곱해집니다.",
		"마지막 상대를 쓰러뜨리면 체력 {chHp}의 도전자가 프리 스핀이 남아 있는 동안 계속 나옵니다. KO마다 여전히 {koSpins}회와 한 단계가 추가됩니다.",
		"프리 스핀에서는 Scatter가 나오지 않습니다. 스핀을 늘리는 방법은 KO뿐이며 상한은 없습니다.",
		"{fg}와 같은 상대와 싸우지만 배수가 ×{sfgMult}부터 시작합니다.",
		"{buyHits}번 펀치의 {car}이(가) 보장되는 한 번의 스핀.",
		"각 라인은 가장 높은 결과만 인정됩니다. 최대 총 당첨금: {max}배.",
		"프리 스핀 {fs}회, 상대 {opps}명. KO마다 +{koSpins}회와 더 높은 배수.",
		"프리 스핀 {fs}회, 같은 상대, 배수 ×{sfgMult}부터.",
		"{fg}와 같은 상대와 싸우지만 배수가 ×{ufgMult}부터 시작합니다.",
		"프리 스핀 {fs}회, 같은 상대, 배수 ×{ufgMult}부터.",
		"{car} 직접 입장, {ready}, {double}에서 나오는 {car}에는 배수가 붙을 수 있습니다: {powers}. 배수는 그 스핀의 총 당첨금에 곱해지며, 배수가 붙은 스핀은 항상 당첨됩니다. 베이스 게임과 프리 스핀의 {car}에는 붙지 않습니다.",
		"최대 ×{powerMax} 배수가 붙을 수 있습니다.",
	],
	id: [
		"WILD menggantikan semua simbol kecuali Scatter. WILD tidak jatuh dari gulungan: hanya {car} yang memasangnya. Lima WILD dalam satu garis memberi {w5}×.",
		"Di setiap putaran petarungmu bisa melepaskan {car}: 1 sampai {superMax} pukulan, masing-masing mengubah satu gulungan penuh atau satu baris penuh menjadi WILD sebelum kemenangan dihitung. {car} tidak pernah muncul di putaran yang sama dengan Scatter. Permainan dasar tidak punya pengganda dan tidak ada yang dibawa ke putaran berikutnya.",
		"Sebelum putaran pertama, pilih {fA}, {fB}, atau {fC}. Pilihan hanya mengubah petarung yang berdiri di samping papan dan gerakannya. Tidak mengubah hasil, peluang, atau RTP. Ganti di antara putaran lewat tombol di bilah bawah.",
		"Pilih petarungmu",
		"{sc} Scatter atau lebih memberi {fg} dengan {fs} putaran gratis. Scatter tidak punya hadiah sendiri.",
		"Petarungmu melawan {opps} lawan secara bergiliran, dengan nyawa {hpList}. Setiap garis menang adalah satu pukulan: 1 kerusakan, atau 2 jika garis itu berisi WILD. Sisa kerusakan setelah KO mengenai lawan berikutnya, jadi satu putaran bisa menjatuhkan beberapa lawan.",
		"Setiap KO menambah {koSpins} putaran gratis dan menaikkan pengganda satu tingkat: {ladder}. Setelah mencapai ×{ladderMax}, pengganda tetap di sana. Pengganda baru berlaku mulai putaran berikutnya; putaran yang mencetak KO tetap memakai yang lama. Pengganda dikalikan pada total kemenangan setiap putaran gratis.",
		"Setelah lawan terakhir, penantang dengan nyawa {chHp} terus datang selama putaran gratis masih ada. Setiap KO tetap menambah {koSpins} putaran dan satu tingkat.",
		"Tidak ada Scatter di putaran gratis. Hanya KO yang menambah putaran, tanpa batas.",
		"Seperti {fg}, melawan lawan yang sama, tetapi pengganda dimulai dari ×{sfgMult}.",
		"Satu putaran dengan {car} terjamin berisi {buyHits} pukulan.",
		"Hanya hasil tertinggi di tiap garis yang dihitung. Total hadiah maksimum: {max}×.",
		"{fs} putaran gratis melawan {opps} lawan. Setiap KO: +{koSpins} putaran dan pengganda lebih tinggi.",
		"{fs} putaran gratis melawan lawan yang sama, pengganda mulai ×{sfgMult}.",
		"Seperti {fg}, melawan lawan yang sama, tetapi pengganda dimulai dari ×{ufgMult}.",
		"{fs} putaran gratis melawan lawan yang sama, pengganda mulai ×{ufgMult}.",
		"{car} dari akses langsung {car}, {ready}, atau {double} juga bisa membawa pengganda: {powers}. Pengganda dikalikan pada total kemenangan putaran itu, dan putaran dengan pengganda selalu menang. {car} di permainan dasar dan putaran gratis tidak membawa pengganda.",
		"Bisa membawa pengganda hingga ×{powerMax}.",
	],
	vi: [
		"WILD thay thế mọi biểu tượng trừ Scatter. WILD không rơi từ cuộn: chỉ {car} mới đặt nó. Năm WILD trên một đường thưởng {w5}×.",
		"Ở mỗi lượt quay, võ sĩ của bạn có thể tung {car}: từ 1 đến {superMax} cú đấm, mỗi cú biến cả một cuộn hoặc cả một hàng thành WILD trước khi tính thưởng. {car} không bao giờ xuất hiện cùng lượt với Scatter. Trò chơi cơ bản không có hệ số nhân và không có gì được chuyển sang lượt sau.",
		"Trước lượt quay đầu tiên, hãy chọn {fA}, {fB} hoặc {fC}. Lựa chọn chỉ đổi võ sĩ đứng cạnh bàn quay và cách di chuyển, không đổi kết quả, tỷ lệ hay RTP. Đổi giữa các lượt bằng nút trên thanh dưới cùng.",
		"Chọn võ sĩ của bạn",
		"Từ {sc} Scatter trở lên thưởng {fg} với {fs} lượt quay miễn phí. Scatter không có thưởng riêng.",
		"Võ sĩ của bạn lần lượt đấu với {opps} đối thủ, có máu {hpList}. Mỗi đường thắng là một cú đấm: 1 sát thương, hoặc 2 nếu đường có WILD. Sát thương còn dư sau một lần KO sẽ đánh vào đối thủ tiếp theo, nên một lượt có thể hạ nhiều người.",
		"Mỗi lần KO thêm {koSpins} lượt miễn phí và tăng hệ số nhân một bậc: {ladder}. Đến ×{ladderMax} thì giữ nguyên. Hệ số mới áp dụng từ lượt sau; lượt ghi KO vẫn dùng hệ số cũ. Hệ số nhân áp dụng cho tổng thưởng của mỗi lượt miễn phí.",
		"Sau đối thủ cuối cùng, các kẻ thách đấu có máu {chHp} tiếp tục xuất hiện khi còn lượt miễn phí. Mỗi lần KO vẫn thêm {koSpins} lượt và một bậc.",
		"Không có Scatter trong lượt miễn phí. Chỉ KO mới thêm lượt, không giới hạn.",
		"Giống {fg}, cùng các đối thủ, nhưng hệ số nhân bắt đầu từ ×{sfgMult}.",
		"Một lượt quay chắc chắn có {car} gồm {buyHits} cú đấm.",
		"Mỗi đường chỉ tính kết quả cao nhất. Tổng thưởng tối đa: {max}×.",
		"{fs} lượt miễn phí đấu với {opps} đối thủ. Mỗi KO: +{koSpins} lượt và hệ số nhân cao hơn.",
		"{fs} lượt miễn phí, cùng đối thủ, hệ số nhân từ ×{sfgMult}.",
		"Giống {fg}, cùng các đối thủ, nhưng hệ số nhân bắt đầu từ ×{ufgMult}.",
		"{fs} lượt miễn phí, cùng đối thủ, hệ số nhân từ ×{ufgMult}.",
		"{car} từ lối vào trực tiếp {car}, {ready} hoặc {double} còn có thể mang hệ số nhân: {powers}. Hệ số áp dụng cho tổng thưởng của lượt đó, và lượt có hệ số nhân luôn thắng. {car} trong trò chơi cơ bản và lượt quay miễn phí không có hệ số này.",
		"Có thể mang hệ số nhân tới ×{powerMax}.",
	],
	tr: [
		"WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan düşmez: onu yalnızca {car} yerleştirir. Bir hatta beş WILD {w5}× kazandırır.",
		"Her dönüşte dövüşçün bir {car} yapabilir: 1 ile {superMax} arası yumruk; her biri kazançlar sayılmadan önce bütün bir makarayı ya da bütün bir sırayı WILD yapar. {car} asla Scatter ile aynı dönüşte gelmez. Ana oyunda çarpan yoktur ve hiçbir şey sonraki dönüşe aktarılmaz.",
		"İlk dönüşten önce {fA}, {fB} veya {fC} seç. Seçimin yalnızca tahtanın yanında duran dövüşçüyü ve hareketlerini değiştirir; sonuçları, olasılıkları ya da RTP’yi değiştirmez. Dönüşler arasında alt çubuktaki düğmeyle değiştir.",
		"Dövüşçünü seç",
		"{sc} veya daha fazla Scatter, {fs} bedava dönüşle {fg} kazandırır. Scatter’ın kendi ödülü yoktur.",
		"Dövüşçün sırayla {opps} rakiple karşılaşır; canları {hpList}. Her kazanan hat bir yumruktur: 1 hasar, hatta WILD varsa 2. Nakavttan sonra kalan hasar sıradaki rakibe geçer, böylece bir dönüş birkaç rakibi devirebilir.",
		"Her nakavt {koSpins} bedava dönüş ekler ve çarpanı bir basamak yükseltir: {ladder}. ×{ladderMax} değerine ulaşınca orada kalır. Yeni çarpan sonraki dönüşten itibaren geçerlidir; nakavtı getiren dönüş eskisini kullanır. Çarpan her bedava dönüşün toplam kazancına uygulanır.",
		"Son rakipten sonra, bedava dönüş kaldıkça {chHp} canlı meydan okuyanlar gelmeye devam eder. Her nakavt yine {koSpins} dönüş ve bir basamak ekler.",
		"Bedava dönüşlerde Scatter düşmez. Dönüş eklemenin tek yolu nakavttır ve sınırı yoktur.",
		"{fg} gibi, aynı rakiplere karşı, ama çarpan ×{sfgMult} ile başlar.",
		"{buyHits} yumrukluk {car} garantili tek bir dönüş.",
		"Her hatta yalnızca en yüksek sonuç sayılır. Azami toplam ödül: {max}×.",
		"{opps} rakibe karşı {fs} bedava dönüş. Her nakavt: +{koSpins} dönüş ve daha yüksek çarpan.",
		"Aynı rakiplere karşı {fs} bedava dönüş, çarpan ×{sfgMult} ile başlar.",
		"{fg} gibi, aynı rakiplere karşı, ama çarpan ×{ufgMult} ile başlar.",
		"Aynı rakiplere karşı {fs} bedava dönüş, çarpan ×{ufgMult} ile başlar.",
		"Doğrudan {car} girişi, {ready} veya {double} ile gelen {car} ayrıca bir çarpan taşıyabilir: {powers}. Çarpan o dönüşün toplam kazancına uygulanır ve çarpanlı dönüş her zaman kazandırır. Ana oyundaki ve bedava dönüşlerdeki {car} çarpan taşımaz.",
		"×{powerMax} değerine kadar çarpan taşıyabilir.",
	],
	ru: [
		"WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его выкладывает только {car}. Пять WILD на линии дают {w5}×.",
		"В любом вращении ваш боец может провести {car}: от 1 до {superMax} ударов, и каждый превращает целый барабан или целый ряд в WILD до подсчёта выигрышей. {car} никогда не выпадает в одном вращении со Scatter. В основной игре нет множителя, и ничего не переносится на следующее вращение.",
		"Перед первым вращением выберите: {fA}, {fB} или {fC}. Выбор меняет только бойца рядом с полем и его движения. Он не меняет результаты, шансы и RTP. Сменить бойца можно между вращениями кнопкой на нижней панели.",
		"Выберите бойца",
		"{sc} или больше Scatter дают {fg} с {fs} бесплатными вращениями. У Scatter нет собственного выигрыша.",
		"Ваш боец по очереди сражается с {opps} соперниками, у которых {hpList} здоровья. Каждая выигрышная линия — удар: 1 урон или 2, если на линии есть WILD. Урон, оставшийся после нокаута, достаётся следующему сопернику, поэтому за одно вращение можно нокаутировать нескольких.",
		"Каждый нокаут добавляет {koSpins} бесплатных вращения и поднимает множитель на ступень: {ladder}. Достигнув ×{ladderMax}, он там и остаётся. Новый множитель действует со следующего вращения; вращение с нокаутом сохраняет прежний. Множитель применяется к общему выигрышу каждого бесплатного вращения.",
		"После последнего соперника выходят претенденты с {chHp} здоровья, пока остаются бесплатные вращения. Каждый нокаут по-прежнему даёт {koSpins} вращения и ступень.",
		"В бесплатных вращениях Scatter не выпадает. Добавить вращения можно только нокаутами, без ограничений.",
		"Как {fg}, против тех же соперников, но множитель начинается с ×{sfgMult}.",
		"Одно вращение с гарантированным {car} из {buyHits} ударов.",
		"На каждой линии засчитывается только высший результат. Максимальный общий выигрыш: {max}×.",
		"{fs} бесплатных вращений против {opps} соперников. Каждый нокаут: +{koSpins} вращения и выше множитель.",
		"{fs} бесплатных вращений против тех же соперников, множитель от ×{sfgMult}.",
		"Как {fg}, против тех же соперников, но множитель начинается с ×{ufgMult}.",
		"{fs} бесплатных вращений против тех же соперников, множитель от ×{ufgMult}.",
		"{car} при прямом входе {car}, {ready} или {double} может нести множитель: {powers}. Он применяется к общему выигрышу этого вращения, и вращение с множителем всегда выигрышное. В основной игре и бесплатных вращениях {car} множителя не несёт.",
		"Может нести множитель до ×{powerMax}.",
	],
	pl: [
		"WILD zastępuje wszystkie symbole oprócz Scatter. WILD nie spada z bębnów: kładzie go tylko {car}. Pięć WILD na linii daje {w5}×.",
		"W każdym spinie twój wojownik może wykonać {car}: od 1 do {superMax} ciosów, a każdy zamienia cały bęben lub cały rząd w WILD przed liczeniem wygranych. {car} nigdy nie pojawia się w tym samym spinie co Scatter. Gra podstawowa nie ma mnożnika i nic nie przechodzi do następnego spinu.",
		"Przed pierwszym spinem wybierz: {fA}, {fB} lub {fC}. Wybór zmienia tylko wojownika stojącego obok planszy i jego ruchy. Nie zmienia wyników, szans ani RTP. Zmień go między spinami przyciskiem na dolnym pasku.",
		"Wybierz wojownika",
		"{sc} lub więcej Scatterów daje {fg} z {fs} darmowymi spinami. Scatter nie ma własnej nagrody.",
		"Twój wojownik walczy po kolei z {opps} przeciwnikami o zdrowiu {hpList}. Każda wygrana linia to cios: 1 obrażenie, albo 2, gdy na linii jest WILD. Obrażenia, które zostaną po nokaucie, trafiają w następnego przeciwnika, więc jeden spin może znokautować kilku.",
		"Każdy nokaut dodaje {koSpins} darmowe spiny i podnosi mnożnik o stopień: {ladder}. Po dojściu do ×{ladderMax} zostaje na tym poziomie. Nowy mnożnik działa od następnego spinu; spin z nokautem zachowuje poprzedni. Mnożnik dotyczy łącznej wygranej każdego darmowego spinu.",
		"Po ostatnim przeciwniku nadchodzą pretendenci ze zdrowiem {chHp}, dopóki zostały darmowe spiny. Każdy nokaut nadal dodaje {koSpins} spiny i stopień.",
		"W darmowych spinach nie spada Scatter. Spiny dodają tylko nokauty, bez limitu.",
		"Jak {fg}, przeciw tym samym rywalom, ale mnożnik zaczyna od ×{sfgMult}.",
		"Jeden spin z gwarantowanym {car} z {buyHits} ciosów.",
		"Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna nagroda: {max}×.",
		"{fs} darmowych spinów przeciw {opps} przeciwnikom. Każdy nokaut: +{koSpins} spiny i wyższy mnożnik.",
		"{fs} darmowych spinów przeciw tym samym rywalom, mnożnik od ×{sfgMult}.",
		"Jak {fg}, przeciw tym samym rywalom, ale mnożnik zaczyna od ×{ufgMult}.",
		"{fs} darmowych spinów przeciw tym samym rywalom, mnożnik od ×{ufgMult}.",
		"{car} z bezpośredniego wejścia {car}, {ready} lub {double} może też nieść mnożnik: {powers}. Dotyczy on łącznej wygranej tego spinu, a spin z mnożnikiem zawsze wygrywa. W grze podstawowej i w darmowych spinach {car} go nie ma.",
		"Może nieść mnożnik do ×{powerMax}.",
	],
	fi: [
		"WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei putoa rullilta: sen asettaa vain {car}. Viisi WILDia linjalla antaa {w5}×.",
		"Millä tahansa pyöräytyksellä taistelijasi voi tehdä {car}-liikkeen: 1–{superMax} iskua, joista jokainen muuttaa kokonaisen rullan tai kokonaisen rivin WILDiksi ennen voittojen laskemista. {car} ei koskaan tule samalla pyöräytyksellä kuin Scatter. Peruspelissä ei ole kerrointa, eikä mitään siirry seuraavaan pyöräytykseen.",
		"Valitse ennen ensimmäistä pyöräytystä {fA}, {fB} tai {fC}. Valinta muuttaa vain laudan vieressä seisovaa taistelijaa ja sen liikkeitä. Se ei muuta tuloksia, todennäköisyyksiä eikä RTP:tä. Vaihda pyöräytysten välissä alapalkin painikkeesta.",
		"Valitse taistelijasi",
		"{sc} tai useampi Scatter antaa {fg}-tilan ja {fs} ilmaiskierrosta. Scatterilla ei ole omaa palkintoa.",
		"Taistelijasi kohtaa vuorotellen {opps} vastustajaa, joiden kestävyys on {hpList}. Jokainen voittolinja on isku: 1 vahinko, tai 2, jos linjalla on WILD. Tyrmäyksen jälkeen jäljelle jäävä vahinko osuu seuraavaan vastustajaan, joten yksi pyöräytys voi tyrmätä useita.",
		"Jokainen tyrmäys antaa {koSpins} ilmaiskierrosta ja nostaa kerrointa yhden askeleen: {ladder}. Kun kerroin on ×{ladderMax}, se pysyy siinä. Uusi kerroin pätee seuraavasta pyöräytyksestä alkaen; tyrmäyksen tuonut pyöräytys käyttää vanhaa. Kerroin koskee jokaisen ilmaiskierroksen kokonaisvoittoa.",
		"Viimeisen vastustajan jälkeen tulee haastajia, joiden kestävyys on {chHp}, niin kauan kuin ilmaiskierroksia on jäljellä. Jokainen tyrmäys antaa yhä {koSpins} kierrosta ja askeleen.",
		"Ilmaiskierroksilla ei putoa Scatteria. Kierroksia saa lisää vain tyrmäyksillä, ilman ylärajaa.",
		"Kuten {fg}, samoja vastustajia vastaan, mutta kerroin alkaa ×{sfgMult}.",
		"Yksi pyöräytys, jossa on taattu {buyHits} iskun {car}.",
		"Kultakin linjalta lasketaan vain korkein tulos. Suurin kokonaispalkinto: {max}×.",
		"{fs} ilmaiskierrosta {opps} vastustajaa vastaan. Jokainen tyrmäys: +{koSpins} kierrosta ja suurempi kerroin.",
		"{fs} ilmaiskierrosta samoja vastustajia vastaan, kerroin alkaen ×{sfgMult}.",
		"Kuten {fg}, samoja vastustajia vastaan, mutta kerroin alkaa ×{ufgMult}.",
		"{fs} ilmaiskierrosta samoja vastustajia vastaan, kerroin alkaen ×{ufgMult}.",
		"Kun {car} tulee suoran {car}-sisäänpääsyn, {ready}- tai {double}-tilan kautta, sillä voi olla myös kerroin: {powers}. Se koskee kyseisen pyöräytyksen kokonaisvoittoa, ja kertoimellinen pyöräytys voittaa aina. Peruspelissä ja ilmaiskierroksilla {car} ei tuo kerrointa.",
		"Siinä voi olla jopa ×{powerMax} kerroin.",
	],
	hi: [
		"WILD, Scatter को छोड़कर हर सिंबल की जगह लेता है। WILD रील से नहीं गिरता: उसे सिर्फ़ {car} बिछाता है। एक लाइन पर पाँच WILD {w5}× देते हैं।",
		"किसी भी स्पिन में आपका फ़ाइटर {car} चला सकता है: 1 से {superMax} मुक्के, और हर मुक्का जीत गिनने से पहले एक पूरी रील या एक पूरी पंक्ति को WILD बना देता है। {car} कभी Scatter वाले स्पिन में नहीं आता। बेस गेम में कोई गुणक नहीं है और अगले स्पिन में कुछ नहीं जाता।",
		"पहले स्पिन से पहले {fA}, {fB} या {fC} चुनें। चुनाव सिर्फ़ बोर्ड के पास खड़े फ़ाइटर और उसकी चाल बदलता है। यह किसी नतीजे, संभावना या RTP को नहीं बदलता। स्पिन के बीच नीचे की पट्टी के बटन से बदलें।",
		"अपना फ़ाइटर चुनें",
		"{sc} या ज़्यादा Scatter से {fs} मुफ़्त स्पिन के साथ {fg} मिलता है। Scatter का अपना कोई इनाम नहीं है।",
		"आपका फ़ाइटर बारी-बारी से {opps} विरोधियों से लड़ता है, जिनकी सेहत {hpList} है। हर जीतने वाली लाइन एक मुक्का है: 1 चोट, या 2 अगर लाइन में WILD हो। नॉकआउट के बाद बची चोट अगले विरोधी पर पड़ती है, इसलिए एक स्पिन कई को गिरा सकता है।",
		"हर नॉकआउट {koSpins} मुफ़्त स्पिन जोड़ता है और गुणक को एक सीढ़ी ऊपर ले जाता है: {ladder}। ×{ladderMax} पर पहुँचकर गुणक वहीं रहता है। नया गुणक अगले स्पिन से लागू होता है; नॉकआउट वाला स्पिन पुराना गुणक रखता है। गुणक हर मुफ़्त स्पिन की कुल जीत पर लगता है।",
		"आख़िरी विरोधी के बाद, {chHp} सेहत वाले चुनौती देने वाले तब तक आते रहते हैं जब तक मुफ़्त स्पिन बचे हों। हर नॉकआउट फिर भी {koSpins} स्पिन और एक सीढ़ी जोड़ता है।",
		"मुफ़्त स्पिन में Scatter नहीं गिरता। स्पिन सिर्फ़ नॉकआउट से जुड़ते हैं, बिना किसी सीमा के।",
		"{fg} की तरह, उन्हीं विरोधियों के ख़िलाफ़, लेकिन गुणक ×{sfgMult} से शुरू होता है।",
		"एक स्पिन जिसमें {buyHits} मुक्कों वाला {car} पक्का है।",
		"हर लाइन पर सिर्फ़ सबसे ऊँचा नतीजा गिना जाता है। अधिकतम कुल इनाम: {max}×।",
		"{opps} विरोधियों के ख़िलाफ़ {fs} मुफ़्त स्पिन। हर नॉकआउट: +{koSpins} स्पिन और ऊँचा गुणक।",
		"उन्हीं विरोधियों के ख़िलाफ़ {fs} मुफ़्त स्पिन, गुणक ×{sfgMult} से।",
		"{fg} की तरह, उन्हीं विरोधियों के ख़िलाफ़, लेकिन गुणक ×{ufgMult} से शुरू होता है।",
		"उन्हीं विरोधियों के ख़िलाफ़ {fs} मुफ़्त स्पिन, गुणक ×{ufgMult} से।",
		"सीधे {car} प्रवेश, {ready} या {double} से चलने वाला {car} गुणक भी ला सकता है: {powers}। यह उस स्पिन की कुल जीत पर लगता है, और गुणक वाला स्पिन हमेशा जीतता है। बेस गेम और मुफ़्त स्पिन में {car} के साथ यह गुणक नहीं आता।",
		"इसमें ×{powerMax} तक का गुणक हो सकता है।",
	],
	ar: [
		"يحل WILD محل كل الرموز ما عدا Scatter. لا يسقط WILD من البكرات: وحدها {car} تضعه. خمسة WILD على خط تمنح {w5}×.",
		"في أي دورة يمكن لمقاتلك أن يطلق {car}: من 1 إلى {superMax} لكمات، وكل لكمة تحوّل بكرة كاملة أو صفًا كاملًا إلى WILD قبل احتساب الأرباح. لا تأتي {car} أبدًا في الدورة نفسها مع Scatter. لا يوجد مضاعف في اللعبة الأساسية، ولا ينتقل شيء إلى الدورة التالية.",
		"قبل الدورة الأولى، اختر {fA} أو {fB} أو {fC}. يغيّر اختيارك فقط المقاتل الواقف بجانب اللوحة وحركاته، ولا يغيّر أي نتيجة أو احتمالات أو RTP. غيّره بين الدورات بالزر في الشريط السفلي.",
		"اختر مقاتلك",
		"{sc} أو أكثر من Scatter تمنح {fg} مع {fs} دورات مجانية. ليس لـ Scatter جائزة خاصة.",
		"يواجه مقاتلك {opps} خصوم واحدًا تلو الآخر، بصحة {hpList}. كل خط رابح لكمة: ضرر 1، أو 2 إذا احتوى الخط على WILD. الضرر المتبقي بعد الضربة القاضية ينتقل إلى الخصم التالي، فقد تُسقط دورة واحدة عدة خصوم.",
		"كل ضربة قاضية تضيف {koSpins} دورات مجانية وترفع المضاعف درجة: {ladder}. عند بلوغ ×{ladderMax} يبقى عنده. يسري المضاعف الجديد من الدورة التالية؛ الدورة التي حققت الضربة القاضية تحتفظ بالقديم. يُطبَّق المضاعف على إجمالي ربح كل دورة مجانية.",
		"بعد الخصم الأخير، يستمر المتحدّون بصحة {chHp} في القدوم ما دامت هناك دورات مجانية. كل ضربة قاضية تضيف أيضًا {koSpins} دورات ودرجة.",
		"لا يسقط Scatter في الدورات المجانية. الضربات القاضية وحدها تضيف دورات، بلا حد.",
		"مثل {fg} وضد الخصوم أنفسهم، لكن المضاعف يبدأ من ×{sfgMult}.",
		"دورة واحدة مع {car} مضمونة من {buyHits} لكمات.",
		"تُحتسب أعلى نتيجة فقط على كل خط. الحد الأقصى للجائزة الإجمالية: {max}×.",
		"{fs} دورات مجانية ضد {opps} خصوم. كل ضربة قاضية: +{koSpins} دورات ومضاعف أعلى.",
		"{fs} دورات مجانية ضد الخصوم أنفسهم، والمضاعف من ×{sfgMult}.",
		"مثل {fg} وضد الخصوم أنفسهم، لكن المضاعف يبدأ من ×{ufgMult}.",
		"{fs} دورات مجانية ضد الخصوم أنفسهم، والمضاعف من ×{ufgMult}.",
		"قد تحمل {car} القادمة من الدخول المباشر {car} أو {ready} أو {double} مضاعفًا أيضًا: {powers}. يُطبَّق على إجمالي ربح تلك الدورة، والدورة التي تحمل مضاعفًا رابحة دائمًا. لا تحمل {car} في اللعبة الأساسية والدورات المجانية أي مضاعف.",
		"قد تحمل مضاعفًا يصل إلى ×{powerMax}.",
	],
};

const wildFive = () => {
	const table = (config.symbols as Record<string, { paytable?: readonly Record<string, number>[] | null }>).W?.paytable ?? [];
	const five = table.find((entry) => '5' in entry);
	return five ? five['5'] : 0;
};

export const gameRulesText = (lang: RulesLang, T: Terms, social: boolean): GameText => {
	const key = social ? 'en' : lang;
	const base = featureTextVars(key);
	const list = (items: readonly (string | number)[]) =>
		new Intl.ListFormat(key === 'en' ? 'en-US' : key, { style: 'long', type: 'conjunction' }).format(items.map(String));
	const vars: Record<string, string | number> = {
		...base,
		w5: wildFive(),
		superMax: SUPER_MAX_HITS,
		buyHits: SUPER_BUY_HITS,
		opps: OPP_HP.length,
		hpList: list(OPP_HP),
		koSpins: KO_SPINS,
		ladder: multiplierList(key, LADDER),
		powers: multiplierList(key, SUPER_POWERS),
		powerMax: SUPER_POWERS[SUPER_POWERS.length - 1],
		ready: FEATURE_NAMES.ready,
		double: FEATURE_NAMES.double,
		ladderMax: LADDER[LADDER.length - 1],
		chHp: CHALLENGER_HP,
		sfgMult: SFG_START_MULT,
		ufgMult: UFG_START_MULT,
		fA: FIGHTER_NAME.master,
		fB: FIGHTER_NAME.wrestler,
		fC: FIGHTER_NAME.robot,
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	const N = FEATURE_NAMES;
	return {
		wild: t[0],
		sections: [
			{ title: N.car, body: [t[1], t[16]] },
			{ title: t[3], body: [t[2]] },
			{ title: N.fg, body: [t[4], t[5], t[6], t[7], t[8]] },
			{ title: N.sfg, body: [t[9]] },
			{ title: N.ufg, body: [t[14]] },
		],
		scatter: () => t[4],
		tiers: [t[12], t[13], `${t[10]} ${t[17]}`, t[15]],
		power: t[17],
		limits: t[8],
		special: { HERO: t[1] },
		symbols: {
			...SYMBOL_NAMES[key],
			...GEM_NAMES[key],
			W: 'WILD',
		},
		pickTitle: t[3],
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][11].replace('{max}', max)),
	};
};
