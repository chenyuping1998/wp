import { stateUrlDerived } from 'state-shared';

import type { socialTerms } from './socialTerms';

/**
 * The rules page's controls guide (ui/ModalGameRules.svelte), in every language the UI ships. 2026-12-09: the
 * bet bar was re-laid out in Sumo Monkey / Hairpin Heat v14's arrangement (ui/MummyBar.svelte +
 * mummyBarGeometry.ts), so the guide is rewritten for it, and — as Hairpin v14's is — written in the player's
 * language (the rest of this game's rules page is still English: see the handoff).
 *
 *   landscape  BUY BONUS sign | console: menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
 *   portrait   WIN / menu · Auto Spin · − · Spin · + · Turbo · BUY BONUS sign / BALANCE · BET
 *
 * Each text says what the control looks like (its shape and mark, never its colour: the bar's placeholder kit
 * will be repainted), where it sits in landscape and, in brackets, where it sits on tall screens. Texts may carry
 * {buy} {balance} {win} {bet} {start} {info} {paytable} {settings} {min} {max} {fg} {sfg} {free} {extra}, filled by
 * ModalGameRules with the bar's own labels in that language, the autoplay range and the feature names (which
 * stay in English everywhere, as on the intro cards).
 *
 * English is built from socialTerms, so social play keeps its vetted wording; social play is English-only
 * (stateUrlDerived.lang() returns 'en' there). The non-English texts are adapted from Hairpin Heat v14's
 * reviewed translations; the game-specific sentences (Turbo 2, chains, the High-Roller Chips; Hypno's text adapted for Fishnet Fatale
 * 12-13) are NOT yet reviewed by a native speaker.
 */

type Terms = ReturnType<typeof socialTerms>;

export const CONTROL_LANGS = ['ar', 'de', 'es', 'fr', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh', 'fi', 'hi'] as const;
export type ControlsLang = (typeof CONTROL_LANGS)[number] | 'en';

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
/** the order they sit on the bar in landscape; BET before − / + so the stepper's text can say "that plate" */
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

export type ControlsText = {
	dir?: 'rtl';
	title: string;
	note: string;
	controls: Record<ControlKey, readonly [name: string, text: string]>;
};

const english = (T: Terms, social: boolean): ControlsText => ({
	title: 'Controls',
	note: 'Where a win presentation is playing, tapping anywhere skips to the end of it. Esc closes the menu and Auto Spin panels.',
	controls: {
		buy: [
			T.buyBonusName,
			`The upright sign at the left end of the bar, standing beside the console, with {buy} written on it (on tall screens, at the right end of the button row). Opens the feature menu, where {fg} or {sfg} can be ${T.bought} outright for the stated multiple of your ${T.bet}; the amount is shown before you confirm, and the ${T.bet} can still be changed in that menu. It is dimmed while a round is playing and hidden during {free}. While {extra} is on, the sign shows ON instead, and pressing it turns {extra} off.`,
		],
		menu: [
			'Menu',
			'The round button with three bars at the left end of the console (on tall screens, the first button in the row). Opens a panel with {info}, {paytable} and {settings}, and two volume sliders. While the panel is open the button shows an X: press it again, press anywhere else or press Esc to close it.',
		],
		info: ['Info', 'Opens these game rules.'],
		paytable: [T.payTableLabel, `Lists every symbol and what each count of it ${T.pays}.`],
		settings: ['Settings', 'Opens the volume controls: master volume, music and sound effects, each set separately.'],
		sound: [
			'Sound and music',
			'The two sliders in the menu panel: the speaker sets the sound effects, the note the music. Drag a slider all the way to the left to silence it.',
		],
		readout: [
			'Balance and win',
			'Two labelled plates right of the menu button: first {balance}, then {win} (on tall screens, the {win} plate sits centred above the buttons and {balance} at the bottom left). {balance} shows what you have. The {win} plate is always shown: when a round wins, the amount counts up as each chain and multiplier lands and the plate lights up; it goes back to zero when the next round starts.',
		],
		amount: [
			social ? 'Amount' : 'Bet amount',
			`The plate labelled {bet} between the − and + buttons (on tall screens, at the bottom right) shows the current ${T.bet}. Press it to open the ${T.betMenu} beside it and choose any level directly.`,
		],
		stepper: [
			'Decrease / increase',
			`The round − and + buttons either side of that plate (on tall screens, either side of Spin) step the ${T.bet} down or up one level per press, through the available ${T.betLevels}. They are hidden during {free}.`,
		],
		spin: [
			'Spin',
			`The large round button right of the + button (on tall screens, in the middle of the button row). Starts a round for the current ${T.bet}; the space bar does the same. Its arrows turn while the board is moving — press it again then to play the rest of the round at Turbo speed.`,
		],
		auto: [
			'Auto Spin',
			'The round button with the circular arrow and a play mark, right of Spin (on tall screens, between the menu button and −). Opens a panel to choose how many rounds to play automatically, from {min} up to {max} or unlimited (∞); pick a number, then press {start} or Spin. While it runs, its face dims and Spin counts down the rounds left. Press Auto Spin or Spin again to stop.',
		],
		turbo: [
			'Turbo',
			"The round button with the lightning bolt at the right end of the console (on tall screens, right of the + button). Press once for Turbo (its face darkens behind one bolt): quicker drops and win presentations. Press again for Turbo 2 (two bolts): the board drops quicker still and each chain step is shorter. A third press turns turbo off. The High-Roller Chips are always shown at a readable speed.",
		],
	},
});

const TEXT: Record<Exclude<ControlsLang, 'en'>, ControlsText> = {
	de: {
		title: 'Bedienung',
		note: 'Während eine Gewinnanimation läuft, springt ein Tippen an eine beliebige Stelle zu ihrem Ende. Esc schließt das Menü- und das Autospin-Feld.',
		controls: {
			buy: [
				'Bonus kaufen',
				'Das aufrechte Schild am linken Ende der Leiste, neben der Konsole, mit der Aufschrift {buy} (im Hochformat am rechten Ende der Tastenreihe). Öffnet das Feature-Menü, in dem {fg} oder {sfg} direkt zum angegebenen Vielfachen Ihres Einsatzes gekauft werden können; der Betrag wird vor der Bestätigung angezeigt, und der Einsatz lässt sich in diesem Menü noch ändern. Während einer Runde ist es abgeblendet, während der {free} ausgeblendet. Solange der Modus {extra} eingeschaltet ist, zeigt das Schild ON; ein Druck darauf schaltet den Modus {extra} aus.',
			],
			menu: [
				'Menü',
				'Die runde Taste mit drei Balken am linken Ende der Konsole (im Hochformat die erste Taste der Reihe). Öffnet ein Feld mit {info}, {paytable} und {settings} sowie zwei Lautstärkereglern. Solange es offen ist, zeigt die Taste ein X: erneut drücken, irgendwo anders drücken oder Esc schließt es.',
			],
			info: ['Info', 'Öffnet diese Spielregeln.'],
			paytable: ['Gewinntabelle', 'Listet jedes Symbol und seinen Gewinn für jede Anzahl.'],
			settings: ['Einstellungen', 'Öffnet die Lautstärkeregler: Gesamtlautstärke, Musik und Soundeffekte, jeweils separat einstellbar.'],
			sound: [
				'Ton und Musik',
				'Die zwei Regler im Menüfeld: der Lautsprecher regelt die Soundeffekte, die Note die Musik. Ganz nach links geschoben ist der Ton aus.',
			],
			readout: [
				'Guthaben und Gewinn',
				'Die zwei beschrifteten Anzeigefelder rechts neben der Menütaste: erst {balance}, dann {win} (im Hochformat steht {win} mittig über den Tasten, {balance} unten links). {balance} zeigt Ihr Guthaben. Das Feld {win} ist immer zu sehen: Gewinnt eine Runde, zählt der Betrag mit jeder Kette und jedem Multiplikator hoch und das Feld leuchtet auf; mit Beginn der nächsten Runde steht es wieder auf null.',
			],
			amount: [
				'Einsatzbetrag',
				'Das Feld mit der Aufschrift {bet} zwischen den Tasten − und + (im Hochformat unten rechts) zeigt den aktuellen Einsatz. Drücken Sie darauf, um das Einsatzmenü daneben zu öffnen und direkt eine Stufe zu wählen.',
			],
			stepper: [
				'Verringern / Erhöhen',
				'Die runden Tasten − und + links und rechts dieses Felds (im Hochformat links und rechts von Drehen) senken oder erhöhen den Einsatz um eine Stufe pro Druck. Während der {free} sind sie ausgeblendet.',
			],
			spin: [
				'Drehen',
				'Die große runde Taste rechts neben der Taste + (im Hochformat in der Mitte der Tastenreihe). Startet eine Runde mit dem aktuellen Einsatz; die Leertaste bewirkt dasselbe. Während sich das Spielfeld bewegt, drehen sich ihre Pfeile – ein erneuter Druck spielt den Rest der Runde dann im Turbotempo.',
			],
			auto: [
				'Autospin',
				'Die runde Taste mit Kreispfeil und Abspielzeichen rechts neben Drehen (im Hochformat zwischen der Menütaste und −). Öffnet ein Feld, in dem Sie wählen, wie viele Runden automatisch gespielt werden: von {min} bis {max} oder unbegrenzt (∞); Anzahl wählen, dann {start} oder Drehen drücken. Während des Laufs wird ihre Fläche gedämpft und Drehen zählt die restlichen Runden herunter. Autospin oder Drehen erneut drücken beendet ihn.',
			],
			turbo: [
				'Turbo',
				'Die runde Taste mit dem Blitz am rechten Ende der Konsole (im Hochformat rechts neben +). Ein Druck schaltet Turbo ein (die Fläche wird dunkel, darauf ein Blitz): schnelleres Fallen und kürzere Gewinnanimationen. Ein zweiter Druck schaltet Turbo 2 ein (zwei Blitze): Das Spielfeld fällt noch schneller und jeder Kettenschritt ist kürzer. Ein dritter Druck schaltet Turbo aus. Die High-Roller-Chips werden immer in lesbarem Tempo gezeigt.',
			],
		},
	},
	es: {
		title: 'Controles',
		note: 'Mientras se muestra una ganancia, tocar en cualquier lugar salta a su final. Esc cierra los paneles del menú y del giro automático.',
		controls: {
			buy: [
				'Comprar bono',
				'El cartel vertical del extremo izquierdo de la barra, junto a la consola, con {buy} escrito (en pantallas verticales, en el extremo derecho de la fila de botones). Abre el menú de funciones, donde {fg} o {sfg} pueden comprarse directamente por el múltiplo indicado de tu apuesta; el importe se muestra antes de confirmar y la apuesta aún puede cambiarse en ese menú. Se atenúa mientras se juega una ronda y se oculta durante los {free}. Mientras el modo {extra} está activado, el cartel muestra ON y al pulsarlo se desactiva el modo {extra}.',
			],
			menu: [
				'Menú',
				'El botón redondo con tres barras en el extremo izquierdo de la consola (en pantallas verticales, el primer botón de la fila). Abre un panel con {info}, {paytable} y {settings}, y dos controles de volumen. Mientras está abierto, el botón muestra una X: púlsalo de nuevo, pulsa en cualquier otro lugar o pulsa Esc para cerrarlo.',
			],
			info: ['Info', 'Abre estas reglas del juego.'],
			paytable: ['Tabla de pagos', 'Muestra cada símbolo y lo que paga según la cantidad.'],
			settings: ['Ajustes', 'Abre los controles de volumen: volumen general, música y efectos de sonido, cada uno por separado.'],
			sound: [
				'Sonido y música',
				'Los dos controles deslizantes del panel del menú: el altavoz ajusta los efectos de sonido y la nota, la música. Arrastra uno del todo a la izquierda para silenciarlo.',
			],
			readout: [
				'Saldo y ganancia',
				'Las dos placas rotuladas a la derecha del botón de menú: primero {balance}, luego {win} (en pantallas verticales, {win} va centrada sobre los botones y {balance}, abajo a la izquierda). {balance} muestra lo que tienes. La placa {win} siempre está visible: cuando una ronda gana, el importe sube con cada cadena y cada multiplicador y la placa se ilumina; vuelve a cero al empezar la siguiente ronda.',
			],
			amount: [
				'Importe de la apuesta',
				'La placa rotulada {bet} entre los botones − y + (en pantallas verticales, abajo a la derecha) muestra la apuesta actual. Púlsala para abrir el menú de apuestas a su lado y elegir cualquier nivel directamente.',
			],
			stepper: [
				'Bajar / subir',
				'Los botones redondos − y + a ambos lados de esa placa (en pantallas verticales, a ambos lados de Girar) bajan o suben la apuesta un nivel por pulsación. Se ocultan durante los {free}.',
			],
			spin: [
				'Girar',
				'El botón redondo grande a la derecha del botón + (en pantallas verticales, en el centro de la fila de botones). Inicia una ronda con la apuesta actual; la barra espaciadora hace lo mismo. Sus flechas giran mientras el tablero se mueve: púlsalo entonces de nuevo para jugar el resto de la ronda a velocidad Turbo.',
			],
			auto: [
				'Giro automático',
				'El botón redondo con la flecha circular y el signo de reproducir, a la derecha de Girar (en pantallas verticales, entre el botón de menú y −). Abre un panel para elegir cuántas rondas jugar automáticamente, de {min} a {max} o sin límite (∞); elige un número y pulsa {start} o Girar. Mientras funciona, su cara se atenúa y Girar cuenta las rondas restantes. Pulsa Giro automático o Girar de nuevo para detenerlo.',
			],
			turbo: [
				'Turbo',
				'El botón redondo con el rayo en el extremo derecho de la consola (en pantallas verticales, a la derecha de +). Una pulsación activa Turbo (su cara se oscurece tras un rayo): caídas y presentaciones de ganancias más rápidas. Otra pulsación activa Turbo 2 (dos rayos): el tablero cae aún más rápido y cada paso de la cadena es más corto. Una tercera pulsación lo desactiva. Las fichas High-Roller siempre se muestran a una velocidad legible.',
			],
		},
	},
	fr: {
		title: 'Commandes',
		note: 'Pendant une présentation de gain, toucher n’importe où passe directement à la fin. Échap ferme les panneaux du menu et du jeu automatique.',
		controls: {
			buy: [
				'Acheter bonus',
				'Le panneau vertical à l’extrémité gauche de la barre, à côté de la console, portant l’inscription {buy} (sur écran vertical, au bout droit de la rangée de boutons). Ouvre le menu des fonctions, où {fg} ou {sfg} peuvent être achetés directement pour le multiple indiqué de votre mise ; le montant est affiché avant la confirmation et la mise peut encore être modifiée dans ce menu. Il est atténué pendant une partie et masqué pendant les {free}. Tant que le mode {extra} est activé, le panneau affiche ON et un appui dessus désactive le mode {extra}.',
			],
			menu: [
				'Menu',
				'Le bouton rond à trois barres à l’extrémité gauche de la console (sur écran vertical, le premier bouton de la rangée). Ouvre un panneau avec {info}, {paytable} et {settings}, ainsi que deux curseurs de volume. Tant qu’il est ouvert, le bouton affiche un X : appuyez de nouveau, appuyez ailleurs ou appuyez sur Échap pour le fermer.',
			],
			info: ['Info', 'Ouvre ces règles du jeu.'],
			paytable: ['Table des gains', 'Liste chaque symbole et ce qu’il paie selon le nombre obtenu.'],
			settings: ['Paramètres', 'Ouvre les réglages de volume : volume général, musique et effets sonores, chacun séparément.'],
			sound: [
				'Son et musique',
				'Les deux curseurs du panneau du menu : le haut-parleur règle les effets sonores, la note la musique. Faites glisser un curseur tout à gauche pour le couper.',
			],
			readout: [
				'Solde et gain',
				'Les deux plaques titrées à droite du bouton de menu : d’abord {balance}, puis {win} (sur écran vertical, {win} est centrée au-dessus des boutons et {balance} en bas à gauche). {balance} indique ce dont vous disposez. La plaque {win} est toujours affichée : quand une partie gagne, le montant augmente à chaque chaîne et à chaque multiplicateur et la plaque s’allume ; elle revient à zéro au début de la partie suivante.',
			],
			amount: [
				'Montant de la mise',
				'La plaque titrée {bet} entre les boutons − et + (sur écran vertical, en bas à droite) affiche la mise actuelle. Appuyez dessus pour ouvrir le menu des mises à côté et choisir directement un niveau.',
			],
			stepper: [
				'Diminuer / augmenter',
				'Les boutons ronds − et + de part et d’autre de cette plaque (sur écran vertical, de part et d’autre de Lancer) baissent ou augmentent la mise d’un niveau par appui. Ils sont masqués pendant les {free}.',
			],
			spin: [
				'Lancer',
				'Le grand bouton rond à droite du bouton + (sur écran vertical, au milieu de la rangée de boutons). Lance une partie avec la mise actuelle ; la barre d’espace fait de même. Ses flèches tournent pendant que la grille bouge : appuyez alors de nouveau pour jouer la fin de la partie en vitesse Turbo.',
			],
			auto: [
				'Jeu automatique',
				'Le bouton rond à flèche circulaire et signe lecture, à droite de Lancer (sur écran vertical, entre le bouton de menu et −). Ouvre un panneau pour choisir combien de parties jouer automatiquement, de {min} à {max} ou sans limite (∞) ; choisissez un nombre, puis appuyez sur {start} ou Lancer. Pendant la série, sa face s’assombrit et Lancer décompte les parties restantes. Appuyez de nouveau sur Jeu automatique ou Lancer pour l’arrêter.',
			],
			turbo: [
				'Turbo',
				'Le bouton rond à l’éclair à l’extrémité droite de la console (sur écran vertical, à droite de +). Un appui active Turbo (sa face s’assombrit derrière un éclair) : chutes et présentations de gains plus rapides. Un deuxième appui active Turbo 2 (deux éclairs) : la grille tombe encore plus vite et chaque étape de chaîne est plus courte. Un troisième appui désactive le turbo. Les jetons High-Roller restent toujours affichés à une vitesse lisible.',
			],
		},
	},
	pt: {
		title: 'Controles',
		note: 'Durante uma apresentação de ganho, tocar em qualquer lugar pula para o final dela. Esc fecha os painéis do menu e do giro automático.',
		controls: {
			buy: [
				'Comprar bônus',
				'A placa vertical na ponta esquerda da barra, ao lado do console, com {buy} escrito (em telas verticais, na ponta direita da fileira de botões). Abre o menu de recursos, onde {fg} ou {sfg} podem ser comprados diretamente pelo múltiplo indicado da sua aposta; o valor é mostrado antes de confirmar e a aposta ainda pode ser alterada nesse menu. Fica esmaecida durante uma rodada e oculta durante as {free}. Enquanto o modo {extra} está ligado, a placa mostra ON e tocar nela desliga o modo {extra}.',
			],
			menu: [
				'Menu',
				'O botão redondo com três barras na ponta esquerda do console (em telas verticais, o primeiro botão da fileira). Abre um painel com {info}, {paytable} e {settings}, e dois controles de volume. Enquanto ele está aberto, o botão mostra um X: pressione-o de novo, pressione em qualquer outro lugar ou pressione Esc para fechá-lo.',
			],
			info: ['Info', 'Abre estas regras do jogo.'],
			paytable: ['Tabela de pagamentos', 'Lista cada símbolo e quanto ele paga para cada quantidade.'],
			settings: ['Configurações', 'Abre os controles de volume: volume geral, música e efeitos sonoros, cada um separadamente.'],
			sound: [
				'Som e música',
				'Os dois controles deslizantes do painel do menu: o alto-falante ajusta os efeitos sonoros e a nota, a música. Arraste um deles todo para a esquerda para silenciá-lo.',
			],
			readout: [
				'Saldo e ganho',
				'As duas placas identificadas à direita do botão de menu: primeiro {balance}, depois {win} (em telas verticais, {win} fica centralizada acima dos botões e {balance} embaixo à esquerda). {balance} mostra o que você tem. A placa {win} está sempre visível: quando uma rodada ganha, o valor sobe a cada cadeia e a cada multiplicador e a placa se acende; ela volta a zero quando a próxima rodada começa.',
			],
			amount: [
				'Valor da aposta',
				'A placa identificada como {bet} entre os botões − e + (em telas verticais, embaixo à direita) mostra a aposta atual. Pressione-a para abrir o menu de apostas ao lado e escolher qualquer nível diretamente.',
			],
			stepper: [
				'Diminuir / aumentar',
				'Os botões redondos − e + de cada lado dessa placa (em telas verticais, de cada lado de Girar) diminuem ou aumentam a aposta um nível por toque. Ficam ocultos durante as {free}.',
			],
			spin: [
				'Girar',
				'O botão redondo grande à direita do botão + (em telas verticais, no meio da fileira de botões). Inicia uma rodada com a aposta atual; a barra de espaço faz o mesmo. Suas setas giram enquanto o tabuleiro se move — pressione-o de novo nesse momento para jogar o resto da rodada na velocidade Turbo.',
			],
			auto: [
				'Giro automático',
				'O botão redondo com a seta circular e o sinal de play, à direita de Girar (em telas verticais, entre o botão de menu e −). Abre um painel para escolher quantas rodadas jogar automaticamente, de {min} a {max} ou sem limite (∞); escolha um número e pressione {start} ou Girar. Enquanto funciona, sua face escurece e Girar conta as rodadas restantes. Pressione Giro automático ou Girar de novo para parar.',
			],
			turbo: [
				'Turbo',
				'O botão redondo com o raio na ponta direita do console (em telas verticais, à direita de +). Um toque liga o Turbo (sua face escurece atrás de um raio): quedas e apresentações de ganhos mais rápidas. Outro toque liga o Turbo 2 (dois raios): o tabuleiro cai ainda mais rápido e cada etapa da cadeia é mais curta. Um terceiro toque desliga o turbo. As fichas High-Roller são sempre mostradas numa velocidade legível.',
			],
		},
	},
	pl: {
		title: 'Sterowanie',
		note: 'Podczas prezentacji wygranej dotknięcie dowolnego miejsca przechodzi do jej końca. Esc zamyka panel menu i panel Autospin.',
		controls: {
			buy: [
				'Kup bonus',
				'Pionowy szyld na lewym końcu paska, obok konsoli, z napisem {buy} (na ekranie pionowym na prawym końcu rzędu przycisków). Otwiera menu funkcji, w którym {fg} lub {sfg} można kupić bezpośrednio za podaną wielokrotność zakładu; kwota jest pokazywana przed potwierdzeniem, a zakład można jeszcze zmienić w tym menu. Podczas rundy jest przygaszony, a w trakcie DARMOWYCH OBROTÓW ukryty. Gdy tryb {extra} jest włączony, szyld pokazuje ON, a naciśnięcie go wyłącza tryb {extra}.',
			],
			menu: [
				'Menu',
				'Okrągły przycisk z trzema paskami na lewym końcu konsoli (na ekranie pionowym pierwszy przycisk w rzędzie). Otwiera panel z {info}, {paytable} i {settings} oraz dwoma suwakami głośności. Gdy panel jest otwarty, przycisk pokazuje X: naciśnij go ponownie, naciśnij w dowolnym innym miejscu lub naciśnij Esc, aby go zamknąć.',
			],
			info: ['Info', 'Otwiera te zasady gry.'],
			paytable: ['Tabela wypłat', 'Pokazuje każdy symbol i wypłatę za każdą ich liczbę.'],
			settings: ['Ustawienia', 'Otwiera regulację głośności: głośność ogólna, muzyka i efekty dźwiękowe, każda osobno.'],
			sound: [
				'Dźwięk i muzyka',
				'Dwa suwaki w panelu menu: głośnik ustawia efekty dźwiękowe, nuta muzykę. Przesuń suwak do końca w lewo, aby go wyciszyć.',
			],
			readout: [
				'Saldo i wygrana',
				'Dwie podpisane tabliczki na prawo od przycisku menu: najpierw {balance}, potem {win} (na ekranie pionowym {win} jest wyśrodkowana nad przyciskami, a {balance} na dole po lewej). {balance} pokazuje, ile masz. Tabliczka {win} jest zawsze widoczna: gdy runda wygrywa, kwota rośnie z każdym łańcuchem i mnożnikiem, a tabliczka się podświetla; na początku następnej rundy wraca do zera.',
			],
			amount: [
				'Kwota zakładu',
				'Tabliczka z napisem {bet} między przyciskami − i + (na ekranie pionowym na dole po prawej) pokazuje bieżący zakład. Naciśnij ją, aby otworzyć obok menu zakładów i wybrać dowolny poziom bezpośrednio.',
			],
			stepper: [
				'Zmniejsz / zwiększ',
				'Okrągłe przyciski − i + po obu stronach tej tabliczki (na ekranie pionowym po obu stronach przycisku Zakręć) zmniejszają lub zwiększają zakład o jeden poziom na naciśnięcie. W trakcie DARMOWYCH OBROTÓW są ukryte.',
			],
			spin: [
				'Zakręć',
				'Duży okrągły przycisk na prawo od przycisku + (na ekranie pionowym na środku rzędu przycisków). Rozpoczyna rundę za bieżący zakład; spacja działa tak samo. Jego strzałki obracają się, gdy plansza jest w ruchu — naciśnij go wtedy ponownie, aby rozegrać resztę rundy w tempie Turbo.',
			],
			auto: [
				'Autospin',
				'Okrągły przycisk z okrągłą strzałką i znakiem odtwarzania, na prawo od Zakręć (na ekranie pionowym między przyciskiem menu a −). Otwiera panel wyboru liczby rund rozgrywanych automatycznie: od {min} do {max} lub bez limitu (∞); wybierz liczbę, potem naciśnij {start} lub Zakręć. W trakcie jego tarcza jest przygaszona, a Zakręć odlicza pozostałe rundy. Naciśnij Autospin lub Zakręć ponownie, aby zatrzymać.',
			],
			turbo: [
				'Turbo',
				'Okrągły przycisk z błyskawicą na prawym końcu konsoli (na ekranie pionowym na prawo od +). Jedno naciśnięcie włącza Turbo (tarcza ciemnieje za jedną błyskawicą): szybsze opadanie i krótsze prezentacje wygranych. Drugie włącza Turbo 2 (dwie błyskawice): plansza opada jeszcze szybciej, a każdy krok łańcucha jest krótszy. Trzecie wyłącza turbo. Żetony High-Roller są zawsze pokazywane w czytelnym tempie.',
			],
		},
	},
	ru: {
		title: 'Управление',
		note: 'Во время показа выигрыша нажатие в любом месте сразу переходит к его концу. Esc закрывает панели меню и автовращения.',
		controls: {
			buy: [
				'Купить бонус',
				'Вертикальная вывеска на левом конце панели, рядом с консолью, с надписью {buy} (на вертикальном экране — на правом конце ряда кнопок). Открывает меню функций, где {fg} или {sfg} можно купить сразу за указанное кратное ставки; сумма показывается до подтверждения, а ставку ещё можно изменить в этом меню. Во время раунда она приглушена, во время БЕСПЛАТНЫХ ВРАЩЕНИЙ скрыта. Пока включён режим {extra}, на вывеске горит ON, а нажатие на неё выключает режим {extra}.',
			],
			menu: [
				'Меню',
				'Круглая кнопка с тремя полосками на левом конце консоли (на вертикальном экране — первая кнопка ряда). Открывает панель с пунктами {info}, {paytable} и {settings} и двумя ползунками громкости. Пока панель открыта, на кнопке крестик: нажмите её снова, нажмите в любом другом месте или нажмите Esc, чтобы закрыть.',
			],
			info: ['Инфо', 'Открывает эти правила игры.'],
			paytable: ['Таблица выплат', 'Показывает каждый символ и выплату за каждое их количество.'],
			settings: ['Настройки', 'Открывает регулировку громкости: общая громкость, музыка и звуковые эффекты, каждая отдельно.'],
			sound: [
				'Звук и музыка',
				'Два ползунка в панели меню: динамик регулирует звуковые эффекты, нота — музыку. Сдвиньте ползунок до упора влево, чтобы выключить звук.',
			],
			readout: [
				'Баланс и выигрыш',
				'Две подписанные таблички справа от кнопки меню: сначала {balance}, затем {win} (на вертикальном экране {win} стоит по центру над кнопками, {balance} — внизу слева). {balance} показывает, сколько у вас есть. Табличка {win} видна всегда: когда раунд выигрывает, сумма растёт с каждой цепочкой и каждым множителем, а табличка подсвечивается; с началом следующего раунда она снова на нуле.',
			],
			amount: [
				'Размер ставки',
				'Табличка с надписью {bet} между кнопками − и + (на вертикальном экране — внизу справа) показывает текущую ставку. Нажмите на неё, чтобы открыть рядом меню ставок и сразу выбрать любой уровень.',
			],
			stepper: [
				'Уменьшить / увеличить',
				'Круглые кнопки − и + по обе стороны этой таблички (на вертикальном экране — по обе стороны от кнопки вращения) уменьшают или увеличивают ставку на один уровень за нажатие. Во время БЕСПЛАТНЫХ ВРАЩЕНИЙ они скрыты.',
			],
			spin: [
				'Вращение',
				'Большая круглая кнопка справа от кнопки + (на вертикальном экране — в середине ряда кнопок). Запускает раунд с текущей ставкой; клавиша пробела делает то же самое. Пока поле движется, её стрелки вращаются — нажмите её снова, чтобы доиграть раунд в режиме Турбо.',
			],
			auto: [
				'Автовращение',
				'Круглая кнопка с круговой стрелкой и значком воспроизведения, справа от кнопки вращения (на вертикальном экране — между кнопкой меню и −). Открывает панель выбора числа раундов для автоигры: от {min} до {max} или без ограничения (∞); выберите число, затем нажмите {start} или кнопку вращения. Пока автоигра идёт, кнопка приглушена, а кнопка вращения отсчитывает оставшиеся раунды. Нажмите автовращение или вращение снова, чтобы остановить.',
			],
			turbo: [
				'Турбо',
				'Круглая кнопка с молнией на правом конце консоли (на вертикальном экране — справа от +). Одно нажатие включает Турбо (кнопка темнеет, на ней одна молния): более быстрое падение и показ выигрышей. Второе включает Турбо 2 (две молнии): поле падает ещё быстрее, а каждый шаг цепочки короче. Третье выключает турбо. Фишки High-Roller всегда показываются в читаемом темпе.',
			],
		},
	},
	tr: {
		title: 'Kontroller',
		note: 'Bir kazanç gösterimi oynarken herhangi bir yere dokunmak doğrudan sonuna geçer. Esc, menü ve otomatik döndürme panellerini kapatır.',
		controls: {
			buy: [
				'Bonus satın al',
				'Çubuğun sol ucunda, konsolun yanında duran ve üzerinde {buy} yazan dik tabela (dikey ekranlarda düğme sırasının sağ ucunda). Özellik menüsünü açar; burada {fg} veya {sfg}, bahsinizin belirtilen katı karşılığında doğrudan satın alınabilir; tutar onaydan önce gösterilir ve bahis o menüde hâlâ değiştirilebilir. Bir tur oynanırken soluklaşır, {free} sırasında gizlenir. {extra} modu açıkken tabelada ON yazar ve tabelaya basmak {extra} modunu kapatır.',
			],
			menu: [
				'Menü',
				'Konsolun sol ucundaki üç çizgili yuvarlak düğme (dikey ekranlarda sıranın ilk düğmesi). {info}, {paytable} ve {settings} ile iki ses kaydırıcısı içeren bir panel açar. Panel açıkken düğmede X görünür: kapatmak için yeniden basın, başka bir yere basın veya Esc tuşuna basın.',
			],
			info: ['Bilgi', 'Bu oyun kurallarını açar.'],
			paytable: ['Ödeme tablosu', 'Her sembolü ve her adet için ne ödediğini listeler.'],
			settings: ['Ayarlar', 'Ses ayarlarını açar: genel ses, müzik ve ses efektleri, her biri ayrı ayrı.'],
			sound: [
				'Ses ve müzik',
				'Menü panelindeki iki kaydırıcı: hoparlör ses efektlerini, nota müziği ayarlar. Sesi kapatmak için kaydırıcıyı en sola sürükleyin.',
			],
			readout: [
				'Bakiye ve kazanç',
				'Menü düğmesinin sağındaki iki etiketli plaka: önce {balance}, sonra {win} (dikey ekranlarda {win} düğmelerin üstünde ortada, {balance} sol altta). {balance} elinizdekini gösterir. {win} plakası her zaman görünür: bir tur kazandığında tutar her zincir ve çarpanla artar ve plaka aydınlanır; sonraki tur başlayınca sıfıra döner.',
			],
			amount: [
				'Bahis tutarı',
				'− ve + düğmeleri arasındaki {bet} etiketli plaka (dikey ekranlarda sağ altta) geçerli bahsi gösterir. Yanında bahis menüsünü açıp doğrudan bir seviye seçmek için ona basın.',
			],
			stepper: [
				'Azalt / artır',
				'Bu plakanın iki yanındaki yuvarlak − ve + düğmeleri (dikey ekranlarda Döndür’ün iki yanında) her basışta bahsi bir seviye azaltır veya artırır. {free} sırasında gizlenirler.',
			],
			spin: [
				'Döndür',
				'+ düğmesinin sağındaki büyük yuvarlak düğme (dikey ekranlarda düğme sırasının ortasında). Geçerli bahisle bir tur başlatır; boşluk tuşu da aynısını yapar. Oyun alanı hareket ederken okları döner — o sırada yeniden basarsanız turun kalanı Turbo hızında oynanır.',
			],
			auto: [
				'Otomatik döndürme',
				'Döndür’ün sağındaki, dairesel ok ve oynat işaretli yuvarlak düğme (dikey ekranlarda menü düğmesi ile − arasında). Kaç turun otomatik oynanacağını seçtiğiniz bir panel açar: {min} ile {max} arası veya sınırsız (∞); bir sayı seçin, ardından {start} veya Döndür’e basın. Çalışırken yüzü soluklaşır ve Döndür kalan turları geri sayar. Durdurmak için Otomatik döndürme veya Döndür’e yeniden basın.',
			],
			turbo: [
				'Turbo',
				'Konsolun sağ ucundaki şimşekli yuvarlak düğme (dikey ekranlarda +’nın sağında). Bir basış Turbo’yu açar (yüzü bir şimşeğin arkasında kararır): daha hızlı düşüşler ve kazanç gösterimleri. İkinci basış Turbo 2’yi açar (iki şimşek): oyun alanı daha da hızlı düşer ve her zincir adımı daha kısadır. Üçüncü basış turboyu kapatır. High-Roller fişleri her zaman okunabilir bir hızda gösterilir.',
			],
		},
	},
	fi: {
		title: 'Ohjaimet',
		note: 'Voittoesityksen aikana napautus mihin tahansa siirtyy suoraan sen loppuun. Esc sulkee valikko- ja automaattipyörityspaneelit.',
		controls: {
			buy: [
				'Osta bonus',
				'Pystykyltti palkin vasemmassa päässä konsolin vieressä, siinä teksti {buy} (pystynäytöllä painikerivin oikeassa päässä). Avaa ominaisuusvalikon, josta {fg} tai {sfg} voidaan ostaa suoraan ilmoitetulla panoksen kerrannaisella; summa näytetään ennen vahvistusta, ja panosta voi vielä muuttaa siinä valikossa. Se on himmennetty kierroksen aikana ja piilotettu ILMAISKIERROSTEN aikana. Kun {extra}-tila on päällä, kyltissä lukee ON, ja sen painaminen kytkee {extra}-tilan pois.',
			],
			menu: [
				'Valikko',
				'Pyöreä kolmen viivan painike konsolin vasemmassa päässä (pystynäytöllä rivin ensimmäinen painike). Avaa paneelin, jossa ovat {info}, {paytable} ja {settings} sekä kaksi äänenvoimakkuuden liukusäädintä. Kun paneeli on auki, painikkeessa näkyy X: sulje se painamalla sitä uudelleen, painamalla muualla tai painamalla Esc.',
			],
			info: ['Info', 'Avaa nämä pelisäännöt.'],
			paytable: ['Voittotaulukko', 'Näyttää jokaisen symbolin ja sen voiton kullekin määrälle.'],
			settings: ['Asetukset', 'Avaa äänenvoimakkuuden säädöt: kokonaisäänenvoimakkuus, musiikki ja äänitehosteet, kukin erikseen.'],
			sound: [
				'Äänet ja musiikki',
				'Valikkopaneelin kaksi liukusäädintä: kaiutin säätää äänitehosteita, nuotti musiikkia. Vedä säädin kokonaan vasemmalle mykistääksesi sen.',
			],
			readout: [
				'Saldo ja voitto',
				'Kaksi nimettyä kylttiä valikkopainikkeen oikealla puolella: ensin {balance}, sitten {win} (pystynäytöllä {win} on keskellä painikkeiden yläpuolella ja {balance} vasemmalla alhaalla). {balance} näyttää, mitä sinulla on. Kyltti {win} näkyy aina: kun kierros voittaa, summa kasvaa jokaisen ketjun ja kertoimen myötä ja kyltti syttyy; se palaa nollaan seuraavan kierroksen alkaessa.',
			],
			amount: [
				'Panoksen määrä',
				'Kyltti {bet} painikkeiden − ja + välissä (pystynäytöllä oikealla alhaalla) näyttää nykyisen panoksen. Paina sitä avataksesi panosvalikon sen viereen ja valitaksesi minkä tahansa tason suoraan.',
			],
			stepper: [
				'Pienennä / suurenna',
				'Pyöreät painikkeet − ja + kyltin molemmin puolin (pystynäytöllä Pyöritä-painikkeen molemmin puolin) pienentävät tai suurentavat panosta yhden tason painallusta kohden. Ne ovat piilossa ILMAISKIERROSTEN aikana.',
			],
			spin: [
				'Pyöritä',
				'Suuri pyöreä painike +-painikkeen oikealla puolella (pystynäytöllä painikerivin keskellä). Aloittaa kierroksen nykyisellä panoksella; välilyöntinäppäin tekee saman. Sen nuolet pyörivät pelialueen liikkuessa — paina sitä silloin uudelleen pelataksesi loput kierroksesta Turbo-nopeudella.',
			],
			auto: [
				'Automaattipyöritys',
				'Pyöreä painike, jossa on pyöreä nuoli ja toistomerkki, Pyöritä-painikkeen oikealla puolella (pystynäytöllä valikkopainikkeen ja −:n välissä). Avaa paneelin, jossa valitaan automaattisesti pelattavien kierrosten määrä: {min}–{max} tai rajaton (∞); valitse määrä ja paina {start} tai Pyöritä. Sen ollessa käynnissä painike himmenee ja Pyöritä laskee jäljellä olevat kierrokset. Pysäytä painamalla Automaattipyöritys- tai Pyöritä-painiketta uudelleen.',
			],
			turbo: [
				'Turbo',
				'Pyöreä salamapainike konsolin oikeassa päässä (pystynäytöllä +-painikkeen oikealla puolella). Yksi painallus kytkee Turbon päälle (painike tummuu yhden salaman taakse): nopeammat pudotukset ja voittoesitykset. Toinen painallus kytkee Turbo 2:n (kaksi salamaa): pelialue putoaa vielä nopeammin ja jokainen ketjun vaihe on lyhyempi. Kolmas painallus kytkee turbon pois. High-Roller-pelimerkit näytetään aina luettavalla nopeudella.',
			],
		},
	},
	id: {
		title: 'Kontrol',
		note: 'Saat tampilan kemenangan berlangsung, mengetuk di mana saja langsung melompat ke akhirnya. Esc menutup panel menu dan Putar otomatis.',
		controls: {
			buy: [
				'Beli bonus',
				'Papan tegak di ujung kiri bilah, di samping konsol, bertuliskan {buy} (di layar tegak, di ujung kanan baris tombol). Membuka menu fitur, tempat {fg} atau {sfg} dapat dibeli langsung seharga kelipatan taruhan Anda yang tertera; jumlahnya ditampilkan sebelum Anda mengonfirmasi, dan taruhan masih dapat diubah di menu itu. Papan ini diredupkan selama ronde berlangsung dan disembunyikan selama {free}. Selama mode {extra} aktif, papan menampilkan ON dan menekannya akan mematikan mode {extra}.',
			],
			menu: [
				'Menu',
				'Tombol bulat bergaris tiga di ujung kiri konsol (di layar tegak, tombol pertama di baris). Membuka panel berisi {info}, {paytable} dan {settings}, serta dua penggeser volume. Selama panel terbuka, tombol menampilkan X: tekan lagi, tekan di tempat lain, atau tekan Esc untuk menutupnya.',
			],
			info: ['Info', 'Membuka aturan permainan ini.'],
			paytable: ['Tabel pembayaran', 'Menampilkan setiap simbol dan pembayarannya untuk setiap jumlah.'],
			settings: ['Pengaturan', 'Membuka kontrol volume: volume utama, musik, dan efek suara, masing-masing terpisah.'],
			sound: [
				'Suara dan musik',
				'Dua penggeser di panel menu: pengeras suara mengatur efek suara, not mengatur musik. Geser sampai ujung kiri untuk membisukannya.',
			],
			readout: [
				'Saldo dan kemenangan',
				'Dua papan berlabel di kanan tombol menu: pertama {balance}, lalu {win} (di layar tegak, {win} berada di tengah di atas tombol dan {balance} di kiri bawah). {balance} menunjukkan yang Anda miliki. Papan {win} selalu tampil: saat ronde menang, jumlahnya naik di setiap rantai dan pengali dan papannya menyala; kembali ke nol saat ronde berikutnya dimulai.',
			],
			amount: [
				'Jumlah taruhan',
				'Papan berlabel {bet} di antara tombol − dan + (di layar tegak, di kanan bawah) menunjukkan taruhan saat ini. Tekan untuk membuka menu taruhan di sampingnya dan memilih level mana pun secara langsung.',
			],
			stepper: [
				'Kurangi / tambah',
				'Tombol bulat − dan + di kedua sisi papan itu (di layar tegak, di kedua sisi Putar) menurunkan atau menaikkan taruhan satu level per tekan. Keduanya disembunyikan selama {free}.',
			],
			spin: [
				'Putar',
				'Tombol bulat besar di kanan tombol + (di layar tegak, di tengah baris tombol). Memulai ronde dengan taruhan saat ini; tombol spasi melakukan hal yang sama. Panahnya berputar selama papan bergerak — tekan lagi saat itu untuk memainkan sisa ronde dengan kecepatan Turbo.',
			],
			auto: [
				'Putar otomatis',
				'Tombol bulat dengan panah melingkar dan tanda putar, di kanan Putar (di layar tegak, di antara tombol menu dan −). Membuka panel untuk memilih berapa ronde dimainkan otomatis, dari {min} hingga {max} atau tanpa batas (∞); pilih angka, lalu tekan {start} atau Putar. Selama berjalan, mukanya meredup dan Putar menghitung mundur sisa ronde. Tekan Putar otomatis atau Putar lagi untuk berhenti.',
			],
			turbo: [
				'Turbo',
				'Tombol bulat bergambar petir di ujung kanan konsol (di layar tegak, di kanan +). Tekan sekali untuk Turbo (mukanya menggelap di balik satu petir): jatuhan dan tampilan kemenangan lebih cepat. Tekan lagi untuk Turbo 2 (dua petir): papan jatuh lebih cepat lagi dan setiap langkah rantai lebih singkat. Tekanan ketiga mematikan turbo. Chip High-Roller selalu ditampilkan dengan kecepatan yang terbaca.',
			],
		},
	},
	vi: {
		title: 'Điều khiển',
		note: 'Khi đang trình diễn tiền thắng, chạm vào bất kỳ đâu sẽ chuyển ngay đến cuối. Esc đóng bảng menu và bảng Quay tự động.',
		controls: {
			buy: [
				'Mua thưởng',
				'Tấm biển dựng đứng ở đầu trái của thanh, bên cạnh bảng điều khiển, có dòng chữ {buy} (trên màn hình dọc, ở đầu phải của hàng nút). Mở menu tính năng, nơi có thể mua trực tiếp {fg} hoặc {sfg} với bội số tiền cược đã nêu; số tiền được hiển thị trước khi bạn xác nhận, và vẫn có thể đổi tiền cược trong menu đó. Biển mờ đi khi đang chơi một vòng và bị ẩn trong {free}. Khi chế độ {extra} đang bật, biển hiển thị ON và nhấn vào biển sẽ tắt chế độ {extra}.',
			],
			menu: [
				'Menu',
				'Nút tròn có ba vạch ở đầu trái bảng điều khiển (trên màn hình dọc, nút đầu tiên của hàng). Mở bảng gồm {info}, {paytable} và {settings}, cùng hai thanh trượt âm lượng. Khi bảng đang mở, nút hiển thị dấu X: nhấn lại, nhấn vào chỗ khác hoặc nhấn Esc để đóng.',
			],
			info: ['Thông tin', 'Mở luật chơi này.'],
			paytable: ['Bảng trả thưởng', 'Liệt kê từng biểu tượng và mức trả thưởng cho từng số lượng.'],
			settings: ['Cài đặt', 'Mở phần điều chỉnh âm lượng: âm lượng chung, nhạc và hiệu ứng âm thanh, mỗi mục riêng.'],
			sound: [
				'Âm thanh và nhạc',
				'Hai thanh trượt trong bảng menu: chiếc loa chỉnh hiệu ứng âm thanh, nốt nhạc chỉnh nhạc. Kéo hết sang trái để tắt tiếng.',
			],
			readout: [
				'Số dư và tiền thắng',
				'Hai tấm bảng có nhãn ở bên phải nút menu: trước là {balance}, rồi đến {win} (trên màn hình dọc, {win} nằm giữa phía trên các nút và {balance} ở góc dưới bên trái). {balance} cho biết số tiền bạn có. Bảng {win} luôn hiển thị: khi một vòng thắng, số tiền tăng dần theo từng chuỗi và hệ số nhân và tấm bảng sáng lên; nó trở về 0 khi vòng tiếp theo bắt đầu.',
			],
			amount: [
				'Số tiền cược',
				'Tấm bảng có nhãn {bet} giữa hai nút − và + (trên màn hình dọc, ở góc dưới bên phải) cho biết tiền cược hiện tại. Nhấn vào để mở menu cược bên cạnh và chọn trực tiếp bất kỳ mức nào.',
			],
			stepper: [
				'Giảm / tăng',
				'Hai nút tròn − và + ở hai bên tấm bảng đó (trên màn hình dọc, ở hai bên nút Quay) giảm hoặc tăng tiền cược một mức mỗi lần nhấn. Chúng bị ẩn trong {free}.',
			],
			spin: [
				'Quay',
				'Nút tròn lớn ở bên phải nút + (trên màn hình dọc, ở giữa hàng nút). Bắt đầu một vòng với tiền cược hiện tại; phím cách cũng vậy. Các mũi tên của nút xoay khi bảng đang chuyển động — khi đó nhấn lại để chơi phần còn lại của vòng ở tốc độ Turbo.',
			],
			auto: [
				'Quay tự động',
				'Nút tròn có mũi tên vòng và dấu phát, ở bên phải nút Quay (trên màn hình dọc, giữa nút menu và −). Mở bảng để chọn số vòng chơi tự động, từ {min} đến {max} hoặc không giới hạn (∞); chọn một số rồi nhấn {start} hoặc Quay. Khi đang chạy, mặt nút mờ đi và nút Quay đếm ngược số vòng còn lại. Nhấn Quay tự động hoặc Quay lần nữa để dừng.',
			],
			turbo: [
				'Turbo',
				'Nút tròn có tia sét ở đầu phải bảng điều khiển (trên màn hình dọc, bên phải nút +). Nhấn một lần để bật Turbo (mặt nút tối lại sau một tia sét): rơi và trình diễn thắng nhanh hơn. Nhấn lần nữa để bật Turbo 2 (hai tia sét): bảng rơi nhanh hơn nữa và mỗi bước chuỗi ngắn hơn. Nhấn lần thứ ba để tắt turbo. Các chip High-Roller luôn được hiển thị ở tốc độ dễ theo dõi.',
			],
		},
	},
	ja: {
		title: '操作',
		note: '当選演出の再生中は、どこかをタップすると最後までスキップします。Esc でメニューとオートスピンのパネルを閉じます。',
		controls: {
			buy: [
				'ボーナス購入',
				'バーの左端、コンソールの横に立つ縦長の看板で、{buy} と書かれています（縦画面ではボタン列の右端）。機能メニューを開き、{fg} または {sfg} を表示された倍率のベット額で直接購入できます。金額は確定前に表示され、ベット額はそのメニューでも変更できます。ラウンド中は暗く表示され、{free} 中は非表示になります。{extra} モードがオンの間は看板に ON と表示され、看板を押すと {extra} モードがオフになります。',
			],
			menu: [
				'メニュー',
				'コンソール左端の三本線の丸いボタン（縦画面では列の最初のボタン）。{info}、{paytable}、{settings} と 2 つの音量スライダーのパネルを開きます。開いている間はボタンに X が表示されます。もう一度押す、他の場所を押す、または Esc で閉じます。',
			],
			info: ['情報', 'このゲームルールを開きます。'],
			paytable: ['配当表', 'すべてのシンボルと、その個数ごとの配当を一覧表示します。'],
			settings: ['設定', '音量の調整を開きます。全体の音量、音楽、効果音をそれぞれ個別に設定できます。'],
			sound: ['サウンドと音楽', 'メニューパネルの 2 つのスライダー。スピーカーは効果音、音符は音楽の音量です。左端までドラッグすると消音になります。'],
			readout: [
				'残高と獲得',
				'メニューボタンの右にある 2 枚のラベル付きプレート。先が {balance}、次が {win} です（縦画面では {win} がボタンの上中央、{balance} が左下）。{balance} は持ち高を表示します。{win} プレートは常に表示され、ラウンドが勝つと連鎖や倍率が入るたびに金額が加算され、プレートが明るくなります。次のラウンドが始まると 0 に戻ります。',
			],
			amount: [
				'ベット額',
				'− と + のボタンの間にある {bet} と書かれたプレート（縦画面では右下）が現在のベット額を表示します。押すと横にベットメニューが開き、任意のレベルを直接選べます。',
			],
			stepper: [
				'減らす / 増やす',
				'そのプレートの両側にある丸い − と + のボタン（縦画面ではスピンの両側）で、1 回押すごとにベット額を 1 段階下げたり上げたりします。{free} 中は非表示になります。',
			],
			spin: [
				'スピン',
				'+ ボタンの右にある大きな丸いボタン（縦画面ではボタン列の中央）。現在のベット額でラウンドを開始します。スペースキーでも同じです。盤面が動いている間は矢印が回転し、そのときもう一度押すとラウンドの残りをターボ速度で進めます。',
			],
			auto: [
				'オートスピン',
				'スピンの右にある、円形の矢印と再生マークの丸いボタン（縦画面ではメニューボタンと − の間）。自動でプレイするラウンド数を選ぶパネルを開きます。{min} から {max} まで、または無制限（∞）。数を選んで {start} かスピンを押します。実行中はボタンが暗くなり、スピンが残りラウンド数をカウントダウンします。オートスピンかスピンをもう一度押すと停止します。',
			],
			turbo: [
				'ターボ',
				'コンソール右端の稲妻の丸いボタン（縦画面では + の右）。1 回押すとターボ（ボタンが暗くなり稲妻 1 本）：落下と当選演出が速くなります。もう一度押すとターボ 2（稲妻 2 本）：盤面がさらに速く落ち、連鎖の各段階も短くなります。3 回目でターボがオフになります。ハイローラーチップは常に読み取れる速さで表示されます。',
			],
		},
	},
	ko: {
		title: '조작',
		note: '당첨 연출이 재생되는 동안 아무 곳이나 탭하면 끝으로 건너뜁니다. Esc는 메뉴와 자동 스핀 패널을 닫습니다.',
		controls: {
			buy: [
				'보너스 구매',
				'바의 왼쪽 끝, 콘솔 옆에 세워진 세로 간판으로 {buy}라고 적혀 있습니다(세로 화면에서는 버튼 줄의 오른쪽 끝). 기능 메뉴를 열어 {fg} 또는 {sfg}를 표시된 베팅 배수로 바로 구매할 수 있습니다. 금액은 확인 전에 표시되며, 베팅 금액은 그 메뉴에서도 바꿀 수 있습니다. 라운드 진행 중에는 어둡게 표시되고 {free} 중에는 숨겨집니다. {extra} 모드가 켜져 있는 동안에는 간판에 ON이 표시되며, 간판을 누르면 {extra} 모드가 꺼집니다.',
			],
			menu: [
				'메뉴',
				'콘솔 왼쪽 끝에 있는 세 줄 모양의 둥근 버튼(세로 화면에서는 줄의 첫 번째 버튼). {info}, {paytable}, {settings}와 볼륨 슬라이더 두 개가 있는 패널을 엽니다. 패널이 열려 있는 동안 버튼에 X가 표시됩니다. 다시 누르거나, 다른 곳을 누르거나, Esc를 눌러 닫습니다.',
			],
			info: ['정보', '이 게임 규칙을 엽니다.'],
			paytable: ['지급표', '모든 심볼과 개수별 지급액을 보여 줍니다.'],
			settings: ['설정', '볼륨 조절을 엽니다. 전체 볼륨, 음악, 효과음을 각각 따로 설정합니다.'],
			sound: ['사운드와 음악', '메뉴 패널의 슬라이더 두 개: 스피커는 효과음, 음표는 음악을 조절합니다. 왼쪽 끝까지 끌면 음소거됩니다.'],
			readout: [
				'잔액과 당첨금',
				'메뉴 버튼 오른쪽에 있는 이름표가 붙은 판 두 개: 먼저 {balance}, 다음은 {win}입니다(세로 화면에서는 {win}이 버튼 위 가운데, {balance}가 왼쪽 아래). {balance}는 보유 금액을 보여 줍니다. {win} 판은 항상 표시됩니다. 라운드가 당첨되면 연쇄와 배수가 더해질 때마다 금액이 올라가고 판이 밝아집니다. 다음 라운드가 시작되면 0으로 돌아갑니다.',
			],
			amount: [
				'베팅 금액',
				'− 와 + 버튼 사이에 있는 {bet}이라고 적힌 판(세로 화면에서는 오른쪽 아래)이 현재 베팅 금액을 보여 줍니다. 누르면 옆에 베팅 메뉴가 열려 원하는 단계를 바로 고를 수 있습니다.',
			],
			stepper: [
				'감소 / 증가',
				'그 판 양쪽의 둥근 − 와 + 버튼(세로 화면에서는 스핀 양쪽)은 한 번 누를 때마다 베팅 금액을 한 단계씩 내리거나 올립니다. {free} 중에는 숨겨집니다.',
			],
			spin: [
				'스핀',
				'+ 버튼 오른쪽의 큰 둥근 버튼(세로 화면에서는 버튼 줄 가운데). 현재 베팅 금액으로 라운드를 시작합니다. 스페이스 바도 같습니다. 보드가 움직이는 동안 화살표가 돌며, 그때 다시 누르면 라운드의 나머지를 터보 속도로 진행합니다.',
			],
			auto: [
				'자동 스핀',
				'스핀 오른쪽에 있는 원형 화살표와 재생 표시의 둥근 버튼(세로 화면에서는 메뉴 버튼과 − 사이). 자동으로 진행할 라운드 수를 고르는 패널을 엽니다. {min}부터 {max}까지 또는 무제한(∞)입니다. 숫자를 고른 뒤 {start} 또는 스핀을 누르세요. 진행 중에는 버튼이 어두워지고 스핀이 남은 라운드를 셉니다. 자동 스핀이나 스핀을 다시 누르면 멈춥니다.',
			],
			turbo: [
				'터보',
				'콘솔 오른쪽 끝의 번개 모양 둥근 버튼(세로 화면에서는 + 오른쪽). 한 번 누르면 터보(버튼이 어두워지고 번개 하나): 낙하와 당첨 연출이 빨라집니다. 다시 누르면 터보 2(번개 두 개): 보드가 더 빨리 떨어지고 연쇄 단계마다 더 짧아집니다. 세 번째로 누르면 터보가 꺼집니다. 하이롤러 칩은 항상 알아볼 수 있는 속도로 표시됩니다.',
			],
		},
	},
	zh: {
		title: '操作說明',
		note: '贏分表演播放時，點畫面任一處即可直接跳到結尾。Esc 會關閉選單與自動旋轉面板。',
		controls: {
			buy: [
				'購買獎勵',
				'下注列左端、主控台旁直立的招牌，上面寫著 {buy}（直式畫面在按鈕列的右端）。開啟功能選單，可依標示的押注倍數直接購買 {fg} 或 {sfg}；確認前會顯示金額，押注也仍可在該選單中更改。回合進行中會變暗，{free} 期間隱藏。{extra} 模式開啟時，招牌改顯示 ON；按下招牌即關閉 {extra} 模式。',
			],
			menu: [
				'選單',
				'主控台左端有三條橫線的圓形按鈕（直式畫面為按鈕列的第一個）。開啟含有 {info}、{paytable}、{settings} 及兩個音量滑桿的面板。面板開啟時按鈕顯示 X：再按一次、按其他地方或按 Esc 即可關閉。',
			],
			info: ['資訊', '開啟這份遊戲規則。'],
			paytable: ['賠率表', '列出每個圖騰及各數量的派彩。'],
			settings: ['設定', '開啟音量控制：總音量、音樂與音效，各自分開設定。'],
			sound: ['聲音與音樂', '選單面板中的兩個滑桿：喇叭調整音效，音符調整音樂。拖到最左邊即可靜音。'],
			readout: [
				'餘額與贏分',
				'選單按鈕右邊兩塊有標題的牌子：先是 {balance}，再來是 {win}（直式畫面中 {win} 位於按鈕上方中央，{balance} 在左下）。{balance} 顯示您的餘額。{win} 牌子一直顯示：回合贏分時，金額會隨每次連鎖與倍數往上跳，牌子也會亮起；下一回合開始時歸零。',
			],
			amount: [
				'押注金額',
				'− 與 + 按鈕之間標示 {bet} 的牌子（直式畫面在右下）顯示目前押注。按下它即可在旁邊開啟押注選單，直接選擇任一級距。',
			],
			stepper: ['減少／增加', '該牌子兩側的圓形 − 與 + 按鈕（直式畫面在旋轉鈕兩側），每按一次把押注降低或提高一級。{free} 期間隱藏。'],
			spin: [
				'旋轉',
				'+ 按鈕右邊的大圓按鈕（直式畫面在按鈕列中央）。以目前押注開始一回合；空白鍵效果相同。盤面移動時箭頭會轉動，此時再按一次，回合剩餘部分會以加速進行。',
			],
			auto: [
				'自動旋轉',
				'旋轉鈕右邊、有環形箭頭與播放符號的圓形按鈕（直式畫面在選單按鈕與 − 之間）。開啟面板選擇自動進行的回合數：{min} 到 {max}，或無限（∞）；選好數字後按 {start} 或旋轉鈕。進行中按鈕會變暗，旋轉鈕倒數剩餘回合。再按自動旋轉或旋轉鈕即可停止。',
			],
			turbo: [
				'加速',
				'主控台右端有閃電的圓形按鈕（直式畫面在 + 右邊）。按一次為加速（按鈕變暗、一道閃電）：掉落與贏分表演更快。再按一次為加速 2（兩道閃電）：盤面掉得更快，每段連鎖也更短。按第三次關閉加速。高額籌碼一律以看得清楚的速度呈現。',
			],
		},
	},
	ar: {
		dir: 'rtl',
		title: 'عناصر التحكم',
		note: 'أثناء عرض الربح، يؤدي الضغط في أي مكان إلى الانتقال إلى نهايته مباشرة. يغلق Esc لوحتي القائمة والدوران التلقائي.',
		controls: {
			buy: [
				'شراء المكافأة',
				'اللافتة القائمة عند الطرف الأيسر من الشريط، بجوار لوحة التحكم، ومكتوب عليها {buy} (في الشاشات الطولية: عند الطرف الأيمن من صف الأزرار). تفتح قائمة الميزات، حيث يمكن شراء {fg} أو {sfg} مباشرة بالمضاعف المذكور من رهانك؛ يظهر المبلغ قبل التأكيد، ويمكن تغيير الرهان في تلك القائمة. تُعتَّم أثناء الجولة وتُخفى خلال الدورات المجانية. أثناء تشغيل وضع {extra} تعرض اللافتة ON، والضغط عليها يوقف وضع {extra}.',
			],
			menu: [
				'القائمة',
				'الزر الدائري ذو الخطوط الثلاثة عند الطرف الأيسر من لوحة التحكم (في الشاشات الطولية: أول زر في الصف). يفتح لوحة فيها {info} و{paytable} و{settings} ومنزلقان للصوت. ما دامت اللوحة مفتوحة يظهر على الزر X: اضغطه مجددًا أو اضغط في أي مكان آخر أو اضغط Esc لإغلاقها.',
			],
			info: ['معلومات', 'تفتح قواعد اللعبة هذه.'],
			paytable: ['جدول الأرباح', 'يعرض كل رمز وما يدفعه لكل عدد منه.'],
			settings: ['الإعدادات', 'تفتح عناصر التحكم في الصوت: الصوت العام والموسيقى والمؤثرات الصوتية، كلٌّ على حدة.'],
			sound: [
				'الصوت والموسيقى',
				'المنزلقان في لوحة القائمة: مكبر الصوت يضبط المؤثرات الصوتية، والنوتة تضبط الموسيقى. اسحب المنزلق إلى أقصى اليسار لكتمه.',
			],
			readout: [
				'الرصيد والربح',
				'لوحتان معنونتان على يمين زر القائمة: أولًا {balance}، ثم {win} (في الشاشات الطولية تكون {win} في الوسط فوق الأزرار و{balance} في أسفل اليسار). يعرض {balance} ما لديك. لوحة {win} ظاهرة دائمًا: عندما تربح الجولة يرتفع المبلغ مع كل سلسلة ومضاعف وتضيء اللوحة؛ وتعود إلى الصفر عند بدء الجولة التالية.',
			],
			amount: [
				'قيمة الرهان',
				'اللوحة المعنونة {bet} بين الزرين − و+ (في الشاشات الطولية: أسفل اليمين) تعرض الرهان الحالي. اضغط عليها لفتح قائمة الرهان بجوارها واختيار أي مستوى مباشرة.',
			],
			stepper: [
				'تقليل / زيادة',
				'الزران الدائريان − و+ على جانبي تلك اللوحة (في الشاشات الطولية: على جانبي زر الدوران) يخفضان الرهان أو يرفعانه مستوى واحدًا مع كل ضغطة. يُخفيان خلال الدورات المجانية.',
			],
			spin: [
				'الدوران',
				'الزر الدائري الكبير على يمين الزر + (في الشاشات الطولية: في منتصف صف الأزرار). يبدأ جولة بالرهان الحالي؛ ومفتاح المسافة يفعل الشيء نفسه. تدور أسهمه أثناء حركة اللوحة — اضغطه حينها مجددًا لإكمال الجولة بسرعة التيربو.',
			],
			auto: [
				'الدوران التلقائي',
				'الزر الدائري ذو السهم الدائري وعلامة التشغيل، على يمين زر الدوران (في الشاشات الطولية: بين زر القائمة و−). يفتح لوحة لاختيار عدد الجولات التي تُلعب تلقائيًا، من {min} إلى {max} أو بلا حد (∞)؛ اختر عددًا ثم اضغط {start} أو زر الدوران. أثناء التشغيل يخفت وجه الزر ويعد زر الدوران الجولات المتبقية تنازليًا. اضغط الدوران التلقائي أو الدوران مجددًا للإيقاف.',
			],
			turbo: [
				'تيربو',
				'الزر الدائري ذو البرق عند الطرف الأيمن من لوحة التحكم (في الشاشات الطولية: على يمين +). ضغطة واحدة تشغّل التيربو (يغمق وجه الزر خلف برق واحد): سقوط وعروض ربح أسرع. ضغطة ثانية تشغّل تيربو 2 (برقان): تسقط اللوحة أسرع وتقصر كل خطوة في السلسلة. الضغطة الثالثة توقف التيربو. تُعرض رقائق High-Roller دائمًا بسرعة يمكن متابعتها.',
			],
		},
	},
	hi: {
		title: 'नियंत्रण',
		note: 'जीत की प्रस्तुति चलते समय कहीं भी टैप करने से सीधे उसके अंत पर पहुँचते हैं। Esc मेनू और ऑटो स्पिन पैनल बंद करता है।',
		controls: {
			buy: [
				'बोनस खरीदें',
				'बार के बाएँ छोर पर, कंसोल के पास खड़ा बोर्ड, जिस पर {buy} लिखा है (लंबी स्क्रीन पर बटन पंक्ति के दाएँ छोर पर)। फ़ीचर मेनू खोलता है, जहाँ {fg} या {sfg} को आपके दांव के बताए गए गुणज पर सीधे खरीदा जा सकता है; पुष्टि से पहले राशि दिखाई जाती है, और उस मेनू में दांव अब भी बदला जा सकता है। राउंड चलते समय यह धुंधला रहता है और {free} के दौरान छिपा रहता है। जब {extra} मोड चालू हो, बोर्ड पर ON दिखता है, और उसे दबाने से {extra} मोड बंद हो जाता है।',
			],
			menu: [
				'मेनू',
				'कंसोल के बाएँ छोर पर तीन रेखाओं वाला गोल बटन (लंबी स्क्रीन पर पंक्ति का पहला बटन)। {info}, {paytable} और {settings} तथा दो वॉल्यूम स्लाइडर वाला पैनल खोलता है। पैनल खुला रहने तक बटन पर X दिखता है: बंद करने के लिए उसे फिर दबाएँ, कहीं और दबाएँ या Esc दबाएँ।',
			],
			info: ['जानकारी', 'ये खेल नियम खोलता है।'],
			paytable: ['पेटेबल', 'हर सिंबल और उसकी हर संख्या पर मिलने वाला भुगतान दिखाता है।'],
			settings: ['सेटिंग्स', 'वॉल्यूम नियंत्रण खोलता है: मुख्य वॉल्यूम, संगीत और ध्वनि प्रभाव, हर एक अलग से।'],
			sound: [
				'ध्वनि और संगीत',
				'मेनू पैनल के दो स्लाइडर: स्पीकर ध्वनि प्रभाव और स्वर-चिह्न संगीत सेट करता है। म्यूट करने के लिए स्लाइडर को पूरी तरह बाईं ओर खींचें।',
			],
			readout: [
				'बैलेंस और जीत',
				'मेनू बटन के दाईं ओर दो नाम लिखी पट्टिकाएँ: पहले {balance}, फिर {win} (लंबी स्क्रीन पर {win} बटनों के ऊपर बीच में और {balance} नीचे बाईं ओर)। {balance} दिखाता है कि आपके पास कितना है। {win} पट्टिका हमेशा दिखती है: राउंड जीतने पर हर चेन और मल्टीप्लायर के साथ राशि बढ़ती है और पट्टिका रोशन हो जाती है; अगला राउंड शुरू होने पर यह शून्य पर लौट आती है।',
			],
			amount: [
				'दांव राशि',
				'− और + बटनों के बीच {bet} लिखी पट्टिका (लंबी स्क्रीन पर नीचे दाईं ओर) मौजूदा दांव दिखाती है। उसके पास दांव मेनू खोलकर सीधे कोई भी स्तर चुनने के लिए उसे दबाएँ।',
			],
			stepper: [
				'घटाएँ / बढ़ाएँ',
				'उस पट्टिका के दोनों ओर के गोल − और + बटन (लंबी स्क्रीन पर स्पिन के दोनों ओर) हर दबाव पर दांव को एक स्तर घटाते या बढ़ाते हैं। {free} के दौरान ये छिपे रहते हैं।',
			],
			spin: [
				'स्पिन',
				'+ बटन के दाईं ओर बड़ा गोल बटन (लंबी स्क्रीन पर बटन पंक्ति के बीच में)। मौजूदा दांव पर राउंड शुरू करता है; स्पेस बार भी यही करता है। बोर्ड चलते समय इसके तीर घूमते हैं — तब इसे फिर दबाने पर बाकी राउंड टर्बो गति से खेला जाता है।',
			],
			auto: [
				'ऑटो स्पिन',
				'स्पिन के दाईं ओर गोल तीर और प्ले चिह्न वाला गोल बटन (लंबी स्क्रीन पर मेनू बटन और − के बीच)। अपने-आप खेले जाने वाले राउंड की संख्या चुनने का पैनल खोलता है: {min} से {max} तक या असीमित (∞); संख्या चुनें, फिर {start} या स्पिन दबाएँ। चलते समय इसका चेहरा धुंधला हो जाता है और स्पिन बचे राउंड गिनता है। रोकने के लिए ऑटो स्पिन या स्पिन फिर दबाएँ।',
			],
			turbo: [
				'टर्बो',
				'कंसोल के दाएँ छोर पर बिजली के निशान वाला गोल बटन (लंबी स्क्रीन पर + के दाईं ओर)। एक बार दबाने पर टर्बो (बटन एक बिजली के पीछे गहरा हो जाता है): तेज़ गिरावट और जीत प्रस्तुति। फिर दबाने पर टर्बो 2 (दो बिजली): बोर्ड और तेज़ गिरता है और चेन का हर चरण छोटा होता है। तीसरी बार दबाने पर टर्बो बंद। हाई-रोलर चिप्स हमेशा पढ़ने लायक गति से दिखाई जाती हैं।',
			],
		},
	},
};

export const controlsLang = (): ControlsLang => {
	const lang = stateUrlDerived.lang();
	return (CONTROL_LANGS as readonly string[]).includes(lang) ? (lang as ControlsLang) : 'en';
};

/** the guide in the player's language (social play: English, socialTerms' wording) */
export const controlsText = (T: Terms, social: boolean): ControlsText => {
	const lang = social ? 'en' : controlsLang();
	return lang === 'en' ? english(T, social) : TEXT[lang];
};

/** fills {name} placeholders; an unknown one is left as written, so a typo shows rather than vanishing */
export const fillControl = (s: string, vars: Record<string, string>) => s.replace(/\{(\w+)\}/g, (m, k: string) => vars[k] ?? m);
