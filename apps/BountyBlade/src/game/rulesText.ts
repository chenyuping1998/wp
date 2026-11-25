import config from './config';
import { featureTextVars } from './featureRules';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * This game's own sentences for the rules page, the pay table and the feature
 * cards, in every UI language. Every figure is a {placeholder} filled from
 * config.ts or featureRules.ts (featureTextVars), so a math change never needs
 * a hunt through sixteen languages. Feature names (VOLLEY, DUEL, SLASH, SLASH
 * SPIN, BOUNTY HUNT, SUPER BOUNTY HUNT, WILD, Scatter) stay in English in every
 * language, as on the board and the intro card.
 *
 * English master with the reasoning: design/RULES_DRAFT_EN.md. English is also
 * what social play reads, so it avoids the restricted words (no bet / buy /
 * pay / cost): awards and results only.
 */
export type RulesSection = { title: string; body: readonly string[] };
export type GameText = {
	/** the WILD section's text */
	wild: string;
	/** feature sections of the rules page, in reading order */
	sections: readonly RulesSection[];
	/** the Scatter line (pay table and rules) */
	scatter: (n?: number) => string;
	/** one line per feature card: BOUNTY HUNT, SUPER BOUNTY HUNT, VOLLEY spin, DUEL spin */
	tiers: readonly [string, string, string, string];
	/** how many spins each feature can add (replaces the shared "no limit" sentence) */
	limits: string;
	/** short pay-table lines of the special symbols that have no payout of their own */
	special: Record<'FIRE' | 'VS' | 'KILL', string>;
	symbols: Record<string, string>;
	ptFoot: (max: string) => string;
};

type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'S';
// Names of the picture symbols. The four low symbols are lettered tags and the
// features carry their English names in every language.
const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: 'Oni Mask', H2: 'Straw Hat', H3: 'Sake', H4: 'Rice Balls', H5: 'Gold Koban', S: 'Wanted Poster — Scatter' },
	zh: { H1: '鬼面', H2: '斗笠', H3: '酒壺', H4: '飯糰', H5: '小判金', S: '懸賞令 — Scatter' },
	de: { H1: 'Oni-Maske', H2: 'Strohhut', H3: 'Sake', H4: 'Reisbällchen', H5: 'Gold-Koban', S: 'Steckbrief – Scatter' },
	fr: { H1: 'Masque d’oni', H2: 'Chapeau de paille', H3: 'Saké', H4: 'Boulettes de riz', H5: 'Koban d’or', S: 'Avis de recherche — Scatter' },
	es: { H1: 'Máscara oni', H2: 'Sombrero de paja', H3: 'Sake', H4: 'Bolas de arroz', H5: 'Koban de oro', S: 'Cartel de búsqueda — Scatter' },
	pt: { H1: 'Máscara oni', H2: 'Chapéu de palha', H3: 'Saquê', H4: 'Bolinhos de arroz', H5: 'Koban de ouro', S: 'Cartaz de procurado — Scatter' },
	ja: { H1: '鬼の面', H2: '編み笠', H3: '酒', H4: 'おにぎり', H5: '小判', S: '手配書 — Scatter' },
	ko: { H1: '오니 가면', H2: '삿갓', H3: '사케', H4: '주먹밥', H5: '금화 고반', S: '현상 수배서 — Scatter' },
	id: { H1: 'Topeng Oni', H2: 'Topi jerami', H3: 'Sake', H4: 'Nasi kepal', H5: 'Koban emas', S: 'Poster buronan — Scatter' },
	vi: { H1: 'Mặt nạ Oni', H2: 'Nón rơm', H3: 'Rượu sake', H4: 'Cơm nắm', H5: 'Koban vàng', S: 'Lệnh truy nã — Scatter' },
	tr: { H1: 'Oni maskesi', H2: 'Hasır şapka', H3: 'Sake', H4: 'Pirinç topları', H5: 'Altın koban', S: 'Aranıyor ilanı — Scatter' },
	ru: { H1: 'Маска они', H2: 'Соломенная шляпа', H3: 'Саке', H4: 'Рисовые шарики', H5: 'Золотой кобан', S: 'Розыскной лист — Scatter' },
	pl: { H1: 'Maska oni', H2: 'Słomiany kapelusz', H3: 'Sake', H4: 'Kulki ryżowe', H5: 'Złoty koban', S: 'List gończy — Scatter' },
	fi: { H1: 'Oni-naamio', H2: 'Olkihattu', H3: 'Sake', H4: 'Riisipallot', H5: 'Kultakoban', S: 'Etsintäkuulutus — Scatter' },
	hi: { H1: 'ओनी मुखौटा', H2: 'पुआल की टोपी', H3: 'साके', H4: 'चावल के गोले', H5: 'सोने का कोबान', S: 'इनामी इश्तिहार — Scatter' },
	ar: { H1: 'قناع أوني', H2: 'قبعة القش', H3: 'ساكي', H4: 'كرات الأرز', H5: 'كوبان ذهبي', S: 'ملصق المطلوب — Scatter' },
};

/**
 * Per language, in this order:
 *  0 WILD            1 VOLLEY           2 DUEL             3 title of the multiplier section
 *  4 multipliers     5 Scatter          6 BOUNTY HUNT      7 SUPER BOUNTY HUNT
 *  8 SLASH SPIN      9 VOLLEY spin card 10 DUEL spin card  11 pay-table foot
 * 12 VOLLEY short   13 DUEL short       14 SLASH short
 * 15 limits on added spins          16 what differs in a BOUNTY HUNT entered from the menu
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		'WILD replaces every symbol except Scatter. WILD does not land from the reels: it is created by VOLLEY, DUEL and SLASH. Five WILD on a line award {w5}×.',
		'When a VOLLEY symbol lands it expands to fill its reel, shows a multiplier from ×{multMin} to ×{multMax} and throws 1 to {throws} blades. Each blade turns one symbol on another reel into WILD. The whole expanded reel is WILD and carries the multiplier.',
		'When a DUEL symbol lands on a reel that takes part in a winning line it expands to fill its reel and two swordsmen duel. Each shows a multiplier from ×{multMin} to ×{multMax}; the winner’s multiplier stays on the reel. The whole expanded reel is WILD. A DUEL symbol that cannot take part in a winning line does not expand. The loser’s multiplier is not applied.',
		'Reel multipliers',
		'A line result is multiplied by the multipliers of the expanded reels on that line. When a line runs through more than one expanded reel, their multipliers are added together first. A spin shows only one kind of special symbol (VOLLEY, DUEL or Scatter), at most one per reel.',
		'{sc} Scatters award BOUNTY HUNT with {fs} free spins. {ssc} Scatters award SUPER BOUNTY HUNT with {fs} free spins. Scatter has no award of its own.',
		'{fs} free spins. VOLLEY lands more often, and VOLLEY and DUEL carry higher multipliers. 2 Scatters on a free spin add {re2} spins, 3 Scatters add {re3} spins.',
		'{fs} free spins without DUEL and Scatter. Every WILD created by a VOLLEY’s blades fills one slot of the meter. Every {step} slots unlock a SLASH SPIN and add {plus} spins.',
		'A SLASH SPIN is an extra spin that does not use up a free spin. Only SLASH symbols land, and each one expands into a WILD reel with a multiplier from ×{multMin} to ×{multMax}. The first SLASH SPIN lands {kills} SLASH symbols and each later one lands one more, up to {maxKills}. At most {maxSlash} SLASH SPINs can be unlocked in one feature. A SLASH symbol that cannot take part in a winning line does not expand.',
		'One spin with a guaranteed VOLLEY of at least 2 blades.',
		'One spin with 2 guaranteed DUEL symbols.',
		'Only the highest result on each line counts. Maximum total award: {max}×.',
		'Expands, shows a multiplier and throws blades that turn symbols into WILD.',
		'Expands on a winning line. The winner’s multiplier stays on the reel.',
		'SLASH SPIN only. Expands on a winning line into a WILD reel with a multiplier.',
		'BOUNTY HUNT has no limit on added spins. SUPER BOUNTY HUNT can unlock at most {maxSlash} SLASH SPINs, which add at most {maxExtra} spins.',
		'A BOUNTY HUNT entered from the feature menu lands VOLLEY and DUEL more often than one triggered by Scatters.',
	],
	zh: [
		'WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由 VOLLEY、DUEL 與 SLASH 產生。一條線 5 個 WILD 獎勵 {w5} 倍。',
		'VOLLEY 符號落下後展開成整輪，亮出 ×{multMin} 至 ×{multMax} 的倍數，並擲出 1 至 {throws} 把苦無；每把苦無把其他輪的一個符號變成 WILD。展開的整輪都是 WILD，並帶有該倍數。',
		'DUEL 符號落在可連成得分線的轉輪時展開成整輪，兩名劍客對決，各自亮出 ×{multMin} 至 ×{multMax} 的倍數，勝者的倍數留在該輪。展開的整輪都是 WILD。無法連成得分線的 DUEL 符號不會展開。輸方的倍數不會套用。',
		'整輪倍數',
		'每條線的獎金乘以該線經過的展開輪倍數；一條線經過多個展開輪時，倍數先相加再相乘。每一轉只會出現一種特殊符號（VOLLEY、DUEL 或 Scatter），每輪最多一個。',
		'{sc} 個 Scatter 進入 BOUNTY HUNT，獲得 {fs} 局免費遊戲；{ssc} 個 Scatter 進入 SUPER BOUNTY HUNT，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。',
		'{fs} 局免費遊戲。VOLLEY 更常出現，VOLLEY 與 DUEL 的倍數也更高。免費遊戲中出現 2 個 Scatter 加 {re2} 局，3 個加 {re3} 局。',
		'{fs} 局免費遊戲，期間不出現 DUEL 與 Scatter。VOLLEY 擲出的苦無每產生一個 WILD，就填滿進度條一格；每滿 {step} 格解鎖一次 SLASH SPIN 並加 {plus} 局。',
		'SLASH SPIN 是不佔用免費局數的額外一轉，只會出現 SLASH 符號；每個 SLASH 展開成帶有 ×{multMin} 至 ×{multMax} 倍數的 WILD 整輪。第一次 SLASH SPIN 出現 {kills} 個 SLASH，之後每次多一個，最多 {maxKills} 個。一場最多解鎖 {maxSlash} 次 SLASH SPIN。無法連成得分線的 SLASH 符號不會展開。',
		'一轉，保證出現一個至少擲 2 把苦無的 VOLLEY。',
		'一轉，保證出現 2 個 DUEL 符號。',
		'每條線只取最高獎金，整局累計最高 {max} 倍。',
		'展開成整輪、亮出倍數，擲苦無把符號變成 WILD。',
		'在得分線上展開，勝者的倍數留在該輪。',
		'只在 SLASH SPIN 出現，在得分線上展開成帶倍數的 WILD 整輪。',
		'BOUNTY HUNT 的加局沒有上限。SUPER BOUNTY HUNT 最多解鎖 {maxSlash} 次 SLASH SPIN，最多加 {maxExtra} 局。',
		'從功能選單進入的 BOUNTY HUNT，VOLLEY 與 DUEL 出現得比由 Scatter 觸發的更頻繁。',
	],
	de: [
		'WILD ersetzt alle Symbole außer Scatter. WILD landet nicht auf den Walzen, sondern entsteht nur durch VOLLEY, DUEL und SLASH. Fünf WILD auf einer Linie geben {w5}×.',
		'Landet ein VOLLEY-Symbol, dehnt es sich auf die ganze Walze aus, zeigt einen Multiplikator von ×{multMin} bis ×{multMax} und wirft 1 bis {throws} Klingen. Jede Klinge verwandelt ein Symbol auf einer anderen Walze in WILD. Die ganze Walze ist WILD und trägt den Multiplikator.',
		'Landet ein DUEL-Symbol auf einer Walze, die Teil einer Gewinnlinie ist, dehnt es sich auf die ganze Walze aus und zwei Schwertkämpfer duellieren sich. Beide zeigen einen Multiplikator von ×{multMin} bis ×{multMax}; der des Siegers bleibt auf der Walze. Die ganze Walze ist WILD. Ein DUEL-Symbol ohne Gewinnlinie dehnt sich nicht aus. Der Multiplikator des Verlierers wird nicht angewendet.',
		'Walzenmultiplikatoren',
		'Ein Liniengewinn wird mit den Multiplikatoren der ausgedehnten Walzen auf dieser Linie multipliziert. Läuft eine Linie durch mehrere ausgedehnte Walzen, werden deren Multiplikatoren zuerst addiert. Pro Dreh erscheint nur eine Art Spezialsymbol (VOLLEY, DUEL oder Scatter), höchstens eines pro Walze.',
		'{sc} Scatter geben BOUNTY HUNT mit {fs} Freispielen. {ssc} Scatter geben SUPER BOUNTY HUNT mit {fs} Freispielen. Scatter haben keinen eigenen Gewinn.',
		'{fs} Freispiele. VOLLEY landet häufiger, und VOLLEY und DUEL tragen höhere Multiplikatoren. 2 Scatter in einem Freispiel geben {re2} weitere Spiele, 3 Scatter {re3}.',
		'{fs} Freispiele ohne DUEL und Scatter. Jedes WILD, das die Klingen eines VOLLEY erzeugen, füllt ein Feld der Leiste. Je {step} Felder schalten einen SLASH SPIN frei und geben {plus} weitere Spiele.',
		'Ein SLASH SPIN ist ein Zusatzdreh, der kein Freispiel verbraucht. Es landen nur SLASH-Symbole; jedes dehnt sich zu einer WILD-Walze mit einem Multiplikator von ×{multMin} bis ×{multMax} aus. Der erste SLASH SPIN bringt {kills} SLASH-Symbole, jeder weitere eines mehr, höchstens {maxKills}. Pro Feature sind höchstens {maxSlash} SLASH SPINs möglich. Ein SLASH-Symbol ohne Gewinnlinie dehnt sich nicht aus.',
		'Ein Dreh mit garantiertem VOLLEY mit mindestens 2 Klingen.',
		'Ein Dreh mit 2 garantierten DUEL-Symbolen.',
		'Je Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.',
		'Dehnt sich aus, zeigt einen Multiplikator und wirft Klingen, die Symbole in WILD verwandeln.',
		'Dehnt sich auf einer Gewinnlinie aus. Der Multiplikator des Siegers bleibt.',
		'Nur im SLASH SPIN. Wird auf einer Gewinnlinie zur WILD-Walze mit Multiplikator.',
		'Bei BOUNTY HUNT sind zusätzliche Spiele unbegrenzt. SUPER BOUNTY HUNT schaltet höchstens {maxSlash} SLASH SPINs frei, die höchstens {maxExtra} Spiele hinzufügen.',
		'In einem über das Feature-Menü gestarteten BOUNTY HUNT landen VOLLEY und DUEL häufiger als in einem durch Scatter ausgelösten.',
	],
	fr: [
		'WILD remplace tous les symboles sauf Scatter. WILD n’apparaît pas sur les rouleaux : il est créé par VOLLEY, DUEL et SLASH. Cinq WILD sur une ligne offrent {w5}×.',
		'Quand un symbole VOLLEY apparaît, il s’étend sur tout son rouleau, affiche un multiplicateur de ×{multMin} à ×{multMax} et lance de 1 à {throws} lames. Chaque lame transforme un symbole d’un autre rouleau en WILD. Tout le rouleau étendu est WILD et porte le multiplicateur.',
		'Quand un symbole DUEL apparaît sur un rouleau qui participe à une ligne gagnante, il s’étend sur tout son rouleau et deux sabreurs s’affrontent. Chacun affiche un multiplicateur de ×{multMin} à ×{multMax} ; celui du vainqueur reste sur le rouleau. Tout le rouleau étendu est WILD. Un symbole DUEL sans ligne gagnante ne s’étend pas. Le multiplicateur du perdant n’est pas appliqué.',
		'Multiplicateurs de rouleau',
		'Le gain d’une ligne est multiplié par les multiplicateurs des rouleaux étendus de cette ligne. Si une ligne traverse plusieurs rouleaux étendus, leurs multiplicateurs sont d’abord additionnés. Un tour ne montre qu’un seul type de symbole spécial (VOLLEY, DUEL ou Scatter), un par rouleau au plus.',
		'{sc} Scatter offrent BOUNTY HUNT avec {fs} tours gratuits. {ssc} Scatter offrent SUPER BOUNTY HUNT avec {fs} tours gratuits. Scatter n’a pas de gain propre.',
		'{fs} tours gratuits. VOLLEY apparaît plus souvent, et VOLLEY et DUEL portent des multiplicateurs plus élevés. 2 Scatter pendant un tour gratuit ajoutent {re2} tours, 3 Scatter en ajoutent {re3}.',
		'{fs} tours gratuits sans DUEL ni Scatter. Chaque WILD créé par les lames d’un VOLLEY remplit une case de la jauge. Toutes les {step} cases, un SLASH SPIN est débloqué et {plus} tours sont ajoutés.',
		'Un SLASH SPIN est un tour supplémentaire qui ne consomme pas de tour gratuit. Seuls des symboles SLASH apparaissent ; chacun s’étend en rouleau WILD avec un multiplicateur de ×{multMin} à ×{multMax}. Le premier SLASH SPIN donne {kills} symboles SLASH, chaque suivant un de plus, jusqu’à {maxKills}. Au plus {maxSlash} SLASH SPIN par fonction. Un symbole SLASH sans ligne gagnante ne s’étend pas.',
		'Un tour avec un VOLLEY garanti d’au moins 2 lames.',
		'Un tour avec 2 symboles DUEL garantis.',
		'Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×.',
		'S’étend, affiche un multiplicateur et lance des lames qui transforment des symboles en WILD.',
		'S’étend sur une ligne gagnante. Le multiplicateur du vainqueur reste.',
		'SLASH SPIN uniquement. Devient, sur une ligne gagnante, un rouleau WILD avec multiplicateur.',
		'BOUNTY HUNT n’a pas de limite de tours ajoutés. SUPER BOUNTY HUNT débloque au plus {maxSlash} SLASH SPIN, qui ajoutent au plus {maxExtra} tours.',
		'Un BOUNTY HUNT lancé depuis le menu des fonctions fait apparaître VOLLEY et DUEL plus souvent qu’un BOUNTY HUNT déclenché par des Scatter.',
	],
	es: [
		'WILD sustituye a todos los símbolos salvo Scatter. WILD no cae en los rodillos: lo crean VOLLEY, DUEL y SLASH. Cinco WILD en una línea otorgan {w5}×.',
		'Cuando cae un símbolo VOLLEY, se expande por todo su rodillo, muestra un multiplicador de ×{multMin} a ×{multMax} y lanza de 1 a {throws} cuchillas. Cada cuchilla convierte en WILD un símbolo de otro rodillo. Todo el rodillo expandido es WILD y lleva el multiplicador.',
		'Cuando un símbolo DUEL cae en un rodillo que forma parte de una línea ganadora, se expande por todo su rodillo y dos espadachines se baten. Cada uno muestra un multiplicador de ×{multMin} a ×{multMax}; el del vencedor se queda en el rodillo. Todo el rodillo expandido es WILD. Un símbolo DUEL sin línea ganadora no se expande. El multiplicador del perdedor no se aplica.',
		'Multiplicadores de rodillo',
		'El premio de una línea se multiplica por los multiplicadores de los rodillos expandidos de esa línea. Si una línea pasa por más de un rodillo expandido, sus multiplicadores se suman primero. En cada giro solo aparece un tipo de símbolo especial (VOLLEY, DUEL o Scatter), como máximo uno por rodillo.',
		'{sc} Scatter otorgan BOUNTY HUNT con {fs} giros gratis. {ssc} Scatter otorgan SUPER BOUNTY HUNT con {fs} giros gratis. Scatter no tiene premio propio.',
		'{fs} giros gratis. VOLLEY cae más a menudo, y VOLLEY y DUEL llevan multiplicadores más altos. 2 Scatter en un giro gratis añaden {re2} giros; 3 Scatter añaden {re3}.',
		'{fs} giros gratis sin DUEL ni Scatter. Cada WILD creado por las cuchillas de un VOLLEY llena una casilla del medidor. Cada {step} casillas se desbloquea un SLASH SPIN y se añaden {plus} giros.',
		'Un SLASH SPIN es un giro extra que no gasta un giro gratis. Solo caen símbolos SLASH; cada uno se expande en un rodillo WILD con un multiplicador de ×{multMin} a ×{multMax}. El primer SLASH SPIN trae {kills} símbolos SLASH y cada uno posterior uno más, hasta {maxKills}. Como máximo {maxSlash} SLASH SPIN por función. Un símbolo SLASH sin línea ganadora no se expande.',
		'Un giro con un VOLLEY garantizado de al menos 2 cuchillas.',
		'Un giro con 2 símbolos DUEL garantizados.',
		'Solo cuenta el mayor resultado de cada línea. Premio total máximo: {max}×.',
		'Se expande, muestra un multiplicador y lanza cuchillas que convierten símbolos en WILD.',
		'Se expande en una línea ganadora. El multiplicador del vencedor se queda.',
		'Solo en SLASH SPIN. En una línea ganadora se expande en un rodillo WILD con multiplicador.',
		'BOUNTY HUNT no tiene límite de giros añadidos. SUPER BOUNTY HUNT desbloquea como máximo {maxSlash} SLASH SPIN, que añaden como máximo {maxExtra} giros.',
		'En un BOUNTY HUNT iniciado desde el menú de funciones, VOLLEY y DUEL caen más a menudo que en uno activado por Scatter.',
	],
	pt: [
		'WILD substitui todos os símbolos exceto Scatter. WILD não cai nos rolos: é criado por VOLLEY, DUEL e SLASH. Cinco WILD numa linha dão {w5}×.',
		'Quando um símbolo VOLLEY cai, expande-se por todo o rolo, mostra um multiplicador de ×{multMin} a ×{multMax} e lança de 1 a {throws} lâminas. Cada lâmina transforma em WILD um símbolo de outro rolo. Todo o rolo expandido é WILD e leva o multiplicador.',
		'Quando um símbolo DUEL cai num rolo que faz parte de uma linha vencedora, expande-se por todo o rolo e dois espadachins duelam. Cada um mostra um multiplicador de ×{multMin} a ×{multMax}; o do vencedor fica no rolo. Todo o rolo expandido é WILD. Um símbolo DUEL sem linha vencedora não se expande. O multiplicador do perdedor não é aplicado.',
		'Multiplicadores de rolo',
		'O prémio de uma linha é multiplicado pelos multiplicadores dos rolos expandidos dessa linha. Se a linha passar por mais de um rolo expandido, os multiplicadores são somados primeiro. Cada rodada mostra apenas um tipo de símbolo especial (VOLLEY, DUEL ou Scatter), no máximo um por rolo.',
		'{sc} Scatter dão BOUNTY HUNT com {fs} rodadas grátis. {ssc} Scatter dão SUPER BOUNTY HUNT com {fs} rodadas grátis. Scatter não tem prémio próprio.',
		'{fs} rodadas grátis. VOLLEY cai mais vezes, e VOLLEY e DUEL trazem multiplicadores mais altos. 2 Scatter numa rodada grátis dão mais {re2} rodadas; 3 Scatter dão mais {re3}.',
		'{fs} rodadas grátis sem DUEL nem Scatter. Cada WILD criado pelas lâminas de um VOLLEY preenche uma casa do medidor. A cada {step} casas é desbloqueado um SLASH SPIN e são somadas {plus} rodadas.',
		'Um SLASH SPIN é uma rodada extra que não gasta uma rodada grátis. Só caem símbolos SLASH; cada um expande-se num rolo WILD com um multiplicador de ×{multMin} a ×{multMax}. O primeiro SLASH SPIN traz {kills} símbolos SLASH e cada seguinte mais um, até {maxKills}. No máximo {maxSlash} SLASH SPIN por função. Um símbolo SLASH sem linha vencedora não se expande.',
		'Uma rodada com um VOLLEY garantido de pelo menos 2 lâminas.',
		'Uma rodada com 2 símbolos DUEL garantidos.',
		'Conta apenas o maior resultado por linha. Prémio total máximo: {max}×.',
		'Expande-se, mostra um multiplicador e lança lâminas que transformam símbolos em WILD.',
		'Expande-se numa linha vencedora. O multiplicador do vencedor fica.',
		'Só em SLASH SPIN. Numa linha vencedora expande-se num rolo WILD com multiplicador.',
		'BOUNTY HUNT não tem limite de rodadas adicionais. SUPER BOUNTY HUNT desbloqueia no máximo {maxSlash} SLASH SPIN, que somam no máximo {maxExtra} rodadas.',
		'Num BOUNTY HUNT iniciado pelo menu de recursos, VOLLEY e DUEL caem mais vezes do que num ativado por Scatter.',
	],
	ja: [
		'WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールには出現せず、VOLLEY・DUEL・SLASHによってのみ作られます。1ラインにWILD5個で{w5}倍です。',
		'VOLLEYシンボルが止まるとリール全体に広がり、×{multMin}～×{multMax}の倍率を表示して、1～{throws}本の苦無を投げます。苦無1本ごとに他のリールのシンボル1個がWILDに変わります。広がったリール全体がWILDとなり、倍率を持ちます。',
		'DUELシンボルが当選ラインに関わるリールに止まるとリール全体に広がり、二人の剣士が対決します。それぞれ×{multMin}～×{multMax}の倍率を見せ、勝者の倍率がリールに残ります。広がったリール全体がWILDです。当選ラインに関われないDUELシンボルは広がりません。敗者の倍率は適用されません。',
		'リール倍率',
		'ラインの配当には、そのライン上の拡張リールの倍率が掛かります。1本のラインが複数の拡張リールを通る場合は、倍率を先に足し合わせます。1回のスピンに出る特殊シンボルは1種類（VOLLEY・DUEL・Scatterのいずれか）で、各リール最大1個です。',
		'Scatter{sc}個でBOUNTY HUNT（フリースピン{fs}回）、Scatter{ssc}個でSUPER BOUNTY HUNT（フリースピン{fs}回）を獲得します。Scatter自体に配当はありません。',
		'フリースピン{fs}回。VOLLEYが出やすくなり、VOLLEYとDUELの倍率も高くなります。フリースピン中にScatter2個で{re2}回、3個で{re3}回追加されます。',
		'フリースピン{fs}回。DUELとScatterは出現しません。VOLLEYの苦無が作ったWILD1個ごとにメーターが1マス埋まり、{step}マスごとにSLASH SPINが解放され、{plus}回追加されます。',
		'SLASH SPINはフリースピンを消費しない追加スピンです。SLASHシンボルだけが出現し、それぞれ×{multMin}～×{multMax}の倍率を持つWILDリールに広がります。最初のSLASH SPINではSLASHが{kills}個、以降は1個ずつ増えて最大{maxKills}個です。1回の機能で解放できるSLASH SPINは最大{maxSlash}回です。当選ラインに関われないSLASHシンボルは広がりません。',
		'苦無2本以上のVOLLEYが確定する1スピン。',
		'DUELシンボル2個が確定する1スピン。',
		'各ラインの最高配当のみ有効。合計上限は{max}倍です。',
		'リール全体に広がり、倍率を表示し、苦無でシンボルをWILDに変えます。',
		'当選ライン上で広がり、勝者の倍率がリールに残ります。',
		'SLASH SPIN専用。当選ライン上で倍率付きのWILDリールに広がります。',
		'BOUNTY HUNTの追加回数に上限はありません。SUPER BOUNTY HUNTで解放できるSLASH SPINは最大{maxSlash}回、追加は最大{maxExtra}回です。',
		'機能メニューから開始したBOUNTY HUNTでは、Scatterで獲得した場合よりVOLLEYとDUELが出やすくなります。',
	],
	ko: [
		'WILD는 Scatter를 제외한 모든 심벌을 대체합니다. WILD는 릴에 직접 나오지 않고 VOLLEY, DUEL, SLASH로만 만들어집니다. 한 라인에 WILD 5개는 {w5}배입니다.',
		'VOLLEY 심벌이 멈추면 릴 전체로 확장되어 ×{multMin}~×{multMax} 배수를 표시하고 수리검을 1~{throws}개 던집니다. 수리검 하나마다 다른 릴의 심벌 하나가 WILD로 바뀝니다. 확장된 릴 전체가 WILD이며 배수를 가집니다.',
		'DUEL 심벌이 당첨 라인에 포함되는 릴에 멈추면 릴 전체로 확장되고 두 검객이 대결합니다. 각자 ×{multMin}~×{multMax} 배수를 보여 주며 승자의 배수가 릴에 남습니다. 확장된 릴 전체가 WILD입니다. 당첨 라인에 포함될 수 없는 DUEL 심벌은 확장되지 않습니다. 패자의 배수는 적용되지 않습니다.',
		'릴 배수',
		'라인 보상에는 그 라인 위 확장 릴의 배수가 곱해집니다. 한 라인이 확장 릴을 둘 이상 지나면 배수를 먼저 더합니다. 한 회전에는 특수 심벌이 한 종류(VOLLEY, DUEL 또는 Scatter)만 나오며 릴당 최대 1개입니다.',
		'Scatter {sc}개는 무료 회전 {fs}회의 BOUNTY HUNT를, Scatter {ssc}개는 무료 회전 {fs}회의 SUPER BOUNTY HUNT를 줍니다. Scatter 자체 보상은 없습니다.',
		'무료 회전 {fs}회. VOLLEY가 더 자주 나오고, VOLLEY와 DUEL의 배수가 더 높습니다. 무료 회전 중 Scatter 2개는 {re2}회, 3개는 {re3}회를 추가합니다.',
		'DUEL과 Scatter가 없는 무료 회전 {fs}회. VOLLEY의 수리검이 만든 WILD 하나마다 게이지 한 칸이 채워집니다. {step}칸마다 SLASH SPIN이 열리고 {plus}회가 추가됩니다.',
		'SLASH SPIN은 무료 회전을 소모하지 않는 추가 회전입니다. SLASH 심벌만 나오며 각각 ×{multMin}~×{multMax} 배수의 WILD 릴로 확장됩니다. 첫 SLASH SPIN에는 SLASH가 {kills}개, 이후에는 하나씩 늘어 최대 {maxKills}개입니다. 한 기능에서 SLASH SPIN은 최대 {maxSlash}회입니다. 당첨 라인에 포함될 수 없는 SLASH 심벌은 확장되지 않습니다.',
		'수리검 2개 이상의 VOLLEY가 보장되는 1회전.',
		'DUEL 심벌 2개가 보장되는 1회전.',
		'라인당 가장 높은 결과만 적용합니다. 총 보상 한도는 {max}배입니다.',
		'릴 전체로 확장되어 배수를 표시하고 수리검으로 심벌을 WILD로 바꿉니다.',
		'당첨 라인에서 확장됩니다. 승자의 배수가 남습니다.',
		'SLASH SPIN 전용. 당첨 라인에서 배수가 있는 WILD 릴로 확장됩니다.',
		'BOUNTY HUNT의 추가 회전에는 제한이 없습니다. SUPER BOUNTY HUNT는 SLASH SPIN을 최대 {maxSlash}회 열 수 있으며 최대 {maxExtra}회가 추가됩니다.',
		'기능 메뉴에서 시작한 BOUNTY HUNT는 Scatter로 발동된 경우보다 VOLLEY와 DUEL이 더 자주 나옵니다.',
	],
	id: [
		'WILD menggantikan semua simbol kecuali Scatter. WILD tidak muncul dari gulungan: WILD dibuat oleh VOLLEY, DUEL, dan SLASH. Lima WILD pada satu garis memberi {w5}×.',
		'Saat simbol VOLLEY mendarat, ia melebar memenuhi gulungannya, menampilkan pengali ×{multMin} hingga ×{multMax}, dan melempar 1 sampai {throws} bilah. Setiap bilah mengubah satu simbol di gulungan lain menjadi WILD. Seluruh gulungan yang melebar adalah WILD dan membawa pengali itu.',
		'Saat simbol DUEL mendarat di gulungan yang ikut dalam garis menang, ia melebar memenuhi gulungannya dan dua pendekar berduel. Masing-masing menampilkan pengali ×{multMin} hingga ×{multMax}; pengali pemenang tetap di gulungan. Seluruh gulungan yang melebar adalah WILD. Simbol DUEL yang tidak bisa ikut garis menang tidak melebar. Pengali pihak yang kalah tidak diterapkan.',
		'Pengali gulungan',
		'Hasil sebuah garis dikalikan dengan pengali gulungan melebar pada garis itu. Jika garis melewati lebih dari satu gulungan melebar, pengalinya dijumlahkan terlebih dahulu. Satu putaran hanya menampilkan satu jenis simbol khusus (VOLLEY, DUEL, atau Scatter), paling banyak satu per gulungan.',
		'{sc} Scatter memberi BOUNTY HUNT dengan {fs} putaran gratis. {ssc} Scatter memberi SUPER BOUNTY HUNT dengan {fs} putaran gratis. Scatter tidak memberi hasil sendiri.',
		'{fs} putaran gratis. VOLLEY lebih sering mendarat, dan VOLLEY serta DUEL membawa pengali lebih tinggi. 2 Scatter pada putaran gratis menambah {re2} putaran, 3 Scatter menambah {re3}.',
		'{fs} putaran gratis tanpa DUEL dan Scatter. Setiap WILD yang dibuat bilah VOLLEY mengisi satu slot meteran. Setiap {step} slot membuka SLASH SPIN dan menambah {plus} putaran.',
		'SLASH SPIN adalah putaran tambahan yang tidak mengurangi putaran gratis. Hanya simbol SLASH yang mendarat; masing-masing melebar menjadi gulungan WILD dengan pengali ×{multMin} hingga ×{multMax}. SLASH SPIN pertama memberi {kills} simbol SLASH dan setiap berikutnya satu lebih banyak, hingga {maxKills}. Paling banyak {maxSlash} SLASH SPIN dalam satu fitur. Simbol SLASH yang tidak bisa ikut garis menang tidak melebar.',
		'Satu putaran dengan VOLLEY terjamin berisi sedikitnya 2 bilah.',
		'Satu putaran dengan 2 simbol DUEL terjamin.',
		'Hanya hasil tertinggi per garis yang dihitung. Total hasil maksimum: {max}×.',
		'Melebar, menampilkan pengali, dan melempar bilah yang mengubah simbol menjadi WILD.',
		'Melebar pada garis menang. Pengali pemenang tetap di gulungan.',
		'Hanya di SLASH SPIN. Pada garis menang melebar menjadi gulungan WILD dengan pengali.',
		'BOUNTY HUNT tidak membatasi putaran tambahan. SUPER BOUNTY HUNT membuka paling banyak {maxSlash} SLASH SPIN, yang menambah paling banyak {maxExtra} putaran.',
		'Pada BOUNTY HUNT yang dimulai dari menu fitur, VOLLEY dan DUEL lebih sering mendarat daripada yang dipicu Scatter.',
	],
	vi: [
		'WILD thay thế mọi biểu tượng trừ Scatter. WILD không xuất hiện từ guồng quay mà chỉ được tạo bởi VOLLEY, DUEL và SLASH. Năm WILD trên một dòng thưởng {w5}×.',
		'Khi biểu tượng VOLLEY xuất hiện, nó mở rộng kín cả guồng, hiện hệ số từ ×{multMin} đến ×{multMax} và phóng 1 đến {throws} phi tiêu. Mỗi phi tiêu biến một biểu tượng ở guồng khác thành WILD. Cả guồng mở rộng là WILD và mang hệ số đó.',
		'Khi biểu tượng DUEL rơi vào guồng thuộc một dòng thắng, nó mở rộng kín cả guồng và hai kiếm khách đấu tay đôi. Mỗi người hiện một hệ số từ ×{multMin} đến ×{multMax}; hệ số của người thắng ở lại trên guồng. Cả guồng mở rộng là WILD. Biểu tượng DUEL không thể thuộc dòng thắng sẽ không mở rộng. Hệ số của người thua không được áp dụng.',
		'Hệ số guồng',
		'Kết quả của một dòng được nhân với hệ số của các guồng mở rộng trên dòng đó. Nếu dòng đi qua nhiều guồng mở rộng, các hệ số được cộng lại trước. Mỗi lượt quay chỉ có một loại biểu tượng đặc biệt (VOLLEY, DUEL hoặc Scatter), tối đa một biểu tượng mỗi guồng.',
		'{sc} Scatter tặng BOUNTY HUNT với {fs} lượt quay miễn phí. {ssc} Scatter tặng SUPER BOUNTY HUNT với {fs} lượt quay miễn phí. Scatter không có thưởng riêng.',
		'{fs} lượt quay miễn phí. VOLLEY xuất hiện thường hơn, và VOLLEY cùng DUEL mang hệ số cao hơn. 2 Scatter trong lượt miễn phí thêm {re2} lượt, 3 Scatter thêm {re3} lượt.',
		'{fs} lượt quay miễn phí không có DUEL và Scatter. Mỗi WILD do phi tiêu của VOLLEY tạo ra lấp một ô của thanh tiến độ. Cứ {step} ô sẽ mở một SLASH SPIN và thêm {plus} lượt.',
		'SLASH SPIN là lượt quay thêm không trừ lượt miễn phí. Chỉ có biểu tượng SLASH xuất hiện; mỗi biểu tượng mở rộng thành guồng WILD với hệ số từ ×{multMin} đến ×{multMax}. SLASH SPIN đầu tiên có {kills} biểu tượng SLASH, mỗi lần sau thêm một, tối đa {maxKills}. Mỗi tính năng mở được tối đa {maxSlash} SLASH SPIN. Biểu tượng SLASH không thể thuộc dòng thắng sẽ không mở rộng.',
		'Một lượt quay chắc chắn có VOLLEY với ít nhất 2 phi tiêu.',
		'Một lượt quay chắc chắn có 2 biểu tượng DUEL.',
		'Chỉ tính kết quả cao nhất trên mỗi dòng. Tổng thưởng tối đa: {max}×.',
		'Mở rộng, hiện hệ số và phóng phi tiêu biến biểu tượng thành WILD.',
		'Mở rộng trên dòng thắng. Hệ số của người thắng ở lại.',
		'Chỉ có trong SLASH SPIN. Trên dòng thắng, mở rộng thành guồng WILD có hệ số.',
		'BOUNTY HUNT không giới hạn số lượt được thêm. SUPER BOUNTY HUNT mở tối đa {maxSlash} SLASH SPIN, thêm tối đa {maxExtra} lượt.',
		'Trong BOUNTY HUNT bắt đầu từ menu tính năng, VOLLEY và DUEL xuất hiện thường hơn so với khi được kích hoạt bằng Scatter.',
	],
	tr: [
		'WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan gelmez; yalnızca VOLLEY, DUEL ve SLASH ile oluşur. Bir çizgide beş WILD {w5}× verir.',
		'Bir VOLLEY sembolü geldiğinde makarasının tamamına yayılır, ×{multMin} ile ×{multMax} arasında bir çarpan gösterir ve 1 ile {throws} arasında bıçak fırlatır. Her bıçak başka bir makaradaki bir sembolü WILD yapar. Genişleyen makaranın tamamı WILD olur ve çarpanı taşır.',
		'Bir DUEL sembolü kazanan bir çizgide yer alan makaraya geldiğinde makarasının tamamına yayılır ve iki kılıç ustası düello yapar. Her biri ×{multMin} ile ×{multMax} arasında bir çarpan gösterir; kazananın çarpanı makarada kalır. Genişleyen makaranın tamamı WILD olur. Kazanan çizgide yer alamayan DUEL sembolü genişlemez. Kaybedenin çarpanı uygulanmaz.',
		'Makara çarpanları',
		'Bir çizgi sonucu, o çizgideki genişlemiş makaraların çarpanlarıyla çarpılır. Çizgi birden fazla genişlemiş makaradan geçerse çarpanlar önce toplanır. Bir dönüşte yalnızca tek tür özel sembol (VOLLEY, DUEL veya Scatter) görünür; makara başına en fazla bir tane.',
		'{sc} Scatter, {fs} ücretsiz dönüşlü BOUNTY HUNT verir. {ssc} Scatter, {fs} ücretsiz dönüşlü SUPER BOUNTY HUNT verir. Scatter’ın kendi ödülü yoktur.',
		'{fs} ücretsiz dönüş. VOLLEY daha sık gelir; VOLLEY ve DUEL daha yüksek çarpanlar taşır. Ücretsiz dönüşte 2 Scatter {re2}, 3 Scatter {re3} dönüş ekler.',
		'DUEL ve Scatter olmadan {fs} ücretsiz dönüş. VOLLEY’nin bıçaklarının oluşturduğu her WILD göstergede bir yuva doldurur. Her {step} yuvada bir SLASH SPIN açılır ve {plus} dönüş eklenir.',
		'SLASH SPIN, ücretsiz dönüş harcamayan ek bir dönüştür. Yalnızca SLASH sembolleri gelir; her biri ×{multMin} ile ×{multMax} arasında çarpanlı bir WILD makarasına genişler. İlk SLASH SPIN {kills} SLASH sembolü getirir, sonraki her biri bir fazla, en çok {maxKills}. Bir özellikte en fazla {maxSlash} SLASH SPIN açılabilir. Kazanan çizgide yer alamayan SLASH sembolü genişlemez.',
		'En az 2 bıçaklı garantili VOLLEY içeren tek dönüş.',
		'2 garantili DUEL sembolü içeren tek dönüş.',
		'Her çizgide yalnızca en yüksek sonuç geçerlidir. En yüksek toplam ödül: {max}×.',
		'Genişler, çarpan gösterir ve sembolleri WILD yapan bıçaklar fırlatır.',
		'Kazanan çizgide genişler. Kazananın çarpanı makarada kalır.',
		'Yalnızca SLASH SPIN’de. Kazanan çizgide çarpanlı bir WILD makarasına genişler.',
		'BOUNTY HUNT’ta eklenen dönüşlerin sınırı yoktur. SUPER BOUNTY HUNT en fazla {maxSlash} SLASH SPIN açar; bunlar en fazla {maxExtra} dönüş ekler.',
		'Özellik menüsünden başlatılan BOUNTY HUNT’ta VOLLEY ve DUEL, Scatter ile tetiklenene göre daha sık gelir.',
	],
	ru: [
		'WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его создают только VOLLEY, DUEL и SLASH. Пять WILD на линии дают {w5}×.',
		'Когда выпадает символ VOLLEY, он расширяется на весь барабан, показывает множитель от ×{multMin} до ×{multMax} и бросает от 1 до {throws} клинков. Каждый клинок превращает один символ на другом барабане в WILD. Весь расширенный барабан становится WILD и несёт множитель.',
		'Когда символ DUEL выпадает на барабане, который участвует в выигрышной линии, он расширяется на весь барабан, и два мечника сходятся в поединке. Каждый показывает множитель от ×{multMin} до ×{multMax}; множитель победителя остаётся на барабане. Весь расширенный барабан становится WILD. Символ DUEL, который не может участвовать в выигрышной линии, не расширяется. Множитель проигравшего не применяется.',
		'Множители барабанов',
		'Результат линии умножается на множители расширенных барабанов этой линии. Если линия проходит через несколько расширенных барабанов, их множители сначала складываются. За одно вращение появляется только один вид особых символов (VOLLEY, DUEL или Scatter), не более одного на барабан.',
		'{sc} Scatter дают BOUNTY HUNT: {fs} бесплатных вращений. {ssc} Scatter дают SUPER BOUNTY HUNT: {fs} бесплатных вращений. Сам Scatter выигрыша не приносит.',
		'{fs} бесплатных вращений. VOLLEY выпадает чаще, а VOLLEY и DUEL несут более высокие множители. 2 Scatter в бесплатном вращении добавляют {re2} вращения, 3 Scatter — {re3}.',
		'{fs} бесплатных вращений без DUEL и Scatter. Каждый WILD, созданный клинками VOLLEY, заполняет одну ячейку шкалы. Каждые {step} ячеек открывают SLASH SPIN и добавляют {plus} вращения.',
		'SLASH SPIN — дополнительное вращение, которое не расходует бесплатное. Выпадают только символы SLASH; каждый расширяется в барабан WILD с множителем от ×{multMin} до ×{multMax}. В первом SLASH SPIN выпадает {kills} символа SLASH, в каждом следующем на один больше, максимум {maxKills}. За одну функцию можно открыть не более {maxSlash} SLASH SPIN. Символ SLASH, который не может участвовать в выигрышной линии, не расширяется.',
		'Одно вращение с гарантированным VOLLEY минимум из 2 клинков.',
		'Одно вращение с 2 гарантированными символами DUEL.',
		'На каждой линии учитывается только лучший результат. Максимальный общий выигрыш: {max}×.',
		'Расширяется, показывает множитель и бросает клинки, превращающие символы в WILD.',
		'Расширяется на выигрышной линии. Множитель победителя остаётся.',
		'Только в SLASH SPIN. На выигрышной линии расширяется в барабан WILD с множителем.',
		'В BOUNTY HUNT число добавленных вращений не ограничено. SUPER BOUNTY HUNT открывает не более {maxSlash} SLASH SPIN, которые добавляют не более {maxExtra} вращений.',
		'В BOUNTY HUNT, запущенном из меню функций, VOLLEY и DUEL выпадают чаще, чем в запущенном символами Scatter.',
	],
	pl: [
		'WILD zastępuje wszystkie symbole oprócz Scatter. WILD nie wypada na bębnach: tworzą go tylko VOLLEY, DUEL i SLASH. Pięć WILD na linii daje {w5}×.',
		'Gdy wypada symbol VOLLEY, rozszerza się na cały bęben, pokazuje mnożnik od ×{multMin} do ×{multMax} i rzuca od 1 do {throws} ostrzy. Każde ostrze zamienia jeden symbol na innym bębnie w WILD. Cały rozszerzony bęben jest WILD i niesie mnożnik.',
		'Gdy symbol DUEL wypada na bębnie, który bierze udział w wygrywającej linii, rozszerza się na cały bęben, a dwaj szermierze stają do pojedynku. Każdy pokazuje mnożnik od ×{multMin} do ×{multMax}; mnożnik zwycięzcy zostaje na bębnie. Cały rozszerzony bęben jest WILD. Symbol DUEL, który nie może być częścią wygrywającej linii, nie rozszerza się. Mnożnik przegranego nie jest stosowany.',
		'Mnożniki bębnów',
		'Wynik linii jest mnożony przez mnożniki rozszerzonych bębnów na tej linii. Jeśli linia przechodzi przez kilka rozszerzonych bębnów, ich mnożniki są najpierw dodawane. W jednym obrocie pojawia się tylko jeden rodzaj symbolu specjalnego (VOLLEY, DUEL lub Scatter), najwyżej jeden na bęben.',
		'{sc} Scatter dają BOUNTY HUNT z {fs} darmowymi obrotami. {ssc} Scatter dają SUPER BOUNTY HUNT z {fs} darmowymi obrotami. Scatter nie ma własnej nagrody.',
		'{fs} darmowych obrotów. VOLLEY wypada częściej, a VOLLEY i DUEL niosą wyższe mnożniki. 2 Scatter w darmowym obrocie dodają {re2} obroty, 3 Scatter dodają {re3}.',
		'{fs} darmowych obrotów bez DUEL i Scatter. Każdy WILD utworzony przez ostrza VOLLEY wypełnia jedno pole licznika. Co {step} pól odblokowuje się SLASH SPIN i dodawane są {plus} obroty.',
		'SLASH SPIN to dodatkowy obrót, który nie zużywa darmowego obrotu. Wypadają tylko symbole SLASH; każdy rozszerza się w bęben WILD z mnożnikiem od ×{multMin} do ×{multMax}. Pierwszy SLASH SPIN daje {kills} symbole SLASH, każdy następny o jeden więcej, maksymalnie {maxKills}. W jednej funkcji można odblokować najwyżej {maxSlash} SLASH SPIN. Symbol SLASH, który nie może być częścią wygrywającej linii, nie rozszerza się.',
		'Jeden obrót z gwarantowanym VOLLEY z co najmniej 2 ostrzami.',
		'Jeden obrót z 2 gwarantowanymi symbolami DUEL.',
		'Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna nagroda: {max}×.',
		'Rozszerza się, pokazuje mnożnik i rzuca ostrza zamieniające symbole w WILD.',
		'Rozszerza się na wygrywającej linii. Mnożnik zwycięzcy zostaje.',
		'Tylko w SLASH SPIN. Na wygrywającej linii rozszerza się w bęben WILD z mnożnikiem.',
		'W BOUNTY HUNT liczba dodanych obrotów nie jest ograniczona. SUPER BOUNTY HUNT odblokowuje najwyżej {maxSlash} SLASH SPIN, które dodają najwyżej {maxExtra} obrotów.',
		'W BOUNTY HUNT uruchomionym z menu funkcji VOLLEY i DUEL wypadają częściej niż w uruchomionym symbolami Scatter.',
	],
	fi: [
		'WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei pysähdy keloille, vaan sen luovat vain VOLLEY, DUEL ja SLASH. Viisi WILDiä linjalla antaa {w5}×.',
		'Kun VOLLEY-symboli pysähtyy, se laajenee koko kelalle, näyttää kertoimen väliltä ×{multMin}–×{multMax} ja heittää 1–{throws} terää. Jokainen terä muuttaa yhden toisen kelan symbolin WILDiksi. Koko laajentunut kela on WILD ja kantaa kerrointa.',
		'Kun DUEL-symboli pysähtyy kelalle, joka on osa voittolinjaa, se laajenee koko kelalle ja kaksi miekkamiestä kaksintaistelee. Kumpikin näyttää kertoimen väliltä ×{multMin}–×{multMax}; voittajan kerroin jää kelalle. Koko laajentunut kela on WILD. DUEL-symboli, joka ei voi olla osa voittolinjaa, ei laajene. Häviäjän kerrointa ei käytetä.',
		'Kelakertoimet',
		'Linjan tulos kerrotaan linjalla olevien laajentuneiden kelojen kertoimilla. Jos linja kulkee usean laajentuneen kelan läpi, kertoimet lasketaan ensin yhteen. Yhdellä pyöräytyksellä näkyy vain yhtä erikoissymbolityyppiä (VOLLEY, DUEL tai Scatter), enintään yksi kelaa kohti.',
		'{sc} Scatteria antaa BOUNTY HUNTin ja {fs} ilmaiskierrosta. {ssc} Scatteria antaa SUPER BOUNTY HUNTin ja {fs} ilmaiskierrosta. Scatterilla ei ole omaa voittoa.',
		'{fs} ilmaiskierrosta. VOLLEY pysähtyy useammin, ja VOLLEY ja DUEL kantavat suurempia kertoimia. 2 Scatteria ilmaiskierroksella lisää {re2} kierrosta, 3 Scatteria lisää {re3}.',
		'{fs} ilmaiskierrosta ilman DUELia ja Scatteria. Jokainen VOLLEYn terien luoma WILD täyttää yhden mittarin paikan. Joka {step}. paikka avaa SLASH SPINin ja lisää {plus} kierrosta.',
		'SLASH SPIN on lisäkierros, joka ei kuluta ilmaiskierrosta. Vain SLASH-symboleja pysähtyy; jokainen laajenee WILD-kelaksi, jolla on kerroin väliltä ×{multMin}–×{multMax}. Ensimmäisessä SLASH SPINissä on {kills} SLASH-symbolia ja jokaisessa seuraavassa yksi enemmän, enintään {maxKills}. Yhdessä toiminnossa voi avata enintään {maxSlash} SLASH SPINiä. SLASH-symboli, joka ei voi olla osa voittolinjaa, ei laajene.',
		'Yksi pyöräytys, jossa on taattu vähintään 2 terän VOLLEY.',
		'Yksi pyöräytys, jossa on 2 taattua DUEL-symbolia.',
		'Kultakin linjalta huomioidaan vain suurin tulos. Suurin kokonaisvoitto: {max}×.',
		'Laajenee, näyttää kertoimen ja heittää teriä, jotka muuttavat symboleja WILDeiksi.',
		'Laajenee voittolinjalla. Voittajan kerroin jää kelalle.',
		'Vain SLASH SPINissä. Laajenee voittolinjalla kertoimelliseksi WILD-kelaksi.',
		'BOUNTY HUNTissa lisäkierrosten määrää ei ole rajoitettu. SUPER BOUNTY HUNT avaa enintään {maxSlash} SLASH SPINiä, jotka lisäävät enintään {maxExtra} kierrosta.',
		'Ominaisuusvalikosta aloitetussa BOUNTY HUNTissa VOLLEY ja DUEL pysähtyvät useammin kuin Scatterien käynnistämässä.',
	],
	hi: [
		'WILD, Scatter को छोड़कर हर प्रतीक की जगह लेता है। WILD रीलों पर नहीं आता: यह केवल VOLLEY, DUEL और SLASH से बनता है। एक लाइन पर पाँच WILD {w5}× देते हैं।',
		'VOLLEY प्रतीक आने पर वह अपनी पूरी रील पर फैल जाता है, ×{multMin} से ×{multMax} तक का गुणक दिखाता है और 1 से {throws} ब्लेड फेंकता है। हर ब्लेड किसी दूसरी रील के एक प्रतीक को WILD बना देता है। फैली हुई पूरी रील WILD होती है और गुणक रखती है।',
		'जब DUEL प्रतीक ऐसी रील पर आता है जो जीतने वाली लाइन का हिस्सा है, तो वह पूरी रील पर फैल जाता है और दो तलवारबाज़ द्वंद्व करते हैं। दोनों ×{multMin} से ×{multMax} तक का गुणक दिखाते हैं; विजेता का गुणक रील पर रहता है। फैली हुई पूरी रील WILD होती है। जो DUEL प्रतीक जीतने वाली लाइन का हिस्सा नहीं बन सकता, वह नहीं फैलता। हारने वाले का गुणक लागू नहीं होता।',
		'रील गुणक',
		'लाइन का परिणाम उस लाइन की फैली हुई रीलों के गुणकों से गुणा होता है। यदि लाइन एक से अधिक फैली हुई रीलों से गुज़रती है, तो उनके गुणक पहले जोड़े जाते हैं। एक स्पिन में केवल एक तरह का विशेष प्रतीक (VOLLEY, DUEL या Scatter) आता है, प्रति रील अधिकतम एक।',
		'{sc} Scatter पर {fs} फ़्री स्पिन वाला BOUNTY HUNT मिलता है। {ssc} Scatter पर {fs} फ़्री स्पिन वाला SUPER BOUNTY HUNT मिलता है। Scatter का अपना कोई इनाम नहीं है।',
		'{fs} फ़्री स्पिन। VOLLEY अधिक बार आता है, और VOLLEY व DUEL के गुणक ऊँचे होते हैं। फ़्री स्पिन में 2 Scatter {re2} स्पिन और 3 Scatter {re3} स्पिन जोड़ते हैं।',
		'DUEL और Scatter के बिना {fs} फ़्री स्पिन। VOLLEY के ब्लेड से बना हर WILD मीटर का एक खाना भरता है। हर {step} खानों पर एक SLASH SPIN खुलता है और {plus} स्पिन जुड़ते हैं।',
		'SLASH SPIN एक अतिरिक्त स्पिन है जो फ़्री स्पिन खर्च नहीं करता। केवल SLASH प्रतीक आते हैं; हर एक ×{multMin} से ×{multMax} तक के गुणक वाली WILD रील बन जाता है। पहले SLASH SPIN में {kills} SLASH प्रतीक आते हैं और हर अगले में एक अधिक, अधिकतम {maxKills}। एक फ़ीचर में अधिकतम {maxSlash} SLASH SPIN खुल सकते हैं। जो SLASH प्रतीक जीतने वाली लाइन का हिस्सा नहीं बन सकता, वह नहीं फैलता।',
		'एक स्पिन जिसमें कम से कम 2 ब्लेड वाला VOLLEY पक्का है।',
		'एक स्पिन जिसमें 2 DUEL प्रतीक पक्के हैं।',
		'हर लाइन पर केवल सबसे ऊँचा परिणाम गिना जाता है। अधिकतम कुल इनाम: {max}×।',
		'फैलता है, गुणक दिखाता है और ब्लेड फेंककर प्रतीकों को WILD बनाता है।',
		'जीतने वाली लाइन पर फैलता है। विजेता का गुणक रील पर रहता है।',
		'केवल SLASH SPIN में। जीतने वाली लाइन पर गुणक वाली WILD रील बन जाता है।',
		'BOUNTY HUNT में जुड़ने वाले स्पिन की कोई सीमा नहीं है। SUPER BOUNTY HUNT अधिकतम {maxSlash} SLASH SPIN खोलता है, जो अधिकतम {maxExtra} स्पिन जोड़ते हैं।',
		'फ़ीचर मेनू से शुरू किए गए BOUNTY HUNT में VOLLEY और DUEL, Scatter से शुरू हुए BOUNTY HUNT की तुलना में अधिक बार आते हैं।',
	],
	ar: [
		'WILD يحل محل كل الرموز ما عدا Scatter. لا يظهر WILD من البكرات، بل ينشأ فقط عن طريق VOLLEY و DUEL و SLASH. خمسة رموز WILD على خط واحد تمنح {w5}×.',
		'عند ظهور رمز VOLLEY يتمدد ليملأ بكرته كاملة، ويعرض مضاعفًا من ×{multMin} إلى ×{multMax}، ويرمي من 1 إلى {throws} نصال. كل نصل يحوّل رمزًا واحدًا في بكرة أخرى إلى WILD. البكرة المتمددة كلها WILD وتحمل المضاعف.',
		'عند ظهور رمز DUEL على بكرة تشارك في خط رابح يتمدد ليملأ بكرته كاملة ويتبارز سيّافان. يعرض كل منهما مضاعفًا من ×{multMin} إلى ×{multMax}، ويبقى مضاعف الفائز على البكرة. البكرة المتمددة كلها WILD. رمز DUEL الذي لا يمكنه المشاركة في خط رابح لا يتمدد. مضاعف الخاسر لا يُطبَّق.',
		'مضاعفات البكرات',
		'تُضرب نتيجة الخط في مضاعفات البكرات المتمددة الواقعة على ذلك الخط. إذا مرّ الخط بأكثر من بكرة متمددة تُجمع مضاعفاتها أولًا. يظهر في كل دورة نوع واحد فقط من الرموز الخاصة (VOLLEY أو DUEL أو Scatter)، وبحد أقصى رمز واحد لكل بكرة.',
		'{sc} رموز Scatter تمنح BOUNTY HUNT مع {fs} دورات مجانية. {ssc} رموز Scatter تمنح SUPER BOUNTY HUNT مع {fs} دورات مجانية. ليس لرمز Scatter جائزة خاصة به.',
		'{fs} دورات مجانية. يظهر VOLLEY أكثر، ويحمل VOLLEY و DUEL مضاعفات أعلى. رمزا Scatter في دورة مجانية يضيفان {re2} دورات، وثلاثة رموز تضيف {re3} دورات.',
		'{fs} دورات مجانية بلا DUEL ولا Scatter. كل WILD تنشئه نصال VOLLEY يملأ خانة واحدة في العدّاد. كل {step} خانات تفتح SLASH SPIN وتضيف {plus} دورات.',
		'SLASH SPIN دورة إضافية لا تستهلك دورة مجانية. تظهر رموز SLASH فقط، ويتمدد كل منها إلى بكرة WILD بمضاعف من ×{multMin} إلى ×{multMax}. في أول SLASH SPIN يظهر {kills} من رموز SLASH، وفي كل دورة لاحقة رمز إضافي، بحد أقصى {maxKills}. يمكن فتح {maxSlash} دورات SLASH SPIN على الأكثر في الميزة الواحدة. رمز SLASH الذي لا يمكنه المشاركة في خط رابح لا يتمدد.',
		'دورة واحدة مع VOLLEY مضمون بنصلين على الأقل.',
		'دورة واحدة مع رمزي DUEL مضمونين.',
		'تُحتسب أعلى نتيجة فقط في كل خط. الحد الأقصى للجائزة الإجمالية: {max}×.',
		'يتمدد ويعرض مضاعفًا ويرمي نصالًا تحوّل الرموز إلى WILD.',
		'يتمدد على خط رابح. يبقى مضاعف الفائز على البكرة.',
		'في SLASH SPIN فقط. يتمدد على خط رابح إلى بكرة WILD بمضاعف.',
		'لا حدّ لعدد الدورات المضافة في BOUNTY HUNT. يفتح SUPER BOUNTY HUNT {maxSlash} دورات SLASH SPIN على الأكثر، وتضيف {maxExtra} دورات على الأكثر.',
		'في BOUNTY HUNT الذي يبدأ من قائمة الميزات يظهر VOLLEY و DUEL أكثر مما في الذي تُفعِّله رموز Scatter.',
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
	const vars: Record<string, string | number> = { ...base, w5: wildFive(), maxExtra: base.maxSlash * base.plus };
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	return {
		wild: t[0],
		sections: [
			{ title: 'VOLLEY', body: [t[1]] },
			{ title: 'DUEL', body: [t[2]] },
			{ title: t[3], body: [t[4]] },
			{ title: 'BOUNTY HUNT', body: [t[5], t[6]] },
			{ title: 'SUPER BOUNTY HUNT', body: [t[7]] },
			{ title: 'SLASH SPIN', body: [t[8]] },
		],
		scatter: () => t[5],
		tiers: [`${t[6]} ${t[16]}`, t[7], t[9], t[10]],
		limits: t[15],
		special: { FIRE: t[12], VS: t[13], KILL: t[14] },
		symbols: {
			...SYMBOL_NAMES[key],
			L1: 'A', L2: 'K', L3: 'Q', L4: 'J',
			W: 'WILD', FIRE: 'VOLLEY', VS: 'DUEL', KILL: 'SLASH',
		},
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: COPY[key][11].replace('{max}', max),
	};
};
