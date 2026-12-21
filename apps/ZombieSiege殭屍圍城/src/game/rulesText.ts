import config from './config';
import { FEATURE_NAMES, featureTextVars } from './featureRules';
import { MODE_FIGURES } from './modeText';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;

/**
 * Zombie Siege's own sentences for the rules page, the pay table and the feature cards, in every UI language
 * (rewritten 2026-12-18 for survivors, zombies, sticky WILD and dawn; was Hero Squad's). Every figure is a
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
	/** one line per buy card: HOLD TILL DAWN, BACKUP ARRIVES, FULL COUNTERATTACK */
	tiers: readonly [string, string, string];
	/** how many spins the feature can have */
	limits: string;
	/** short pay-table lines of the symbols that have no line award of their own */
	special: Record<string, string>;
	symbols: Record<string, string>;
	/** title of the survivor pick section (pick cards, intro card) */
	pickTitle: string;
	ptFoot: (max: string) => string;
};

/** The math's figures (math-sdk/games/ZombieSiege殭屍圍城/game_config.py): change them together. */
const ZOMBIE = {
	/** freespin_triggers: 3+ S */
	sc: 3,
	/** W_MAX: a sticky WILD's multiplier before dawn */
	wMax: 10,
	/** DAWN_FACTOR */
	dawn: 2,
};

type SymbolKey = 'H1' | 'H2' | 'H3' | 'H4' | 'L1' | 'L2' | 'L3' | 'L4' | 'SV' | 'Z' | 'S';
// SPEC §2 (draft until the art lands): shotgun, first-aid kit, canned food, walkie-talkie; the lows are four
// supermarket goods (soda, cereal, batteries, duct tape); S is the rooftop flare.
const SYMBOL_NAMES: Record<RulesLang, Record<SymbolKey, string>> = {
	en: { H1: 'Shotgun', H2: 'First-Aid Kit', H3: 'Canned Food', H4: 'Walkie-Talkie', L1: 'Soda', L2: 'Cereal', L3: 'Batteries', L4: 'Duct Tape', SV: 'Survivor', Z: 'Zombie', S: 'Flare — Scatter' },
	zh: { H1: '霰彈槍', H2: '急救箱', H3: '罐頭糧食', H4: '對講機', L1: '汽水', L2: '麥片', L3: '電池', L4: '膠帶', SV: '倖存者', Z: '殭屍', S: '信號彈 — Scatter' },
	de: { H1: 'Schrotflinte', H2: 'Erste-Hilfe-Kasten', H3: 'Konserven', H4: 'Funkgerät', L1: 'Limo', L2: 'Müsli', L3: 'Batterien', L4: 'Panzerband', SV: 'Überlebender', Z: 'Zombie', S: 'Leuchtfackel — Scatter' },
	fr: { H1: 'Fusil à pompe', H2: 'Trousse de secours', H3: 'Conserves', H4: 'Talkie-walkie', L1: 'Soda', L2: 'Céréales', L3: 'Piles', L4: 'Ruban adhésif', SV: 'Survivant', Z: 'Zombie', S: 'Fusée éclairante — Scatter' },
	es: { H1: 'Escopeta', H2: 'Botiquín', H3: 'Comida enlatada', H4: 'Walkie-talkie', L1: 'Refresco', L2: 'Cereales', L3: 'Pilas', L4: 'Cinta americana', SV: 'Superviviente', Z: 'Zombi', S: 'Bengala — Scatter' },
	pt: { H1: 'Espingarda', H2: 'Kit de primeiros socorros', H3: 'Comida enlatada', H4: 'Walkie-talkie', L1: 'Refrigerante', L2: 'Cereal', L3: 'Pilhas', L4: 'Fita adesiva', SV: 'Sobrevivente', Z: 'Zumbi', S: 'Sinalizador — Scatter' },
	ja: { H1: 'ショットガン', H2: '救急箱', H3: '缶詰', H4: 'トランシーバー', L1: 'ソーダ', L2: 'シリアル', L3: '電池', L4: 'ガムテープ', SV: '生存者', Z: 'ゾンビ', S: '信号弾 — Scatter' },
	ko: { H1: '산탄총', H2: '구급상자', H3: '통조림', H4: '무전기', L1: '탄산음료', L2: '시리얼', L3: '건전지', L4: '덕트 테이프', SV: '생존자', Z: '좀비', S: '조명탄 — Scatter' },
	id: { H1: 'Senapan', H2: 'Kotak P3K', H3: 'Makanan kaleng', H4: 'Walkie-talkie', L1: 'Soda', L2: 'Sereal', L3: 'Baterai', L4: 'Lakban', SV: 'Penyintas', Z: 'Zombi', S: 'Suar — Scatter' },
	vi: { H1: 'Súng shotgun', H2: 'Hộp cứu thương', H3: 'Đồ hộp', H4: 'Bộ đàm', L1: 'Nước ngọt', L2: 'Ngũ cốc', L3: 'Pin', L4: 'Băng keo', SV: 'Người sống sót', Z: 'Xác sống', S: 'Pháo sáng — Scatter' },
	tr: { H1: 'Pompalı tüfek', H2: 'İlk yardım çantası', H3: 'Konserve', H4: 'Telsiz', L1: 'Gazoz', L2: 'Mısır gevreği', L3: 'Piller', L4: 'Koli bandı', SV: 'Hayatta kalan', Z: 'Zombi', S: 'İşaret fişeği — Scatter' },
	ru: { H1: 'Дробовик', H2: 'Аптечка', H3: 'Консервы', H4: 'Рация', L1: 'Газировка', L2: 'Хлопья', L3: 'Батарейки', L4: 'Изолента', SV: 'Выживший', Z: 'Зомби', S: 'Сигнальная ракета — Scatter' },
	pl: { H1: 'Strzelba', H2: 'Apteczka', H3: 'Konserwy', H4: 'Krótkofalówka', L1: 'Napój', L2: 'Płatki', L3: 'Baterie', L4: 'Taśma', SV: 'Ocalały', Z: 'Zombie', S: 'Raca — Scatter' },
	fi: { H1: 'Haulikko', H2: 'Ensiapulaukku', H3: 'Säilykkeet', H4: 'Radiopuhelin', L1: 'Limsa', L2: 'Murot', L3: 'Paristot', L4: 'Ilmastointiteippi', SV: 'Selviytyjä', Z: 'Zombi', S: 'Valoraketti – Scatter' },
	hi: { H1: 'शॉटगन', H2: 'फ़र्स्ट-एड किट', H3: 'डिब्बाबंद खाना', H4: 'वॉकी-टॉकी', L1: 'सोडा', L2: 'सीरियल', L3: 'बैटरियाँ', L4: 'डक्ट टेप', SV: 'उत्तरजीवी', Z: 'ज़ॉम्बी', S: 'फ़्लेयर — Scatter' },
	ar: { H1: 'بندقية صيد', H2: 'حقيبة إسعاف', H3: 'معلبات', H4: 'جهاز لاسلكي', L1: 'مشروب غازي', L2: 'حبوب إفطار', L3: 'بطاريات', L4: 'شريط لاصق', SV: 'ناجٍ', Z: 'زومبي', S: 'شعلة إنارة — Scatter' },
};

/**
 * Per language, read by position (new slots go at the end):
 *  0 WILD                1 Survivor             2 Zombie                3 title "Multipliers"
 *  4 line multipliers    5 Scatter              6 {fg}                  7 dawn
 *  8 {sfg}               9 {buy3}              10 the pick (looks only) 11 pay-table foot
 * 12 Survivor short     13 Zombie short        14 title of the pick    15 limits
 * 16 {fg} card line
 */
const COPY: Record<RulesLang, readonly string[]> = {
	en: [
		'WILD substitutes for every symbol except Scatter. WILD does not land on the reels: only Survivors make it. Five WILD on a line award {w5}×.',
		'The Survivor lands on reel 1 only and counts as WILD. When it lands, it fires along its row: every Zombie in that row turns into WILD for this spin. Several Survivors each fire along their own row.',
		'Zombies land on reels 2 to 5. A Zombie blocks lines: it matches nothing until a Survivor shoots it.',
		'Multipliers',
		'A winning line that runs through WILD of ×2 or more is multiplied by the sum of those multipliers. In {act2}, every Zombie shot in the base game becomes WILD ×{rescueMult}.',
		'{sc} or more Scatters award {fg} with {fs} free spins. Scatter has no award of its own.',
		'{fs} free spins. A Zombie that is shot becomes a sticky WILD ×1 and stays until the feature ends. Each time a Survivor fires along a row, every sticky WILD already in that row gains +1, up to ×{wMax}.',
		'Dawn: on the last free spin, after the shots, every sticky WILD multiplier is doubled.',
		'Plays like {fg}, but starts with {sfgK} sticky WILD ×{sfgM}.',
		'Plays like {fg}, but starts with {mfgK} sticky WILD ×{mfgM}.',
		'Before the first spin, choose one of three survivors. Your choice changes only who stands beside the board and how they move. It does not change any result, the odds or the RTP.',
		'Only the highest result on each line counts. Maximum total award: {max}×.',
		'WILD on reel 1. Fires along its row and turns every Zombie into WILD.',
		'Blocks lines until a Survivor shoots it.',
		'Choose your survivor',
		'Free spins are not retriggered: the feature always has {fs} spins.',
		'{fs} free spins with sticky WILD that grow with every shot.',
	],
	zh: [
		'WILD 可代替 Scatter 以外的所有符號。WILD 不會從轉輪轉出，只由倖存者射出。一條線 5 個 WILD 獎勵 {w5} 倍。',
		'倖存者只出現在第 1 輪，本身就是 WILD。落下時朝自己那一列開槍：那一列的殭屍在這一轉全部變成 WILD。有好幾位倖存者時，各自朝自己那一列開槍。',
		'殭屍出現在第 2 到 5 輪。殭屍會擋住連線：在被倖存者射中之前，它不跟任何符號相連。',
		'倍數',
		'經過 ×2 以上 WILD 的得獎線，乘以這些倍數的總和。{act2} 模式下，主遊戲中被射中的每隻殭屍都會變成 WILD ×{rescueMult}。',
		'{sc} 個或以上 Scatter 進入 {fg}，獲得 {fs} 局免費遊戲。Scatter 本身沒有獎金。',
		'{fs} 局免費遊戲。被射中的殭屍會變成黏性 WILD ×1，留到遊戲結束。倖存者每次朝某一列開槍，那一列已有的黏性 WILD 都 +1，最高 ×{wMax}。',
		'黎明：最後一局免費遊戲在射擊之後，所有黏性 WILD 的倍數翻倍。',
		'玩法同 {fg}，但開局就有 {sfgK} 個黏性 WILD ×{sfgM}。',
		'玩法同 {fg}，但開局就有 {mfgK} 個黏性 WILD ×{mfgM}。',
		'第一次轉動前，從三位倖存者中選一位。選擇只改變站在盤面旁的角色與他的動作，不改變任何結果、機率或 RTP。',
		'每條線只取最高獎金，整局累計最高 {max} 倍。',
		'第 1 輪的 WILD。朝自己那一列開槍，把殭屍都變成 WILD。',
		'擋住連線，直到被倖存者射中。',
		'選擇你的倖存者',
		'免費遊戲不會再觸發：固定 {fs} 局。',
		'{fs} 局免費遊戲，黏性 WILD 每被射中一次就變強。',
	],
	de: [
		'WILD ersetzt alle Symbole außer Scatter. WILD landet nicht auf den Walzen: Nur Überlebende erzeugen es. Fünf WILD auf einer Linie bringen {w5}×.',
		'Der Überlebende landet nur auf Walze 1 und zählt als WILD. Bei der Landung schießt er entlang seiner Reihe: Jeder Zombie in dieser Reihe wird in diesem Dreh zu WILD. Mehrere Überlebende schießen jeweils entlang ihrer eigenen Reihe.',
		'Zombies landen auf den Walzen 2 bis 5. Ein Zombie blockiert Linien: Er passt zu nichts, bis ein Überlebender ihn trifft.',
		'Multiplikatoren',
		'Eine Gewinnlinie durch WILD mit ×2 oder mehr wird mit der Summe dieser Multiplikatoren multipliziert. In {act2} wird jeder im Grundspiel getroffene Zombie zu WILD ×{rescueMult}.',
		'{sc} oder mehr Scatter lösen {fg} mit {fs} Freispielen aus. Scatter selbst bringt keinen Gewinn.',
		'{fs} Freispiele. Ein getroffener Zombie wird zu einem haftenden WILD ×1 und bleibt bis zum Ende. Jedes Mal, wenn ein Überlebender entlang einer Reihe schießt, erhält jedes haftende WILD in dieser Reihe +1, bis ×{wMax}.',
		'Morgengrauen: Im letzten Freispiel werden nach den Schüssen alle Multiplikatoren der haftenden WILD verdoppelt.',
		'Wie {fg}, beginnt aber mit {sfgK} haftenden WILD ×{sfgM}.',
		'Wie {fg}, beginnt aber mit {mfgK} haftenden WILD ×{mfgM}.',
		'Wähle vor dem ersten Dreh einen von drei Überlebenden. Die Wahl ändert nur, wer neben dem Spielfeld steht und wie er sich bewegt. Ergebnisse, Chancen und RTP bleiben gleich.',
		'Pro Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×.',
		'WILD auf Walze 1. Schießt entlang seiner Reihe und macht jeden Zombie zu WILD.',
		'Blockiert Linien, bis ein Überlebender ihn trifft.',
		'Wähle deinen Überlebenden',
		'Freispiele werden nicht erneut ausgelöst: Das Feature hat immer {fs} Drehs.',
		'{fs} Freispiele mit haftenden WILD, die mit jedem Schuss wachsen.',
	],
	fr: [
		'Le WILD remplace tous les symboles sauf le Scatter. Il ne tombe pas des rouleaux : seuls les Survivants le créent. Cinq WILD sur une ligne rapportent {w5}×.',
		'Le Survivant n’apparaît que sur le rouleau 1 et compte comme WILD. En tombant, il tire le long de sa rangée : chaque Zombie de cette rangée devient WILD pour ce tour. Plusieurs Survivants tirent chacun le long de leur rangée.',
		'Les Zombies apparaissent sur les rouleaux 2 à 5. Un Zombie bloque les lignes : il ne s’associe à rien tant qu’un Survivant ne l’a pas touché.',
		'Multiplicateurs',
		'Une ligne gagnante qui passe par des WILD ×2 ou plus est multipliée par la somme de ces multiplicateurs. En {act2}, chaque Zombie touché dans le jeu de base devient WILD ×{rescueMult}.',
		'{sc} Scatters ou plus donnent {fg} avec {fs} tours gratuits. Le Scatter ne rapporte rien seul.',
		'{fs} tours gratuits. Un Zombie touché devient un WILD collant ×1 qui reste jusqu’à la fin. Chaque fois qu’un Survivant tire le long d’une rangée, chaque WILD collant déjà présent gagne +1, jusqu’à ×{wMax}.',
		'Aube : au dernier tour gratuit, après les tirs, tous les multiplicateurs des WILD collants sont doublés.',
		'Comme {fg}, mais commence avec {sfgK} WILD collants ×{sfgM}.',
		'Comme {fg}, mais commence avec {mfgK} WILD collants ×{mfgM}.',
		'Avant le premier tour, choisissez l’un des trois survivants. Ce choix change seulement qui se tient à côté de la grille et ses gestes. Il ne change aucun résultat, ni les probabilités, ni le RTP.',
		'Seul le meilleur résultat de chaque ligne compte. Gain total maximum : {max}×.',
		'WILD sur le rouleau 1. Tire le long de sa rangée et change chaque Zombie en WILD.',
		'Bloque les lignes jusqu’à ce qu’un Survivant le touche.',
		'Choisissez votre survivant',
		'Les tours gratuits ne se relancent pas : la fonction compte toujours {fs} tours.',
		'{fs} tours gratuits avec des WILD collants qui grandissent à chaque tir.',
	],
	es: [
		'El WILD sustituye a todos los símbolos excepto el Scatter. No cae de los rodillos: solo lo crean los Supervivientes. Cinco WILD en una línea dan {w5}×.',
		'El Superviviente solo aparece en el rodillo 1 y cuenta como WILD. Al caer, dispara a lo largo de su fila: cada Zombi de esa fila se convierte en WILD en este giro. Si hay varios, cada uno dispara en su propia fila.',
		'Los Zombis aparecen en los rodillos 2 a 5. Un Zombi bloquea las líneas: no combina con nada hasta que un Superviviente le dispara.',
		'Multiplicadores',
		'Una línea ganadora que pasa por WILD de ×2 o más se multiplica por la suma de esos multiplicadores. En {act2}, cada Zombi alcanzado en el juego base se convierte en WILD ×{rescueMult}.',
		'{sc} o más Scatters dan {fg} con {fs} giros gratis. El Scatter no da premio propio.',
		'{fs} giros gratis. Un Zombi alcanzado se convierte en WILD fijo ×1 y se queda hasta el final. Cada vez que un Superviviente dispara en una fila, cada WILD fijo de esa fila suma +1, hasta ×{wMax}.',
		'Amanecer: en el último giro gratis, tras los disparos, se duplican todos los multiplicadores de los WILD fijos.',
		'Como {fg}, pero empieza con {sfgK} WILD fijos ×{sfgM}.',
		'Como {fg}, pero empieza con {mfgK} WILD fijos ×{mfgM}.',
		'Antes del primer giro, elige a uno de tres supervivientes. La elección solo cambia quién está junto al tablero y cómo se mueve. No cambia ningún resultado, las probabilidades ni el RTP.',
		'Solo cuenta el mejor resultado de cada línea. Premio total máximo: {max}×.',
		'WILD en el rodillo 1. Dispara a lo largo de su fila y convierte cada Zombi en WILD.',
		'Bloquea las líneas hasta que un Superviviente le dispara.',
		'Elige a tu superviviente',
		'Los giros gratis no se reactivan: la función siempre tiene {fs} giros.',
		'{fs} giros gratis con WILD fijos que crecen con cada disparo.',
	],
	pt: [
		'O WILD substitui todos os símbolos, exceto o Scatter. Não cai dos rolos: só os Sobreviventes o criam. Cinco WILD numa linha dão {w5}×.',
		'O Sobrevivente só aparece no rolo 1 e conta como WILD. Ao cair, atira ao longo da sua fileira: cada Zumbi dessa fileira vira WILD neste giro. Vários Sobreviventes atiram cada um na sua fileira.',
		'Os Zumbis aparecem nos rolos 2 a 5. Um Zumbi bloqueia as linhas: não combina com nada até um Sobrevivente atirar nele.',
		'Multiplicadores',
		'Uma linha vencedora que passa por WILD de ×2 ou mais é multiplicada pela soma desses multiplicadores. Em {act2}, cada Zumbi atingido no jogo base vira WILD ×{rescueMult}.',
		'{sc} ou mais Scatters dão {fg} com {fs} giros grátis. O Scatter não dá prêmio próprio.',
		'{fs} giros grátis. Um Zumbi atingido vira WILD fixo ×1 e fica até o fim. Cada vez que um Sobrevivente atira numa fileira, cada WILD fixo dessa fileira ganha +1, até ×{wMax}.',
		'Amanhecer: no último giro grátis, depois dos tiros, todos os multiplicadores dos WILD fixos dobram.',
		'Como {fg}, mas começa com {sfgK} WILD fixos ×{sfgM}.',
		'Como {fg}, mas começa com {mfgK} WILD fixos ×{mfgM}.',
		'Antes do primeiro giro, escolha um de três sobreviventes. A escolha só muda quem fica ao lado do tabuleiro e como se move. Não muda nenhum resultado, as chances nem o RTP.',
		'Só vale o maior resultado de cada linha. Prêmio total máximo: {max}×.',
		'WILD no rolo 1. Atira ao longo da sua fileira e transforma cada Zumbi em WILD.',
		'Bloqueia as linhas até um Sobrevivente atirar nele.',
		'Escolha seu sobrevivente',
		'Os giros grátis não são reativados: o recurso tem sempre {fs} giros.',
		'{fs} giros grátis com WILD fixos que crescem a cada tiro.',
	],
	ja: [
		'WILDはScatter以外のすべてのシンボルの代わりになります。WILDはリールからは出ず、生存者の射撃でのみ生まれます。1ラインにWILD5個で{w5}倍。',
		'生存者は第1リールにのみ出現し、WILDとして扱われます。止まると自分の行に沿って撃ち、その行のゾンビはこのスピンの間すべてWILDになります。複数いればそれぞれ自分の行を撃ちます。',
		'ゾンビは第2〜5リールに出現します。ゾンビはラインをふさぎ、生存者に撃たれるまでどのシンボルともつながりません。',
		'倍率',
		'×2以上のWILDを通る当選ラインは、それらの倍率の合計で乗算されます。{act2}ではベースゲームで撃たれたゾンビがすべてWILD ×{rescueMult}になります。',
		'Scatter{sc}個以上で{fg}、フリースピン{fs}回。Scatter自体に配当はありません。',
		'フリースピン{fs}回。撃たれたゾンビは粘着WILD ×1になり、終了まで残ります。生存者がある行を撃つたびに、その行の粘着WILDはすべて+1（最大×{wMax}）。',
		'夜明け：最後のフリースピンでは射撃の後、すべての粘着WILDの倍率が2倍になります。',
		'{fg}と同じですが、最初から粘着WILD ×{sfgM}が{sfgK}個あります。',
		'{fg}と同じですが、最初から粘着WILD ×{mfgM}が{mfgK}個あります。',
		'最初のスピンの前に、3人の生存者から1人を選びます。選択で変わるのは盤面の横に立つキャラクターと動きだけで、結果・確率・RTPは変わりません。',
		'各ラインは最も高い結果のみ有効です。合計獲得の上限：{max}倍。',
		'第1リールのWILD。自分の行を撃ち、ゾンビをWILDに変えます。',
		'生存者に撃たれるまでラインをふさぎます。',
		'生存者を選ぼう',
		'フリースピンの再トリガーはありません：常に{fs}回です。',
		'撃つたびに強くなる粘着WILDのフリースピン{fs}回。',
	],
	ko: [
		'WILD는 Scatter를 제외한 모든 심볼을 대체합니다. WILD는 릴에서 나오지 않고 생존자의 사격으로만 생깁니다. 한 라인에 WILD 5개면 {w5}배.',
		'생존자는 1번 릴에만 나오며 WILD로 취급됩니다. 떨어지면 자기 행을 따라 쏘고, 그 행의 좀비는 이번 스핀 동안 모두 WILD가 됩니다. 여러 명이면 각자 자기 행을 쏩니다.',
		'좀비는 2~5번 릴에 나옵니다. 좀비는 라인을 막고, 생존자에게 맞기 전까지 어떤 심볼과도 이어지지 않습니다.',
		'배수',
		'×2 이상 WILD를 지나는 당첨 라인은 그 배수들의 합만큼 곱해집니다. {act2}에서는 기본 게임에서 맞은 좀비가 모두 WILD ×{rescueMult}가 됩니다.',
		'Scatter {sc}개 이상이면 {fg}, 프리 스핀 {fs}회. Scatter 자체에는 당첨금이 없습니다.',
		'프리 스핀 {fs}회. 맞은 좀비는 고정 WILD ×1이 되어 끝까지 남습니다. 생존자가 어떤 행을 쏠 때마다 그 행의 고정 WILD가 모두 +1(최대 ×{wMax}).',
		'새벽: 마지막 프리 스핀에서 사격이 끝나면 모든 고정 WILD 배수가 두 배가 됩니다.',
		'{fg}와 같지만 처음부터 고정 WILD ×{sfgM} {sfgK}개로 시작합니다.',
		'{fg}와 같지만 처음부터 고정 WILD ×{mfgM} {mfgK}개로 시작합니다.',
		'첫 스핀 전에 생존자 세 명 중 한 명을 고르세요. 선택은 판 옆에 서는 캐릭터와 그 동작만 바꾸며, 결과·확률·RTP는 바뀌지 않습니다.',
		'라인마다 가장 높은 결과만 인정됩니다. 최대 총 당첨: {max}배.',
		'1번 릴의 WILD. 자기 행을 쏘아 좀비를 WILD로 바꿉니다.',
		'생존자에게 맞을 때까지 라인을 막습니다.',
		'생존자를 고르세요',
		'프리 스핀은 재발동되지 않습니다: 항상 {fs}회입니다.',
		'쏠 때마다 강해지는 고정 WILD와 함께하는 프리 스핀 {fs}회.',
	],
	id: [
		'WILD menggantikan semua simbol kecuali Scatter. WILD tidak muncul dari gulungan: hanya Penyintas yang membuatnya. Lima WILD dalam satu garis memberi {w5}×.',
		'Penyintas hanya muncul di gulungan 1 dan dihitung sebagai WILD. Saat mendarat, ia menembak sepanjang barisnya: setiap Zombi di baris itu menjadi WILD pada putaran ini. Beberapa Penyintas masing-masing menembak barisnya sendiri.',
		'Zombi muncul di gulungan 2 sampai 5. Zombi memblokir garis: tidak cocok dengan apa pun sampai ditembak Penyintas.',
		'Pengganda',
		'Garis menang yang melewati WILD ×2 atau lebih dikalikan dengan jumlah pengganda tersebut. Di {act2}, setiap Zombi yang tertembak di permainan dasar menjadi WILD ×{rescueMult}.',
		'{sc} Scatter atau lebih memberi {fg} dengan {fs} putaran gratis. Scatter sendiri tidak memberi hadiah.',
		'{fs} putaran gratis. Zombi yang tertembak menjadi WILD lengket ×1 dan bertahan sampai fitur selesai. Setiap kali Penyintas menembak sebuah baris, setiap WILD lengket di baris itu bertambah +1, hingga ×{wMax}.',
		'Fajar: pada putaran gratis terakhir, setelah tembakan, semua pengganda WILD lengket digandakan.',
		'Seperti {fg}, tetapi dimulai dengan {sfgK} WILD lengket ×{sfgM}.',
		'Seperti {fg}, tetapi dimulai dengan {mfgK} WILD lengket ×{mfgM}.',
		'Sebelum putaran pertama, pilih satu dari tiga penyintas. Pilihan hanya mengubah siapa yang berdiri di samping papan dan gerakannya. Tidak mengubah hasil, peluang, atau RTP.',
		'Hanya hasil tertinggi tiap garis yang dihitung. Hadiah total maksimum: {max}×.',
		'WILD di gulungan 1. Menembak sepanjang barisnya dan mengubah setiap Zombi menjadi WILD.',
		'Memblokir garis sampai ditembak Penyintas.',
		'Pilih penyintasmu',
		'Putaran gratis tidak terpicu ulang: fitur selalu {fs} putaran.',
		'{fs} putaran gratis dengan WILD lengket yang tumbuh di setiap tembakan.',
	],
	vi: [
		'WILD thay thế mọi biểu tượng trừ Scatter. WILD không rơi từ cuộn: chỉ Người sống sót tạo ra nó. Năm WILD trên một đường thưởng {w5}×.',
		'Người sống sót chỉ xuất hiện ở cuộn 1 và được tính là WILD. Khi rơi xuống, họ bắn dọc hàng của mình: mọi Xác sống trong hàng đó thành WILD trong lượt này. Nhiều người sống sót thì mỗi người bắn hàng của mình.',
		'Xác sống xuất hiện ở cuộn 2 đến 5. Xác sống chặn đường: không khớp với gì cho đến khi bị Người sống sót bắn.',
		'Hệ số nhân',
		'Đường thắng đi qua WILD ×2 trở lên được nhân với tổng các hệ số đó. Trong {act2}, mỗi Xác sống bị bắn ở trò chơi cơ bản thành WILD ×{rescueMult}.',
		'{sc} Scatter trở lên thưởng {fg} với {fs} lượt quay miễn phí. Scatter tự nó không có thưởng.',
		'{fs} lượt quay miễn phí. Xác sống bị bắn thành WILD dính ×1 và ở lại đến hết. Mỗi lần Người sống sót bắn một hàng, mọi WILD dính trong hàng đó +1, tối đa ×{wMax}.',
		'Bình minh: ở lượt miễn phí cuối, sau khi bắn, mọi hệ số WILD dính được nhân đôi.',
		'Giống {fg}, nhưng bắt đầu với {sfgK} WILD dính ×{sfgM}.',
		'Giống {fg}, nhưng bắt đầu với {mfgK} WILD dính ×{mfgM}.',
		'Trước lượt quay đầu tiên, chọn một trong ba người sống sót. Lựa chọn chỉ đổi người đứng cạnh bàn và động tác của họ, không đổi kết quả, xác suất hay RTP.',
		'Mỗi đường chỉ tính kết quả cao nhất. Tổng thưởng tối đa: {max}×.',
		'WILD ở cuộn 1. Bắn dọc hàng và biến mọi Xác sống thành WILD.',
		'Chặn đường cho đến khi bị Người sống sót bắn.',
		'Chọn người sống sót',
		'Lượt quay miễn phí không kích hoạt lại: luôn {fs} lượt.',
		'{fs} lượt quay miễn phí với WILD dính mạnh lên sau mỗi phát bắn.',
	],
	tr: [
		'WILD, Scatter dışındaki tüm sembollerin yerine geçer. WILD makaralardan düşmez: yalnızca Hayatta Kalanlar onu oluşturur. Bir hatta beş WILD {w5}× ödül verir.',
		'Hayatta Kalan yalnızca 1. makarada çıkar ve WILD sayılır. Düştüğünde kendi sırası boyunca ateş eder: o sıradaki her Zombi bu dönüşte WILD olur. Birden fazlaysa her biri kendi sırasına ateş eder.',
		'Zombiler 2–5. makaralarda çıkar. Zombi hatları keser: bir Hayatta Kalan onu vurana kadar hiçbir şeyle eşleşmez.',
		'Çarpanlar',
		'×2 veya üstü WILD’dan geçen kazanan hat, bu çarpanların toplamıyla çarpılır. {act2} modunda ana oyunda vurulan her Zombi WILD ×{rescueMult} olur.',
		'{sc} veya daha fazla Scatter, {fs} bedava dönüşlü {fg} verir. Scatter’ın kendi ödülü yoktur.',
		'{fs} bedava dönüş. Vurulan Zombi yapışkan WILD ×1 olur ve özellik bitene kadar kalır. Bir Hayatta Kalan bir sıraya her ateş ettiğinde o sıradaki her yapışkan WILD +1 kazanır, en fazla ×{wMax}.',
		'Şafak: son bedava dönüşte, atışlardan sonra tüm yapışkan WILD çarpanları ikiye katlanır.',
		'{fg} gibi oynanır ama {sfgK} yapışkan WILD ×{sfgM} ile başlar.',
		'{fg} gibi oynanır ama {mfgK} yapışkan WILD ×{mfgM} ile başlar.',
		'İlk dönüşten önce üç hayatta kalandan birini seç. Seçim yalnızca tahtanın yanında kimin durduğunu ve nasıl hareket ettiğini değiştirir. Sonuçları, olasılıkları ve RTP’yi değiştirmez.',
		'Her hatta yalnızca en yüksek sonuç sayılır. En yüksek toplam ödül: {max}×.',
		'1. makaradaki WILD. Sırası boyunca ateş eder ve her Zombi’yi WILD yapar.',
		'Bir Hayatta Kalan vurana kadar hatları keser.',
		'Hayatta kalanını seç',
		'Bedava dönüşler yeniden tetiklenmez: özellik her zaman {fs} dönüştür.',
		'Her atışta güçlenen yapışkan WILD ile {fs} bedava dönüş.',
	],
	ru: [
		'WILD заменяет все символы, кроме Scatter. WILD не выпадает на барабанах: его создают только Выжившие. Пять WILD на линии дают {w5}×.',
		'Выживший выпадает только на барабане 1 и считается WILD. При выпадении он стреляет вдоль своего ряда: каждый Зомби в этом ряду становится WILD на это вращение. Несколько Выживших стреляют каждый по своему ряду.',
		'Зомби выпадают на барабанах 2–5. Зомби блокирует линии: он ни с чем не совпадает, пока в него не выстрелит Выживший.',
		'Множители',
		'Выигрышная линия, проходящая через WILD ×2 и выше, умножается на сумму этих множителей. В режиме {act2} каждый подстреленный в основной игре Зомби становится WILD ×{rescueMult}.',
		'{sc} или больше Scatter дают {fg} с {fs} бесплатными вращениями. Сам Scatter выигрыша не даёт.',
		'{fs} бесплатных вращений. Подстреленный Зомби становится липким WILD ×1 и остаётся до конца. Каждый раз, когда Выживший стреляет по ряду, каждый липкий WILD в этом ряду получает +1, до ×{wMax}.',
		'Рассвет: в последнем бесплатном вращении после выстрелов все множители липких WILD удваиваются.',
		'Как {fg}, но начинается с {sfgK} липких WILD ×{sfgM}.',
		'Как {fg}, но начинается с {mfgK} липких WILD ×{mfgM}.',
		'Перед первым вращением выберите одного из трёх выживших. Выбор меняет только того, кто стоит рядом с полем, и его движения. Результаты, шансы и RTP не меняются.',
		'На каждой линии учитывается только старший результат. Максимальный общий выигрыш: {max}×.',
		'WILD на барабане 1. Стреляет вдоль своего ряда и превращает каждого Зомби в WILD.',
		'Блокирует линии, пока в него не выстрелит Выживший.',
		'Выберите выжившего',
		'Бесплатные вращения не перезапускаются: в функции всегда {fs} вращений.',
		'{fs} бесплатных вращений с липкими WILD, которые растут с каждым выстрелом.',
	],
	pl: [
		'WILD zastępuje wszystkie symbole oprócz Scattera. WILD nie wypada na bębnach: tworzą go tylko Ocalali. Pięć WILD na linii daje {w5}×.',
		'Ocalały pojawia się tylko na bębnie 1 i liczy się jako WILD. Gdy wypadnie, strzela wzdłuż swojego rzędu: każdy Zombie w tym rzędzie staje się WILD w tym obrocie. Kilku Ocalałych strzela każdy w swoim rzędzie.',
		'Zombie pojawiają się na bębnach 2–5. Zombie blokuje linie: do niczego nie pasuje, dopóki Ocalały go nie trafi.',
		'Mnożniki',
		'Wygrywająca linia przechodząca przez WILD ×2 lub więcej jest mnożona przez sumę tych mnożników. W {act2} każdy trafiony w grze podstawowej Zombie staje się WILD ×{rescueMult}.',
		'{sc} lub więcej Scatterów daje {fg} z {fs} darmowymi spinami. Sam Scatter nie daje nagrody.',
		'{fs} darmowych spinów. Trafiony Zombie staje się lepkim WILD ×1 i zostaje do końca. Za każdym razem, gdy Ocalały strzela w rzędzie, każdy lepki WILD w tym rzędzie dostaje +1, do ×{wMax}.',
		'Świt: w ostatnim darmowym spinie, po strzałach, wszystkie mnożniki lepkich WILD są podwajane.',
		'Jak {fg}, ale zaczyna się z {sfgK} lepkimi WILD ×{sfgM}.',
		'Jak {fg}, ale zaczyna się z {mfgK} lepkimi WILD ×{mfgM}.',
		'Przed pierwszym obrotem wybierz jednego z trzech ocalałych. Wybór zmienia tylko to, kto stoi obok planszy i jak się porusza. Nie zmienia wyników, szans ani RTP.',
		'Na każdej linii liczy się tylko najwyższy wynik. Maksymalna łączna nagroda: {max}×.',
		'WILD na bębnie 1. Strzela wzdłuż swojego rzędu i zamienia każdego Zombie w WILD.',
		'Blokuje linie, dopóki Ocalały go nie trafi.',
		'Wybierz ocalałego',
		'Darmowe spiny nie są wznawiane: funkcja ma zawsze {fs} spinów.',
		'{fs} darmowych spinów z lepkimi WILD, które rosną z każdym strzałem.',
	],
	fi: [
		'WILD korvaa kaikki symbolit paitsi Scatterin. WILD ei osu rullilta: vain Selviytyjät luovat sen. Viisi WILDia linjalla antaa {w5}×.',
		'Selviytyjä osuu vain rullalle 1 ja lasketaan WILDiksi. Osuessaan se ampuu riviään pitkin: jokainen rivin Zombi muuttuu WILDiksi tämän pyöräytyksen ajaksi. Useampi Selviytyjä ampuu kukin omaa riviään.',
		'Zombit osuvat rullille 2–5. Zombi tukkii linjat: se ei sovi mihinkään ennen kuin Selviytyjä ampuu sen.',
		'Kertoimet',
		'Voittolinja, joka kulkee ×2 tai suurempien WILDien kautta, kerrotaan niiden kertoimien summalla. {act2}-tilassa jokainen peruspelissä ammuttu Zombi muuttuu WILDiksi ×{rescueMult}.',
		'{sc} tai useampi Scatter antaa {fg} ja {fs} ilmaiskierrosta. Scatter ei itse anna voittoa.',
		'{fs} ilmaiskierrosta. Ammuttu Zombi muuttuu tarttuvaksi WILDiksi ×1 ja pysyy loppuun asti. Aina kun Selviytyjä ampuu riviä pitkin, jokainen rivin tarttuva WILD saa +1, enintään ×{wMax}.',
		'Aamunkoitto: viimeisellä ilmaiskierroksella laukausten jälkeen kaikkien tarttuvien WILDien kertoimet tuplataan.',
		'Kuten {fg}, mutta alkaa {sfgK} tarttuvalla WILDilla ×{sfgM}.',
		'Kuten {fg}, mutta alkaa {mfgK} tarttuvalla WILDilla ×{mfgM}.',
		'Valitse ennen ensimmäistä pyöräytystä yksi kolmesta selviytyjästä. Valinta muuttaa vain sen, kuka seisoo laudan vieressä ja miten hän liikkuu. Tulokset, todennäköisyydet ja RTP pysyvät samoina.',
		'Jokaisella linjalla lasketaan vain korkein tulos. Suurin kokonaisvoitto: {max}×.',
		'WILD rullalla 1. Ampuu riviään pitkin ja muuttaa jokaisen Zombin WILDiksi.',
		'Tukkii linjat, kunnes Selviytyjä ampuu sen.',
		'Valitse selviytyjäsi',
		'Ilmaiskierrokset eivät käynnisty uudelleen: ominaisuudessa on aina {fs} kierrosta.',
		'{fs} ilmaiskierrosta tarttuvilla WILDeilla, jotka kasvavat joka laukauksella.',
	],
	hi: [
		'WILD, Scatter को छोड़कर हर सिंबल की जगह ले सकता है। WILD रीलों से नहीं आता: केवल उत्तरजीवी उसे बनाते हैं। एक लाइन पर पाँच WILD पर {w5}× इनाम।',
		'उत्तरजीवी केवल रील 1 पर आता है और WILD गिना जाता है। आने पर वह अपनी पंक्ति में गोली चलाता है: उस पंक्ति का हर ज़ॉम्बी इस स्पिन के लिए WILD बन जाता है। कई उत्तरजीवी हों तो हर एक अपनी पंक्ति में गोली चलाता है।',
		'ज़ॉम्बी रील 2 से 5 पर आते हैं। ज़ॉम्बी लाइनें रोकता है: उत्तरजीवी की गोली लगने तक वह किसी से मेल नहीं खाता।',
		'गुणक',
		'×2 या अधिक के WILD से गुज़रने वाली जीतने वाली लाइन उन गुणकों के जोड़ से गुणा होती है। {act2} में बेस गेम में गोली लगा हर ज़ॉम्बी WILD ×{rescueMult} बन जाता है।',
		'{sc} या अधिक Scatter से {fg} और {fs} फ़्री स्पिन मिलते हैं। Scatter का अपना कोई इनाम नहीं है।',
		'{fs} फ़्री स्पिन। गोली लगा ज़ॉम्बी चिपकने वाला WILD ×1 बन जाता है और अंत तक रहता है। जब भी उत्तरजीवी किसी पंक्ति में गोली चलाता है, उस पंक्ति के हर चिपकने वाले WILD को +1 मिलता है, अधिकतम ×{wMax}।',
		'सुबह: आखिरी फ़्री स्पिन में गोलियों के बाद सभी चिपकने वाले WILD के गुणक दोगुने हो जाते हैं।',
		'{fg} जैसा, पर शुरुआत में {sfgK} चिपकने वाले WILD ×{sfgM} होते हैं।',
		'{fg} जैसा, पर शुरुआत में {mfgK} चिपकने वाले WILD ×{mfgM} होते हैं।',
		'पहले स्पिन से पहले तीन उत्तरजीवियों में से एक चुनें। चुनाव केवल यह बदलता है कि बोर्ड के पास कौन खड़ा है और कैसे चलता है। इससे कोई परिणाम, संभावना या RTP नहीं बदलता।',
		'हर लाइन पर केवल सबसे ऊँचा परिणाम गिना जाता है। अधिकतम कुल इनाम: {max}×।',
		'रील 1 पर WILD। अपनी पंक्ति में गोली चलाकर हर ज़ॉम्बी को WILD बनाता है।',
		'उत्तरजीवी की गोली लगने तक लाइनें रोकता है।',
		'अपना उत्तरजीवी चुनें',
		'फ़्री स्पिन दोबारा ट्रिगर नहीं होते: फ़ीचर में हमेशा {fs} स्पिन होते हैं।',
		'हर गोली से बढ़ने वाले चिपकने वाले WILD के साथ {fs} फ़्री स्पिन।',
	],
	ar: [
		'يحل WILD محل كل الرموز ما عدا Scatter. لا يظهر WILD من البكرات: لا يصنعه إلا الناجون. خمسة WILD على خط تمنح {w5}×.',
		'يظهر الناجي على البكرة 1 فقط ويُحتسب WILD. عند ظهوره يطلق النار على طول صفه: يتحول كل زومبي في ذلك الصف إلى WILD في هذه الدورة. إذا ظهر عدة ناجين يطلق كل منهم النار على صفه.',
		'يظهر الزومبي على البكرات 2 إلى 5. الزومبي يقطع الخطوط: لا يتطابق مع أي شيء حتى يصيبه ناجٍ.',
		'المضاعفات',
		'الخط الرابح الذي يمر بـWILD ×2 أو أكثر يُضرب في مجموع تلك المضاعفات. في {act2} يصبح كل زومبي يُصاب في اللعبة الأساسية WILD ×{rescueMult}.',
		'{sc} Scatter أو أكثر تمنح {fg} مع {fs} دورات مجانية. لا جائزة لـScatter بحد ذاته.',
		'{fs} دورات مجانية. الزومبي المصاب يصبح WILD لاصقًا ×1 ويبقى حتى النهاية. كلما أطلق ناجٍ النار على صف، يزيد كل WILD لاصق في ذلك الصف +1، حتى ×{wMax}.',
		'الفجر: في آخر دورة مجانية، بعد الطلقات، تتضاعف مضاعفات كل WILD لاصق.',
		'مثل {fg}، لكنها تبدأ بـ{sfgK} WILD لاصقة ×{sfgM}.',
		'مثل {fg}، لكنها تبدأ بـ{mfgK} WILD لاصقة ×{mfgM}.',
		'قبل الدورة الأولى، اختر واحدًا من ثلاثة ناجين. لا يغيّر اختيارك إلا من يقف بجانب اللوحة وحركاته، ولا يغيّر أي نتيجة أو احتمال أو RTP.',
		'لا يُحتسب على كل خط إلا أعلى نتيجة. الحد الأقصى للجائزة الكلية: {max}×.',
		'WILD على البكرة 1. يطلق النار على صفه ويحوّل كل زومبي إلى WILD.',
		'يقطع الخطوط حتى يصيبه ناجٍ.',
		'اختر ناجيك',
		'لا تُعاد الدورات المجانية: الميزة دائمًا {fs} دورات.',
		'{fs} دورات مجانية مع WILD لاصقة تقوى مع كل طلقة.',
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
		...ZOMBIE,
		w5: wildFive(),
		fs: MODE_FIGURES.fs,
		rescueMult: MODE_FIGURES.rescueMult,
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
			{ title: names.SV, body: [t[1]] },
			{ title: names.Z, body: [t[2]] },
			{ title: t[3], body: [t[4]] },
			{ title: N.fg, body: [t[5], t[6], t[7]] },
			{ title: N.sfg, body: [t[8]] },
			{ title: N.buy3, body: [t[9]] },
			{ title: t[14], body: [t[10]] },
		],
		scatter: () => t[5],
		tiers: [t[16], t[8], t[9]],
		limits: t[15],
		special: { SV: t[12], Z: t[13], S: t[5] },
		symbols: { ...names, W: 'WILD' },
		pickTitle: t[14],
		ptFoot: (max) =>
			key === 'en'
				? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
				: fill(COPY[key][11].replace('{max}', max)),
	};
};
