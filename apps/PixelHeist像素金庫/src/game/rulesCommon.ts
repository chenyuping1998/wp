import { stateI18nDerived, stateUrlDerived } from 'state-shared';

import type { getSocialTerms } from './socialTerms';


type Terms = ReturnType<typeof getSocialTerms>;

export const RULES_LANGS = [
	'ar',
	'de',
	'es',
	'fr',
	'id',
	'ja',
	'ko',
	'pl',
	'pt',
	'ru',
	'tr',
	'vi',
	'zh',
	'fi',
	'hi',
] as const;
export type RulesLang = (typeof RULES_LANGS)[number] | 'en';

export const rulesLang = (): RulesLang => {
	const lang = stateUrlDerived.lang();
	return (RULES_LANGS as readonly string[]).includes(lang) ? (lang as RulesLang) : 'en';
};

/** The locale's grouping and decimal mark, Latin digits (the bet bar uses them too). */
export const numberIn = (lang: RulesLang, value: number) =>
	new Intl.NumberFormat(`${lang}-u-nu-latn`).format(value);
export const pctIn = (lang: RulesLang, value: number) =>
	new Intl.NumberFormat(`${lang}-u-nu-latn`, {
		style: 'percent',
		minimumFractionDigits: 2,
		maximumFractionDigits: 2,
	}).format(value);

export type RulesVars = {
	/** title case, as the first sentence uses it */
	game: string;
	reels: number;
	rows: number;
	/** vaults that open HOLD & SPIN */
	trigger: number;
	rtpRange: string;
	rtpLow: string;
	rtpHigh: string;
	/** formatted number, no × */
	maxWin: string;
	/** the Buy Bonus button's name as the controls list prints it */
	buyName: string;
};

/**
 * The bet bar's controls in the order they sit on it (bar v3, ui/MummyBar.svelte:
 * the buy tile, then along the console the menu bars and the menu panel's rows,
 * BALANCE / WIN, the BET box and its arrows, Spin, Auto Spin over Turbo). Texts
 * may carry {balance} {win} {start} {info} {paytable} {settings} {min} {max},
 * filled by ui/ModalGameRules.svelte with the bar's own labels and round range.
 */
export type ControlKey =
	| 'buy'
	| 'menu'
	| 'info'
	| 'paytable'
	| 'settings'
	| 'sound'
	| 'readout'
	| 'amount'
	| 'stepper'
	| 'spin'
	| 'auto'
	| 'turbo';
export const CONTROL_ORDER: readonly ControlKey[] = [
	'buy',
	'menu',
	'info',
	'paytable',
	'settings',
	'sound',
	'readout',
	'amount',
	'stepper',
	'spin',
	'auto',
	'turbo',
];

export type CommonText = {
	dir?: 'rtl';
	gameRulesCaps: string;
	gameRulesTitle: string;
	howTitle: string;
	controlsTitle: string;
	controls: Record<ControlKey, readonly [name: string, text: string]>;
	skipNote: string;
	modesTitle: string;
	modesHead: readonly [string, string, string, string];
	baseGame: string;
	everySpin: string;
	buyFor: (cost: number | string) => string;
	maxWinCell: (maxWin: string) => string;
	modesNote: string;
	wildTitle: string;
	entryTitle: string;
	entry: (v: RulesVars) => string;
	maxTitle: string;
	max: (v: RulesVars) => string;
	foot: string;
	payTableTitle: string;
};

const english = (T: Terms, social: boolean): CommonText => ({
	gameRulesCaps: 'GAME RULES',
	gameRulesTitle: 'Game Rules',
	howTitle: 'How to play',
	controlsTitle: 'Controls',
	controls: {
		buy: [
			T.buyBonusName,
			`The gold-framed button at the left end of the bar. Opens the feature menu: {b1}, {b2} and {b3} can be ${T.bought} outright for the stated multiple of your ${T.bet}, and {a1} and {a2} can be switched on or off for every spin. The ${T.cost} is shown before you confirm, and the ${T.bet} can still be changed at the top of the menu. Dimmed while a round is playing and hidden during {fg}.`,
		],
		menu: [
			'Menu',
			'The three bars at the left of the console. Opens a panel with {info}, {paytable} and {settings}, and two volume sliders. While the panel is open the bars show an X: press it again, press anywhere else or press Esc to close it.',
		],
		info: ['Info', 'Opens these game rules.'],
		settings: [
			'Settings',
			'Opens the volume controls: master volume, music and sound effects, each set separately.',
		],
		paytable: [
			T.payTableCaps,
			`Lists every symbol and what it ${T.pays} for 3, 4 and 5 of a kind.`,
		],
		sound: [
			'Sound and music',
			'The two sliders in the menu panel: the speaker sets the sound effects, the note the music. Drag a slider all the way to the left to silence it; {settings} also has the master volume.',
		],
		readout: [
			'Balance and win',
			"{balance}, beside the menu bars, shows what you have. While a round has a win to show, {win} appears next to it and counts up to the round's total.",
		],
		amount: [
			social ? 'Amount' : 'Bet amount',
			`The box on the console shows the current ${T.bet}; the line along its foot shows where it sits among the ${T.betLevels}. Press it to open the ${T.betMenu} beside it and choose any level directly.`,
		],
		stepper: [
			'Decrease / increase',
			`The two arrows right of that box step the ${T.bet} down or up one level per press.`,
		],
		spin: [
			'Spin',
			`The large round button near the right end of the console. Starts a round for the current ${T.bet}; the space bar does the same. Its arrows turn while the reels are moving — press it again then to bring them to rest early.`,
		],
		auto: [
			'Auto Spin',
			'The upper small button at the right end of the console. Opens a panel to choose how many rounds to play automatically, from {min} up to {max} or unlimited (∞); pick a number, then press {start} or Spin. While it runs, Spin counts down the rounds left. Press Auto Spin or Spin again to stop.',
		],
		turbo: [
			'Turbo',
			'The lower small button at the right end of the console. Press it to turn turbo on (the button turns dark with a gold bolt): shorter spins and win presentations. Press it again to turn it off.',
		],
	},
	skipNote: 'While a big win is being counted up, tapping anywhere skips to the final amount.',
	modesTitle: 'RTP & Max Win by mode',
	modesHead: ['Mode', 'How to enter', 'RTP', 'Max win'],
	baseGame: 'Base game',
	everySpin: 'Every spin',
	buyFor: (cost) => `${T.entryVerb} for ${cost}× ${T.bet}`,
	maxWinCell: (maxWin) => `${maxWin}× ${T.bet}`,
	modesNote: `Max win is a multiple of the ${T.baseBet}, not of a feature's entry ${T.cost}. When a round reaches the cap it ends immediately and the capped amount is ${T.paid}.`,
	wildTitle: 'Wild',
	entryTitle: 'Feature Entry',
	entry: (v) =>
		`Instead of waiting for ${v.trigger} vaults, each feature can be ${T.bought} directly with the ${T.buyBonusName} button, for the ${T.cost} shown in the table above. Each mode's RTP is shown there alongside its ${T.cost}; across all modes it ranges from ${v.rtpLow} to ${v.rtpHigh}.`,
	maxTitle: 'Max Win',
	max: (v) =>
		`The maximum ${T.payout} is capped at ${v.maxWin}× the ${T.baseBet} in every mode. Once the cap is reached the round ends immediately and the maximum win is awarded.`,
	foot: `${T.disclaimerOpening} A consistent internet connection is required. In the event of a disconnection, reload the game to finish any uncompleted rounds. The expected return is calculated over many plays. The game display is not representative of any physical device and is for illustrative purposes only. Winnings are settled according to the amount received from the Remote Game Server and not from events within the web browser.`,
	payTableTitle: T.payTableUpper,
});

/** Labels the bet bar draws in the player's language: the rules name the same plates. */
const plate = (key: string) => stateI18nDerived.translate(key);

const TEXT: Record<Exclude<RulesLang, 'en'>, () => CommonText> = {
	de: () => ({
		gameRulesCaps: 'SPIELREGELN',
		gameRulesTitle: 'Spielregeln',
		howTitle: 'So wird gespielt',
		controlsTitle: 'Bedienung',
		controls: {
			buy: [
				'Bonus kaufen',
				'Die goldgerahmte Taste am linken Ende der Leiste. Öffnet das Feature-Menü: {b1}, {b2} und {b3} lassen sich dort direkt zum angegebenen Vielfachen Ihres Einsatzes kaufen, {a1} und {a2} für jeden Spin ein- oder ausschalten. Der Preis wird vor der Bestätigung angezeigt, und der Einsatz lässt sich oben im Menü noch ändern. Während einer Runde ist sie abgeblendet, in {fg} ausgeblendet.',
			],
			menu: [
				'Menü',
				'Die drei Balken links auf der Konsole. Öffnet ein Feld mit {info}, {paytable} und {settings} sowie zwei Lautstärkereglern. Solange es offen ist, zeigen die Balken ein X: erneut drücken, irgendwo anders drücken oder Esc schließt es.',
			],
			info: ['Info', 'Öffnet diese Spielregeln.'],
			settings: [
				'Einstellungen',
				'Öffnet die Lautstärkeregler: Gesamtlautstärke, Musik und Soundeffekte, jeweils separat einstellbar.',
			],
			paytable: [
				'Gewinntabelle',
				'Listet jedes Symbol und seinen Gewinn für 3, 4 und 5 gleiche Symbole.',
			],
			sound: [
				'Ton und Musik',
				'Die zwei Regler im Menüfeld: der Lautsprecher regelt die Soundeffekte, die Note die Musik. Ganz nach links geschoben ist der Ton aus; die Gesamtlautstärke steht unter {settings}.',
			],
			readout: [
				'Guthaben und Gewinn',
				'{balance} neben den Menübalken zeigt Ihr Guthaben. Hat eine Runde einen Gewinn, erscheint daneben {win} und zählt bis zur Gesamtsumme der Runde hoch.',
			],
			amount: [
				'Einsatzbetrag',
				'Das Feld auf der Konsole zeigt den aktuellen Einsatz; die Linie an seinem unteren Rand zeigt, wo er unter den Einsatzstufen liegt. Drücken Sie darauf, um daneben das Einsatzmenü zu öffnen und direkt eine Stufe zu wählen.',
			],
			stepper: [
				'Verringern / Erhöhen',
				'Die zwei Pfeile rechts neben dem Feld senken oder erhöhen den Einsatz um eine Stufe pro Druck.',
			],
			spin: [
				'Drehen',
				'Die große runde Taste nahe dem rechten Ende der Konsole. Startet eine Runde mit dem aktuellen Einsatz; die Leertaste bewirkt dasselbe. Während sich die Walzen drehen, drehen sich ihre Pfeile mit – ein erneuter Druck hält die Walzen dann vorzeitig an.',
			],
			auto: [
				'Autospin',
				'Die obere kleine Taste am rechten Ende der Konsole. Öffnet ein Feld, in dem Sie wählen, wie viele Runden automatisch gespielt werden: von {min} bis {max} oder unbegrenzt (∞); Anzahl wählen, dann {start} oder Drehen drücken. Während des Laufs zählt die Drehen-Taste die restlichen Runden herunter. Autospin oder Drehen erneut drücken beendet ihn.',
			],
			turbo: [
				'Turbo',
				'Die untere kleine Taste am rechten Ende der Konsole. Ein Druck schaltet Turbo ein (die Taste wird dunkel mit goldenem Blitz): kürzere Drehungen und Gewinnanimationen. Ein weiterer Druck schaltet ihn aus.',
			],
		},
		skipNote:
			'Während ein großer Gewinn hochgezählt wird, springt ein Tippen an eine beliebige Stelle direkt zum Endbetrag.',
		modesTitle: 'RTP und Maximalgewinn je Modus',
		modesHead: ['Modus', 'Zugang', 'RTP', 'Maximalgewinn'],
		baseGame: 'Basisspiel',
		everySpin: 'Jeder Spin',
		buyFor: (cost) => `Kauf für ${cost}× Einsatz`,
		maxWinCell: (maxWin) => `${maxWin}× Einsatz`,
		modesNote:
			'Der Maximalgewinn ist ein Vielfaches des Grundeinsatzes, nicht des Einstiegspreises eines Features. Erreicht eine Runde die Obergrenze, endet sie sofort und der begrenzte Betrag wird ausgezahlt.',
		wildTitle: 'Wild',
		entryTitle: 'Feature-Einstieg',
		entry: (v) =>
			`Statt auf ${v.trigger} Tresore zu warten, kann jedes Feature direkt über die Schaltfläche „${v.buyName}“ gekauft werden – zum Preis aus der Tabelle oben. Dort steht neben dem Preis auch der RTP jedes Modus; über alle Modi liegt er zwischen ${v.rtpLow} und ${v.rtpHigh}.`,
		maxTitle: 'Maximalgewinn',
		max: (v) =>
			`Die maximale Auszahlung ist in jedem Modus auf das ${v.maxWin}-Fache des Grundeinsatzes begrenzt. Sobald die Obergrenze erreicht ist, endet die Runde sofort und der Maximalgewinn wird ausgezahlt.`,
		foot: 'Bei Fehlfunktionen werden alle Auszahlungen und Spiele ungültig. Eine stabile Internetverbindung ist erforderlich. Laden Sie das Spiel nach einem Verbindungsabbruch neu, um nicht abgeschlossene Runden zu beenden. Die erwartete Auszahlung wird über sehr viele Spiele berechnet. Die Spieldarstellung entspricht keinem physischen Gerät und dient nur der Veranschaulichung. Gewinne werden nach dem Betrag abgerechnet, den der Remote Game Server übermittelt, nicht nach Ereignissen im Webbrowser.',
		payTableTitle: plate('PAYTABLE'),
	}),
	es: () => ({
		gameRulesCaps: 'REGLAS DEL JUEGO',
		gameRulesTitle: 'Reglas del juego',
		howTitle: 'Cómo jugar',
		controlsTitle: 'Controles',
		controls: {
			buy: [
				'Comprar bono',
				'El botón de marco dorado del extremo izquierdo de la barra. Abre el menú de funciones: allí puedes comprar {b1}, {b2} y {b3} por el múltiplo indicado de tu apuesta, y activar o desactivar {a1} y {a2} para cada giro. El coste se muestra antes de confirmar y la apuesta aún puede cambiarse en la parte superior del menú. Se atenúa durante una ronda y se oculta en {fg}.',
			],
			menu: [
				'Menú',
				'Las tres barras a la izquierda de la consola. Abre un panel con {info}, {paytable} y {settings}, y dos controles de volumen. Mientras está abierto, las barras muestran una X: púlsala de nuevo, pulsa en cualquier otro lugar o pulsa Esc para cerrarlo.',
			],
			info: ['Info', 'Abre estas reglas del juego.'],
			settings: [
				'Ajustes',
				'Abre los controles de volumen: volumen general, música y efectos de sonido, cada uno por separado.',
			],
			paytable: [
				'Tabla de pagos',
				'Muestra cada símbolo y lo que paga por 3, 4 y 5 iguales.',
			],
			sound: [
				'Sonido y música',
				'Los dos controles deslizantes del panel del menú: el altavoz ajusta los efectos de sonido y la nota, la música. Arrastra uno del todo a la izquierda para silenciarlo; el volumen general está en {settings}.',
			],
			readout: [
				'Saldo y ganancia',
				'{balance}, junto a las barras del menú, muestra lo que tienes. Cuando una ronda tiene una ganancia que mostrar, aparece {win} a su lado y cuenta hasta el total de la ronda.',
			],
			amount: [
				'Importe de la apuesta',
				'La casilla de la consola muestra la apuesta actual; la línea de su borde inferior indica dónde está entre los niveles de apuesta. Púlsala para abrir a su lado el menú de apuestas y elegir directamente cualquier nivel.',
			],
			stepper: [
				'Bajar / subir',
				'Las dos flechas a la derecha de esa casilla bajan o suben la apuesta un nivel por pulsación.',
			],
			spin: [
				'Girar',
				'El botón redondo grande cerca del extremo derecho de la consola. Inicia una ronda con la apuesta actual; la barra espaciadora hace lo mismo. Sus flechas giran mientras los carretes se mueven: púlsalo de nuevo entonces para detenerlos antes de tiempo.',
			],
			auto: [
				'Giro automático',
				'El botón pequeño superior del extremo derecho de la consola. Abre un panel para elegir cuántas rondas jugar automáticamente, de {min} a {max} o ilimitadas (∞); elige un número y pulsa {start} o Girar. Mientras dura, Girar cuenta las rondas que quedan. Pulsa Giro automático o Girar de nuevo para detenerlo.',
			],
			turbo: [
				'Turbo',
				'El botón pequeño inferior del extremo derecho de la consola. Púlsalo para activar el turbo (el botón se oscurece con un rayo dorado): giros y presentaciones de ganancias más cortos. Púlsalo de nuevo para desactivarlo.',
			],
		},
		skipNote: 'Mientras se cuenta una gran ganancia, tocar en cualquier lugar salta al importe final.',
		modesTitle: 'RTP y ganancia máxima por modo',
		modesHead: ['Modo', 'Cómo entrar', 'RTP', 'Ganancia máx.'],
		baseGame: 'Juego base',
		everySpin: 'Cada giro',
		buyFor: (cost) => `Compra por ${cost}× la apuesta`,
		maxWinCell: (maxWin) => `${maxWin}× la apuesta`,
		modesNote:
			'La ganancia máxima es un múltiplo de la apuesta base, no del coste de entrada de una función. Cuando una ronda alcanza el límite, termina de inmediato y se paga el importe limitado.',
		wildTitle: 'Wild',
		entryTitle: 'Entrada a las funciones',
		entry: (v) =>
			`En lugar de esperar a ${v.trigger} cámaras, cada función puede comprarse directamente con el botón ${v.buyName}, por el coste indicado en la tabla de arriba. Allí también figura el RTP de cada modo junto a su coste; entre todos los modos va de ${v.rtpLow} a ${v.rtpHigh}.`,
		maxTitle: 'Ganancia máxima',
		max: (v) =>
			`El pago máximo está limitado a ${v.maxWin}× la apuesta base en todos los modos. Al alcanzar el límite, la ronda termina de inmediato y se otorga la ganancia máxima.`,
		foot: 'Un mal funcionamiento anula todos los pagos y jugadas. Se requiere una conexión a internet estable. En caso de desconexión, vuelve a cargar el juego para terminar las rondas pendientes. El retorno esperado se calcula sobre muchas jugadas. La pantalla del juego no representa ningún dispositivo físico y es solo ilustrativa. Las ganancias se liquidan según el importe recibido del servidor remoto de juego (Remote Game Server) y no según lo que ocurra en el navegador.',
		payTableTitle: plate('PAYTABLE'),
	}),
	fr: () => ({
		gameRulesCaps: 'RÈGLES DU JEU',
		gameRulesTitle: 'Règles du jeu',
		howTitle: 'Comment jouer',
		controlsTitle: 'Commandes',
		controls: {
			buy: [
				'Acheter bonus',
				'Le bouton à cadre doré à l’extrémité gauche de la barre. Ouvre le menu des fonctions : {b1}, {b2} et {b3} s’y achètent directement pour le multiple indiqué de votre mise, et {a1} et {a2} s’y activent ou se désactivent pour chaque tour. Le coût s’affiche avant de confirmer et la mise peut encore être modifiée en haut du menu. Il est grisé pendant une partie et masqué pendant {fg}.',
			],
			menu: [
				'Menu',
				'Les trois barres à gauche de la console. Ouvre un panneau avec {info}, {paytable} et {settings}, et deux curseurs de volume. Tant qu\'il est ouvert, les barres affichent un X : appuyez de nouveau dessus, appuyez ailleurs ou appuyez sur Échap pour le fermer.',
			],
			info: ['Info', 'Ouvre ces règles du jeu.'],
			settings: [
				'Paramètres',
				'Ouvre les réglages du volume : volume général, musique et effets sonores, chacun séparément.',
			],
			paytable: [
				'Table des gains',
				'Liste chaque symbole et ce qu’il paie pour 3, 4 et 5 identiques.',
			],
			sound: [
				'Son et musique',
				'Les deux curseurs du panneau du menu : le haut-parleur règle les effets sonores, la note la musique. Faites glisser un curseur tout à gauche pour le couper ; le volume général se trouve dans {settings}.',
			],
			readout: [
				'Solde et gain',
				'{balance}, à côté des barres du menu, indique ce que vous avez. Quand une partie a un gain à afficher, {win} apparaît à côté et compte jusqu\'au total de la partie.',
			],
			amount: [
				'Montant de la mise',
				'La case de la console affiche la mise actuelle ; la ligne au bas de la case indique sa place parmi les niveaux de mise. Appuyez dessus pour ouvrir à côté le menu des mises et choisir directement un niveau.',
			],
			stepper: [
				'Diminuer / augmenter',
				'Les deux flèches à droite de cette case baissent ou augmentent la mise d\'un niveau par appui.',
			],
			spin: [
				'Lancer',
				'Le grand bouton rond près de l\'extrémité droite de la console. Lance une partie avec la mise actuelle ; la barre d\'espace fait de même. Ses flèches tournent pendant que les rouleaux bougent : appuyez de nouveau à ce moment-là pour les arrêter plus tôt.',
			],
			auto: [
				'Jeu automatique',
				'Le petit bouton du haut à l\'extrémité droite de la console. Ouvre un panneau pour choisir combien de parties jouer automatiquement, de {min} à {max} ou sans limite (∞) ; choisissez un nombre, puis appuyez sur {start} ou sur Lancer. Pendant le jeu automatique, Lancer décompte les parties restantes. Appuyez de nouveau sur Jeu automatique ou sur Lancer pour l\'arrêter.',
			],
			turbo: [
				'Turbo',
				'Le petit bouton du bas à l\'extrémité droite de la console. Un appui active le turbo (le bouton devient sombre avec un éclair doré) : tours et présentations des gains plus courts. Un nouvel appui le désactive.',
			],
		},
		skipNote: 'Pendant le décompte d’un gros gain, toucher n’importe où passe directement au montant final.',
		modesTitle: 'RTP et gain maximal par mode',
		modesHead: ['Mode', 'Accès', 'RTP', 'Gain max'],
		baseGame: 'Jeu de base',
		everySpin: 'Chaque tour',
		buyFor: (cost) => `Achat pour ${cost}× la mise`,
		maxWinCell: (maxWin) => `${maxWin}× la mise`,
		modesNote:
			'Le gain maximal est un multiple de la mise de base, et non du coût d’entrée d’une fonction. Lorsqu’une partie atteint ce plafond, elle se termine immédiatement et le montant plafonné est payé.',
		wildTitle: 'Wild',
		entryTitle: 'Accès aux fonctions',
		entry: (v) =>
			`Au lieu d’attendre ${v.trigger} coffres, chaque fonction peut être achetée directement avec le bouton ${v.buyName}, au coût indiqué dans le tableau ci-dessus. Le RTP de chaque mode y figure à côté de son coût ; tous modes confondus, il va de ${v.rtpLow} à ${v.rtpHigh}.`,
		maxTitle: 'Gain maximal',
		max: (v) =>
			`Le paiement maximal est plafonné à ${v.maxWin}× la mise de base dans tous les modes. Une fois le plafond atteint, la partie se termine immédiatement et le gain maximal est attribué.`,
		foot: 'Tout dysfonctionnement annule tous les paiements et toutes les parties. Une connexion Internet stable est nécessaire. En cas de déconnexion, rechargez le jeu pour terminer les parties inachevées. Le retour attendu est calculé sur un grand nombre de parties. L’affichage du jeu ne représente aucun appareil physique et n’est fourni qu’à titre d’illustration. Les gains sont réglés selon le montant reçu du serveur de jeu distant (Remote Game Server) et non selon les événements du navigateur.',
		payTableTitle: plate('PAYTABLE'),
	}),
	pt: () => ({
		gameRulesCaps: 'REGRAS DO JOGO',
		gameRulesTitle: 'Regras do jogo',
		howTitle: 'Como jogar',
		controlsTitle: 'Controles',
		controls: {
			buy: [
				'Comprar bônus',
				'O botão de moldura dourada na ponta esquerda da barra. Abre o menu de recursos: lá você compra {b1}, {b2} e {b3} pelo múltiplo indicado da sua aposta e ativa ou desativa {a1} e {a2} para cada rodada. O custo aparece antes de confirmar, e a aposta ainda pode ser alterada no topo do menu. Fica esmaecido durante uma rodada e oculto em {fg}.',
			],
			menu: [
				'Menu',
				'As três barras à esquerda do console. Abre um painel com {info}, {paytable} e {settings}, além de dois controles de volume. Enquanto o painel está aberto, as barras mostram um X: toque nele de novo, toque em qualquer outro lugar ou pressione Esc para fechar.',
			],
			info: ['Info', 'Abre estas regras do jogo.'],
			settings: [
				'Configurações',
				'Abre os controles de volume: volume geral, música e efeitos sonoros, cada um ajustado separadamente.',
			],
			paytable: [
				'Tabela de pagamentos',
				'Lista cada símbolo e quanto paga por 3, 4 e 5 iguais.',
			],
			sound: [
				'Som e música',
				'Os dois controles deslizantes do painel do menu: o alto-falante ajusta os efeitos sonoros e a nota, a música. Arraste um controle todo para a esquerda para silenciá-lo; o volume geral fica em {settings}.',
			],
			readout: [
				'Saldo e ganho',
				'{balance}, ao lado das barras do menu, mostra o que você tem. Quando uma rodada tem um ganho a mostrar, {win} aparece ao lado e conta até o total da rodada.',
			],
			amount: [
				'Valor da aposta',
				'A caixa no console mostra a aposta atual; a linha na base da caixa mostra onde ela está entre os níveis de aposta. Toque nela para abrir ao lado o menu de apostas e escolher qualquer nível diretamente.',
			],
			stepper: [
				'Diminuir / aumentar',
				'As duas setas à direita dessa caixa diminuem ou aumentam a aposta um nível por toque.',
			],
			spin: [
				'Girar',
				'O botão redondo grande perto da ponta direita do console. Inicia uma rodada com a aposta atual; a barra de espaço faz o mesmo. Suas setas giram enquanto os rolos se movem: toque nele de novo nesse momento para pará-los antes.',
			],
			auto: [
				'Giro automático',
				'O botão pequeno de cima na ponta direita do console. Abre um painel para escolher quantas rodadas jogar automaticamente, de {min} a {max} ou ilimitadas (∞); escolha um número e toque em {start} ou Girar. Durante a execução, Girar mostra a contagem regressiva das rodadas restantes. Toque em Giro automático ou Girar de novo para parar.',
			],
			turbo: [
				'Turbo',
				'O botão pequeno de baixo na ponta direita do console. Toque para ligar o turbo (o botão fica escuro com um raio dourado): giros e apresentações de ganhos mais curtos. Toque de novo para desligar.',
			],
		},
		skipNote: 'Enquanto um grande ganho é contado, tocar em qualquer lugar pula para o valor final.',
		modesTitle: 'RTP e ganho máximo por modo',
		modesHead: ['Modo', 'Como entrar', 'RTP', 'Ganho máx.'],
		baseGame: 'Jogo base',
		everySpin: 'Toda rodada',
		buyFor: (cost) => `Compre por ${cost}× a aposta`,
		maxWinCell: (maxWin) => `${maxWin}× a aposta`,
		modesNote:
			'O ganho máximo é um múltiplo da aposta base, não do custo de entrada de um recurso. Quando uma rodada atinge o limite, ela termina na hora e o valor limitado é pago.',
		wildTitle: 'Wild',
		entryTitle: 'Entrada nos recursos',
		entry: (v) =>
			`Em vez de esperar por ${v.trigger} cofres, cada recurso pode ser comprado diretamente com o botão ${v.buyName}, pelo custo mostrado na tabela acima. Lá também aparece o RTP de cada modo ao lado do custo; entre todos os modos, ele vai de ${v.rtpLow} a ${v.rtpHigh}.`,
		maxTitle: 'Ganho máximo',
		max: (v) =>
			`O pagamento máximo é limitado a ${v.maxWin}× a aposta base em todos os modos. Ao atingir o limite, a rodada termina na hora e o ganho máximo é concedido.`,
		foot: 'Defeitos anulam todos os pagamentos e jogadas. É necessária uma conexão estável com a internet. Em caso de desconexão, recarregue o jogo para concluir as rodadas pendentes. O retorno esperado é calculado sobre muitas jogadas. A tela do jogo não representa nenhum aparelho físico e é apenas ilustrativa. Os ganhos são liquidados conforme o valor recebido do servidor remoto de jogo (Remote Game Server), e não por eventos no navegador.',
		payTableTitle: plate('PAYTABLE'),
	}),
	pl: () => ({
		gameRulesCaps: 'ZASADY GRY',
		gameRulesTitle: 'Zasady gry',
		howTitle: 'Jak grać',
		controlsTitle: 'Sterowanie',
		controls: {
			buy: [
				'Kup bonus',
				'Przycisk w złotej ramce na lewym końcu paska. Otwiera menu funkcji: {b1}, {b2} i {b3} można tam kupić bezpośrednio za podaną wielokrotność zakładu, a {a1} i {a2} włączyć lub wyłączyć dla każdego obrotu. Koszt jest widoczny przed potwierdzeniem, a zakład można jeszcze zmienić u góry menu. W trakcie rundy jest przygaszony, a w {fg} ukryty.',
			],
			menu: [
				'Menu',
				'Trzy paski po lewej stronie konsoli. Otwiera panel z {info}, {paytable} i {settings} oraz dwoma suwakami głośności. Gdy panel jest otwarty, paski zmieniają się w X: naciśnij go ponownie, naciśnij w innym miejscu lub naciśnij Esc, aby go zamknąć.',
			],
			info: ['Info', 'Otwiera te zasady gry.'],
			settings: [
				'Ustawienia',
				'Otwiera regulację głośności: głośność ogólną, muzykę i efekty dźwiękowe, każde osobno.',
			],
			paytable: [
				'Tabela wypłat',
				'Pokazuje każdy symbol i jego wypłatę za 3, 4 i 5 jednakowych.',
			],
			sound: [
				'Dźwięk i muzyka',
				'Dwa suwaki w panelu menu: głośnik ustawia efekty dźwiękowe, nuta muzykę. Przesuń suwak do końca w lewo, aby wyciszyć; głośność ogólna jest w {settings}.',
			],
			readout: [
				'Saldo i wygrana',
				'{balance} obok pasków menu pokazuje, ile masz. Gdy runda ma wygraną, obok pojawia się {win} i odlicza do sumy rundy.',
			],
			amount: [
				'Kwota zakładu',
				'Pole na konsoli pokazuje bieżący zakład; linia u jego dołu pokazuje, gdzie leży wśród poziomów zakładu. Naciśnij je, aby obok otworzyć menu zakładów i wybrać dowolny poziom bezpośrednio.',
			],
			stepper: [
				'Zmniejsz / zwiększ',
				'Dwie strzałki po prawej od tego pola zmniejszają lub zwiększają zakład o jeden poziom na naciśnięcie.',
			],
			spin: [
				'Zakręć',
				'Duży okrągły przycisk przy prawym końcu konsoli. Rozpoczyna rundę za bieżący zakład; spacja działa tak samo. Gdy bębny się kręcą, jego strzałki się obracają — naciśnij go wtedy ponownie, aby zatrzymać je wcześniej.',
			],
			auto: [
				'Autospin',
				'Górny mały przycisk na prawym końcu konsoli. Otwiera panel wyboru liczby rund granych automatycznie: od {min} do {max} lub bez limitu (∞); wybierz liczbę, a potem naciśnij {start} lub Zakręć. W trakcie Zakręć odlicza pozostałe rundy. Naciśnij ponownie Autospin lub Zakręć, aby zakończyć.',
			],
			turbo: [
				'Turbo',
				'Dolny mały przycisk na prawym końcu konsoli. Naciśnięcie włącza turbo (przycisk ciemnieje i ma złotą błyskawicę): krótsze obroty i prezentacje wygranych. Kolejne naciśnięcie je wyłącza.',
			],
		},
		skipNote:
			'Podczas naliczania dużej wygranej dotknięcie dowolnego miejsca przechodzi od razu do kwoty końcowej.',
		modesTitle: 'RTP i maks. wygrana w trybach',
		modesHead: ['Tryb', 'Jak wejść', 'RTP', 'Maks. wygrana'],
		baseGame: 'Gra podstawowa',
		everySpin: 'Każdy obrót',
		buyFor: (cost) => `Kup za ${cost}× zakład`,
		maxWinCell: (maxWin) => `${maxWin}× zakład`,
		modesNote:
			'Maksymalna wygrana to wielokrotność zakładu podstawowego, a nie kosztu wejścia do funkcji. Gdy runda osiągnie limit, kończy się natychmiast i wypłacana jest kwota limitu.',
		wildTitle: 'Wild',
		entryTitle: 'Wejście do funkcji',
		entry: (v) =>
			`Zamiast czekać na ${v.trigger} skarbców, każdą funkcję można kupić bezpośrednio przyciskiem ${v.buyName} za koszt podany w tabeli powyżej. Obok kosztu znajduje się tam też RTP każdego trybu; we wszystkich trybach wynosi od ${v.rtpLow} do ${v.rtpHigh}.`,
		maxTitle: 'Maksymalna wygrana',
		max: (v) =>
			`Maksymalna wypłata jest ograniczona do ${v.maxWin}× zakładu podstawowego w każdym trybie. Po osiągnięciu limitu runda natychmiast się kończy i przyznawana jest maksymalna wygrana.`,
		foot: 'Awaria unieważnia wszystkie wypłaty i gry. Wymagane jest stabilne połączenie z internetem. W razie rozłączenia wczytaj grę ponownie, aby dokończyć nieukończone rundy. Oczekiwany zwrot jest obliczany na podstawie bardzo wielu gier. Obraz gry nie przedstawia żadnego fizycznego urządzenia i ma charakter wyłącznie poglądowy. Wygrane są rozliczane według kwoty otrzymanej z serwera gry (Remote Game Server), a nie według zdarzeń w przeglądarce.',
		payTableTitle: plate('PAYTABLE'),
	}),
	ru: () => ({
		gameRulesCaps: 'ПРАВИЛА ИГРЫ',
		gameRulesTitle: 'Правила игры',
		howTitle: 'Как играть',
		controlsTitle: 'Управление',
		controls: {
			buy: [
				'Купить бонус',
				'Кнопка в золотой рамке на левом конце панели. Открывает меню функций: {b1}, {b2} и {b3} можно купить сразу за указанное число ставок, а {a1} и {a2} — включить или выключить для каждого вращения. Стоимость показывается до подтверждения, а ставку ещё можно изменить в верхней части меню. Во время раунда кнопка затемнена, в {fg} скрыта.',
			],
			menu: [
				'Меню',
				'Три полоски в левой части консоли. Открывают панель с {info}, {paytable} и {settings}, а также двумя ползунками громкости. Пока панель открыта, полоски превращаются в X: нажмите на него ещё раз, нажмите в любом другом месте или нажмите Esc, чтобы закрыть её.',
			],
			info: ['Инфо', 'Открывает эти правила игры.'],
			settings: [
				'Настройки',
				'Открывает регулировку громкости: общая громкость, музыка и звуковые эффекты, каждая отдельно.',
			],
			paytable: [
				'Таблица выплат',
				'Показывает каждый символ и его выплату за 3, 4 и 5 одинаковых.',
			],
			sound: [
				'Звук и музыка',
				'Два ползунка в панели меню: динамик регулирует звуковые эффекты, нота — музыку. Сдвиньте ползунок до упора влево, чтобы выключить звук; общая громкость — в {settings}.',
			],
			readout: [
				'Баланс и выигрыш',
				'{balance} рядом с полосками меню показывает ваши средства. Когда в раунде есть выигрыш, рядом появляется {win} и отсчитывает сумму раунда.',
			],
			amount: [
				'Размер ставки',
				'Поле на консоли показывает текущую ставку; линия у его нижнего края показывает её место среди уровней ставки. Нажмите на него, чтобы рядом открылось меню ставок, и выберите любой уровень напрямую.',
			],
			stepper: [
				'Уменьшить / увеличить',
				'Две стрелки справа от этого поля уменьшают или увеличивают ставку на один уровень за нажатие.',
			],
			spin: [
				'Вращение',
				'Большая круглая кнопка у правого края консоли. Запускает раунд с текущей ставкой; клавиша пробела делает то же самое. Пока барабаны крутятся, её стрелки вращаются — нажмите её ещё раз, чтобы остановить их раньше.',
			],
			auto: [
				'Автовращение',
				'Верхняя маленькая кнопка на правом краю консоли. Открывает панель выбора числа раундов для автоматической игры: от {min} до {max} или без ограничения (∞); выберите число и нажмите {start} или «Вращение». Пока идёт автоигра, кнопка «Вращение» отсчитывает оставшиеся раунды. Нажмите «Автовращение» или «Вращение» ещё раз, чтобы остановить.',
			],
			turbo: [
				'Турбо',
				'Нижняя маленькая кнопка на правом краю консоли. Нажатие включает турбо (кнопка темнеет, на ней золотая молния): вращения и показ выигрышей короче. Повторное нажатие выключает его.',
			],
		},
		skipNote: 'Пока подсчитывается крупный выигрыш, нажатие в любом месте сразу показывает итоговую сумму.',
		modesTitle: 'RTP и максимальный выигрыш по режимам',
		modesHead: ['Режим', 'Как попасть', 'RTP', 'Макс. выигрыш'],
		baseGame: 'Основная игра',
		everySpin: 'Каждое вращение',
		buyFor: (cost) => `Покупка за ${cost}× ставки`,
		maxWinCell: (maxWin) => `${maxWin}× ставки`,
		modesNote:
			'Максимальный выигрыш кратен базовой ставке, а не стоимости входа в функцию. Когда раунд достигает лимита, он сразу завершается и выплачивается сумма лимита.',
		wildTitle: 'Wild',
		entryTitle: 'Вход в функции',
		entry: (v) =>
			`Вместо того чтобы ждать ${v.trigger} хранилищ, любую функцию можно купить сразу кнопкой «${v.buyName}» по стоимости из таблицы выше. Там же рядом со стоимостью указан RTP каждого режима; по всем режимам он составляет от ${v.rtpLow} до ${v.rtpHigh}.`,
		maxTitle: 'Максимальный выигрыш',
		max: (v) =>
			`Максимальная выплата во всех режимах ограничена ${v.maxWin}× базовой ставки. При достижении лимита раунд сразу завершается и выплачивается максимальный выигрыш.`,
		foot: 'Неисправность аннулирует все выплаты и игры. Требуется стабильное интернет-соединение. При разрыве соединения перезагрузите игру, чтобы завершить незаконченные раунды. Ожидаемый возврат рассчитывается на большом количестве игр. Изображение игры не соответствует какому-либо физическому устройству и служит только для иллюстрации. Выигрыши рассчитываются по сумме, полученной от удалённого игрового сервера (Remote Game Server), а не по событиям в браузере.',
		payTableTitle: plate('PAYTABLE'),
	}),
	tr: () => ({
		gameRulesCaps: 'OYUN KURALLARI',
		gameRulesTitle: 'Oyun kuralları',
		howTitle: 'Nasıl oynanır',
		controlsTitle: 'Kontroller',
		controls: {
			buy: [
				'Bonus satın al',
				'Çubuğun sol ucundaki altın çerçeveli düğme. Özellik menüsünü açar: {b1}, {b2} ve {b3} bahsinizin belirtilen katı karşılığında doğrudan satın alınabilir, {a1} ve {a2} her dönüş için açılıp kapatılabilir. Tutar onaylamadan önce gösterilir ve bahis menünün üstünden hâlâ değiştirilebilir. Tur sırasında soluklaşır, {fg} sırasında gizlenir.',
			],
			menu: [
				'Menü',
				'Konsolun solundaki üç çubuk. {info}, {paytable} ve {settings} ile iki ses kaydırıcısı içeren bir panel açar. Panel açıkken çubuklar X olur: kapatmak için ona yeniden basın, başka bir yere basın ya da Esc tuşuna basın.',
			],
			info: ['Bilgi', 'Bu oyun kurallarını açar.'],
			settings: ['Ayarlar', 'Ses kontrollerini açar: ana ses, müzik ve ses efektleri ayrı ayrı ayarlanır.'],
			paytable: [
				'Ödeme tablosu',
				'Her sembolü ve 3, 4 ve 5’li eşleşmede ne ödediğini listeler.',
			],
			sound: [
				'Ses ve müzik',
				'Menü panelindeki iki kaydırıcı: hoparlör ses efektlerini, nota müziği ayarlar. Sesi kapatmak için kaydırıcıyı en sola sürükleyin; ana ses düzeyi {settings} içindedir.',
			],
			readout: [
				'Bakiye ve kazanç',
				'Menü çubuklarının yanındaki {balance} sahip olduğunuzu gösterir. Bir turda gösterilecek kazanç olduğunda yanında {win} belirir ve turun toplamına kadar sayar.',
			],
			amount: [
				'Bahis tutarı',
				'Konsoldaki kutu mevcut bahsi gösterir; alt kenarındaki çizgi, bahis seviyeleri arasında nerede olduğunu gösterir. Yanında bahis menüsünü açıp herhangi bir seviyeyi doğrudan seçmek için ona basın.',
			],
			stepper: [
				'Azalt / artır',
				'Bu kutunun sağındaki iki ok, her basışta bahsi bir seviye azaltır veya artırır.',
			],
			spin: [
				'Döndür',
				'Konsolun sağ ucuna yakın büyük yuvarlak düğme. Mevcut bahisle bir tur başlatır; boşluk tuşu da aynı işi yapar. Makaralar dönerken okları da döner — makaraları erken durdurmak için o sırada yeniden basın.',
			],
			auto: [
				'Otomatik döndürme',
				'Konsolun sağ ucundaki üstteki küçük düğme. Kaç turun otomatik oynanacağını seçmek için bir panel açar: {min} ile {max} arası ya da sınırsız (∞); bir sayı seçip {start} veya Döndür\'e basın. Çalışırken Döndür kalan turları geri sayar. Durdurmak için Otomatik döndürme\'ye veya Döndür\'e yeniden basın.',
			],
			turbo: [
				'Turbo',
				'Konsolun sağ ucundaki alttaki küçük düğme. Basınca turbo açılır (düğme koyulaşır, üzerinde altın bir şimşek olur): dönüşler ve kazanç gösterimleri kısalır. Yeniden basınca kapanır.',
			],
		},
		skipNote: 'Büyük bir kazanç sayılırken herhangi bir yere dokunmak doğrudan son tutara geçer.',
		modesTitle: 'Moda göre RTP ve maks. kazanç',
		modesHead: ['Mod', 'Giriş', 'RTP', 'Maks. kazanç'],
		baseGame: 'Ana oyun',
		everySpin: 'Her dönüş',
		buyFor: (cost) => `${cost}× bahis karşılığı satın al`,
		maxWinCell: (maxWin) => `${maxWin}× bahis`,
		modesNote:
			'Maksimum kazanç, bir özelliğin giriş maliyetinin değil, temel bahsin katıdır. Bir tur bu sınıra ulaştığında hemen sona erer ve sınırlanan tutar ödenir.',
		wildTitle: 'Wild',
		entryTitle: 'Özelliğe giriş',
		entry: (v) =>
			`${v.trigger} kasayı beklemek yerine her özellik, yukarıdaki tabloda gösterilen maliyet karşılığında ${v.buyName} düğmesiyle doğrudan satın alınabilir. Her modun RTP’si orada maliyetinin yanında gösterilir; tüm modlarda ${v.rtpLow} ile ${v.rtpHigh} arasındadır.`,
		maxTitle: 'Maksimum kazanç',
		max: (v) =>
			`Maksimum ödeme, her modda temel bahsin ${v.maxWin} katıyla sınırlıdır. Sınıra ulaşıldığında tur hemen sona erer ve maksimum kazanç verilir.`,
		foot: 'Arıza durumunda tüm ödemeler ve oyunlar geçersizdir. Kesintisiz bir internet bağlantısı gerekir. Bağlantı kesilirse tamamlanmamış turları bitirmek için oyunu yeniden yükleyin. Beklenen getiri çok sayıda oyun üzerinden hesaplanır. Oyun ekranı herhangi bir fiziksel cihazı temsil etmez ve yalnızca görsel amaçlıdır. Kazançlar, web tarayıcısındaki olaylara göre değil, Uzak Oyun Sunucusu’ndan (Remote Game Server) alınan tutara göre ödenir.',
		payTableTitle: plate('PAYTABLE'),
	}),
	fi: () => ({
		gameRulesCaps: 'PELISÄÄNNÖT',
		gameRulesTitle: 'Pelisäännöt',
		howTitle: 'Näin pelaat',
		controlsTitle: 'Ohjaimet',
		controls: {
			buy: [
				'Osta bonus',
				'Palkin vasemman pään kultakehyksinen painike. Avaa ominaisuusvalikon: {b1}, {b2} ja {b3} voi ostaa siellä suoraan ilmoitetulla panoksen kerrannaisella, ja {a1} ja {a2} voi kytkeä päälle tai pois jokaista pyöräytystä varten. Hinta näytetään ennen vahvistusta, ja panosta voi vielä muuttaa valikon yläosassa. Himmeänä kierroksen aikana, piilossa {fg} -ominaisuudessa.',
			],
			menu: [
				'Valikko',
				'Konsolin vasemman reunan kolme palkkia. Avaa paneelin, jossa ovat {info}, {paytable} ja {settings} sekä kaksi äänenvoimakkuuden liukusäädintä. Kun paneeli on auki, palkit näkyvät X:nä: sulje paneeli painamalla sitä uudelleen, painamalla muualle tai painamalla Esc.',
			],
			info: ['Info', 'Avaa nämä pelisäännöt.'],
			settings: [
				'Asetukset',
				'Avaa äänenvoimakkuuden säätimet: kokonaisäänenvoimakkuus, musiikki ja ääniefektit, kukin erikseen.',
			],
			paytable: [
				'Voittotaulukko',
				'Luettelee jokaisen symbolin ja sen voiton 3, 4 ja 5 samanlaisesta.',
			],
			sound: [
				'Äänet ja musiikki',
				'Valikkopaneelin kaksi liukusäädintä: kaiutin säätää äänitehosteita, nuotti musiikkia. Vedä säädin kokonaan vasemmalle mykistääksesi sen; kokonaisäänenvoimakkuus on kohdassa {settings}.',
			],
			readout: [
				'Saldo ja voitto',
				'Valikkopalkkien vieressä oleva {balance} näyttää, mitä sinulla on. Kun kierroksella on näytettävä voitto, sen viereen ilmestyy {win}, joka laskee kierroksen kokonaissummaan.',
			],
			amount: [
				'Panoksen määrä',
				'Konsolin ruutu näyttää nykyisen panoksen; sen alareunan viiva näyttää, missä kohtaa panostasoja se on. Paina ruutua avataksesi panosvalikon sen viereen ja valitse mikä tahansa taso suoraan.',
			],
			stepper: [
				'Pienennä / suurenna',
				'Ruudun oikealla puolella olevat kaksi nuolta pienentävät tai suurentavat panosta yhden tason painallusta kohden.',
			],
			spin: [
				'Pyöritä',
				'Suuri pyöreä painike konsolin oikean reunan lähellä. Aloittaa kierroksen nykyisellä panoksella; välilyönti tekee saman. Sen nuolet pyörivät rullien liikkuessa — paina sitä silloin uudelleen pysäyttääksesi ne aikaisemmin.',
			],
			auto: [
				'Automaattipyöritys',
				'Konsolin oikean reunan ylempi pieni painike. Avaa paneelin, josta valitaan automaattisesti pelattavien kierrosten määrä: {min}–{max} tai rajaton (∞); valitse määrä ja paina sitten {start} tai Pyöritä. Ajon aikana Pyöritä laskee jäljellä olevat kierrokset. Pysäytä painamalla Automaattipyöritystä tai Pyöritä uudelleen.',
			],
			turbo: [
				'Turbo',
				'Konsolin oikean reunan alempi pieni painike. Painallus kytkee turbon päälle (painike tummuu ja siihen tulee kultainen salama): lyhyemmät pyöräytykset ja voittoesitykset. Uusi painallus kytkee sen pois.',
			],
		},
		skipNote: 'Kun suurta voittoa lasketaan, napautus mihin tahansa siirtyy suoraan loppusummaan.',
		modesTitle: 'RTP ja maksimivoitto tiloittain',
		modesHead: ['Tila', 'Pääsy', 'RTP', 'Maksimivoitto'],
		baseGame: 'Peruspeli',
		everySpin: 'Jokainen kierros',
		buyFor: (cost) => `Osta hintaan ${cost}× panos`,
		maxWinCell: (maxWin) => `${maxWin}× panos`,
		modesNote:
			'Maksimivoitto on peruspanoksen kerrannainen, ei ominaisuuden sisäänpääsyhinnan. Kun kierros saavuttaa rajan, se päättyy heti ja rajan mukainen summa maksetaan.',
		wildTitle: 'Wild',
		entryTitle: 'Ominaisuuksiin pääsy',
		entry: (v) =>
			`${v.trigger} holvin tuloa odottamatta jokaisen ominaisuuden voi ostaa suoraan ${v.buyName}-painikkeella yllä olevan taulukon hintaan. Taulukossa näkyy myös kunkin tilan RTP hinnan vieressä; kaikissa tiloissa se on ${v.rtpLow}–${v.rtpHigh}.`,
		maxTitle: 'Maksimivoitto',
		max: (v) =>
			`Suurin mahdollinen voitonmaksu on kaikissa tiloissa rajattu ${v.maxWin}-kertaiseen peruspanokseen. Kun raja saavutetaan, kierros päättyy heti ja maksimivoitto maksetaan.`,
		foot: 'Toimintahäiriö mitätöi kaikki voitot ja pelit. Vakaa internetyhteys on välttämätön. Jos yhteys katkeaa, lataa peli uudelleen keskeneräisten kierrosten loppuun viemiseksi. Odotettu palautus lasketaan hyvin suuren pelimäärän perusteella. Pelinäkymä ei kuvaa mitään fyysistä laitetta, ja se on vain havainnollistava. Voitot tilitetään etäpelipalvelimelta (Remote Game Server) saadun summan mukaan, ei selaimessa tapahtuvien asioiden perusteella.',
		payTableTitle: plate('PAYTABLE'),
	}),
	id: () => ({
		gameRulesCaps: 'ATURAN PERMAINAN',
		gameRulesTitle: 'Aturan permainan',
		howTitle: 'Cara bermain',
		controlsTitle: 'Kontrol',
		controls: {
			buy: [
				'Beli bonus',
				'Tombol berbingkai emas di ujung kiri bilah. Membuka menu fitur: {b1}, {b2}, dan {b3} dapat dibeli langsung seharga kelipatan taruhan yang tertera, sedangkan {a1} dan {a2} dapat dinyalakan atau dimatikan untuk setiap putaran. Biaya ditampilkan sebelum Anda mengonfirmasi, dan taruhan masih bisa diubah di bagian atas menu. Redup selama ronde berjalan dan disembunyikan saat {fg}.',
			],
			menu: [
				'Menu',
				'Tiga garis di kiri konsol. Membuka panel berisi {info}, {paytable}, dan {settings}, serta dua penggeser volume. Selama panel terbuka, garis-garis itu menjadi X: tekan lagi, tekan di tempat lain, atau tekan Esc untuk menutupnya.',
			],
			info: ['Info', 'Membuka aturan permainan ini.'],
			settings: [
				'Pengaturan',
				'Membuka kontrol volume: volume utama, musik, dan efek suara, masing-masing diatur terpisah.',
			],
			paytable: [
				'Tabel pembayaran',
				'Menampilkan setiap simbol dan pembayarannya untuk 3, 4, dan 5 yang sama.',
			],
			sound: [
				'Suara dan musik',
				'Dua penggeser di panel menu: pengeras suara mengatur efek suara, not balok mengatur musik. Geser sampai ujung kiri untuk membisukannya; volume utama ada di {settings}.',
			],
			readout: [
				'Saldo dan kemenangan',
				'{balance}, di samping garis menu, menunjukkan yang Anda miliki. Saat ronde memiliki kemenangan, {win} muncul di sebelahnya dan menghitung naik hingga total ronde.',
			],
			amount: [
				'Jumlah taruhan',
				'Kotak di konsol menunjukkan taruhan saat ini; garis di dasarnya menunjukkan posisinya di antara tingkat taruhan. Tekan kotak itu untuk membuka menu taruhan di sampingnya dan memilih tingkat mana pun secara langsung.',
			],
			stepper: [
				'Kurangi / tambah',
				'Dua panah di kanan kotak itu menurunkan atau menaikkan taruhan satu tingkat per tekanan.',
			],
			spin: [
				'Putar',
				'Tombol bundar besar di dekat ujung kanan konsol. Memulai ronde dengan taruhan saat ini; tombol spasi melakukan hal yang sama. Panahnya berputar selama gulungan bergerak — tekan lagi saat itu untuk menghentikannya lebih awal.',
			],
			auto: [
				'Putar otomatis',
				'Tombol kecil atas di ujung kanan konsol. Membuka panel untuk memilih berapa ronde yang dimainkan otomatis, dari {min} hingga {max} atau tanpa batas (∞); pilih jumlahnya, lalu tekan {start} atau Putar. Selama berjalan, Putar menghitung mundur ronde yang tersisa. Tekan Putar otomatis atau Putar lagi untuk berhenti.',
			],
			turbo: [
				'Turbo',
				'Tombol kecil bawah di ujung kanan konsol. Tekan untuk menyalakan turbo (tombol menjadi gelap dengan petir emas): putaran dan tampilan kemenangan lebih singkat. Tekan lagi untuk mematikannya.',
			],
		},
		skipNote: 'Saat kemenangan besar sedang dihitung, mengetuk di mana saja langsung menampilkan jumlah akhir.',
		modesTitle: 'RTP & kemenangan maks. per mode',
		modesHead: ['Mode', 'Cara masuk', 'RTP', 'Kemenangan maks.'],
		baseGame: 'Permainan dasar',
		everySpin: 'Setiap putaran',
		buyFor: (cost) => `Beli seharga ${cost}× taruhan`,
		maxWinCell: (maxWin) => `${maxWin}× taruhan`,
		modesNote:
			'Kemenangan maksimum adalah kelipatan taruhan dasar, bukan biaya masuk fitur. Saat sebuah ronde mencapai batas, ronde langsung berakhir dan jumlah batas tersebut dibayarkan.',
		wildTitle: 'Wild',
		entryTitle: 'Masuk fitur',
		entry: (v) =>
			`Daripada menunggu ${v.trigger} brankas, setiap fitur dapat dibeli langsung dengan tombol ${v.buyName} seharga biaya di tabel di atas. RTP setiap mode juga tercantum di sana di samping biayanya; di semua mode berkisar dari ${v.rtpLow} hingga ${v.rtpHigh}.`,
		maxTitle: 'Kemenangan maksimum',
		max: (v) =>
			`Pembayaran maksimum dibatasi ${v.maxWin}× taruhan dasar di setiap mode. Setelah batas tercapai, ronde langsung berakhir dan kemenangan maksimum diberikan.`,
		foot: 'Kerusakan membatalkan semua pembayaran dan permainan. Diperlukan koneksi internet yang stabil. Jika koneksi terputus, muat ulang permainan untuk menyelesaikan ronde yang belum selesai. Pengembalian yang diharapkan dihitung dari banyak permainan. Tampilan permainan tidak mewakili perangkat fisik apa pun dan hanya untuk ilustrasi. Kemenangan diselesaikan berdasarkan jumlah yang diterima dari Remote Game Server, bukan dari kejadian di peramban web.',
		payTableTitle: plate('PAYTABLE'),
	}),
	vi: () => ({
		gameRulesCaps: 'LUẬT CHƠI',
		gameRulesTitle: 'Luật chơi',
		howTitle: 'Cách chơi',
		controlsTitle: 'Điều khiển',
		controls: {
			buy: [
				'Mua thưởng',
				'Nút viền vàng ở đầu trái thanh điều khiển. Mở menu tính năng: có thể mua ngay {b1}, {b2} và {b3} với bội số tiền cược đã ghi, hoặc bật tắt {a1} và {a2} cho mỗi lượt quay. Chi phí hiện trước khi bạn xác nhận và vẫn có thể đổi mức cược ở đầu menu. Nút mờ đi khi ván đang chạy và ẩn trong {fg}.',
			],
			menu: [
				'Menu',
				'Ba vạch ở bên trái bảng điều khiển. Mở một bảng gồm {info}, {paytable} và {settings}, cùng hai thanh trượt âm lượng. Khi bảng đang mở, ba vạch thành dấu X: nhấn lại, nhấn vào chỗ khác hoặc nhấn Esc để đóng.',
			],
			info: ['Thông tin', 'Mở luật chơi này.'],
			settings: [
				'Cài đặt',
				'Mở điều khiển âm lượng: âm lượng chung, nhạc và hiệu ứng âm thanh, chỉnh riêng từng mục.',
			],
			paytable: [
				'Bảng trả thưởng',
				'Liệt kê từng biểu tượng và mức trả cho 3, 4 và 5 biểu tượng giống nhau.',
			],
			sound: [
				'Âm thanh và nhạc',
				'Hai thanh trượt trong bảng menu: loa chỉnh hiệu ứng âm thanh, nốt nhạc chỉnh nhạc nền. Kéo hết sang trái để tắt; âm lượng tổng nằm trong {settings}.',
			],
			readout: [
				'Số dư và tiền thắng',
				'{balance}, cạnh ba vạch menu, cho biết số tiền bạn có. Khi một ván có tiền thắng, {win} hiện bên cạnh và đếm lên đến tổng của ván.',
			],
			amount: [
				'Số tiền cược',
				'Ô trên bảng điều khiển hiển thị mức cược hiện tại; vạch ở chân ô cho biết vị trí của nó giữa các mức cược. Nhấn vào ô để mở menu cược bên cạnh và chọn trực tiếp bất kỳ mức nào.',
			],
			stepper: [
				'Giảm / tăng',
				'Hai mũi tên bên phải ô đó giảm hoặc tăng mức cược một bậc mỗi lần nhấn.',
			],
			spin: [
				'Quay',
				'Nút tròn lớn gần đầu phải bảng điều khiển. Bắt đầu một ván với mức cược hiện tại; phím cách cũng vậy. Mũi tên của nút xoay khi các cuộn đang chạy — nhấn lại lúc đó để dừng chúng sớm.',
			],
			auto: [
				'Quay tự động',
				'Nút nhỏ phía trên ở đầu phải bảng điều khiển. Mở bảng chọn số ván chơi tự động, từ {min} đến {max} hoặc không giới hạn (∞); chọn số rồi nhấn {start} hoặc Quay. Khi đang chạy, nút Quay đếm ngược số ván còn lại. Nhấn Quay tự động hoặc Quay lần nữa để dừng.',
			],
			turbo: [
				'Turbo',
				'Nút nhỏ phía dưới ở đầu phải bảng điều khiển. Nhấn để bật turbo (nút chuyển tối với tia chớp vàng): vòng quay và phần trình diễn thắng ngắn hơn. Nhấn lần nữa để tắt.',
			],
		},
		skipNote: 'Khi một khoản thắng lớn đang được đếm, chạm vào bất kỳ đâu sẽ chuyển ngay đến số tiền cuối cùng.',
		modesTitle: 'RTP & thắng tối đa theo chế độ',
		modesHead: ['Chế độ', 'Cách vào', 'RTP', 'Thắng tối đa'],
		baseGame: 'Trò chơi chính',
		everySpin: 'Mọi lượt quay',
		buyFor: (cost) => `Mua với ${cost}× mức cược`,
		maxWinCell: (maxWin) => `${maxWin}× mức cược`,
		modesNote:
			'Thắng tối đa là bội số của mức cược cơ bản, không phải của chi phí vào tính năng. Khi một lượt chạm mức trần, lượt đó kết thúc ngay và số tiền trần được trả.',
		wildTitle: 'Wild',
		entryTitle: 'Vào tính năng',
		entry: (v) =>
			`Thay vì chờ ${v.trigger} két sắt, mỗi tính năng có thể được mua trực tiếp bằng nút ${v.buyName} với chi phí ghi trong bảng phía trên. RTP của từng chế độ cũng có ở đó, cạnh chi phí; trên mọi chế độ, RTP nằm trong khoảng ${v.rtpLow} đến ${v.rtpHigh}.`,
		maxTitle: 'Thắng tối đa',
		max: (v) =>
			`Khoản trả tối đa được giới hạn ở ${v.maxWin}× mức cược cơ bản trong mọi chế độ. Khi chạm mức trần, lượt chơi kết thúc ngay và khoản thắng tối đa được trao.`,
		foot: 'Lỗi trục trặc làm vô hiệu mọi khoản trả và lượt chơi. Cần có kết nối internet ổn định. Nếu mất kết nối, hãy tải lại trò chơi để hoàn tất các lượt chưa xong. Mức hoàn trả kỳ vọng được tính trên rất nhiều lượt chơi. Hình ảnh trò chơi không đại diện cho bất kỳ thiết bị vật lý nào và chỉ mang tính minh họa. Tiền thắng được thanh toán theo số tiền nhận từ máy chủ trò chơi từ xa (Remote Game Server), không theo các sự kiện trong trình duyệt.',
		payTableTitle: plate('PAYTABLE'),
	}),
	ja: () => ({
		gameRulesCaps: 'ゲームルール',
		gameRulesTitle: 'ゲームルール',
		howTitle: '遊び方',
		controlsTitle: '操作',
		controls: {
			buy: [
				'ボーナス購入',
				'バーの左端にある金枠のボタン。フィーチャーメニューを開きます。{b1}、{b2}、{b3}は表示されたベット倍率で直接購入でき、{a1}と{a2}はスピンごとに適用する機能としてオン／オフを切り替えられます。確定前に費用が表示され、メニュー上部でベットも変更できます。ラウンド中は暗くなり、{fg}中は表示されません。',
			],
			menu: [
				'メニュー',
				'コンソール左側の3本線。{info}、{paytable}、{settings}と2つの音量スライダーがあるパネルを開きます。パネルが開いている間は3本線が×になります。もう一度押すか、ほかの場所を押すか、Escキーで閉じます。',
			],
			info: ['情報', 'このゲームルールを開きます。'],
			settings: ['設定', '音量設定を開きます。全体音量、音楽、効果音をそれぞれ個別に調整できます。'],
			paytable: ['配当表', '各シンボルの3・4・5個揃いの配当を一覧表示します。'],
			sound: [
				'サウンドと音楽',
				'メニューパネルの2つのスライダー：スピーカーが効果音、音符が音楽の音量です。左端までドラッグすると消音になります。全体の音量は{settings}にあります。',
			],
			readout: [
				'残高と獲得',
				'メニューの3本線の横の{balance}は所持額を示します。ラウンドに獲得があると、その横に{win}が表示され、ラウンドの合計まで数え上がります。',
			],
			amount: [
				'ベット額',
				'コンソールの枠は現在のベット額を示し、枠の下のラインはベット段階の中での位置を示します。押すと横にベットメニューが開き、どの段階でも直接選べます。',
			],
			stepper: [
				'減らす / 増やす',
				'その枠の右の2つの矢印で、1回押すごとにベット額を1段階上げ下げします。',
			],
			spin: [
				'スピン',
				'コンソール右端近くの大きな丸いボタン。現在のベット額でラウンドを開始します。スペースキーでも同じです。リールが回っている間は矢印が回転し、そのときもう一度押すとリールを早く止めます。',
			],
			auto: [
				'オートスピン',
				'コンソール右端の上の小さなボタン。自動で遊ぶラウンド数を選ぶパネルを開きます：{min}〜{max}、または無制限（∞）。数を選んで{start}かスピンを押します。実行中はスピンボタンが残りラウンド数をカウントダウンします。オートスピンかスピンをもう一度押すと停止します。',
			],
			turbo: [
				'ターボ',
				'コンソール右端の下の小さなボタン。押すとターボがオンになり（ボタンが暗くなり金色の稲妻になります）、スピンと獲得演出が短くなります。もう一度押すとオフになります。',
			],
		},
		skipNote: 'ビッグウィンのカウント中は、どこかをタップすると最終金額までスキップします。',
		modesTitle: 'モード別のRTPと最大配当',
		modesHead: ['モード', '開始方法', 'RTP', '最大配当'],
		baseGame: 'ベースゲーム',
		everySpin: '毎スピン',
		buyFor: (cost) => `ベットの${cost}倍で購入`,
		maxWinCell: (maxWin) => `ベットの${maxWin}倍`,
		modesNote:
			'最大配当はベースベットの倍数であり、フィーチャーの購入費用の倍数ではありません。ラウンドが上限に達すると直ちに終了し、上限額が支払われます。',
		wildTitle: 'ワイルド',
		entryTitle: 'フィーチャーの購入',
		entry: (v) =>
			`金庫${v.trigger}個を待たずに、各フィーチャーは「${v.buyName}」ボタンから上の表に記載の費用で直接購入できます。各モードのRTPも費用と並べて表に記載しており、全モードで${v.rtpLow}～${v.rtpHigh}です。`,
		maxTitle: '最大配当',
		max: (v) =>
			`最大配当はすべてのモードでベースベットの${v.maxWin}倍が上限です。上限に達するとラウンドは直ちに終了し、最大配当が支払われます。`,
		foot: '誤作動が発生した場合、すべての配当とプレイは無効となります。安定したインターネット接続が必要です。接続が切れた場合は、ゲームを再読み込みして未完了のラウンドを完了してください。期待還元率は多数のプレイを通じて算出されます。ゲーム画面は実在の機器を表すものではなく、説明のためのイメージです。配当はウェブブラウザ上の出来事ではなく、リモートゲームサーバー（Remote Game Server）から受信した金額に基づいて確定します。',
		payTableTitle: plate('PAYTABLE'),
	}),
	ko: () => ({
		gameRulesCaps: '게임 규칙',
		gameRulesTitle: '게임 규칙',
		howTitle: '게임 방법',
		controlsTitle: '조작',
		controls: {
			buy: [
				'보너스 구매',
				'바 왼쪽 끝에 있는 금색 테두리 버튼. 기능 메뉴를 엽니다. {b1}, {b2}, {b3}은(는) 표시된 베팅 배수로 바로 구매할 수 있고, {a1}과(와) {a2}은(는) 매 스핀에 적용되도록 켜거나 끌 수 있습니다. 확인 전에 비용이 표시되며, 메뉴 상단에서 베팅액도 바꿀 수 있습니다. 라운드 중에는 어두워지고 {fg} 중에는 숨겨집니다.',
			],
			menu: [
				'메뉴',
				'콘솔 왼쪽의 세 줄. {info}, {paytable}, {settings}와 볼륨 슬라이더 두 개가 있는 패널을 엽니다. 패널이 열려 있는 동안 세 줄은 X로 바뀝니다. 다시 누르거나, 다른 곳을 누르거나, Esc를 눌러 닫습니다.',
			],
			info: ['정보', '이 게임 규칙을 엽니다.'],
			settings: ['설정', '볼륨 조절을 엽니다. 전체 볼륨, 음악, 효과음을 각각 따로 설정합니다.'],
			paytable: ['지급표', '각 심볼의 3, 4, 5개 일치 시 지급액을 보여 줍니다.'],
			sound: [
				'사운드와 음악',
				'메뉴 패널의 슬라이더 두 개: 스피커는 효과음, 음표는 음악 볼륨입니다. 왼쪽 끝까지 끌면 음소거됩니다. 전체 볼륨은 {settings}에 있습니다.',
			],
			readout: [
				'잔액과 당첨금',
				'메뉴 세 줄 옆의 {balance}는 보유 금액을 보여 줍니다. 라운드에 당첨금이 있으면 옆에 {win}이 나타나 라운드 합계까지 올라갑니다.',
			],
			amount: [
				'베팅 금액',
				'콘솔의 상자는 현재 베팅액을, 아래쪽 선은 베팅 단계 중 위치를 보여 줍니다. 누르면 옆에 베팅 메뉴가 열려 원하는 단계를 바로 고를 수 있습니다.',
			],
			stepper: [
				'감소 / 증가',
				'그 상자 오른쪽의 화살표 두 개로 한 번 누를 때마다 베팅액을 한 단계씩 내리거나 올립니다.',
			],
			spin: [
				'스핀',
				'콘솔 오른쪽 끝 근처의 큰 둥근 버튼. 현재 베팅액으로 라운드를 시작합니다. 스페이스 바도 같습니다. 릴이 도는 동안 화살표가 회전하며, 그때 다시 누르면 릴을 일찍 멈춥니다.',
			],
			auto: [
				'자동 스핀',
				'콘솔 오른쪽 끝의 위쪽 작은 버튼. 자동으로 플레이할 라운드 수를 고르는 패널을 엽니다: {min}~{max} 또는 무제한(∞). 수를 고른 뒤 {start} 또는 스핀을 누르세요. 진행 중에는 스핀 버튼이 남은 라운드를 카운트다운합니다. 자동 스핀이나 스핀을 다시 누르면 멈춥니다.',
			],
			turbo: [
				'터보',
				'콘솔 오른쪽 끝의 아래쪽 작은 버튼. 누르면 터보가 켜집니다(버튼이 어두워지고 금색 번개가 표시됨): 스핀과 당첨 연출이 짧아집니다. 다시 누르면 꺼집니다.',
			],
		},
		skipNote: '빅 윈 금액이 올라가는 동안 아무 곳이나 탭하면 최종 금액으로 바로 넘어갑니다.',
		modesTitle: '모드별 RTP 및 최대 당첨',
		modesHead: ['모드', '진입 방법', 'RTP', '최대 당첨'],
		baseGame: '기본 게임',
		everySpin: '매 스핀',
		buyFor: (cost) => `베팅의 ${cost}배로 구매`,
		maxWinCell: (maxWin) => `베팅의 ${maxWin}배`,
		modesNote:
			'최대 당첨은 기능 진입 비용이 아닌 기본 베팅의 배수입니다. 라운드가 상한에 도달하면 즉시 종료되고 상한 금액이 지급됩니다.',
		wildTitle: '와일드',
		entryTitle: '기능 진입',
		entry: (v) =>
			`금고 ${v.trigger}개를 기다리는 대신 ${v.buyName} 버튼으로 위 표에 나온 비용에 각 기능을 바로 구매할 수 있습니다. 각 모드의 RTP도 비용 옆에 표시되며, 모든 모드에서 ${v.rtpLow}~${v.rtpHigh}입니다.`,
		maxTitle: '최대 당첨',
		max: (v) =>
			`최대 지급액은 모든 모드에서 기본 베팅의 ${v.maxWin}배로 제한됩니다. 상한에 도달하면 라운드가 즉시 종료되고 최대 당첨이 지급됩니다.`,
		foot: '오작동 시 모든 지급과 플레이는 무효가 됩니다. 안정적인 인터넷 연결이 필요합니다. 연결이 끊기면 게임을 다시 불러와 완료되지 않은 라운드를 마치세요. 기대 환수율은 매우 많은 플레이를 기준으로 계산됩니다. 게임 화면은 실제 기기를 나타내지 않으며 설명을 위한 것입니다. 당첨금은 웹 브라우저 내 이벤트가 아니라 원격 게임 서버(Remote Game Server)에서 받은 금액에 따라 정산됩니다.',
		payTableTitle: plate('PAYTABLE'),
	}),
	zh: () => ({
		gameRulesCaps: '遊戲規則',
		gameRulesTitle: '遊戲規則',
		howTitle: '玩法',
		controlsTitle: '操作說明',
		controls: {
			buy: [
				'購買獎勵',
				'下注列最左端的金框按鈕。開啟特色功能選單：{b1}、{b2}、{b3} 可按標示的押注倍數直接購買，{a1} 與 {a2} 則可開啟或關閉，開啟後每一轉都生效。確認前會先顯示費用，選單上方也還能調整押注。一手進行中會變淡，{fg} 期間隱藏。',
			],
			menu: [
				'選單',
				'主控台左側的三條橫線。開啟一個面板，內有{info}、{paytable}、{settings}與兩個音量滑桿。面板開著時三條線會變成 X：再按一次、按其他地方或按 Esc 即可關閉。',
			],
			info: ['資訊', '開啟本遊戲規則。'],
			settings: ['設定', '開啟音量控制：主音量、音樂與音效可分別調整。'],
			paytable: ['賠率表', '列出每個符號 3、4、5 個連線的賠付。'],
			sound: [
				'聲音與音樂',
				'選單面板中的兩個滑桿：喇叭調整音效，音符調整音樂。拖到最左邊即為靜音；總音量在{settings}中。',
			],
			readout: [
				'餘額與贏分',
				'選單橫線旁的{balance}顯示您目前的金額。一手有贏分時，旁邊會出現{win}，並跳數到該手的總贏分。',
			],
			amount: [
				'押注金額',
				'主控台上的方框顯示目前押注；方框底部的線條顯示它在各押注級距中的位置。點一下會在旁邊開啟押注選單，可直接選擇任一級距。',
			],
			stepper: [
				'減少／增加',
				'方框右邊的兩個箭頭，每按一次將押注調低或調高一級。',
			],
			spin: [
				'旋轉',
				'主控台右端附近的大圓鈕。以目前押注開始一手；空白鍵也有相同作用。輪轉動時它的箭頭會跟著轉，此時再按一次可提早讓輪停下。',
			],
			auto: [
				'自動旋轉',
				'主控台右端上方的小圓鈕。開啟面板選擇自動進行的手數：{min} 到 {max} 手，或不限（∞）；選好後按{start}或旋轉鈕。進行中旋轉鈕會倒數剩餘手數。再按一次自動旋轉或旋轉鈕即可停止。',
			],
			turbo: [
				'加速',
				'主控台右端下方的小圓鈕。按一下開啟加速（按鈕變深色並顯示金色閃電）：旋轉與贏分演出變短。再按一次關閉。',
			],
		},
		skipNote: '大獎贏分跳數時，點畫面任一處即可直接顯示最終金額。',
		modesTitle: '各模式 RTP 與最高贏分',
		modesHead: ['模式', '進入方式', 'RTP', '最高贏分'],
		baseGame: '一般遊戲',
		everySpin: '每一手',
		buyFor: (cost) => `以 ${cost} 倍押注購買`,
		maxWinCell: (maxWin) => `押注的 ${maxWin} 倍`,
		modesNote: '最高贏分是基本押注的倍數，而不是特色功能購買費用的倍數。一手達到上限時會立即結束，並支付上限金額。',
		wildTitle: '百搭',
		entryTitle: '購買特色功能',
		entry: (v) =>
			`不必等待 ${v.trigger} 個金庫，每個特色功能都可用「${v.buyName}」按鈕，以上表所列費用直接購買。各模式的 RTP 也列在表中費用旁；所有模式介於 ${v.rtpLow} 至 ${v.rtpHigh}。`,
		maxTitle: '最高贏分',
		max: (v) => `各模式的最高派彩上限皆為基本押注的 ${v.maxWin} 倍。達到上限時該手立即結束，並支付最高贏分。`,
		foot: '如遇故障，所有派彩與遊戲一律無效。需要穩定的網路連線。如連線中斷，請重新載入遊戲以完成未結束的回合。預期回報是以大量遊戲次數計算。遊戲畫面不代表任何實體設備，僅供示意。贏分以遠端遊戲伺服器（Remote Game Server）傳回的金額結算，而非依網頁瀏覽器中的事件。',
		payTableTitle: plate('PAYTABLE'),
	}),
	ar: () => ({
		dir: 'rtl',
		gameRulesCaps: 'قواعد اللعبة',
		gameRulesTitle: 'قواعد اللعبة',
		howTitle: 'طريقة اللعب',
		controlsTitle: 'عناصر التحكم',
		controls: {
			buy: [
				'شراء المكافأة',
				'الزر ذو الإطار الذهبي في الطرف الأيسر من الشريط. يفتح قائمة الميزات: يمكن شراء {b1} و{b2} و{b3} مباشرة بالمضاعف المذكور لرهانك، وتشغيل {a1} و{a2} أو إيقافهما لكل دورة. تظهر التكلفة قبل التأكيد، ويمكن تغيير الرهان من أعلى القائمة. يبهت الزر أثناء الجولة ويختفي أثناء {fg}.',
			],
			menu: [
				'القائمة',
				'الخطوط الثلاثة في يسار لوحة التحكم. تفتح لوحة فيها {info} و{paytable} و{settings} ومنزلقان للصوت. أثناء فتح اللوحة تتحول الخطوط إلى X: اضغط عليها مجددًا أو اضغط في أي مكان آخر أو اضغط Esc لإغلاقها.',
			],
			info: ['معلومات', 'تفتح قواعد اللعبة هذه.'],
			settings: ['الإعدادات', 'تفتح التحكم في مستوى الصوت: الصوت العام والموسيقى والمؤثرات الصوتية، كلٌّ على حدة.'],
			paytable: ['جدول الأرباح', 'يعرض كل رمز وما يدفعه عند تطابق 3 و4 و5 رموز.'],
			sound: [
				'الصوت والموسيقى',
				'المنزلقان في لوحة القائمة: مكبّر الصوت يضبط المؤثرات الصوتية والنوتة تضبط الموسيقى. اسحب المنزلق إلى أقصى اليسار لكتمه؛ مستوى الصوت العام في {settings}.',
			],
			readout: [
				'الرصيد والربح',
				'يعرض {balance} بجوار خطوط القائمة ما لديك. عندما يكون للجولة ربح، يظهر {win} بجانبه ويعدّ تصاعديًا حتى مجموع الجولة.',
			],
			amount: [
				'قيمة الرهان',
				'يعرض المربع على لوحة التحكم الرهان الحالي، ويُظهر الخط أسفله موضعه بين مستويات الرهان. اضغط عليه لتفتح قائمة الرهان بجانبه وتختار أي مستوى مباشرة.',
			],
			stepper: [
				'تقليل / زيادة',
				'يُنقص السهمان على يمين ذلك المربع الرهان أو يزيدانه مستوى واحدًا في كل ضغطة.',
			],
			spin: [
				'الدوران',
				'الزر الدائري الكبير قرب الطرف الأيمن للوحة التحكم. يبدأ جولة بالرهان الحالي، ومفتاح المسافة يفعل الشيء نفسه. تدور أسهمه أثناء حركة البكرات، فاضغط عليه حينها لإيقافها مبكرًا.',
			],
			auto: [
				'الدوران التلقائي',
				'الزر الصغير العلوي في الطرف الأيمن للوحة التحكم. يفتح لوحة لاختيار عدد الجولات التي تُلعب تلقائيًا: من {min} إلى {max} أو بلا حد (∞)؛ اختر عددًا ثم اضغط {start} أو زر الدوران. أثناء التشغيل يعدّ زر الدوران الجولات المتبقية تنازليًا. اضغط الدوران التلقائي أو زر الدوران مجددًا للإيقاف.',
			],
			turbo: [
				'تيربو',
				'الزر الصغير السفلي في الطرف الأيمن للوحة التحكم. اضغطه لتشغيل التيربو (يصبح الزر داكنًا وعليه برق ذهبي): دورات وعروض أرباح أقصر. اضغطه مجددًا لإيقافه.',
			],
		},
		skipNote: 'أثناء احتساب ربح كبير، يؤدي الضغط في أي مكان إلى الانتقال مباشرة إلى المبلغ النهائي.',
		modesTitle: 'نسبة العائد (RTP) وأقصى ربح حسب الوضع',
		modesHead: ['الوضع', 'طريقة الدخول', 'RTP', 'أقصى ربح'],
		baseGame: 'اللعبة الأساسية',
		everySpin: 'كل دورة',
		buyFor: (cost) => `شراء مقابل ${cost}× الرهان`,
		maxWinCell: (maxWin) => `${maxWin}× الرهان`,
		modesNote:
			'أقصى ربح هو مضاعف للرهان الأساسي، وليس لتكلفة الدخول إلى الميزة. عندما تصل الجولة إلى الحد الأقصى تنتهي فورًا ويُدفع المبلغ المحدد.',
		wildTitle: 'Wild',
		entryTitle: 'الدخول إلى الميزات',
		entry: (v) =>
			`بدلًا من انتظار ${v.trigger} خزائن، يمكن شراء كل ميزة مباشرة بزر «${v.buyName}» مقابل التكلفة الموضحة في الجدول أعلاه. تظهر هناك أيضًا نسبة العائد لكل وضع بجانب تكلفته؛ وتتراوح في جميع الأوضاع بين ${v.rtpLow} و${v.rtpHigh}.`,
		maxTitle: 'أقصى ربح',
		max: (v) =>
			`الحد الأقصى للدفع هو ${v.maxWin} ضعف الرهان الأساسي في كل الأوضاع. عند بلوغ الحد تنتهي الجولة فورًا ويُمنح أقصى ربح.`,
		foot: 'أي عطل يُلغي جميع المدفوعات وجولات اللعب. يلزم اتصال مستقر بالإنترنت. في حال انقطاع الاتصال، أعد تحميل اللعبة لإكمال أي جولات غير مكتملة. يُحسب العائد المتوقع على عدد كبير جدًا من الجولات. لا تمثل شاشة اللعبة أي جهاز فعلي وهي لأغراض التوضيح فقط. تُسوّى الأرباح وفق المبلغ المستلم من خادم اللعب البعيد (Remote Game Server) وليس وفق ما يحدث داخل متصفح الويب.',
		payTableTitle: plate('PAYTABLE'),
	}),
	hi: () => ({
		gameRulesCaps: 'खेल के नियम',
		gameRulesTitle: 'खेल के नियम',
		howTitle: 'कैसे खेलें',
		controlsTitle: 'नियंत्रण',
		controls: {
			buy: [
				'बोनस खरीदें',
				'बार के बाएँ सिरे पर सुनहरे फ़्रेम वाला बटन। फ़ीचर मेनू खोलता है: {b1}, {b2} और {b3} को बताए गए दांव के गुणक पर सीधे खरीदा जा सकता है, और {a1} व {a2} को हर स्पिन के लिए चालू या बंद किया जा सकता है। पुष्टि से पहले लागत दिखती है, और मेनू के ऊपर दांव बदला जा सकता है। राउंड के दौरान मंद रहता है और {fg} में छिप जाता है।',
			],
			menu: [
				'मेनू',
				'कंसोल के बाईं ओर की तीन लकीरें। {info}, {paytable} और {settings} तथा दो वॉल्यूम स्लाइडर वाला पैनल खोलती हैं। पैनल खुला रहने पर लकीरें X बन जाती हैं: बंद करने के लिए उसे फिर दबाएँ, कहीं और दबाएँ या Esc दबाएँ।',
			],
			info: ['जानकारी', 'ये खेल नियम खोलता है।'],
			settings: ['सेटिंग्स', 'वॉल्यूम नियंत्रण खोलता है: मुख्य वॉल्यूम, संगीत और ध्वनि प्रभाव, हर एक अलग से।'],
			paytable: ['पेटेबल', 'हर सिंबल और 3, 4 और 5 एक जैसे मिलने पर उसका भुगतान दिखाता है।'],
			sound: [
				'ध्वनि और संगीत',
				'मेनू पैनल के दो स्लाइडर: स्पीकर ध्वनि प्रभाव और सुर संगीत की आवाज़ तय करता है। आवाज़ बंद करने के लिए स्लाइडर को पूरा बाईं ओर खींचें; कुल वॉल्यूम {settings} में है।',
			],
			readout: [
				'बैलेंस और जीत',
				'मेनू लकीरों के पास {balance} दिखाता है कि आपके पास कितना है। जब किसी राउंड में जीत हो, तो उसके पास {win} दिखता है और राउंड के कुल तक गिनता है।',
			],
			amount: [
				'दांव राशि',
				'कंसोल पर बना बॉक्स मौजूदा दांव दिखाता है; उसके नीचे की रेखा बताती है कि वह दांव स्तरों में कहाँ है। उसे दबाकर पास में दांव मेनू खोलें और कोई भी स्तर सीधे चुनें।',
			],
			stepper: [
				'घटाएँ / बढ़ाएँ',
				'उस बॉक्स के दाईं ओर के दो तीर हर बार दबाने पर दांव एक स्तर घटाते या बढ़ाते हैं।',
			],
			spin: [
				'स्पिन',
				'कंसोल के दाएँ सिरे के पास बड़ा गोल बटन। मौजूदा दांव पर राउंड शुरू करता है; स्पेस बार भी यही करता है। रील घूमते समय इसके तीर घूमते हैं — तब इसे फिर दबाकर रील जल्दी रोकें।',
			],
			auto: [
				'ऑटो स्पिन',
				'कंसोल के दाएँ सिरे पर ऊपर वाला छोटा बटन। अपने आप खेले जाने वाले राउंड चुनने का पैनल खोलता है: {min} से {max} तक या असीमित (∞); संख्या चुनकर {start} या स्पिन दबाएँ। चलते समय स्पिन बटन बचे राउंड उलटी गिनती में दिखाता है। रोकने के लिए ऑटो स्पिन या स्पिन फिर दबाएँ।',
			],
			turbo: [
				'टर्बो',
				'कंसोल के दाएँ सिरे पर नीचे वाला छोटा बटन। दबाने पर टर्बो चालू होता है (बटन गहरा हो जाता है और उस पर सुनहरी बिजली दिखती है): स्पिन और जीत की प्रस्तुति छोटी होती है। फिर दबाने पर बंद होता है।',
			],
		},
		skipNote: 'जब बड़ी जीत गिनी जा रही हो, कहीं भी टैप करने से सीधे अंतिम राशि दिखती है।',
		modesTitle: 'मोड के अनुसार RTP और अधिकतम जीत',
		modesHead: ['मोड', 'प्रवेश का तरीका', 'RTP', 'अधिकतम जीत'],
		baseGame: 'बेस गेम',
		everySpin: 'हर स्पिन',
		buyFor: (cost) => `${cost}× दांव पर खरीदें`,
		maxWinCell: (maxWin) => `${maxWin}× दांव`,
		modesNote:
			'अधिकतम जीत बेस दांव का गुणक है, किसी फ़ीचर की प्रवेश लागत का नहीं। जब कोई राउंड सीमा तक पहुँचता है तो वह तुरंत समाप्त हो जाता है और सीमित राशि का भुगतान होता है।',
		wildTitle: 'वाइल्ड',
		entryTitle: 'फ़ीचर में प्रवेश',
		entry: (v) =>
			`${v.trigger} तिजोरियों का इंतज़ार करने के बजाय, हर फ़ीचर को ${v.buyName} बटन से ऊपर की तालिका में दी गई लागत पर सीधे खरीदा जा सकता है। हर मोड का RTP भी वहीं उसकी लागत के साथ दिया गया है; सभी मोड में यह ${v.rtpLow} से ${v.rtpHigh} तक है।`,
		maxTitle: 'अधिकतम जीत',
		max: (v) =>
			`अधिकतम भुगतान हर मोड में बेस दांव के ${v.maxWin}× तक सीमित है। सीमा पहुँचते ही राउंड तुरंत समाप्त हो जाता है और अधिकतम जीत दी जाती है।`,
		foot: 'खराबी होने पर सभी भुगतान और खेल रद्द हो जाते हैं। स्थिर इंटरनेट कनेक्शन आवश्यक है। कनेक्शन टूटने पर अधूरे राउंड पूरे करने के लिए खेल को फिर से लोड करें। अपेक्षित रिटर्न बहुत सारे खेलों के आधार पर गणना किया जाता है। खेल का प्रदर्शन किसी भौतिक उपकरण का प्रतिनिधित्व नहीं करता और केवल उदाहरण के लिए है। जीत का निपटान वेब ब्राउज़र की घटनाओं से नहीं, बल्कि रिमोट गेम सर्वर (Remote Game Server) से प्राप्त राशि के अनुसार होता है।',
		payTableTitle: plate('PAYTABLE'),
	}),
};

export const commonText = (lang: RulesLang, T: Terms, social: boolean): CommonText =>
	lang === 'en' || social ? english(T, social) : TEXT[lang]();
