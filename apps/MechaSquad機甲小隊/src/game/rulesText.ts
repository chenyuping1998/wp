import config from './config';
import { FEATURE_NAMES, MECH_RULES, featureTextVars } from './featureRules';
import { MODE_FIGURES } from './modeText';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * Mecha Squad's own sentences for the rules page, the pay table and the feature cards, in every UI language
 * (2027-01-01: the mech, cores, growth, multiplier). Every figure is a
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
	/** one line per buy card: CORE RUSH, TITAN PROTOCOL, FINAL FORM */
	tiers: readonly [string, string, string];
	/** how many spins the feature can have */
	limits: string;
	/** short pay-table lines of the symbols that have no line award of their own */
	special: Record<string, string>;
	symbols: Record<string, string>;
	/** title of the pilot pick section (pick cards, intro card) */
	pickTitle: string;
	ptFoot: (max: string) => string;
};


type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'H5' | 'L1' | 'L2' | 'L3' | 'L4' | 'MECH' | 'CORE' | 'S';
const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: "Helmet", H2: "Drill", H3: "Rocket Fist", H4: "Remote Control", H5: "Oil Can", L1: "Gear", L2: "Spring", L3: "Wrench", L4: "Magnet", MECH: "Mech", CORE: "Core", S: "Launch Button — Scatter" },
	zh: { H1: "駕駛頭盔", H2: "鑽頭", H3: "火箭拳套", H4: "搖桿遙控器", H5: "油壺", L1: "齒輪", L2: "彈簧", L3: "扳手", L4: "磁鐵", MECH: "機甲", CORE: "能量核心", S: "出擊按鈕 — Scatter" },
	de: { H1: "Helm", H2: "Bohrer", H3: "Raketenfaust", H4: "Fernsteuerung", H5: "Ölkanne", L1: "Zahnrad", L2: "Feder", L3: "Schraubenschlüssel", L4: "Magnet", MECH: "Mech", CORE: "Kern", S: "Startknopf — Scatter" },
	fr: { H1: "Casque", H2: "Foreuse", H3: "Poing-fusée", H4: "Télécommande", H5: "Burette d’huile", L1: "Engrenage", L2: "Ressort", L3: "Clé", L4: "Aimant", MECH: "Mecha", CORE: "Noyau", S: "Bouton de lancement — Scatter" },
	es: { H1: "Casco", H2: "Taladro", H3: "Puño cohete", H4: "Mando a distancia", H5: "Aceitera", L1: "Engranaje", L2: "Muelle", L3: "Llave inglesa", L4: "Imán", MECH: "Mecha", CORE: "Núcleo", S: "Botón de lanzamiento — Scatter" },
	pt: { H1: "Capacete", H2: "Broca", H3: "Punho-foguete", H4: "Controle remoto", H5: "Almotolia", L1: "Engrenagem", L2: "Mola", L3: "Chave inglesa", L4: "Ímã", MECH: "Mecha", CORE: "Núcleo", S: "Botão de lançamento — Scatter" },
	ja: { H1: "ヘルメット", H2: "ドリル", H3: "ロケットパンチ", H4: "リモコン", H5: "オイル差し", L1: "歯車", L2: "バネ", L3: "レンチ", L4: "磁石", MECH: "メカ", CORE: "コア", S: "発進ボタン — Scatter" },
	ko: { H1: "헬멧", H2: "드릴", H3: "로켓 주먹", H4: "조종기", H5: "기름통", L1: "톱니바퀴", L2: "스프링", L3: "렌치", L4: "자석", MECH: "메카", CORE: "코어", S: "출격 버튼 — Scatter" },
	id: { H1: "Helm", H2: "Bor", H3: "Tinju roket", H4: "Pengendali jarak jauh", H5: "Kaleng oli", L1: "Roda gigi", L2: "Pegas", L3: "Kunci inggris", L4: "Magnet", MECH: "Mecha", CORE: "Inti", S: "Tombol peluncuran — Scatter" },
	vi: { H1: "Mũ bảo hiểm", H2: "Mũi khoan", H3: "Nắm đấm tên lửa", H4: "Bộ điều khiển", H5: "Bình dầu", L1: "Bánh răng", L2: "Lò xo", L3: "Cờ lê", L4: "Nam châm", MECH: "Mecha", CORE: "Lõi", S: "Nút xuất kích — Scatter" },
	tr: { H1: "Kask", H2: "Matkap", H3: "Roket yumruk", H4: "Uzaktan kumanda", H5: "Yağdanlık", L1: "Dişli", L2: "Yay", L3: "İngiliz anahtarı", L4: "Mıknatıs", MECH: "Meka", CORE: "Çekirdek", S: "Fırlatma düğmesi — Scatter" },
	ru: { H1: "Шлем", H2: "Бур", H3: "Ракетный кулак", H4: "Пульт управления", H5: "Маслёнка", L1: "Шестерня", L2: "Пружина", L3: "Гаечный ключ", L4: "Магнит", MECH: "Мех", CORE: "Ядро", S: "Кнопка запуска — Scatter" },
	pl: { H1: "Hełm", H2: "Wiertło", H3: "Rakietowa pięść", H4: "Pilot", H5: "Olejarka", L1: "Koło zębate", L2: "Sprężyna", L3: "Klucz", L4: "Magnes", MECH: "Mech", CORE: "Rdzeń", S: "Przycisk startu — Scatter" },
	fi: { H1: "Kypärä", H2: "Pora", H3: "Rakettinyrkki", H4: "Kauko-ohjain", H5: "Öljykannu", L1: "Hammasratas", L2: "Jousi", L3: "Jakoavain", L4: "Magneetti", MECH: "Mecha", CORE: "Ydin", S: "Laukaisunappi – Scatter" },
	hi: { H1: "हेलमेट", H2: "ड्रिल", H3: "रॉकेट मुक्का", H4: "रिमोट कंट्रोल", H5: "तेल का डिब्बा", L1: "गियर", L2: "स्प्रिंग", L3: "रिंच", L4: "चुंबक", MECH: "मेका", CORE: "कोर", S: "लॉन्च बटन — Scatter" },
	ar: { H1: "خوذة", H2: "مثقاب", H3: "قبضة صاروخية", H4: "جهاز تحكم", H5: "مزيتة", L1: "ترس", L2: "نابض", L3: "مفتاح ربط", L4: "مغناطيس", MECH: "ميكا", CORE: "نواة", S: "زر الإطلاق — Scatter" },
};

/**
 * Per language, read by position (new slots go at the end):
 *  0 WILD                1 the mech             2 Core                  3 title "Growth and multiplier"
 *  4 growth              5 line multiplier      6 Scatter               7 {fg}
 *  8 {sfg}               9 {mfg}               10 the pick (looks only) 11 pay-table foot
 * 12 mech short         13 Core short          14 title of the pick    15 limits
 * 16 {fg} card line
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		"WILD substitutes for every symbol except Scatter and Core. WILD never lands on the reels: the mech leaves it behind. Five WILD on a line award {w5}×.",
		"The mech lands on reel 3 only and counts as WILD. If Cores are on the board, it walks to them one after the other, the nearest first. Every cell it stands on or walks over is WILD for this spin.",
		"A Core has no award of its own and matches nothing. When a mech reaches it, the mech absorbs it.",
		"Growth and multiplier",
		"The mech starts at 1×1. {n1} Core makes it 2×2, {n2} more make it 3×3. At 3×3 every {n3} Cores raise its multiplier by one step: {ladder}. The feature's mech keeps its size, its charge and its multiplier from spin to spin.",
		"A winning line that runs through the mech itself is multiplied by the mech's multiplier, once per line.",
		"{sc} or more Scatters award {fg} with {fs} free spins. Scatter has no award of its own.",
		"{fs} free spins. A 1×1 mech stands on the board and stays until the feature ends. On a spin without Cores it walks one cell. Each time it grows, 1 free spin is added.",
		"Plays like {fg}, but the mech starts at 2×2 with ×{sfgM}.",
		"Plays like {fg}, but the mech starts at 3×3: every {n3} Cores raise the multiplier from the first spin.",
		"Before the first spin, choose one of three pilots. Your choice changes only who stands beside the board and how their mech looks. It does not change any result, the odds or the RTP.",
		"Only the highest result on each line counts. Maximum total award: {max}×.",
		"Reel 3 only. Walks to every Core and leaves WILD on its way.",
		"Cores feed the mech: it grows, then its multiplier climbs.",
		"Choose your pilot",
		"Free spins are not retriggered by Scatters. Only the mech's growth adds spins: {fs} to {fsMax} in all.",
		"{fs} free spins with a mech that stays, grows and keeps its multiplier.",
	],
	zh: [
		"WILD 可代替 Scatter 與能量核心以外的所有符號。WILD 不會從轉輪轉出，只由機甲走過留下。一條線 5 個 WILD 獎勵 {w5} 倍。",
		"機甲只落在第 3 輪，本身就是 WILD。盤面上有能量核心時，它會從最近的開始一顆一顆走過去。它站過、走過的每一格在這一轉都是 WILD。",
		"能量核心本身沒有獎金，也不跟任何符號相連。機甲走到時會把它吸收。",
		"變大與倍率",
		"機甲從 1×1 開始。吸收 {n1} 顆核心變成 2×2，再吸收 {n2} 顆變成 3×3。到 3×3 之後，每 {n3} 顆核心讓倍率升一級：{ladder}。免費遊戲裡的機甲會把大小、充能和倍率一路帶到結束。",
		"中獎線經過機甲本體時，乘上機甲的倍率，每條線只乘一次。",
		"{sc} 個以上 Scatter 觸發 {fg}，獲得 {fs} 次免費旋轉。Scatter 本身沒有獎金。",
		"{fs} 次免費旋轉。一台 1×1 機甲站在盤面上，直到遊戲結束都不離開。該轉沒有核心時，它會走一格。機甲每變大一次，加 1 次免費旋轉。",
		"玩法與 {fg} 相同，但機甲一開始就是 2×2、倍率 ×{sfgM}。",
		"玩法與 {fg} 相同，但機甲一開始就是 3×3：從第一轉起，每 {n3} 顆核心就升一級倍率。",
		"第一次旋轉前，從三位駕駛員中選一位。選擇只影響誰站在盤面旁邊、機甲長什麼樣子，不影響任何結果、機率或 RTP。",
		"每條線只計最高的一組。最高總獎金：{max} 倍。",
		"只落在第 3 輪。走向每顆能量核心，沿路留下 WILD。",
		"餵給機甲：先變大，再升倍率。",
		"選擇你的駕駛員",
		"免費旋轉不會由 Scatter 再次觸發，只有機甲變大會加轉：總共 {fs} 到 {fsMax} 次。",
		"{fs} 次免費旋轉，機甲全程留場、一路變大並保留倍率。",
	],
	de: [
		"WILD ersetzt jedes Symbol außer Scatter und Kern. WILD landet nie auf den Walzen: Nur der Mech hinterlässt es. Fünf WILD auf einer Linie bringen {w5}×.",
		"Der Mech landet nur auf Walze 3 und zählt als WILD. Liegen Kerne auf dem Feld, läuft er nacheinander zu ihnen, zum nächsten zuerst. Jedes Feld, auf dem er steht oder über das er läuft, ist für diese Drehung WILD.",
		"Ein Kern hat keinen eigenen Gewinn und passt zu keinem Symbol. Erreicht ihn ein Mech, nimmt er ihn auf.",
		"Wachstum und Multiplikator",
		"Der Mech beginnt mit 1×1. {n1} Kern macht ihn 2×2, {n2} weitere machen ihn 3×3. Ab 3×3 heben je {n3} Kerne seinen Multiplikator um eine Stufe: {ladder}. Im Feature behält der Mech Größe, Ladung und Multiplikator von Drehung zu Drehung.",
		"Eine Gewinnlinie, die durch den Mech selbst läuft, wird mit seinem Multiplikator multipliziert, einmal pro Linie.",
		"{sc} oder mehr Scatter starten {fg} mit {fs} Freispielen. Scatter hat keinen eigenen Gewinn.",
		"{fs} Freispiele. Ein 1×1-Mech steht auf dem Feld und bleibt bis zum Ende. In einer Drehung ohne Kerne läuft er ein Feld weiter. Jedes Mal, wenn er wächst, kommt 1 Freispiel dazu.",
		"Wie {fg}, aber der Mech beginnt mit 2×2 und ×{sfgM}.",
		"Wie {fg}, aber der Mech beginnt mit 3×3: Je {n3} Kerne heben den Multiplikator ab der ersten Drehung.",
		"Wähle vor der ersten Drehung einen von drei Piloten. Deine Wahl ändert nur, wer neben dem Feld steht und wie der Mech aussieht. Ergebnisse, Chancen und RTP bleiben gleich.",
		"Pro Linie zählt nur der höchste Gewinn. Maximaler Gesamtgewinn: {max}×.",
		"Nur auf Walze 3. Läuft zu jedem Kern und hinterlässt WILD.",
		"Füttert den Mech: Er wächst, dann steigt sein Multiplikator.",
		"Wähle deinen Piloten",
		"Scatter verlängern die Freispiele nicht. Nur das Wachstum des Mechs bringt weitere: insgesamt {fs} bis {fsMax}.",
		"{fs} Freispiele mit einem Mech, der bleibt, wächst und seinen Multiplikator behält.",
	],
	fr: [
		"WILD remplace tous les symboles sauf Scatter et Noyau. WILD ne tombe jamais sur les rouleaux : seul le mecha en laisse derrière lui. Cinq WILD sur une ligne rapportent {w5}×.",
		"Le mecha tombe uniquement sur le rouleau 3 et compte comme WILD. S'il y a des Noyaux sur la grille, il marche vers eux l'un après l'autre, le plus proche d'abord. Chaque case où il se tient ou qu'il traverse est WILD pour ce tour.",
		"Un Noyau n'a pas de gain propre et ne s'aligne avec rien. Quand un mecha l'atteint, il l'absorbe.",
		"Croissance et multiplicateur",
		"Le mecha commence en 1×1. {n1} Noyau le fait passer en 2×2, {n2} de plus en 3×3. En 3×3, tous les {n3} Noyaux, son multiplicateur monte d'un cran : {ladder}. Dans les tours gratuits, le mecha garde sa taille, sa charge et son multiplicateur d'un tour à l'autre.",
		"Une ligne gagnante qui traverse le mecha lui-même est multipliée par son multiplicateur, une fois par ligne.",
		"{sc} Scatter ou plus déclenchent {fg} avec {fs} tours gratuits. Scatter n'a pas de gain propre.",
		"{fs} tours gratuits. Un mecha 1×1 se tient sur la grille et y reste jusqu'à la fin. Lors d'un tour sans Noyau, il avance d'une case. Chaque fois qu'il grandit, 1 tour gratuit est ajouté.",
		"Comme {fg}, mais le mecha commence en 2×2 avec ×{sfgM}.",
		"Comme {fg}, mais le mecha commence en 3×3 : tous les {n3} Noyaux, le multiplicateur monte dès le premier tour.",
		"Avant le premier tour, choisissez l'un des trois pilotes. Ce choix change seulement qui se tient à côté de la grille et l'apparence du mecha. Il ne change ni les résultats, ni les probabilités, ni le RTP.",
		"Seul le gain le plus élevé de chaque ligne compte. Gain total maximal : {max}×.",
		"Rouleau 3 uniquement. Marche vers chaque Noyau et laisse des WILD sur son passage.",
		"Nourrit le mecha : il grandit, puis son multiplicateur grimpe.",
		"Choisissez votre pilote",
		"Les Scatter ne relancent pas les tours gratuits. Seule la croissance du mecha en ajoute : {fs} à {fsMax} au total.",
		"{fs} tours gratuits avec un mecha qui reste, grandit et garde son multiplicateur.",
	],
	es: [
		"WILD sustituye a todos los símbolos excepto Scatter y Núcleo. WILD nunca cae en los rodillos: solo lo deja el mecha a su paso. Cinco WILD en una línea dan {w5}×.",
		"El mecha cae solo en el rodillo 3 y cuenta como WILD. Si hay Núcleos en el tablero, camina hacia ellos uno tras otro, primero al más cercano. Cada casilla que pisa o en la que está es WILD en este giro.",
		"Un Núcleo no tiene premio propio y no combina con nada. Cuando un mecha lo alcanza, lo absorbe.",
		"Crecimiento y multiplicador",
		"El mecha empieza en 1×1. {n1} Núcleo lo hace 2×2 y {n2} más lo hacen 3×3. En 3×3, cada {n3} Núcleos suben su multiplicador un nivel: {ladder}. En los giros gratis, el mecha conserva su tamaño, su carga y su multiplicador de un giro a otro.",
		"Una línea ganadora que pasa por el propio mecha se multiplica por su multiplicador, una vez por línea.",
		"{sc} o más Scatter activan {fg} con {fs} giros gratis. Scatter no tiene premio propio.",
		"{fs} giros gratis. Un mecha 1×1 está en el tablero y se queda hasta el final. En un giro sin Núcleos camina una casilla. Cada vez que crece, se añade 1 giro gratis.",
		"Igual que {fg}, pero el mecha empieza en 2×2 con ×{sfgM}.",
		"Igual que {fg}, pero el mecha empieza en 3×3: cada {n3} Núcleos suben el multiplicador desde el primer giro.",
		"Antes del primer giro, elige uno de los tres pilotos. Tu elección solo cambia quién está junto al tablero y el aspecto del mecha. No cambia ningún resultado, ni las probabilidades, ni el RTP.",
		"En cada línea solo cuenta el premio más alto. Premio total máximo: {max}×.",
		"Solo en el rodillo 3. Camina hacia cada Núcleo y deja WILD a su paso.",
		"Alimenta al mecha: crece y luego sube su multiplicador.",
		"Elige tu piloto",
		"Los Scatter no reactivan los giros gratis. Solo el crecimiento del mecha añade giros: de {fs} a {fsMax} en total.",
		"{fs} giros gratis con un mecha que se queda, crece y conserva su multiplicador.",
	],
	pt: [
		"WILD substitui todos os símbolos, exceto Scatter e Núcleo. WILD nunca cai nos rolos: só o mecha o deixa pelo caminho. Cinco WILD em uma linha dão {w5}×.",
		"O mecha cai apenas no rolo 3 e conta como WILD. Se houver Núcleos na grade, ele anda até eles um após o outro, o mais próximo primeiro. Cada casa em que ele está ou por onde passa é WILD neste giro.",
		"Um Núcleo não tem prêmio próprio e não combina com nada. Quando um mecha o alcança, ele o absorve.",
		"Crescimento e multiplicador",
		"O mecha começa em 1×1. {n1} Núcleo o deixa 2×2 e mais {n2} o deixam 3×3. Em 3×3, a cada {n3} Núcleos o multiplicador sobe um nível: {ladder}. Nos giros grátis, o mecha mantém o tamanho, a carga e o multiplicador de um giro para o outro.",
		"Uma linha vencedora que passa pelo próprio mecha é multiplicada pelo multiplicador dele, uma vez por linha.",
		"{sc} ou mais Scatter ativam {fg} com {fs} giros grátis. Scatter não tem prêmio próprio.",
		"{fs} giros grátis. Um mecha 1×1 fica na grade até o fim. Em um giro sem Núcleos, ele anda uma casa. Cada vez que cresce, 1 giro grátis é adicionado.",
		"Igual a {fg}, mas o mecha começa em 2×2 com ×{sfgM}.",
		"Igual a {fg}, mas o mecha começa em 3×3: a cada {n3} Núcleos o multiplicador sobe desde o primeiro giro.",
		"Antes do primeiro giro, escolha um dos três pilotos. A escolha só muda quem fica ao lado da grade e a aparência do mecha. Não muda nenhum resultado, nem as probabilidades, nem o RTP.",
		"Só o maior prêmio de cada linha conta. Prêmio total máximo: {max}×.",
		"Só no rolo 3. Anda até cada Núcleo e deixa WILD pelo caminho.",
		"Alimenta o mecha: ele cresce e depois o multiplicador sobe.",
		"Escolha o seu piloto",
		"Scatter não reativa os giros grátis. Só o crescimento do mecha adiciona giros: de {fs} a {fsMax} no total.",
		"{fs} giros grátis com um mecha que fica, cresce e mantém o multiplicador.",
	],
	ja: [
		"WILDはScatterとコア以外のすべてのシンボルの代わりになります。WILDはリールには出現せず、メカが通った跡にだけ残ります。1ラインにWILDが5つで{w5}倍です。",
		"メカはリール3にだけ出現し、WILDとして扱われます。盤面にコアがあると、近いものから順に歩いて向かいます。メカが立ったマスと通ったマスは、そのスピンの間すべてWILDになります。",
		"コア自体に配当はなく、どのシンボルともそろいません。メカがたどり着くと吸収します。",
		"巨大化とマルチプライヤー",
		"メカは1×1から始まります。コア{n1}個で2×2、さらに{n2}個で3×3になります。3×3ではコア{n3}個ごとにマルチプライヤーが1段階上がります：{ladder}。フリースピン中のメカは、大きさ・充電・マルチプライヤーを次のスピンへ引き継ぎます。",
		"当選ラインがメカ本体を通ると、メカのマルチプライヤーが1ラインにつき1回かかります。",
		"Scatterが{sc}個以上で{fg}が始まり、フリースピン{fs}回を獲得します。Scatter自体に配当はありません。",
		"フリースピン{fs}回。1×1のメカが盤面に立ち、終了まで残ります。コアがないスピンでは1マス歩きます。大きくなるたびにフリースピンが1回増えます。",
		"{fg}と同じ内容で、メカが2×2・×{sfgM}から始まります。",
		"{fg}と同じ内容で、メカが3×3から始まります。最初のスピンからコア{n3}個ごとにマルチプライヤーが上がります。",
		"最初のスピンの前に、3人のパイロットから1人を選びます。変わるのは盤面の横に立つ人物とメカの見た目だけです。結果・確率・RTPは変わりません。",
		"各ラインで最も高い配当だけが有効です。最大合計配当：{max}倍。",
		"リール3にだけ出現。すべてのコアへ歩き、通った跡にWILDを残します。",
		"メカのエネルギー。まず大きくなり、次にマルチプライヤーが上がります。",
		"パイロットを選ぼう",
		"Scatterによる再トリガーはありません。回数が増えるのはメカが大きくなったときだけで、合計{fs}～{fsMax}回です。",
		"フリースピン{fs}回。メカが残り続け、大きくなり、マルチプライヤーを保ちます。",
	],
	ko: [
		"WILD는 Scatter와 코어를 제외한 모든 심볼을 대신합니다. WILD는 릴에 나오지 않고 메카가 지나간 자리에만 남습니다. 한 라인에 WILD 5개면 {w5}배입니다.",
		"메카는 3번 릴에만 나오며 WILD로 인정됩니다. 판에 코어가 있으면 가까운 것부터 차례로 걸어갑니다. 메카가 서거나 지나간 칸은 이번 스핀 동안 모두 WILD입니다.",
		"코어 자체에는 상금이 없고 어떤 심볼과도 맞지 않습니다. 메카가 도착하면 흡수합니다.",
		"성장과 배수",
		"메카는 1×1로 시작합니다. 코어 {n1}개로 2×2, {n2}개를 더 모으면 3×3이 됩니다. 3×3에서는 코어 {n3}개마다 배수가 한 단계 오릅니다: {ladder}. 프리 스핀의 메카는 크기, 충전, 배수를 다음 스핀까지 유지합니다.",
		"당첨 라인이 메카 본체를 지나면 메카의 배수가 라인당 한 번 곱해집니다.",
		"Scatter {sc}개 이상이면 {fg}가 시작되고 프리 스핀 {fs}회를 받습니다. Scatter 자체에는 상금이 없습니다.",
		"프리 스핀 {fs}회. 1×1 메카가 판 위에 서서 끝까지 남습니다. 코어가 없는 스핀에는 한 칸 걷습니다. 커질 때마다 프리 스핀 1회가 추가됩니다.",
		"{fg}와 같지만 메카가 2×2, ×{sfgM}로 시작합니다.",
		"{fg}와 같지만 메카가 3×3으로 시작합니다. 첫 스핀부터 코어 {n3}개마다 배수가 오릅니다.",
		"첫 스핀 전에 파일럿 세 명 중 한 명을 고르세요. 판 옆에 서는 인물과 메카의 겉모습만 바뀝니다. 결과, 확률, RTP는 바뀌지 않습니다.",
		"라인마다 가장 높은 상금만 인정됩니다. 최대 총 상금: {max}배.",
		"3번 릴에만 나옵니다. 모든 코어로 걸어가며 WILD를 남깁니다.",
		"메카의 에너지: 먼저 커지고, 그다음 배수가 오릅니다.",
		"파일럿을 고르세요",
		"Scatter로 다시 발동하지 않습니다. 메카가 커질 때만 스핀이 늘어나며 총 {fs}~{fsMax}회입니다.",
		"프리 스핀 {fs}회 동안 메카가 남아서 커지고 배수를 유지합니다.",
	],
	id: [
		"WILD menggantikan semua simbol kecuali Scatter dan Inti. WILD tidak pernah mendarat di gulungan: hanya mecha yang meninggalkannya. Lima WILD pada satu garis memberi {w5}×.",
		"Mecha hanya mendarat di gulungan 3 dan dihitung sebagai WILD. Jika ada Inti di papan, mecha berjalan ke sana satu per satu, yang terdekat lebih dulu. Setiap kotak yang ditempati atau dilewatinya menjadi WILD untuk putaran ini.",
		"Inti tidak punya hadiah sendiri dan tidak cocok dengan simbol apa pun. Saat mecha mencapainya, Inti diserap.",
		"Pertumbuhan dan pengganda",
		"Mecha mulai dari 1×1. {n1} Inti membuatnya 2×2, {n2} lagi membuatnya 3×3. Pada 3×3, setiap {n3} Inti menaikkan penggandanya satu tingkat: {ladder}. Di putaran gratis, mecha mempertahankan ukuran, isi daya, dan penggandanya dari putaran ke putaran.",
		"Garis menang yang melewati tubuh mecha dikalikan pengganda mecha, satu kali per garis.",
		"{sc} Scatter atau lebih memicu {fg} dengan {fs} putaran gratis. Scatter tidak punya hadiah sendiri.",
		"{fs} putaran gratis. Mecha 1×1 berdiri di papan dan tetap di sana sampai selesai. Pada putaran tanpa Inti, mecha berjalan satu kotak. Setiap kali membesar, 1 putaran gratis ditambahkan.",
		"Sama seperti {fg}, tetapi mecha mulai dari 2×2 dengan ×{sfgM}.",
		"Sama seperti {fg}, tetapi mecha mulai dari 3×3: setiap {n3} Inti menaikkan pengganda sejak putaran pertama.",
		"Sebelum putaran pertama, pilih satu dari tiga pilot. Pilihan Anda hanya mengubah siapa yang berdiri di samping papan dan tampilan mecha. Hasil, peluang, dan RTP tidak berubah.",
		"Hanya hadiah tertinggi pada setiap garis yang dihitung. Total hadiah maksimum: {max}×.",
		"Hanya di gulungan 3. Berjalan ke setiap Inti dan meninggalkan WILD di jalurnya.",
		"Memberi tenaga mecha: membesar dulu, lalu penggandanya naik.",
		"Pilih pilot Anda",
		"Scatter tidak memicu ulang putaran gratis. Hanya pertumbuhan mecha yang menambah putaran: total {fs} sampai {fsMax}.",
		"{fs} putaran gratis dengan mecha yang bertahan, membesar, dan menyimpan penggandanya.",
	],
	vi: [
		"WILD thay thế mọi biểu tượng trừ Scatter và Lõi. WILD không bao giờ rơi trên cuộn: chỉ mecha để lại trên đường đi. Năm WILD trên một đường được {w5}×.",
		"Mecha chỉ rơi ở cuộn 3 và được tính là WILD. Nếu trên bàn có Lõi, mecha lần lượt đi đến từng Lõi, gần nhất trước. Mọi ô mecha đứng hoặc đi qua đều là WILD trong lượt quay này.",
		"Lõi không có giải riêng và không khớp với biểu tượng nào. Khi mecha đến nơi, nó hấp thụ Lõi.",
		"Lớn lên và hệ số nhân",
		"Mecha bắt đầu ở 1×1. {n1} Lõi làm nó thành 2×2, thêm {n2} Lõi thành 3×3. Ở 3×3, cứ {n3} Lõi nâng hệ số nhân một bậc: {ladder}. Trong vòng quay miễn phí, mecha giữ nguyên kích thước, mức nạp và hệ số nhân qua từng lượt.",
		"Đường thắng đi qua chính mecha được nhân với hệ số của mecha, một lần mỗi đường.",
		"Từ {sc} Scatter trở lên kích hoạt {fg} với {fs} lượt quay miễn phí. Scatter không có giải riêng.",
		"{fs} lượt quay miễn phí. Một mecha 1×1 đứng trên bàn và ở lại đến hết. Ở lượt không có Lõi, nó đi một ô. Mỗi lần lớn lên được thêm 1 lượt quay miễn phí.",
		"Giống {fg}, nhưng mecha bắt đầu ở 2×2 với ×{sfgM}.",
		"Giống {fg}, nhưng mecha bắt đầu ở 3×3: cứ {n3} Lõi nâng hệ số nhân ngay từ lượt đầu.",
		"Trước lượt quay đầu tiên, hãy chọn một trong ba phi công. Lựa chọn chỉ đổi người đứng cạnh bàn và hình dáng mecha, không đổi kết quả, xác suất hay RTP.",
		"Mỗi đường chỉ tính giải cao nhất. Tổng giải tối đa: {max}×.",
		"Chỉ ở cuộn 3. Đi đến từng Lõi và để lại WILD trên đường.",
		"Nạp năng lượng cho mecha: lớn lên trước, rồi hệ số nhân tăng.",
		"Chọn phi công của bạn",
		"Scatter không kích hoạt lại vòng quay miễn phí. Chỉ khi mecha lớn lên mới được thêm lượt: tổng cộng {fs} đến {fsMax}.",
		"{fs} lượt quay miễn phí với mecha ở lại, lớn lên và giữ hệ số nhân.",
	],
	tr: [
		"WILD, Scatter ve Çekirdek dışındaki tüm sembollerin yerine geçer. WILD makaralara düşmez: yalnızca meka geçtiği yerde bırakır. Bir hatta beş WILD {w5}× kazandırır.",
		"Meka yalnızca 3. makaraya düşer ve WILD sayılır. Tahtada Çekirdek varsa en yakından başlayarak sırayla onlara yürür. Durduğu ve üzerinden geçtiği her hücre bu dönüşte WILD olur.",
		"Çekirdeğin kendi ödülü yoktur ve hiçbir sembolle eşleşmez. Meka ona ulaştığında onu emer.",
		"Büyüme ve çarpan",
		"Meka 1×1 başlar. {n1} Çekirdek onu 2×2, {n2} Çekirdek daha 3×3 yapar. 3×3 iken her {n3} Çekirdek çarpanını bir basamak yükseltir: {ladder}. Bedava dönüşlerde meka boyutunu, şarjını ve çarpanını dönüşten dönüşe korur.",
		"Mekanın kendisinden geçen kazanan hat, mekanın çarpanıyla hat başına bir kez çarpılır.",
		"{sc} veya daha fazla Scatter, {fs} bedava dönüşle {fg} başlatır. Scatter'ın kendi ödülü yoktur.",
		"{fs} bedava dönüş. 1×1 bir meka tahtada durur ve sona kadar kalır. Çekirdek olmayan dönüşte bir hücre yürür. Her büyüdüğünde 1 bedava dönüş eklenir.",
		"{fg} gibidir, ancak meka 2×2 ve ×{sfgM} ile başlar.",
		"{fg} gibidir, ancak meka 3×3 başlar: ilk dönüşten itibaren her {n3} Çekirdek çarpanı yükseltir.",
		"İlk dönüşten önce üç pilottan birini seçin. Seçiminiz yalnızca tahtanın yanında kimin durduğunu ve mekanın görünümünü değiştirir. Sonuçlar, olasılıklar ve RTP değişmez.",
		"Her hatta yalnızca en yüksek kazanç geçerlidir. Maksimum toplam ödül: {max}×.",
		"Yalnızca 3. makarada. Her Çekirdeğe yürür ve yolunda WILD bırakır.",
		"Mekayı besler: önce büyür, sonra çarpanı yükselir.",
		"Pilotunu seç",
		"Scatter bedava dönüşleri yeniden başlatmaz. Yalnızca mekanın büyümesi dönüş ekler: toplam {fs} ile {fsMax} arası.",
		"Kalan, büyüyen ve çarpanını koruyan bir mekayla {fs} bedava dönüş.",
	],
	ru: [
		"WILD заменяет все символы, кроме Scatter и Ядра. WILD не выпадает на барабанах: его оставляет за собой только мех. Пять WILD на линии дают {w5}×.",
		"Мех выпадает только на барабане 3 и считается WILD. Если на поле есть Ядра, он идёт к ним по очереди, начиная с ближайшего. Каждая клетка, где он стоит или по которой проходит, становится WILD на это вращение.",
		"У Ядра нет собственного выигрыша, и оно ни с чем не совпадает. Когда мех доходит до него, он его поглощает.",
		"Рост и множитель",
		"Мех начинает с размера 1×1. {n1} Ядро делает его 2×2, ещё {n2} — 3×3. При 3×3 каждые {n3} Ядра поднимают множитель на одну ступень: {ladder}. В бесплатных вращениях мех сохраняет размер, заряд и множитель от вращения к вращению.",
		"Выигрышная линия, проходящая через самого меха, умножается на его множитель один раз за линию.",
		"{sc} или больше Scatter запускают {fg} с {fs} бесплатными вращениями. У Scatter нет собственного выигрыша.",
		"{fs} бесплатных вращений. Мех 1×1 стоит на поле и остаётся до конца. Если Ядер нет, он проходит одну клетку. При каждом росте добавляется 1 бесплатное вращение.",
		"Как {fg}, но мех начинает с 2×2 и ×{sfgM}.",
		"Как {fg}, но мех начинает с 3×3: каждые {n3} Ядра поднимают множитель с первого вращения.",
		"Перед первым вращением выберите одного из трёх пилотов. Выбор меняет только того, кто стоит рядом с полем, и вид меха. Результаты, вероятности и RTP не меняются.",
		"На каждой линии засчитывается только наибольший выигрыш. Максимальный общий выигрыш: {max}×.",
		"Только на барабане 3. Идёт к каждому Ядру и оставляет за собой WILD.",
		"Питает меха: сначала он растёт, затем поднимается множитель.",
		"Выберите пилота",
		"Scatter не продлевает бесплатные вращения. Их добавляет только рост меха: всего от {fs} до {fsMax}.",
		"{fs} бесплатных вращений с мехом, который остаётся, растёт и сохраняет множитель.",
	],
	pl: [
		"WILD zastępuje wszystkie symbole oprócz Scattera i Rdzenia. WILD nigdy nie spada na bębny: zostawia go za sobą tylko mech. Pięć WILD na linii daje {w5}×.",
		"Mech spada tylko na bęben 3 i liczy się jako WILD. Jeśli na planszy są Rdzenie, idzie do nich po kolei, zaczynając od najbliższego. Każde pole, na którym stoi lub po którym przechodzi, jest WILD w tym spinie.",
		"Rdzeń nie ma własnej wygranej i do niczego nie pasuje. Gdy mech do niego dotrze, pochłania go.",
		"Wzrost i mnożnik",
		"Mech zaczyna od 1×1. {n1} Rdzeń powiększa go do 2×2, {n2} kolejne do 3×3. Przy 3×3 każde {n3} Rdzenie podnoszą mnożnik o jeden stopień: {ladder}. W darmowych spinach mech zachowuje rozmiar, ładunek i mnożnik ze spinu na spin.",
		"Wygrywająca linia przechodząca przez samego mecha jest mnożona przez jego mnożnik, raz na linię.",
		"{sc} lub więcej Scatterów uruchamia {fg} z {fs} darmowymi spinami. Scatter nie ma własnej wygranej.",
		"{fs} darmowych spinów. Mech 1×1 stoi na planszy i zostaje do końca. W spinie bez Rdzeni przechodzi o jedno pole. Za każdym razem, gdy urośnie, dochodzi 1 darmowy spin.",
		"Jak {fg}, ale mech zaczyna od 2×2 z ×{sfgM}.",
		"Jak {fg}, ale mech zaczyna od 3×3: każde {n3} Rdzenie podnoszą mnożnik od pierwszego spinu.",
		"Przed pierwszym spinem wybierz jednego z trzech pilotów. Wybór zmienia tylko to, kto stoi obok planszy, i wygląd mecha. Nie zmienia wyników, szans ani RTP.",
		"Na każdej linii liczy się tylko najwyższa wygrana. Maksymalna łączna wygrana: {max}×.",
		"Tylko na bębnie 3. Idzie do każdego Rdzenia i zostawia za sobą WILD.",
		"Zasila mecha: najpierw rośnie, potem rośnie jego mnożnik.",
		"Wybierz pilota",
		"Scatter nie przedłuża darmowych spinów. Dodaje je tylko wzrost mecha: łącznie od {fs} do {fsMax}.",
		"{fs} darmowych spinów z mechem, który zostaje, rośnie i zachowuje mnożnik.",
	],
	fi: [
		"WILD korvaa kaikki symbolit paitsi Scatterin ja Ytimen. WILD ei koskaan putoa rullille: vain mecha jättää sen jälkeensä. Viisi WILDiä linjalla antaa {w5}×.",
		"Mecha putoaa vain rullalle 3 ja lasketaan WILDiksi. Jos laudalla on Ytimiä, se kävelee niiden luo yksi kerrallaan, lähin ensin. Jokainen ruutu, jolla se seisoo tai jonka yli se kulkee, on WILD tällä kierroksella.",
		"Ytimellä ei ole omaa voittoa eikä se sovi mihinkään. Kun mecha saavuttaa sen, se imee sen itseensä.",
		"Kasvu ja kerroin",
		"Mecha alkaa koosta 1×1. {n1} Ydin tekee siitä 2×2, ja {n2} lisää tekee siitä 3×3. Koossa 3×3 joka {n3}. Ydin nostaa kerrointa yhden askeleen: {ladder}. Ilmaiskierroksilla mecha säilyttää kokonsa, latauksensa ja kertoimensa kierrokselta toiselle.",
		"Voittolinja, joka kulkee itse mechan läpi, kerrotaan mechan kertoimella kerran linjaa kohti.",
		"{sc} tai useampi Scatter käynnistää ominaisuuden {fg} ja antaa {fs} ilmaiskierrosta. Scatterilla ei ole omaa voittoa.",
		"{fs} ilmaiskierrosta. 1×1-mecha seisoo laudalla ja pysyy siellä loppuun asti. Kierroksella ilman Ytimiä se kävelee yhden ruudun. Joka kerta kun se kasvaa, saat 1 ilmaiskierroksen lisää.",
		"Kuten {fg}, mutta mecha alkaa koosta 2×2 kertoimella ×{sfgM}.",
		"Kuten {fg}, mutta mecha alkaa koosta 3×3: joka {n3}. Ydin nostaa kerrointa heti ensimmäisestä kierroksesta.",
		"Valitse ennen ensimmäistä kierrosta yksi kolmesta pilotista. Valinta muuttaa vain sen, kuka seisoo laudan vieressä ja miltä mecha näyttää. Tulokset, todennäköisyydet ja RTP eivät muutu.",
		"Jokaisella linjalla lasketaan vain suurin voitto. Suurin kokonaisvoitto: {max}×.",
		"Vain rullalla 3. Kävelee jokaisen Ytimen luo ja jättää WILDejä jälkeensä.",
		"Antaa mechalle virtaa: ensin se kasvaa, sitten sen kerroin nousee.",
		"Valitse pilottisi",
		"Scatterit eivät käynnistä ilmaiskierroksia uudelleen. Vain mechan kasvu lisää kierroksia: yhteensä {fs}–{fsMax}.",
		"{fs} ilmaiskierrosta mechalla, joka pysyy, kasvaa ja säilyttää kertoimensa.",
	],
	hi: [
		"WILD, Scatter और कोर को छोड़कर हर सिंबल की जगह लेता है। WILD रीलों पर कभी नहीं गिरता: केवल मेका इसे अपने रास्ते में छोड़ता है। एक लाइन पर पाँच WILD पर {w5}× मिलता है।",
		"मेका केवल रील 3 पर गिरता है और WILD माना जाता है। बोर्ड पर कोर हों तो वह एक-एक करके उन तक चलता है, सबसे पास वाले से शुरू करके। जिस भी खाने पर वह खड़ा हो या जिससे गुज़रे, वह इस स्पिन में WILD होता है।",
		"कोर का अपना कोई इनाम नहीं है और वह किसी से मेल नहीं खाता। मेका उस तक पहुँचकर उसे सोख लेता है।",
		"बढ़त और मल्टीप्लायर",
		"मेका 1×1 से शुरू होता है। {n1} कोर से वह 2×2 और {n2} और कोर से 3×3 हो जाता है। 3×3 पर हर {n3} कोर उसका मल्टीप्लायर एक पायदान बढ़ाते हैं: {ladder}। फ़्री स्पिन में मेका अपना आकार, चार्ज और मल्टीप्लायर हर स्पिन में बनाए रखता है।",
		"जो जीतने वाली लाइन ख़ुद मेका से गुज़रती है, वह उसके मल्टीप्लायर से प्रति लाइन एक बार गुणा होती है।",
		"{sc} या अधिक Scatter पर {fs} फ़्री स्पिन के साथ {fg} शुरू होता है। Scatter का अपना कोई इनाम नहीं है।",
		"{fs} फ़्री स्पिन। 1×1 मेका बोर्ड पर खड़ा रहता है और अंत तक रहता है। बिना कोर वाले स्पिन में वह एक खाना चलता है। हर बार बड़ा होने पर 1 फ़्री स्पिन जुड़ता है।",
		"{fg} जैसा ही, लेकिन मेका 2×2 और ×{sfgM} से शुरू होता है।",
		"{fg} जैसा ही, लेकिन मेका 3×3 से शुरू होता है: पहले स्पिन से ही हर {n3} कोर मल्टीप्लायर बढ़ाते हैं।",
		"पहले स्पिन से पहले तीन पायलटों में से एक चुनें। इससे केवल बोर्ड के पास खड़ा पायलट और मेका का रूप बदलता है। नतीजे, संभावनाएँ और RTP नहीं बदलते।",
		"हर लाइन पर केवल सबसे ऊँचा इनाम गिना जाता है। अधिकतम कुल इनाम: {max}×।",
		"केवल रील 3 पर। हर कोर तक चलता है और रास्ते में WILD छोड़ता है।",
		"मेका की ऊर्जा: पहले वह बड़ा होता है, फिर उसका मल्टीप्लायर बढ़ता है।",
		"अपना पायलट चुनें",
		"Scatter से फ़्री स्पिन दोबारा शुरू नहीं होते। केवल मेका के बढ़ने से स्पिन जुड़ते हैं: कुल {fs} से {fsMax}।",
		"{fs} फ़्री स्पिन, जिनमें मेका टिका रहता है, बढ़ता है और अपना मल्टीप्लायर बनाए रखता है।",
	],
	ar: [
		"يحل WILD محل كل الرموز ما عدا Scatter والنواة. لا يهبط WILD على البكرات أبدًا: الميكا وحده يتركه خلفه. خمسة WILD على خط واحد تمنح {w5}×.",
		"يهبط الميكا على البكرة 3 فقط ويُحسب WILD. إذا كانت على اللوحة نوى، يمشي إليها واحدة تلو الأخرى بدءًا بالأقرب. كل خانة يقف عليها أو يمر فوقها تصبح WILD في هذه الدورة.",
		"ليس للنواة جائزة خاصة ولا تتطابق مع أي رمز. عندما يصل إليها الميكا يمتصها.",
		"النمو والمضاعف",
		"يبدأ الميكا بحجم 1×1. عدد النوى اللازم ليصبح 2×2: {n1}، ثم {n2} ليصبح 3×3. وعند 3×3 يرتفع مضاعفه درجة واحدة مقابل كل {n3} من النوى: {ladder}. في الدورات المجانية يحتفظ الميكا بحجمه وشحنته ومضاعفه من دورة إلى أخرى.",
		"خط الفوز الذي يمر عبر الميكا نفسه يُضرب في مضاعف الميكا مرة واحدة لكل خط.",
		"{sc} أو أكثر من Scatter تبدأ {fg} مع {fs} دورات مجانية. ليس لرمز Scatter جائزة خاصة.",
		"{fs} دورات مجانية. يقف ميكا 1×1 على اللوحة ويبقى حتى النهاية. في الدورة الخالية من النوى يمشي خانة واحدة. وكلما كبر أُضيفت دورة مجانية واحدة.",
		"مثل {fg}، لكن الميكا يبدأ بحجم 2×2 ومضاعف ×{sfgM}.",
		"مثل {fg}، لكن الميكا يبدأ بحجم 3×3: كل {n3} من النوى ترفع المضاعف منذ الدورة الأولى.",
		"قبل الدورة الأولى اختر أحد الطيارين الثلاثة. اختيارك يغيّر فقط من يقف بجانب اللوحة وشكل الميكا، ولا يغيّر أي نتيجة ولا الاحتمالات ولا RTP.",
		"لا يُحتسب على كل خط إلا أعلى نتيجة. الحد الأقصى للجائزة الكلية: {max}×.",
		"على البكرة 3 فقط. يمشي إلى كل نواة ويترك WILD في طريقه.",
		"تغذّي الميكا: يكبر أولًا ثم يرتفع مضاعفه.",
		"اختر طيارك",
		"لا تُعاد الدورات المجانية برموز Scatter. نمو الميكا وحده يضيف دورات: من {fs} إلى {fsMax} إجمالًا.",
		"{fs} دورات مجانية مع ميكا يبقى ويكبر ويحتفظ بمضاعفه.",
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
		n1: MECH_RULES.coresNeeded[0],
		n2: MECH_RULES.coresNeeded[1],
		n3: MECH_RULES.coresNeeded[2],
		ladder: MECH_RULES.ladder.map((m) => `×${m}`).join(', '),
		fsMax: MECH_RULES.freeSpins + 2 * MECH_RULES.growSpins,
		sfgM: MODE_FIGURES.sfg.m,
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, name) => (name in vars ? String(vars[name]) : m));
	const t = COPY[key].map(fill);
	const N = FEATURE_NAMES;
	const names = SYMBOL_NAMES[key];
	return {
		wild: t[0],
		sections: [
			{ title: names.MECH, body: [t[1]] },
			{ title: names.CORE, body: [t[2]] },
			{ title: t[3], body: [t[4], t[5]] },
			{ title: N.fg, body: [t[6], t[7]] },
			{ title: N.sfg, body: [t[8]] },
			{ title: N.mfg, body: [t[9]] },
			{ title: t[14], body: [t[10]] },
		],
		scatter: () => t[6],
		tiers: [t[16], t[8], t[9]],
		limits: t[15],
		special: { MECH: t[12], CORE: t[13], S: t[6] },
		symbols: { ...names, W: 'WILD' },
		pickTitle: t[14],
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][11].replace('{max}', max)),
	};
};
