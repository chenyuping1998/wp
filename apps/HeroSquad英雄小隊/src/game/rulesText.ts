import config from './config';
import { FEATURE_NAMES, HERO_RULES, HERO_SKILL, featureTextVars, multiplierList } from './featureRules';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * This game's own sentences for the rules page, the pay table and the feature
 * cards, in every UI language. Every figure is a {placeholder} filled from
 * config.ts or featureRules.ts (featureTextVars), so a math change never needs
 * a hunt through sixteen languages. Feature names ({car} HERO STRIKE, {fg} DEEP
 * DUNGEON, {sfg} BOSS LAIR; featureRules FEATURE_NAMES), skill names, HERO, WILD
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
	/** one line per feature card: DEEP DUNGEON, BOSS LAIR, HERO STRIKE spin */
	tiers: readonly [string, string, string];
	/** how many spins each feature can add (replaces the shared "no limit" sentence) */
	limits: string;
	/** short pay-table lines of the special symbols that have no payout of their own */
	special: Record<'HERO', string>;
	symbols: Record<string, string>;
	/** title of the hero pick section (pick cards, intro card) */
	pickTitle: string;
	ptFoot: (max: string) => string;
};

type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'HERO' | 'S';
// Names of the picture symbols, from the Hero Squad art (12-11 batch 3; 美術需求單 §1): crown, dragon egg,
// crystal ball, treasure map, lantern, the HERO badge and the portal stone; the four low symbols are rune stones
// (fire, ice, leaf, thunder).
const GEM_NAMES: Record<RulesLang, Record<'L1' | 'L2' | 'L3' | 'L4', string>> = {
	en: { L1: 'Fire Rune', L2: 'Ice Rune', L3: 'Leaf Rune', L4: 'Thunder Rune' },
	de: { L1: 'Feuerrune', L2: 'Eisrune', L3: 'Blattrune', L4: 'Donnerrune' },
	es: { L1: 'Runa de fuego', L2: 'Runa de hielo', L3: 'Runa de hoja', L4: 'Runa del trueno' },
	fr: { L1: 'Rune de feu', L2: 'Rune de glace', L3: 'Rune de feuille', L4: 'Rune de foudre' },
	pt: { L1: 'Runa de fogo', L2: 'Runa de gelo', L3: 'Runa de folha', L4: 'Runa do trovão' },
	pl: { L1: 'Runa ognia', L2: 'Runa lodu', L3: 'Runa liścia', L4: 'Runa gromu' },
	ru: { L1: 'Руна огня', L2: 'Руна льда', L3: 'Руна листа', L4: 'Руна грома' },
	tr: { L1: 'Ateş rünü', L2: 'Buz rünü', L3: 'Yaprak rünü', L4: 'Gök gürültüsü rünü' },
	fi: { L1: 'Tuliriimu', L2: 'Jääriimu', L3: 'Lehtiriimu', L4: 'Ukkosriimu' },
	id: { L1: 'Rune api', L2: 'Rune es', L3: 'Rune daun', L4: 'Rune petir' },
	vi: { L1: 'Cổ ngữ lửa', L2: 'Cổ ngữ băng', L3: 'Cổ ngữ lá', L4: 'Cổ ngữ sấm' },
	ja: { L1: '炎のルーン', L2: '氷のルーン', L3: '葉のルーン', L4: '雷のルーン' },
	ko: { L1: '불의 룬', L2: '얼음의 룬', L3: '잎의 룬', L4: '번개의 룬' },
	zh: { L1: '火符文石', L2: '冰符文石', L3: '葉符文石', L4: '雷符文石' },
	ar: { L1: 'رون النار', L2: 'رون الجليد', L3: 'رون الورقة', L4: 'رون الرعد' },
	hi: { L1: 'अग्नि रून', L2: 'हिम रून', L3: 'पत्ता रून', L4: 'वज्र रून' },
};

const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: 'Golden Crown', H2: 'Dragon Egg', H3: 'Crystal Ball', H4: 'Treasure Map', H5: 'Adventurer Lantern', HERO: 'Hero', S: 'Portal Stone — Scatter' },
	zh: { H1: '金王冠', H2: '龍蛋', H3: '水晶球', H4: '藏寶圖', H5: '冒險者提燈', HERO: '英雄', S: '傳送門石 — Scatter' },
	de: { H1: 'Goldene Krone', H2: 'Drachenei', H3: 'Kristallkugel', H4: 'Schatzkarte', H5: 'Abenteurerlaterne', HERO: 'Held', S: 'Portalstein — Scatter' },
	fr: { H1: 'Couronne d’or', H2: 'Œuf de dragon', H3: 'Boule de cristal', H4: 'Carte au trésor', H5: 'Lanterne d’aventurier', HERO: 'Héros', S: 'Pierre de portail — Scatter' },
	es: { H1: 'Corona dorada', H2: 'Huevo de dragón', H3: 'Bola de cristal', H4: 'Mapa del tesoro', H5: 'Farol de aventurero', HERO: 'Héroe', S: 'Piedra del portal — Scatter' },
	pt: { H1: 'Coroa dourada', H2: 'Ovo de dragão', H3: 'Bola de cristal', H4: 'Mapa do tesouro', H5: 'Lanterna de aventureiro', HERO: 'Herói', S: 'Pedra do portal — Scatter' },
	ja: { H1: '黄金の王冠', H2: 'ドラゴンの卵', H3: '水晶玉', H4: '宝の地図', H5: '冒険者のランタン', HERO: 'ヒーロー', S: 'ポータルストーン — Scatter' },
	ko: { H1: '황금 왕관', H2: '용의 알', H3: '수정구', H4: '보물 지도', H5: '모험가의 랜턴', HERO: '영웅', S: '포털 스톤 — Scatter' },
	id: { H1: 'Mahkota emas', H2: 'Telur naga', H3: 'Bola kristal', H4: 'Peta harta karun', H5: 'Lentera petualang', HERO: 'Pahlawan', S: 'Batu portal — Scatter' },
	vi: { H1: 'Vương miện vàng', H2: 'Trứng rồng', H3: 'Quả cầu pha lê', H4: 'Bản đồ kho báu', H5: 'Đèn lồng nhà thám hiểm', HERO: 'Anh hùng', S: 'Đá cổng dịch chuyển — Scatter' },
	tr: { H1: 'Altın taç', H2: 'Ejderha yumurtası', H3: 'Kristal küre', H4: 'Hazine haritası', H5: 'Maceracı feneri', HERO: 'Kahraman', S: 'Geçit taşı — Scatter' },
	ru: { H1: 'Золотая корона', H2: 'Яйцо дракона', H3: 'Хрустальный шар', H4: 'Карта сокровищ', H5: 'Фонарь искателя', HERO: 'Герой', S: 'Камень портала — Scatter' },
	pl: { H1: 'Złota korona', H2: 'Smocze jajo', H3: 'Kryształowa kula', H4: 'Mapa skarbów', H5: 'Latarnia poszukiwacza', HERO: 'Bohater', S: 'Kamień portalu — Scatter' },
	fi: { H1: 'Kultainen kruunu', H2: 'Lohikäärmeen muna', H3: 'Kristallipallo', H4: 'Aarrekartta', H5: 'Seikkailijan lyhty', HERO: 'Sankari', S: 'Portaalikivi – Scatter' },
	hi: { H1: 'सुनहरा मुकुट', H2: 'ड्रैगन का अंडा', H3: 'स्फटिक गोला', H4: 'खज़ाने का नक्शा', H5: 'साहसी की लालटेन', HERO: 'नायक', S: 'पोर्टल पत्थर — Scatter' },
	ar: { H1: 'التاج الذهبي', H2: 'بيضة التنين', H3: 'الكرة البلورية', H4: 'خريطة الكنز', H5: 'فانوس المغامر', HERO: 'البطل', S: 'حجر البوابة — Scatter' },
};

/**
 * Per language (Hero Squad 2026-12-06, SPEC §3-4; {fg} DEEP DUNGEON, {sfg} BOSS LAIR, {car} HERO STRIKE):
 *  0 WILD                 1 HERO lands           2 areas by shape and level   3 title of the multiplier section
 *  4 multipliers          5 Scatter              6 {fg}                       7 {sfg}
 *  8 the hero pick (looks only)                  9 hero_strike card             10 pay-table foot
 * 11 HERO short (pay table)                     12 multiplier values ({multList}, x1 left out)
 * 13 title of the pick section                  14 FG: the shape calls its hero, skill banner
 * 15 limits on added spins                      16 {fg} card line           17 {sfg} card line
 * (Read by position below: new slots go at the end. Figures come from featureTextVars / HERO_RULES.)
 *
 * Facts behind the copy: math-sdk/games/HeroSquad英雄小隊/README.md and game_config.hero_area. The pick is
 * front end only (heroPick.svelte.ts), never in a book: results, odds and RTP are the same for all three.
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		'WILD replaces every symbol except Scatter. WILD does not land from the reels: only heroes lay it down. Five WILD on a line award {w5}×.',
		'When a HERO lands, a hero steps onto the board and turns an area of cells into WILD, its own cell included. All the cells of one hero share that hero’s multiplier. Up to {maxHeroes} HERO can land in one spin, never on the same spin as Scatter. In the base game a hero stays for one spin.',
		'Every hero covers one of three shapes, and each level covers more. Column: level 1 runs from the HERO cell down to the bottom, level 2 is the whole reel, level 3 adds a neighbouring reel. Row: level 1 runs from the HERO cell right to the last reel, level 2 is the whole row, level 3 adds a neighbouring row. Cross: level 1 is a plus around the HERO cell, level 2 a 3×3 square, level 3 the square with a longer plus. Level {maxLevel} is the highest.',
		'Multipliers',
		'A hero’s multiplier applies to every winning combination that touches that hero’s cells. When a combination touches several heroes, their multipliers are added together, each hero counted once. Some heroes carry no multiplier and only lay WILD.',
		'{sc} Scatters award {fg} with {fs} free spins. {ssc} or more Scatters award {sfg} with {fs} free spins. Scatter has no award of its own.',
		'{fs} free spins. Heroes stay on the board: at the start of each spin every hero walks one reel to the left, and leaves when it walks off the board. A HERO that lands inside a staying hero’s area levels that hero up (up to level {maxLevel}) and moves its multiplier to the next value. Up to {maxSticky} heroes stay at once. No Scatter lands on their cells. {sc2} Scatters add {re2} spins, {sc3} or more add {re3} spins.',
		'Plays like {fg}, but every new hero starts at level {sfgLevel}.',
		'Before the first spin, choose the Knight, the Mage or the Archer. Your choice changes only which hero stands beside the board and how it moves. It does not change any result, the odds or the RTP. Use Change Hero on the bottom bar between spins.',
		'One spin with {buyHeroes} guaranteed HERO, each covering at least {buyMinCells} cells.',
		'Only the highest result on each line counts. Maximum total award: {max}×.',
		'Lays WILD in its shape with one shared multiplier. Stays and walks left in free spins.',
		'Hero multipliers can be: {multList}. A level-up moves to the next value.',
		'Choose your hero',
		'In free spins the shape calls its hero: the Knight ({skK}) takes columns, the Archer ({skA}) takes rows, the Mage ({skM}) takes crosses. A skill banner plays before the hero lands.',
		'There is no limit on added free spins.',
		'{fs} free spins with heroes that stay, walk left and level up.',
		'{fs} free spins. Every new hero starts at level {sfgLevel}.',
	],
	zh: [
		'WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由英雄鋪出。一條線 5 個 WILD 獎勵 {w5} 倍。',
		'HERO 落下時，英雄登場，把一塊範圍內的格子（含落點）變成 WILD。同一位英雄的格子共用他的倍數。每轉最多落 {maxHeroes} 個 HERO，且不會與 Scatter 同時出現。主遊戲的英雄只停留一轉。',
		'每位英雄蓋住三種形狀之一，等級越高範圍越大。直排：1 級從 HERO 往下到底，2 級整輪，3 級再加相鄰一輪。橫排：1 級從 HERO 往右到最後一輪，2 級整列，3 級再加相鄰一列。十字：1 級是 HERO 周圍的十字，2 級是 3×3 方塊，3 級是方塊再加更長的十字。最高 {maxLevel} 級。',
		'倍數',
		'英雄的倍數套用到碰到他格子的每個得分組合。一個組合碰到多位英雄時，倍數相加，每位英雄只算一次。有些英雄沒有倍數，只鋪 WILD。',
		'{sc} 個 Scatter 進入 {fg}，獲得 {fs} 局免費遊戲；{ssc} 個或以上進入 {sfg}，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。',
		'{fs} 局免費遊戲。英雄會留在盤面上：每轉開始時每位英雄往左走一輪，走出盤面就離開。HERO 落在留著的英雄範圍內時，那位英雄升一級（最高 {maxLevel} 級），倍數升到下一個值。同時最多留 {maxSticky} 位英雄，他們的格子不會出現 Scatter。出現 {sc2} 個 Scatter 加 {re2} 局，{sc3} 個或以上加 {re3} 局。',
		'玩法同 {fg}，但每位新英雄從 {sfgLevel} 級開始。',
		'第一次轉動前，從騎士、法師、弓手中選一位。選擇只改變站在盤面旁的英雄與他的動作，不改變任何結果、機率或 RTP。兩次轉動之間可點下方操作列的「更換英雄」。',
		'一轉，保證出現 {buyHeroes} 個 HERO，每位至少蓋住 {buyMinCells} 格。',
		'每條線只取最高獎金，整局累計最高 {max} 倍。',
		'依形狀鋪出共用一個倍數的 WILD。免費遊戲中會留下並往左走。',
		'英雄的倍數：{multList}。升級時升到下一個值。',
		'選擇你的英雄',
		'免費遊戲中由形狀決定出場的英雄：騎士（{skK}）負責直排，弓手（{skA}）負責橫排，法師（{skM}）負責十字。英雄落下前先播放技能橫幅。',
		'免費遊戲的加局沒有上限。',
		'{fs} 局免費遊戲，英雄會留下、往左走並升級。',
		'{fs} 局免費遊戲，每位新英雄從 {sfgLevel} 級開始。',
	],
	de: [
		'WILD ersetzt alle Symbole außer Scatter. WILD landet nicht auf den Walzen, sondern wird nur von Helden gelegt. Fünf WILD auf einer Linie bringen {w5}×.',
		'Landet ein HERO, betritt ein Held das Spielfeld und verwandelt einen Bereich von Feldern in WILD, sein eigenes Feld eingeschlossen. Alle Felder eines Helden teilen seinen Multiplikator. Pro Dreh landen höchstens {maxHeroes} HERO, nie zusammen mit Scatter. Im Basisspiel bleibt ein Held einen Dreh lang.',
		'Jeder Held bedeckt eine von drei Formen, jede Stufe mehr. Spalte: Stufe 1 vom HERO-Feld bis ganz nach unten, Stufe 2 die ganze Walze, Stufe 3 zusätzlich eine Nachbarwalze. Reihe: Stufe 1 vom HERO-Feld nach rechts bis zur letzten Walze, Stufe 2 die ganze Reihe, Stufe 3 zusätzlich eine Nachbarreihe. Kreuz: Stufe 1 ein Plus um das HERO-Feld, Stufe 2 ein 3×3-Quadrat, Stufe 3 das Quadrat mit einem längeren Plus. Stufe {maxLevel} ist die höchste.',
		'Multiplikatoren',
		'Der Multiplikator eines Helden gilt für jede Gewinnkombination, die seine Felder berührt. Berührt eine Kombination mehrere Helden, werden ihre Multiplikatoren addiert, jeder Held einmal. Manche Helden tragen keinen Multiplikator und legen nur WILD.',
		'{sc} Scatter lösen {fg} mit {fs} Freispielen aus. {ssc} oder mehr Scatter lösen {sfg} mit {fs} Freispielen aus. Scatter bringt selbst nichts.',
		'{fs} Freispiele. Helden bleiben auf dem Spielfeld: Zu Beginn jedes Drehs geht jeder Held eine Walze nach links und verlässt das Feld, wenn er hinausgeht. Ein HERO im Bereich eines bleibenden Helden hebt diesen eine Stufe an (bis Stufe {maxLevel}) und setzt seinen Multiplikator auf den nächsten Wert. Höchstens {maxSticky} Helden bleiben gleichzeitig. Auf ihren Feldern landet kein Scatter. {sc2} Scatter geben {re2} weitere Spiele, {sc3} oder mehr {re3}.',
		'Wie {fg}, aber jeder neue Held beginnt auf Stufe {sfgLevel}.',
		'Wählen Sie vor dem ersten Dreh den Ritter, die Magierin oder den Bogenschützen. Die Wahl ändert nur, welcher Held neben dem Spielfeld steht und wie er sich bewegt. Ergebnisse, Chancen und RTP bleiben gleich. Wechseln Sie jederzeit zwischen den Drehs: Tippen Sie auf den Helden neben dem Spielfeld oder nutzen Sie die Einstellungen.',
		'Ein Dreh mit {buyHeroes} garantierten HERO, die je mindestens {buyMinCells} Felder bedecken.',
		'Pro Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.',
		'Legt WILD in seiner Form mit einem gemeinsamen Multiplikator. Bleibt in Freispielen und geht nach links.',
		'Mögliche Multiplikatoren der Helden: {multList}. Ein Stufenaufstieg geht zum nächsten Wert.',
		'Wähle deinen Helden',
		'In Freispielen ruft die Form ihren Helden: der Ritter ({skK}) übernimmt Spalten, der Bogenschütze ({skA}) Reihen, die Magierin ({skM}) Kreuze. Vor der Landung läuft ein Fähigkeitsbanner.',
		'Zusätzliche Freispiele haben keine Obergrenze.',
		'{fs} Freispiele mit Helden, die bleiben, nach links gehen und aufsteigen.',
		'{fs} Freispiele. Jeder neue Held beginnt auf Stufe {sfgLevel}.',
	],
	fr: [
		'WILD remplace tous les symboles sauf Scatter. WILD n’apparaît pas sur les rouleaux : seuls les héros le posent. Cinq WILD sur une ligne rapportent {w5}×.',
		'Quand un HERO atterrit, un héros entre sur la grille et transforme une zone de cases en WILD, sa propre case comprise. Toutes les cases d’un héros partagent son multiplicateur. Au plus {maxHeroes} HERO par tour, jamais avec Scatter. Dans le jeu de base, un héros reste un tour.',
		'Chaque héros couvre une forme parmi trois, et chaque niveau en couvre davantage. Colonne : niveau 1 de la case HERO jusqu’en bas, niveau 2 tout le rouleau, niveau 3 un rouleau voisin en plus. Rangée : niveau 1 de la case HERO vers la droite jusqu’au dernier rouleau, niveau 2 toute la rangée, niveau 3 une rangée voisine en plus. Croix : niveau 1 une croix autour de la case HERO, niveau 2 un carré 3×3, niveau 3 le carré avec une croix plus longue. Le niveau {maxLevel} est le plus haut.',
		'Multiplicateurs',
		'Le multiplicateur d’un héros s’applique à chaque combinaison gagnante qui touche ses cases. Quand une combinaison touche plusieurs héros, leurs multiplicateurs s’additionnent, chaque héros compté une fois. Certains héros n’ont pas de multiplicateur et posent seulement des WILD.',
		'{sc} Scatter donnent {fg} avec {fs} tours gratuits. {ssc} Scatter ou plus donnent {sfg} avec {fs} tours gratuits. Scatter ne rapporte rien par lui-même.',
		'{fs} tours gratuits. Les héros restent sur la grille : au début de chaque tour, chaque héros avance d’un rouleau vers la gauche et part quand il sort de la grille. Un HERO qui atterrit dans la zone d’un héros resté fait monter ce héros d’un niveau (jusqu’au niveau {maxLevel}) et passe son multiplicateur à la valeur suivante. Au plus {maxSticky} héros restent à la fois. Aucun Scatter n’atterrit sur leurs cases. {sc2} Scatter ajoutent {re2} tours, {sc3} ou plus en ajoutent {re3}.',
		'Comme {fg}, mais chaque nouveau héros commence au niveau {sfgLevel}.',
		'Avant le premier tour, choisissez le Chevalier, la Mage ou l’Archer. Ce choix change seulement le héros qui se tient à côté de la grille et ses animations. Il ne change aucun résultat, ni les probabilités, ni le RTP. Changez de héros entre deux tours : touchez le héros à côté de la grille ou passez par les Paramètres.',
		'Un tour avec {buyHeroes} HERO garantis, chacun couvrant au moins {buyMinCells} cases.',
		'Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×.',
		'Pose des WILD selon sa forme avec un multiplicateur commun. Reste et avance vers la gauche pendant les tours gratuits.',
		'Multiplicateurs des héros : {multList}. Une montée de niveau passe à la valeur suivante.',
		'Choisissez votre héros',
		'Pendant les tours gratuits, la forme appelle son héros : le Chevalier ({skK}) prend les colonnes, l’Archer ({skA}) les rangées, la Mage ({skM}) les croix. Une bannière de compétence s’affiche avant l’arrivée du héros.',
		'Les tours gratuits ajoutés n’ont pas de limite.',
		'{fs} tours gratuits avec des héros qui restent, avancent vers la gauche et montent de niveau.',
		'{fs} tours gratuits. Chaque nouveau héros commence au niveau {sfgLevel}.',
	],
	es: [
		'WILD sustituye a todos los símbolos excepto Scatter. WILD no cae de los rodillos: solo lo colocan los héroes. Cinco WILD en una línea otorgan {w5}×.',
		'Cuando cae un HERO, un héroe entra en el tablero y convierte una zona de casillas en WILD, incluida la suya. Todas las casillas de un héroe comparten su multiplicador. Caen como máximo {maxHeroes} HERO por tirada, nunca junto con Scatter. En el juego base un héroe se queda una tirada.',
		'Cada héroe cubre una de tres formas, y cada nivel cubre más. Columna: nivel 1 desde la casilla HERO hasta abajo, nivel 2 todo el rodillo, nivel 3 añade un rodillo vecino. Fila: nivel 1 desde la casilla HERO hacia la derecha hasta el último rodillo, nivel 2 toda la fila, nivel 3 añade una fila vecina. Cruz: nivel 1 una cruz alrededor de la casilla HERO, nivel 2 un cuadrado de 3×3, nivel 3 el cuadrado con una cruz más larga. El nivel {maxLevel} es el máximo.',
		'Multiplicadores',
		'El multiplicador de un héroe se aplica a cada combinación ganadora que toque sus casillas. Cuando una combinación toca a varios héroes, sus multiplicadores se suman, cada héroe una sola vez. Algunos héroes no llevan multiplicador y solo colocan WILD.',
		'{sc} Scatter otorgan {fg} con {fs} tiradas gratis. {ssc} o más Scatter otorgan {sfg} con {fs} tiradas gratis. Scatter no otorga nada por sí solo.',
		'{fs} tiradas gratis. Los héroes se quedan en el tablero: al empezar cada tirada, cada héroe avanza un rodillo a la izquierda y se va cuando sale del tablero. Un HERO que cae en la zona de un héroe que se queda le sube un nivel (hasta el nivel {maxLevel}) y pasa su multiplicador al valor siguiente. Se quedan como máximo {maxSticky} héroes a la vez. No cae Scatter en sus casillas. {sc2} Scatter añaden {re2} tiradas y {sc3} o más añaden {re3}.',
		'Como {fg}, pero cada héroe nuevo empieza en el nivel {sfgLevel}.',
		'Antes de la primera tirada, elige al Caballero, la Maga o el Arquero. La elección solo cambia qué héroe está junto al tablero y cómo se mueve. No cambia ningún resultado, las probabilidades ni el RTP. Cambia de héroe cuando quieras entre tiradas: toca al héroe junto al tablero o usa los Ajustes.',
		'Una tirada con {buyHeroes} HERO garantizados, cada uno cubriendo al menos {buyMinCells} casillas.',
		'Solo cuenta el mejor resultado de cada línea. Premio total máximo: {max}×.',
		'Coloca WILD con su forma y un multiplicador compartido. En las tiradas gratis se queda y avanza a la izquierda.',
		'Multiplicadores de los héroes: {multList}. Subir de nivel pasa al valor siguiente.',
		'Elige tu héroe',
		'En las tiradas gratis la forma llama a su héroe: el Caballero ({skK}) toma las columnas, el Arquero ({skA}) las filas y la Maga ({skM}) las cruces. Antes de que caiga el héroe se muestra un estandarte de habilidad.',
		'Las tiradas gratis añadidas no tienen límite.',
		'{fs} tiradas gratis con héroes que se quedan, avanzan a la izquierda y suben de nivel.',
		'{fs} tiradas gratis. Cada héroe nuevo empieza en el nivel {sfgLevel}.',
	],
	pt: [
		'WILD substitui todos os símbolos exceto Scatter. WILD não cai dos rolos: só os heróis o colocam. Cinco WILD numa linha dão {w5}×.',
		'Quando cai um HERO, um herói entra no tabuleiro e transforma uma área de casas em WILD, incluindo a sua. Todas as casas de um herói partilham o seu multiplicador. Caem no máximo {maxHeroes} HERO por rodada, nunca com Scatter. No jogo base um herói fica uma rodada.',
		'Cada herói cobre uma de três formas, e cada nível cobre mais. Coluna: nível 1 da casa HERO até ao fundo, nível 2 o rolo inteiro, nível 3 junta um rolo vizinho. Linha: nível 1 da casa HERO para a direita até ao último rolo, nível 2 a linha inteira, nível 3 junta uma linha vizinha. Cruz: nível 1 uma cruz à volta da casa HERO, nível 2 um quadrado 3×3, nível 3 o quadrado com uma cruz mais longa. O nível {maxLevel} é o mais alto.',
		'Multiplicadores',
		'O multiplicador de um herói aplica-se a cada combinação vencedora que toque as suas casas. Quando uma combinação toca vários heróis, os multiplicadores somam-se, cada herói contado uma vez. Alguns heróis não têm multiplicador e só colocam WILD.',
		'{sc} Scatter dão {fg} com {fs} rodadas grátis. {ssc} ou mais Scatter dão {sfg} com {fs} rodadas grátis. Scatter não dá nada sozinho.',
		'{fs} rodadas grátis. Os heróis ficam no tabuleiro: no início de cada rodada, cada herói anda um rolo para a esquerda e sai quando deixa o tabuleiro. Um HERO que cai na área de um herói que ficou sobe esse herói um nível (até ao nível {maxLevel}) e passa o seu multiplicador ao valor seguinte. Ficam no máximo {maxSticky} heróis ao mesmo tempo. Não cai Scatter nas suas casas. {sc2} Scatter dão mais {re2} rodadas e {sc3} ou mais dão mais {re3}.',
		'Como {fg}, mas cada novo herói começa no nível {sfgLevel}.',
		'Antes da primeira rodada, escolha o Cavaleiro, a Maga ou o Arqueiro. A escolha só muda qual herói fica ao lado do tabuleiro e como se move. Não muda nenhum resultado, as probabilidades nem o RTP. Troque de herói entre rodadas quando quiser: toque no herói ao lado do tabuleiro ou use as Definições.',
		'Uma rodada com {buyHeroes} HERO garantidos, cada um cobrindo pelo menos {buyMinCells} casas.',
		'Só conta o melhor resultado de cada linha. Prémio total máximo: {max}×.',
		'Coloca WILD na sua forma com um multiplicador partilhado. Nas rodadas grátis fica e anda para a esquerda.',
		'Multiplicadores dos heróis: {multList}. Subir de nível passa ao valor seguinte.',
		'Escolha o seu herói',
		'Nas rodadas grátis a forma chama o seu herói: o Cavaleiro ({skK}) fica com as colunas, o Arqueiro ({skA}) com as linhas e a Maga ({skM}) com as cruzes. Antes de o herói cair aparece uma faixa de habilidade.',
		'As rodadas grátis adicionadas não têm limite.',
		'{fs} rodadas grátis com heróis que ficam, andam para a esquerda e sobem de nível.',
		'{fs} rodadas grátis. Cada novo herói começa no nível {sfgLevel}.',
	],
	ja: [
		'WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールから停止せず、ヒーローだけが置きます。1ラインにWILD 5個で{w5}倍。',
		'HEROが停止するとヒーローが盤面に登場し、範囲内のマス（停止マスを含む）をWILDに変えます。1人のヒーローのマスはすべてそのヒーローの倍率を共有します。HEROは1スピン最大{maxHeroes}個で、Scatterと同時には出ません。通常ゲームのヒーローは1スピンだけ残ります。',
		'ヒーローは3つの形のどれかをカバーし、レベルが上がるほど広くなります。縦：レベル1はHEROから下端まで、レベル2はリール全体、レベル3は隣のリールも追加。横：レベル1はHEROから右端のリールまで、レベル2は行全体、レベル3は隣の行も追加。十字：レベル1はHEROの周りの十字、レベル2は3×3、レベル3は3×3にさらに長い十字。最高はレベル{maxLevel}です。',
		'倍率',
		'ヒーローの倍率は、そのヒーローのマスに触れるすべての当選組み合わせに適用されます。1つの組み合わせが複数のヒーローに触れる場合、倍率は合算され、各ヒーローは1回だけ数えます。倍率を持たず、WILDを置くだけのヒーローもいます。',
		'Scatter{sc}個で{fg}、フリースピン{fs}回。Scatter{ssc}個以上で{sfg}、フリースピン{fs}回。Scatter自体に配当はありません。',
		'フリースピン{fs}回。ヒーローは盤面に残ります。各スピンの開始時に全員が1リール左へ歩き、盤面から出ると去ります。残っているヒーローの範囲にHEROが停止すると、そのヒーローが1レベル上がり（最大レベル{maxLevel}）、倍率が次の値になります。同時に残れるのは最大{maxSticky}人で、そのマスにScatterは停止しません。Scatter{sc2}個で{re2}回、{sc3}個以上で{re3}回追加。',
		'{fg}と同じですが、新しいヒーローはすべてレベル{sfgLevel}から始まります。',
		'最初のスピンの前に、ナイト・メイジ・アーチャーから1人を選びます。選択で変わるのは盤面の横に立つヒーローと動きだけで、結果・確率・RTPは変わりません。スピンの合間ならいつでも変更できます。盤面横のヒーローをタップするか、設定から変更してください。',
		'HERO{buyHeroes}個が確定し、それぞれ{buyMinCells}マス以上をカバーする1スピン。',
		'各ラインは最高配当のみ。合計配当の上限：{max}倍。',
		'形に沿って共通倍率のWILDを置きます。フリースピンでは残って左へ歩きます。',
		'ヒーローの倍率：{multList}。レベルアップで次の値になります。',
		'ヒーローを選ぼう',
		'フリースピンでは形がヒーローを呼びます。ナイト（{skK}）は縦、アーチャー（{skA}）は横、メイジ（{skM}）は十字を担当。ヒーローが停止する前にスキルバナーが流れます。',
		'フリースピンの追加回数に上限はありません。',
		'ヒーローが残り、左へ歩き、レベルアップするフリースピン{fs}回。',
		'フリースピン{fs}回。新しいヒーローはレベル{sfgLevel}から。',
	],
	ko: [
		'WILD는 Scatter를 제외한 모든 심볼을 대신합니다. WILD는 릴에서 멈추지 않으며 영웅만 놓습니다. 한 라인에 WILD 5개면 {w5}배.',
		'HERO가 멈추면 영웅이 보드에 등장해 범위 안의 칸(멈춘 칸 포함)을 WILD로 바꿉니다. 한 영웅의 칸은 모두 그 영웅의 배수를 공유합니다. HERO는 스핀당 최대 {maxHeroes}개이며 Scatter와 함께 나오지 않습니다. 기본 게임에서 영웅은 한 스핀 동안 머뭅니다.',
		'영웅은 세 가지 모양 중 하나를 덮으며, 레벨이 오를수록 넓어집니다. 세로: 레벨 1은 HERO 칸부터 맨 아래까지, 레벨 2는 릴 전체, 레벨 3은 이웃 릴 추가. 가로: 레벨 1은 HERO 칸부터 오른쪽 마지막 릴까지, 레벨 2는 행 전체, 레벨 3은 이웃 행 추가. 십자: 레벨 1은 HERO 칸 주위 십자, 레벨 2는 3×3, 레벨 3은 3×3에 더 긴 십자. 최고 레벨은 {maxLevel}입니다.',
		'배수',
		'영웅의 배수는 그 영웅의 칸에 닿는 모든 당첨 조합에 적용됩니다. 한 조합이 여러 영웅에 닿으면 배수를 더하며, 영웅마다 한 번만 셉니다. 배수 없이 WILD만 놓는 영웅도 있습니다.',
		'Scatter {sc}개면 {fg}, 무료 스핀 {fs}회. Scatter {ssc}개 이상이면 {sfg}, 무료 스핀 {fs}회. Scatter 자체에는 당첨금이 없습니다.',
		'무료 스핀 {fs}회. 영웅이 보드에 남습니다. 매 스핀 시작 시 모든 영웅이 왼쪽으로 한 릴 걸어가고, 보드를 벗어나면 떠납니다. 남은 영웅의 범위에 HERO가 멈추면 그 영웅이 한 레벨 오르고(최대 레벨 {maxLevel}) 배수가 다음 값이 됩니다. 동시에 최대 {maxSticky}명이 남으며, 그 칸에는 Scatter가 멈추지 않습니다. Scatter {sc2}개는 {re2}회, {sc3}개 이상은 {re3}회 추가.',
		'{fg}와 같지만 새 영웅은 모두 레벨 {sfgLevel}에서 시작합니다.',
		'첫 스핀 전에 기사, 마법사, 궁수 중 한 명을 고르세요. 선택은 보드 옆에 서는 영웅과 그 동작만 바꾸며, 결과·확률·RTP는 바뀌지 않습니다. 스핀 사이에는 언제든 바꿀 수 있습니다. 보드 옆의 영웅을 탭하거나 설정에서 바꾸세요.',
		'HERO {buyHeroes}개가 보장되고 각각 {buyMinCells}칸 이상을 덮는 1회 스핀.',
		'각 라인은 가장 높은 결과만 인정됩니다. 최대 총 당첨금: {max}배.',
		'모양대로 공통 배수의 WILD를 놓습니다. 무료 스핀에서는 남아서 왼쪽으로 걸어갑니다.',
		'영웅의 배수: {multList}. 레벨이 오르면 다음 값이 됩니다.',
		'영웅을 고르세요',
		'무료 스핀에서는 모양이 영웅을 부릅니다. 기사({skK})는 세로, 궁수({skA})는 가로, 마법사({skM})는 십자를 맡습니다. 영웅이 멈추기 전에 스킬 배너가 나옵니다.',
		'추가 무료 스핀에는 제한이 없습니다.',
		'영웅이 남아 왼쪽으로 걷고 레벨이 오르는 무료 스핀 {fs}회.',
		'무료 스핀 {fs}회. 새 영웅은 레벨 {sfgLevel}에서 시작합니다.',
	],
	id: [
		'WILD menggantikan semua simbol kecuali Scatter. WILD tidak mendarat dari gulungan; hanya para pahlawan yang memasangnya. Lima WILD dalam satu garis memberi {w5}×.',
		'Saat HERO mendarat, seorang pahlawan masuk ke papan dan mengubah satu area sel menjadi WILD, termasuk selnya sendiri. Semua sel seorang pahlawan berbagi pengalinya. Paling banyak {maxHeroes} HERO per putaran, tidak pernah bersama Scatter. Di permainan dasar, pahlawan bertahan satu putaran.',
		'Setiap pahlawan menutupi satu dari tiga bentuk, dan setiap level menutupi lebih banyak. Kolom: level 1 dari sel HERO ke bawah sampai dasar, level 2 seluruh gulungan, level 3 menambah gulungan di sebelahnya. Baris: level 1 dari sel HERO ke kanan sampai gulungan terakhir, level 2 seluruh baris, level 3 menambah baris di sebelahnya. Silang: level 1 tanda plus di sekitar sel HERO, level 2 kotak 3×3, level 3 kotak itu dengan plus yang lebih panjang. Level {maxLevel} adalah yang tertinggi.',
		'Pengali',
		'Pengali seorang pahlawan berlaku untuk setiap kombinasi menang yang menyentuh selnya. Jika satu kombinasi menyentuh beberapa pahlawan, pengalinya dijumlahkan, setiap pahlawan dihitung sekali. Beberapa pahlawan tidak membawa pengali dan hanya memasang WILD.',
		'{sc} Scatter memberi {fg} dengan {fs} putaran gratis. {ssc} Scatter atau lebih memberi {sfg} dengan {fs} putaran gratis. Scatter tidak memberi apa pun sendiri.',
		'{fs} putaran gratis. Pahlawan tetap di papan: di awal setiap putaran, setiap pahlawan berjalan satu gulungan ke kiri dan pergi saat keluar dari papan. HERO yang mendarat di area pahlawan yang tetap menaikkan pahlawan itu satu level (sampai level {maxLevel}) dan memindahkan pengalinya ke nilai berikutnya. Paling banyak {maxSticky} pahlawan tetap sekaligus. Scatter tidak mendarat di sel mereka. {sc2} Scatter menambah {re2} putaran, {sc3} atau lebih menambah {re3}.',
		'Seperti {fg}, tetapi setiap pahlawan baru mulai di level {sfgLevel}.',
		'Sebelum putaran pertama, pilih Ksatria, Penyihir, atau Pemanah. Pilihan hanya mengubah pahlawan yang berdiri di samping papan dan gerakannya. Tidak mengubah hasil apa pun, peluang, atau RTP. Ganti pahlawan kapan saja di antara putaran: ketuk pahlawan di samping papan atau buka Pengaturan.',
		'Satu putaran dengan {buyHeroes} HERO yang dijamin, masing-masing menutupi sedikitnya {buyMinCells} sel.',
		'Hanya hasil tertinggi di setiap garis yang dihitung. Total kemenangan maksimum: {max}×.',
		'Memasang WILD sesuai bentuknya dengan satu pengali bersama. Di putaran gratis tetap dan berjalan ke kiri.',
		'Pengali pahlawan: {multList}. Naik level berpindah ke nilai berikutnya.',
		'Pilih pahlawanmu',
		'Di putaran gratis, bentuk memanggil pahlawannya: Ksatria ({skK}) mengambil kolom, Pemanah ({skA}) baris, Penyihir ({skM}) silang. Spanduk keahlian tampil sebelum pahlawan mendarat.',
		'Putaran gratis tambahan tidak dibatasi.',
		'{fs} putaran gratis dengan pahlawan yang tetap, berjalan ke kiri, dan naik level.',
		'{fs} putaran gratis. Setiap pahlawan baru mulai di level {sfgLevel}.',
	],
	vi: [
		'WILD thay thế mọi biểu tượng trừ Scatter. WILD không dừng từ guồng quay; chỉ các anh hùng đặt WILD. Năm WILD trên một dòng thưởng {w5}×.',
		'Khi HERO dừng lại, một anh hùng bước vào bàn và biến một vùng ô thành WILD, kể cả ô của mình. Mọi ô của một anh hùng dùng chung hệ số của anh hùng đó. Mỗi lượt quay tối đa {maxHeroes} HERO, không bao giờ cùng Scatter. Ở trò chơi cơ bản, anh hùng ở lại một lượt.',
		'Mỗi anh hùng phủ một trong ba hình, cấp càng cao phủ càng rộng. Cột: cấp 1 từ ô HERO xuống đáy, cấp 2 cả guồng, cấp 3 thêm một guồng bên cạnh. Hàng: cấp 1 từ ô HERO sang phải đến guồng cuối, cấp 2 cả hàng, cấp 3 thêm một hàng bên cạnh. Chữ thập: cấp 1 là dấu cộng quanh ô HERO, cấp 2 ô vuông 3×3, cấp 3 ô vuông kèm dấu cộng dài hơn. Cấp {maxLevel} là cao nhất.',
		'Hệ số nhân',
		'Hệ số của anh hùng áp dụng cho mọi tổ hợp thắng chạm vào ô của anh hùng đó. Khi một tổ hợp chạm nhiều anh hùng, các hệ số được cộng lại, mỗi anh hùng tính một lần. Một số anh hùng không có hệ số, chỉ đặt WILD.',
		'{sc} Scatter mở {fg} với {fs} vòng quay miễn phí. {ssc} Scatter trở lên mở {sfg} với {fs} vòng quay miễn phí. Scatter không tự thưởng.',
		'{fs} vòng quay miễn phí. Anh hùng ở lại trên bàn: đầu mỗi lượt, mỗi anh hùng đi sang trái một guồng và rời đi khi ra khỏi bàn. HERO dừng trong vùng của anh hùng đang ở lại sẽ nâng anh hùng đó một cấp (tối đa cấp {maxLevel}) và đưa hệ số lên giá trị kế tiếp. Tối đa {maxSticky} anh hùng ở lại cùng lúc. Scatter không dừng trên ô của họ. {sc2} Scatter thêm {re2} vòng, {sc3} trở lên thêm {re3} vòng.',
		'Giống {fg}, nhưng mỗi anh hùng mới bắt đầu ở cấp {sfgLevel}.',
		'Trước lượt quay đầu tiên, hãy chọn Hiệp sĩ, Pháp sư hoặc Cung thủ. Lựa chọn chỉ đổi anh hùng đứng cạnh bàn và cách anh hùng chuyển động. Không đổi kết quả, xác suất hay RTP. Đổi anh hùng bất cứ lúc nào giữa các lượt: chạm vào anh hùng cạnh bàn hoặc vào Cài đặt.',
		'Một lượt quay chắc chắn có {buyHeroes} HERO, mỗi anh hùng phủ ít nhất {buyMinCells} ô.',
		'Mỗi dòng chỉ tính kết quả cao nhất. Tổng thưởng tối đa: {max}×.',
		'Đặt WILD theo hình của mình với một hệ số chung. Trong vòng quay miễn phí ở lại và đi sang trái.',
		'Hệ số của anh hùng: {multList}. Lên cấp chuyển sang giá trị kế tiếp.',
		'Chọn anh hùng của bạn',
		'Trong vòng quay miễn phí, hình gọi anh hùng của nó: Hiệp sĩ ({skK}) nhận cột, Cung thủ ({skA}) nhận hàng, Pháp sư ({skM}) nhận chữ thập. Băng rôn kỹ năng hiện ra trước khi anh hùng dừng.',
		'Số vòng miễn phí được thêm không giới hạn.',
		'{fs} vòng quay miễn phí với anh hùng ở lại, đi sang trái và lên cấp.',
		'{fs} vòng quay miễn phí. Mỗi anh hùng mới bắt đầu ở cấp {sfgLevel}.',
	],
	tr: [
		'WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan gelmez; onu yalnızca kahramanlar yerleştirir. Bir çizgide beş WILD {w5}× kazandırır.',
		'Bir HERO düştüğünde bir kahraman tahtaya çıkar ve kendi hücresi dahil bir alanı WILD yapar. Bir kahramanın tüm hücreleri onun çarpanını paylaşır. Dönüş başına en fazla {maxHeroes} HERO düşer, asla Scatter ile birlikte değil. Ana oyunda kahraman bir dönüş kalır.',
		'Her kahraman üç şekilden birini kaplar ve her seviye daha fazlasını kaplar. Sütun: seviye 1 HERO hücresinden en alta kadar, seviye 2 tüm makara, seviye 3 komşu bir makarayı ekler. Satır: seviye 1 HERO hücresinden sağa son makaraya kadar, seviye 2 tüm satır, seviye 3 komşu bir satırı ekler. Haç: seviye 1 HERO hücresi çevresinde bir artı, seviye 2 3×3 kare, seviye 3 kareyle birlikte daha uzun bir artı. En yüksek seviye {maxLevel}.',
		'Çarpanlar',
		'Bir kahramanın çarpanı, hücrelerine değen her kazanan kombinasyona uygulanır. Bir kombinasyon birden çok kahramana değerse çarpanlar toplanır, her kahraman bir kez sayılır. Bazı kahramanların çarpanı yoktur, yalnızca WILD yerleştirir.',
		'{sc} Scatter {fs} ücretsiz dönüşlü {fg} verir. {ssc} veya daha fazla Scatter {fs} ücretsiz dönüşlü {sfg} verir. Scatter kendi başına bir şey kazandırmaz.',
		'{fs} ücretsiz dönüş. Kahramanlar tahtada kalır: her dönüşün başında her kahraman bir makara sola yürür ve tahtadan çıkınca ayrılır. Kalan bir kahramanın alanına düşen HERO o kahramanı bir seviye yükseltir (en çok seviye {maxLevel}) ve çarpanını bir sonraki değere taşır. Aynı anda en fazla {maxSticky} kahraman kalır. Hücrelerine Scatter düşmez. {sc2} Scatter {re2}, {sc3} veya daha fazlası {re3} dönüş ekler.',
		'{fg} gibidir, ancak her yeni kahraman seviye {sfgLevel} ile başlar.',
		'İlk dönüşten önce Şövalye, Büyücü veya Okçu’yu seçin. Seçim yalnızca tahtanın yanında duran kahramanı ve hareketlerini değiştirir. Hiçbir sonucu, olasılıkları veya RTP’yi değiştirmez. Dönüşler arasında istediğiniz zaman değiştirin: tahtanın yanındaki kahramana dokunun veya Ayarlar’ı kullanın.',
		'Her biri en az {buyMinCells} hücre kaplayan {buyHeroes} garantili HERO ile bir dönüş.',
		'Her çizgide yalnızca en yüksek sonuç sayılır. Maksimum toplam kazanç: {max}×.',
		'Şekline göre ortak çarpanlı WILD yerleştirir. Ücretsiz dönüşlerde kalır ve sola yürür.',
		'Kahraman çarpanları: {multList}. Seviye atlamak bir sonraki değere geçer.',
		'Kahramanını seç',
		'Ücretsiz dönüşlerde şekil kendi kahramanını çağırır: Şövalye ({skK}) sütunları, Okçu ({skA}) satırları, Büyücü ({skM}) haçları alır. Kahraman düşmeden önce bir yetenek afişi oynar.',
		'Eklenen ücretsiz dönüşlerde sınır yoktur.',
		'Kalan, sola yürüyen ve seviye atlayan kahramanlarla {fs} ücretsiz dönüş.',
		'{fs} ücretsiz dönüş. Her yeni kahraman seviye {sfgLevel} ile başlar.',
	],
	ru: [
		'WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его кладут только герои. Пять WILD на линии дают {w5}×.',
		'Когда выпадает HERO, на поле выходит герой и превращает область ячеек в WILD, включая свою. Все ячейки одного героя делят его множитель. За вращение выпадает не больше {maxHeroes} HERO и никогда вместе со Scatter. В основной игре герой остаётся на одно вращение.',
		'Каждый герой покрывает одну из трёх фигур, и каждый уровень покрывает больше. Столбец: уровень 1 — от ячейки HERO до низа, уровень 2 — весь барабан, уровень 3 добавляет соседний барабан. Ряд: уровень 1 — от ячейки HERO вправо до последнего барабана, уровень 2 — весь ряд, уровень 3 добавляет соседний ряд. Крест: уровень 1 — плюс вокруг ячейки HERO, уровень 2 — квадрат 3×3, уровень 3 — квадрат с более длинным плюсом. Уровень {maxLevel} — высший.',
		'Множители',
		'Множитель героя действует на каждую выигрышную комбинацию, которая касается его ячеек. Если комбинация касается нескольких героев, их множители складываются, каждый герой учитывается один раз. У некоторых героев нет множителя, они только кладут WILD.',
		'{sc} Scatter дают {fg} с {fs} бесплатными вращениями. {ssc} и больше Scatter дают {sfg} с {fs} бесплатными вращениями. Сам Scatter ничего не даёт.',
		'{fs} бесплатных вращений. Герои остаются на поле: в начале каждого вращения каждый герой проходит один барабан влево и уходит, покинув поле. HERO, выпавший в области оставшегося героя, повышает этого героя на уровень (до уровня {maxLevel}) и переводит его множитель на следующее значение. Одновременно остаются не больше {maxSticky} героев. На их ячейки Scatter не выпадает. {sc2} Scatter добавляют {re2} вращения, {sc3} и больше — {re3}.',
		'Как {fg}, но каждый новый герой начинает с уровня {sfgLevel}.',
		'Перед первым вращением выберите Рыцаря, Магессу или Лучника. Выбор меняет только героя рядом с полем и его движения. Он не меняет ни результатов, ни вероятностей, ни RTP. Сменить героя можно в любой момент между вращениями: нажмите на героя рядом с полем или откройте Настройки.',
		'Одно вращение с {buyHeroes} гарантированными HERO, каждый покрывает не меньше {buyMinCells} ячеек.',
		'На каждой линии засчитывается только лучший результат. Максимальный общий выигрыш: {max}×.',
		'Кладёт WILD своей фигурой с общим множителем. В бесплатных вращениях остаётся и идёт влево.',
		'Множители героев: {multList}. Повышение уровня даёт следующее значение.',
		'Выберите героя',
		'В бесплатных вращениях фигура зовёт своего героя: Рыцарь ({skK}) берёт столбцы, Лучник ({skA}) — ряды, Магесса ({skM}) — кресты. Перед появлением героя показывается баннер умения.',
		'Добавленные бесплатные вращения не ограничены.',
		'{fs} бесплатных вращений с героями, которые остаются, идут влево и повышают уровень.',
		'{fs} бесплатных вращений. Каждый новый герой начинает с уровня {sfgLevel}.',
	],
	pl: [
		'WILD zastępuje wszystkie symbole oprócz Scatter. WILD nie wypada na bębnach: kładą go tylko bohaterowie. Pięć WILD na linii daje {w5}×.',
		'Gdy wypadnie HERO, bohater wchodzi na planszę i zamienia obszar pól w WILD, łącznie ze swoim. Wszystkie pola jednego bohatera dzielą jego mnożnik. Na obrót wypada najwyżej {maxHeroes} HERO, nigdy razem ze Scatter. W grze podstawowej bohater zostaje na jeden obrót.',
		'Każdy bohater pokrywa jeden z trzech kształtów, a każdy poziom pokrywa więcej. Kolumna: poziom 1 od pola HERO do samego dołu, poziom 2 cały bęben, poziom 3 dodaje sąsiedni bęben. Rząd: poziom 1 od pola HERO w prawo do ostatniego bębna, poziom 2 cały rząd, poziom 3 dodaje sąsiedni rząd. Krzyż: poziom 1 plus wokół pola HERO, poziom 2 kwadrat 3×3, poziom 3 kwadrat z dłuższym plusem. Poziom {maxLevel} jest najwyższy.',
		'Mnożniki',
		'Mnożnik bohatera działa na każdą wygrywającą kombinację, która dotyka jego pól. Gdy kombinacja dotyka kilku bohaterów, ich mnożniki się sumują, każdy bohater liczony raz. Niektórzy bohaterowie nie mają mnożnika i tylko kładą WILD.',
		'{sc} Scatter dają {fg} z {fs} darmowymi obrotami. {ssc} lub więcej Scatter dają {sfg} z {fs} darmowymi obrotami. Sam Scatter nic nie daje.',
		'{fs} darmowych obrotów. Bohaterowie zostają na planszy: na początku każdego obrotu każdy bohater idzie o jeden bęben w lewo i odchodzi, gdy zejdzie z planszy. HERO, który wypadnie w obszarze zostającego bohatera, podnosi go o poziom (do poziomu {maxLevel}) i przenosi jego mnożnik na następną wartość. Naraz zostaje najwyżej {maxSticky} bohaterów. Na ich pola nie wypada Scatter. {sc2} Scatter dodają {re2} obroty, {sc3} lub więcej dodają {re3}.',
		'Jak {fg}, ale każdy nowy bohater zaczyna od poziomu {sfgLevel}.',
		'Przed pierwszym obrotem wybierz Rycerza, Magiczkę lub Łucznika. Wybór zmienia tylko bohatera stojącego obok planszy i jego ruchy. Nie zmienia żadnego wyniku, szans ani RTP. Zmieniaj bohatera w dowolnej chwili między obrotami: dotknij bohatera obok planszy lub użyj Ustawień.',
		'Jeden obrót z {buyHeroes} gwarantowanymi HERO, każdy pokrywa co najmniej {buyMinCells} pola.',
		'Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna wygrana: {max}×.',
		'Kładzie WILD w swoim kształcie ze wspólnym mnożnikiem. W darmowych obrotach zostaje i idzie w lewo.',
		'Mnożniki bohaterów: {multList}. Awans na poziom daje następną wartość.',
		'Wybierz bohatera',
		'W darmowych obrotach kształt wzywa swojego bohatera: Rycerz ({skK}) bierze kolumny, Łucznik ({skA}) rzędy, Magiczka ({skM}) krzyże. Przed pojawieniem się bohatera wyświetla się baner umiejętności.',
		'Dodane darmowe obroty nie mają limitu.',
		'{fs} darmowych obrotów z bohaterami, którzy zostają, idą w lewo i awansują.',
		'{fs} darmowych obrotów. Każdy nowy bohater zaczyna od poziomu {sfgLevel}.',
	],
	fi: [
		'WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei pysähdy rullilta: vain sankarit asettavat sen. Viisi WILDia linjalla antaa {w5}×.',
		'Kun HERO pysähtyy, sankari astuu laudalle ja muuttaa alueen ruuduista WILDiksi, oma ruutunsa mukaan lukien. Saman sankarin kaikki ruudut jakavat sen kertoimen. Kierrosta kohti pysähtyy enintään {maxHeroes} HERO, ei koskaan Scatterin kanssa. Peruspelissä sankari pysyy yhden kierroksen.',
		'Jokainen sankari peittää yhden kolmesta muodosta, ja jokainen taso peittää enemmän. Sarake: taso 1 HERO-ruudusta alas pohjaan asti, taso 2 koko rulla, taso 3 lisää viereisen rullan. Rivi: taso 1 HERO-ruudusta oikealle viimeiseen rullaan, taso 2 koko rivi, taso 3 lisää viereisen rivin. Risti: taso 1 plus HERO-ruudun ympärillä, taso 2 3×3-neliö, taso 3 neliö pidemmällä plussalla. Taso {maxLevel} on korkein.',
		'Kertoimet',
		'Sankarin kerroin koskee jokaista voittoyhdistelmää, joka koskettaa sen ruutuja. Jos yhdistelmä koskettaa useita sankareita, kertoimet lasketaan yhteen, jokainen sankari kerran. Joillakin sankareilla ei ole kerrointa, ne vain asettavat WILDin.',
		'{sc} Scatteria antaa {fg} ja {fs} ilmaiskierrosta. {ssc} tai useampi Scatter antaa {sfg} ja {fs} ilmaiskierrosta. Scatter ei itse anna mitään.',
		'{fs} ilmaiskierrosta. Sankarit jäävät laudalle: jokaisen kierroksen alussa jokainen sankari kävelee yhden rullan vasemmalle ja poistuu, kun se kävelee laudalta. Jäävän sankarin alueelle pysähtyvä HERO nostaa sen sankarin tasoa (enintään tasolle {maxLevel}) ja siirtää sen kertoimen seuraavaan arvoon. Kerralla jää enintään {maxSticky} sankaria. Niiden ruutuihin ei pysähdy Scatteria. {sc2} Scatteria lisää {re2} kierrosta, {sc3} tai useampi lisää {re3}.',
		'Kuten {fg}, mutta jokainen uusi sankari aloittaa tasolta {sfgLevel}.',
		'Valitse ennen ensimmäistä kierrosta Ritari, Velho tai Jousiampuja. Valinta muuttaa vain laudan vieressä seisovan sankarin ja sen liikkeet. Se ei muuta tuloksia, todennäköisyyksiä eikä RTP:tä. Vaihda sankaria milloin tahansa kierrosten välillä: napauta laudan vieressä olevaa sankaria tai käytä Asetuksia.',
		'Yksi kierros, jossa {buyHeroes} taattua HEROa, kukin peittää vähintään {buyMinCells} ruutua.',
		'Kullakin linjalla lasketaan vain korkein tulos. Suurin kokonaisvoitto: {max}×.',
		'Asettaa WILDin muotonsa mukaan yhteisellä kertoimella. Ilmaiskierroksilla jää ja kävelee vasemmalle.',
		'Sankarien kertoimet: {multList}. Tason nousu siirtää seuraavaan arvoon.',
		'Valitse sankarisi',
		'Ilmaiskierroksilla muoto kutsuu sankarinsa: Ritari ({skK}) ottaa sarakkeet, Jousiampuja ({skA}) rivit, Velho ({skM}) ristit. Ennen sankarin pysähtymistä näytetään taitobanneri.',
		'Lisättyjä ilmaiskierroksia ei ole rajoitettu.',
		'{fs} ilmaiskierrosta sankareilla, jotka jäävät, kävelevät vasemmalle ja nousevat tasolla.',
		'{fs} ilmaiskierrosta. Jokainen uusi sankari aloittaa tasolta {sfgLevel}.',
	],
	hi: [
		'WILD, Scatter को छोड़कर हर प्रतीक की जगह लेता है। WILD रीलों से नहीं आता: इसे केवल नायक रखते हैं। एक लाइन पर पाँच WILD {w5}× देते हैं।',
		'जब HERO उतरता है, एक नायक बोर्ड पर आता है और अपने खाने सहित खानों के एक क्षेत्र को WILD बना देता है। एक नायक के सभी खाने उसका गुणक साझा करते हैं। एक स्पिन में अधिकतम {maxHeroes} HERO उतरते हैं, कभी Scatter के साथ नहीं। बेस गेम में नायक एक स्पिन तक रहता है।',
		'हर नायक तीन आकारों में से एक ढकता है, और हर स्तर ज़्यादा ढकता है। कॉलम: स्तर 1 HERO खाने से नीचे तक, स्तर 2 पूरी रील, स्तर 3 एक पड़ोसी रील जोड़ता है। पंक्ति: स्तर 1 HERO खाने से दाईं ओर आख़िरी रील तक, स्तर 2 पूरी पंक्ति, स्तर 3 एक पड़ोसी पंक्ति जोड़ता है। क्रॉस: स्तर 1 HERO खाने के चारों ओर प्लस, स्तर 2 3×3 वर्ग, स्तर 3 वर्ग के साथ लंबा प्लस। स्तर {maxLevel} सबसे ऊँचा है।',
		'गुणक',
		'नायक का गुणक हर उस जीतने वाले संयोजन पर लागू होता है जो उसके खानों को छूता है। जब संयोजन कई नायकों को छूता है, उनके गुणक जुड़ते हैं, हर नायक एक बार गिना जाता है। कुछ नायकों के पास गुणक नहीं होता, वे केवल WILD रखते हैं।',
		'{sc} Scatter {fs} मुफ़्त स्पिन के साथ {fg} देते हैं। {ssc} या अधिक Scatter {fs} मुफ़्त स्पिन के साथ {sfg} देते हैं। Scatter अपने आप कुछ नहीं देता।',
		'{fs} मुफ़्त स्पिन। नायक बोर्ड पर रहते हैं: हर स्पिन की शुरुआत में हर नायक एक रील बाईं ओर चलता है और बोर्ड से बाहर जाने पर चला जाता है। रुके हुए नायक के क्षेत्र में उतरा HERO उस नायक का स्तर एक बढ़ाता है (अधिकतम स्तर {maxLevel}) और उसका गुणक अगले मान पर ले जाता है। एक साथ अधिकतम {maxSticky} नायक रहते हैं। उनके खानों पर Scatter नहीं उतरता। {sc2} Scatter {re2} स्पिन जोड़ते हैं, {sc3} या अधिक {re3} जोड़ते हैं।',
		'{fg} जैसा, लेकिन हर नया नायक स्तर {sfgLevel} से शुरू होता है।',
		'पहले स्पिन से पहले शूरवीर, जादूगरनी या धनुर्धर चुनें। चुनाव केवल बोर्ड के पास खड़े नायक और उसकी हरकतें बदलता है। यह कोई परिणाम, संभावना या RTP नहीं बदलता। स्पिनों के बीच कभी भी नायक बदलें: बोर्ड के पास नायक पर टैप करें या सेटिंग्स खोलें।',
		'{buyHeroes} पक्के HERO वाला एक स्पिन, हर एक कम से कम {buyMinCells} खाने ढकता है।',
		'हर लाइन पर केवल सबसे ऊँचा परिणाम गिना जाता है। अधिकतम कुल जीत: {max}×।',
		'अपने आकार में एक साझा गुणक वाले WILD रखता है। मुफ़्त स्पिन में रहता है और बाईं ओर चलता है।',
		'नायकों के गुणक: {multList}। स्तर बढ़ने पर अगला मान मिलता है।',
		'अपना नायक चुनें',
		'मुफ़्त स्पिन में आकार अपने नायक को बुलाता है: शूरवीर ({skK}) कॉलम लेता है, धनुर्धर ({skA}) पंक्तियाँ, जादूगरनी ({skM}) क्रॉस। नायक के उतरने से पहले कौशल बैनर चलता है।',
		'जोड़े गए मुफ़्त स्पिन की कोई सीमा नहीं है।',
		'{fs} मुफ़्त स्पिन, जिनमें नायक रहते हैं, बाईं ओर चलते हैं और स्तर बढ़ाते हैं।',
		'{fs} मुफ़्त स्पिन। हर नया नायक स्तर {sfgLevel} से शुरू होता है।',
	],
	ar: [
		'يحل WILD محل كل الرموز ما عدا Scatter. لا يظهر WILD من البكرات: يضعه الأبطال فقط. خمسة WILD على خط تمنح {w5}×.',
		'عندما يهبط HERO يدخل بطل إلى اللوحة ويحوّل منطقة من الخانات إلى WILD، بما فيها خانته. تتشارك كل خانات البطل الواحد مضاعفه. يهبط في الدورة {maxHeroes} HERO على الأكثر، ولا يهبط أبدًا مع Scatter. في اللعبة الأساسية يبقى البطل دورة واحدة.',
		'يغطي كل بطل شكلًا من ثلاثة، وكل مستوى يغطي أكثر. العمود: المستوى 1 من خانة HERO إلى الأسفل، والمستوى 2 البكرة كلها، والمستوى 3 يضيف بكرة مجاورة. الصف: المستوى 1 من خانة HERO يمينًا حتى آخر بكرة، والمستوى 2 الصف كله، والمستوى 3 يضيف صفًا مجاورًا. الصليب: المستوى 1 علامة زائد حول خانة HERO، والمستوى 2 مربع 3×3، والمستوى 3 المربع مع علامة زائد أطول. المستوى {maxLevel} هو الأعلى.',
		'المضاعفات',
		'ينطبق مضاعف البطل على كل تركيبة رابحة تلمس خاناته. عندما تلمس التركيبة عدة أبطال تُجمع مضاعفاتهم، ويُحسب كل بطل مرة واحدة. بعض الأبطال بلا مضاعف ويضعون WILD فقط.',
		'{sc} Scatter تمنح {fg} مع {fs} دورات مجانية. {ssc} Scatter أو أكثر تمنح {sfg} مع {fs} دورات مجانية. لا يمنح Scatter شيئًا بمفرده.',
		'{fs} دورات مجانية. يبقى الأبطال على اللوحة: في بداية كل دورة يمشي كل بطل بكرة واحدة إلى اليسار ويغادر عندما يخرج من اللوحة. إذا هبط HERO داخل منطقة بطل باقٍ يرتفع ذلك البطل مستوى واحدًا (حتى المستوى {maxLevel}) وينتقل مضاعفه إلى القيمة التالية. يبقى {maxSticky} أبطال على الأكثر في وقت واحد، ولا يهبط Scatter على خاناتهم. {sc2} Scatter تضيف {re2} دورات، و{sc3} أو أكثر تضيف {re3}.',
		'مثل {fg}، لكن كل بطل جديد يبدأ من المستوى {sfgLevel}.',
		'قبل الدورة الأولى اختر الفارس أو الساحرة أو الرامي. يغيّر اختيارك فقط البطل الواقف بجانب اللوحة وحركاته، ولا يغيّر أي نتيجة ولا الاحتمالات ولا RTP. غيّر البطل في أي وقت بين الدورات: انقر على البطل بجانب اللوحة أو افتح الإعدادات.',
		'دورة واحدة مع {buyHeroes} HERO مضمونة، يغطي كل منها {buyMinCells} خانات على الأقل.',
		'تُحتسب أعلى نتيجة فقط على كل خط. الحد الأقصى للفوز الإجمالي: {max}×.',
		'يضع WILD بشكله مع مضاعف مشترك. في الدورات المجانية يبقى ويمشي إلى اليسار.',
		'مضاعفات الأبطال: {multList}. ارتفاع المستوى ينقل إلى القيمة التالية.',
		'اختر بطلك',
		'في الدورات المجانية يستدعي الشكل بطله: الفارس ({skK}) للأعمدة، والرامي ({skA}) للصفوف، والساحرة ({skM}) للصلبان. تظهر لافتة المهارة قبل هبوط البطل.',
		'لا حد للدورات المجانية المضافة.',
		'{fs} دورات مجانية مع أبطال يبقون ويمشون يسارًا ويرتفعون مستوى.',
		'{fs} دورات مجانية. كل بطل جديد يبدأ من المستوى {sfgLevel}.',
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
	const vars: Record<string, string | number> = {
		...base,
		w5: wildFive(),
		// the exact set, never a range; x1 heroes show no plate and are left out
		multList: multiplierList(key, HERO_RULES.ladder.filter((m) => m > 1)),
		skK: HERO_SKILL.knight,
		skA: HERO_SKILL.archer,
		skM: HERO_SKILL.mage,
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	const N = FEATURE_NAMES;
	return {
		wild: t[0],
		sections: [
			{ title: N.car, body: [t[1], t[2]] },
			{ title: t[13], body: [t[8]] },
			{ title: t[3], body: [t[4], t[12]] },
			{ title: N.fg, body: [t[5], t[6], t[14]] },
			{ title: N.sfg, body: [t[7]] },
		],
		scatter: () => t[5],
		tiers: [t[16], t[17], t[9]],
		limits: t[15],
		special: { HERO: t[11] },
		symbols: {
			...SYMBOL_NAMES[key],
			...GEM_NAMES[key],
			W: 'WILD',
		},
		pickTitle: t[13],
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][10].replace('{max}', max)),
	};
};
