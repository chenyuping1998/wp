import config from './config';
import { FEATURE_NAMES, FEATURE_RULES, featureTextVars, multiplierList } from './featureRules';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * This game's own sentences for the rules page, the pay table and the feature
 * cards, in every UI language. Every figure is a {placeholder} filled from
 * config.ts or featureRules.ts (featureTextVars), so a math change never needs
 * a hunt through sixteen languages. Feature names ({car} DASH STRIKE, {duel}
 * BOSS BATTLE, {extra} CHEST SPIN, {fg} DEEP DUNGEON, {sfg} BOSS LAIR;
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
	/** one line per feature card: DEEP DUNGEON, BOSS LAIR, DASH STRIKE spin, BOSS BATTLE spin */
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
// spark plug, the red racing car, the trophy (Hairpin; Loot Knight renamed them, see below). The four low symbols are lettered tags,
// and the two feature symbols (VS, KILL) carry their feature's English name in every
// language ({duel}, {extra}).
// Loot Knight 12-05: the four low symbols are gems (ruby, sapphire, emerald, amethyst — the
// colours drawn in build_loot_knight_art.py symbols()), no longer Hairpin's lettered tags.
const GEM_NAMES: Record<RulesLang, Record<'L1' | 'L2' | 'L3' | 'L4', string>> = {
	en: { L1: 'Ruby', L2: 'Sapphire', L3: 'Emerald', L4: 'Amethyst' },
	de: { L1: 'Rubin', L2: 'Saphir', L3: 'Smaragd', L4: 'Amethyst' },
	es: { L1: 'Rubí', L2: 'Zafiro', L3: 'Esmeralda', L4: 'Amatista' },
	fr: { L1: 'Rubis', L2: 'Saphir', L3: 'Émeraude', L4: 'Améthyste' },
	pt: { L1: 'Rubi', L2: 'Safira', L3: 'Esmeralda', L4: 'Ametista' },
	pl: { L1: 'Rubin', L2: 'Szafir', L3: 'Szmaragd', L4: 'Ametyst' },
	ru: { L1: 'Рубин', L2: 'Сапфир', L3: 'Изумруд', L4: 'Аметист' },
	tr: { L1: 'Yakut', L2: 'Safir', L3: 'Zümrüt', L4: 'Ametist' },
	fi: { L1: 'Rubiini', L2: 'Safiiri', L3: 'Smaragdi', L4: 'Ametisti' },
	id: { L1: 'Rubi', L2: 'Safir', L3: 'Zamrud', L4: 'Kecubung' },
	vi: { L1: 'Hồng ngọc', L2: 'Lam ngọc', L3: 'Lục bảo', L4: 'Thạch anh tím' },
	ja: { L1: 'ルビー', L2: 'サファイア', L3: 'エメラルド', L4: 'アメジスト' },
	ko: { L1: '루비', L2: '사파이어', L3: '에메랄드', L4: '자수정' },
	zh: { L1: '紅寶石', L2: '藍寶石', L3: '綠寶石', L4: '紫水晶' },
	ar: { L1: 'ياقوت أحمر', L2: 'ياقوت أزرق', L3: 'زمرد', L4: 'جمشت' },
	hi: { L1: 'माणिक', L2: 'नीलम', L3: 'पन्ना', L4: 'जमुनिया' },
};

const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: 'Legendary Sword', H2: 'Knight Helmet', H3: 'Spellbook', H4: 'Red Potion', H5: 'Coin Pouch', CAR: 'Dash Knight', S: 'Dungeon Gate — Scatter' },
	zh: { H1: '傳說之劍', H2: '騎士頭盔', H3: '魔法書', H4: '紅藥水', H5: '金幣袋', CAR: '衝刺騎士', S: '地城入口 — Scatter' },
	de: { H1: 'Legendäres Schwert', H2: 'Ritterhelm', H3: 'Zauberbuch', H4: 'Roter Trank', H5: 'Münzbeutel', CAR: 'Sturmritter', S: 'Verlies-Tor — Scatter' },
	fr: { H1: 'Épée légendaire', H2: 'Heaume de chevalier', H3: 'Grimoire', H4: 'Potion rouge', H5: 'Bourse', CAR: 'Chevalier de charge', S: 'Porte du donjon — Scatter' },
	es: { H1: 'Espada legendaria', H2: 'Yelmo de caballero', H3: 'Libro de hechizos', H4: 'Poción roja', H5: 'Bolsa de monedas', CAR: 'Caballero de carga', S: 'Puerta de la mazmorra — Scatter' },
	pt: { H1: 'Espada lendária', H2: 'Elmo de cavaleiro', H3: 'Grimório', H4: 'Poção vermelha', H5: 'Bolsa de moedas', CAR: 'Cavaleiro de investida', S: 'Portão da masmorra — Scatter' },
	ja: { H1: '伝説の剣', H2: '騎士の兜', H3: '魔導書', H4: '赤いポーション', H5: '金貨袋', CAR: '突撃騎士', S: 'ダンジョンの門 — Scatter' },
	ko: { H1: '전설의 검', H2: '기사 투구', H3: '마법서', H4: '붉은 물약', H5: '동전 주머니', CAR: '돌격 기사', S: '던전 문 — Scatter' },
	id: { H1: 'Pedang legendaris', H2: 'Helm ksatria', H3: 'Buku mantra', H4: 'Ramuan merah', H5: 'Kantong koin', CAR: 'Ksatria penerjang', S: 'Gerbang ruang bawah tanah — Scatter' },
	vi: { H1: 'Thanh kiếm huyền thoại', H2: 'Mũ giáp hiệp sĩ', H3: 'Sách phép', H4: 'Bình thuốc đỏ', H5: 'Túi tiền', CAR: 'Hiệp sĩ xung kích', S: 'Cổng hầm ngục — Scatter' },
	tr: { H1: 'Efsanevi kılıç', H2: 'Şövalye miğferi', H3: 'Büyü kitabı', H4: 'Kırmızı iksir', H5: 'Para kesesi', CAR: 'Hücum şövalyesi', S: 'Zindan kapısı — Scatter' },
	ru: { H1: 'Легендарный меч', H2: 'Рыцарский шлем', H3: 'Книга заклинаний', H4: 'Красное зелье', H5: 'Кошель монет', CAR: 'Рыцарь-рывок', S: 'Врата подземелья — Scatter' },
	pl: { H1: 'Legendarny miecz', H2: 'Hełm rycerza', H3: 'Księga zaklęć', H4: 'Czerwona mikstura', H5: 'Sakiewka', CAR: 'Rycerz szarży', S: 'Brama lochu — Scatter' },
	fi: { H1: 'Legendaarinen miekka', H2: 'Ritarin kypärä', H3: 'Loitsukirja', H4: 'Punainen juoma', H5: 'Rahapussi', CAR: 'Rynnäkköritari', S: 'Tyrmän portti – Scatter' },
	hi: { H1: 'पौराणिक तलवार', H2: 'शूरवीर का शिरस्त्राण', H3: 'जादू की किताब', H4: 'लाल औषधि', H5: 'सिक्कों की थैली', CAR: 'धावा शूरवीर', S: 'तहख़ाने का द्वार — Scatter' },
	ar: { H1: 'السيف الأسطوري', H2: 'خوذة الفارس', H3: 'كتاب التعاويذ', H4: 'الجرعة الحمراء', H5: 'صرّة النقود', CAR: 'فارس الاندفاع', S: 'بوابة الزنزانة — Scatter' },
};

/**
 * Per language, in this order ({car} DASH STRIKE, {duel} BOSS BATTLE,
 * {extra} CHEST SPIN, {fg} DEEP DUNGEON, {sfg} BOSS LAIR — featureRules FEATURE_NAMES):
 *  0 WILD                 1 {car} (Dash Knight)   2 {duel}              3 title of the multiplier section
 *  4 multipliers          5 Scatter              6 {fg}                7 {sfg}
 *  8 {extra}              9 {car} buy card      10 {duel} buy card    11 pay-table foot
 * 12 Dash Knight short   13 {duel} short        14 {extra} short (KILL)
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
		'When a Dash Knight lands, the knight dashes to the bottom of that reel. The landing cell and every cell below become WILD and share one multiplier from ×{multMin} to ×{multMax}. The cells above stay in place. Up to one Dash Knight can land per reel, with a maximum of {maxCars} per spin.',
		'When {duel} is part of a winning line, it expands into a WILD reel and the knight faces the boss. Each shows a multiplier from ×{duelMultMin} to ×{multMax}. The winner’s multiplier applies to the reel.',
		'Multipliers',
		'Line results use the multipliers in their winning combinations. A Dash Knight multiplier applies to the WILD tiles created by that knight. An expanded {duel} or {extra} applies to the entire reel. Add the applicable multipliers together before multiplying the line result. A spin shows up to one kind of special symbol (Dash Knight, {duel} or Scatter), with up to one per reel.',
		'{sc} Scatters award {fg} with {fs} free spins. {ssc} Scatters award {sfg} with {fs} free spins. Scatter has no award of its own.',
		'{fs} free spins. Dash Knights appear more often and dash farther on average. {car} and {duel} can draw stronger multipliers. {sc2} Scatters add {re2} spins and {sc3} Scatters add {re3} spins.',
		'{fs} free spins. Dash Knights are the feature symbols in these spins. Every tile they cover adds a key. Collect {step} keys to unlock a {extra} and add {plus} free spins.',
		'An {extra} is an additional spin that does not use up a free spin. Only {extra} symbols land, and each one that can take part in a winning line expands into a WILD reel with a multiplier from ×{multMin} to ×{multMax}. The first {extra} lands {kills} {extra} symbols and each later one lands one more, up to {maxKills}. At most {maxSlash} {extra}s can be unlocked in one feature.',
		'One spin with {buyCars} guaranteed Dash Knights, each covering at least {buyCarCells} cells.',
		'One spin with {buyDuels} guaranteed {duel} symbols.',
		'Only the highest result on each line counts. Maximum total award: {max}×.',
		'The Dash Knight dashes to the bottom of its reel and leaves WILD tiles with one shared multiplier.',
		'Expands on a winning line. The winner’s multiplier stays on the reel.',
		'{extra} only. Expands on a winning line into a WILD reel with a multiplier.',
		'{fg} has no limit on added spins. {sfg} can unlock at most {maxSlash} {extra}s, which add at most {maxExtra} spins.',
		'A {fg} entered from the feature menu lands Dash Knights and {duel} symbols more often than one triggered by Scatters.',
		'Dash Knight and {extra} multipliers can be: {multList}.',
		'From the {hiLapOrd} {extra} in a feature onward ({hiKills} or more {extra} symbols), the multipliers are limited to these values: {hiList}.',
		'{duel} multipliers come only in these values: {duelList}.',
	],
	zh: [
		'WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由 {car}、{duel} 與 {extra} 產生。一條線 5 個 WILD 獎勵 {w5} 倍。',
		'騎士從落點往下衝到該輪最底。落地格與經過的格子都變成 WILD，共用一個 ×{multMin} 至 ×{multMax} 的倍數。落地格上方的符號維持原位。每輪最多一位衝刺騎士，每轉最多 {maxCars} 位。',
		'{duel} 符號參與得分線時展開成整輪 WILD，騎士與魔王上下對峙，各自亮出 ×{duelMultMin} 至 ×{multMax} 的倍數。勝方的倍數套用到整輪。',
		'倍數',
		'每條線依該得分組合內的倍數計算。衝刺騎士的倍數適用於衝刺鋪出的 WILD 格，展開的 {duel} 或 {extra} 倍數適用於整輪。同一條線含多個倍數時，先加總倍數，再乘上該線得分。每轉最多出現一種特殊符號（衝刺騎士、{duel} 或 Scatter），每輪最多一個。',
		'{sc} 個 Scatter 進入 {fg}，獲得 {fs} 局免費遊戲；{ssc} 個 Scatter 進入 {sfg}，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。',
		'{fs} 局免費遊戲。衝刺騎士更常出現，平均衝得更遠。{car} 與 {duel} 更容易出現高倍數。出現 {sc2} 個 Scatter 加 {re2} 局，{sc3} 個加 {re3} 局。',
		'{fs} 局免費遊戲，期間由衝刺騎士收集鑰匙。每經過一格收集一把，集滿 {step} 把鑰匙解鎖一次 {extra}，並加 {plus} 局。',
		'{extra} 是不佔用免費局數的額外一轉，只會出現 {extra} 符號；其中能連成得分線的，各自展開成帶有 ×{multMin} 至 ×{multMax} 倍數的 WILD 整輪。第一次 {extra} 出現 {kills} 個 {extra} 符號，之後每次多一個，最多 {maxKills} 個。一場最多解鎖 {maxSlash} 次 {extra}。',
		'一轉保證出現 {buyCars} 位衝刺騎士，每位至少鋪出 {buyCarCells} 格 WILD。',
		'一轉，保證出現 {buyDuels} 個 {duel} 符號。',
		'每條線只取最高獎金，整局累計最高 {max} 倍。',
		'騎士衝到該輪最底，沿路鋪出共用倍數的 WILD 地磚。',
		'在得分線上展開，勝方的倍數留在該輪。',
		'只在 {extra} 出現，在得分線上展開成帶倍數的 WILD 整輪。',
		'{fg} 的加局沒有上限。{sfg} 最多解鎖 {maxSlash} 次 {extra}，最多加 {maxExtra} 局。',
		'從功能選單進入的 {fg}，衝刺騎士與 {duel} 出現得比由 Scatter 觸發的更頻繁。',
		'衝刺騎士與 {extra} 的倍數：{multList}。',
		'每場從{hiLapOrd} {extra} 起（{hiKills} 個或更多 {extra} 符號），倍數只會是以下這些值：{hiList}。',
		'{duel} 的倍數只有以下這些值：{duelList}。',
	],
	de: [
		'WILD ersetzt alle Symbole außer Scatter. WILD landet nicht auf den Walzen, sondern entsteht nur durch {car}, {duel} und {extra}. Fünf WILD auf einer Linie zahlen {w5}×.',
		'Landet ein Sturmritter, stürmt er bis ans untere Ende seiner Walze. Das Landefeld und jedes Feld darunter werden WILD und teilen einen Multiplikator von ×{multMin} bis ×{multMax}. Die Felder darüber bleiben unverändert. Pro Walze landet höchstens ein Sturmritter, pro Dreh höchstens {maxCars}.',
		'Ist {duel} Teil einer Gewinnlinie, dehnt es sich zu einer WILD-Walze aus und der Ritter stellt sich dem Boss. Beide zeigen einen Multiplikator von ×{duelMultMin} bis ×{multMax}. Der Multiplikator des Siegers gilt für die Walze.',
		'Multiplikatoren',
		'Linienergebnisse verwenden die Multiplikatoren in ihrer Gewinnkombination. Der Multiplikator eines Sturmritters gilt für die WILD-Felder, die dieser Ritter erzeugt. Eine ausgedehnte {duel}- oder {extra}-Walze gilt für die ganze Walze. Die zutreffenden Multiplikatoren werden addiert, bevor das Linienergebnis multipliziert wird. Pro Dreh erscheint höchstens eine Art Spezialsymbol (Sturmritter, {duel} oder Scatter), höchstens eines pro Walze.',
		'{sc} Scatter lösen {fg} mit {fs} Freispielen aus. {ssc} Scatter lösen {sfg} mit {fs} Freispielen aus. Scatter zahlt selbst nichts.',
		'{fs} Freispiele. Sturmritter erscheinen häufiger und stürmen im Schnitt weiter. {car} und {duel} können höhere Multiplikatoren ziehen. {sc2} Scatter geben {re2} weitere Spiele, {sc3} Scatter {re3}.',
		'{fs} Freispiele. In diesen Spielen sind Sturmritter die Feature-Symbole. Jedes Feld, das sie bedecken, bringt einen Schlüssel. {step} Schlüssel schalten eine {extra} frei und geben {plus} weitere Freispiele.',
		'Eine {extra} ist ein zusätzlicher Dreh, der kein Freispiel verbraucht. Es landen nur {extra}-Symbole; jedes, das an einer Gewinnlinie teilnehmen kann, dehnt sich zu einer WILD-Walze mit einem Multiplikator von ×{multMin} bis ×{multMax} aus. Die erste {extra} bringt {kills} {extra}-Symbole, jede weitere eines mehr, bis zu {maxKills}. Pro Feature lassen sich höchstens {maxSlash} {extra} freischalten.',
		'Ein Dreh mit {buyCars} garantierten Sturmrittern, die je mindestens {buyCarCells} Felder bedecken.',
		'Ein Dreh mit {buyDuels} garantierten {duel}-Symbolen.',
		'Pro Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.',
		'Der Sturmritter stürmt bis ans Ende seiner Walze und hinterlässt WILD-Felder mit einem gemeinsamen Multiplikator.',
		'Dehnt sich auf einer Gewinnlinie aus. Der Multiplikator des Siegers bleibt auf der Walze.',
		'Nur in der {extra}. Dehnt sich auf einer Gewinnlinie zu einer WILD-Walze mit Multiplikator aus.',
		'{fg} hat keine Grenze für zusätzliche Spiele. {sfg} kann höchstens {maxSlash} {extra} freischalten, die höchstens {maxExtra} Spiele hinzufügen.',
		'Ein über das Feature-Menü gestartetes {fg} bringt Sturmritter und {duel}-Symbole häufiger als eines, das durch Scatter ausgelöst wird.',
		'Multiplikatoren von Sturmrittern und {extra}: {multList}.',
		'Ab der {hiLapOrd} {extra} eines Features ({hiKills} oder mehr {extra}-Symbole) gibt es nur diese Multiplikatoren: {hiList}.',
		'Multiplikatoren von {duel} gibt es nur in diesen Werten: {duelList}.',
	],
	fr: [
		'WILD remplace tous les symboles sauf Scatter. WILD n’apparaît pas sur les rouleaux : il est posé par {car}, {duel} et {extra}. Cinq WILD sur une ligne paient {w5}×.',
		'Quand un Chevalier de charge atterrit, il fonce jusqu’en bas de son rouleau. La case d’arrivée et chaque case en dessous deviennent WILD et partagent un multiplicateur de ×{multMin} à ×{multMax}. Les cases au-dessus ne bougent pas. Un seul Chevalier de charge au plus par rouleau, {maxCars} au plus par tour.',
		'Quand {duel} fait partie d’une ligne gagnante, il s’étend en rouleau WILD et le chevalier affronte le boss. Chacun affiche un multiplicateur de ×{duelMultMin} à ×{multMax}. Le multiplicateur du vainqueur s’applique au rouleau.',
		'Multiplicateurs',
		'Le résultat d’une ligne utilise les multiplicateurs de sa combinaison gagnante. Le multiplicateur d’un Chevalier de charge s’applique aux cases WILD qu’il a créées. Un rouleau {duel} ou {extra} étendu s’applique à tout le rouleau. Les multiplicateurs concernés s’additionnent avant de multiplier le résultat de la ligne. Un tour affiche au plus un type de symbole spécial (Chevalier de charge, {duel} ou Scatter), au plus un par rouleau.',
		'{sc} Scatter donnent {fg} avec {fs} tours gratuits. {ssc} Scatter donnent {sfg} avec {fs} tours gratuits. Scatter ne paie rien par lui-même.',
		'{fs} tours gratuits. Les Chevaliers de charge apparaissent plus souvent et vont plus loin en moyenne. {car} et {duel} peuvent tirer des multiplicateurs plus forts. {sc2} Scatter ajoutent {re2} tours, {sc3} Scatter en ajoutent {re3}.',
		'{fs} tours gratuits. Les Chevaliers de charge sont les symboles spéciaux de ces tours. Chaque case qu’ils couvrent rapporte une clé. {step} clés débloquent un {extra} et ajoutent {plus} tours gratuits.',
		'Un {extra} est un tour supplémentaire qui ne consomme pas de tour gratuit. Seuls des symboles {extra} apparaissent, et chacun qui peut participer à une ligne gagnante s’étend en rouleau WILD avec un multiplicateur de ×{multMin} à ×{multMax}. Le premier {extra} pose {kills} symboles {extra}, chaque suivant un de plus, jusqu’à {maxKills}. Au plus {maxSlash} {extra} peuvent être débloqués par fonction.',
		'Un tour avec {buyCars} Chevaliers de charge garantis, chacun couvrant au moins {buyCarCells} cases.',
		'Un tour avec {buyDuels} symboles {duel} garantis.',
		'Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×.',
		'Le Chevalier de charge fonce jusqu’en bas de son rouleau et laisse des cases WILD avec un multiplicateur commun.',
		'S’étend sur une ligne gagnante. Le multiplicateur du vainqueur reste sur le rouleau.',
		'Seulement dans le {extra}. S’étend sur une ligne gagnante en rouleau WILD avec un multiplicateur.',
		'{fg} n’a pas de limite de tours ajoutés. {sfg} peut débloquer au plus {maxSlash} {extra}, qui ajoutent au plus {maxExtra} tours.',
		'Un {fg} lancé depuis le menu des fonctions pose des Chevaliers de charge et des symboles {duel} plus souvent qu’un {fg} déclenché par les Scatter.',
		'Multiplicateurs des Chevaliers de charge et du {extra} : {multList}.',
		'À partir du {hiLapOrd} {extra} d’une fonction ({hiKills} symboles {extra} ou plus), les multiplicateurs sont limités à ces valeurs : {hiList}.',
		'Les multiplicateurs de {duel} n’existent qu’en ces valeurs : {duelList}.',
	],
	es: [
		'WILD sustituye a todos los símbolos excepto Scatter. WILD no cae de los rodillos: lo colocan {car}, {duel} y {extra}. Cinco WILD en una línea pagan {w5}×.',
		'Cuando cae un Caballero de carga, carga hasta el fondo de su rodillo. La casilla donde cae y todas las de debajo se vuelven WILD y comparten un multiplicador de ×{multMin} a ×{multMax}. Las casillas de arriba no cambian. Cae como máximo un Caballero de carga por rodillo y {maxCars} por tirada.',
		'Cuando {duel} forma parte de una línea ganadora, se expande en un rodillo WILD y el caballero se enfrenta al jefe. Cada uno muestra un multiplicador de ×{duelMultMin} a ×{multMax}. Se aplica al rodillo el multiplicador del vencedor.',
		'Multiplicadores',
		'El resultado de una línea usa los multiplicadores de su combinación ganadora. El multiplicador de un Caballero de carga se aplica a las casillas WILD que creó. Un rodillo {duel} o {extra} expandido se aplica a todo el rodillo. Los multiplicadores aplicables se suman antes de multiplicar el resultado de la línea. En cada tirada aparece como máximo un tipo de símbolo especial (Caballero de carga, {duel} o Scatter), como máximo uno por rodillo.',
		'{sc} Scatter otorgan {fg} con {fs} tiradas gratis. {ssc} Scatter otorgan {sfg} con {fs} tiradas gratis. Scatter no paga por sí solo.',
		'{fs} tiradas gratis. Los Caballeros de carga aparecen más y llegan más lejos de media. {car} y {duel} pueden sacar multiplicadores más altos. {sc2} Scatter añaden {re2} tiradas y {sc3} Scatter añaden {re3}.',
		'{fs} tiradas gratis. En ellas los Caballeros de carga son los símbolos especiales. Cada casilla que cubren suma una llave. {step} llaves desbloquean una {extra} y añaden {plus} tiradas gratis.',
		'Una {extra} es una tirada adicional que no gasta tiradas gratis. Solo caen símbolos {extra}, y cada uno que puede formar parte de una línea ganadora se expande en un rodillo WILD con un multiplicador de ×{multMin} a ×{multMax}. La primera {extra} trae {kills} símbolos {extra} y cada una posterior uno más, hasta {maxKills}. Se pueden desbloquear como máximo {maxSlash} {extra} por función.',
		'Una tirada con {buyCars} Caballeros de carga garantizados, cada uno cubriendo al menos {buyCarCells} casillas.',
		'Una tirada con {buyDuels} símbolos {duel} garantizados.',
		'Solo cuenta el mejor resultado de cada línea. Premio total máximo: {max}×.',
		'El Caballero de carga carga hasta el fondo de su rodillo y deja casillas WILD con un multiplicador compartido.',
		'Se expande en una línea ganadora. El multiplicador del vencedor se queda en el rodillo.',
		'Solo en la {extra}. Se expande en una línea ganadora en un rodillo WILD con multiplicador.',
		'{fg} no tiene límite de tiradas añadidas. {sfg} puede desbloquear como máximo {maxSlash} {extra}, que añaden como máximo {maxExtra} tiradas.',
		'Un {fg} comprado en el menú de funciones trae Caballeros de carga y símbolos {duel} con más frecuencia que uno activado por Scatter.',
		'Multiplicadores de los Caballeros de carga y de la {extra}: {multList}.',
		'A partir de la {hiLapOrd} {extra} de una función ({hiKills} o más símbolos {extra}), los multiplicadores se limitan a estos valores: {hiList}.',
		'Los multiplicadores de {duel} solo tienen estos valores: {duelList}.',
	],
	pt: [
		'WILD substitui todos os símbolos exceto Scatter. WILD não cai dos rolos: é colocado por {car}, {duel} e {extra}. Cinco WILD numa linha pagam {w5}×.',
		'Quando cai um Cavaleiro de investida, ele avança até ao fundo do seu rolo. A casa onde cai e todas as de baixo tornam-se WILD e partilham um multiplicador de ×{multMin} a ×{multMax}. As casas acima não mudam. Cai no máximo um Cavaleiro de investida por rolo e {maxCars} por rodada.',
		'Quando {duel} faz parte de uma linha vencedora, expande-se num rolo WILD e o cavaleiro enfrenta o chefe. Cada um mostra um multiplicador de ×{duelMultMin} a ×{multMax}. Aplica-se ao rolo o multiplicador do vencedor.',
		'Multiplicadores',
		'O resultado de uma linha usa os multiplicadores da sua combinação vencedora. O multiplicador de um Cavaleiro de investida aplica-se às casas WILD que criou. Um rolo {duel} ou {extra} expandido aplica-se ao rolo inteiro. Os multiplicadores aplicáveis somam-se antes de multiplicar o resultado da linha. Cada rodada mostra no máximo um tipo de símbolo especial (Cavaleiro de investida, {duel} ou Scatter), no máximo um por rolo.',
		'{sc} Scatter dão {fg} com {fs} rodadas grátis. {ssc} Scatter dão {sfg} com {fs} rodadas grátis. Scatter não paga sozinho.',
		'{fs} rodadas grátis. Os Cavaleiros de investida aparecem mais e vão mais longe em média. {car} e {duel} podem tirar multiplicadores mais altos. {sc2} Scatter dão mais {re2} rodadas e {sc3} Scatter dão mais {re3}.',
		'{fs} rodadas grátis. Nelas os Cavaleiros de investida são os símbolos especiais. Cada casa que cobrem dá uma chave. {step} chaves desbloqueiam uma {extra} e dão mais {plus} rodadas grátis.',
		'Uma {extra} é uma rodada adicional que não gasta rodadas grátis. Só caem símbolos {extra}, e cada um que pode fazer parte de uma linha vencedora expande-se num rolo WILD com um multiplicador de ×{multMin} a ×{multMax}. A primeira {extra} traz {kills} símbolos {extra} e cada uma seguinte mais um, até {maxKills}. Podem ser desbloqueadas no máximo {maxSlash} {extra} por recurso.',
		'Uma rodada com {buyCars} Cavaleiros de investida garantidos, cada um cobrindo pelo menos {buyCarCells} casas.',
		'Uma rodada com {buyDuels} símbolos {duel} garantidos.',
		'Só conta o melhor resultado de cada linha. Prémio total máximo: {max}×.',
		'O Cavaleiro de investida avança até ao fundo do seu rolo e deixa casas WILD com um multiplicador partilhado.',
		'Expande-se numa linha vencedora. O multiplicador do vencedor fica no rolo.',
		'Só na {extra}. Expande-se numa linha vencedora num rolo WILD com multiplicador.',
		'{fg} não tem limite de rodadas adicionadas. {sfg} pode desbloquear no máximo {maxSlash} {extra}, que adicionam no máximo {maxExtra} rodadas.',
		'Um {fg} comprado no menu de recursos traz Cavaleiros de investida e símbolos {duel} com mais frequência do que um ativado por Scatter.',
		'Multiplicadores dos Cavaleiros de investida e da {extra}: {multList}.',
		'A partir da {hiLapOrd} {extra} de um recurso ({hiKills} ou mais símbolos {extra}), os multiplicadores limitam-se a estes valores: {hiList}.',
		'Os multiplicadores de {duel} só têm estes valores: {duelList}.',
	],
	ja: [
		'WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールから停止せず、{car}、{duel}、{extra}によってのみ置かれます。1ラインにWILD 5個で{w5}倍。',
		'突撃騎士が停止すると、そのリールの一番下まで突進します。停止したマスとその下のすべてのマスがWILDになり、×{multMin}〜×{multMax}の共通倍率を持ちます。上のマスはそのまま残ります。突撃騎士は1リールに最大1体、1スピンに最大{maxCars}体です。',
		'{duel}が当選ラインに含まれると、リール全体のWILDに拡張し、騎士とボスが対決します。それぞれ×{duelMultMin}〜×{multMax}の倍率を示し、勝者の倍率がリールに適用されます。',
		'倍率',
		'ラインの配当は当選組み合わせ内の倍率を使います。突撃騎士の倍率は、その騎士が作ったWILDマスに適用されます。拡張した{duel}や{extra}はリール全体に適用されます。該当する倍率を合算してからラインの配当に掛けます。1スピンに出る特殊シンボルは1種類（突撃騎士、{duel}、Scatter）までで、1リールに1個までです。',
		'Scatter{sc}個で{fg}、フリースピン{fs}回。Scatter{ssc}個で{sfg}、フリースピン{fs}回。Scatter自体に配当はありません。',
		'フリースピン{fs}回。突撃騎士がより多く出現し、平均してより遠くまで突進します。{car}と{duel}はより高い倍率を引くことがあります。Scatter{sc2}個で{re2}回、{sc3}個で{re3}回追加。',
		'フリースピン{fs}回。このスピンでは突撃騎士が特殊シンボルです。騎士が通ったマス1つごとに鍵1本。鍵{step}本で{extra}が解放され、フリースピンが{plus}回追加されます。',
		'{extra}はフリースピンを消費しない追加スピンです。{extra}シンボルのみが停止し、当選ラインに加われるものはそれぞれ×{multMin}〜×{multMax}の倍率付きWILDリールに拡張します。最初の{extra}は{extra}シンボル{kills}個、以降は1個ずつ増え、最大{maxKills}個。1回のフィーチャーで解放できる{extra}は最大{maxSlash}回です。',
		'突撃騎士{buyCars}体が確定し、それぞれ{buyCarCells}マス以上をカバーする1スピン。',
		'{duel}シンボル{buyDuels}個が確定する1スピン。',
		'各ラインは最高配当のみ。合計配当の上限：{max}倍。',
		'突撃騎士がリールの下まで突進し、共通倍率付きのWILDマスを残します。',
		'当選ラインで拡張。勝者の倍率がリールに残ります。',
		'{extra}のみ。当選ラインで倍率付きのWILDリールに拡張します。',
		'{fg}の追加回数に上限はありません。{sfg}で解放できる{extra}は最大{maxSlash}回、追加は最大{maxExtra}回です。',
		'フィーチャーメニューから入った{fg}は、Scatterで発動したものより突撃騎士と{duel}シンボルが多く出現します。',
		'突撃騎士と{extra}の倍率：{multList}。',
		'フィーチャー内の{hiLapOrd}の{extra}から（{extra}シンボル{hiKills}個以上）、倍率は次の値のみ：{hiList}。',
		'{duel}の倍率は次の値のみ：{duelList}。',
	],
	ko: [
		'WILD는 Scatter를 제외한 모든 심볼을 대신합니다. WILD는 릴에서 멈추지 않으며 {car}, {duel}, {extra}로만 생깁니다. 한 라인에 WILD 5개면 {w5}배.',
		'돌격 기사가 멈추면 그 릴의 맨 아래까지 돌진합니다. 멈춘 칸과 그 아래 모든 칸이 WILD가 되어 ×{multMin}~×{multMax}의 공통 배수를 가집니다. 위쪽 칸은 그대로입니다. 돌격 기사는 릴당 최대 1명, 스핀당 최대 {maxCars}명입니다.',
		'{duel}이 당첨 라인에 포함되면 릴 전체 WILD로 확장되고 기사와 보스가 맞섭니다. 각자 ×{duelMultMin}~×{multMax}의 배수를 보여 주며, 승자의 배수가 릴에 적용됩니다.',
		'배수',
		'라인 결과에는 당첨 조합 안의 배수가 적용됩니다. 돌격 기사의 배수는 그 기사가 만든 WILD 칸에 적용됩니다. 확장된 {duel} 또는 {extra}는 릴 전체에 적용됩니다. 해당 배수를 먼저 더한 뒤 라인 결과에 곱합니다. 한 스핀에는 특수 심볼이 한 종류(돌격 기사, {duel}, Scatter)까지, 릴당 하나까지 나옵니다.',
		'Scatter {sc}개면 {fg}, 무료 스핀 {fs}회. Scatter {ssc}개면 {sfg}, 무료 스핀 {fs}회. Scatter 자체에는 당첨금이 없습니다.',
		'무료 스핀 {fs}회. 돌격 기사가 더 자주 나오고 평균적으로 더 멀리 돌진합니다. {car}와 {duel}은 더 높은 배수가 나올 수 있습니다. Scatter {sc2}개는 {re2}회, {sc3}개는 {re3}회 추가.',
		'무료 스핀 {fs}회. 이 스핀에서는 돌격 기사가 특수 심볼입니다. 기사가 덮는 칸마다 열쇠 1개. 열쇠 {step}개로 {extra}이 열리고 무료 스핀 {plus}회가 추가됩니다.',
		'{extra}은 무료 스핀을 쓰지 않는 추가 스핀입니다. {extra} 심볼만 나오며, 당첨 라인에 들어갈 수 있는 심볼은 각각 ×{multMin}~×{multMax} 배수의 WILD 릴로 확장됩니다. 첫 {extra}은 {extra} 심볼 {kills}개, 이후 한 번마다 1개씩 늘어 최대 {maxKills}개입니다. 한 기능에서 최대 {maxSlash}번의 {extra}을 열 수 있습니다.',
		'돌격 기사 {buyCars}명이 보장되고 각각 {buyCarCells}칸 이상을 덮는 1회 스핀.',
		'{duel} 심볼 {buyDuels}개가 보장되는 1회 스핀.',
		'각 라인은 가장 높은 결과만 인정됩니다. 최대 총 당첨금: {max}배.',
		'돌격 기사가 릴 맨 아래까지 돌진하며 공통 배수가 붙은 WILD 칸을 남깁니다.',
		'당첨 라인에서 확장됩니다. 승자의 배수가 릴에 남습니다.',
		'{extra}에서만. 당첨 라인에서 배수가 붙은 WILD 릴로 확장됩니다.',
		'{fg}의 추가 스핀에는 제한이 없습니다. {sfg}은 {extra}을 최대 {maxSlash}번 열 수 있으며 최대 {maxExtra}회가 추가됩니다.',
		'기능 메뉴에서 시작한 {fg}은 Scatter로 시작한 것보다 돌격 기사와 {duel} 심볼이 더 자주 나옵니다.',
		'돌격 기사와 {extra}의 배수: {multList}.',
		'한 기능에서 {hiLapOrd} {extra}부터({extra} 심볼 {hiKills}개 이상) 배수는 다음 값만 나옵니다: {hiList}.',
		'{duel}의 배수는 다음 값만 있습니다: {duelList}.',
	],
	id: [
		'WILD menggantikan semua simbol kecuali Scatter. WILD tidak mendarat dari gulungan; WILD hanya dipasang oleh {car}, {duel}, dan {extra}. Lima WILD dalam satu garis membayar {w5}×.',
		'Saat Ksatria penerjang mendarat, ia menerjang sampai dasar gulungannya. Sel pendaratan dan setiap sel di bawahnya menjadi WILD dan berbagi satu pengali dari ×{multMin} sampai ×{multMax}. Sel di atasnya tetap di tempat. Paling banyak satu Ksatria penerjang per gulungan dan {maxCars} per putaran.',
		'Saat {duel} menjadi bagian dari garis menang, simbol itu meluas menjadi gulungan WILD dan sang ksatria menghadapi bos. Masing-masing menunjukkan pengali dari ×{duelMultMin} sampai ×{multMax}. Pengali pemenang berlaku untuk gulungan itu.',
		'Pengali',
		'Hasil garis memakai pengali dalam kombinasi menangnya. Pengali Ksatria penerjang berlaku untuk sel WILD yang ia buat. {duel} atau {extra} yang meluas berlaku untuk seluruh gulungan. Pengali yang berlaku dijumlahkan dulu sebelum mengalikan hasil garis. Satu putaran menampilkan paling banyak satu jenis simbol khusus (Ksatria penerjang, {duel}, atau Scatter), paling banyak satu per gulungan.',
		'{sc} Scatter memberi {fg} dengan {fs} putaran gratis. {ssc} Scatter memberi {sfg} dengan {fs} putaran gratis. Scatter tidak membayar sendiri.',
		'{fs} putaran gratis. Ksatria penerjang lebih sering muncul dan rata-rata menerjang lebih jauh. {car} dan {duel} bisa mendapat pengali lebih tinggi. {sc2} Scatter menambah {re2} putaran dan {sc3} Scatter menambah {re3}.',
		'{fs} putaran gratis. Dalam putaran ini Ksatria penerjang adalah simbol fitur. Setiap sel yang mereka lalui memberi satu kunci. {step} kunci membuka satu {extra} dan menambah {plus} putaran gratis.',
		'{extra} adalah putaran tambahan yang tidak memakai putaran gratis. Hanya simbol {extra} yang mendarat, dan setiap simbol yang bisa ikut dalam garis menang meluas menjadi gulungan WILD dengan pengali dari ×{multMin} sampai ×{multMax}. {extra} pertama mendaratkan {kills} simbol {extra}, setiap berikutnya satu lebih banyak, sampai {maxKills}. Paling banyak {maxSlash} {extra} dapat dibuka dalam satu fitur.',
		'Satu putaran dengan {buyCars} Ksatria penerjang yang dijamin, masing-masing melalui sedikitnya {buyCarCells} sel.',
		'Satu putaran dengan {buyDuels} simbol {duel} yang dijamin.',
		'Hanya hasil tertinggi di setiap garis yang dihitung. Total kemenangan maksimum: {max}×.',
		'Ksatria penerjang menerjang ke dasar gulungannya dan meninggalkan sel WILD dengan satu pengali bersama.',
		'Meluas pada garis menang. Pengali pemenang tetap di gulungan.',
		'Hanya di {extra}. Meluas pada garis menang menjadi gulungan WILD dengan pengali.',
		'{fg} tidak membatasi putaran tambahan. {sfg} dapat membuka paling banyak {maxSlash} {extra}, yang menambah paling banyak {maxExtra} putaran.',
		'{fg} yang dibeli dari menu fitur mendaratkan Ksatria penerjang dan simbol {duel} lebih sering daripada yang dipicu Scatter.',
		'Pengali Ksatria penerjang dan {extra}: {multList}.',
		'Mulai {extra} {hiLapOrd} dalam satu fitur ({hiKills} simbol {extra} atau lebih), pengali hanya bernilai: {hiList}.',
		'Pengali {duel} hanya bernilai: {duelList}.',
	],
	vi: [
		'WILD thay thế mọi biểu tượng trừ Scatter. WILD không dừng từ guồng quay mà chỉ được tạo bởi {car}, {duel} và {extra}. Năm WILD trên một dòng trả {w5}×.',
		'Khi Hiệp sĩ xung kích dừng lại, hiệp sĩ lao xuống đáy guồng đó. Ô dừng và mọi ô bên dưới thành WILD và dùng chung một hệ số từ ×{multMin} đến ×{multMax}. Các ô phía trên giữ nguyên. Mỗi guồng tối đa một Hiệp sĩ xung kích, mỗi lượt quay tối đa {maxCars}.',
		'Khi {duel} nằm trong một dòng thắng, nó mở rộng thành guồng WILD và hiệp sĩ đối đầu trùm. Mỗi bên hiện một hệ số từ ×{duelMultMin} đến ×{multMax}. Hệ số của bên thắng áp dụng cho guồng.',
		'Hệ số nhân',
		'Kết quả dòng dùng các hệ số trong tổ hợp thắng của nó. Hệ số của Hiệp sĩ xung kích áp dụng cho các ô WILD do hiệp sĩ đó tạo ra. {duel} hoặc {extra} đã mở rộng áp dụng cho cả guồng. Các hệ số áp dụng được cộng lại trước khi nhân kết quả dòng. Mỗi lượt quay có tối đa một loại biểu tượng đặc biệt (Hiệp sĩ xung kích, {duel} hoặc Scatter), mỗi guồng tối đa một.',
		'{sc} Scatter mở {fg} với {fs} vòng quay miễn phí. {ssc} Scatter mở {sfg} với {fs} vòng quay miễn phí. Scatter không tự trả thưởng.',
		'{fs} vòng quay miễn phí. Hiệp sĩ xung kích xuất hiện nhiều hơn và trung bình lao xa hơn. {car} và {duel} có thể có hệ số cao hơn. {sc2} Scatter thêm {re2} vòng, {sc3} Scatter thêm {re3} vòng.',
		'{fs} vòng quay miễn phí. Trong các vòng này Hiệp sĩ xung kích là biểu tượng tính năng. Mỗi ô hiệp sĩ đi qua cho một chìa khóa. {step} chìa khóa mở một {extra} và thêm {plus} vòng quay miễn phí.',
		'{extra} là lượt quay thêm không tốn vòng quay miễn phí. Chỉ biểu tượng {extra} dừng lại, và mỗi biểu tượng có thể tham gia dòng thắng mở rộng thành guồng WILD với hệ số từ ×{multMin} đến ×{multMax}. {extra} đầu tiên có {kills} biểu tượng {extra}, mỗi lần sau thêm một, tối đa {maxKills}. Mỗi tính năng mở được tối đa {maxSlash} {extra}.',
		'Một lượt quay chắc chắn có {buyCars} Hiệp sĩ xung kích, mỗi hiệp sĩ phủ ít nhất {buyCarCells} ô.',
		'Một lượt quay chắc chắn có {buyDuels} biểu tượng {duel}.',
		'Mỗi dòng chỉ tính kết quả cao nhất. Tổng thưởng tối đa: {max}×.',
		'Hiệp sĩ xung kích lao xuống đáy guồng và để lại các ô WILD với một hệ số chung.',
		'Mở rộng trên dòng thắng. Hệ số của bên thắng ở lại trên guồng.',
		'Chỉ trong {extra}. Mở rộng trên dòng thắng thành guồng WILD có hệ số.',
		'{fg} không giới hạn số vòng được thêm. {sfg} mở được tối đa {maxSlash} {extra}, thêm tối đa {maxExtra} vòng.',
		'{fg} mua từ menu tính năng có Hiệp sĩ xung kích và biểu tượng {duel} xuất hiện thường xuyên hơn so với khi Scatter kích hoạt.',
		'Hệ số của Hiệp sĩ xung kích và {extra}: {multList}.',
		'Từ {extra} {hiLapOrd} trong một tính năng ({hiKills} biểu tượng {extra} trở lên), hệ số chỉ gồm các giá trị: {hiList}.',
		'Hệ số của {duel} chỉ gồm các giá trị: {duelList}.',
	],
	tr: [
		'WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan gelmez; yalnızca {car}, {duel} ve {extra} tarafından yerleştirilir. Bir çizgide beş WILD {w5}× öder.',
		'Bir Hücum şövalyesi düştüğünde makarasının en altına kadar atılır. Düştüğü hücre ve altındaki her hücre WILD olur ve ×{multMin} ile ×{multMax} arasında tek bir çarpanı paylaşır. Üstteki hücreler yerinde kalır. Makara başına en fazla bir, dönüş başına en fazla {maxCars} Hücum şövalyesi düşer.',
		'{duel} kazanan bir çizginin parçası olduğunda WILD makaraya genişler ve şövalye patronla karşılaşır. Her biri ×{duelMultMin} ile ×{multMax} arasında bir çarpan gösterir. Kazananın çarpanı makaraya uygulanır.',
		'Çarpanlar',
		'Çizgi sonuçları kazanan kombinasyondaki çarpanları kullanır. Hücum şövalyesinin çarpanı o şövalyenin oluşturduğu WILD hücrelere uygulanır. Genişlemiş {duel} veya {extra} tüm makaraya uygulanır. Geçerli çarpanlar çizgi sonucu çarpılmadan önce toplanır. Bir dönüşte en fazla bir tür özel sembol (Hücum şövalyesi, {duel} veya Scatter) çıkar, makara başına en fazla bir tane.',
		'{sc} Scatter {fs} ücretsiz dönüşlü {fg} verir. {ssc} Scatter {fs} ücretsiz dönüşlü {sfg} verir. Scatter kendi başına ödeme yapmaz.',
		'{fs} ücretsiz dönüş. Hücum şövalyeleri daha sık çıkar ve ortalamada daha uzağa atılır. {car} ve {duel} daha yüksek çarpanlar alabilir. {sc2} Scatter {re2}, {sc3} Scatter {re3} dönüş ekler.',
		'{fs} ücretsiz dönüş. Bu dönüşlerde özellik sembolleri Hücum şövalyeleridir. Kapladıkları her hücre bir anahtar ekler. {step} anahtar bir {extra} açar ve {plus} ücretsiz dönüş ekler.',
		'{extra}, ücretsiz dönüş harcamayan ek bir dönüştür. Yalnızca {extra} sembolleri düşer ve kazanan bir çizgiye katılabilen her biri ×{multMin} ile ×{multMax} arasında çarpanlı bir WILD makaraya genişler. İlk {extra} {kills} {extra} sembolü getirir, sonrakilerin her biri bir fazla, en çok {maxKills}. Bir özellikte en fazla {maxSlash} {extra} açılabilir.',
		'Her biri en az {buyCarCells} hücre kaplayan {buyCars} garantili Hücum şövalyesiyle bir dönüş.',
		'{buyDuels} garantili {duel} sembolüyle bir dönüş.',
		'Her çizgide yalnızca en yüksek sonuç sayılır. Maksimum toplam kazanç: {max}×.',
		'Hücum şövalyesi makarasının en altına atılır ve ortak çarpanlı WILD hücreler bırakır.',
		'Kazanan çizgide genişler. Kazananın çarpanı makarada kalır.',
		'Yalnızca {extra} sırasında. Kazanan çizgide çarpanlı bir WILD makaraya genişler.',
		'{fg} için eklenen dönüşlerde sınır yoktur. {sfg} en fazla {maxSlash} {extra} açabilir; bunlar en fazla {maxExtra} dönüş ekler.',
		'Özellik menüsünden başlatılan {fg}, Scatter ile tetiklenene göre Hücum şövalyelerini ve {duel} sembollerini daha sık getirir.',
		'Hücum şövalyesi ve {extra} çarpanları: {multList}.',
		'Bir özellikteki {hiLapOrd} {extra} itibarıyla ({hiKills} veya daha fazla {extra} sembolü) çarpanlar yalnızca şu değerlerdir: {hiList}.',
		'{duel} çarpanları yalnızca şu değerlerdedir: {duelList}.',
	],
	ru: [
		'WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его кладут только {car}, {duel} и {extra}. Пять WILD на линии дают {w5}×.',
		'Когда выпадает Рыцарь-рывок, он мчится до низа своего барабана. Ячейка падения и все ячейки ниже становятся WILD и делят один множитель от ×{multMin} до ×{multMax}. Ячейки выше не меняются. На барабане может выпасть не больше одного Рыцаря-рывка, за вращение — не больше {maxCars}.',
		'Когда {duel} входит в выигрышную линию, он расширяется в барабан WILD, и рыцарь сходится с боссом. Каждый показывает множитель от ×{duelMultMin} до ×{multMax}. К барабану применяется множитель победителя.',
		'Множители',
		'Результат линии использует множители в её выигрышной комбинации. Множитель Рыцаря-рывка действует на ячейки WILD, созданные этим рыцарем. Расширенный {duel} или {extra} действует на весь барабан. Подходящие множители складываются, а затем умножают результат линии. За вращение появляется не больше одного вида особых символов (Рыцарь-рывок, {duel} или Scatter), не больше одного на барабан.',
		'{sc} Scatter дают {fg} с {fs} бесплатными вращениями. {ssc} Scatter дают {sfg} с {fs} бесплатными вращениями. Сам Scatter ничего не выплачивает.',
		'{fs} бесплатных вращений. Рыцари-рывки появляются чаще и в среднем мчатся дальше. {car} и {duel} могут получить более высокие множители. {sc2} Scatter добавляют {re2} вращений, {sc3} Scatter — {re3}.',
		'{fs} бесплатных вращений. В них особые символы — Рыцари-рывки. Каждая пройденная ими ячейка даёт ключ. {step} ключей открывают {extra} и добавляют {plus} бесплатных вращений.',
		'{extra} — дополнительное вращение, которое не тратит бесплатные вращения. Выпадают только символы {extra}, и каждый, который может войти в выигрышную линию, расширяется в барабан WILD с множителем от ×{multMin} до ×{multMax}. Первый {extra} даёт {kills} символов {extra}, каждый следующий на один больше, до {maxKills}. За одну функцию можно открыть не больше {maxSlash} {extra}.',
		'Одно вращение с {buyCars} гарантированными Рыцарями-рывками, каждый покрывает не меньше {buyCarCells} ячеек.',
		'Одно вращение с {buyDuels} гарантированными символами {duel}.',
		'На каждой линии засчитывается только лучший результат. Максимальный общий выигрыш: {max}×.',
		'Рыцарь-рывок мчится до низа барабана и оставляет ячейки WILD с общим множителем.',
		'Расширяется на выигрышной линии. Множитель победителя остаётся на барабане.',
		'Только в {extra}. Расширяется на выигрышной линии в барабан WILD с множителем.',
		'В {fg} нет ограничения на добавленные вращения. {sfg} может открыть не больше {maxSlash} {extra}, которые добавляют не больше {maxExtra} вращений.',
		'{fg}, купленный в меню функций, чаще даёт Рыцарей-рывков и символы {duel}, чем запущенный символами Scatter.',
		'Множители Рыцаря-рывка и {extra}: {multList}.',
		'Начиная с {hiLapOrd} {extra} в функции ({hiKills} или больше символов {extra}), множители бывают только такими: {hiList}.',
		'Множители {duel} бывают только такими: {duelList}.',
	],
	pl: [
		'WILD zastępuje wszystkie symbole oprócz Scatter. WILD nie wypada na bębnach: kładą go tylko {car}, {duel} i {extra}. Pięć WILD na linii płaci {w5}×.',
		'Gdy wypadnie Rycerz szarży, szarżuje na sam dół swojego bębna. Pole lądowania i każde pole pod nim stają się WILD i dzielą jeden mnożnik od ×{multMin} do ×{multMax}. Pola powyżej się nie zmieniają. Na bęben wypada najwyżej jeden Rycerz szarży, na obrót najwyżej {maxCars}.',
		'Gdy {duel} jest częścią wygrywającej linii, rozszerza się w bęben WILD, a rycerz staje naprzeciw bossa. Każdy pokazuje mnożnik od ×{duelMultMin} do ×{multMax}. Na bęben działa mnożnik zwycięzcy.',
		'Mnożniki',
		'Wynik linii korzysta z mnożników w jej wygrywającej kombinacji. Mnożnik Rycerza szarży działa na pola WILD, które ten rycerz utworzył. Rozszerzony {duel} lub {extra} działa na cały bęben. Odpowiednie mnożniki sumuje się przed pomnożeniem wyniku linii. W obrocie pojawia się najwyżej jeden rodzaj symbolu specjalnego (Rycerz szarży, {duel} lub Scatter), najwyżej jeden na bęben.',
		'{sc} Scatter dają {fg} z {fs} darmowymi obrotami. {ssc} Scatter dają {sfg} z {fs} darmowymi obrotami. Sam Scatter nic nie wypłaca.',
		'{fs} darmowych obrotów. Rycerze szarży pojawiają się częściej i średnio szarżują dalej. {car} i {duel} mogą wylosować wyższe mnożniki. {sc2} Scatter dodają {re2} obroty, {sc3} Scatter dodają {re3}.',
		'{fs} darmowych obrotów. W nich symbolami funkcji są Rycerze szarży. Każde pokryte przez nich pole daje klucz. {step} kluczy odblokowuje {extra} i dodaje {plus} darmowe obroty.',
		'{extra} to dodatkowy obrót, który nie zużywa darmowego obrotu. Wypadają tylko symbole {extra}, a każdy, który może wejść do wygrywającej linii, rozszerza się w bęben WILD z mnożnikiem od ×{multMin} do ×{multMax}. Pierwszy {extra} daje {kills} symbole {extra}, każdy kolejny o jeden więcej, do {maxKills}. W jednej funkcji można odblokować najwyżej {maxSlash} {extra}.',
		'Jeden obrót z {buyCars} gwarantowanymi Rycerzami szarży, każdy pokrywa co najmniej {buyCarCells} pola.',
		'Jeden obrót z {buyDuels} gwarantowanymi symbolami {duel}.',
		'Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna wygrana: {max}×.',
		'Rycerz szarży szarżuje na dół bębna i zostawia pola WILD ze wspólnym mnożnikiem.',
		'Rozszerza się na wygrywającej linii. Mnożnik zwycięzcy zostaje na bębnie.',
		'Tylko w {extra}. Rozszerza się na wygrywającej linii w bęben WILD z mnożnikiem.',
		'{fg} nie ma limitu dodanych obrotów. {sfg} może odblokować najwyżej {maxSlash} {extra}, które dodają najwyżej {maxExtra} obrotów.',
		'{fg} kupiony w menu funkcji daje Rycerzy szarży i symbole {duel} częściej niż uruchomiony przez Scatter.',
		'Mnożniki Rycerza szarży i {extra}: {multList}.',
		'Od {hiLapOrd} {extra} w funkcji ({hiKills} lub więcej symboli {extra}) mnożniki mają tylko te wartości: {hiList}.',
		'Mnożniki {duel} mają tylko te wartości: {duelList}.',
	],
	fi: [
		'WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei pysähdy keloilta, vaan sen asettavat vain {car}, {duel} ja {extra}. Viisi WILDia linjalla maksaa {w5}×.',
		'Kun Rynnäkköritari pysähtyy, se syöksyy kelansa pohjaan asti. Pysähtymisruutu ja jokainen sen alla oleva ruutu muuttuvat WILDiksi ja jakavat yhden kertoimen ×{multMin}–×{multMax}. Yläpuolen ruudut pysyvät paikallaan. Kelalle pysähtyy enintään yksi Rynnäkköritari, pyöräytystä kohti enintään {maxCars}.',
		'Kun {duel} on osa voittolinjaa, se laajenee WILD-kelaksi ja ritari kohtaa pomon. Kumpikin näyttää kertoimen ×{duelMultMin}–×{multMax}. Voittajan kerroin pätee kelaan.',
		'Kertoimet',
		'Linjan tulos käyttää voittoyhdistelmänsä kertoimia. Rynnäkköritarin kerroin koskee sen luomia WILD-ruutuja. Laajentunut {duel} tai {extra} koskee koko kelaa. Soveltuvat kertoimet lasketaan yhteen ennen linjan tuloksen kertomista. Pyöräytyksessä on enintään yksi erikoissymbolin laji (Rynnäkköritari, {duel} tai Scatter), enintään yksi kelaa kohti.',
		'{sc} Scatteria antaa {fg} ja {fs} ilmaiskierrosta. {ssc} Scatteria antaa {sfg} ja {fs} ilmaiskierrosta. Scatter ei itse maksa mitään.',
		'{fs} ilmaiskierrosta. Rynnäkköritareita tulee useammin ja ne syöksyvät keskimäärin pidemmälle. {car} ja {duel} voivat saada suurempia kertoimia. {sc2} Scatteria lisää {re2} kierrosta, {sc3} Scatteria {re3}.',
		'{fs} ilmaiskierrosta. Näillä kierroksilla Rynnäkköritarit ovat ominaisuussymboleja. Jokainen niiden peittämä ruutu antaa avaimen. {step} avainta avaa yhden {extra} -kierroksen ja lisää {plus} ilmaiskierrosta.',
		'{extra} on lisäpyöräytys, joka ei kuluta ilmaiskierrosta. Vain {extra}-symboleja pysähtyy, ja jokainen voittolinjaan pääsevä laajenee WILD-kelaksi kertoimella ×{multMin}–×{multMax}. Ensimmäinen {extra} tuo {kills} {extra}-symbolia, jokainen seuraava yhden enemmän, enintään {maxKills}. Yhdessä ominaisuudessa voi avata enintään {maxSlash} {extra} -kierrosta.',
		'Yksi pyöräytys, jossa on {buyCars} taattua Rynnäkköritaria, kukin peittää vähintään {buyCarCells} ruutua.',
		'Yksi pyöräytys, jossa on {buyDuels} taattua {duel}-symbolia.',
		'Kultakin linjalta lasketaan vain paras tulos. Suurin kokonaisvoitto: {max}×.',
		'Rynnäkköritari syöksyy kelansa pohjaan ja jättää WILD-ruudut yhteisellä kertoimella.',
		'Laajenee voittolinjalla. Voittajan kerroin jää kelaan.',
		'Vain {extra} -kierroksella. Laajenee voittolinjalla kertoimelliseksi WILD-kelaksi.',
		'{fg}: lisäkierroksilla ei ole rajaa. {sfg} voi avata enintään {maxSlash} {extra} -kierrosta, jotka lisäävät enintään {maxExtra} kierrosta.',
		'Ominaisuusvalikosta ostettu {fg} tuo Rynnäkköritareita ja {duel}-symboleja useammin kuin Scattereilla käynnistynyt.',
		'Rynnäkköritarin ja {extra} -kierroksen kertoimet: {multList}.',
		'Ominaisuuden {hiLapOrd} {extra} -kierroksesta alkaen ({hiKills} tai useampi {extra}-symboli) kertoimet ovat vain näitä: {hiList}.',
		'{duel}-kertoimet ovat vain näitä: {duelList}.',
	],
	hi: [
		'WILD, Scatter को छोड़कर हर प्रतीक की जगह लेता है। WILD रीलों से नहीं आता; इसे केवल {car}, {duel} और {extra} रखते हैं। एक लाइन पर पाँच WILD {w5}× देते हैं।',
		'जब धावा शूरवीर उतरता है, वह अपनी रील के तल तक धावा बोलता है। उतरने वाला खाना और उसके नीचे का हर खाना WILD बनता है और ×{multMin} से ×{multMax} का एक साझा गुणक रखता है। ऊपर के खाने वहीं रहते हैं। हर रील पर अधिकतम एक और हर स्पिन में अधिकतम {maxCars} धावा शूरवीर उतर सकते हैं।',
		'जब {duel} किसी जीतने वाली लाइन का हिस्सा होता है, तो वह WILD रील में फैल जाता है और शूरवीर दानव-सरदार से भिड़ता है। दोनों ×{duelMultMin} से ×{multMax} का गुणक दिखाते हैं। विजेता का गुणक रील पर लागू होता है।',
		'गुणक',
		'लाइन का परिणाम उसके जीतने वाले संयोजन के गुणकों से बनता है। धावा शूरवीर का गुणक उसके बनाए WILD खानों पर लागू होता है। फैला हुआ {duel} या {extra} पूरी रील पर लागू होता है। लाइन के परिणाम को गुणा करने से पहले लागू गुणक जोड़े जाते हैं। एक स्पिन में अधिकतम एक तरह का विशेष प्रतीक (धावा शूरवीर, {duel} या Scatter) दिखता है, हर रील पर अधिकतम एक।',
		'{sc} Scatter से {fg} और {fs} मुफ़्त स्पिन मिलते हैं। {ssc} Scatter से {sfg} और {fs} मुफ़्त स्पिन मिलते हैं। Scatter खुद कुछ नहीं देता।',
		'{fs} मुफ़्त स्पिन। धावा शूरवीर ज़्यादा बार आते हैं और औसतन ज़्यादा दूर तक जाते हैं। {car} और {duel} को ऊँचे गुणक मिल सकते हैं। {sc2} Scatter {re2} स्पिन और {sc3} Scatter {re3} स्पिन जोड़ते हैं।',
		'{fs} मुफ़्त स्पिन। इनमें धावा शूरवीर ही फ़ीचर प्रतीक हैं। वे जिस भी खाने से गुज़रते हैं, एक चाबी मिलती है। {step} चाबियाँ एक {extra} खोलती हैं और {plus} मुफ़्त स्पिन जोड़ती हैं।',
		'{extra} एक अतिरिक्त स्पिन है जो मुफ़्त स्पिन खर्च नहीं करता। केवल {extra} प्रतीक उतरते हैं, और जो भी जीतने वाली लाइन में आ सकता है वह ×{multMin} से ×{multMax} गुणक वाली WILD रील में फैल जाता है। पहले {extra} में {kills} {extra} प्रतीक आते हैं, हर अगले में एक ज़्यादा, अधिकतम {maxKills} तक। एक फ़ीचर में अधिकतम {maxSlash} {extra} खुल सकते हैं।',
		'एक स्पिन जिसमें {buyCars} धावा शूरवीर पक्के हैं, हर एक कम से कम {buyCarCells} खाने ढकता है।',
		'एक स्पिन जिसमें {buyDuels} {duel} प्रतीक पक्के हैं।',
		'हर लाइन पर केवल सबसे ऊँचा परिणाम गिना जाता है। अधिकतम कुल जीत: {max}×।',
		'धावा शूरवीर अपनी रील के तल तक जाता है और साझा गुणक वाले WILD खाने छोड़ता है।',
		'जीतने वाली लाइन पर फैलता है। विजेता का गुणक रील पर रहता है।',
		'केवल {extra} में। जीतने वाली लाइन पर गुणक वाली WILD रील में फैलता है।',
		'{fg} में जोड़े गए स्पिन की कोई सीमा नहीं है। {sfg} अधिकतम {maxSlash} {extra} खोल सकता है, जो अधिकतम {maxExtra} स्पिन जोड़ते हैं।',
		'फ़ीचर मेनू से खरीदे गए {fg} में धावा शूरवीर और {duel} प्रतीक Scatter से शुरू हुए {fg} की तुलना में ज़्यादा बार आते हैं।',
		'धावा शूरवीर और {extra} के गुणक: {multList}।',
		'किसी फ़ीचर के {hiLapOrd} {extra} से ({hiKills} या अधिक {extra} प्रतीक) गुणक केवल ये होते हैं: {hiList}।',
		'{duel} के गुणक केवल ये होते हैं: {duelList}।',
	],
	ar: [
		'يحل WILD محل كل الرموز ما عدا Scatter. لا يظهر WILD من البكرات، بل يضعه فقط {car} و{duel} و{extra}. خمسة رموز WILD على خط واحد تمنح {w5}×.',
		'عند ظهور فارس الاندفاع يندفع حتى أسفل بكرته. تصبح خانة الظهور وكل خانة تحتها WILD وتتشارك مضاعفًا واحدًا من ×{multMin} إلى ×{multMax}. تبقى الخانات العليا في مكانها. يظهر فارس اندفاع واحد على الأكثر في كل بكرة، و{maxCars} على الأكثر في كل دورة.',
		'عندما يكون {duel} جزءًا من خط رابح يتمدد إلى بكرة WILD ويواجه الفارس الزعيم. يعرض كل منهما مضاعفًا من ×{duelMultMin} إلى ×{multMax}، ويُطبَّق مضاعف الفائز على البكرة.',
		'المضاعفات',
		'تستخدم نتيجة الخط المضاعفات الموجودة في تركيبته الرابحة. يُطبَّق مضاعف فارس الاندفاع على خانات WILD التي أنشأها ذلك الفارس. يُطبَّق {duel} أو {extra} المتمدد على البكرة كلها. تُجمع المضاعفات المنطبقة قبل ضرب نتيجة الخط. يظهر في كل دورة نوع واحد على الأكثر من الرموز الخاصة (فارس الاندفاع أو {duel} أو Scatter)، ورمز واحد على الأكثر لكل بكرة.',
		'{sc} رموز Scatter تمنح {fg} مع {fs} دورات مجانية. {ssc} رموز Scatter تمنح {sfg} مع {fs} دورات مجانية. ليس لرمز Scatter جائزة خاصة به.',
		'{fs} دورات مجانية. يظهر فرسان الاندفاع أكثر ويندفعون أبعد في المتوسط. يمكن أن يحصل {car} و{duel} على مضاعفات أعلى. {sc2} من رموز Scatter تضيف {re2} دورات، و{sc3} تضيف {re3}.',
		'{fs} دورات مجانية. فرسان الاندفاع هم رموز الميزة في هذه الدورات. كل خانة يغطونها تضيف مفتاحًا. {step} مفاتيح تفتح {extra} وتضيف {plus} دورات مجانية.',
		'{extra} دورة إضافية لا تستهلك دورة مجانية. تظهر رموز {extra} فقط، وكل رمز يمكنه المشاركة في خط رابح يتمدد إلى بكرة WILD بمضاعف من ×{multMin} إلى ×{multMax}. أول {extra} يضع {kills} من رموز {extra}، وكل مرة لاحقة رمزًا إضافيًا، حتى {maxKills}. يمكن فتح {maxSlash} من {extra} على الأكثر في الميزة الواحدة.',
		'دورة واحدة مع {buyCars} من فرسان الاندفاع مضمونين، يغطي كل منهم {buyCarCells} خانات على الأقل.',
		'دورة واحدة مع {buyDuels} من رموز {duel} مضمونة.',
		'تُحتسب أعلى نتيجة فقط في كل خط. الحد الأقصى للجائزة الإجمالية: {max}×.',
		'يندفع فارس الاندفاع حتى أسفل بكرته ويترك خانات WILD بمضاعف مشترك.',
		'يتمدد على خط رابح. يبقى مضاعف الفائز على البكرة.',
		'في {extra} فقط. يتمدد على خط رابح إلى بكرة WILD بمضاعف.',
		'لا حدّ للدورات المضافة في {fg}. يفتح {sfg} {maxSlash} من {extra} على الأكثر، تضيف {maxExtra} دورات على الأكثر.',
		'في {fg} المشترى من قائمة الميزات يظهر فرسان الاندفاع ورموز {duel} أكثر مما في الذي تُفعِّله رموز Scatter.',
		'مضاعفات فارس الاندفاع و{extra}: {multList}.',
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
			...GEM_NAMES[key],
			W: 'WILD', VS: N.duel, KILL: N.extra,
		},
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][11].replace('{max}', max)),
	};
};

