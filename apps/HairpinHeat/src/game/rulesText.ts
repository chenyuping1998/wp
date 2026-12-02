import config from './config';
import { FEATURE_NAMES, FEATURE_RULES, featureTextVars, multiplierList } from './featureRules';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * This game's own sentences for the rules page, the pay table and the feature
 * cards, in every UI language. Every figure is a {placeholder} filled from
 * config.ts or featureRules.ts (featureTextVars), so a math change never needs
 * a hunt through sixteen languages. Feature names ({car} STRAIGHT DASH, {duel}
 * WHEEL TO WHEEL, {extra} EXTRA LAP, {fg} GREEN FLAG, {sfg} TITLE CHASE;
 * featureRules FEATURE_NAMES), WILD and Scatter stay in English in every
 * language, as on the board and the intro card.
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
	/** one line per feature card: GREEN FLAG, TITLE CHASE, STRAIGHT DASH spin, WHEEL TO WHEEL spin */
	tiers: readonly [string, string, string, string];
	/** how many spins each feature can add (replaces the shared "no limit" sentence) */
	limits: string;
	/** short pay-table lines of the special symbols that have no payout of their own */
	special: Record<'CAR' | 'VS' | 'KILL', string>;
	symbols: Record<string, string>;
	ptFoot: (max: string) => string;
};

type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'CAR' | 'S';
// Names of the picture symbols, named from the delivered art (hairpinHeat/symbols/*.png):
// leather helmet with goggles, wooden-rimmed steering wheel, stopwatch, jerry can,
// spark plug, the red racing car, the trophy. The four low symbols are lettered tags,
// and the two feature symbols (VS, KILL) carry their feature's English name in every
// language ({duel}, {extra}).
const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: 'Leather Helmet', H2: 'Steering Wheel', H3: 'Stopwatch', H4: 'Fuel Can', H5: 'Spark Plug', CAR: 'Racing Car', S: 'Trophy — Scatter' },
	zh: { H1: '皮革賽車帽', H2: '方向盤', H3: '碼錶', H4: '油桶', H5: '火星塞', CAR: '賽車', S: '獎盃 — Scatter' },
	de: { H1: 'Lederhelm', H2: 'Lenkrad', H3: 'Stoppuhr', H4: 'Benzinkanister', H5: 'Zündkerze', CAR: 'Rennwagen', S: 'Pokal – Scatter' },
	fr: { H1: 'Casque en cuir', H2: 'Volant', H3: 'Chronomètre', H4: 'Jerrican', H5: 'Bougie d’allumage', CAR: 'Voiture de course', S: 'Trophée — Scatter' },
	es: { H1: 'Casco de cuero', H2: 'Volante', H3: 'Cronómetro', H4: 'Bidón de gasolina', H5: 'Bujía', CAR: 'Coche de carreras', S: 'Trofeo — Scatter' },
	pt: { H1: 'Capacete de couro', H2: 'Volante', H3: 'Cronómetro', H4: 'Lata de combustível', H5: 'Vela de ignição', CAR: 'Carro de corrida', S: 'Troféu — Scatter' },
	ja: { H1: '革のヘルメット', H2: 'ハンドル', H3: 'ストップウォッチ', H4: '燃料缶', H5: '点火プラグ', CAR: 'レーシングカー', S: 'トロフィー — Scatter' },
	ko: { H1: '가죽 헬멧', H2: '운전대', H3: '스톱워치', H4: '연료통', H5: '점화 플러그', CAR: '레이싱카', S: '트로피 — Scatter' },
	id: { H1: 'Helm kulit', H2: 'Setir', H3: 'Stopwatch', H4: 'Jeriken bahan bakar', H5: 'Busi', CAR: 'Mobil balap', S: 'Trofi — Scatter' },
	vi: { H1: 'Mũ da', H2: 'Vô lăng', H3: 'Đồng hồ bấm giờ', H4: 'Can xăng', H5: 'Bugi', CAR: 'Xe đua', S: 'Cúp — Scatter' },
	tr: { H1: 'Deri kask', H2: 'Direksiyon', H3: 'Kronometre', H4: 'Yakıt bidonu', H5: 'Buji', CAR: 'Yarış arabası', S: 'Kupa — Scatter' },
	ru: { H1: 'Кожаный шлем', H2: 'Руль', H3: 'Секундомер', H4: 'Канистра', H5: 'Свеча зажигания', CAR: 'Гоночная машина', S: 'Кубок — Scatter' },
	pl: { H1: 'Skórzany kask', H2: 'Kierownica', H3: 'Stoper', H4: 'Kanister', H5: 'Świeca zapłonowa', CAR: 'Samochód wyścigowy', S: 'Puchar — Scatter' },
	fi: { H1: 'Nahkakypärä', H2: 'Ohjauspyörä', H3: 'Sekuntikello', H4: 'Polttoainekanisteri', H5: 'Sytytystulppa', CAR: 'Kilpa-auto', S: 'Pokaali – Scatter' },
	hi: { H1: 'चमड़े का हेलमेट', H2: 'स्टीयरिंग व्हील', H3: 'स्टॉपवॉच', H4: 'ईंधन कैन', H5: 'स्पार्क प्लग', CAR: 'रेसिंग कार', S: 'ट्रॉफ़ी — Scatter' },
	ar: { H1: 'خوذة جلدية', H2: 'عجلة القيادة', H3: 'ساعة إيقاف', H4: 'عبوة وقود', H5: 'شمعة الإشعال', CAR: 'سيارة السباق', S: 'الكأس — Scatter' },
};

/**
 * Per language, in this order ({car} STRAIGHT DASH, {duel} WHEEL TO WHEEL,
 * {extra} EXTRA LAP, {fg} GREEN FLAG, {sfg} TITLE CHASE — featureRules FEATURE_NAMES):
 *  0 WILD                 1 {car} (Racing Car)   2 {duel}              3 title of the multiplier section
 *  4 multipliers          5 Scatter              6 {fg}                7 {sfg}
 *  8 {extra}              9 {car} buy card      10 {duel} buy card    11 pay-table foot
 * 12 Racing Car short    13 {duel} short        14 {extra} short (KILL)
 * 15 limits on added spins          16 what differs in a {fg} entered from the menu
 * 17 the exact multiplier values of cars and {extra} (second paragraph of 3/4; {duel} has its own list in 19)
 * 18 the smaller multiplier set from the {hiLapOrd} {extra} on (second paragraph of 8)
 * 19 the {duel} multiplier set (second paragraph of 2; Stone 2026-11-26: a {duel} never shows x2 / x4)
 * (Slots are read by position below: new ones go at the end. 17 and 18 quote the values through
 * {multList} / {hiList}, built from FEATURE_RULES.multipliers / killHi by multiplierList: no
 * multiplier is ever typed into a sentence — qa/1123e/tools/validate_copy.cjs fails on a literal ×2.)
 *
 * Facts behind the copy (SPEC §1, math hairpin_heat game_config.py, checked against
 * src/dev/devBooks.json by new-games/hairpin-heat/qa/1123e/tools/rules_vs_books.cjs):
 * a car covers its landing cell and every cell below it, all with one multiplier; a
 * line counts a car only where its winning combination crosses a covered cell, an
 * expanded VS / KILL reel wherever the combination reaches the reel; several
 * multipliers on one combination ADD. In free spins cars land more often, drive
 * further (DRIVE_FREE) and draw a higher table (MULT_FREE); a bought GREEN FLAG
 * lands cars and VS more often than a natural one (LAYOUTS_FREE_BUY).
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		'WILD replaces every symbol except Scatter. WILD does not land from the reels: it is laid down by {car}, {duel} and {extra}. Five WILD on a line award {w5}×.',
		'When a Racing Car lands, it always drives straight down from its landing cell to the bottom of its reel. Every cell it covers, the landing cell included, turns WILD and carries the same multiplier, from ×{multMin} to ×{multMax}. The cells above the landing cell do not change. At most one Racing Car lands on a reel, and at most {maxCars} on a spin.',
		'When a {duel} symbol lands on a reel that takes part in a winning line, it expands to fill its reel and the two drivers face off, one above the other. Each driver shows a multiplier from ×{duelMultMin} to ×{multMax}; the winner’s multiplier stays on the reel. The whole expanded reel is WILD. A {duel} symbol that cannot take part in a winning line does not expand. The loser’s multiplier is not applied.',
		'Multipliers',
		'A line result is multiplied by the multipliers inside its winning combination. A Racing Car’s multiplier counts only if the combination includes a cell the car covered; an expanded {duel} or {extra} reel counts for every combination that reaches it. When a combination includes more than one multiplier, they are added together first. A spin shows only one kind of special symbol (Racing Car, {duel} or Scatter), at most one per reel.',
		'{sc} Scatters award {fg} with {fs} free spins. {ssc} Scatters award {sfg} with {fs} free spins. Scatter has no award of its own.',
		'{fs} free spins. Racing Cars land more often and drive further on average, and {car} and {duel} carry higher multipliers. {sc2} Scatters on a free spin add {re2} spins, {sc3} Scatters add {re3} spins.',
		'{fs} free spins without {duel} and Scatter. Every cell a Racing Car covers fills one slot of the lap meter. Every {step} slots unlock an {extra} and add {plus} spins.',
		'An {extra} is an additional spin that does not use up a free spin. Only {extra} symbols land, and each one that can take part in a winning line expands into a WILD reel with a multiplier from ×{multMin} to ×{multMax}. The first {extra} lands {kills} {extra} symbols and each later one lands one more, up to {maxKills}. At most {maxSlash} {extra}s can be unlocked in one feature.',
		'One spin with {buyCars} guaranteed Racing Cars, each covering at least {buyCarCells} cells.',
		'One spin with {buyDuels} guaranteed {duel} symbols.',
		'Only the highest result on each line counts. Maximum total award: {max}×.',
		'The Racing Car drives down to the bottom of its reel. Every cell it covers turns WILD with the same multiplier.',
		'Expands on a winning line. The winner’s multiplier stays on the reel.',
		'{extra} only. Expands on a winning line into a WILD reel with a multiplier.',
		'{fg} has no limit on added spins. {sfg} can unlock at most {maxSlash} {extra}s, which add at most {maxExtra} spins.',
		'A {fg} entered from the feature menu lands Racing Cars and {duel} symbols more often than one triggered by Scatters.',
		'Racing Car and {extra} multipliers come only in these values: {multList}.',
		'From the {hiLapOrd} {extra} in a feature onward ({hiKills} or more {extra} symbols), the multipliers are limited to these values: {hiList}.',
		'{duel} multipliers come only in these values: {duelList}.',
	],
	zh: [
		'WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由 {car}、{duel} 與 {extra} 產生。一條線 5 個 WILD 獎勵 {w5} 倍。',
		'賽車落下後，一定從落地那一格往下開到該輪最底；開過的每一格（含落地格）都變成 WILD，並帶有同一個 ×{multMin} 至 ×{multMax} 的倍數。落地格上方的格子不變。每輪最多一台賽車，每一轉最多 {maxCars} 台。',
		'{duel} 符號落在可連成得分線的轉輪時展開成整輪，兩位車手上下對峙，各自亮出 ×{duelMultMin} 至 ×{multMax} 的倍數，勝方的倍數留在該輪。展開的整輪都是 WILD。無法連成得分線的 {duel} 符號不會展開。輸方的倍數不會套用。',
		'倍數',
		'每條線的獎金乘以這組連線範圍內的倍數：賽車的倍數只在連線包含它開過的格子時才算；展開的 {duel} 或 {extra} 整輪，只要連線連到該輪就算。一組連線含多個倍數時，倍數先相加再相乘。每一轉只會出現一種特殊符號（賽車、{duel} 或 Scatter），每輪最多一個。',
		'{sc} 個 Scatter 進入 {fg}，獲得 {fs} 局免費遊戲；{ssc} 個 Scatter 進入 {sfg}，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。',
		'{fs} 局免費遊戲。賽車更常出現、平均開得更遠，{car} 與 {duel} 的倍數也更高。免費遊戲中出現 {sc2} 個 Scatter 加 {re2} 局，{sc3} 個加 {re3} 局。',
		'{fs} 局免費遊戲，期間不出現 {duel} 與 Scatter。賽車每開過一格，里程條就亮一格；每滿 {step} 格解鎖一次 {extra} 並加 {plus} 局。',
		'{extra} 是不佔用免費局數的額外一轉，只會出現 {extra} 符號；其中能連成得分線的，各自展開成帶有 ×{multMin} 至 ×{multMax} 倍數的 WILD 整輪。第一次 {extra} 出現 {kills} 個 {extra} 符號，之後每次多一個，最多 {maxKills} 個。一場最多解鎖 {maxSlash} 次 {extra}。',
		'一轉，保證出現 {buyCars} 台賽車，每台至少開 {buyCarCells} 格。',
		'一轉，保證出現 {buyDuels} 個 {duel} 符號。',
		'每條線只取最高獎金，整局累計最高 {max} 倍。',
		'賽車往下開到該輪最底，開過的每一格都變成帶同一個倍數的 WILD。',
		'在得分線上展開，勝方的倍數留在該輪。',
		'只在 {extra} 出現，在得分線上展開成帶倍數的 WILD 整輪。',
		'{fg} 的加局沒有上限。{sfg} 最多解鎖 {maxSlash} 次 {extra}，最多加 {maxExtra} 局。',
		'從功能選單進入的 {fg}，賽車與 {duel} 出現得比由 Scatter 觸發的更頻繁。',
		'賽車與 {extra} 的倍數只有以下這些值：{multList}。',
		'每場從{hiLapOrd} {extra} 起（{hiKills} 個或更多 {extra} 符號），倍數只會是以下這些值：{hiList}。',
		'{duel} 的倍數只有以下這些值：{duelList}。',
	],
	de: [
		'WILD ersetzt alle Symbole außer Scatter. WILD landet nicht auf den Walzen, sondern entsteht nur durch {car}, {duel} und {extra}. Fünf WILD auf einer Linie geben {w5}×.',
		'Landet ein Rennwagen, fährt er immer von seinem Landefeld aus geradeaus nach unten bis ans Ende seiner Walze. Jedes Feld, das er überfährt, das Landefeld eingeschlossen, wird WILD und trägt denselben Multiplikator von ×{multMin} bis ×{multMax}. Die Felder über dem Landefeld bleiben unverändert. Pro Walze landet höchstens ein Rennwagen, pro Dreh höchstens {maxCars}.',
		'Landet das Symbol {duel} auf einer Walze, die Teil einer Gewinnlinie ist, dehnt es sich auf die ganze Walze aus, und die beiden Fahrer stehen sich übereinander gegenüber. Beide zeigen einen Multiplikator von ×{duelMultMin} bis ×{multMax}; der des Siegers bleibt auf der Walze. Die ganze Walze ist WILD. Ein Symbol {duel}, das nicht Teil einer Gewinnlinie sein kann, dehnt sich nicht aus. Der Multiplikator des Verlierers wird nicht angewendet.',
		'Multiplikatoren',
		'Ein Linienergebnis wird mit den Multiplikatoren innerhalb seiner Gewinnkombination multipliziert. Der Multiplikator eines Rennwagens zählt nur, wenn die Kombination ein von ihm überfahrenes Feld enthält; eine ausgedehnte Walze {duel} oder {extra} zählt für jede Kombination, die sie erreicht. Enthält eine Kombination mehrere Multiplikatoren, werden sie zuerst addiert. Pro Dreh erscheint nur eine Art Spezialsymbol (Rennwagen, {duel} oder Scatter), höchstens eines pro Walze.',
		'{sc} Scatter geben {fg} mit {fs} Freispielen. {ssc} Scatter geben {sfg} mit {fs} Freispielen. Scatter haben keinen eigenen Gewinn.',
		'{fs} Freispiele. Rennwagen landen häufiger und fahren im Schnitt weiter, und {car} und {duel} tragen höhere Multiplikatoren. {sc2} Scatter in einem Freispiel geben {re2} weitere Spiele, {sc3} Scatter {re3}.',
		'{fs} Freispiele ohne {duel} und Scatter. Jedes Feld, das ein Rennwagen überfährt, füllt ein Segment der Rundenanzeige. Je {step} Segmente schalten eine {extra} frei und geben {plus} weitere Spiele.',
		'Eine {extra} ist ein Zusatzdreh, der kein Freispiel verbraucht. Es landen nur Symbole {extra}; jedes, das Teil einer Gewinnlinie sein kann, dehnt sich zu einer WILD-Walze mit einem Multiplikator von ×{multMin} bis ×{multMax} aus. Die erste {extra} bringt {kills} Symbole {extra}, jede weitere eines mehr, höchstens {maxKills}. Pro Feature sind höchstens {maxSlash} {extra} möglich.',
		'Ein Dreh mit {buyCars} garantierten Rennwagen, die jeweils mindestens {buyCarCells} Felder überfahren.',
		'Ein Dreh mit {buyDuels} garantierten Symbolen {duel}.',
		'Je Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.',
		'Der Rennwagen fährt bis ans Ende seiner Walze. Jedes überfahrene Feld wird WILD mit demselben Multiplikator.',
		'Dehnt sich auf einer Gewinnlinie aus. Der Multiplikator des Siegers bleibt auf der Walze.',
		'Nur in der {extra}. Wird auf einer Gewinnlinie zur WILD-Walze mit Multiplikator.',
		'Bei {fg} sind zusätzliche Spiele unbegrenzt. {sfg} schaltet höchstens {maxSlash} {extra} frei, die höchstens {maxExtra} Spiele hinzufügen.',
		'In einem über das Feature-Menü gestarteten {fg} landen Rennwagen und {duel} häufiger als in einem durch Scatter ausgelösten.',
		'Multiplikatoren von Rennwagen und {extra} gibt es nur in diesen Werten: {multList}.',
		'Ab der {hiLapOrd} {extra} eines Features ({hiKills} oder mehr Symbole {extra}) gibt es nur diese Multiplikatoren: {hiList}.',
		'Multiplikatoren von {duel} gibt es nur in diesen Werten: {duelList}.',
	],
	fr: [
		'WILD remplace tous les symboles sauf Scatter. WILD n’apparaît pas sur les rouleaux : il est créé par {car}, {duel} et {extra}. Cinq WILD sur une ligne offrent {w5}×.',
		'Quand une voiture de course apparaît, elle descend toujours tout droit depuis sa case d’arrivée jusqu’au bas de son rouleau. Chaque case parcourue, case d’arrivée comprise, devient WILD et porte le même multiplicateur, de ×{multMin} à ×{multMax}. Les cases au-dessus de la case d’arrivée ne changent pas. Au plus une voiture de course par rouleau, et {maxCars} par tour.',
		'Quand un symbole {duel} apparaît sur un rouleau qui participe à une ligne gagnante, il s’étend sur tout son rouleau et les deux pilotes s’affrontent, l’un au-dessus de l’autre. Chacun affiche un multiplicateur de ×{duelMultMin} à ×{multMax} ; celui du gagnant reste sur le rouleau. Tout le rouleau étendu est WILD. Un symbole {duel} qui ne peut pas participer à une ligne gagnante ne s’étend pas. Le multiplicateur du perdant n’est pas appliqué.',
		'Multiplicateurs',
		'Le gain d’une ligne est multiplié par les multiplicateurs présents dans sa combinaison gagnante. Le multiplicateur d’une voiture de course ne compte que si la combinaison contient une case qu’elle a parcourue ; un rouleau {duel} ou {extra} étendu compte pour toute combinaison qui l’atteint. Si une combinaison contient plusieurs multiplicateurs, ils sont d’abord additionnés. Un tour ne montre qu’un seul type de symbole spécial (voiture de course, {duel} ou Scatter), un par rouleau au plus.',
		'{sc} Scatter offrent {fg} avec {fs} tours gratuits. {ssc} Scatter offrent {sfg} avec {fs} tours gratuits. Scatter n’a pas de gain propre.',
		'{fs} tours gratuits. Les voitures de course apparaissent plus souvent et vont plus loin en moyenne, et {car} et {duel} portent des multiplicateurs plus élevés. {sc2} Scatter pendant un tour gratuit ajoutent {re2} tours, {sc3} Scatter en ajoutent {re3}.',
		'{fs} tours gratuits sans {duel} ni Scatter. Chaque case parcourue par une voiture de course remplit un segment du compteur de tours. Tous les {step} segments, un {extra} est débloqué et {plus} tours sont ajoutés.',
		'Un {extra} est un tour supplémentaire qui ne consomme pas de tour gratuit. Seuls des symboles {extra} apparaissent ; chacun de ceux qui peuvent participer à une ligne gagnante s’étend en rouleau WILD avec un multiplicateur de ×{multMin} à ×{multMax}. Le premier {extra} donne {kills} symboles {extra}, chaque suivant un de plus, jusqu’à {maxKills}. Au plus {maxSlash} {extra} par fonction.',
		'Un tour avec {buyCars} voitures de course garanties, qui parcourent chacune au moins {buyCarCells} cases.',
		'Un tour avec {buyDuels} symboles {duel} garantis.',
		'Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×.',
		'La voiture de course descend jusqu’au bas de son rouleau. Chaque case parcourue devient WILD avec le même multiplicateur.',
		'S’étend sur une ligne gagnante. Le multiplicateur de la voiture gagnante reste sur le rouleau.',
		'{extra} uniquement. Devient, sur une ligne gagnante, un rouleau WILD avec multiplicateur.',
		'{fg} n’a pas de limite de tours ajoutés. {sfg} débloque au plus {maxSlash} {extra}, qui ajoutent au plus {maxExtra} tours.',
		'Un {fg} lancé depuis le menu des fonctions fait apparaître les voitures de course et {duel} plus souvent qu’un {fg} déclenché par des Scatter.',
		'Les multiplicateurs (voitures de course et {extra}) ne prennent que ces valeurs : {multList}.',
		'À partir du {hiLapOrd} {extra} d’une fonction ({hiKills} symboles {extra} ou plus), les multiplicateurs ne prennent que ces valeurs : {hiList}.',
		'Les multiplicateurs de {duel} ne prennent que ces valeurs : {duelList}.',
	],
	es: [
		'WILD sustituye a todos los símbolos salvo Scatter. WILD no cae en los rodillos: lo crean {car}, {duel} y {extra}. Cinco WILD en una línea otorgan {w5}×.',
		'Cuando cae un coche de carreras, siempre baja en línea recta desde su casilla de llegada hasta el fondo de su rodillo. Cada casilla que recorre, incluida la de llegada, se convierte en WILD y lleva el mismo multiplicador, de ×{multMin} a ×{multMax}. Las casillas por encima de la de llegada no cambian. Como máximo cae un coche de carreras por rodillo y {maxCars} por giro.',
		'Cuando un símbolo {duel} cae en un rodillo que forma parte de una línea ganadora, se expande por todo su rodillo y los dos pilotos se enfrentan, uno encima del otro. Cada uno muestra un multiplicador de ×{duelMultMin} a ×{multMax}; el del ganador se queda en el rodillo. Todo el rodillo expandido es WILD. Un símbolo {duel} que no puede formar parte de una línea ganadora no se expande. El multiplicador del perdedor no se aplica.',
		'Multiplicadores',
		'El premio de una línea se multiplica por los multiplicadores que hay dentro de su combinación ganadora. El multiplicador de un coche de carreras solo cuenta si la combinación incluye una casilla que recorrió; un rodillo {duel} o {extra} expandido cuenta para toda combinación que lo alcance. Si una combinación incluye más de un multiplicador, primero se suman. En cada giro solo aparece un tipo de símbolo especial (coche de carreras, {duel} o Scatter), como máximo uno por rodillo.',
		'{sc} Scatter otorgan {fg} con {fs} giros gratis. {ssc} Scatter otorgan {sfg} con {fs} giros gratis. Scatter no tiene premio propio.',
		'{fs} giros gratis. Los coches de carreras caen más a menudo y recorren más casillas de media, y {car} y {duel} llevan multiplicadores más altos. {sc2} Scatter en un giro gratis añaden {re2} giros; {sc3} Scatter añaden {re3}.',
		'{fs} giros gratis sin {duel} ni Scatter. Cada casilla que recorre un coche de carreras llena un segmento del cuentavueltas. Cada {step} segmentos se desbloquea una {extra} y se añaden {plus} giros.',
		'Una {extra} es un giro adicional que no gasta un giro gratis. Solo caen símbolos {extra}; cada uno que puede formar parte de una línea ganadora se expande en un rodillo WILD con un multiplicador de ×{multMin} a ×{multMax}. La primera {extra} trae {kills} símbolos {extra} y cada una posterior uno más, hasta {maxKills}. Como máximo {maxSlash} {extra} por función.',
		'Un giro con {buyCars} coches de carreras garantizados, que recorren al menos {buyCarCells} casillas cada uno.',
		'Un giro con {buyDuels} símbolos {duel} garantizados.',
		'Solo cuenta el mayor resultado de cada línea. Premio total máximo: {max}×.',
		'El coche de carreras baja hasta el fondo de su rodillo. Cada casilla que recorre se convierte en WILD con el mismo multiplicador.',
		'Se expande en una línea ganadora. El multiplicador del ganador se queda en el rodillo.',
		'Solo en {extra}. En una línea ganadora se expande en un rodillo WILD con multiplicador.',
		'{fg} no tiene límite de giros añadidos. {sfg} desbloquea como máximo {maxSlash} {extra}, que añaden como máximo {maxExtra} giros.',
		'En un {fg} iniciado desde el menú de funciones, los coches de carreras y {duel} caen más a menudo que en uno activado por Scatter.',
		'Los multiplicadores (coches de carreras y {extra}) solo toman estos valores: {multList}.',
		'A partir de la {hiLapOrd} {extra} de una función ({hiKills} o más símbolos {extra}), los multiplicadores solo toman estos valores: {hiList}.',
		'Los multiplicadores de {duel} solo toman estos valores: {duelList}.',
	],
	pt: [
		'WILD substitui todos os símbolos exceto Scatter. WILD não cai nos rolos: é criado por {car}, {duel} e {extra}. Cinco WILD numa linha dão {w5}×.',
		'Quando um carro de corrida cai, desce sempre a direito desde a casa onde caiu até ao fundo do seu rolo. Cada casa por onde passa, incluindo a de chegada, torna-se WILD e leva o mesmo multiplicador, de ×{multMin} a ×{multMax}. As casas acima da casa de chegada não mudam. No máximo cai um carro de corrida por rolo e {maxCars} por rodada.',
		'Quando um símbolo {duel} cai num rolo que faz parte de uma linha vencedora, expande-se por todo o rolo e os dois pilotos enfrentam-se, um acima do outro. Cada um mostra um multiplicador de ×{duelMultMin} a ×{multMax}; o do vencedor fica no rolo. Todo o rolo expandido é WILD. Um símbolo {duel} que não pode fazer parte de uma linha vencedora não se expande. O multiplicador do perdedor não é aplicado.',
		'Multiplicadores',
		'O prémio de uma linha é multiplicado pelos multiplicadores que estão dentro da sua combinação vencedora. O multiplicador de um carro de corrida só conta se a combinação incluir uma casa por onde ele passou; um rolo {duel} ou {extra} expandido conta para todas as combinações que o alcançam. Se uma combinação incluir mais de um multiplicador, estes são somados primeiro. Cada rodada mostra apenas um tipo de símbolo especial (carro de corrida, {duel} ou Scatter), no máximo um por rolo.',
		'{sc} Scatter dão {fg} com {fs} rodadas grátis. {ssc} Scatter dão {sfg} com {fs} rodadas grátis. Scatter não tem prémio próprio.',
		'{fs} rodadas grátis. Os carros de corrida caem mais vezes e vão mais longe em média, e {car} e {duel} trazem multiplicadores mais altos. {sc2} Scatter numa rodada grátis dão mais {re2} rodadas; {sc3} Scatter dão mais {re3}.',
		'{fs} rodadas grátis sem {duel} nem Scatter. Cada casa por onde passa um carro de corrida preenche um segmento do conta-voltas. A cada {step} segmentos é desbloqueada uma {extra} e são somadas {plus} rodadas.',
		'Uma {extra} é uma rodada adicional que não gasta uma rodada grátis. Só caem símbolos {extra}; cada um que possa fazer parte de uma linha vencedora expande-se num rolo WILD com um multiplicador de ×{multMin} a ×{multMax}. A primeira {extra} traz {kills} símbolos {extra} e cada seguinte mais um, até {maxKills}. No máximo {maxSlash} {extra} por recurso.',
		'Uma rodada com {buyCars} carros de corrida garantidos, cada um a percorrer pelo menos {buyCarCells} casas.',
		'Uma rodada com {buyDuels} símbolos {duel} garantidos.',
		'Conta apenas o maior resultado por linha. Prémio total máximo: {max}×.',
		'O carro de corrida desce até ao fundo do seu rolo. Cada casa por onde passa torna-se WILD com o mesmo multiplicador.',
		'Expande-se numa linha vencedora. O multiplicador do vencedor fica no rolo.',
		'Só em {extra}. Numa linha vencedora expande-se num rolo WILD com multiplicador.',
		'{fg} não tem limite de rodadas adicionais. {sfg} desbloqueia no máximo {maxSlash} {extra}, que somam no máximo {maxExtra} rodadas.',
		'Num {fg} iniciado pelo menu de recursos, os carros de corrida e {duel} caem mais vezes do que num ativado por Scatter.',
		'Os multiplicadores (carros de corrida e {extra}) só podem ter estes valores: {multList}.',
		'A partir da {hiLapOrd} {extra} de um recurso ({hiKills} ou mais símbolos {extra}), os multiplicadores só podem ter estes valores: {hiList}.',
		'Os multiplicadores de {duel} só podem ter estes valores: {duelList}.',
	],
	ja: [
		'WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールには出現せず、{car}・{duel}・{extra}によってのみ作られます。1ラインにWILD5個で{w5}倍です。',
		'レーシングカーが止まると、必ずその停止マスからリールの一番下まで真っすぐ走ります。走ったマスはすべて（停止マスを含む）WILDになり、×{multMin}～×{multMax}の同じ倍率を持ちます。停止マスより上のマスは変わりません。レーシングカーは各リール最大1台、1スピン最大{maxCars}台です。',
		'{duel}シンボルが当選ラインに関わるリールに止まるとリール全体に広がり、2人のドライバーが上下に向かい合います。それぞれ×{duelMultMin}～×{multMax}の倍率を見せ、勝ったドライバーの倍率がリールに残ります。広がったリール全体がWILDです。当選ラインに関われない{duel}シンボルは広がりません。負けたドライバーの倍率は適用されません。',
		'倍率',
		'ラインの配当には、その当選組み合わせに含まれる倍率が掛かります。レーシングカーの倍率は、組み合わせにその車が走ったマスが含まれる場合のみ有効です。広がった{duel}・{extra}のリールは、そのリールに届くすべての組み合わせに有効です。組み合わせに倍率が複数ある場合は先に足し合わせます。1回のスピンに出る特殊シンボルは1種類（レーシングカー・{duel}・Scatterのいずれか）で、各リール最大1個です。',
		'Scatter{sc}個で{fg}（フリースピン{fs}回）、Scatter{ssc}個で{sfg}（フリースピン{fs}回）を獲得します。Scatter自体に配当はありません。',
		'フリースピン{fs}回。レーシングカーが出やすく、平均して長く走り、{car}と{duel}の倍率も高くなります。フリースピン中にScatter{sc2}個で{re2}回、{sc3}個で{re3}回追加されます。',
		'フリースピン{fs}回。{duel}とScatterは出現しません。レーシングカーが走ったマス1つごとにラップメーターが1目盛り進み、{step}目盛りごとに{extra}が解放され、{plus}回追加されます。',
		'{extra}はフリースピンを消費しない追加スピンです。{extra}シンボルだけが出現し、当選ラインに関われるものはそれぞれ×{multMin}～×{multMax}の倍率を持つWILDリールに広がります。最初の{extra}では{extra}シンボルが{kills}個、以降は1個ずつ増えて最大{maxKills}個です。1回の機能で解放できる{extra}は最大{maxSlash}回です。',
		'レーシングカー{buyCars}台が確定し、それぞれ{buyCarCells}マス以上走る1スピン。',
		'{duel}シンボル{buyDuels}個が確定する1スピン。',
		'各ラインの最高配当のみ有効。合計上限は{max}倍です。',
		'レーシングカーがリールの一番下まで走り、走ったマスはすべて同じ倍率のWILDになります。',
		'当選ライン上で広がり、勝ったドライバーの倍率がリールに残ります。',
		'{extra}専用。当選ライン上で倍率付きのWILDリールに広がります。',
		'{fg}の追加回数に上限はありません。{sfg}で解放できる{extra}は最大{maxSlash}回、追加は最大{maxExtra}回です。',
		'機能メニューから開始した{fg}では、Scatterで獲得した場合よりレーシングカーと{duel}が出やすくなります。',
		'レーシングカー・{extra}の倍率は次の値のみです：{multList}。',
		'各機能で{hiLapOrd}の{extra}以降（{extra}シンボル{hiKills}個以上）は、倍率が次の値のみになります：{hiList}。',
		'{duel}の倍率は次の値のみです：{duelList}。',
	],
	ko: [
		'WILD는 Scatter를 제외한 모든 심벌을 대체합니다. WILD는 릴에 직접 나오지 않고 {car}, {duel}, {extra}로만 만들어집니다. 한 라인에 WILD 5개는 {w5}배입니다.',
		'레이싱카가 멈추면 항상 멈춘 칸에서 릴 맨 아래까지 곧장 달려 내려갑니다. 지나간 모든 칸(멈춘 칸 포함)은 WILD가 되며 ×{multMin}~×{multMax}의 같은 배수를 가집니다. 멈춘 칸 위의 칸은 바뀌지 않습니다. 레이싱카는 릴당 최대 1대, 회전당 최대 {maxCars}대입니다.',
		'{duel} 심벌이 당첨 라인에 포함되는 릴에 멈추면 릴 전체로 확장되고 두 드라이버가 위아래로 맞섭니다. 각자 ×{duelMultMin}~×{multMax} 배수를 보여 주며 이긴 드라이버의 배수가 릴에 남습니다. 확장된 릴 전체가 WILD입니다. 당첨 라인에 포함될 수 없는 {duel} 심벌은 확장되지 않습니다. 진 드라이버의 배수는 적용되지 않습니다.',
		'배수',
		'라인 보상에는 당첨 조합 안에 있는 배수가 곱해집니다. 레이싱카의 배수는 조합에 그 차가 지나간 칸이 포함될 때만 적용되고, 확장된 {duel} 또는 {extra} 릴은 그 릴에 닿는 모든 조합에 적용됩니다. 조합에 배수가 둘 이상이면 먼저 더합니다. 한 회전에는 특수 심벌이 한 종류(레이싱카, {duel} 또는 Scatter)만 나오며 릴당 최대 1개입니다.',
		'Scatter {sc}개는 무료 회전 {fs}회의 {fg}를, Scatter {ssc}개는 무료 회전 {fs}회의 {sfg}를 줍니다. Scatter 자체 보상은 없습니다.',
		'무료 회전 {fs}회. 레이싱카가 더 자주 나오고 평균적으로 더 멀리 달리며, {car}와 {duel}의 배수가 더 높습니다. 무료 회전 중 Scatter {sc2}개는 {re2}회, {sc3}개는 {re3}회를 추가합니다.',
		'{duel}과 Scatter가 없는 무료 회전 {fs}회. 레이싱카가 지나간 칸 하나마다 랩 미터 한 눈금이 채워집니다. {step}눈금마다 {extra}이 열리고 {plus}회가 추가됩니다.',
		'{extra}은 무료 회전을 소모하지 않는 추가 회전입니다. {extra} 심벌만 나오며, 당첨 라인에 포함될 수 있는 심벌은 각각 ×{multMin}~×{multMax} 배수의 WILD 릴로 확장됩니다. 첫 {extra}에는 {extra} 심벌이 {kills}개, 이후에는 하나씩 늘어 최대 {maxKills}개입니다. 한 기능에서 {extra}은 최대 {maxSlash}회입니다.',
		'레이싱카 {buyCars}대가 보장되고 각각 최소 {buyCarCells}칸을 달리는 1회전.',
		'{duel} 심벌 {buyDuels}개가 보장되는 1회전.',
		'라인당 가장 높은 결과만 적용합니다. 총 보상 한도는 {max}배입니다.',
		'레이싱카가 릴 맨 아래까지 달리고, 지나간 모든 칸은 같은 배수의 WILD가 됩니다.',
		'당첨 라인에서 확장됩니다. 이긴 드라이버의 배수가 릴에 남습니다.',
		'{extra} 전용. 당첨 라인에서 배수가 있는 WILD 릴로 확장됩니다.',
		'{fg}의 추가 회전에는 제한이 없습니다. {sfg}는 {extra}을 최대 {maxSlash}회 열 수 있으며 최대 {maxExtra}회가 추가됩니다.',
		'기능 메뉴에서 시작한 {fg}는 Scatter로 발동된 경우보다 레이싱카와 {duel}이 더 자주 나옵니다.',
		'레이싱카와 {extra}의 배수는 다음 값만 나옵니다: {multList}.',
		'한 기능에서 {hiLapOrd} {extra}부터 ({extra} 심벌 {hiKills}개 이상) 배수는 다음 값만 나옵니다: {hiList}.',
		'{duel}의 배수는 다음 값만 나옵니다: {duelList}.',
	],
	id: [
		'WILD menggantikan semua simbol kecuali Scatter. WILD tidak muncul dari gulungan: WILD dibuat oleh {car}, {duel}, dan {extra}. Lima WILD pada satu garis memberi {w5}×.',
		'Saat mobil balap mendarat, mobil itu selalu melaju lurus ke bawah dari sel pendaratannya hingga dasar gulungannya. Setiap sel yang dilaluinya, termasuk sel pendaratan, menjadi WILD dan membawa pengali yang sama, dari ×{multMin} hingga ×{multMax}. Sel di atas sel pendaratan tidak berubah. Paling banyak satu mobil balap per gulungan dan {maxCars} per putaran.',
		'Saat simbol {duel} mendarat di gulungan yang ikut dalam garis menang, simbol itu melebar memenuhi gulungannya dan kedua pembalap saling berhadapan, satu di atas yang lain. Masing-masing menampilkan pengali ×{duelMultMin} hingga ×{multMax}; pengali pemenang tetap di gulungan. Seluruh gulungan yang melebar adalah WILD. Simbol {duel} yang tidak bisa ikut garis menang tidak melebar. Pengali pihak yang kalah tidak diterapkan.',
		'Pengali',
		'Hasil sebuah garis dikalikan dengan pengali yang ada di dalam kombinasi menangnya. Pengali mobil balap hanya dihitung jika kombinasi itu mencakup sel yang dilalui mobil tersebut; gulungan {duel} atau {extra} yang melebar dihitung untuk setiap kombinasi yang mencapainya. Jika kombinasi mencakup lebih dari satu pengali, pengalinya dijumlahkan terlebih dahulu. Satu putaran hanya menampilkan satu jenis simbol khusus (mobil balap, {duel}, atau Scatter), paling banyak satu per gulungan.',
		'{sc} Scatter memberi {fg} dengan {fs} putaran gratis. {ssc} Scatter memberi {sfg} dengan {fs} putaran gratis. Scatter tidak memberi hasil sendiri.',
		'{fs} putaran gratis. Mobil balap lebih sering mendarat dan rata-rata melaju lebih jauh, dan {car} serta {duel} membawa pengali lebih tinggi. {sc2} Scatter pada putaran gratis menambah {re2} putaran, {sc3} Scatter menambah {re3}.',
		'{fs} putaran gratis tanpa {duel} dan Scatter. Setiap sel yang dilalui mobil balap mengisi satu slot meteran lap. Setiap {step} slot membuka {extra} dan menambah {plus} putaran.',
		'{extra} adalah putaran tambahan yang tidak mengurangi putaran gratis. Hanya simbol {extra} yang mendarat; setiap simbol yang bisa ikut garis menang melebar menjadi gulungan WILD dengan pengali ×{multMin} hingga ×{multMax}. {extra} pertama memberi {kills} simbol {extra} dan setiap berikutnya satu lebih banyak, hingga {maxKills}. Paling banyak {maxSlash} {extra} dalam satu fitur.',
		'Satu putaran dengan {buyCars} mobil balap terjamin, masing-masing melaju sedikitnya {buyCarCells} sel.',
		'Satu putaran dengan {buyDuels} simbol {duel} terjamin.',
		'Hanya hasil tertinggi per garis yang dihitung. Total hasil maksimum: {max}×.',
		'Mobil balap melaju hingga dasar gulungannya. Setiap sel yang dilaluinya menjadi WILD dengan pengali yang sama.',
		'Melebar pada garis menang. Pengali pemenang tetap di gulungan.',
		'Hanya di {extra}. Pada garis menang melebar menjadi gulungan WILD dengan pengali.',
		'{fg} tidak membatasi putaran tambahan. {sfg} membuka paling banyak {maxSlash} {extra}, yang menambah paling banyak {maxExtra} putaran.',
		'Pada {fg} yang dimulai dari menu fitur, mobil balap dan {duel} lebih sering mendarat daripada yang dipicu Scatter.',
		'Pengali mobil balap dan {extra} hanya bernilai: {multList}.',
		'Mulai {extra} {hiLapOrd} dalam satu fitur ({hiKills} simbol {extra} atau lebih), pengali hanya bernilai: {hiList}.',
		'Pengali {duel} hanya bernilai: {duelList}.',
	],
	vi: [
		'WILD thay thế mọi biểu tượng trừ Scatter. WILD không xuất hiện từ guồng quay mà chỉ được tạo bởi {car}, {duel} và {extra}. Năm WILD trên một dòng thưởng {w5}×.',
		'Khi xe đua xuất hiện, xe luôn chạy thẳng xuống từ ô dừng đến đáy guồng. Mọi ô xe đi qua, kể cả ô dừng, đều thành WILD và mang cùng một hệ số từ ×{multMin} đến ×{multMax}. Các ô phía trên ô dừng không thay đổi. Mỗi guồng có tối đa một xe đua, mỗi lượt quay tối đa {maxCars} xe.',
		'Khi biểu tượng {duel} rơi vào guồng thuộc một dòng thắng, nó mở rộng kín cả guồng và hai tay đua đối đầu, một trên một dưới. Mỗi tay đua hiện một hệ số từ ×{duelMultMin} đến ×{multMax}; hệ số của tay đua thắng ở lại trên guồng. Cả guồng mở rộng là WILD. Biểu tượng {duel} không thể thuộc dòng thắng sẽ không mở rộng. Hệ số của tay đua thua không được áp dụng.',
		'Hệ số nhân',
		'Kết quả của một dòng được nhân với các hệ số nằm trong tổ hợp thắng của dòng đó. Hệ số của xe đua chỉ được tính khi tổ hợp có ô mà xe đã đi qua; guồng {duel} hoặc {extra} đã mở rộng được tính cho mọi tổ hợp chạm tới guồng đó. Nếu tổ hợp có nhiều hệ số, các hệ số được cộng lại trước. Mỗi lượt quay chỉ có một loại biểu tượng đặc biệt (xe đua, {duel} hoặc Scatter), tối đa một biểu tượng mỗi guồng.',
		'{sc} Scatter tặng {fg} với {fs} lượt quay miễn phí. {ssc} Scatter tặng {sfg} với {fs} lượt quay miễn phí. Scatter không có thưởng riêng.',
		'{fs} lượt quay miễn phí. Xe đua xuất hiện thường hơn và trung bình chạy xa hơn, {car} và {duel} mang hệ số cao hơn. {sc2} Scatter trong lượt miễn phí thêm {re2} lượt, {sc3} Scatter thêm {re3} lượt.',
		'{fs} lượt quay miễn phí không có {duel} và Scatter. Mỗi ô xe đua đi qua lấp một nấc của đồng hồ vòng đua. Cứ {step} nấc sẽ mở một {extra} và thêm {plus} lượt.',
		'{extra} là lượt quay thêm không trừ lượt miễn phí. Chỉ có biểu tượng {extra} xuất hiện; mỗi biểu tượng có thể thuộc dòng thắng sẽ mở rộng thành guồng WILD với hệ số từ ×{multMin} đến ×{multMax}. {extra} đầu tiên có {kills} biểu tượng {extra}, mỗi lần sau thêm một, tối đa {maxKills}. Mỗi tính năng mở được tối đa {maxSlash} {extra}.',
		'Một lượt quay chắc chắn có {buyCars} xe đua, mỗi xe chạy ít nhất {buyCarCells} ô.',
		'Một lượt quay chắc chắn có {buyDuels} biểu tượng {duel}.',
		'Chỉ tính kết quả cao nhất trên mỗi dòng. Tổng thưởng tối đa: {max}×.',
		'Xe đua chạy xuống đáy guồng. Mọi ô xe đi qua thành WILD với cùng một hệ số.',
		'Mở rộng trên dòng thắng. Hệ số của xe thắng ở lại trên guồng.',
		'Chỉ có trong {extra}. Trên dòng thắng, mở rộng thành guồng WILD có hệ số.',
		'{fg} không giới hạn số lượt được thêm. {sfg} mở tối đa {maxSlash} {extra}, thêm tối đa {maxExtra} lượt.',
		'Trong {fg} bắt đầu từ menu tính năng, xe đua và {duel} xuất hiện thường hơn so với khi được kích hoạt bằng Scatter.',
		'Hệ số của xe đua và {extra} chỉ có các giá trị sau: {multList}.',
		'Từ {extra} {hiLapOrd} trong một tính năng ({hiKills} biểu tượng {extra} trở lên), hệ số chỉ có các giá trị sau: {hiList}.',
		'Hệ số của {duel} chỉ có các giá trị sau: {duelList}.',
	],
	tr: [
		'WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan gelmez; yalnızca {car}, {duel} ve {extra} ile oluşur. Bir çizgide beş WILD {w5}× verir.',
		'Bir yarış arabası geldiğinde her zaman indiği hücreden makarasının en altına kadar dümdüz aşağı iner. Geçtiği her hücre, indiği hücre dahil, WILD olur ve ×{multMin} ile ×{multMax} arasındaki aynı çarpanı taşır. İndiği hücrenin üstündeki hücreler değişmez. Her makaraya en fazla bir yarış arabası, her dönüşe en fazla {maxCars} araba gelir.',
		'Bir {duel} sembolü kazanan bir çizgide yer alan makaraya geldiğinde makarasının tamamına yayılır ve iki pilot alt alta karşı karşıya gelir. Her biri ×{duelMultMin} ile ×{multMax} arasında bir çarpan gösterir; kazanan pilotun çarpanı makarada kalır. Genişleyen makaranın tamamı WILD olur. Kazanan çizgide yer alamayan {duel} sembolü genişlemez. Kaybeden pilotun çarpanı uygulanmaz.',
		'Çarpanlar',
		'Bir çizgi sonucu, kazanan kombinasyonun içindeki çarpanlarla çarpılır. Bir yarış arabasının çarpanı yalnızca kombinasyon o arabanın geçtiği bir hücreyi içeriyorsa sayılır; genişlemiş bir {duel} ya da {extra} makarası, ona ulaşan her kombinasyon için sayılır. Kombinasyon birden fazla çarpan içeriyorsa çarpanlar önce toplanır. Bir dönüşte yalnızca tek tür özel sembol (yarış arabası, {duel} veya Scatter) görünür; makara başına en fazla bir tane.',
		'{sc} Scatter, {fs} ücretsiz dönüşlü {fg} verir. {ssc} Scatter, {fs} ücretsiz dönüşlü {sfg} verir. Scatter’ın kendi ödülü yoktur.',
		'{fs} ücretsiz dönüş. Yarış arabaları daha sık gelir ve ortalamada daha uzağa gider; {car} ve {duel} daha yüksek çarpanlar taşır. Ücretsiz dönüşte {sc2} Scatter {re2}, {sc3} Scatter {re3} dönüş ekler.',
		'{duel} ve Scatter olmadan {fs} ücretsiz dönüş. Bir yarış arabasının geçtiği her hücre tur göstergesinde bir yuva doldurur. Her {step} yuvada bir {extra} turu açılır ve {plus} dönüş eklenir.',
		'{extra} turu, ücretsiz dönüş harcamayan ek bir dönüştür. Yalnızca {extra} sembolleri gelir; kazanan çizgide yer alabilen her biri ×{multMin} ile ×{multMax} arasında çarpanlı bir WILD makarasına genişler. İlk {extra} turu {kills} {extra} sembolü getirir, sonraki her biri bir fazla, en çok {maxKills}. Bir özellikte en fazla {maxSlash} {extra} turu açılabilir.',
		'{buyCars} garantili yarış arabası içeren tek dönüş; her biri en az {buyCarCells} hücre gider.',
		'{buyDuels} garantili {duel} sembolü içeren tek dönüş.',
		'Her çizgide yalnızca en yüksek sonuç geçerlidir. En yüksek toplam ödül: {max}×.',
		'Yarış arabası makarasının en altına kadar iner. Geçtiği her hücre aynı çarpanla WILD olur.',
		'Kazanan çizgide genişler. Kazanan arabanın çarpanı makarada kalır.',
		'Yalnızca {extra} turunda. Kazanan çizgide çarpanlı bir WILD makarasına genişler.',
		'{fg} özelliğinde eklenen dönüşlerin sınırı yoktur. {sfg} en fazla {maxSlash} {extra} turu açar; bunlar en fazla {maxExtra} dönüş ekler.',
		'Özellik menüsünden başlatılan {fg} özelliğinde yarış arabaları ve {duel}, Scatter ile tetiklenene göre daha sık gelir.',
		'Yarış arabası ve {extra} çarpanları yalnızca şu değerleri alır: {multList}.',
		'Bir özellikte {hiLapOrd} {extra} turundan itibaren ({hiKills} veya daha fazla {extra} sembolü), çarpanlar yalnızca şu değerleri alır: {hiList}.',
		'{duel} çarpanları yalnızca şu değerleri alır: {duelList}.',
	],
	ru: [
		'WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его создают только {car}, {duel} и {extra}. Пять WILD на линии дают {w5}×.',
		'Выпавшая гоночная машина всегда едет прямо вниз от своей ячейки до нижнего края барабана. Каждая ячейка, по которой она проехала, включая ту, где она выпала, становится WILD и несёт один и тот же множитель от ×{multMin} до ×{multMax}. Ячейки выше не меняются. На барабане может быть не более одной гоночной машины, за вращение — не более {maxCars}.',
		'Когда символ {duel} выпадает на барабане, который участвует в выигрышной линии, он расширяется на весь барабан, и два гонщика сходятся лицом к лицу, один над другим. Каждый показывает множитель от ×{duelMultMin} до ×{multMax}; множитель победителя остаётся на барабане. Весь расширенный барабан становится WILD. Символ {duel}, который не может участвовать в выигрышной линии, не расширяется. Множитель проигравшего не применяется.',
		'Множители',
		'Результат линии умножается на множители внутри её выигрышной комбинации. Множитель гоночной машины учитывается, только если в комбинацию входит ячейка, по которой она проехала; расширенный барабан {duel} или {extra} учитывается для каждой комбинации, которая до него доходит. Если в комбинации несколько множителей, они сначала складываются. За одно вращение появляется только один вид особых символов (гоночная машина, {duel} или Scatter), не более одного на барабан.',
		'{sc} Scatter дают {fg}: {fs} бесплатных вращений. {ssc} Scatter дают {sfg}: {fs} бесплатных вращений. Сам Scatter выигрыша не приносит.',
		'{fs} бесплатных вращений. Гоночные машины выпадают чаще и в среднем проезжают дальше, а {car} и {duel} несут более высокие множители. {sc2} Scatter в бесплатном вращении добавляют {re2} вращения, {sc3} Scatter — {re3}.',
		'{fs} бесплатных вращений без {duel} и Scatter. Каждая ячейка, по которой проехала гоночная машина, заполняет одно деление шкалы кругов. Каждые {step} делений открывают {extra} и добавляют {plus} вращения.',
		'{extra} — дополнительное вращение, которое не расходует бесплатное. Выпадают только символы {extra}; каждый из них, который может участвовать в выигрышной линии, расширяется в барабан WILD с множителем от ×{multMin} до ×{multMax}. В первом {extra} выпадает {kills} символа {extra}, в каждом следующем на один больше, максимум {maxKills}. За одну функцию можно открыть не более {maxSlash} {extra}.',
		'Одно вращение с {buyCars} гарантированными гоночными машинами, каждая проезжает не меньше {buyCarCells} ячеек.',
		'Одно вращение с {buyDuels} гарантированными символами {duel}.',
		'На каждой линии учитывается только лучший результат. Максимальный общий выигрыш: {max}×.',
		'Гоночная машина едет до нижнего края барабана. Каждая ячейка на её пути становится WILD с одним и тем же множителем.',
		'Расширяется на выигрышной линии. Множитель победившей машины остаётся на барабане.',
		'Только в {extra}. На выигрышной линии расширяется в барабан WILD с множителем.',
		'В {fg} число добавленных вращений не ограничено. {sfg} открывает не более {maxSlash} {extra}, которые добавляют не более {maxExtra} вращений.',
		'В {fg}, запущенном из меню функций, гоночные машины и {duel} выпадают чаще, чем в запущенном символами Scatter.',
		'Множители гоночных машин и {extra} принимают только эти значения: {multList}.',
		'Начиная с {hiLapOrd} {extra} в одной функции (не менее {hiKills} символов {extra}), множители принимают только эти значения: {hiList}.',
		'Множители {duel} принимают только эти значения: {duelList}.',
	],
	pl: [
		'WILD zastępuje wszystkie symbole oprócz Scatter. WILD nie wypada na bębnach: tworzą go tylko {car}, {duel} i {extra}. Pięć WILD na linii daje {w5}×.',
		'Gdy wypadnie samochód wyścigowy, zawsze jedzie prosto w dół od pola, na którym wylądował, aż do dołu bębna. Każde pole, przez które przejedzie, łącznie z polem lądowania, staje się WILD i niesie ten sam mnożnik od ×{multMin} do ×{multMax}. Pola nad polem lądowania się nie zmieniają. Na bębnie może wypaść najwyżej jeden samochód wyścigowy, a w jednym obrocie najwyżej {maxCars}.',
		'Gdy symbol {duel} wypada na bębnie, który bierze udział w wygrywającej linii, rozszerza się na cały bęben, a dwóch kierowców staje naprzeciw siebie, jeden nad drugim. Każdy pokazuje mnożnik od ×{duelMultMin} do ×{multMax}; mnożnik zwycięzcy zostaje na bębnie. Cały rozszerzony bęben jest WILD. Symbol {duel}, który nie może być częścią wygrywającej linii, nie rozszerza się. Mnożnik przegranego nie jest stosowany.',
		'Mnożniki',
		'Wynik linii jest mnożony przez mnożniki znajdujące się w jej wygrywającej kombinacji. Mnożnik samochodu wyścigowego liczy się tylko wtedy, gdy kombinacja obejmuje pole, przez które przejechał; rozszerzony bęben {duel} lub {extra} liczy się dla każdej kombinacji, która do niego sięga. Jeśli kombinacja obejmuje kilka mnożników, są one najpierw dodawane. W jednym obrocie pojawia się tylko jeden rodzaj symbolu specjalnego (samochód wyścigowy, {duel} lub Scatter), najwyżej jeden na bęben.',
		'{sc} Scatter dają {fg} z {fs} darmowymi obrotami. {ssc} Scatter dają {sfg} z {fs} darmowymi obrotami. Scatter nie ma własnej nagrody.',
		'{fs} darmowych obrotów. Samochody wyścigowe wypadają częściej i średnio jadą dalej, a {car} i {duel} niosą wyższe mnożniki. {sc2} Scatter w darmowym obrocie dodają {re2} obroty, {sc3} Scatter dodają {re3}.',
		'{fs} darmowych obrotów bez {duel} i Scatter. Każde pole, przez które przejedzie samochód wyścigowy, wypełnia jeden segment licznika okrążeń. Co {step} segmentów odblokowuje się {extra} i dodawane są {plus} obroty.',
		'{extra} to dodatkowy obrót, który nie zużywa darmowego obrotu. Wypadają tylko symbole {extra}; każdy, który może być częścią wygrywającej linii, rozszerza się w bęben WILD z mnożnikiem od ×{multMin} do ×{multMax}. Pierwszy {extra} daje {kills} symbole {extra}, każdy następny o jeden więcej, maksymalnie {maxKills}. W jednej funkcji można odblokować najwyżej {maxSlash} {extra}.',
		'Jeden obrót z {buyCars} gwarantowanymi samochodami wyścigowymi, z których każdy przejeżdża co najmniej {buyCarCells} pola.',
		'Jeden obrót z {buyDuels} gwarantowanymi symbolami {duel}.',
		'Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna nagroda: {max}×.',
		'Samochód wyścigowy jedzie do dołu bębna. Każde pole, przez które przejedzie, staje się WILD z tym samym mnożnikiem.',
		'Rozszerza się na wygrywającej linii. Mnożnik zwycięzcy zostaje na bębnie.',
		'Tylko w {extra}. Na wygrywającej linii rozszerza się w bęben WILD z mnożnikiem.',
		'W {fg} liczba dodanych obrotów nie jest ograniczona. {sfg} odblokowuje najwyżej {maxSlash} {extra}, które dodają najwyżej {maxExtra} obrotów.',
		'W {fg} uruchomionym z menu funkcji samochody wyścigowe i {duel} wypadają częściej niż w uruchomionym symbolami Scatter.',
		'Mnożniki samochodów wyścigowych i {extra} przyjmują tylko te wartości: {multList}.',
		'Od {hiLapOrd} {extra} w jednej funkcji ({hiKills} lub więcej symboli {extra}) mnożniki przyjmują tylko te wartości: {hiList}.',
		'Mnożniki {duel} przyjmują tylko te wartości: {duelList}.',
	],
	fi: [
		'WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei pysähdy keloille, vaan sen luovat vain {car}, {duel} ja {extra}. Viisi WILDiä linjalla antaa {w5}×.',
		'Kun kilpa-auto pysähtyy, se ajaa aina suoraan alas pysähtymisruudustaan kelan alareunaan asti. Jokainen ruutu, jonka yli se ajaa, pysähtymisruutu mukaan lukien, muuttuu WILDiksi ja saa saman kertoimen väliltä ×{multMin}–×{multMax}. Pysähtymisruudun yläpuoliset ruudut eivät muutu. Kelalle pysähtyy enintään yksi kilpa-auto ja yhdellä pyöräytyksellä enintään {maxCars}.',
		'Kun {duel} -symboli pysähtyy kelalle, joka on osa voittolinjaa, se laajenee koko kelalle, ja kaksi kuljettajaa kohtaavat toisensa, toinen toisen yläpuolella. Kumpikin näyttää kertoimen väliltä ×{duelMultMin}–×{multMax}; voittajan kerroin jää kelalle. Koko laajentunut kela on WILD. {duel} -symboli, joka ei voi olla osa voittolinjaa, ei laajene. Häviäjän kerrointa ei käytetä.',
		'Kertoimet',
		'Linjan tulos kerrotaan sen voittoyhdistelmän sisältämillä kertoimilla. Kilpa-auton kerroin lasketaan vain, jos yhdistelmään kuuluu ruutu, jonka yli auto ajoi; laajentunut {duel} -kela tai {extra} -kela lasketaan jokaiselle yhdistelmälle, joka ulottuu siihen. Jos yhdistelmässä on useita kertoimia, ne lasketaan ensin yhteen. Yhdellä pyöräytyksellä näkyy vain yhtä erikoissymbolityyppiä (kilpa-auto, {duel} tai Scatter), enintään yksi kelaa kohti.',
		'{sc} Scatteria antaa {fg} -ominaisuuden ja {fs} ilmaiskierrosta. {ssc} Scatteria antaa {sfg} -ominaisuuden ja {fs} ilmaiskierrosta. Scatterilla ei ole omaa voittoa.',
		'{fs} ilmaiskierrosta. Kilpa-autot pysähtyvät useammin ja ajavat keskimäärin pidemmälle, ja {car} ja {duel} kantavat suurempia kertoimia. {sc2} Scatteria ilmaiskierroksella lisää {re2} kierrosta, {sc3} Scatteria lisää {re3}.',
		'{fs} ilmaiskierrosta ilman {duel} -symbolia ja Scatteria. Jokainen ruutu, jonka yli kilpa-auto ajaa, täyttää yhden kierrosmittarin paikan. Joka {step}. paikka avaa {extra} -kierroksen ja lisää {plus} kierrosta.',
		'{extra} on lisäkierros, joka ei kuluta ilmaiskierrosta. Vain {extra} -symboleja pysähtyy; jokainen, joka voi olla osa voittolinjaa, laajenee WILD-kelaksi, jolla on kerroin väliltä ×{multMin}–×{multMax}. Ensimmäisellä {extra} -kierroksella tulee {kills} {extra} -symbolia ja jokaisella seuraavalla yksi enemmän, enintään {maxKills}. Yhdessä ominaisuudessa voi avata enintään {maxSlash} {extra} -kierrosta.',
		'Yksi pyöräytys, jossa on {buyCars} taattua kilpa-autoa, joista jokainen ajaa vähintään {buyCarCells} ruutua.',
		'Yksi pyöräytys, jossa on {buyDuels} taattua {duel} -symbolia.',
		'Kultakin linjalta huomioidaan vain suurin tulos. Suurin kokonaisvoitto: {max}×.',
		'Kilpa-auto ajaa kelan alareunaan asti. Jokainen ruutu, jonka yli se ajaa, muuttuu WILDiksi samalla kertoimella.',
		'Laajenee voittolinjalla. Voittajan kerroin jää kelalle.',
		'Vain {extra} -kierroksella. Laajenee voittolinjalla kertoimelliseksi WILD-kelaksi.',
		'{fg} -ominaisuudessa lisäkierrosten määrää ei ole rajoitettu. {sfg} avaa enintään {maxSlash} {extra} -kierrosta, jotka lisäävät enintään {maxExtra} kierrosta.',
		'Ominaisuusvalikosta aloitetussa {fg} -ominaisuudessa kilpa-autot ja {duel} -symbolit pysähtyvät useammin kuin Scatterien käynnistämässä.',
		'Kilpa-autojen ja {extra} -kierrosten kertoimet voivat olla vain näitä: {multList}.',
		'Yhden ominaisuuden {hiLapOrd} {extra} -kierroksesta alkaen (vähintään {hiKills} {extra} -symbolia) kertoimet voivat olla vain näitä: {hiList}.',
		'{duel} -symbolien kertoimet voivat olla vain näitä: {duelList}.',
	],
	hi: [
		'WILD, Scatter को छोड़कर हर प्रतीक की जगह लेता है। WILD रीलों पर नहीं आता: यह केवल {car}, {duel} और {extra} से बनता है। एक लाइन पर पाँच WILD {w5}× देते हैं।',
		'रेसिंग कार आने पर वह हमेशा अपने रुकने वाले खाने से सीधे नीचे अपनी रील के तल तक जाती है। जिस हर खाने से वह गुज़रती है, रुकने वाले खाने समेत, वह WILD बन जाता है और ×{multMin} से ×{multMax} तक का एक ही गुणक रखता है। रुकने वाले खाने के ऊपर के खाने नहीं बदलते। एक रील पर अधिकतम एक रेसिंग कार और एक स्पिन में अधिकतम {maxCars} आती हैं।',
		'जब {duel} प्रतीक ऐसी रील पर आता है जो जीतने वाली लाइन का हिस्सा है, तो वह पूरी रील पर फैल जाता है और दोनों ड्राइवर ऊपर-नीचे आमने-सामने होते हैं। दोनों ×{duelMultMin} से ×{multMax} तक का गुणक दिखाते हैं; जीतने वाले ड्राइवर का गुणक रील पर रहता है। फैली हुई पूरी रील WILD होती है। जो {duel} प्रतीक जीतने वाली लाइन का हिस्सा नहीं बन सकता, वह नहीं फैलता। हारने वाले ड्राइवर का गुणक लागू नहीं होता।',
		'गुणक',
		'लाइन का परिणाम उसके जीतने वाले संयोजन के भीतर के गुणकों से गुणा होता है। रेसिंग कार का गुणक तभी गिना जाता है जब संयोजन में वह खाना हो जिससे कार गुज़री; फैली हुई {duel} या {extra} रील उस तक पहुँचने वाले हर संयोजन के लिए गिनी जाती है। संयोजन में एक से अधिक गुणक हों तो उन्हें पहले जोड़ा जाता है। एक स्पिन में केवल एक तरह का विशेष प्रतीक (रेसिंग कार, {duel} या Scatter) आता है, प्रति रील अधिकतम एक।',
		'{sc} Scatter पर {fs} फ़्री स्पिन वाला {fg} मिलता है। {ssc} Scatter पर {fs} फ़्री स्पिन वाला {sfg} मिलता है। Scatter का अपना कोई इनाम नहीं है।',
		'{fs} फ़्री स्पिन। रेसिंग कारें अधिक बार आती हैं और औसतन अधिक दूर जाती हैं, और {car} व {duel} के गुणक ऊँचे होते हैं। फ़्री स्पिन में {sc2} Scatter {re2} स्पिन और {sc3} Scatter {re3} स्पिन जोड़ते हैं।',
		'{duel} और Scatter के बिना {fs} फ़्री स्पिन। रेसिंग कार जिस हर खाने से गुज़रती है, वह लैप मीटर का एक हिस्सा भरता है। हर {step} हिस्सों पर एक {extra} खुलता है और {plus} स्पिन जुड़ते हैं।',
		'{extra} एक अतिरिक्त स्पिन है जो फ़्री स्पिन खर्च नहीं करता। केवल {extra} प्रतीक आते हैं; जो प्रतीक जीतने वाली लाइन का हिस्सा बन सकता है, वह ×{multMin} से ×{multMax} तक के गुणक वाली WILD रील बन जाता है। पहले {extra} में {kills} {extra} प्रतीक आते हैं और हर अगले में एक अधिक, अधिकतम {maxKills}। एक फ़ीचर में अधिकतम {maxSlash} {extra} खुल सकते हैं।',
		'एक स्पिन जिसमें {buyCars} रेसिंग कारें पक्की हैं, और हर कार कम से कम {buyCarCells} खाने चलती है।',
		'एक स्पिन जिसमें {buyDuels} {duel} प्रतीक पक्के हैं।',
		'हर लाइन पर केवल सबसे ऊँचा परिणाम गिना जाता है। अधिकतम कुल इनाम: {max}×।',
		'रेसिंग कार अपनी रील के तल तक जाती है। जिस हर खाने से वह गुज़रती है, वह एक ही गुणक वाला WILD बन जाता है।',
		'जीतने वाली लाइन पर फैलता है। जीतने वाली कार का गुणक रील पर रहता है।',
		'केवल {extra} में। जीतने वाली लाइन पर गुणक वाली WILD रील बन जाता है।',
		'{fg} में जुड़ने वाले स्पिन की कोई सीमा नहीं है। {sfg} अधिकतम {maxSlash} {extra} खोलता है, जो अधिकतम {maxExtra} स्पिन जोड़ते हैं।',
		'फ़ीचर मेनू से शुरू किए गए {fg} में रेसिंग कारें और {duel}, Scatter से शुरू हुए {fg} की तुलना में अधिक बार आते हैं।',
		'रेसिंग कार और {extra} के गुणक केवल ये हो सकते हैं: {multList}।',
		'एक फ़ीचर में {hiLapOrd} {extra} से आगे ({hiKills} या अधिक {extra} प्रतीक) गुणक केवल ये हो सकते हैं: {hiList}।',
		'{duel} के गुणक केवल ये हो सकते हैं: {duelList}।',
	],
	ar: [
		'WILD يحل محل كل الرموز ما عدا Scatter. لا يظهر WILD من البكرات، بل ينشأ فقط عن طريق {car} و {duel} و {extra}. خمسة رموز WILD على خط واحد تمنح {w5}×.',
		'عند ظهور سيارة السباق تنطلق دائمًا مباشرة إلى الأسفل من خانة توقفها حتى أسفل بكرتها. كل خانة تمر بها، بما فيها خانة التوقف، تصبح WILD وتحمل المضاعف نفسه من ×{multMin} إلى ×{multMax}. لا تتغير الخانات الواقعة فوق خانة التوقف. تظهر سيارة سباق واحدة على الأكثر في كل بكرة، و{maxCars} على الأكثر في كل دورة.',
		'عند ظهور رمز {duel} على بكرة تشارك في خط رابح يتمدد ليملأ بكرته كاملة، ويتواجه السائقان أحدهما فوق الآخر. يعرض كل منهما مضاعفًا من ×{duelMultMin} إلى ×{multMax}، ويبقى مضاعف السائق الفائز على البكرة. البكرة المتمددة كلها WILD. رمز {duel} الذي لا يمكنه المشاركة في خط رابح لا يتمدد. مضاعف السائق الخاسر لا يُطبَّق.',
		'المضاعفات',
		'تُضرب نتيجة الخط في المضاعفات الموجودة داخل تركيبته الرابحة. لا يُحتسب مضاعف سيارة السباق إلا إذا شملت التركيبة خانة مرت بها السيارة؛ أما بكرة {duel} أو {extra} المتمددة فتُحتسب لكل تركيبة تصل إليها. إذا شملت التركيبة أكثر من مضاعف تُجمع المضاعفات أولًا. يظهر في كل دورة نوع واحد فقط من الرموز الخاصة (سيارة السباق أو {duel} أو Scatter)، وبحد أقصى رمز واحد لكل بكرة.',
		'{sc} رموز Scatter تمنح {fg} مع {fs} دورات مجانية. {ssc} رموز Scatter تمنح {sfg} مع {fs} دورات مجانية. ليس لرمز Scatter جائزة خاصة به.',
		'{fs} دورات مجانية. تظهر سيارات السباق أكثر وتقطع في المتوسط مسافة أطول، ويحمل {car} و {duel} مضاعفات أعلى. {sc2} من رموز Scatter في دورة مجانية تضيف {re2} دورات، و{sc3} منها تضيف {re3} دورات.',
		'{fs} دورات مجانية بلا {duel} ولا Scatter. كل خانة تمر بها سيارة السباق تملأ قسمًا واحدًا في عدّاد اللفات. كل {step} أقسام تفتح {extra} وتضيف {plus} دورات.',
		'{extra} دورة إضافية لا تستهلك دورة مجانية. تظهر رموز {extra} فقط، وكل رمز منها يمكنه المشاركة في خط رابح يتمدد إلى بكرة WILD بمضاعف من ×{multMin} إلى ×{multMax}. في أول {extra} يظهر {kills} من رموز {extra}، وفي كل مرة لاحقة رمز إضافي، بحد أقصى {maxKills}. يمكن فتح {maxSlash} من {extra} على الأكثر في الميزة الواحدة.',
		'دورة واحدة مع {buyCars} من سيارات السباق مضمونة، تقطع كل منها {buyCarCells} خانات على الأقل.',
		'دورة واحدة مع {buyDuels} من رموز {duel} مضمونة.',
		'تُحتسب أعلى نتيجة فقط في كل خط. الحد الأقصى للجائزة الإجمالية: {max}×.',
		'تنطلق سيارة السباق حتى أسفل بكرتها، وكل خانة تمر بها تصبح WILD بالمضاعف نفسه.',
		'يتمدد على خط رابح. يبقى مضاعف السائق الفائز على البكرة.',
		'في {extra} فقط. يتمدد على خط رابح إلى بكرة WILD بمضاعف.',
		'لا حدّ لعدد الدورات المضافة في {fg}. يفتح {sfg} {maxSlash} من {extra} على الأكثر، وتضيف {maxExtra} دورات على الأكثر.',
		'في {fg} الذي يبدأ من قائمة الميزات تظهر سيارات السباق و {duel} أكثر مما في الذي تُفعِّله رموز Scatter.',
		'مضاعفات سيارة السباق و {extra} لا تكون إلا بهذه القيم: {multList}.',
		'ابتداءً من {extra} {hiLapOrd} في الميزة الواحدة ({hiKills} من رموز {extra} أو أكثر)، لا تكون المضاعفات إلا بهذه القيم: {hiList}.',
		'مضاعفات {duel} لا تكون إلا بهذه القيم: {duelList}.',
	],
};

/**
 * "The n-th" as each language's slot 18 needs it in front of {extra} (n = featureTextVars hiLap, from
 * FEATURE_RULES; never typed into the copy). The form is tied to that sentence's grammar: es / pt
 * feminine (la / da …ª, their {extra} is "una"), fr masculine (du …e, "un {extra}"), ru genitive after
 * "начиная с", hi oblique before "से", ar "number n" after the name, zh / ja / ko counters.
 */
const lapOrdinal = (lang: RulesLang, n: number): string => {
	switch (lang) {
		case 'en': {
			const tens = n % 100;
			const suffix = tens >= 11 && tens <= 13 ? 'th' : (['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
			return `${n}${suffix}`;
		}
		case 'zh':
			return `第 ${n} 次`;
		case 'ja':
			return `${n}回目`;
		case 'ko':
			return `${n}번째`;
		case 'de':
		case 'fi':
		case 'tr':
		case 'pl':
			return `${n}.`;
		case 'fr':
			return n === 1 ? '1er' : `${n}e`;
		case 'es':
		case 'pt':
			return `${n}.ª`;
		case 'id':
			return `ke-${n}`;
		case 'vi':
			return `thứ ${n}`;
		case 'ru':
			return `${n}-го`;
		case 'hi':
			return ['पहले', 'दूसरे', 'तीसरे', 'चौथे', 'पाँचवें'][n - 1] ?? `${n}वें`;
		case 'ar':
			return `رقم ${n}`;
		default:
			return String(n);
	}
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
		maxExtra: base.maxSlash * base.plus,
		// the exact sets, never a range ("×2 to ×200" read as if ×3 or ×12 could land)
		multList: multiplierList(key, FEATURE_RULES.multipliers),
		hiList: multiplierList(key, FEATURE_RULES.killHi.multipliers),
		duelList: multiplierList(key, FEATURE_RULES.duelMultipliers),
		hiLapOrd: lapOrdinal(key, base.hiLap),
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	const N = FEATURE_NAMES;
	return {
		wild: t[0],
		sections: [
			{ title: N.car, body: [t[1]] },
			{ title: N.duel, body: [t[2], t[19]] },
			{ title: t[3], body: [t[4], t[17]] },
			{ title: N.fg, body: [t[5], t[6]] },
			{ title: N.sfg, body: [t[7]] },
			{ title: N.extra, body: [t[8], t[18]] },
		],
		scatter: () => t[5],
		// CJK sentences run on without a space after 。
		tiers: [`${t[6]}${key === 'zh' || key === 'ja' ? '' : ' '}${t[16]}`, t[7], t[9], t[10]],
		limits: t[15],
		special: { CAR: t[12], VS: t[13], KILL: t[14] },
		symbols: {
			...SYMBOL_NAMES[key],
			L1: 'A', L2: 'K', L3: 'Q', L4: 'J',
			W: 'WILD', VS: N.duel, KILL: N.extra,
		},
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][11].replace('{max}', max)),
	};
};

