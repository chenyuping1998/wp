import { stateI18nDerived, stateUrlDerived } from 'state-shared';

import type { getSocialTerms } from './socialTerms';

/**
 * The parts of the game rules and pay table that read the same in all three
 * games (how to play, controls, the mode table, the free-spin length note,
 * feature entry, max win, the disclaimer), in every locale the UI ships (2026-10-13, P2-C — the
 * rules were English-only while the bet bar and the intro card followed ?lang=).
 *
 * Started as the file the earlier games share; this copy has its own controls guide (its bar
 * v3 with the BUY BONUS plate and the boosts, 12-17), so it is no longer the same file. Each game's own sections
 * live in its game/rulesText.ts.
 *
 * English is built from socialTerms, so social play keeps its vetted wording
 * word for word; social play is English-only (stateUrlDerived.lang() already
 * returns 'en' there). Feature and boost names (RISING RESERVE, WARM ROOM …) stay in
 * English in every language, as on the intro cards.
 */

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
	lines: number;
	rtpRange: string;
	rtpLow: string;
	rtpHigh: string;
	/** formatted number, no × */
	maxWin: string;
	/** the Buy Bonus button's name as the controls list prints it */
	buyName: string;
};

/**
 * The bet bar's controls in the order they sit on it (bar v3, ui/MummyBar.svelte + mummyBarGeometry.ts):
 *
 *   landscape  console: BUY BONUS plate · menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
 *   portrait   menu · WIN · BUY BONUS / Auto Spin · − · Spin · + · Turbo / BALANCE · BET
 *
 * (the menu panel's rows follow the menu button; the replay-again button, in Spin's place in a replay, comes last). Each text says what the control looks like (shape and
 * mark, not colour), where it sits in landscape and, in brackets, on tall screens. Texts may carry {buy}
 * {balance} {win} {bet} {start} {info} {paytable} {settings} {min} {max}, filled by ui/ModalGameRules.svelte
 * with the bar's own labels and round range. Feature and boost names (RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE,
 * GRAND WHITE GLOVE; WARM ROOM, PACKED ROOM) stay in English in every language. The non-English
 * sentences are not yet reviewed by a native speaker.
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
	| 'turbo'
	| 'replay';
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
	'replay',
];

export type CommonText = {
	dir?: 'rtl';
	gameRulesCaps: string;
	gameRulesTitle: string;
	factGrid: string;
	factLines: string;
	factMaxWin: string;
	howTitle: string;
	how: (v: RulesVars) => string;
	controlsTitle: string;
	controls: Record<ControlKey, readonly [name: string, text: string]>;
	skipNote: string;
	modesTitle: string;
	modesHead: readonly [string, string, string, string];
	baseGame: string;
	everySpin: string;
	buyFor: (cost: number | string) => string;
	/** a switch's price in the mode table: paid on every spin (WARM ROOM, PACKED ROOM) */
	perSpin: (cost: number | string) => string;
	maxWinCell: (maxWin: string) => string;
	modesNote: string;
	wildTitle: string;
	scatterTitle: string;
	noLimit: string;
	entryTitle: string;
	entry: (v: RulesVars) => string;
	maxTitle: string;
	max: (v: RulesVars) => string;
	foot: string;
	payTableTitle: string;
	ptNote: (lines: number) => string;
	ptLinesTitle: (n: number) => string;
	ptLinesNote: (n: number) => string;
};

const english = (T: Terms, social: boolean): CommonText => ({
	gameRulesCaps: 'GAME RULES',
	gameRulesTitle: 'Game Rules',
	factGrid: 'grid',
	factLines: T.paylines,
	factMaxWin: 'max win',
	howTitle: 'How to play',
	how: (v) =>
		`${v.game} is a ${v.reels}×${v.rows} video slot with ${v.lines} fixed ${T.paylines}. ${T.combinationDirection}. Only the highest win is ${T.paid} per line, and all line wins are added together. The theoretical return to player (RTP) is ${v.rtpRange}, depending on the mode played — every mode's figure is listed in the table below.`,
	controlsTitle: 'Controls',
	controls: {
		buy: [
			T.buyBonusName,
			`The plate with {buy} written on it, at the left end of the console (on tall screens, at the top right, beside {win}). Opens the feature menu, where any of the four features — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE or GRAND WHITE GLOVE — can be ${T.bought} outright for the stated multiple of your ${T.bet}, and where either of two boosts, WARM ROOM or PACKED ROOM, can be turned on for every spin until you turn it off. The ${T.cost} is shown before you confirm, and the ${T.bet} can still be changed in that menu. The plate is dimmed while a round is playing and hidden during free spins. While a boost is on, the plate shows a small ON tile under its words; pressing it still opens the feature menu, where the boost is turned off or swapped for the other one.`,
		],
		menu: [
			'Menu',
			`The round button with three bars, right of the ${T.buyBonusName} plate, or at the left end of the console when that plate is hidden (on tall screens, at the top left). Opens a panel with {info}, {paytable} and {settings}, and two volume sliders. While the panel is open the button shows an X: press it again, press anywhere else or press Esc to close it.`,
		],
		info: ['Info', 'Opens these game rules.'],
		settings: [
			'Settings',
			'Opens the volume controls: master volume, music and sound effects, each set separately. The ON / OFF button beside each slider switches that sound off and on again.',
		],
		paytable: [
			T.payTableCaps,
			`Lists every symbol and what it ${T.pays} for 3, 4 and 5 of a kind, plus the ${T.paylines}.`,
		],
		sound: [
			'Sound and music',
			'The two sliders in the menu panel: the speaker sets the sound effects, the note the music. Drag a slider all the way to the left to silence it; {settings} also has the master volume.',
		],
		readout: [
			'Balance and win',
			'Two labelled plates right of the menu button: first {balance}, then {win} (on tall screens, {win} sits in the middle of the top row and {balance} at the bottom left). {balance} shows what you have. The {win} plate is always shown: when a round wins, the amount counts up as the wins are shown and the plate lights up; it goes back to zero when the next round starts.',
		],
		amount: [
			social ? 'Amount' : 'Bet amount',
			`The plate labelled {bet} between the − and + buttons (on tall screens, at the bottom right) shows the current ${T.bet}; while a boost is on, it shows the ${T.cost} of each spin instead: your ${T.bet} times that boost's multiple. During a feature ${T.bought} from the feature menu, it shows the ${social ? 'total amount' : 'cost'} of that feature. Press it to open the ${T.betMenu} beside it and choose any level directly.`,
		],
		stepper: [
			'Decrease / increase',
			`The round − and + buttons either side of that plate (on tall screens, either side of Spin) step the ${T.bet} down or up one level per press, through the available ${T.betLevels}. They are hidden during free spins.`,
		],
		spin: [
			'Spin',
			`The large round button right of the + button (on tall screens, in the middle of the button row). Starts a round for the current ${T.bet}; the space bar does the same, and holding it down plays round after round. The button's arrows turn while the reels are moving — with Turbo off, press it again then to bring the reels to rest early.`,
		],
		auto: [
			'Auto Spin',
			'The round button with the circular arrow and a play mark, right of Spin (on tall screens, the first button of the row, left of −). Opens a panel to choose how many rounds to play automatically, from {min} up to {max} or unlimited; pick a number, then press {start} or Spin. While it runs, its face lights up and Spin counts down the rounds left. Press Auto Spin or Spin again to stop.',
		],
		turbo: [
			'Turbo',
			'The round button with the lightning bolt at the right end of the console (on tall screens, right of the + button). Press it once for turbo (its face lights up), a second time for super turbo (it shows two bolts): shorter spins and win presentations. A third press turns it off.',
		],
		replay: [
			'Play again',
			'Available only at the end of a replay: plays the same round once more.',
		],
	},
	skipNote: 'While a big win is being counted up, tapping anywhere skips to the final amount.',
	modesTitle: 'RTP & Max Win by mode',
	modesHead: ['Mode', 'How to enter', 'RTP', 'Max win'],
	baseGame: 'Base game',
	everySpin: 'Every spin',
	buyFor: (cost) => `${T.entryVerb} for ${cost}× ${T.bet}`,
	perSpin: (cost) => `Every spin, ${cost}× ${T.bet}`,
	maxWinCell: (maxWin) => `${maxWin}× ${T.bet}`,
	modesNote: `Max win is a multiple of the ${T.baseBet}, not of a feature's entry ${T.cost}. A win above the cap is ${T.paid} as the capped amount.`,
	wildTitle: 'Wild',
	scatterTitle: 'Scatter & Free Spins',
	noLimit:
		'There is no limit to the number of free spins that can be won. The feature ends when its free spins run out or when the maximum win is reached.',
	entryTitle: 'Feature Entry',
	entry: (v) =>
		`Instead of waiting for Scatters, each feature can be ${T.bought} directly with the ${T.buyBonusName} button, for the ${T.cost} shown in the table above. Each mode's RTP is shown there alongside its ${T.cost}; across all modes it ranges from ${v.rtpLow} to ${v.rtpHigh}.`,
	maxTitle: 'Max Win',
	max: (v) =>
		`The maximum ${T.payout} is capped at ${v.maxWin}× the ${T.baseBet} in every mode. Once the cap is reached the round ends immediately and the maximum win is awarded.`,
	foot: `${T.disclaimerOpening} A consistent internet connection is required. In the event of a disconnection, reload the game to finish any uncompleted rounds. The expected return is calculated over many plays. The game display is not representative of any physical device and is for illustrative purposes only. Winnings are settled according to the amount received from the Remote Game Server and not from events within the web browser.`,
	payTableTitle: T.payTableUpper,
	ptNote: (lines) =>
		`${T.paysStart} shown as a multiple of ${T.baseBet}. Line wins ${T.winsDirection} on ${lines} fixed ${T.paylines}.`,
	ptLinesTitle: (n) => `${n} ${T.paylinesUpper}`,
	ptLinesNote: (n) => `All ${n} lines are always active. Wins ${T.winsDirection} from reel 1.`,
});

/** Labels the bet bar draws in the player's language: the rules name the same plates. */
const plate = (key: string) => stateI18nDerived.translate(key);

const TEXT: Record<Exclude<RulesLang, 'en'>, () => CommonText> = {
	de: () => ({
		gameRulesCaps: 'SPIELREGELN',
		gameRulesTitle: 'Spielregeln',
		factGrid: 'Raster',
		factLines: 'Gewinnlinien',
		factMaxWin: 'Maximalgewinn',
		howTitle: 'So wird gespielt',
		how: (v) =>
			`${v.game} ist ein ${v.reels}×${v.rows}-Video-Slot mit ${v.lines} festen Gewinnlinien. Gewinnkombinationen zahlen von links nach rechts auf benachbarten Walzen, beginnend mit der Walze ganz links. Pro Linie wird nur der höchste Gewinn ausgezahlt, und alle Liniengewinne werden addiert. Die theoretische Auszahlungsquote (RTP) beträgt je nach gespieltem Modus ${v.rtpRange} – die Werte aller Modi stehen in der Tabelle unten.`,
		controlsTitle: 'Bedienung',
		controls: {
			buy: [
				'Bonus kaufen',
				'Die Platte mit der Aufschrift {buy} am linken Ende der Konsole (im Hochformat oben rechts, neben {win}). Öffnet das Feature-Menü: Dort kann jedes der vier Features – RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE oder GRAND WHITE GLOVE – direkt zum angegebenen Vielfachen Ihres Einsatzes gekauft werden, und einer der zwei Boosts, WARM ROOM oder PACKED ROOM, lässt sich einschalten; er gilt dann für jeden Spin, bis Sie ihn ausschalten. Der Preis wird vor der Bestätigung angezeigt, und der Einsatz lässt sich in diesem Menü noch ändern. Während einer Runde ist die Platte abgeblendet, in Freispielen ausgeblendet. Solange ein Boost eingeschaltet ist, zeigt die Platte unter ihrer Aufschrift ein kleines ON-Feld; ein Druck darauf öffnet weiterhin das Feature-Menü, wo der Boost ausgeschaltet oder gegen den anderen getauscht wird.',
			],
			menu: [
				'Menü',
				'Die runde Taste mit drei Balken rechts neben der Platte „Bonus kaufen“ oder, wenn diese ausgeblendet ist, am linken Ende der Konsole (im Hochformat oben links). Öffnet ein Feld mit {info}, {paytable} und {settings} sowie zwei Lautstärkereglern. Solange es offen ist, zeigt die Taste ein X: erneut drücken, irgendwo anders drücken oder Esc schließt es.',
			],
			info: ['Info', 'Öffnet diese Spielregeln.'],
			settings: [
				'Einstellungen',
				'Öffnet die Lautstärkeregler: Gesamtlautstärke, Musik und Soundeffekte, jeweils separat einstellbar. Die Taste AN / AUS neben jedem Regler schaltet den jeweiligen Ton aus und wieder ein.',
			],
			paytable: [
				'Gewinntabelle',
				'Listet jedes Symbol und seinen Gewinn für 3, 4 und 5 gleiche Symbole sowie die Gewinnlinien.',
			],
			sound: [
				'Ton und Musik',
				'Die zwei Regler im Menüfeld: der Lautsprecher regelt die Soundeffekte, die Note die Musik. Ganz nach links geschoben ist der Ton aus; die Gesamtlautstärke steht unter {settings}.',
			],
			readout: [
				'Guthaben und Gewinn',
				'Die zwei beschrifteten Anzeigefelder rechts neben der Menütaste: erst {balance}, dann {win} (im Hochformat steht {win} oben in der Mitte, {balance} unten links). {balance} zeigt Ihr Guthaben. Das Feld {win} ist immer zu sehen: Gewinnt eine Runde, zählt der Betrag hoch, während die Gewinne gezeigt werden, und das Feld leuchtet auf; mit Beginn der nächsten Runde steht es wieder auf null.',
			],
			amount: [
				'Einsatzbetrag',
				'Das Feld mit der Aufschrift {bet} zwischen den Tasten − und + (im Hochformat unten rechts) zeigt den aktuellen Einsatz; solange ein Boost eingeschaltet ist, zeigt es stattdessen den Preis pro Spin, also den Einsatz mal dem Vielfachen des Boosts. Während eines gekauften Features zeigt es den Preis dieses Features. Drücken Sie darauf, um das Einsatzmenü daneben zu öffnen und direkt eine Stufe zu wählen.',
			],
			stepper: [
				'Verringern / Erhöhen',
				'Die runden Tasten − und + links und rechts dieses Felds (im Hochformat links und rechts von Drehen) senken oder erhöhen den Einsatz um eine Stufe pro Druck. In Freispielen sind sie ausgeblendet.',
			],
			spin: [
				'Drehen',
				'Die große runde Taste rechts neben der Taste + (im Hochformat in der Mitte der Tastenreihe). Startet eine Runde mit dem aktuellen Einsatz; die Leertaste bewirkt dasselbe, und solange Sie sie gedrückt halten, folgt Runde auf Runde. Während sich die Walzen drehen, drehen sich die Pfeile der Taste mit – bei ausgeschaltetem Turbo hält ein erneuter Druck die Walzen dann vorzeitig an.',
			],
			auto: [
				'Autospin',
				'Die runde Taste mit Kreispfeil und Abspielzeichen rechts neben Drehen (im Hochformat die erste Taste der Reihe, links von −). Öffnet ein Feld, in dem Sie wählen, wie viele Runden automatisch gespielt werden: von {min} bis {max} oder unbegrenzt; Anzahl wählen, dann {start} oder Drehen drücken. Während des Laufs leuchtet ihre Fläche auf und Drehen zählt die restlichen Runden herunter. Autospin oder Drehen erneut drücken beendet ihn.',
			],
			turbo: [
				'Turbo',
				'Die runde Taste mit dem Blitz am rechten Ende der Konsole (im Hochformat rechts neben +). Einmal drücken schaltet Turbo ein (ihre Fläche leuchtet auf), ein zweites Mal Super-Turbo (sie zeigt zwei Blitze): kürzere Drehungen und Gewinnanimationen. Ein dritter Druck schaltet ihn aus.',
			],
			replay: [
				'Noch einmal abspielen',
				'Nur am Ende einer Wiedergabe verfügbar: spielt dieselbe Runde noch einmal ab.',
			],
		},
		skipNote:
			'Während ein großer Gewinn hochgezählt wird, springt ein Tippen an eine beliebige Stelle direkt zum Endbetrag.',
		modesTitle: 'RTP und Maximalgewinn je Modus',
		modesHead: ['Modus', 'Zugang', 'RTP', 'Maximalgewinn'],
		baseGame: 'Basisspiel',
		everySpin: 'Jeder Spin',
		buyFor: (cost) => `Kauf für ${cost}× Einsatz`,
		perSpin: (cost) => `Jeder Spin, ${cost}× Einsatz`,
		maxWinCell: (maxWin) => `${maxWin}× Einsatz`,
		modesNote:
			'Der Maximalgewinn ist ein Vielfaches des Grundeinsatzes, nicht des Einstiegspreises eines Features. Ein Gewinn über der Obergrenze wird in Höhe der Obergrenze ausgezahlt.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter und Freispiele',
		noLimit:
			'Die Anzahl der gewinnbaren Freispiele ist unbegrenzt. Das Feature endet, wenn seine Freispiele aufgebraucht sind oder der Maximalgewinn erreicht ist.',
		entryTitle: 'Feature-Einstieg',
		entry: (v) =>
			`Statt auf Scatter zu warten, kann jedes Feature direkt über die Schaltfläche „${v.buyName}“ gekauft werden – zum Preis aus der Tabelle oben. Dort steht neben dem Preis auch der RTP jedes Modus; über alle Modi liegt er zwischen ${v.rtpLow} und ${v.rtpHigh}.`,
		maxTitle: 'Maximalgewinn',
		max: (v) =>
			`Die maximale Auszahlung ist in jedem Modus auf das ${v.maxWin}-Fache des Grundeinsatzes begrenzt. Sobald die Obergrenze erreicht ist, endet die Runde sofort und der Maximalgewinn wird ausgezahlt.`,
		foot: 'Bei Fehlfunktionen werden alle Auszahlungen und Spiele ungültig. Eine stabile Internetverbindung ist erforderlich. Laden Sie das Spiel nach einem Verbindungsabbruch neu, um nicht abgeschlossene Runden zu beenden. Die erwartete Auszahlung wird über sehr viele Spiele berechnet. Die Spieldarstellung entspricht keinem physischen Gerät und dient nur der Veranschaulichung. Gewinne werden nach dem Betrag abgerechnet, den der Remote Game Server übermittelt, nicht nach Ereignissen im Webbrowser.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Gewinne als Vielfaches des Grundeinsatzes. Liniengewinne zahlen von links nach rechts auf ${lines} festen Gewinnlinien.`,
		ptLinesTitle: (n) => `${n} GEWINNLINIEN`,
		ptLinesNote: (n) => `Alle ${n} Linien sind immer aktiv. Gewinne zahlen von links nach rechts ab Walze 1.`,
	}),
	es: () => ({
		gameRulesCaps: 'REGLAS DEL JUEGO',
		gameRulesTitle: 'Reglas del juego',
		factGrid: 'cuadrícula',
		factLines: 'líneas de pago',
		factMaxWin: 'ganancia máx.',
		howTitle: 'Cómo jugar',
		how: (v) =>
			`${v.game} es una tragamonedas de vídeo de ${v.reels}×${v.rows} con ${v.lines} líneas de pago fijas. Las combinaciones ganadoras pagan de izquierda a derecha en carretes adyacentes, empezando por el carrete de la izquierda. Solo se paga la ganancia más alta por línea, y todas las ganancias de línea se suman. El retorno teórico al jugador (RTP) es de ${v.rtpRange} según el modo que se juegue; el valor de cada modo figura en la tabla de abajo.`,
		controlsTitle: 'Controles',
		controls: {
			buy: [
				'Comprar bono',
				'La placa con {buy} escrito, en el extremo izquierdo de la consola (en pantallas verticales, arriba a la derecha, junto a {win}). Abre el menú de funciones, donde cualquiera de las cuatro funciones —RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE o GRAND WHITE GLOVE— puede comprarse directamente por el múltiplo indicado de tu apuesta, y donde puede activarse uno de los dos potenciadores, WARM ROOM o PACKED ROOM, que se aplica a cada giro hasta que lo desactives. El coste se muestra antes de confirmar y la apuesta aún puede cambiarse en ese menú. La placa se atenúa mientras se juega una ronda y se oculta durante los giros gratis. Mientras un potenciador está activado, la placa muestra una pequeña ficha ON bajo su texto; al pulsarla se sigue abriendo el menú de funciones, donde el potenciador se desactiva o se cambia por el otro.',
			],
			menu: [
				'Menú',
				'El botón redondo con tres barras, a la derecha de la placa Comprar bono, o en el extremo izquierdo de la consola cuando esa placa está oculta (en pantallas verticales, arriba a la izquierda). Abre un panel con {info}, {paytable} y {settings}, y dos controles de volumen. Mientras está abierto, el botón muestra una X: púlsalo de nuevo, pulsa en cualquier otro lugar o pulsa Esc para cerrarlo.',
			],
			info: ['Info', 'Abre estas reglas del juego.'],
			settings: [
				'Ajustes',
				'Abre los controles de volumen: volumen general, música y efectos de sonido, cada uno por separado. El botón SÍ / NO junto a cada control deslizante silencia ese sonido y lo vuelve a activar.',
			],
			paytable: [
				'Tabla de pagos',
				'Muestra cada símbolo y lo que paga por 3, 4 y 5 iguales, además de las líneas de pago.',
			],
			sound: [
				'Sonido y música',
				'Los dos controles deslizantes del panel del menú: el altavoz ajusta los efectos de sonido y la nota, la música. Arrastra uno del todo a la izquierda para silenciarlo; el volumen general está en {settings}.',
			],
			readout: [
				'Saldo y ganancia',
				'Las dos placas rotuladas a la derecha del botón de menú: primero {balance}, luego {win} (en pantallas verticales, {win} va arriba en el centro y {balance}, abajo a la izquierda). {balance} muestra lo que tienes. La placa {win} siempre está visible: cuando una ronda gana, el importe sube a medida que se muestran las ganancias y la placa se ilumina; vuelve a cero al empezar la siguiente ronda.',
			],
			amount: [
				'Importe de la apuesta',
				'La placa rotulada {bet} entre los botones − y + (en pantallas verticales, abajo a la derecha) muestra la apuesta actual; mientras un potenciador está activado, muestra en su lugar el coste de cada giro, es decir, la apuesta por el múltiplo del potenciador. Durante una función comprada, muestra el coste de esa función. Púlsala para abrir el menú de apuestas a su lado y elegir cualquier nivel directamente.',
			],
			stepper: [
				'Bajar / subir',
				'Los botones redondos − y + a ambos lados de esa placa (en pantallas verticales, a ambos lados de Girar) bajan o suben la apuesta un nivel por pulsación. Se ocultan durante los giros gratis.',
			],
			spin: [
				'Girar',
				'El botón redondo grande a la derecha del botón + (en pantallas verticales, en el centro de la fila de botones). Inicia una ronda con la apuesta actual; la barra espaciadora hace lo mismo y, si la mantienes pulsada, se juega una ronda tras otra. Las flechas del botón giran mientras los carretes se mueven: con el turbo desactivado, púlsalo de nuevo entonces para detenerlos antes de tiempo.',
			],
			auto: [
				'Giro automático',
				'El botón redondo con la flecha circular y el signo de reproducir, a la derecha de Girar (en pantallas verticales, el primer botón de la fila, a la izquierda de −). Abre un panel para elegir cuántas rondas jugar automáticamente, de {min} a {max} o ilimitadas; elige un número y pulsa {start} o Girar. Mientras funciona, su cara se ilumina y Girar cuenta las rondas que quedan. Pulsa Giro automático o Girar de nuevo para detenerlo.',
			],
			turbo: [
				'Turbo',
				'El botón redondo con el rayo en el extremo derecho de la consola (en pantallas verticales, a la derecha de +). Púlsalo una vez para activar el turbo (su cara se ilumina) y una segunda vez para el superturbo (muestra dos rayos): giros y presentaciones de ganancias más cortos. Púlsalo una tercera vez para desactivarlo.',
			],
			replay: [
				'Reproducir de nuevo',
				'Disponible solo al final de una repetición: reproduce la misma ronda una vez más.',
			],
		},
		skipNote: 'Mientras se cuenta una gran ganancia, tocar en cualquier lugar salta al importe final.',
		modesTitle: 'RTP y ganancia máxima por modo',
		modesHead: ['Modo', 'Cómo entrar', 'RTP', 'Ganancia máx.'],
		baseGame: 'Juego base',
		everySpin: 'Cada giro',
		buyFor: (cost) => `Compra por ${cost}× la apuesta`,
		perSpin: (cost) => `Cada giro, ${cost}× la apuesta`,
		maxWinCell: (maxWin) => `${maxWin}× la apuesta`,
		modesNote:
			'La ganancia máxima es un múltiplo de la apuesta base, no del coste de entrada de una función. Una ganancia superior al límite se paga por el importe del límite.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter y giros gratis',
		noLimit:
			'No hay límite en el número de giros gratis que se pueden ganar. La función termina cuando se agotan sus giros gratis o cuando se alcanza la ganancia máxima.',
		entryTitle: 'Entrada a las funciones',
		entry: (v) =>
			`En lugar de esperar a los Scatters, cada función puede comprarse directamente con el botón ${v.buyName}, por el coste indicado en la tabla de arriba. Allí también figura el RTP de cada modo junto a su coste; entre todos los modos va de ${v.rtpLow} a ${v.rtpHigh}.`,
		maxTitle: 'Ganancia máxima',
		max: (v) =>
			`El pago máximo está limitado a ${v.maxWin}× la apuesta base en todos los modos. Al alcanzar el límite, la ronda termina de inmediato y se otorga la ganancia máxima.`,
		foot: 'Un mal funcionamiento anula todos los pagos y jugadas. Se requiere una conexión a internet estable. En caso de desconexión, vuelve a cargar el juego para terminar las rondas pendientes. El retorno esperado se calcula sobre muchas jugadas. La pantalla del juego no representa ningún dispositivo físico y es solo ilustrativa. Las ganancias se liquidan según el importe recibido del servidor remoto de juego (Remote Game Server) y no según lo que ocurra en el navegador.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Pagos expresados como múltiplo de la apuesta base. Las ganancias de línea pagan de izquierda a derecha en ${lines} líneas de pago fijas.`,
		ptLinesTitle: (n) => `${n} LÍNEAS DE PAGO`,
		ptLinesNote: (n) =>
			`Las ${n} líneas están siempre activas. Las ganancias pagan de izquierda a derecha desde el carrete 1.`,
	}),
	fr: () => ({
		gameRulesCaps: 'RÈGLES DU JEU',
		gameRulesTitle: 'Règles du jeu',
		factGrid: 'grille',
		factLines: 'lignes de paiement',
		factMaxWin: 'gain max',
		howTitle: 'Comment jouer',
		how: (v) =>
			`${v.game} est une machine à sous vidéo ${v.reels}×${v.rows} avec ${v.lines} lignes de paiement fixes. Les combinaisons gagnantes paient de gauche à droite sur des rouleaux adjacents, à partir du rouleau le plus à gauche. Seul le gain le plus élevé est payé par ligne, et tous les gains de ligne s’additionnent. Le taux de retour théorique au joueur (RTP) est de ${v.rtpRange} selon le mode joué — la valeur de chaque mode figure dans le tableau ci-dessous.`,
		controlsTitle: 'Commandes',
		controls: {
			buy: [
				'Acheter bonus',
				'La plaque portant l’inscription {buy}, à l’extrémité gauche de la console (sur écran vertical, en haut à droite, à côté de {win}). Ouvre le menu des fonctions, où chacune des quatre fonctions — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE ou GRAND WHITE GLOVE — peut être achetée directement pour le multiple indiqué de votre mise, et où l’un des deux boosts, WARM ROOM ou PACKED ROOM, peut être activé pour chaque tour jusqu’à ce que vous le désactiviez. Le coût est affiché avant la confirmation et la mise peut encore être modifiée dans ce menu. La plaque est atténuée pendant une partie et masquée pendant les tours gratuits. Tant qu’un boost est activé, la plaque affiche une petite pastille ON sous son inscription ; un appui dessus ouvre toujours le menu des fonctions, où le boost se désactive ou s’échange contre l’autre.',
			],
			menu: [
				'Menu',
				'Le bouton rond à trois barres, à droite de la plaque Acheter bonus, ou à l’extrémité gauche de la console quand cette plaque est masquée (sur écran vertical, en haut à gauche). Ouvre un panneau avec {info}, {paytable} et {settings}, ainsi que deux curseurs de volume. Tant qu’il est ouvert, le bouton affiche un X : appuyez de nouveau, appuyez ailleurs ou appuyez sur Échap pour le fermer.',
			],
			info: ['Info', 'Ouvre ces règles du jeu.'],
			settings: [
				'Paramètres',
				'Ouvre les réglages du volume : volume général, musique et effets sonores, chacun séparément. Le bouton OUI / NON à côté de chaque curseur coupe ce son et le rétablit.',
			],
			paytable: [
				'Table des gains',
				'Liste chaque symbole et ce qu’il paie pour 3, 4 et 5 identiques, ainsi que les lignes de paiement.',
			],
			sound: [
				'Son et musique',
				'Les deux curseurs du panneau du menu : le haut-parleur règle les effets sonores, la note la musique. Faites glisser un curseur tout à gauche pour le couper ; le volume général se trouve dans {settings}.',
			],
			readout: [
				'Solde et gain',
				'Les deux plaques titrées à droite du bouton de menu : d’abord {balance}, puis {win} (sur écran vertical, {win} est en haut au centre et {balance} en bas à gauche). {balance} indique ce dont vous disposez. La plaque {win} est toujours affichée : quand une partie gagne, le montant augmente à mesure que les gains sont présentés et la plaque s’allume ; elle revient à zéro au début de la partie suivante.',
			],
			amount: [
				'Montant de la mise',
				'La plaque titrée {bet} entre les boutons − et + (sur écran vertical, en bas à droite) affiche la mise actuelle ; tant qu’un boost est activé, elle affiche à la place le coût de chaque tour, soit la mise multipliée par le coefficient du boost. Pendant une fonction achetée, elle affiche le coût de cette fonction. Appuyez dessus pour ouvrir le menu des mises à côté et choisir directement un niveau.',
			],
			stepper: [
				'Diminuer / augmenter',
				'Les boutons ronds − et + de part et d’autre de cette plaque (sur écran vertical, de part et d’autre de Lancer) baissent ou augmentent la mise d’un niveau par appui. Ils sont masqués pendant les tours gratuits.',
			],
			spin: [
				'Lancer',
				'Le grand bouton rond à droite du bouton + (sur écran vertical, au milieu de la rangée de boutons). Lance une partie avec la mise actuelle ; la barre d’espace fait de même et, si vous la maintenez enfoncée, les parties s’enchaînent. Les flèches du bouton tournent pendant que les rouleaux bougent : si le turbo est désactivé, appuyez de nouveau à ce moment-là pour arrêter les rouleaux plus tôt.',
			],
			auto: [
				'Jeu automatique',
				'Le bouton rond à flèche circulaire et signe lecture, à droite de Lancer (sur écran vertical, le premier bouton de la rangée, à gauche de −). Ouvre un panneau pour choisir combien de parties jouer automatiquement, de {min} à {max} ou sans limite ; choisissez un nombre, puis appuyez sur {start} ou Lancer. Pendant la série, sa face s’illumine et Lancer décompte les parties restantes. Appuyez de nouveau sur Jeu automatique ou Lancer pour l’arrêter.',
			],
			turbo: [
				'Turbo',
				'Le bouton rond à l’éclair à l’extrémité droite de la console (sur écran vertical, à droite de +). Un premier appui active le turbo (sa face s’illumine), un deuxième le super turbo (il affiche deux éclairs) : tours et présentations des gains plus courts. Un troisième appui le désactive.',
			],
			replay: [
				'Revoir la partie',
				'Disponible seulement à la fin d’une relecture : montre la même partie une fois de plus.',
			],
		},
		skipNote: 'Pendant le décompte d’un gros gain, toucher n’importe où passe directement au montant final.',
		modesTitle: 'RTP et gain maximal par mode',
		modesHead: ['Mode', 'Accès', 'RTP', 'Gain max'],
		baseGame: 'Jeu de base',
		everySpin: 'Chaque tour',
		buyFor: (cost) => `Achat pour ${cost}× la mise`,
		perSpin: (cost) => `Chaque tour, ${cost}× la mise`,
		maxWinCell: (maxWin) => `${maxWin}× la mise`,
		modesNote:
			'Le gain maximal est un multiple de la mise de base, et non du coût d’entrée d’une fonction. Un gain supérieur au plafond est payé à hauteur du plafond.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter et tours gratuits',
		noLimit:
			'Le nombre de tours gratuits pouvant être gagnés est illimité. La fonction se termine quand ses tours gratuits sont épuisés ou quand le gain maximal est atteint.',
		entryTitle: 'Accès aux fonctions',
		entry: (v) =>
			`Au lieu d’attendre les Scatters, chaque fonction peut être achetée directement avec le bouton ${v.buyName}, au coût indiqué dans le tableau ci-dessus. Le RTP de chaque mode y figure à côté de son coût ; tous modes confondus, il va de ${v.rtpLow} à ${v.rtpHigh}.`,
		maxTitle: 'Gain maximal',
		max: (v) =>
			`Le paiement maximal est plafonné à ${v.maxWin}× la mise de base dans tous les modes. Une fois le plafond atteint, la partie se termine immédiatement et le gain maximal est attribué.`,
		foot: 'Tout dysfonctionnement annule tous les paiements et toutes les parties. Une connexion Internet stable est nécessaire. En cas de déconnexion, rechargez le jeu pour terminer les parties inachevées. Le retour attendu est calculé sur un grand nombre de parties. L’affichage du jeu ne représente aucun appareil physique et n’est fourni qu’à titre d’illustration. Les gains sont réglés selon le montant reçu du serveur de jeu distant (Remote Game Server) et non selon les événements du navigateur.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Gains exprimés en multiple de la mise de base. Les gains de ligne paient de gauche à droite sur ${lines} lignes de paiement fixes.`,
		ptLinesTitle: (n) => `${n} LIGNES DE PAIEMENT`,
		ptLinesNote: (n) =>
			`Les ${n} lignes sont toujours actives. Les gains paient de gauche à droite à partir du rouleau 1.`,
	}),
	pt: () => ({
		gameRulesCaps: 'REGRAS DO JOGO',
		gameRulesTitle: 'Regras do jogo',
		factGrid: 'grade',
		factLines: 'linhas de pagamento',
		factMaxWin: 'ganho máx.',
		howTitle: 'Como jogar',
		how: (v) =>
			`${v.game} é um caça-níquel de vídeo ${v.reels}×${v.rows} com ${v.lines} linhas de pagamento fixas. As combinações vencedoras pagam da esquerda para a direita em rolos adjacentes, a partir do rolo mais à esquerda. Só o maior ganho é pago por linha, e todos os ganhos de linha são somados. O retorno teórico ao jogador (RTP) é de ${v.rtpRange}, conforme o modo jogado — o valor de cada modo está na tabela abaixo.`,
		controlsTitle: 'Controles',
		controls: {
			buy: [
				'Comprar bônus',
				'A placa com {buy} escrito, na ponta esquerda do console (em telas verticais, no alto à direita, ao lado de {win}). Abre o menu de recursos, onde qualquer um dos quatro recursos — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE ou GRAND WHITE GLOVE — pode ser comprado diretamente pelo múltiplo indicado da sua aposta, e onde um dos dois reforços, WARM ROOM ou PACKED ROOM, pode ser ligado para valer em cada giro até você desligá-lo. O custo é mostrado antes de confirmar e a aposta ainda pode ser alterada nesse menu. A placa fica esmaecida durante uma rodada e oculta durante as rodadas grátis. Enquanto um reforço está ligado, a placa mostra uma pequena etiqueta ON sob o texto; tocar nela continua abrindo o menu de recursos, onde o reforço é desligado ou trocado pelo outro.',
			],
			menu: [
				'Menu',
				'O botão redondo com três barras, à direita da placa Comprar bônus, ou na ponta esquerda do console quando essa placa está oculta (em telas verticais, no alto à esquerda). Abre um painel com {info}, {paytable} e {settings}, além de dois controles de volume. Enquanto o painel está aberto, o botão mostra um X: toque nele de novo, toque em qualquer outro lugar ou pressione Esc para fechar.',
			],
			info: ['Info', 'Abre estas regras do jogo.'],
			settings: [
				'Configurações',
				'Abre os controles de volume: volume geral, música e efeitos sonoros, cada um ajustado separadamente. O botão LIG. / DESL. ao lado de cada controle deslizante desliga esse som e o liga de novo.',
			],
			paytable: [
				'Tabela de pagamentos',
				'Lista cada símbolo e quanto paga por 3, 4 e 5 iguais, além das linhas de pagamento.',
			],
			sound: [
				'Som e música',
				'Os dois controles deslizantes do painel do menu: o alto-falante ajusta os efeitos sonoros e a nota, a música. Arraste um controle todo para a esquerda para silenciá-lo; o volume geral fica em {settings}.',
			],
			readout: [
				'Saldo e ganho',
				'As duas placas identificadas à direita do botão de menu: primeiro {balance}, depois {win} (em telas verticais, {win} fica no alto, ao centro, e {balance} embaixo à esquerda). {balance} mostra o que você tem. A placa {win} está sempre visível: quando uma rodada ganha, o valor sobe à medida que os ganhos são mostrados e a placa se acende; ela volta a zero quando a próxima rodada começa.',
			],
			amount: [
				'Valor da aposta',
				'A placa identificada como {bet} entre os botões − e + (em telas verticais, embaixo à direita) mostra a aposta atual; enquanto um reforço está ligado, mostra em vez disso o custo de cada giro, ou seja, a aposta vezes o múltiplo do reforço. Durante um recurso comprado, mostra o custo desse recurso. Toque nela para abrir o menu de apostas ao lado e escolher qualquer nível diretamente.',
			],
			stepper: [
				'Diminuir / aumentar',
				'Os botões redondos − e + de cada lado dessa placa (em telas verticais, de cada lado de Girar) diminuem ou aumentam a aposta um nível por toque. Ficam ocultos durante as rodadas grátis.',
			],
			spin: [
				'Girar',
				'O botão redondo grande à direita do botão + (em telas verticais, no meio da fileira de botões). Inicia uma rodada com a aposta atual; a barra de espaço faz o mesmo e, se você a mantiver pressionada, joga uma rodada após a outra. As setas do botão giram enquanto os rolos se movem: com o turbo desligado, toque nele de novo nesse momento para pará-los antes.',
			],
			auto: [
				'Giro automático',
				'O botão redondo com a seta circular e o sinal de play, à direita de Girar (em telas verticais, o primeiro botão da fileira, à esquerda de −). Abre um painel para escolher quantas rodadas jogar automaticamente, de {min} a {max} ou ilimitadas; escolha um número e toque em {start} ou Girar. Enquanto funciona, sua face se ilumina e Girar mostra a contagem regressiva das rodadas restantes. Toque em Giro automático ou Girar de novo para parar.',
			],
			turbo: [
				'Turbo',
				'O botão redondo com o raio na ponta direita do console (em telas verticais, à direita de +). Toque uma vez para ligar o turbo (sua face se ilumina) e uma segunda vez para o superturbo (ele mostra dois raios): giros e apresentações de ganhos mais curtos. Toque uma terceira vez para desligar.',
			],
			replay: [
				'Reproduzir de novo',
				'Disponível só no fim de uma repetição: reproduz a mesma rodada mais uma vez.',
			],
		},
		skipNote: 'Enquanto um grande ganho é contado, tocar em qualquer lugar pula para o valor final.',
		modesTitle: 'RTP e ganho máximo por modo',
		modesHead: ['Modo', 'Como entrar', 'RTP', 'Ganho máx.'],
		baseGame: 'Jogo base',
		everySpin: 'Toda rodada',
		buyFor: (cost) => `Compre por ${cost}× a aposta`,
		perSpin: (cost) => `Toda rodada, ${cost}× a aposta`,
		maxWinCell: (maxWin) => `${maxWin}× a aposta`,
		modesNote:
			'O ganho máximo é um múltiplo da aposta base, não do custo de entrada de um recurso. Um ganho acima do limite é pago pelo valor do limite.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter e rodadas grátis',
		noLimit:
			'Não há limite para o número de rodadas grátis que podem ser ganhas. O recurso termina quando suas rodadas grátis acabam ou quando o ganho máximo é atingido.',
		entryTitle: 'Entrada nos recursos',
		entry: (v) =>
			`Em vez de esperar pelos Scatters, cada recurso pode ser comprado diretamente com o botão ${v.buyName}, pelo custo mostrado na tabela acima. Lá também aparece o RTP de cada modo ao lado do custo; entre todos os modos, ele vai de ${v.rtpLow} a ${v.rtpHigh}.`,
		maxTitle: 'Ganho máximo',
		max: (v) =>
			`O pagamento máximo é limitado a ${v.maxWin}× a aposta base em todos os modos. Ao atingir o limite, a rodada termina na hora e o ganho máximo é concedido.`,
		foot: 'Defeitos anulam todos os pagamentos e jogadas. É necessária uma conexão estável com a internet. Em caso de desconexão, recarregue o jogo para concluir as rodadas pendentes. O retorno esperado é calculado sobre muitas jogadas. A tela do jogo não representa nenhum aparelho físico e é apenas ilustrativa. Os ganhos são liquidados conforme o valor recebido do servidor remoto de jogo (Remote Game Server), e não por eventos no navegador.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Pagamentos mostrados como múltiplo da aposta base. Os ganhos de linha pagam da esquerda para a direita em ${lines} linhas de pagamento fixas.`,
		ptLinesTitle: (n) => `${n} LINHAS DE PAGAMENTO`,
		ptLinesNote: (n) =>
			`Todas as ${n} linhas estão sempre ativas. Os ganhos pagam da esquerda para a direita a partir do rolo 1.`,
	}),
	pl: () => ({
		gameRulesCaps: 'ZASADY GRY',
		gameRulesTitle: 'Zasady gry',
		factGrid: 'siatka',
		factLines: 'linie wygrywające',
		factMaxWin: 'maks. wygrana',
		howTitle: 'Jak grać',
		how: (v) =>
			`${v.game} to automat wideo ${v.reels}×${v.rows} z ${v.lines} stałymi liniami wygrywającymi. Kombinacje wygrywające płacą od lewej do prawej na sąsiednich bębnach, zaczynając od skrajnego lewego bębna. Na każdej linii wypłacana jest tylko najwyższa wygrana, a wszystkie wygrane z linii są sumowane. Teoretyczny zwrot dla gracza (RTP) wynosi ${v.rtpRange} w zależności od trybu gry — wartości dla każdego trybu podano w tabeli poniżej.`,
		controlsTitle: 'Sterowanie',
		controls: {
			buy: [
				'Kup bonus',
				'Tabliczka z napisem {buy} na lewym końcu konsoli (na ekranie pionowym u góry po prawej, obok {win}). Otwiera menu funkcji, w którym każdą z czterech funkcji — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE lub GRAND WHITE GLOVE — można kupić bezpośrednio za podaną wielokrotność zakładu, a jedno z dwóch wzmocnień, WARM ROOM lub PACKED ROOM, można włączyć na każdy obrót, dopóki go nie wyłączysz. Koszt jest pokazywany przed potwierdzeniem, a zakład można jeszcze zmienić w tym menu. Podczas rundy tabliczka jest przygaszona, a w darmowych obrotach ukryta. Gdy wzmocnienie jest włączone, tabliczka pokazuje pod napisem mały kafelek ON; naciśnięcie jej nadal otwiera menu funkcji, gdzie wzmocnienie się wyłącza lub zamienia na drugie.',
			],
			menu: [
				'Menu',
				'Okrągły przycisk z trzema paskami, na prawo od tabliczki Kup bonus, a gdy jest ona ukryta — na lewym końcu konsoli (na ekranie pionowym u góry po lewej). Otwiera panel z {info}, {paytable} i {settings} oraz dwoma suwakami głośności. Gdy panel jest otwarty, przycisk pokazuje X: naciśnij go ponownie, naciśnij w dowolnym innym miejscu lub naciśnij Esc, aby go zamknąć.',
			],
			info: ['Info', 'Otwiera te zasady gry.'],
			settings: [
				'Ustawienia',
				'Otwiera regulację głośności: głośność ogólną, muzykę i efekty dźwiękowe, każde osobno. Przycisk WŁ. / WYŁ. obok każdego suwaka wyłącza dany dźwięk i włącza go ponownie.',
			],
			paytable: [
				'Tabela wypłat',
				'Pokazuje każdy symbol i jego wypłatę za 3, 4 i 5 jednakowych, a także linie wygrywające.',
			],
			sound: [
				'Dźwięk i muzyka',
				'Dwa suwaki w panelu menu: głośnik ustawia efekty dźwiękowe, nuta muzykę. Przesuń suwak do końca w lewo, aby wyciszyć; głośność ogólna jest w {settings}.',
			],
			readout: [
				'Saldo i wygrana',
				'Dwie podpisane tabliczki na prawo od przycisku menu: najpierw {balance}, potem {win} (na ekranie pionowym {win} jest u góry pośrodku, a {balance} na dole po lewej). {balance} pokazuje, ile masz. Tabliczka {win} jest zawsze widoczna: gdy runda wygrywa, kwota rośnie w miarę pokazywania wygranych, a tabliczka się podświetla; na początku następnej rundy wraca do zera.',
			],
			amount: [
				'Kwota zakładu',
				'Tabliczka z napisem {bet} między przyciskami − i + (na ekranie pionowym na dole po prawej) pokazuje bieżący zakład; gdy wzmocnienie jest włączone, pokazuje zamiast tego koszt jednego obrotu, czyli zakład pomnożony przez krotność wzmocnienia. W trakcie kupionej funkcji pokazuje koszt tej funkcji. Naciśnij ją, aby otworzyć obok menu zakładów i wybrać dowolny poziom bezpośrednio.',
			],
			stepper: [
				'Zmniejsz / zwiększ',
				'Okrągłe przyciski − i + po obu stronach tej tabliczki (na ekranie pionowym po obu stronach przycisku Zakręć) zmniejszają lub zwiększają zakład o jeden poziom na naciśnięcie. W darmowych obrotach są ukryte.',
			],
			spin: [
				'Zakręć',
				'Duży okrągły przycisk na prawo od przycisku + (na ekranie pionowym na środku rzędu przycisków). Rozpoczyna rundę za bieżący zakład; spacja działa tak samo, a gdy ją przytrzymasz, rundy są rozgrywane jedna po drugiej. Gdy bębny się kręcą, strzałki na przycisku się obracają — przy wyłączonym turbo naciśnij go wtedy ponownie, aby zatrzymać bębny wcześniej.',
			],
			auto: [
				'Autospin',
				'Okrągły przycisk z okrągłą strzałką i znakiem odtwarzania, na prawo od Zakręć (na ekranie pionowym pierwszy przycisk w rzędzie, na lewo od −). Otwiera panel wyboru liczby rund rozgrywanych automatycznie: od {min} do {max} lub bez limitu; wybierz liczbę, potem naciśnij {start} lub Zakręć. W trakcie jego tarcza jest rozświetlona, a Zakręć odlicza pozostałe rundy. Naciśnij Autospin lub Zakręć ponownie, aby zatrzymać.',
			],
			turbo: [
				'Turbo',
				'Okrągły przycisk z błyskawicą na prawym końcu konsoli (na ekranie pionowym na prawo od +). Pierwsze naciśnięcie włącza turbo (tarcza się rozświetla), drugie superturbo (przycisk pokazuje dwie błyskawice): krótsze obroty i prezentacje wygranych. Trzecie naciśnięcie je wyłącza.',
			],
			replay: [
				'Odtwórz ponownie',
				'Dostępny tylko na końcu powtórki: odtwarza tę samą rundę jeszcze raz.',
			],
		},
		skipNote:
			'Podczas naliczania dużej wygranej dotknięcie dowolnego miejsca przechodzi od razu do kwoty końcowej.',
		modesTitle: 'RTP i maks. wygrana w trybach',
		modesHead: ['Tryb', 'Jak wejść', 'RTP', 'Maks. wygrana'],
		baseGame: 'Gra podstawowa',
		everySpin: 'Każdy obrót',
		buyFor: (cost) => `Kup za ${cost}× zakład`,
		perSpin: (cost) => `Każdy obrót, ${cost}× zakład`,
		maxWinCell: (maxWin) => `${maxWin}× zakład`,
		modesNote:
			'Maksymalna wygrana to wielokrotność zakładu podstawowego, a nie kosztu wejścia do funkcji. Wygrana powyżej limitu jest wypłacana w kwocie limitu.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter i darmowe obroty',
		noLimit:
			'Liczba darmowych obrotów, które można wygrać, jest nieograniczona. Funkcja kończy się, gdy skończą się jej darmowe obroty lub gdy zostanie osiągnięta maksymalna wygrana.',
		entryTitle: 'Wejście do funkcji',
		entry: (v) =>
			`Zamiast czekać na symbole Scatter, każdą funkcję można kupić bezpośrednio przyciskiem ${v.buyName} za koszt podany w tabeli powyżej. Obok kosztu znajduje się tam też RTP każdego trybu; we wszystkich trybach wynosi od ${v.rtpLow} do ${v.rtpHigh}.`,
		maxTitle: 'Maksymalna wygrana',
		max: (v) =>
			`Maksymalna wypłata jest ograniczona do ${v.maxWin}× zakładu podstawowego w każdym trybie. Po osiągnięciu limitu runda natychmiast się kończy i przyznawana jest maksymalna wygrana.`,
		foot: 'Awaria unieważnia wszystkie wypłaty i gry. Wymagane jest stabilne połączenie z internetem. W razie rozłączenia wczytaj grę ponownie, aby dokończyć nieukończone rundy. Oczekiwany zwrot jest obliczany na podstawie bardzo wielu gier. Obraz gry nie przedstawia żadnego fizycznego urządzenia i ma charakter wyłącznie poglądowy. Wygrane są rozliczane według kwoty otrzymanej z serwera gry (Remote Game Server), a nie według zdarzeń w przeglądarce.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Wypłaty podane jako wielokrotność zakładu podstawowego. Wygrane z linii płacą od lewej do prawej na ${lines} stałych liniach wygrywających.`,
		ptLinesTitle: (n) => `${n} LINII WYGRYWAJĄCYCH`,
		ptLinesNote: (n) =>
			`Wszystkich ${n} linii jest zawsze aktywnych. Wygrane płacą od lewej do prawej od bębna 1.`,
	}),
	ru: () => ({
		gameRulesCaps: 'ПРАВИЛА ИГРЫ',
		gameRulesTitle: 'Правила игры',
		factGrid: 'поле',
		factLines: 'линий выплат',
		factMaxWin: 'макс. выигрыш',
		howTitle: 'Как играть',
		how: (v) =>
			`${v.game} — видеослот ${v.reels}×${v.rows} с ${v.lines} фиксированными линиями выплат. Выигрышные комбинации оплачиваются слева направо на соседних барабанах, начиная с крайнего левого. На каждой линии выплачивается только наибольший выигрыш, а все выигрыши по линиям суммируются. Теоретический возврат игроку (RTP) составляет ${v.rtpRange} в зависимости от режима — значения для каждого режима приведены в таблице ниже.`,
		controlsTitle: 'Управление',
		controls: {
			buy: [
				'Купить бонус',
				'Табличка с надписью {buy} на левом конце консоли (на вертикальном экране — вверху справа, рядом с {win}). Открывает меню функций, где любую из четырёх функций — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE или GRAND WHITE GLOVE — можно купить сразу за указанное кратное ставки, а одно из двух усилений, WARM ROOM или PACKED ROOM, можно включить на каждое вращение, пока вы его не выключите. Стоимость показывается до подтверждения, а ставку ещё можно изменить в этом меню. Во время раунда табличка приглушена, во время бесплатных вращений скрыта. Пока усиление включено, на табличке под надписью виден маленький значок ON; нажатие на неё по-прежнему открывает меню функций, где усиление выключается или меняется на другое.',
			],
			menu: [
				'Меню',
				'Круглая кнопка с тремя полосками, справа от таблички «Купить бонус», а когда та скрыта — на левом конце консоли (на вертикальном экране — вверху слева). Открывает панель с пунктами {info}, {paytable} и {settings} и двумя ползунками громкости. Пока панель открыта, на кнопке крестик: нажмите её снова, нажмите в любом другом месте или нажмите Esc, чтобы закрыть.',
			],
			info: ['Инфо', 'Открывает эти правила игры.'],
			settings: [
				'Настройки',
				'Открывает регулировку громкости: общая громкость, музыка и звуковые эффекты, каждая отдельно. Кнопка ВКЛ / ВЫКЛ рядом с каждым ползунком выключает этот звук и включает его снова.',
			],
			paytable: [
				'Таблица выплат',
				'Показывает каждый символ и его выплату за 3, 4 и 5 одинаковых, а также линии выплат.',
			],
			sound: [
				'Звук и музыка',
				'Два ползунка в панели меню: динамик регулирует звуковые эффекты, нота — музыку. Сдвиньте ползунок до упора влево, чтобы выключить звук; общая громкость — в {settings}.',
			],
			readout: [
				'Баланс и выигрыш',
				'Две подписанные таблички справа от кнопки меню: сначала {balance}, затем {win} (на вертикальном экране {win} — вверху по центру, {balance} — внизу слева). {balance} показывает, сколько у вас есть. Табличка {win} видна всегда: когда раунд выигрывает, сумма растёт по мере показа выигрышей, а табличка подсвечивается; с началом следующего раунда она снова на нуле.',
			],
			amount: [
				'Размер ставки',
				'Табличка с надписью {bet} между кнопками − и + (на вертикальном экране — внизу справа) показывает текущую ставку; пока включено усиление, она показывает вместо этого стоимость одного вращения, то есть ставку, умноженную на кратность усиления. Во время купленной функции она показывает стоимость этой функции. Нажмите на неё, чтобы открыть рядом меню ставок и сразу выбрать любой уровень.',
			],
			stepper: [
				'Уменьшить / увеличить',
				'Круглые кнопки − и + по обе стороны этой таблички (на вертикальном экране — по обе стороны от кнопки «Вращение») уменьшают или увеличивают ставку на один уровень за нажатие. Во время бесплатных вращений они скрыты.',
			],
			spin: [
				'Вращение',
				'Большая круглая кнопка справа от кнопки + (на вертикальном экране — в середине ряда кнопок). Запускает раунд с текущей ставкой; клавиша пробела делает то же самое, а если её удерживать, раунды идут один за другим. Пока барабаны крутятся, стрелки на кнопке вращаются — при выключенном турбо нажмите кнопку ещё раз, чтобы остановить барабаны раньше.',
			],
			auto: [
				'Автовращение',
				'Круглая кнопка с круговой стрелкой и значком воспроизведения, справа от кнопки «Вращение» (на вертикальном экране — первая кнопка ряда, слева от −). Открывает панель выбора числа раундов для автоматической игры: от {min} до {max} или без ограничения; выберите число и нажмите {start} или «Вращение». Пока идёт автоигра, кнопка горит, а кнопка «Вращение» отсчитывает оставшиеся раунды. Нажмите «Автовращение» или «Вращение» ещё раз, чтобы остановить.',
			],
			turbo: [
				'Турбо',
				'Круглая кнопка с молнией на правом конце консоли (на вертикальном экране — справа от +). Первое нажатие включает турбо (кнопка загорается), второе — супертурбо (на кнопке две молнии): вращения и показ выигрышей короче. Третье нажатие выключает его.',
			],
			replay: [
				'Показать ещё раз',
				'Доступна только в конце повтора: показывает тот же раунд ещё раз.',
			],
		},
		skipNote: 'Пока подсчитывается крупный выигрыш, нажатие в любом месте сразу показывает итоговую сумму.',
		modesTitle: 'RTP и максимальный выигрыш по режимам',
		modesHead: ['Режим', 'Как попасть', 'RTP', 'Макс. выигрыш'],
		baseGame: 'Основная игра',
		everySpin: 'Каждое вращение',
		buyFor: (cost) => `Покупка за ${cost}× ставки`,
		perSpin: (cost) => `Каждое вращение, ${cost}× ставки`,
		maxWinCell: (maxWin) => `${maxWin}× ставки`,
		modesNote:
			'Максимальный выигрыш кратен базовой ставке, а не стоимости входа в функцию. Выигрыш сверх лимита выплачивается в размере лимита.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter и бесплатные вращения',
		noLimit:
			'Количество бесплатных вращений, которые можно выиграть, не ограничено. Функция завершается, когда заканчиваются её бесплатные вращения или достигнут максимальный выигрыш.',
		entryTitle: 'Вход в функции',
		entry: (v) =>
			`Вместо того чтобы ждать Scatter, любую функцию можно купить сразу кнопкой «${v.buyName}» по стоимости из таблицы выше. Там же рядом со стоимостью указан RTP каждого режима; по всем режимам он составляет от ${v.rtpLow} до ${v.rtpHigh}.`,
		maxTitle: 'Максимальный выигрыш',
		max: (v) =>
			`Максимальная выплата во всех режимах ограничена ${v.maxWin}× базовой ставки. При достижении лимита раунд сразу завершается и выплачивается максимальный выигрыш.`,
		foot: 'Неисправность аннулирует все выплаты и игры. Требуется стабильное интернет-соединение. При разрыве соединения перезагрузите игру, чтобы завершить незаконченные раунды. Ожидаемый возврат рассчитывается на большом количестве игр. Изображение игры не соответствует какому-либо физическому устройству и служит только для иллюстрации. Выигрыши рассчитываются по сумме, полученной от удалённого игрового сервера (Remote Game Server), а не по событиям в браузере.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Выплаты указаны в кратных базовой ставки. Выигрыши по линиям оплачиваются слева направо на ${lines} фиксированных линиях выплат.`,
		ptLinesTitle: (n) => `${n} ЛИНИЙ ВЫПЛАТ`,
		ptLinesNote: (n) =>
			`Все ${n} линий всегда активны. Выигрыши оплачиваются слева направо начиная с 1-го барабана.`,
	}),
	tr: () => ({
		gameRulesCaps: 'OYUN KURALLARI',
		gameRulesTitle: 'Oyun kuralları',
		factGrid: 'ızgara',
		factLines: 'ödeme çizgisi',
		factMaxWin: 'maks. kazanç',
		howTitle: 'Nasıl oynanır',
		how: (v) =>
			`${v.game}, ${v.lines} sabit ödeme çizgisine sahip ${v.reels}×${v.rows} bir video slottur. Kazanan kombinasyonlar, en soldaki makaradan başlayarak bitişik makaralarda soldan sağa öder. Her çizgide yalnızca en yüksek kazanç ödenir ve tüm çizgi kazançları toplanır. Teorik oyuncuya dönüş oranı (RTP), oynanan moda göre ${v.rtpRange} olur — her modun değeri aşağıdaki tabloda yer alır.`,
		controlsTitle: 'Kontroller',
		controls: {
			buy: [
				'Bonus satın al',
				'Konsolun sol ucunda duran ve üzerinde {buy} yazan plaka (dikey ekranlarda sağ üstte, {win} yanında). Özellik menüsünü açar; burada dört özellikten herhangi biri — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE veya GRAND WHITE GLOVE — bahsinizin belirtilen katı karşılığında doğrudan satın alınabilir ve iki güçlendirmeden biri, WARM ROOM veya PACKED ROOM, siz kapatana kadar her dönüşte geçerli olmak üzere açılabilir. Tutar onaydan önce gösterilir ve bahis o menüde hâlâ değiştirilebilir. Bir tur oynanırken plaka soluklaşır, ücretsiz dönüşlerde gizlenir. Bir güçlendirme açıkken plakada yazının altında küçük bir ON etiketi görünür; plakaya basmak yine özellik menüsünü açar ve güçlendirme orada kapatılır ya da diğeriyle değiştirilir.',
			],
			menu: [
				'Menü',
				'Bonus satın al plakasının sağındaki, bu plaka gizliyken ise konsolun sol ucundaki üç çizgili yuvarlak düğme (dikey ekranlarda sol üstte). {info}, {paytable} ve {settings} ile iki ses kaydırıcısı içeren bir panel açar. Panel açıkken düğmede X görünür: kapatmak için yeniden basın, başka bir yere basın veya Esc tuşuna basın.',
			],
			info: ['Bilgi', 'Bu oyun kurallarını açar.'],
			settings: [
				'Ayarlar',
				'Ses kontrollerini açar: ana ses, müzik ve ses efektleri ayrı ayrı ayarlanır. Her kaydırıcının yanındaki AÇIK / KAPALI düğmesi o sesi kapatır ve yeniden açar.',
			],
			paytable: [
				'Ödeme tablosu',
				'Her sembolü ve 3, 4 ve 5’li eşleşmede ne ödediğini, ayrıca ödeme çizgilerini listeler.',
			],
			sound: [
				'Ses ve müzik',
				'Menü panelindeki iki kaydırıcı: hoparlör ses efektlerini, nota müziği ayarlar. Sesi kapatmak için kaydırıcıyı en sola sürükleyin; ana ses düzeyi {settings} içindedir.',
			],
			readout: [
				'Bakiye ve kazanç',
				'Menü düğmesinin sağındaki iki etiketli plaka: önce {balance}, sonra {win} (dikey ekranlarda {win} üstte ortada, {balance} sol altta). {balance} elinizdekini gösterir. {win} plakası her zaman görünür: bir tur kazandığında tutar kazançlar gösterildikçe artar ve plaka aydınlanır; sonraki tur başlayınca sıfıra döner.',
			],
			amount: [
				'Bahis tutarı',
				'− ve + düğmeleri arasındaki {bet} etiketli plaka (dikey ekranlarda sağ altta) geçerli bahsi gösterir; bir güçlendirme açıkken bunun yerine dönüş başına tutarı, yani bahsin güçlendirmenin katıyla çarpımını gösterir. Satın alınan bir özellik sırasında o özelliğin tutarını gösterir. Yanında bahis menüsünü açıp doğrudan bir seviye seçmek için ona basın.',
			],
			stepper: [
				'Azalt / artır',
				'Bu plakanın iki yanındaki yuvarlak − ve + düğmeleri (dikey ekranlarda Döndür’ün iki yanında) her basışta bahsi bir seviye azaltır veya artırır. Ücretsiz dönüşlerde gizlenirler.',
			],
			spin: [
				'Döndür',
				'+ düğmesinin sağındaki büyük yuvarlak düğme (dikey ekranlarda düğme sırasının ortasında). Mevcut bahisle bir tur başlatır; boşluk tuşu da aynı işi yapar, basılı tutarsanız turlar art arda oynanır. Makaralar dönerken düğmenin okları da döner — turbo kapalıyken makaraları erken durdurmak için o sırada yeniden basın.',
			],
			auto: [
				'Otomatik döndürme',
				'Döndür’ün sağındaki, dairesel ok ve oynat işaretli yuvarlak düğme (dikey ekranlarda sıranın ilk düğmesi, −’nin solunda). Kaç turun otomatik oynanacağını seçtiğiniz bir panel açar: {min} ile {max} arası veya sınırsız; bir sayı seçin, ardından {start} veya Döndür’e basın. Çalışırken yüzü aydınlanır ve Döndür kalan turları geri sayar. Durdurmak için Otomatik döndürme veya Döndür’e yeniden basın.',
			],
			turbo: [
				'Turbo',
				'Konsolun sağ ucundaki şimşekli yuvarlak düğme (dikey ekranlarda +’nın sağında). İlk basışta turbo açılır (yüzü aydınlanır), ikinci basışta süper turbo (düğmede iki şimşek görünür): dönüşler ve kazanç gösterimleri kısalır. Üçüncü basışta kapanır.',
			],
			replay: [
				'Yeniden oynat',
				'Yalnızca bir tekrarın sonunda kullanılabilir: aynı turu bir kez daha oynatır.',
			],
		},
		skipNote: 'Büyük bir kazanç sayılırken herhangi bir yere dokunmak doğrudan son tutara geçer.',
		modesTitle: 'Moda göre RTP ve maks. kazanç',
		modesHead: ['Mod', 'Giriş', 'RTP', 'Maks. kazanç'],
		baseGame: 'Ana oyun',
		everySpin: 'Her dönüş',
		buyFor: (cost) => `${cost}× bahis karşılığı satın al`,
		perSpin: (cost) => `Her dönüş, ${cost}× bahis`,
		maxWinCell: (maxWin) => `${maxWin}× bahis`,
		modesNote:
			'Maksimum kazanç, bir özelliğin giriş maliyetinin değil, temel bahsin katıdır. Üst sınırı aşan bir kazanç, sınır tutarı kadar ödenir.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter ve ücretsiz dönüşler',
		noLimit:
			'Kazanılabilecek ücretsiz dönüş sayısında sınır yoktur. Özellik, ücretsiz dönüşleri bittiğinde veya maksimum kazanca ulaşıldığında sona erer.',
		entryTitle: 'Özelliğe giriş',
		entry: (v) =>
			`Scatter’ları beklemek yerine her özellik, yukarıdaki tabloda gösterilen maliyet karşılığında ${v.buyName} düğmesiyle doğrudan satın alınabilir. Her modun RTP’si orada maliyetinin yanında gösterilir; tüm modlarda ${v.rtpLow} ile ${v.rtpHigh} arasındadır.`,
		maxTitle: 'Maksimum kazanç',
		max: (v) =>
			`Maksimum ödeme, her modda temel bahsin ${v.maxWin} katıyla sınırlıdır. Sınıra ulaşıldığında tur hemen sona erer ve maksimum kazanç verilir.`,
		foot: 'Arıza durumunda tüm ödemeler ve oyunlar geçersizdir. Kesintisiz bir internet bağlantısı gerekir. Bağlantı kesilirse tamamlanmamış turları bitirmek için oyunu yeniden yükleyin. Beklenen getiri çok sayıda oyun üzerinden hesaplanır. Oyun ekranı herhangi bir fiziksel cihazı temsil etmez ve yalnızca görsel amaçlıdır. Kazançlar, web tarayıcısındaki olaylara göre değil, Uzak Oyun Sunucusu’ndan (Remote Game Server) alınan tutara göre ödenir.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Ödemeler temel bahsin katı olarak gösterilir. Çizgi kazançları ${lines} sabit ödeme çizgisinde soldan sağa öder.`,
		ptLinesTitle: (n) => `${n} ÖDEME ÇİZGİSİ`,
		ptLinesNote: (n) => `${n} çizginin tamamı her zaman etkindir. Kazançlar 1. makaradan başlayarak soldan sağa öder.`,
	}),
	fi: () => ({
		gameRulesCaps: 'PELISÄÄNNÖT',
		gameRulesTitle: 'Pelisäännöt',
		factGrid: 'ruudukko',
		factLines: 'voittolinjaa',
		factMaxWin: 'maksimivoitto',
		howTitle: 'Näin pelaat',
		how: (v) =>
			`${v.game} on ${v.reels}×${v.rows}-videokolikkopeli, jossa on ${v.lines} kiinteää voittolinjaa. Voittoyhdistelmät maksavat vasemmalta oikealle vierekkäisillä rullilla vasemmanpuoleisimmasta rullasta alkaen. Kultakin linjalta maksetaan vain suurin voitto, ja kaikki linjavoitot lasketaan yhteen. Teoreettinen palautusprosentti (RTP) on ${v.rtpRange} pelattavasta tilasta riippuen — kunkin tilan arvo on alla olevassa taulukossa.`,
		controlsTitle: 'Ohjaimet',
		controls: {
			buy: [
				'Osta bonus',
				'Kyltti, jossa lukee {buy}, konsolin vasemmassa päässä (pystynäytöllä oikealla ylhäällä, kyltin {win} vieressä). Avaa ominaisuusvalikon, josta minkä tahansa neljästä ominaisuudesta — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE tai GRAND WHITE GLOVE — voi ostaa suoraan ilmoitetulla panoksen kerrannaisella ja jossa voi kytkeä päälle toisen kahdesta tehosteesta, WARM ROOM tai PACKED ROOM; se on voimassa jokaisella pyöräytyksellä, kunnes kytket sen pois. Hinta näytetään ennen vahvistusta, ja panosta voi vielä muuttaa siinä valikossa. Kyltti himmenee kierroksen ajaksi ja piiloutuu ilmaiskierroksilla. Kun tehoste on päällä, kyltissä näkyy tekstin alla pieni ON-merkki; kyltin painaminen avaa edelleen ominaisuusvalikon, jossa tehoste kytketään pois tai vaihdetaan toiseen.',
			],
			menu: [
				'Valikko',
				'Pyöreä kolmen viivan painike Osta bonus -kyltin oikealla puolella tai, kun kyltti on piilossa, konsolin vasemmassa päässä (pystynäytöllä vasemmalla ylhäällä). Avaa paneelin, jossa ovat {info}, {paytable} ja {settings} sekä kaksi äänenvoimakkuuden liukusäädintä. Kun paneeli on auki, painikkeessa näkyy X: sulje se painamalla sitä uudelleen, painamalla muualla tai painamalla Esc.',
			],
			info: ['Info', 'Avaa nämä pelisäännöt.'],
			settings: [
				'Asetukset',
				'Avaa äänenvoimakkuuden säätimet: kokonaisäänenvoimakkuus, musiikki ja ääniefektit, kukin erikseen. Kunkin liukusäätimen vieressä oleva PÄÄLLÄ / POIS -painike kytkee kyseisen äänen pois ja takaisin päälle.',
			],
			paytable: [
				'Voittotaulukko',
				'Luettelee jokaisen symbolin ja sen voiton 3, 4 ja 5 samanlaisesta sekä voittolinjat.',
			],
			sound: [
				'Äänet ja musiikki',
				'Valikkopaneelin kaksi liukusäädintä: kaiutin säätää äänitehosteita, nuotti musiikkia. Vedä säädin kokonaan vasemmalle mykistääksesi sen; kokonaisäänenvoimakkuus on kohdassa {settings}.',
			],
			readout: [
				'Saldo ja voitto',
				'Kaksi nimettyä kylttiä valikkopainikkeen oikealla puolella: ensin {balance}, sitten {win} (pystynäytöllä {win} on ylhäällä keskellä ja {balance} vasemmalla alhaalla). {balance} näyttää, mitä sinulla on. Kyltti {win} näkyy aina: kun kierros voittaa, summa kasvaa sitä mukaa kuin voitot näytetään ja kyltti syttyy; se palaa nollaan seuraavan kierroksen alkaessa.',
			],
			amount: [
				'Panoksen määrä',
				'Kyltti {bet} painikkeiden − ja + välissä (pystynäytöllä oikealla alhaalla) näyttää nykyisen panoksen; kun tehoste on päällä, se näyttää sen sijaan yhden pyöräytyksen hinnan eli panoksen kerrottuna tehosteen kerrannaisella. Ostetun ominaisuuden aikana se näyttää kyseisen ominaisuuden hinnan. Paina sitä avataksesi panosvalikon sen viereen ja valitaksesi minkä tahansa tason suoraan.',
			],
			stepper: [
				'Pienennä / suurenna',
				'Pyöreät painikkeet − ja + kyltin molemmin puolin (pystynäytöllä Pyöritä-painikkeen molemmin puolin) pienentävät tai suurentavat panosta yhden tason painallusta kohden. Ne ovat piilossa ilmaiskierroksilla.',
			],
			spin: [
				'Pyöritä',
				'Suuri pyöreä painike +-painikkeen oikealla puolella (pystynäytöllä painikerivin keskellä). Aloittaa kierroksen nykyisellä panoksella; välilyönti tekee saman, ja kun pidät sitä painettuna, kierroksia pelataan peräkkäin. Painikkeen nuolet pyörivät rullien liikkuessa — kun turbo on pois päältä, paina painiketta silloin uudelleen pysäyttääksesi rullat aikaisemmin.',
			],
			auto: [
				'Automaattipyöritys',
				'Pyöreä painike, jossa on pyöreä nuoli ja toistomerkki, Pyöritä-painikkeen oikealla puolella (pystynäytöllä rivin ensimmäinen painike, −:n vasemmalla puolella). Avaa paneelin, jossa valitaan automaattisesti pelattavien kierrosten määrä: {min}–{max} tai rajaton; valitse määrä ja paina sitten {start} tai Pyöritä. Sen ollessa käynnissä painike palaa kirkkaana ja Pyöritä laskee jäljellä olevat kierrokset. Pysäytä painamalla Automaattipyöritystä tai Pyöritä uudelleen.',
			],
			turbo: [
				'Turbo',
				'Pyöreä salamapainike konsolin oikeassa päässä (pystynäytöllä +-painikkeen oikealla puolella). Ensimmäinen painallus kytkee päälle turbon (painike syttyy), toinen superturbon (painikkeessa näkyy kaksi salamaa): lyhyemmät pyöräytykset ja voittoesitykset. Kolmas painallus kytkee sen pois.',
			],
			replay: [
				'Toista uudelleen',
				'Käytettävissä vain uusinnan lopussa: toistaa saman kierroksen vielä kerran.',
			],
		},
		skipNote: 'Kun suurta voittoa lasketaan, napautus mihin tahansa siirtyy suoraan loppusummaan.',
		modesTitle: 'RTP ja maksimivoitto tiloittain',
		modesHead: ['Tila', 'Pääsy', 'RTP', 'Maksimivoitto'],
		baseGame: 'Peruspeli',
		everySpin: 'Jokainen kierros',
		buyFor: (cost) => `Osta hintaan ${cost}× panos`,
		perSpin: (cost) => `Jokainen kierros, ${cost}× panos`,
		maxWinCell: (maxWin) => `${maxWin}× panos`,
		modesNote:
			'Maksimivoitto on peruspanoksen kerrannainen, ei ominaisuuden sisäänpääsyhinnan. Ylärajan ylittävä voitto maksetaan ylärajan suuruisena.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter ja ilmaiskierrokset',
		noLimit:
			'Voitettavien ilmaiskierrosten määrää ei ole rajoitettu. Ominaisuus päättyy, kun sen ilmaiskierrokset loppuvat tai kun maksimivoitto saavutetaan.',
		entryTitle: 'Ominaisuuksiin pääsy',
		entry: (v) =>
			`Scattereita odottamatta jokaisen ominaisuuden voi ostaa suoraan ${v.buyName}-painikkeella yllä olevan taulukon hintaan. Taulukossa näkyy myös kunkin tilan RTP hinnan vieressä; kaikissa tiloissa se on ${v.rtpLow}–${v.rtpHigh}.`,
		maxTitle: 'Maksimivoitto',
		max: (v) =>
			`Suurin mahdollinen voitonmaksu on kaikissa tiloissa rajattu ${v.maxWin}-kertaiseen peruspanokseen. Kun raja saavutetaan, kierros päättyy heti ja maksimivoitto maksetaan.`,
		foot: 'Toimintahäiriö mitätöi kaikki voitot ja pelit. Vakaa internetyhteys on välttämätön. Jos yhteys katkeaa, lataa peli uudelleen keskeneräisten kierrosten loppuun viemiseksi. Odotettu palautus lasketaan hyvin suuren pelimäärän perusteella. Pelinäkymä ei kuvaa mitään fyysistä laitetta, ja se on vain havainnollistava. Voitot tilitetään etäpelipalvelimelta (Remote Game Server) saadun summan mukaan, ei selaimessa tapahtuvien asioiden perusteella.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Voitot näytetään peruspanoksen kerrannaisina. Linjavoitot maksavat vasemmalta oikealle ${lines} kiinteällä voittolinjalla.`,
		ptLinesTitle: (n) => `${n} VOITTOLINJAA`,
		ptLinesNote: (n) => `Kaikki ${n} linjaa ovat aina käytössä. Voitot maksavat vasemmalta oikealle rullasta 1 alkaen.`,
	}),
	id: () => ({
		gameRulesCaps: 'ATURAN PERMAINAN',
		gameRulesTitle: 'Aturan permainan',
		factGrid: 'kisi',
		factLines: 'garis pembayaran',
		factMaxWin: 'kemenangan maks.',
		howTitle: 'Cara bermain',
		how: (v) =>
			`${v.game} adalah slot video ${v.reels}×${v.rows} dengan ${v.lines} garis pembayaran tetap. Kombinasi pemenang membayar dari kiri ke kanan pada gulungan yang berdampingan, mulai dari gulungan paling kiri. Hanya kemenangan tertinggi yang dibayar per garis, dan semua kemenangan garis dijumlahkan. Pengembalian teoretis ke pemain (RTP) adalah ${v.rtpRange}, tergantung mode yang dimainkan — angka setiap mode tercantum di tabel di bawah.`,
		controlsTitle: 'Kontrol',
		controls: {
			buy: [
				'Beli bonus',
				'Papan bertuliskan {buy} di ujung kiri konsol (di layar tegak, di kanan atas, di samping {win}). Membuka menu fitur, tempat salah satu dari empat fitur — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE, atau GRAND WHITE GLOVE — dapat dibeli langsung seharga kelipatan taruhan Anda yang tertera, dan tempat salah satu dari dua penguat, WARM ROOM atau PACKED ROOM, dapat dinyalakan untuk setiap putaran sampai Anda mematikannya. Biayanya ditampilkan sebelum Anda mengonfirmasi, dan taruhan masih dapat diubah di menu itu. Papan ini meredup selama ronde berjalan dan disembunyikan selama putaran gratis. Selama penguat menyala, papan menampilkan ubin kecil ON di bawah tulisannya; menekannya tetap membuka menu fitur, tempat penguat dimatikan atau ditukar dengan yang lain.',
			],
			menu: [
				'Menu',
				'Tombol bulat bergaris tiga di kanan papan Beli bonus, atau di ujung kiri konsol saat papan itu disembunyikan (di layar tegak, di kiri atas). Membuka panel berisi {info}, {paytable}, dan {settings}, serta dua penggeser volume. Selama panel terbuka, tombol menampilkan X: tekan lagi, tekan di tempat lain, atau tekan Esc untuk menutupnya.',
			],
			info: ['Info', 'Membuka aturan permainan ini.'],
			settings: [
				'Pengaturan',
				'Membuka kontrol volume: volume utama, musik, dan efek suara, masing-masing diatur terpisah. Tombol NYALA / MATI di samping setiap penggeser mematikan suara itu dan menyalakannya lagi.',
			],
			paytable: [
				'Tabel pembayaran',
				'Menampilkan setiap simbol dan pembayarannya untuk 3, 4, dan 5 yang sama, serta garis pembayaran.',
			],
			sound: [
				'Suara dan musik',
				'Dua penggeser di panel menu: pengeras suara mengatur efek suara, not balok mengatur musik. Geser sampai ujung kiri untuk membisukannya; volume utama ada di {settings}.',
			],
			readout: [
				'Saldo dan kemenangan',
				'Dua papan berlabel di kanan tombol menu: pertama {balance}, lalu {win} (di layar tegak, {win} berada di tengah atas dan {balance} di kiri bawah). {balance} menunjukkan yang Anda miliki. Papan {win} selalu tampil: saat ronde menang, jumlahnya naik seiring kemenangan ditampilkan dan papannya menyala; kembali ke nol saat ronde berikutnya dimulai.',
			],
			amount: [
				'Jumlah taruhan',
				'Papan berlabel {bet} di antara tombol − dan + (di layar tegak, di kanan bawah) menunjukkan taruhan saat ini; selama penguat menyala, papan ini menunjukkan biaya per putaran, yaitu taruhan dikali kelipatan penguat itu. Selama fitur yang dibeli berlangsung, papan ini menunjukkan biaya fitur itu. Tekan untuk membuka menu taruhan di sampingnya dan memilih tingkat mana pun secara langsung.',
			],
			stepper: [
				'Kurangi / tambah',
				'Tombol bulat − dan + di kedua sisi papan itu (di layar tegak, di kedua sisi Putar) menurunkan atau menaikkan taruhan satu tingkat per tekanan. Keduanya disembunyikan selama putaran gratis.',
			],
			spin: [
				'Putar',
				'Tombol bulat besar di kanan tombol + (di layar tegak, di tengah baris tombol). Memulai ronde dengan taruhan saat ini; tombol spasi melakukan hal yang sama, dan jika ditahan, ronde dimainkan berturut-turut. Panah pada tombol berputar selama gulungan bergerak — jika turbo mati, tekan lagi saat itu untuk menghentikan gulungan lebih awal.',
			],
			auto: [
				'Putar otomatis',
				'Tombol bulat dengan panah melingkar dan tanda putar, di kanan Putar (di layar tegak, tombol pertama di baris, di kiri −). Membuka panel untuk memilih berapa ronde yang dimainkan otomatis, dari {min} hingga {max} atau tanpa batas; pilih jumlahnya, lalu tekan {start} atau Putar. Selama berjalan, mukanya menyala dan Putar menghitung mundur ronde yang tersisa. Tekan Putar otomatis atau Putar lagi untuk berhenti.',
			],
			turbo: [
				'Turbo',
				'Tombol bulat bergambar petir di ujung kanan konsol (di layar tegak, di kanan +). Tekan sekali untuk menyalakan turbo (mukanya menyala), tekan kedua kali untuk super turbo (tombolnya menampilkan dua petir): putaran dan tampilan kemenangan lebih singkat. Tekan ketiga kali untuk mematikannya.',
			],
			replay: [
				'Tayangkan lagi',
				'Hanya tersedia di akhir tayangan ulang: menayangkan ronde yang sama satu kali lagi.',
			],
		},
		skipNote: 'Saat kemenangan besar sedang dihitung, mengetuk di mana saja langsung menampilkan jumlah akhir.',
		modesTitle: 'RTP & kemenangan maks. per mode',
		modesHead: ['Mode', 'Cara masuk', 'RTP', 'Kemenangan maks.'],
		baseGame: 'Permainan dasar',
		everySpin: 'Setiap putaran',
		buyFor: (cost) => `Beli seharga ${cost}× taruhan`,
		perSpin: (cost) => `Setiap putaran, ${cost}× taruhan`,
		maxWinCell: (maxWin) => `${maxWin}× taruhan`,
		modesNote:
			'Kemenangan maksimum adalah kelipatan taruhan dasar, bukan biaya masuk fitur. Kemenangan di atas batas maksimum dibayarkan sebesar batas tersebut.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter & putaran gratis',
		noLimit:
			'Tidak ada batas jumlah putaran gratis yang dapat dimenangkan. Fitur berakhir saat putaran gratisnya habis atau saat kemenangan maksimum tercapai.',
		entryTitle: 'Masuk fitur',
		entry: (v) =>
			`Daripada menunggu Scatter, setiap fitur dapat dibeli langsung dengan tombol ${v.buyName} seharga biaya di tabel di atas. RTP setiap mode juga tercantum di sana di samping biayanya; di semua mode berkisar dari ${v.rtpLow} hingga ${v.rtpHigh}.`,
		maxTitle: 'Kemenangan maksimum',
		max: (v) =>
			`Pembayaran maksimum dibatasi ${v.maxWin}× taruhan dasar di setiap mode. Setelah batas tercapai, ronde langsung berakhir dan kemenangan maksimum diberikan.`,
		foot: 'Kerusakan membatalkan semua pembayaran dan permainan. Diperlukan koneksi internet yang stabil. Jika koneksi terputus, muat ulang permainan untuk menyelesaikan ronde yang belum selesai. Pengembalian yang diharapkan dihitung dari banyak permainan. Tampilan permainan tidak mewakili perangkat fisik apa pun dan hanya untuk ilustrasi. Kemenangan diselesaikan berdasarkan jumlah yang diterima dari Remote Game Server, bukan dari kejadian di peramban web.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Pembayaran ditampilkan sebagai kelipatan taruhan dasar. Kemenangan garis membayar dari kiri ke kanan pada ${lines} garis pembayaran tetap.`,
		ptLinesTitle: (n) => `${n} GARIS PEMBAYARAN`,
		ptLinesNote: (n) => `Semua ${n} garis selalu aktif. Kemenangan membayar dari kiri ke kanan mulai gulungan 1.`,
	}),
	vi: () => ({
		gameRulesCaps: 'LUẬT CHƠI',
		gameRulesTitle: 'Luật chơi',
		factGrid: 'lưới',
		factLines: 'dòng thanh toán',
		factMaxWin: 'thắng tối đa',
		howTitle: 'Cách chơi',
		how: (v) =>
			`${v.game} là máy slot video ${v.reels}×${v.rows} với ${v.lines} dòng thanh toán cố định. Các tổ hợp thắng trả thưởng từ trái sang phải trên các cuộn liền kề, bắt đầu từ cuộn ngoài cùng bên trái. Mỗi dòng chỉ trả khoản thắng cao nhất, và mọi khoản thắng theo dòng được cộng lại. Tỷ lệ hoàn trả lý thuyết cho người chơi (RTP) là ${v.rtpRange}, tùy chế độ chơi — giá trị của từng chế độ có trong bảng bên dưới.`,
		controlsTitle: 'Điều khiển',
		controls: {
			buy: [
				'Mua thưởng',
				'Tấm bảng có dòng chữ {buy} ở đầu trái bảng điều khiển (trên màn hình dọc, ở góc trên bên phải, cạnh {win}). Mở menu tính năng, nơi có thể mua ngay một trong bốn tính năng — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE hoặc GRAND WHITE GLOVE — với bội số tiền cược đã ghi, và có thể bật một trong hai chế độ tăng sức, WARM ROOM hoặc PACKED ROOM, áp dụng cho mọi lượt quay cho đến khi bạn tắt. Chi phí hiện trước khi bạn xác nhận, và vẫn có thể đổi mức cược trong menu đó. Tấm bảng mờ đi khi đang chơi một ván và ẩn đi trong vòng quay miễn phí. Khi một chế độ tăng sức đang bật, tấm bảng hiện một ô nhỏ ON bên dưới dòng chữ; nhấn vào vẫn mở menu tính năng, nơi chế độ tăng sức được tắt hoặc đổi sang chế độ còn lại.',
			],
			menu: [
				'Menu',
				'Nút tròn có ba vạch, ở bên phải tấm bảng Mua thưởng, hoặc ở đầu trái bảng điều khiển khi tấm bảng đó bị ẩn (trên màn hình dọc, ở góc trên bên trái). Mở bảng gồm {info}, {paytable} và {settings}, cùng hai thanh trượt âm lượng. Khi bảng đang mở, nút hiển thị dấu X: nhấn lại, nhấn vào chỗ khác hoặc nhấn Esc để đóng.',
			],
			info: ['Thông tin', 'Mở luật chơi này.'],
			settings: [
				'Cài đặt',
				'Mở điều khiển âm lượng: âm lượng chung, nhạc và hiệu ứng âm thanh, chỉnh riêng từng mục. Nút BẬT / TẮT bên cạnh mỗi thanh trượt dùng để tắt và bật lại âm thanh đó.',
			],
			paytable: [
				'Bảng trả thưởng',
				'Liệt kê từng biểu tượng và mức trả cho 3, 4 và 5 biểu tượng giống nhau, cùng các dòng thanh toán.',
			],
			sound: [
				'Âm thanh và nhạc',
				'Hai thanh trượt trong bảng menu: loa chỉnh hiệu ứng âm thanh, nốt nhạc chỉnh nhạc nền. Kéo hết sang trái để tắt; âm lượng tổng nằm trong {settings}.',
			],
			readout: [
				'Số dư và tiền thắng',
				'Hai tấm bảng có nhãn ở bên phải nút menu: trước là {balance}, rồi đến {win} (trên màn hình dọc, {win} nằm ở giữa hàng trên và {balance} ở góc dưới bên trái). {balance} cho biết số tiền bạn có. Bảng {win} luôn hiển thị: khi một ván thắng, số tiền tăng dần trong lúc các khoản thắng được trình diễn và tấm bảng sáng lên; nó trở về 0 khi ván tiếp theo bắt đầu.',
			],
			amount: [
				'Số tiền cược',
				'Tấm bảng có nhãn {bet} giữa hai nút − và + (trên màn hình dọc, ở góc dưới bên phải) cho biết mức cược hiện tại; khi một chế độ tăng sức đang bật, bảng hiển thị chi phí của mỗi lượt quay, tức là mức cược nhân với bội số của chế độ đó. Khi đang chơi một tính năng đã mua, bảng hiển thị chi phí của tính năng đó. Nhấn vào để mở menu cược bên cạnh và chọn trực tiếp bất kỳ mức nào.',
			],
			stepper: [
				'Giảm / tăng',
				'Hai nút tròn − và + ở hai bên tấm bảng đó (trên màn hình dọc, ở hai bên nút Quay) giảm hoặc tăng mức cược một bậc mỗi lần nhấn. Chúng bị ẩn trong vòng quay miễn phí.',
			],
			spin: [
				'Quay',
				'Nút tròn lớn ở bên phải nút + (trên màn hình dọc, ở giữa hàng nút). Bắt đầu một ván với mức cược hiện tại; phím cách cũng vậy, và nếu giữ phím này, các ván được chơi nối tiếp nhau. Mũi tên của nút xoay khi các cuộn đang chạy — khi turbo tắt, nhấn nút lần nữa lúc đó để dừng các cuộn sớm.',
			],
			auto: [
				'Quay tự động',
				'Nút tròn có mũi tên vòng và dấu phát, ở bên phải nút Quay (trên màn hình dọc, nút đầu tiên của hàng, bên trái nút −). Mở bảng chọn số ván chơi tự động, từ {min} đến {max} hoặc không giới hạn; chọn số rồi nhấn {start} hoặc Quay. Khi đang chạy, mặt nút sáng lên và nút Quay đếm ngược số ván còn lại. Nhấn Quay tự động hoặc Quay lần nữa để dừng.',
			],
			turbo: [
				'Turbo',
				'Nút tròn có tia sét ở đầu phải bảng điều khiển (trên màn hình dọc, bên phải nút +). Nhấn một lần để bật turbo (mặt nút sáng lên), nhấn lần thứ hai để bật siêu turbo (nút hiện hai tia sét): vòng quay và phần trình diễn thắng ngắn hơn. Nhấn lần thứ ba để tắt.',
			],
			replay: [
				'Phát lại lần nữa',
				'Chỉ dùng được khi phần phát lại kết thúc: phát lại chính ván đó thêm một lần.',
			],
		},
		skipNote: 'Khi một khoản thắng lớn đang được đếm, chạm vào bất kỳ đâu sẽ chuyển ngay đến số tiền cuối cùng.',
		modesTitle: 'RTP & thắng tối đa theo chế độ',
		modesHead: ['Chế độ', 'Cách vào', 'RTP', 'Thắng tối đa'],
		baseGame: 'Trò chơi chính',
		everySpin: 'Mọi lượt quay',
		buyFor: (cost) => `Mua với ${cost}× mức cược`,
		perSpin: (cost) => `Mọi lượt quay, ${cost}× mức cược`,
		maxWinCell: (maxWin) => `${maxWin}× mức cược`,
		modesNote:
			'Thắng tối đa là bội số của mức cược cơ bản, không phải của chi phí vào tính năng. Khoản thắng vượt mức trần được trả bằng đúng mức trần.',
		wildTitle: 'Wild',
		scatterTitle: 'Scatter & vòng quay miễn phí',
		noLimit:
			'Không giới hạn số vòng quay miễn phí có thể thắng. Tính năng kết thúc khi hết vòng quay miễn phí hoặc khi đạt mức thắng tối đa.',
		entryTitle: 'Vào tính năng',
		entry: (v) =>
			`Thay vì chờ Scatter, mỗi tính năng có thể được mua trực tiếp bằng nút ${v.buyName} với chi phí ghi trong bảng phía trên. RTP của từng chế độ cũng có ở đó, cạnh chi phí; trên mọi chế độ, RTP nằm trong khoảng ${v.rtpLow} đến ${v.rtpHigh}.`,
		maxTitle: 'Thắng tối đa',
		max: (v) =>
			`Khoản trả tối đa được giới hạn ở ${v.maxWin}× mức cược cơ bản trong mọi chế độ. Khi chạm mức trần, lượt chơi kết thúc ngay và khoản thắng tối đa được trao.`,
		foot: 'Lỗi trục trặc làm vô hiệu mọi khoản trả và lượt chơi. Cần có kết nối internet ổn định. Nếu mất kết nối, hãy tải lại trò chơi để hoàn tất các lượt chưa xong. Mức hoàn trả kỳ vọng được tính trên rất nhiều lượt chơi. Hình ảnh trò chơi không đại diện cho bất kỳ thiết bị vật lý nào và chỉ mang tính minh họa. Tiền thắng được thanh toán theo số tiền nhận từ máy chủ trò chơi từ xa (Remote Game Server), không theo các sự kiện trong trình duyệt.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`Mức trả hiển thị theo bội số của mức cược cơ bản. Thắng theo dòng trả từ trái sang phải trên ${lines} dòng thanh toán cố định.`,
		ptLinesTitle: (n) => `${n} DÒNG THANH TOÁN`,
		ptLinesNote: (n) => `Cả ${n} dòng luôn hoạt động. Thắng trả từ trái sang phải bắt đầu từ cuộn 1.`,
	}),
	ja: () => ({
		gameRulesCaps: 'ゲームルール',
		gameRulesTitle: 'ゲームルール',
		factGrid: 'グリッド',
		factLines: 'ペイライン',
		factMaxWin: '最大配当',
		howTitle: '遊び方',
		how: (v) =>
			`${v.game}は${v.reels}×${v.rows}のビデオスロットで、${v.lines}本の固定ペイラインがあります。当たりの組み合わせは、左端のリールから隣り合うリール上を左から右へ配当されます。各ラインでは最も高い当たりのみが支払われ、すべてのライン配当が合算されます。理論上のプレイヤー還元率（RTP）はプレイするモードにより${v.rtpRange}です。各モードの数値は下の表に記載しています。`,
		controlsTitle: '操作',
		controls: {
			buy: [
				'ボーナス購入',
				'コンソールの左端にあるプレートで、{buy}と書かれています（縦画面では右上、{win}の隣）。フィーチャーメニューを開き、4種類の機能（RISING RESERVE、WHITE GLOVE SALE、GRAND RESERVE、GRAND WHITE GLOVE）のどれでも、表示されたベット倍率で直接購入できます。また、2種類の強化（WARM ROOM、PACKED ROOM）のどちらかをオンにでき、オフにするまで毎回のスピンに適用されます。確定前に費用が表示され、そのメニューでベット額を変更することもできます。ラウンド中は薄く表示され、フリースピン中は非表示になります。強化がオンの間は、プレートの文字の下に小さなONの札が表示されます。押すと同じくフィーチャーメニューが開き、そこで強化をオフにするか、もう一方に切り替えます。',
			],
			menu: [
				'メニュー',
				'「ボーナス購入」のプレートの右、プレートが非表示のときはコンソールの左端にある、三本線の丸いボタン（縦画面では左上）。{info}、{paytable}、{settings}と2つの音量スライダーがあるパネルを開きます。パネルが開いている間はボタンに×が表示されます。もう一度押すか、ほかの場所を押すか、Escキーで閉じます。',
			],
			info: ['情報', 'このゲームルールを開きます。'],
			settings: [
				'設定',
				'音量設定を開きます。全体音量、音楽、効果音をそれぞれ個別に調整できます。各スライダーの横にあるオン／オフのボタンを押すと、その音が消え、もう一度押すと戻ります。',
			],
			paytable: ['配当表', '各シンボルの3・4・5個揃いの配当とペイラインを一覧表示します。'],
			sound: [
				'サウンドと音楽',
				'メニューパネルの2つのスライダー：スピーカーが効果音、音符が音楽の音量です。左端までドラッグすると消音になります。全体の音量は{settings}にあります。',
			],
			readout: [
				'残高と獲得',
				'メニューボタンの右にある2枚のラベル付きプレート。先が{balance}、次が{win}です（縦画面では{win}が上段の中央、{balance}が左下）。{balance}は所持額を示します。{win}プレートは常に表示され、ラウンドで獲得があると、獲得の演出に合わせて金額が加算され、プレートが明るくなります。次のラウンドが始まると0に戻ります。',
			],
			amount: [
				'ベット額',
				'−と+のボタンの間にある{bet}と書かれたプレート（縦画面では右下）が現在のベット額を示します。強化がオンの間は、代わりに1スピンあたりの費用（ベット額×その強化の倍率）を示します。購入した機能の進行中は、その機能の費用を示します。押すと横にベットメニューが開き、どの段階でも直接選べます。',
			],
			stepper: [
				'減らす / 増やす',
				'そのプレートの両側にある丸い−と+のボタン（縦画面ではスピンの両側）で、1回押すごとにベット額を1段階下げたり上げたりします。フリースピン中は非表示になります。',
			],
			spin: [
				'スピン',
				'+ボタンの右にある大きな丸いボタン（縦画面ではボタン列の中央）。現在のベット額でラウンドを開始します。スペースキーでも同じで、押し続けるとラウンドを連続でプレイします。リールが回っている間は矢印が回転し、ターボがオフなら、そのときもう一度押すとリールを早く止めます。',
			],
			auto: [
				'オートスピン',
				'スピンの右にある、円形の矢印と再生マークの丸いボタン（縦画面では列の最初のボタン、−の左）。自動で遊ぶラウンド数を選ぶパネルを開きます：{min}〜{max}、または無制限。数を選んで{start}かスピンを押します。実行中はボタンが明るく光り、スピンボタンが残りラウンド数をカウントダウンします。オートスピンかスピンをもう一度押すと停止します。',
			],
			turbo: [
				'ターボ',
				'コンソール右端の稲妻の丸いボタン（縦画面では+の右）。1回押すとターボ（ボタンの面が明るく光ります）、2回目でスーパーターボ（稲妻が2つ表示されます）になり、スピンと獲得演出が短くなります。3回目でオフになります。',
			],
			replay: [
				'もう一度再生',
				'リプレイの終了後にだけ使えます。同じラウンドをもう一度再生します。',
			],
		},
		skipNote: 'ビッグウィンのカウント中は、どこかをタップすると最終金額までスキップします。',
		modesTitle: 'モード別のRTPと最大配当',
		modesHead: ['モード', '開始方法', 'RTP', '最大配当'],
		baseGame: 'ベースゲーム',
		everySpin: '毎スピン',
		buyFor: (cost) => `ベットの${cost}倍で購入`,
		perSpin: (cost) => `毎スピン、ベットの${cost}倍`,
		maxWinCell: (maxWin) => `ベットの${maxWin}倍`,
		modesNote:
			'最大配当はベースベットの倍数であり、フィーチャーの購入費用の倍数ではありません。上限を超える配当は、上限額で支払われます。',
		wildTitle: 'ワイルド',
		scatterTitle: 'スキャッターとフリースピン',
		noLimit:
			'獲得できるフリースピンの回数に上限はありません。機能は、フリースピンを使い切るか、最大配当に達すると終了します。',
		entryTitle: 'フィーチャーの購入',
		entry: (v) =>
			`スキャッターを待たずに、各フィーチャーは「${v.buyName}」ボタンから上の表に記載の費用で直接購入できます。各モードのRTPも費用と並べて表に記載しており、全モードで${v.rtpLow}～${v.rtpHigh}です。`,
		maxTitle: '最大配当',
		max: (v) =>
			`最大配当はすべてのモードでベースベットの${v.maxWin}倍が上限です。上限に達するとラウンドは直ちに終了し、最大配当が支払われます。`,
		foot: '誤作動が発生した場合、すべての配当とプレイは無効となります。安定したインターネット接続が必要です。接続が切れた場合は、ゲームを再読み込みして未完了のラウンドを完了してください。期待還元率は多数のプレイを通じて算出されます。ゲーム画面は実在の機器を表すものではなく、説明のためのイメージです。配当はウェブブラウザ上の出来事ではなく、リモートゲームサーバー（Remote Game Server）から受信した金額に基づいて確定します。',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`配当はベースベットに対する倍率で表示しています。ライン配当は${lines}本の固定ペイライン上で左から右へ支払われます。`,
		ptLinesTitle: (n) => `${n}本のペイライン`,
		ptLinesNote: (n) => `${n}本のラインは常に有効です。配当はリール1から左から右へ支払われます。`,
	}),
	ko: () => ({
		gameRulesCaps: '게임 규칙',
		gameRulesTitle: '게임 규칙',
		factGrid: '그리드',
		factLines: '페이라인',
		factMaxWin: '최대 당첨',
		howTitle: '게임 방법',
		how: (v) =>
			`${v.game}은(는) ${v.lines}개의 고정 페이라인이 있는 ${v.reels}×${v.rows} 비디오 슬롯입니다. 당첨 조합은 가장 왼쪽 릴부터 인접한 릴에서 왼쪽에서 오른쪽으로 지급됩니다. 각 라인에서는 가장 높은 당첨만 지급되며, 모든 라인 당첨은 합산됩니다. 이론적 플레이어 환수율(RTP)은 플레이하는 모드에 따라 ${v.rtpRange}이며, 모드별 수치는 아래 표에 나와 있습니다.`,
		controlsTitle: '조작',
		controls: {
			buy: [
				'보너스 구매',
				'콘솔의 왼쪽 끝에 있는 판으로 {buy}라고 적혀 있습니다(세로 화면에서는 오른쪽 위, {win} 옆). 기능 메뉴를 열며, 네 가지 기능(RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE, GRAND WHITE GLOVE) 중 하나를 표시된 베팅 배수로 바로 구매할 수 있고, 두 가지 강화(WARM ROOM, PACKED ROOM) 중 하나를 켜면 끌 때까지 매 스핀에 적용됩니다. 확인 전에 비용이 표시되며, 그 메뉴에서 베팅액을 바꿀 수도 있습니다. 라운드 진행 중에는 흐리게, 무료 스핀 중에는 숨겨집니다. 강화가 켜져 있는 동안에는 판의 글자 아래에 작은 ON 표시가 나타나며, 판을 누르면 여전히 기능 메뉴가 열리고 그곳에서 강화를 끄거나 다른 강화로 바꿉니다.',
			],
			menu: [
				'메뉴',
				'보너스 구매 판 오른쪽에 있는 세 줄 모양의 둥근 버튼(그 판이 숨겨져 있을 때는 콘솔 왼쪽 끝, 세로 화면에서는 왼쪽 위). {info}, {paytable}, {settings}와 볼륨 슬라이더 두 개가 있는 패널을 엽니다. 패널이 열려 있는 동안 버튼에 X가 표시됩니다. 다시 누르거나, 다른 곳을 누르거나, Esc를 눌러 닫습니다.',
			],
			info: ['정보', '이 게임 규칙을 엽니다.'],
			settings: [
				'설정',
				'볼륨 조절을 엽니다. 전체 볼륨, 음악, 효과음을 각각 따로 설정합니다. 각 슬라이더 옆의 켜짐 / 꺼짐 버튼을 누르면 그 소리가 꺼지고, 다시 누르면 켜집니다.',
			],
			paytable: ['지급표', '각 심볼의 3, 4, 5개 일치 시 지급액과 페이라인을 보여 줍니다.'],
			sound: [
				'사운드와 음악',
				'메뉴 패널의 슬라이더 두 개: 스피커는 효과음, 음표는 음악 볼륨입니다. 왼쪽 끝까지 끌면 음소거됩니다. 전체 볼륨은 {settings}에 있습니다.',
			],
			readout: [
				'잔액과 당첨금',
				'메뉴 버튼 오른쪽에 있는 이름표가 붙은 판 두 개: 먼저 {balance}, 다음은 {win}입니다(세로 화면에서는 {win}이 위쪽 가운데, {balance}가 왼쪽 아래). {balance}는 보유 금액을 보여 줍니다. {win} 판은 항상 표시됩니다. 라운드가 당첨되면 당첨이 표시되는 동안 금액이 올라가고 판이 밝아집니다. 다음 라운드가 시작되면 0으로 돌아갑니다.',
			],
			amount: [
				'베팅 금액',
				'− 와 + 버튼 사이에 있는 {bet}이라고 적힌 판(세로 화면에서는 오른쪽 아래)이 현재 베팅액을 보여 줍니다. 강화가 켜져 있는 동안에는 대신 스핀당 비용(베팅액 × 그 강화의 배수)을 보여 줍니다. 구매한 기능이 진행되는 동안에는 그 기능의 비용을 보여 줍니다. 누르면 옆에 베팅 메뉴가 열려 원하는 단계를 바로 고를 수 있습니다.',
			],
			stepper: [
				'감소 / 증가',
				'그 판 양쪽의 둥근 − 와 + 버튼(세로 화면에서는 스핀 양쪽)은 한 번 누를 때마다 베팅액을 한 단계씩 내리거나 올립니다. 무료 스핀 중에는 숨겨집니다.',
			],
			spin: [
				'스핀',
				'+ 버튼 오른쪽의 큰 둥근 버튼(세로 화면에서는 버튼 줄 가운데). 현재 베팅액으로 라운드를 시작합니다. 스페이스 바도 같으며, 계속 누르고 있으면 라운드가 연달아 진행됩니다. 릴이 도는 동안 화살표가 회전하며, 터보가 꺼져 있으면 이때 다시 눌러 릴을 일찍 멈출 수 있습니다.',
			],
			auto: [
				'자동 스핀',
				'스핀 오른쪽에 있는 원형 화살표와 재생 표시의 둥근 버튼(세로 화면에서는 줄의 첫 번째 버튼, − 왼쪽). 자동으로 플레이할 라운드 수를 고르는 패널을 엽니다: {min}~{max} 또는 무제한. 수를 고른 뒤 {start} 또는 스핀을 누르세요. 진행 중에는 버튼이 밝아지고 스핀 버튼이 남은 라운드를 카운트다운합니다. 자동 스핀이나 스핀을 다시 누르면 멈춥니다.',
			],
			turbo: [
				'터보',
				'콘솔 오른쪽 끝의 번개 모양 둥근 버튼(세로 화면에서는 + 오른쪽). 한 번 누르면 터보(버튼 면이 밝아짐), 두 번째 누르면 슈퍼 터보(번개가 두 개 표시됨)가 켜집니다: 스핀과 당첨 연출이 짧아집니다. 세 번째 누르면 꺼집니다.',
			],
			replay: [
				'다시 재생',
				'리플레이가 끝났을 때만 사용할 수 있습니다. 같은 라운드를 한 번 더 재생합니다.',
			],
		},
		skipNote: '빅 윈 금액이 올라가는 동안 아무 곳이나 탭하면 최종 금액으로 바로 넘어갑니다.',
		modesTitle: '모드별 RTP 및 최대 당첨',
		modesHead: ['모드', '진입 방법', 'RTP', '최대 당첨'],
		baseGame: '기본 게임',
		everySpin: '매 스핀',
		buyFor: (cost) => `베팅의 ${cost}배로 구매`,
		perSpin: (cost) => `매 스핀, 베팅의 ${cost}배`,
		maxWinCell: (maxWin) => `베팅의 ${maxWin}배`,
		modesNote:
			'최대 당첨은 기능 진입 비용이 아닌 기본 베팅의 배수입니다. 상한을 넘는 당첨금은 상한 금액으로 지급됩니다.',
		wildTitle: '와일드',
		scatterTitle: '스캐터 및 프리 스핀',
		noLimit:
			'획득할 수 있는 무료 스핀 수에는 제한이 없습니다. 기능은 무료 스핀을 모두 쓰거나 최대 당첨에 도달하면 종료됩니다.',
		entryTitle: '기능 진입',
		entry: (v) =>
			`스캐터를 기다리는 대신 ${v.buyName} 버튼으로 위 표에 나온 비용에 각 기능을 바로 구매할 수 있습니다. 각 모드의 RTP도 비용 옆에 표시되며, 모든 모드에서 ${v.rtpLow}~${v.rtpHigh}입니다.`,
		maxTitle: '최대 당첨',
		max: (v) =>
			`최대 지급액은 모든 모드에서 기본 베팅의 ${v.maxWin}배로 제한됩니다. 상한에 도달하면 라운드가 즉시 종료되고 최대 당첨이 지급됩니다.`,
		foot: '오작동 시 모든 지급과 플레이는 무효가 됩니다. 안정적인 인터넷 연결이 필요합니다. 연결이 끊기면 게임을 다시 불러와 완료되지 않은 라운드를 마치세요. 기대 환수율은 매우 많은 플레이를 기준으로 계산됩니다. 게임 화면은 실제 기기를 나타내지 않으며 설명을 위한 것입니다. 당첨금은 웹 브라우저 내 이벤트가 아니라 원격 게임 서버(Remote Game Server)에서 받은 금액에 따라 정산됩니다.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`지급액은 기본 베팅의 배수로 표시됩니다. 라인 당첨은 ${lines}개의 고정 페이라인에서 왼쪽에서 오른쪽으로 지급됩니다.`,
		ptLinesTitle: (n) => `페이라인 ${n}개`,
		ptLinesNote: (n) => `${n}개 라인은 항상 활성화되어 있습니다. 당첨은 1번 릴부터 왼쪽에서 오른쪽으로 지급됩니다.`,
	}),
	zh: () => ({
		gameRulesCaps: '遊戲規則',
		gameRulesTitle: '遊戲規則',
		factGrid: '盤面',
		factLines: '條賠付線',
		factMaxWin: '最高贏分',
		howTitle: '玩法',
		how: (v) =>
			`${v.game} 是 ${v.reels}×${v.rows} 的電子老虎機，共有 ${v.lines} 條固定賠付線。中獎組合從最左邊的輪開始，在相鄰的輪上由左至右計算。每條賠付線只支付最高的一筆贏分，所有賠付線的贏分相加。理論玩家回報率（RTP）依遊玩模式為 ${v.rtpRange}，各模式的數值列於下表。`,
		controlsTitle: '操作說明',
		controls: {
			buy: [
				'購買獎勵',
				'主控台最左端的牌子，上面寫著{buy}（直式畫面在右上，{win}旁邊）。開啟特色功能選單：四種特色遊戲（RISING RESERVE、WHITE GLOVE SALE、GRAND RESERVE、GRAND WHITE GLOVE）都可按標示的押注倍數直接購買；兩種加強（WARM ROOM、PACKED ROOM）可擇一開啟，開啟後每一手都適用，直到您關閉為止。確認前會先顯示費用，押注也仍可在該選單中調整。一手進行中會變淡，免費遊戲期間隱藏。加強開啟時，牌子的字下方會多一個小小的 ON 方塊；按下牌子仍會開啟特色功能選單，在那裡關閉加強或換成另一種。',
			],
			menu: [
				'選單',
				'「購買獎勵」牌子右邊（牌子隱藏時在主控台左端）、有三條橫線的圓形按鈕（直式畫面在左上）。開啟一個面板，內有{info}、{paytable}、{settings}與兩個音量滑桿。面板開著時按鈕顯示 X：再按一次、按其他地方或按 Esc 即可關閉。',
			],
			info: ['資訊', '開啟本遊戲規則。'],
			settings: [
				'設定',
				'開啟音量控制：主音量、音樂與音效可分別調整。每個滑桿旁的「開／關」按鈕可關閉該聲音，再按一次即恢復。',
			],
			paytable: ['賠率表', '列出每個符號 3、4、5 個連線的賠付，以及賠付線。'],
			sound: [
				'聲音與音樂',
				'選單面板中的兩個滑桿：喇叭調整音效，音符調整音樂。拖到最左邊即為靜音；總音量在{settings}中。',
			],
			readout: [
				'餘額與贏分',
				'選單按鈕右邊兩塊有標題的牌子：先是{balance}，再來是{win}（直式畫面中{win}在上排中央，{balance}在左下）。{balance}顯示您目前的金額。{win}牌子一直顯示：一手有贏分時，金額會隨著贏分表演往上跳，牌子也會亮起；下一手開始時歸零。',
			],
			amount: [
				'押注金額',
				'− 與 + 按鈕之間標示{bet}的牌子（直式畫面在右下）顯示目前押注；加強開啟時，改為顯示每一手的費用，也就是押注乘上該加強的倍數。進行已購買的特色遊戲時，則顯示該特色遊戲的費用。點一下會在旁邊開啟押注選單，可直接選擇任一級距。',
			],
			stepper: [
				'減少／增加',
				'該牌子兩側的圓形 − 與 + 按鈕（直式畫面在旋轉鈕兩側），每按一次將押注調低或調高一級。免費遊戲期間隱藏。',
			],
			spin: [
				'旋轉',
				'+ 按鈕右邊的大圓鈕（直式畫面在按鈕列中央）。以目前押注開始一手；空白鍵也有相同作用，按住不放會一手接一手地玩下去。輪轉動時按鈕上的箭頭會跟著轉；若未開啟加速，此時再按一次可提早讓輪停下。',
			],
			auto: [
				'自動旋轉',
				'旋轉鈕右邊、有環形箭頭與播放符號的圓形按鈕（直式畫面為按鈕列的第一個，在 − 左邊）。開啟面板選擇自動進行的手數：{min} 到 {max} 手，或不限；選好後按{start}或旋轉鈕。進行中按鈕會亮起，旋轉鈕倒數剩餘手數。再按一次自動旋轉或旋轉鈕即可停止。',
			],
			turbo: [
				'加速',
				'主控台右端有閃電的圓形按鈕（直式畫面在 + 右邊）。按第一下開啟加速（按鈕表面亮起），按第二下開啟超級加速（按鈕上有兩道閃電）：旋轉與贏分演出變短。按第三下關閉。',
			],
			replay: [
				'再播一次',
				'只有在重播結束後才能使用：把同一手再播放一次。',
			],
		},
		skipNote: '大獎贏分跳數時，點畫面任一處即可直接顯示最終金額。',
		modesTitle: '各模式 RTP 與最高贏分',
		modesHead: ['模式', '進入方式', 'RTP', '最高贏分'],
		baseGame: '一般遊戲',
		everySpin: '每一手',
		buyFor: (cost) => `以 ${cost} 倍押注購買`,
		perSpin: (cost) => `每一手，押注的 ${cost} 倍`,
		maxWinCell: (maxWin) => `押注的 ${maxWin} 倍`,
		modesNote: '最高贏分是基本押注的倍數，而不是特色功能購買費用的倍數。超過上限的贏分，以上限金額支付。',
		wildTitle: '百搭',
		scatterTitle: '分散符號與免費遊戲',
		noLimit: '可贏得的免費遊戲次數沒有上限。特色功能在免費遊戲用完或達到最高贏分時結束。',
		entryTitle: '購買特色功能',
		entry: (v) =>
			`不必等待分散符號，每個特色功能都可用「${v.buyName}」按鈕，以上表所列費用直接購買。各模式的 RTP 也列在表中費用旁；所有模式介於 ${v.rtpLow} 至 ${v.rtpHigh}。`,
		maxTitle: '最高贏分',
		max: (v) => `各模式的最高派彩上限皆為基本押注的 ${v.maxWin} 倍。達到上限時該手立即結束，並支付最高贏分。`,
		foot: '如遇故障，所有派彩與遊戲一律無效。需要穩定的網路連線。如連線中斷，請重新載入遊戲以完成未結束的回合。預期回報是以大量遊戲次數計算。遊戲畫面不代表任何實體設備，僅供示意。贏分以遠端遊戲伺服器（Remote Game Server）傳回的金額結算，而非依網頁瀏覽器中的事件。',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) => `賠付以基本押注的倍數表示。連線贏分在 ${lines} 條固定賠付線上由左至右計算。`,
		ptLinesTitle: (n) => `${n} 條賠付線`,
		ptLinesNote: (n) => `${n} 條賠付線永遠有效。贏分自第 1 輪起由左至右計算。`,
	}),
	ar: () => ({
		dir: 'rtl',
		gameRulesCaps: 'قواعد اللعبة',
		gameRulesTitle: 'قواعد اللعبة',
		factGrid: 'الشبكة',
		factLines: 'خطوط الدفع',
		factMaxWin: 'أقصى ربح',
		howTitle: 'طريقة اللعب',
		how: (v) =>
			`${v.game} هي لعبة سلوت فيديو ${v.reels}×${v.rows} بها ${v.lines} من خطوط الدفع الثابتة. تُدفع التوليفات الرابحة من اليسار إلى اليمين على البكرات المتجاورة بدءًا من البكرة الموجودة في أقصى اليسار. يُدفع أعلى ربح فقط في كل خط، وتُجمع أرباح جميع الخطوط. تبلغ نسبة العائد النظري للاعب (RTP) ‏${v.rtpRange} حسب الوضع الذي تلعبه — وقيمة كل وضع مذكورة في الجدول أدناه.`,
		controlsTitle: 'عناصر التحكم',
		controls: {
			buy: [
				'شراء المكافأة',
				'اللافتة المكتوب عليها {buy} عند الطرف الأيسر من لوحة التحكم (في الشاشات الطولية: أعلى اليمين، بجوار {win}). تفتح قائمة الميزات، حيث يمكن شراء أيٍّ من الميزات الأربع — RISING RESERVE أو WHITE GLOVE SALE أو GRAND RESERVE أو GRAND WHITE GLOVE — مباشرة بالمضاعف المحدد من رهانك، ويمكن تشغيل أحد التعزيزين، WARM ROOM أو PACKED ROOM، ليسري على كل دورة حتى توقفه. تظهر التكلفة قبل التأكيد، ويمكن تغيير الرهان في تلك القائمة. تَبهت اللافتة أثناء الجولة وتُخفى أثناء الدورات المجانية. أثناء تشغيل أحد التعزيزين يظهر على اللافتة تحت كتابتها مربع صغير عليه ON؛ والضغط عليها يفتح قائمة الميزات كالمعتاد، وفيها يُوقَف التعزيز أو يُستبدل بالآخر.',
			],
			menu: [
				'القائمة',
				'الزر الدائري ذو الخطوط الثلاثة، على يمين لافتة «شراء المكافأة»، أو عند الطرف الأيسر من لوحة التحكم عندما تكون تلك اللافتة مخفية (في الشاشات الطولية: أعلى اليسار). يفتح لوحة فيها {info} و{paytable} و{settings} ومنزلقان للصوت. ما دامت اللوحة مفتوحة يظهر على الزر X: اضغطه مجددًا أو اضغط في أي مكان آخر أو اضغط Esc لإغلاقها.',
			],
			info: ['معلومات', 'تفتح قواعد اللعبة هذه.'],
			settings: [
				'الإعدادات',
				'تفتح التحكم في مستوى الصوت: الصوت العام والموسيقى والمؤثرات الصوتية، كلٌّ على حدة. والزر «تشغيل / إيقاف» بجوار كل منزلق يوقف ذلك الصوت أو يعيد تشغيله.',
			],
			paytable: ['جدول الأرباح', 'يعرض كل رمز وما يدفعه عند تطابق 3 و4 و5 رموز، إضافة إلى خطوط الدفع.'],
			sound: [
				'الصوت والموسيقى',
				'المنزلقان في لوحة القائمة: مكبّر الصوت يضبط المؤثرات الصوتية والنوتة تضبط الموسيقى. اسحب المنزلق إلى أقصى اليسار لكتمه؛ مستوى الصوت العام في {settings}.',
			],
			readout: [
				'الرصيد والربح',
				'لوحتان معنونتان على يمين زر القائمة: أولًا {balance}، ثم {win} (في الشاشات الطولية تكون {win} في منتصف الصف العلوي و{balance} في أسفل اليسار). يعرض {balance} ما لديك. لوحة {win} ظاهرة دائمًا: عندما تربح الجولة يرتفع المبلغ مع عرض الأرباح وتضيء اللوحة؛ وتعود إلى الصفر عند بدء الجولة التالية.',
			],
			amount: [
				'قيمة الرهان',
				'اللوحة المعنونة {bet} بين الزرين − و+ (في الشاشات الطولية: أسفل اليمين) تعرض الرهان الحالي؛ وأثناء تشغيل أحد التعزيزين تعرض بدلًا منه تكلفة الدورة الواحدة، أي الرهان مضروبًا في مضاعف ذلك التعزيز. وأثناء ميزة تم شراؤها تعرض تكلفة تلك الميزة. اضغط عليها لفتح قائمة الرهان بجوارها واختيار أي مستوى مباشرة.',
			],
			stepper: [
				'تقليل / زيادة',
				'الزران الدائريان − و+ على جانبي تلك اللوحة (في الشاشات الطولية: على جانبي زر الدوران) يخفضان الرهان أو يرفعانه مستوى واحدًا مع كل ضغطة. يُخفيان أثناء الدورات المجانية.',
			],
			spin: [
				'الدوران',
				'الزر الدائري الكبير على يمين الزر + (في الشاشات الطولية: في منتصف صف الأزرار). يبدأ جولة بالرهان الحالي، ومفتاح المسافة يفعل الشيء نفسه، وإذا أبقيته مضغوطًا تُلعب الجولات واحدة تلو الأخرى. تدور أسهم الزر أثناء حركة البكرات؛ وعندما يكون التيربو متوقفًا، اضغط على الزر حينها مجددًا لإيقاف البكرات مبكرًا.',
			],
			auto: [
				'الدوران التلقائي',
				'الزر الدائري ذو السهم الدائري وعلامة التشغيل، على يمين زر الدوران (في الشاشات الطولية: أول زر في الصف، على يسار −). يفتح لوحة لاختيار عدد الجولات التي تُلعب تلقائيًا، من {min} إلى {max} أو بلا حد؛ اختر عددًا ثم اضغط {start} أو زر الدوران. أثناء التشغيل يضيء وجه الزر ويعدّ زر الدوران الجولات المتبقية تنازليًا. اضغط الدوران التلقائي أو زر الدوران مجددًا للإيقاف.',
			],
			turbo: [
				'تيربو',
				'الزر الدائري ذو البرق عند الطرف الأيمن من لوحة التحكم (في الشاشات الطولية: على يمين +). اضغطه مرة لتشغيل التيربو (يضيء وجه الزر)، ومرة ثانية لتشغيل السوبر تيربو (تظهر عليه علامتا برق): دورات وعروض أرباح أقصر. اضغطه مرة ثالثة لإيقافه.',
			],
			replay: [
				'العرض مرة أخرى',
				'متاح فقط عند انتهاء الإعادة: يعرض الجولة نفسها مرة أخرى.',
			],
		},
		skipNote: 'أثناء احتساب ربح كبير، يؤدي الضغط في أي مكان إلى الانتقال مباشرة إلى المبلغ النهائي.',
		modesTitle: 'نسبة العائد (RTP) وأقصى ربح حسب الوضع',
		modesHead: ['الوضع', 'طريقة الدخول', 'RTP', 'أقصى ربح'],
		baseGame: 'اللعبة الأساسية',
		everySpin: 'كل دورة',
		buyFor: (cost) => `شراء مقابل ${cost}× الرهان`,
		perSpin: (cost) => `كل دورة، ${cost}× الرهان`,
		maxWinCell: (maxWin) => `${maxWin}× الرهان`,
		modesNote:
			'أقصى ربح هو مضاعف للرهان الأساسي، وليس لتكلفة الدخول إلى الميزة. وأي ربح يتجاوز الحد الأقصى يُدفع بقيمة الحد الأقصى.',
		wildTitle: 'Wild',
		scatterTitle: 'رمز Scatter والدورات المجانية',
		noLimit:
			'لا يوجد حد لعدد الدورات المجانية التي يمكن ربحها. تنتهي الميزة عند نفاد دوراتها المجانية أو عند بلوغ أقصى ربح.',
		entryTitle: 'الدخول إلى الميزات',
		entry: (v) =>
			`بدلًا من انتظار رموز Scatter، يمكن شراء كل ميزة مباشرة بزر «${v.buyName}» مقابل التكلفة الموضحة في الجدول أعلاه. تظهر هناك أيضًا نسبة العائد لكل وضع بجانب تكلفته؛ وتتراوح في جميع الأوضاع بين ${v.rtpLow} و${v.rtpHigh}.`,
		maxTitle: 'أقصى ربح',
		max: (v) =>
			`الحد الأقصى للدفع هو ${v.maxWin} ضعف الرهان الأساسي في كل الأوضاع. عند بلوغ الحد تنتهي الجولة فورًا ويُمنح أقصى ربح.`,
		foot: 'أي عطل يُلغي جميع المدفوعات وجولات اللعب. يلزم اتصال مستقر بالإنترنت. في حال انقطاع الاتصال، أعد تحميل اللعبة لإكمال أي جولات غير مكتملة. يُحسب العائد المتوقع على عدد كبير جدًا من الجولات. لا تمثل شاشة اللعبة أي جهاز فعلي وهي لأغراض التوضيح فقط. تُسوّى الأرباح وفق المبلغ المستلم من خادم اللعب البعيد (Remote Game Server) وليس وفق ما يحدث داخل متصفح الويب.',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`تُعرض المدفوعات كمضاعف للرهان الأساسي. تُدفع أرباح الخطوط من اليسار إلى اليمين على ${lines} من خطوط الدفع الثابتة.`,
		ptLinesTitle: (n) => `${n} خط دفع`,
		ptLinesNote: (n) => `جميع الخطوط الـ${n} نشطة دائمًا. تُدفع الأرباح من اليسار إلى اليمين بدءًا من البكرة 1.`,
	}),
	hi: () => ({
		gameRulesCaps: 'खेल के नियम',
		gameRulesTitle: 'खेल के नियम',
		factGrid: 'ग्रिड',
		factLines: 'पेलाइन',
		factMaxWin: 'अधिकतम जीत',
		howTitle: 'कैसे खेलें',
		how: (v) =>
			`${v.game} एक ${v.reels}×${v.rows} वीडियो स्लॉट है जिसमें ${v.lines} स्थिर पेलाइन हैं। जीतने वाले संयोजन सबसे बाईं रील से शुरू होकर साथ-साथ की रीलों पर बाएँ से दाएँ भुगतान करते हैं। हर लाइन पर केवल सबसे बड़ी जीत का भुगतान होता है, और सभी लाइन जीतें जोड़ी जाती हैं। सैद्धांतिक प्लेयर रिटर्न (RTP) खेले गए मोड के अनुसार ${v.rtpRange} है — हर मोड का आँकड़ा नीचे की तालिका में दिया गया है।`,
		controlsTitle: 'नियंत्रण',
		controls: {
			buy: [
				'बोनस खरीदें',
				'कंसोल के बाएँ छोर पर पट्टिका, जिस पर {buy} लिखा है (लंबी स्क्रीन पर ऊपर दाईं ओर, {win} के पास)। फ़ीचर मेनू खोलती है, जहाँ चारों फ़ीचर में से कोई भी — RISING RESERVE, WHITE GLOVE SALE, GRAND RESERVE या GRAND WHITE GLOVE — आपके दांव के बताए गए गुणक पर सीधे खरीदा जा सकता है, और दो बूस्ट में से एक, WARM ROOM या PACKED ROOM, चालू किया जा सकता है, जो बंद करने तक हर स्पिन पर लागू रहता है। पुष्टि से पहले कीमत दिखती है, और उस मेनू में दांव अब भी बदला जा सकता है। राउंड चलते समय पट्टिका धुंधली रहती है और फ्री स्पिन के दौरान छिपी रहती है। बूस्ट चालू रहने पर पट्टिका पर लिखावट के नीचे एक छोटी ON टाइल दिखती है; उसे दबाने पर फिर भी फ़ीचर मेनू खुलता है, जहाँ बूस्ट बंद किया जाता है या दूसरे से बदला जाता है।',
			],
			menu: [
				'मेनू',
				'तीन रेखाओं वाला गोल बटन, बोनस खरीदें पट्टिका के दाईं ओर, या पट्टिका छिपी होने पर कंसोल के बाएँ छोर पर (लंबी स्क्रीन पर ऊपर बाईं ओर)। {info}, {paytable} और {settings} तथा दो वॉल्यूम स्लाइडर वाला पैनल खोलता है। पैनल खुला रहने तक बटन पर X दिखता है: बंद करने के लिए उसे फिर दबाएँ, कहीं और दबाएँ या Esc दबाएँ।',
			],
			info: ['जानकारी', 'ये खेल नियम खोलता है।'],
			settings: [
				'सेटिंग्स',
				'वॉल्यूम नियंत्रण खोलता है: मुख्य वॉल्यूम, संगीत और ध्वनि प्रभाव, हर एक अलग से। हर स्लाइडर के पास वाला चालू / बंद बटन उस आवाज़ को बंद और फिर से चालू करता है।',
			],
			paytable: ['पेटेबल', 'हर सिंबल और 3, 4 और 5 एक जैसे मिलने पर उसका भुगतान, साथ ही पेलाइन दिखाता है।'],
			sound: [
				'ध्वनि और संगीत',
				'मेनू पैनल के दो स्लाइडर: स्पीकर ध्वनि प्रभाव और सुर संगीत की आवाज़ तय करता है। आवाज़ बंद करने के लिए स्लाइडर को पूरा बाईं ओर खींचें; कुल वॉल्यूम {settings} में है।',
			],
			readout: [
				'बैलेंस और जीत',
				'मेनू बटन के दाईं ओर दो नाम लिखी पट्टिकाएँ: पहले {balance}, फिर {win} (लंबी स्क्रीन पर {win} ऊपर की पंक्ति के बीच में और {balance} नीचे बाईं ओर)। {balance} दिखाता है कि आपके पास कितना है। {win} पट्टिका हमेशा दिखती है: राउंड जीतने पर जीत दिखाए जाने के साथ-साथ राशि बढ़ती है और पट्टिका रोशन हो जाती है; अगला राउंड शुरू होने पर यह शून्य पर लौट आती है।',
			],
			amount: [
				'दांव राशि',
				'− और + बटनों के बीच {bet} लिखी पट्टिका (लंबी स्क्रीन पर नीचे दाईं ओर) मौजूदा दांव दिखाती है; बूस्ट चालू रहने पर यह इसकी जगह हर स्पिन की कीमत दिखाती है, यानी दांव गुणा उस बूस्ट का गुणक। खरीदे गए फ़ीचर के दौरान यह उस फ़ीचर की कीमत दिखाती है। उसके पास दांव मेनू खोलकर सीधे कोई भी स्तर चुनने के लिए उसे दबाएँ।',
			],
			stepper: [
				'घटाएँ / बढ़ाएँ',
				'उस पट्टिका के दोनों ओर के गोल − और + बटन (लंबी स्क्रीन पर स्पिन के दोनों ओर) हर दबाव पर दांव को एक स्तर घटाते या बढ़ाते हैं। फ्री स्पिन के दौरान ये छिपे रहते हैं।',
			],
			spin: [
				'स्पिन',
				'+ बटन के दाईं ओर बड़ा गोल बटन (लंबी स्क्रीन पर बटन पंक्ति के बीच में)। मौजूदा दांव पर राउंड शुरू करता है; स्पेस बार भी यही करता है, और उसे दबाए रखने पर एक के बाद एक राउंड चलते हैं। रील घूमते समय बटन के तीर घूमते हैं — टर्बो बंद हो, तो उसी समय बटन फिर दबाकर रील जल्दी रोकें।',
			],
			auto: [
				'ऑटो स्पिन',
				'स्पिन के दाईं ओर गोल तीर और प्ले चिह्न वाला गोल बटन (लंबी स्क्रीन पर पंक्ति का पहला बटन, − के बाईं ओर)। अपने-आप खेले जाने वाले राउंड की संख्या चुनने का पैनल खोलता है: {min} से {max} तक या असीमित; संख्या चुनें, फिर {start} या स्पिन दबाएँ। चलते समय इसका चेहरा चमकता रहता है और स्पिन बचे राउंड गिनता है। रोकने के लिए ऑटो स्पिन या स्पिन फिर दबाएँ।',
			],
			turbo: [
				'टर्बो',
				'कंसोल के दाएँ छोर पर बिजली के निशान वाला गोल बटन (लंबी स्क्रीन पर + के दाईं ओर)। पहली बार दबाने पर टर्बो चालू होता है (बटन का चेहरा चमक उठता है), दूसरी बार दबाने पर सुपर टर्बो (बटन पर बिजली के दो निशान दिखते हैं): स्पिन और जीत की प्रस्तुति छोटी होती है। तीसरी बार दबाने पर बंद होता है।',
			],
			replay: [
				'फिर से चलाएँ',
				'केवल रीप्ले खत्म होने पर उपलब्ध: उसी राउंड को एक बार फिर चलाता है।',
			],
		},
		skipNote: 'जब बड़ी जीत गिनी जा रही हो, कहीं भी टैप करने से सीधे अंतिम राशि दिखती है।',
		modesTitle: 'मोड के अनुसार RTP और अधिकतम जीत',
		modesHead: ['मोड', 'प्रवेश का तरीका', 'RTP', 'अधिकतम जीत'],
		baseGame: 'बेस गेम',
		everySpin: 'हर स्पिन',
		buyFor: (cost) => `${cost}× दांव पर खरीदें`,
		perSpin: (cost) => `हर स्पिन, ${cost}× दांव`,
		maxWinCell: (maxWin) => `${maxWin}× दांव`,
		modesNote:
			'अधिकतम जीत बेस दांव का गुणक है, किसी फ़ीचर की प्रवेश लागत का नहीं। सीमा से ऊपर की जीत का भुगतान सीमा जितनी राशि का होता है।',
		wildTitle: 'वाइल्ड',
		scatterTitle: 'स्कैटर और फ्री स्पिन',
		noLimit:
			'जीते जा सकने वाले फ्री स्पिन की संख्या की कोई सीमा नहीं है। फ़ीचर तब समाप्त होता है जब उसके फ्री स्पिन खत्म हो जाएँ या अधिकतम जीत तक पहुँच जाए।',
		entryTitle: 'फ़ीचर में प्रवेश',
		entry: (v) =>
			`स्कैटर का इंतज़ार करने के बजाय, हर फ़ीचर को ${v.buyName} बटन से ऊपर की तालिका में दी गई लागत पर सीधे खरीदा जा सकता है। हर मोड का RTP भी वहीं उसकी लागत के साथ दिया गया है; सभी मोड में यह ${v.rtpLow} से ${v.rtpHigh} तक है।`,
		maxTitle: 'अधिकतम जीत',
		max: (v) =>
			`अधिकतम भुगतान हर मोड में बेस दांव के ${v.maxWin}× तक सीमित है। सीमा पहुँचते ही राउंड तुरंत समाप्त हो जाता है और अधिकतम जीत दी जाती है।`,
		foot: 'खराबी होने पर सभी भुगतान और खेल रद्द हो जाते हैं। स्थिर इंटरनेट कनेक्शन आवश्यक है। कनेक्शन टूटने पर अधूरे राउंड पूरे करने के लिए खेल को फिर से लोड करें। अपेक्षित रिटर्न बहुत सारे खेलों के आधार पर गणना किया जाता है। खेल का प्रदर्शन किसी भौतिक उपकरण का प्रतिनिधित्व नहीं करता और केवल उदाहरण के लिए है। जीत का निपटान वेब ब्राउज़र की घटनाओं से नहीं, बल्कि रिमोट गेम सर्वर (Remote Game Server) से प्राप्त राशि के अनुसार होता है।',
		payTableTitle: plate('PAYTABLE'),
		ptNote: (lines) =>
			`भुगतान बेस दांव के गुणक के रूप में दिखाए गए हैं। लाइन जीत ${lines} स्थिर पेलाइन पर बाएँ से दाएँ भुगतान करती है।`,
		ptLinesTitle: (n) => `${n} पेलाइन`,
		ptLinesNote: (n) => `सभी ${n} लाइनें हमेशा सक्रिय रहती हैं। जीत रील 1 से बाएँ से दाएँ भुगतान करती है।`,
	}),
};

export const commonText = (lang: RulesLang, T: Terms, social: boolean): CommonText =>
	lang === 'en' || social ? english(T, social) : TEXT[lang]();
