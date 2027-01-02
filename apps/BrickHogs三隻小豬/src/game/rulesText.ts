import config from './config';
import { FEATURE_NAMES, HOUSE_RULES, featureTextVars } from './featureRules';
import { MODE_FIGURES } from './modeText';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * Brick Hogs's own sentences for the rules page, the pay table and the feature cards, in every UI language
 * (the houses, the wolf, the multiplier). Every figure is a
 * {placeholder} filled from the math's figures below, featureTextVars and modeText.ts MODE_FIGURES. Feature
 * names (FEATURE_NAMES), WILD and Scatter stay the same in every language as on the board.
 *
 * English is the master and what social play reads, so it avoids the restricted words (no bet / buy / pay /
 * cost / cash): awards only (design/check_social_words.mjs rule 6 scans it).
 */
export type RulesSection = { title: string; body: readonly string[] };
export type GameText = {
	/** the WILD section's text */
	wild: string;
	/** feature sections of the rules page, in reading order */
	sections: readonly RulesSection[];
	/** the Scatter line (pay table and intro card) */
	scatter: (n?: number) => string;
	/** one line per buy card: STRAW NIGHT, BRICK NIGHT, WOLF MOON */
	tiers: readonly [string, string, string];
	/** how many spins the feature can have */
	limits: string;
	/** short pay-table lines of the symbols that have no line award of their own */
	special: Record<string, string>;
	symbols: Record<string, string>;
	/** title of the pig pick section (pick cards, intro card) */
	pickTitle: string;
	ptFoot: (max: string) => string;
};


type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'L1' | 'L2' | 'L3' | 'L4' | 'HOUSE' | 'S';
const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: "Cauldron", H2: "Weathercock", H3: "Bellows", H4: "Lantern", H5: "Fruit Basket", L1: "Acorn", L2: "Turnip", L3: "Mushroom", L4: "Clover", HOUSE: "House", S: "Story Book — Scatter" },
	zh: { H1: "大鍋", H2: "風向雞", H3: "風箱", H4: "燈籠", H5: "水果籃", L1: "橡果", L2: "蕪菁", L3: "蘑菇", L4: "幸運草", HOUSE: "房子", S: "立體書 — Scatter" },
	de: { H1: "Kessel", H2: "Wetterhahn", H3: "Blasebalg", H4: "Laterne", H5: "Obstkorb", L1: "Eichel", L2: "Rübe", L3: "Pilz", L4: "Kleeblatt", HOUSE: "Haus", S: "Märchenbuch — Scatter" },
	fr: { H1: "Chaudron", H2: "Girouette", H3: "Soufflet", H4: "Lanterne", H5: "Panier de fruits", L1: "Gland", L2: "Navet", L3: "Champignon", L4: "Trèfle", HOUSE: "Maison", S: "Livre de contes — Scatter" },
	es: { H1: "Caldero", H2: "Veleta", H3: "Fuelle", H4: "Farol", H5: "Cesta de fruta", L1: "Bellota", L2: "Nabo", L3: "Seta", L4: "Trébol", HOUSE: "Casa", S: "Libro de cuentos — Scatter" },
	pt: { H1: "Caldeirão", H2: "Cata-vento", H3: "Fole", H4: "Lanterna", H5: "Cesta de frutas", L1: "Bolota", L2: "Nabo", L3: "Cogumelo", L4: "Trevo", HOUSE: "Casa", S: "Livro de histórias — Scatter" },
	ja: { H1: "大鍋", H2: "風見鶏", H3: "ふいご", H4: "ランタン", H5: "果物かご", L1: "どんぐり", L2: "カブ", L3: "キノコ", L4: "クローバー", HOUSE: "家", S: "とびだす絵本 — Scatter" },
	ko: { H1: "가마솥", H2: "풍향계 수탉", H3: "풀무", H4: "등불", H5: "과일 바구니", L1: "도토리", L2: "순무", L3: "버섯", L4: "클로버", HOUSE: "집", S: "이야기책 — Scatter" },
	id: { H1: "Kuali", H2: "Penunjuk angin", H3: "Puputan", H4: "Lentera", H5: "Keranjang buah", L1: "Biji ek", L2: "Lobak", L3: "Jamur", L4: "Semanggi", HOUSE: "Rumah", S: "Buku cerita — Scatter" },
	vi: { H1: "Nồi lớn", H2: "Gà chỉ gió", H3: "Ống bễ", H4: "Đèn lồng", H5: "Giỏ trái cây", L1: "Quả sồi", L2: "Củ cải", L3: "Nấm", L4: "Cỏ ba lá", HOUSE: "Ngôi nhà", S: "Sách truyện — Scatter" },
	tr: { H1: "Kazan", H2: "Rüzgâr horozu", H3: "Körük", H4: "Fener", H5: "Meyve sepeti", L1: "Meşe palamudu", L2: "Şalgam", L3: "Mantar", L4: "Yonca", HOUSE: "Ev", S: "Masal kitabı — Scatter" },
	ru: { H1: "Котёл", H2: "Флюгер", H3: "Мехи", H4: "Фонарь", H5: "Корзина фруктов", L1: "Жёлудь", L2: "Репа", L3: "Гриб", L4: "Клевер", HOUSE: "Дом", S: "Книга сказок — Scatter" },
	pl: { H1: "Kocioł", H2: "Kurek na dachu", H3: "Miech", H4: "Latarnia", H5: "Kosz owoców", L1: "Żołądź", L2: "Rzepa", L3: "Grzyb", L4: "Koniczyna", HOUSE: "Dom", S: "Księga bajek — Scatter" },
	fi: { H1: "Pata", H2: "Tuulikukko", H3: "Palkeet", H4: "Lyhty", H5: "Hedelmäkori", L1: "Terho", L2: "Nauris", L3: "Sieni", L4: "Apila", HOUSE: "Talo", S: "Satukirja – Scatter" },
	hi: { H1: "कड़ाह", H2: "पवन-मुर्गा", H3: "धौंकनी", H4: "लालटेन", H5: "फलों की टोकरी", L1: "बलूत का फल", L2: "शलजम", L3: "मशरूम", L4: "तिपतिया", HOUSE: "घर", S: "कहानी की किताब — Scatter" },
	ar: { H1: "قِدر", H2: "ديك الرياح", H3: "منفاخ", H4: "فانوس", H5: "سلة فاكهة", L1: "بلوط", L2: "لفت", L3: "فطر", L4: "برسيم", HOUSE: "منزل", S: "كتاب القصص — Scatter" },
};

/**
 * Per language, read by position (new slots go at the end):
 *  0 WILD                1 houses               2 the wolf in the base game   3 title "The wolf and the multiplier"
 *  4 the multiplier      5 Scatter              6 {fg}                        7 {sfg}
 *  8 {mfg}               9 the pick (looks only) 10 pay-table foot            11 house short
 * 12 wolf short         13 title of the pick    14 limits                     15 {fg} card line
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		"WILD substitutes for every symbol except Scatter. WILD never lands on the reels: houses make it. Five WILD on a line award {w5}×.",
		"After a spin lands, houses can go up on the board. A house covers one cell and that cell is WILD. Houses are straw, wood or brick.",
		"Base game: while a house stands, the wolf blows, up to {blows} times per spin. Straw falls, wood is left as straw, brick holds. If any house still stands, the multiplier climbs one step and all other cells respin. No new houses go up on a respin, and no Scatters land.",
		"The wolf and the multiplier",
		"Every spin in the base game starts at ×1. The steps are {ladder}. The multiplier applies to every line win on the board.",
		"{sc} or more Scatters award {fg} with {fs} free spins. Scatter has no award of its own.",
		"{fs} free spins, starting with {fgK} brick house and ×{fgM}. Houses and the multiplier stay until the end. Building on straw or wood makes that house one step stronger; building on brick adds a chimney and the multiplier climbs one step. After every {every} spins, while spins are left, the wolf blows: if any house still stands, the multiplier climbs one step.",
		"Same as {fg}, starting with {sfgK} brick houses and ×{sfgM}.",
		"Same as {fg}, starting with {mfgK} brick houses and ×{mfgM}.",
		"Choose one of the three pigs before the first spin. Your choice changes only who stands beside the board. Results, odds and RTP are the same.",
		"Only the highest result on each line counts. Maximum total award: {max}×.",
		"Covers one cell and makes it WILD.",
		"Blows houses down. If one still stands, the multiplier climbs.",
		"Choose your pig",
		"Free spins are not retriggered: {fs} in total.",
		"{fs} free spins. Houses and the multiplier stay until the end.",
	],
	zh: [
		"WILD 可代替 Scatter 以外的所有圖案。WILD 不會從轉輪落下，只由房子產生。一條線上五個 WILD 可得 {w5} 倍。",
		"轉輪停下後，盤面上可能蓋起房子。一間房子占一格，該格就是 WILD。房子分草屋、木屋、磚屋三種。",
		"主遊戲：只要盤面上有房子，大野狼就會吹氣，每轉最多 {blows} 次。草屋倒塌，木屋變成草屋，磚屋不倒。吹完還有房子，倍率升一級，其餘格子重轉。重轉時不會再蓋房子，也不會出現 Scatter。",
		"大野狼與倍率",
		"主遊戲每轉從 ×1 開始。倍率級數為 {ladder}。盤面上每條得獎線都乘上目前倍率。",
		"{sc} 個以上 Scatter 觸發 {fg}，獲得 {fs} 次免費旋轉。Scatter 本身沒有獎金。",
		"{fs} 次免費旋轉，開場有 {fgK} 間磚屋、倍率 ×{fgM}。房子與倍率保留到結束。蓋在草屋或木屋上會升一級；蓋在磚屋上會加煙囪，倍率升一級。每 {every} 轉後，只要還有剩餘轉數，大野狼就會吹氣：還有房子沒倒，倍率就升一級。",
		"與 {fg} 相同，開場有 {sfgK} 間磚屋、倍率 ×{sfgM}。",
		"與 {fg} 相同，開場有 {mfgK} 間磚屋、倍率 ×{mfgM}。",
		"第一次旋轉前從三隻小豬中選一隻。選擇只改變站在盤面旁的角色，結果、機率與 RTP 完全相同。",
		"每條線只計最高的一組。最高總獎金：{max} 倍。",
		"占一格，該格變成 WILD。",
		"吹倒房子；還有房子沒倒，倍率就上升。",
		"選擇你的小豬",
		"免費旋轉不會再次觸發，共 {fs} 次。",
		"{fs} 次免費旋轉，房子與倍率保留到結束。",
	],
	de: [
		"WILD ersetzt jedes Symbol außer Scatter. WILD landet nie auf den Walzen: Häuser erzeugen es. Fünf WILD auf einer Linie bringen {w5}×.",
		"Nach dem Stopp können Häuser auf dem Feld entstehen. Ein Haus belegt eine Zelle, und diese Zelle ist WILD. Es gibt Häuser aus Stroh, Holz und Stein.",
		"Basisspiel: Solange ein Haus steht, pustet der Wolf, bis zu {blows}-mal pro Drehung. Stroh fällt, Holz wird zu Stroh, Stein hält. Steht danach noch ein Haus, steigt der Multiplikator um eine Stufe und alle anderen Zellen drehen erneut. Dabei entstehen keine neuen Häuser und es landen keine Scatter.",
		"Der Wolf und der Multiplikator",
		"Jede Drehung im Basisspiel beginnt bei ×1. Die Stufen sind {ladder}. Der Multiplikator gilt für jeden Liniengewinn auf dem Feld.",
		"{sc} oder mehr Scatter lösen {fg} mit {fs} Freispielen aus. Scatter hat keinen eigenen Gewinn.",
		"{fs} Freispiele, Beginn mit {fgK} Steinhaus und ×{fgM}. Häuser und Multiplikator bleiben bis zum Ende. Auf Stroh oder Holz gebaut, wird das Haus eine Stufe stärker; auf Stein kommt ein Schornstein dazu und der Multiplikator steigt um eine Stufe. Nach je {every} Drehungen pustet der Wolf, solange noch Drehungen übrig sind: Steht noch ein Haus, steigt der Multiplikator um eine Stufe.",
		"Wie {fg}, Beginn mit {sfgK} Steinhäusern und ×{sfgM}.",
		"Wie {fg}, Beginn mit {mfgK} Steinhäusern und ×{mfgM}.",
		"Wähle vor der ersten Drehung eines der drei Schweinchen. Die Wahl ändert nur, wer neben dem Feld steht. Ergebnisse, Chancen und RTP sind gleich.",
		"Pro Linie zählt nur der höchste Gewinn. Maximaler Gesamtgewinn: {max}×.",
		"Belegt eine Zelle und macht sie WILD.",
		"Pustet Häuser um. Steht noch eines, steigt der Multiplikator.",
		"Wähle dein Schweinchen",
		"Freispiele werden nicht erneut ausgelöst: insgesamt {fs}.",
		"{fs} Freispiele. Häuser und Multiplikator bleiben bis zum Ende.",
	],
	fr: [
		"WILD remplace tous les symboles sauf Scatter. WILD ne tombe jamais sur les rouleaux : ce sont les maisons qui le créent. Cinq WILD sur une ligne rapportent {w5}×.",
		"Après l’arrêt des rouleaux, des maisons peuvent se construire sur la grille. Une maison occupe une case, et cette case est WILD. Les maisons sont en paille, en bois ou en brique.",
		"Jeu de base : tant qu’une maison est debout, le loup souffle, jusqu’à {blows} fois par tour. La paille s’envole, le bois devient paille, la brique tient. S’il reste une maison, le multiplicateur monte d’un cran et toutes les autres cases retournent. Aucune nouvelle maison ni aucun Scatter pendant ces relances.",
		"Le loup et le multiplicateur",
		"Chaque tour du jeu de base commence à ×1. Les crans sont {ladder}. Le multiplicateur s’applique à chaque gain de ligne.",
		"{sc} Scatter ou plus déclenchent {fg} avec {fs} tours gratuits. Scatter n’a pas de gain propre.",
		"{fs} tours gratuits, avec au départ {fgK} maison en brique et ×{fgM}. Les maisons et le multiplicateur restent jusqu’à la fin. Construire sur la paille ou le bois renforce la maison d’un cran ; sur la brique, une cheminée s’ajoute et le multiplicateur monte d’un cran. Tous les {every} tours, tant qu’il reste des tours, le loup souffle : s’il reste une maison, le multiplicateur monte d’un cran.",
		"Comme {fg}, avec au départ {sfgK} maisons en brique et ×{sfgM}.",
		"Comme {fg}, avec au départ {mfgK} maisons en brique et ×{mfgM}.",
		"Choisissez l’un des trois petits cochons avant le premier tour. Votre choix change seulement qui se tient près de la grille. Résultats, probabilités et RTP sont identiques.",
		"Seul le gain le plus élevé de chaque ligne compte. Gain total maximal : {max}×.",
		"Occupe une case et la rend WILD.",
		"Renverse les maisons. S’il en reste une, le multiplicateur monte.",
		"Choisissez votre cochon",
		"Les tours gratuits ne se redéclenchent pas : {fs} au total.",
		"{fs} tours gratuits. Maisons et multiplicateur restent jusqu’à la fin.",
	],
	es: [
		"WILD sustituye a todos los símbolos excepto Scatter. WILD nunca cae en los rodillos: lo crean las casas. Cinco WILD en una línea dan {w5}×.",
		"Cuando paran los rodillos pueden levantarse casas en el tablero. Una casa ocupa una casilla, y esa casilla es WILD. Las casas son de paja, madera o ladrillo.",
		"Juego base: mientras haya una casa en pie, el lobo sopla, hasta {blows} veces por giro. La paja cae, la madera queda en paja, el ladrillo aguanta. Si aún queda una casa, el multiplicador sube un nivel y las demás casillas vuelven a girar. En esos giros no se levantan casas nuevas ni salen Scatter.",
		"El lobo y el multiplicador",
		"Cada giro del juego base empieza en ×1. Los niveles son {ladder}. El multiplicador se aplica a cada premio de línea.",
		"{sc} o más Scatter activan {fg} con {fs} giros gratis. Scatter no tiene premio propio.",
		"{fs} giros gratis, empezando con {fgK} casa de ladrillo y ×{fgM}. Las casas y el multiplicador se quedan hasta el final. Construir sobre paja o madera refuerza la casa un nivel; sobre ladrillo se añade una chimenea y el multiplicador sube un nivel. Cada {every} giros, si quedan giros, el lobo sopla: si aún queda una casa en pie, el multiplicador sube un nivel.",
		"Igual que {fg}, empezando con {sfgK} casas de ladrillo y ×{sfgM}.",
		"Igual que {fg}, empezando con {mfgK} casas de ladrillo y ×{mfgM}.",
		"Elige uno de los tres cerditos antes del primer giro. Tu elección solo cambia quién está junto al tablero. Resultados, probabilidades y RTP son iguales.",
		"En cada línea solo cuenta el premio más alto. Premio total máximo: {max}×.",
		"Ocupa una casilla y la vuelve WILD.",
		"Derriba casas. Si alguna sigue en pie, sube el multiplicador.",
		"Elige tu cerdito",
		"Los giros gratis no se reactivan: {fs} en total.",
		"{fs} giros gratis. Las casas y el multiplicador se quedan hasta el final.",
	],
	pt: [
		"WILD substitui todos os símbolos, exceto Scatter. WILD nunca cai nos rolos: são as casas que o criam. Cinco WILD em uma linha dão {w5}×.",
		"Quando os rolos param, casas podem surgir no tabuleiro. Uma casa ocupa uma posição, e essa posição é WILD. As casas são de palha, madeira ou tijolo.",
		"Jogo base: enquanto houver uma casa de pé, o lobo sopra, até {blows} vezes por giro. A palha cai, a madeira vira palha, o tijolo resiste. Se ainda restar uma casa, o multiplicador sobe um nível e as outras posições giram de novo. Nesses giros não surgem casas novas nem Scatters.",
		"O lobo e o multiplicador",
		"Cada giro do jogo base começa em ×1. Os níveis são {ladder}. O multiplicador vale para cada prêmio de linha.",
		"{sc} ou mais Scatters ativam {fg} com {fs} giros grátis. Scatter não tem prêmio próprio.",
		"{fs} giros grátis, começando com {fgK} casa de tijolo e ×{fgM}. As casas e o multiplicador ficam até o fim. Construir sobre palha ou madeira deixa a casa um nível mais forte; sobre tijolo entra uma chaminé e o multiplicador sobe um nível. A cada {every} giros, enquanto restarem giros, o lobo sopra: se ainda houver uma casa de pé, o multiplicador sobe um nível.",
		"Igual a {fg}, começando com {sfgK} casas de tijolo e ×{sfgM}.",
		"Igual a {fg}, começando com {mfgK} casas de tijolo e ×{mfgM}.",
		"Escolha um dos três porquinhos antes do primeiro giro. A escolha só muda quem fica ao lado do tabuleiro. Resultados, probabilidades e RTP são iguais.",
		"Só o maior prêmio de cada linha conta. Prêmio total máximo: {max}×.",
		"Ocupa uma posição e a torna WILD.",
		"Derruba casas. Se alguma ficar de pé, o multiplicador sobe.",
		"Escolha o seu porquinho",
		"Os giros grátis não são reativados: {fs} no total.",
		"{fs} giros grátis. As casas e o multiplicador ficam até o fim.",
	],
	ja: [
		"WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールには出現せず、家が作ります。ライン上にWILDが5つで{w5}倍。",
		"リールが止まったあと、盤面に家が建つことがあります。家は1マスを占め、そのマスはWILDになります。家はわら、木、レンガの3種類です。",
		"ベースゲーム：家が残っているかぎりオオカミが息を吹きます（1スピン最大{blows}回）。わらの家は倒れ、木の家はわらの家になり、レンガの家は倒れません。家が残ればマルチプライヤーが1段上がり、ほかのマスが再スピンします。再スピンでは新しい家は建たず、Scatterも出ません。",
		"オオカミとマルチプライヤー",
		"ベースゲームは毎スピン×1から始まります。段階は{ladder}。盤面のすべてのライン配当に適用されます。",
		"Scatterが{sc}個以上で{fg}が発動し、フリースピン{fs}回を獲得します。Scatter自体に配当はありません。",
		"フリースピン{fs}回。レンガの家{fgK}軒と×{fgM}から始まります。家とマルチプライヤーは最後まで残ります。わらや木の家の上に建てると1段強くなり、レンガの家の上では煙突が付いてマルチプライヤーが1段上がります。{every}スピンごとに、残りスピンがあればオオカミが息を吹き、家が残ればマルチプライヤーが1段上がります。",
		"{fg}と同じルールで、レンガの家{sfgK}軒と×{sfgM}から始まります。",
		"{fg}と同じルールで、レンガの家{mfgK}軒と×{mfgM}から始まります。",
		"最初のスピンの前に3匹の子ぶたから1匹を選びます。変わるのは盤面の横に立つキャラクターだけで、結果・確率・RTPは同じです。",
		"各ラインで最も高い配当だけが有効です。最大合計配当：{max}倍。",
		"1マスを占め、そのマスをWILDにします。",
		"家を吹き倒します。1軒でも残ればマルチプライヤーが上がります。",
		"子ぶたを選ぼう",
		"フリースピンの再発動はありません。合計{fs}回です。",
		"フリースピン{fs}回。家とマルチプライヤーは最後まで残ります。",
	],
	ko: [
		"WILD는 Scatter를 제외한 모든 심볼을 대신합니다. WILD는 릴에 나오지 않고 집이 만듭니다. 한 라인에 WILD 5개면 {w5}배입니다.",
		"릴이 멈춘 뒤 보드에 집이 지어질 수 있습니다. 집은 한 칸을 차지하며 그 칸은 WILD가 됩니다. 집은 짚, 나무, 벽돌 세 가지입니다.",
		"기본 게임: 집이 서 있는 동안 늑대가 바람을 붑니다(스핀당 최대 {blows}회). 짚집은 무너지고, 나무집은 짚집이 되며, 벽돌집은 버팁니다. 집이 남아 있으면 배수가 한 단계 오르고 나머지 칸이 다시 돕니다. 이때는 새 집이 지어지지 않고 Scatter도 나오지 않습니다.",
		"늑대와 배수",
		"기본 게임은 매 스핀 ×1에서 시작합니다. 단계는 {ladder}입니다. 배수는 보드의 모든 라인 상금에 적용됩니다.",
		"Scatter {sc}개 이상이면 {fg}가 시작되고 프리 스핀 {fs}회를 받습니다. Scatter 자체 상금은 없습니다.",
		"프리 스핀 {fs}회. 벽돌집 {fgK}채와 ×{fgM}로 시작합니다. 집과 배수는 끝까지 유지됩니다. 짚집이나 나무집 위에 지으면 한 단계 튼튼해지고, 벽돌집 위에는 굴뚝이 생기며 배수가 한 단계 오릅니다. {every}스핀마다 남은 스핀이 있으면 늑대가 바람을 붑니다. 집이 남아 있으면 배수가 한 단계 오릅니다.",
		"{fg}와 같으며 벽돌집 {sfgK}채와 ×{sfgM}로 시작합니다.",
		"{fg}와 같으며 벽돌집 {mfgK}채와 ×{mfgM}로 시작합니다.",
		"첫 스핀 전에 아기 돼지 세 마리 중 하나를 고르세요. 보드 옆에 서는 캐릭터만 바뀌며 결과, 확률, RTP는 같습니다.",
		"라인마다 가장 높은 상금만 인정됩니다. 최대 총 상금: {max}배.",
		"한 칸을 차지하고 그 칸을 WILD로 만듭니다.",
		"집을 불어 무너뜨립니다. 하나라도 남으면 배수가 오릅니다.",
		"돼지를 고르세요",
		"프리 스핀은 다시 발동하지 않습니다. 총 {fs}회입니다.",
		"프리 스핀 {fs}회. 집과 배수가 끝까지 유지됩니다.",
	],
	id: [
		"WILD menggantikan semua simbol kecuali Scatter. WILD tidak pernah mendarat di gulungan: rumah yang membuatnya. Lima WILD pada satu garis memberi {w5}×.",
		"Setelah gulungan berhenti, rumah bisa berdiri di papan. Satu rumah menempati satu petak, dan petak itu menjadi WILD. Rumah terbuat dari jerami, kayu, atau bata.",
		"Permainan dasar: selama ada rumah berdiri, serigala meniup, hingga {blows} kali per putaran. Jerami roboh, kayu menjadi jerami, bata bertahan. Jika masih ada rumah, pengganda naik satu tingkat dan petak lain berputar lagi. Pada putaran ulang tidak ada rumah baru dan tidak ada Scatter.",
		"Serigala dan pengganda",
		"Setiap putaran permainan dasar dimulai dari ×1. Tingkatnya {ladder}. Pengganda berlaku untuk setiap hadiah garis.",
		"{sc} Scatter atau lebih memicu {fg} dengan {fs} putaran gratis. Scatter tidak punya hadiah sendiri.",
		"{fs} putaran gratis, dimulai dengan {fgK} rumah bata dan ×{fgM}. Rumah dan pengganda bertahan sampai akhir. Membangun di atas jerami atau kayu membuat rumah satu tingkat lebih kuat; di atas bata, cerobong ditambahkan dan pengganda naik satu tingkat. Setiap {every} putaran, selama masih ada putaran tersisa, serigala meniup: jika masih ada rumah, pengganda naik satu tingkat.",
		"Sama seperti {fg}, dimulai dengan {sfgK} rumah bata dan ×{sfgM}.",
		"Sama seperti {fg}, dimulai dengan {mfgK} rumah bata dan ×{mfgM}.",
		"Pilih satu dari tiga babi kecil sebelum putaran pertama. Pilihan hanya mengubah siapa yang berdiri di samping papan. Hasil, peluang, dan RTP sama.",
		"Hanya hadiah tertinggi pada setiap garis yang dihitung. Total hadiah maksimum: {max}×.",
		"Menempati satu petak dan membuatnya WILD.",
		"Merobohkan rumah. Jika masih ada yang berdiri, pengganda naik.",
		"Pilih babi Anda",
		"Putaran gratis tidak dipicu ulang: total {fs}.",
		"{fs} putaran gratis. Rumah dan pengganda bertahan sampai akhir.",
	],
	vi: [
		"WILD thay thế mọi biểu tượng trừ Scatter. WILD không bao giờ rơi trên cuộn: các ngôi nhà tạo ra nó. Năm WILD trên một đường được {w5}×.",
		"Sau khi cuộn dừng, nhà có thể mọc lên trên bảng. Mỗi ngôi nhà chiếm một ô và ô đó là WILD. Nhà làm bằng rơm, gỗ hoặc gạch.",
		"Trò chơi cơ bản: khi còn nhà đứng vững, con sói thổi, tối đa {blows} lần mỗi lượt quay. Nhà rơm đổ, nhà gỗ thành nhà rơm, nhà gạch đứng vững. Nếu còn nhà, hệ số nhân tăng một bậc và các ô khác quay lại. Khi quay lại không có nhà mới và không có Scatter.",
		"Con sói và hệ số nhân",
		"Mỗi lượt quay cơ bản bắt đầu ở ×1. Các bậc là {ladder}. Hệ số nhân áp dụng cho mọi giải thưởng trên đường.",
		"{sc} Scatter trở lên kích hoạt {fg} với {fs} lượt quay miễn phí. Scatter không có giải riêng.",
		"{fs} lượt quay miễn phí, bắt đầu với {fgK} nhà gạch và ×{fgM}. Nhà và hệ số nhân được giữ đến hết. Xây trên nhà rơm hoặc gỗ giúp nhà chắc thêm một bậc; trên nhà gạch thì thêm ống khói và hệ số nhân tăng một bậc. Sau mỗi {every} lượt, khi vẫn còn lượt, con sói thổi: nếu còn nhà, hệ số nhân tăng một bậc.",
		"Giống {fg}, bắt đầu với {sfgK} nhà gạch và ×{sfgM}.",
		"Giống {fg}, bắt đầu với {mfgK} nhà gạch và ×{mfgM}.",
		"Chọn một trong ba chú heo trước lượt quay đầu tiên. Lựa chọn chỉ thay đổi nhân vật đứng cạnh bảng. Kết quả, xác suất và RTP như nhau.",
		"Mỗi đường chỉ tính giải cao nhất. Tổng giải tối đa: {max}×.",
		"Chiếm một ô và biến ô đó thành WILD.",
		"Thổi đổ nhà. Nếu còn nhà đứng vững, hệ số nhân tăng.",
		"Chọn chú heo của bạn",
		"Lượt quay miễn phí không kích hoạt lại: tổng cộng {fs}.",
		"{fs} lượt quay miễn phí. Nhà và hệ số nhân được giữ đến hết.",
	],
	tr: [
		"WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralara hiç düşmez: onu evler oluşturur. Bir hatta beş WILD {w5}× kazandırır.",
		"Makaralar durduktan sonra tahtada evler kurulabilir. Bir ev bir hücreyi kaplar ve o hücre WILD olur. Evler saman, ahşap veya tuğladır.",
		"Ana oyun: ayakta ev oldukça kurt üfler, dönüş başına en çok {blows} kez. Saman yıkılır, ahşap samana döner, tuğla dayanır. Hâlâ ev varsa çarpan bir basamak yükselir ve diğer tüm hücreler yeniden döner. Bu dönüşlerde yeni ev kurulmaz ve Scatter düşmez.",
		"Kurt ve çarpan",
		"Ana oyunda her dönüş ×1 ile başlar. Basamaklar: {ladder}. Çarpan tahtadaki her hat kazancına uygulanır.",
		"{sc} veya daha fazla Scatter, {fs} bedava dönüşle {fg} özelliğini başlatır. Scatter’ın kendi ödülü yoktur.",
		"{fs} bedava dönüş; {fgK} tuğla ev ve ×{fgM} ile başlar. Evler ve çarpan sona kadar kalır. Saman veya ahşap üzerine kurulan ev bir basamak güçlenir; tuğlanın üzerine baca eklenir ve çarpan bir basamak yükselir. Her {every} dönüşten sonra, dönüş kaldıkça kurt üfler: hâlâ ev varsa çarpan bir basamak yükselir.",
		"{fg} ile aynı; {sfgK} tuğla ev ve ×{sfgM} ile başlar.",
		"{fg} ile aynı; {mfgK} tuğla ev ve ×{mfgM} ile başlar.",
		"İlk dönüşten önce üç küçük domuzdan birini seçin. Seçim yalnızca tahtanın yanında duranı değiştirir. Sonuçlar, olasılıklar ve RTP aynıdır.",
		"Her hatta yalnızca en yüksek kazanç geçerlidir. Maksimum toplam ödül: {max}×.",
		"Bir hücreyi kaplar ve WILD yapar.",
		"Evleri üfleyip yıkar. Biri ayakta kalırsa çarpan yükselir.",
		"Domuzunu seç",
		"Bedava dönüşler yeniden tetiklenmez: toplam {fs}.",
		"{fs} bedava dönüş. Evler ve çarpan sona kadar kalır.",
	],
	ru: [
		"WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его создают дома. Пять WILD на линии дают {w5}×.",
		"После остановки барабанов на поле могут появиться дома. Дом занимает одну ячейку, и она становится WILD. Дома бывают из соломы, дерева и кирпича.",
		"Основная игра: пока стоит хотя бы один дом, волк дует, до {blows} раз за вращение. Солома падает, дерево становится соломой, кирпич держится. Если дом остался, множитель растёт на ступень, а остальные ячейки вращаются снова. При этом новые дома не строятся и Scatter не выпадает.",
		"Волк и множитель",
		"Каждое вращение основной игры начинается с ×1. Ступени: {ladder}. Множитель действует на каждый выигрыш по линии.",
		"{sc} или больше Scatter запускают {fg} с {fs} бесплатными вращениями. У Scatter нет собственного выигрыша.",
		"{fs} бесплатных вращений. Кирпичных домов в начале: {fgK}, множитель ×{fgM}. Дома и множитель сохраняются до конца. Постройка на соломе или дереве укрепляет дом на ступень; на кирпиче появляется труба, и множитель растёт на ступень. Через каждые {every} вращения, пока они остаются, волк дует: если дом устоял, множитель растёт на ступень.",
		"Как {fg}, но кирпичных домов в начале {sfgK}, множитель ×{sfgM}.",
		"Как {fg}, но кирпичных домов в начале {mfgK}, множитель ×{mfgM}.",
		"Перед первым вращением выберите одного из трёх поросят. Выбор меняет только того, кто стоит рядом с полем. Результаты, вероятности и RTP одинаковы.",
		"На каждой линии засчитывается только наибольший выигрыш. Максимальный общий выигрыш: {max}×.",
		"Занимает одну ячейку и делает её WILD.",
		"Сдувает дома. Если дом устоял, множитель растёт.",
		"Выберите поросёнка",
		"Бесплатные вращения не запускаются повторно: всего {fs}.",
		"{fs} бесплатных вращений. Дома и множитель сохраняются до конца.",
	],
	pl: [
		"WILD zastępuje każdy symbol oprócz Scattera. WILD nigdy nie spada na bębny: tworzą go domy. Pięć WILD na linii daje {w5}×.",
		"Po zatrzymaniu bębnów na planszy mogą stanąć domy. Dom zajmuje jedno pole i to pole jest WILD. Domy są ze słomy, drewna lub cegły.",
		"Gra podstawowa: dopóki stoi jakiś dom, wilk dmucha, do {blows} razy na spin. Słoma pada, drewno zmienia się w słomę, cegła wytrzymuje. Jeśli dom nadal stoi, mnożnik rośnie o stopień, a pozostałe pola kręcą się ponownie. Wtedy nie powstają nowe domy i nie spadają Scattery.",
		"Wilk i mnożnik",
		"Każdy spin gry podstawowej zaczyna się od ×1. Stopnie: {ladder}. Mnożnik działa na każdą wygraną na linii.",
		"{sc} lub więcej Scatterów uruchamia {fg} z {fs} darmowymi spinami. Scatter nie ma własnej wygranej.",
		"{fs} darmowych spinów. Liczba ceglanych domów na start: {fgK}, mnożnik ×{fgM}. Domy i mnożnik zostają do końca. Budowa na słomie lub drewnie wzmacnia dom o stopień; na cegle dochodzi komin i mnożnik rośnie o stopień. Co {every} spiny, dopóki są spiny, wilk dmucha: jeśli dom nadal stoi, mnożnik rośnie o stopień.",
		"Jak {fg}, ale ceglanych domów na start jest {sfgK}, a mnożnik to ×{sfgM}.",
		"Jak {fg}, ale ceglanych domów na start jest {mfgK}, a mnożnik to ×{mfgM}.",
		"Przed pierwszym spinem wybierz jedną z trzech świnek. Wybór zmienia tylko to, kto stoi obok planszy. Wyniki, szanse i RTP są takie same.",
		"Na każdej linii liczy się tylko najwyższa wygrana. Maksymalna łączna wygrana: {max}×.",
		"Zajmuje jedno pole i zmienia je w WILD.",
		"Zdmuchuje domy. Jeśli któryś stoi, mnożnik rośnie.",
		"Wybierz świnkę",
		"Darmowe spiny nie uruchamiają się ponownie: łącznie {fs}.",
		"{fs} darmowych spinów. Domy i mnożnik zostają do końca.",
	],
	fi: [
		"WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei koskaan putoa rullille: talot tekevät sen. Viisi WILDiä linjalla antaa {w5}×.",
		"Kun rullat pysähtyvät, laudalle voi nousta taloja. Talo vie yhden ruudun, ja se ruutu on WILD. Talot ovat olkea, puuta tai tiiltä.",
		"Peruspeli: niin kauan kuin talo seisoo, susi puhaltaa, enintään {blows} kertaa kierroksella. Olki kaatuu, puu muuttuu oljeksi, tiili kestää. Jos talo jää pystyyn, kerroin nousee portaan ja muut ruudut pyörivät uudelleen. Silloin uusia taloja ei nouse eikä Scattereita putoa.",
		"Susi ja kerroin",
		"Peruspelin jokainen kierros alkaa kertoimesta ×1. Portaat ovat {ladder}. Kerroin koskee jokaista linjavoittoa.",
		"{sc} tai useampi Scatter käynnistää ominaisuuden {fg} ja antaa {fs} ilmaiskierrosta. Scatterilla ei ole omaa voittoa.",
		"{fs} ilmaiskierrosta. Tiilitaloja alussa: {fgK}, kerroin ×{fgM}. Talot ja kerroin säilyvät loppuun asti. Oljen tai puun päälle rakennettaessa talo vahvistuu portaan; tiilen päälle tulee savupiippu ja kerroin nousee portaan. Joka {every} kierroksen jälkeen susi puhaltaa, jos kierroksia on jäljellä: jos talo jää pystyyn, kerroin nousee portaan.",
		"Kuten {fg}, mutta tiilitaloja on alussa {sfgK} ja kerroin on ×{sfgM}.",
		"Kuten {fg}, mutta tiilitaloja on alussa {mfgK} ja kerroin on ×{mfgM}.",
		"Valitse yksi kolmesta porsaasta ennen ensimmäistä kierrosta. Valinta muuttaa vain sitä, kuka seisoo laudan vieressä. Tulokset, todennäköisyydet ja RTP ovat samat.",
		"Jokaisella linjalla lasketaan vain suurin voitto. Suurin kokonaisvoitto: {max}×.",
		"Vie yhden ruudun ja tekee siitä WILDin.",
		"Puhaltaa taloja kumoon. Jos yksikin jää pystyyn, kerroin nousee.",
		"Valitse porsaasi",
		"Ilmaiskierrokset eivät käynnisty uudelleen: yhteensä {fs}.",
		"{fs} ilmaiskierrosta. Talot ja kerroin säilyvät loppuun asti.",
	],
	hi: [
		"WILD, Scatter को छोड़कर हर प्रतीक की जगह लेता है। WILD रीलों पर कभी नहीं गिरता: घर इसे बनाते हैं। एक लाइन पर पाँच WILD से {w5}× मिलता है।",
		"रीलें रुकने के बाद बोर्ड पर घर बन सकते हैं। एक घर एक खाना घेरता है और वह खाना WILD होता है। घर फूस, लकड़ी या ईंट के होते हैं।",
		"बेस गेम: जब तक कोई घर खड़ा है, भेड़िया फूँक मारता है, हर स्पिन में अधिकतम {blows} बार। फूस गिर जाता है, लकड़ी फूस बन जाती है, ईंट टिकी रहती है। कोई घर बचा हो तो मल्टीप्लायर एक कदम बढ़ता है और बाकी खाने फिर घूमते हैं। इन स्पिनों में नए घर नहीं बनते और Scatter नहीं आते।",
		"भेड़िया और मल्टीप्लायर",
		"बेस गेम का हर स्पिन ×1 से शुरू होता है। कदम हैं {ladder}। मल्टीप्लायर हर लाइन जीत पर लागू होता है।",
		"{sc} या अधिक Scatter से {fg} शुरू होता है और {fs} फ़्री स्पिन मिलते हैं। Scatter का अपना कोई इनाम नहीं है।",
		"{fs} फ़्री स्पिन, शुरुआत में ईंट के घर: {fgK}, मल्टीप्लायर ×{fgM}। घर और मल्टीप्लायर अंत तक रहते हैं। फूस या लकड़ी पर बनाने से घर एक कदम मज़बूत होता है; ईंट पर चिमनी जुड़ती है और मल्टीप्लायर एक कदम बढ़ता है। हर {every} स्पिन के बाद, स्पिन बाकी रहने पर, भेड़िया फूँक मारता है: कोई घर खड़ा हो तो मल्टीप्लायर एक कदम बढ़ता है।",
		"{fg} जैसा ही, शुरुआत में ईंट के घर: {sfgK}, मल्टीप्लायर ×{sfgM}।",
		"{fg} जैसा ही, शुरुआत में ईंट के घर: {mfgK}, मल्टीप्लायर ×{mfgM}।",
		"पहले स्पिन से पहले तीन नन्हे सूअरों में से एक चुनें। इससे केवल बोर्ड के पास खड़ा पात्र बदलता है। परिणाम, संभावनाएँ और RTP समान हैं।",
		"हर लाइन पर केवल सबसे ऊँचा इनाम गिना जाता है। अधिकतम कुल इनाम: {max}×।",
		"एक खाना घेरकर उसे WILD बनाता है।",
		"घर गिराता है। कोई खड़ा रहे तो मल्टीप्लायर बढ़ता है।",
		"अपना सूअर चुनें",
		"फ़्री स्पिन दोबारा ट्रिगर नहीं होते: कुल {fs}।",
		"{fs} फ़्री स्पिन। घर और मल्टीप्लायर अंत तक रहते हैं।",
	],
	ar: [
		"يحل WILD محل كل الرموز ما عدا Scatter. لا يهبط WILD على البكرات أبدًا: المنازل هي التي تصنعه. خمسة WILD على خط تمنح {w5}×.",
		"بعد توقف البكرات قد تُبنى منازل على اللوحة. يشغل المنزل خانة واحدة وتصبح WILD. المنازل من القش أو الخشب أو الطوب.",
		"اللعبة الأساسية: ما دام هناك منزل قائم ينفخ الذئب، حتى {blows} مرات في كل دورة. يسقط القش، ويصير الخشب قشًا، ويصمد الطوب. إن بقي منزل يرتفع المضاعف درجة وتدور بقية الخانات من جديد. لا تُبنى منازل جديدة في هذه الدورات ولا يظهر Scatter.",
		"الذئب والمضاعف",
		"تبدأ كل دورة في اللعبة الأساسية من ×1. الدرجات: {ladder}. يُطبق المضاعف على كل فوز خطي.",
		"{sc} أو أكثر من Scatter تبدأ {fg} مع {fs} دورات مجانية. ليس لرمز Scatter جائزة خاصة.",
		"{fs} دورات مجانية. عدد منازل الطوب في البداية: {fgK}، والمضاعف ×{fgM}. تبقى المنازل والمضاعف حتى النهاية. البناء فوق القش أو الخشب يقوّي المنزل درجة، وفوق الطوب تُضاف مدخنة ويرتفع المضاعف درجة. بعد كل {every} دورات، ما دامت هناك دورات متبقية، ينفخ الذئب: إن بقي منزل يرتفع المضاعف درجة.",
		"مثل {fg}، وعدد منازل الطوب في البداية {sfgK} والمضاعف ×{sfgM}.",
		"مثل {fg}، وعدد منازل الطوب في البداية {mfgK} والمضاعف ×{mfgM}.",
		"اختر أحد الخنازير الثلاثة قبل الدورة الأولى. اختيارك يغيّر فقط من يقف بجانب اللوحة. النتائج والاحتمالات وRTP متطابقة.",
		"لا يُحتسب على كل خط إلا أعلى نتيجة. الحد الأقصى للجائزة الكلية: {max}×.",
		"يشغل خانة ويجعلها WILD.",
		"يُسقط المنازل. إن بقي واحد يرتفع المضاعف.",
		"اختر خنزيرك",
		"لا تُعاد الدورات المجانية: {fs} إجمالًا.",
		"{fs} دورات مجانية. تبقى المنازل والمضاعف حتى النهاية.",
	],
};

const wildFive = () => {
	const table = (config.symbols as Record<string, { paytable?: readonly Record<string, number>[] | null }>).W?.paytable ?? [];
	const five = table.find((entry) => '5' in entry);
	return five ? five['5'] : 0;
};

export const gameRulesText = (lang: RulesLang, T: Terms, social: boolean): GameText => {
	const key = social ? 'en' : lang;
	const vars: Record<string, string | number> = {
		...featureTextVars(key),
		w5: wildFive(),
		blows: HOUSE_RULES.baseBlows,
		every: HOUSE_RULES.blowEvery,
		ladder: HOUSE_RULES.ladder.map((m) => `×${m}`).join(', '),
		fgK: MODE_FIGURES.fg.k,
		fgM: MODE_FIGURES.fg.m,
		sfgK: MODE_FIGURES.sfg.k,
		sfgM: MODE_FIGURES.sfg.m,
		mfgK: MODE_FIGURES.mfg.k,
		mfgM: MODE_FIGURES.mfg.m,
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	const N = FEATURE_NAMES;
	const names = SYMBOL_NAMES[key];
	return {
		wild: t[0],
		sections: [
			{ title: names.HOUSE, body: [t[1]] },
			{ title: t[3], body: [t[2], t[4]] },
			{ title: N.fg, body: [t[5], t[6]] },
			{ title: N.sfg, body: [t[7]] },
			{ title: N.mfg, body: [t[8]] },
			{ title: t[13], body: [t[9]] },
		],
		scatter: () => t[5],
		tiers: [t[15], t[7], t[8]],
		limits: t[14],
		special: { HOUSE: t[11], WOLF: t[12], S: t[5] },
		symbols: { ...names, W: 'WILD' },
		pickTitle: t[13],
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][10].replace('{max}', max)),
	};
};
