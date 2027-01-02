import theme from './theme.json';
import type { getSocialTerms } from './socialTerms';
import type { RulesLang } from './rulesCommon';
type Terms = ReturnType<typeof getSocialTerms>;
export type GameText = {
 wild: string; lightTitle: string; light: readonly [string, string];
 beamsTitle: string; beams: string; scatter: (n: number) => string;
 tiers: readonly [string, string]; ladderTitle: string; retrigger: string;
 symbols: Record<string, string>; ptSpecial: string; ptFoot: (max: string) => string;
};
// Title of the rules section that explains points and the multiplier ladder
// (COPY[8], `retrigger`). It used to borrow Hard Time's "Retriggers" heading;
// this game has no Scatter retrigger — spins are added by points.
const LADDER_TITLE: Record<RulesLang, string> = {
	en: 'Points & Multiplier Ladder',
	zh: '點數與倍數階梯',
	de: 'Punkte & Multiplikatorleiter',
	fr: 'Points et échelle des multiplicateurs',
	es: 'Puntos y escalera de multiplicadores',
	pt: 'Pontos e escada de multiplicadores',
	ja: 'ポイントと倍率の段階',
	ko: '포인트와 배수 단계',
	id: 'Poin & tangga pengali',
	vi: 'Điểm & thang hệ số',
	tr: 'Puanlar ve çarpan merdiveni',
	ru: 'Очки и лестница множителей',
	pl: 'Punkty i drabinka mnożników',
	fi: 'Pisteet ja kerroinportaat',
	hi: 'अंक और गुणक सीढ़ी',
	ar: 'النقاط وسلّم المضاعف',
};
const COPY: Record<RulesLang, readonly string[]> = {
  "en": [
    "Large symbols",
    "Symbols occupy 1×1 to 6×6 cells. The reels initially show 1×1 and 2×2 symbols; larger symbols form by merging adjacent reels while they spin. Each visible cell counts towards a line or the Scatter trigger.",
    "A 6×6 grid has 50 fixed lines. Matching symbols connect from the leftmost reel. Only the highest win on each line counts.",
    "WILD conversion",
    "The Curator can attempt to turn each person symbol into WILD. Each person can succeed or fail; a large person symbol converts as one block. Conversion can happen in the base game and is attempted every free spin. WILD symbols only appear through conversion.",
    "5 or more visible Scatter cells award 6 free spins. A 2×2 Scatter counts as 4 cells. Scatters have no separate award and do not retrigger free spins.",
    "6 spins starting at ×1. Every converted WILD cell adds 1 point.",
    "9 spins starting at ×2, with 12 points already collected. Conversion chances are the same as FREE GAME.",
    "Each 12 accumulated points adds 3 spins and raises the multiplier through ×1, ×2, ×3, ×5, ×8 and ×12. After ×12, each further 12 points still adds 3 spins. The updated multiplier applies to every line in the current spin. Points persist until the feature ends.",
    "WILD replaces every symbol except Scatter. Six WILD symbols on a line award 25× before the feature multiplier. WILD has no award for 3–5 matching symbols.",
    "Only the highest result on each line counts. Maximum total award: {max}×."
  ],
  "zh": [
    "大格符號",
    "符號可占 1×1 至 6×6 格。轉輪先轉出 1×1 或 2×2；更大的符號由相鄰轉輪在轉動中合併。每個露出的格子都計入連線或 Scatter 觸發。",
    "6×6 盤面共有 50 條固定線，從最左輪連續相同符號得分；每條線只取最高獎金。",
    "人物轉 WILD",
    "館長可嘗試將各人物符號轉成 WILD，各自成功或失敗；大格人物整塊一起轉換。主遊戲有機會觸發，免費遊戲每局必定嘗試。WILD 僅由轉換產生。",
    "露出至少 5 格 Scatter 可獲得 6 局免費遊戲；2×2 Scatter 算 4 格。Scatter 本身不付獎，免費遊戲中也不因 Scatter 加局。",
    "從 ×1 開始，共 6 局；每個轉換後露出的 WILD 格子累積 1 點。",
    "預存 12 點，從 ×2、9 局開始；轉換機率與 FREE GAME 相同。",
    "每累積 12 點加 3 局，並依序升至 ×2、×3、×5、×8、×12；達到 ×12 後，每滿 12 點仍加 3 局。本局各條線使用加入本局點數後的倍數。點數保留至免費遊戲結束。",
    "WILD 代替 Scatter 以外的所有符號；6 連 WILD 在免費遊戲倍數前獎勵 25 倍，3 至 5 連無獎勵。",
    "每條線只取最高獎金，整局累計最高 {max} 倍。"
  ],
  "de": [
    "Große Symbole",
    "Symbole belegen 1×1 bis 6×6 Felder. Zunächst erscheinen 1×1 und 2×2; größere Symbole entstehen durch Zusammenführen benachbarter Walzen während des Drehens. Jedes sichtbare Feld zählt für Linien und Scatter.",
    "Das 6×6-Raster hat 50 feste Linien. Gleiche Symbole müssen ab der linken Walze anschließen. Je Linie zählt nur der höchste Gewinn.",
    "WILD-Verwandlung",
    "Der Kurator versucht, Personensymbole in WILD zu verwandeln. Jeder Versuch kann gelingen oder scheitern; große Personen werden als ganzer Block verwandelt. Im Basisspiel ist die Funktion zufällig, in jedem Freispiel erfolgt ein Versuch. WILD entsteht nur durch Verwandlung.",
    "Mindestens 5 sichtbare Scatter-Felder geben 6 Freispiele. Ein 2×2-Scatter zählt als 4 Felder. Scatter zahlen nicht separat und lösen keine zusätzlichen Freispiele aus.",
    "6 Freispiele ab ×1. Jedes verwandelte sichtbare WILD-Feld gibt 1 Punkt.",
    "9 Freispiele ab ×2 mit 12 vorab gesammelten Punkten. Die Verwandlungschancen entsprechen FREE GAME.",
    "Je 12 Punkte gibt es 3 weitere Freispiele und die nächste Stufe: ×1, ×2, ×3, ×5, ×8, ×12. Nach ×12 geben je 12 Punkte weiterhin 3 Freispiele. Der neue Multiplikator gilt bereits für alle Linien des aktuellen Spins. Punkte bleiben bis zum Feature-Ende erhalten.",
    "WILD ersetzt alles außer Scatter. 6 WILD auf einer Linie zahlen 25× vor dem Feature-Multiplikator; 3–5 WILD zahlen nicht.",
    "Je Linie zählt nur das höchste Ergebnis. Maximaler Gesamtgewinn: {max}×."
  ],
  "fr": [
    "Grands symboles",
    "Les symboles occupent de 1×1 à 6×6 cases. Les rouleaux affichent d'abord des symboles 1×1 et 2×2 ; les plus grands naissent de la fusion de rouleaux voisins pendant leur rotation. Chaque case visible compte pour les lignes et les Scatter.",
    "La grille 6×6 comprend 50 lignes fixes. Les symboles identiques s'alignent depuis le rouleau de gauche. Seul le gain le plus élevé de chaque ligne est retenu.",
    "Transformation WILD",
    "Le conservateur tente de transformer chaque personnage en WILD. Chaque tentative réussit ou échoue ; un grand personnage se transforme en un seul bloc. La fonction peut apparaître au jeu de base et est tentée à chaque tour gratuit. Les WILD proviennent uniquement de cette transformation.",
    "Au moins 5 cases Scatter visibles offrent 6 tours gratuits. Un Scatter 2×2 compte pour 4 cases. Les Scatter n'offrent aucun gain séparé et ne redéclenchent pas les tours gratuits.",
    "6 tours à ×1. Chaque case WILD transformée et visible rapporte 1 point.",
    "9 tours à ×2, avec 12 points déjà acquis. Les chances de transformation sont celles de FREE GAME.",
    "Chaque tranche de 12 points ajoute 3 tours et augmente le multiplicateur : ×1, ×2, ×3, ×5, ×8, ×12. Après ×12, chaque tranche ajoute encore 3 tours. Le nouveau multiplicateur s'applique aux lignes du tour actuel. Les points restent acquis jusqu'à la fin de la fonction.",
    "WILD remplace tous les symboles sauf Scatter. 6 WILD sur une ligne offrent 25× avant le multiplicateur ; 3 à 5 WILD ne rapportent rien.",
    "Seul le meilleur résultat de chaque ligne compte. Gain total maximal : {max}×."
  ],
  "es": [
    "Símbolos grandes",
    "Los símbolos ocupan de 1×1 a 6×6 casillas. Al girar aparecen símbolos 1×1 y 2×2; los mayores se forman al fusionarse rodillos vecinos durante el giro. Cada casilla visible cuenta para las líneas y los Scatter.",
    "La cuadrícula 6×6 tiene 50 líneas fijas. Los símbolos iguales deben enlazarse desde el primer rodillo de la izquierda. Solo cuenta el premio mayor de cada línea.",
    "Conversión a WILD",
    "El curador intenta convertir cada personaje en WILD. Cada intento puede acertar o fallar; los personajes grandes se convierten como un bloque. Puede suceder en el juego base y se intenta en cada giro gratis. WILD solo aparece mediante conversión.",
    "Al menos 5 casillas Scatter visibles otorgan 6 giros gratis. Un Scatter 2×2 cuenta como 4 casillas. Scatter no paga por separado ni vuelve a activar giros gratis.",
    "6 giros desde ×1. Cada casilla WILD convertida y visible suma 1 punto.",
    "9 giros desde ×2, con 12 puntos iniciales. La probabilidad de conversión es la misma que en FREE GAME.",
    "Cada 12 puntos se añaden 3 giros y se sube por ×1, ×2, ×3, ×5, ×8 y ×12. Después de ×12, cada 12 puntos sigue añadiendo 3 giros. El multiplicador actualizado se aplica a todas las líneas del giro actual. Los puntos se conservan hasta que termina la función.",
    "WILD sustituye a todos los símbolos salvo Scatter. 6 WILD en línea otorgan 25× antes del multiplicador; 3–5 WILD no pagan.",
    "Solo cuenta el mayor resultado de cada línea. Premio total máximo: {max}×."
  ],
  "pt": [
    "Símbolos grandes",
    "Os símbolos ocupam de 1×1 a 6×6 casas. Os rolos mostram inicialmente 1×1 e 2×2; os maiores resultam da fusão de rolos vizinhos durante a rotação. Cada casa visível conta para linhas e Scatter.",
    "A grelha 6×6 tem 50 linhas fixas. Símbolos iguais ligam-se a partir do rolo mais à esquerda. Conta apenas o maior prémio de cada linha.",
    "Conversão WILD",
    "O curador tenta converter cada personagem em WILD. Cada tentativa pode ter sucesso ou falhar; personagens grandes convertem-se num único bloco. Pode acontecer no jogo base e é tentado em cada rodada grátis. WILD surge apenas por conversão.",
    "Pelo menos 5 casas Scatter visíveis dão 6 rodadas grátis. Um Scatter 2×2 conta como 4 casas. Scatter não paga separadamente nem volta a ativar rodadas grátis.",
    "6 rodadas a partir de ×1. Cada casa WILD convertida e visível soma 1 ponto.",
    "9 rodadas a partir de ×2, com 12 pontos iniciais. As chances de conversão são as de FREE GAME.",
    "Cada 12 pontos acrescenta 3 rodadas e sobe o multiplicador: ×1, ×2, ×3, ×5, ×8, ×12. Após ×12, cada 12 pontos continua a dar 3 rodadas. O novo multiplicador aplica-se às linhas da rodada atual. Os pontos mantêm-se até ao fim da função.",
    "WILD substitui tudo exceto Scatter. 6 WILD numa linha dão 25× antes do multiplicador; 3–5 WILD não pagam.",
    "Conta apenas o maior resultado por linha. Prémio total máximo: {max}×."
  ],
  "ja": [
    "大型シンボル",
    "シンボルの大きさは1×1～6×6マスです。リールには最初1×1と2×2が現れ、それ以上は回転中に隣接リールが合体して生まれます。見えている各マスがラインとScatterの判定に数えられます。",
    "6×6の盤面に50本の固定ラインがあります。同じシンボルを左端から連続させます。各ラインでは最高の配当のみが有効です。",
    "WILD変換",
    "館長が各人物をWILDに変える試みを行います。成否は人物ごとに決まり、大型人物はブロック全体で変換されます。通常ゲームでは抽選で発生し、フリースピンでは毎回試みます。WILDは変換でのみ生まれます。",
    "見えているScatterが5マス以上でフリースピン6回を獲得します。2×2のScatterは4マスです。Scatter自体に配当はなく、フリースピン中のScatterで回数は増えません。",
    "×1で6回開始。変換後の見えているWILD1マスにつき1ポイントです。",
    "12ポイント獲得済みで×2・9回から開始。変換確率はFREE GAMEと同じです。",
    "累計12ポイントごとに3回追加され、倍率は×1→×2→×3→×5→×8→×12と上がります。×12到達後も12ポイントごとに3回追加されます。その回のポイント加算後の倍率を全ラインに適用します。ポイントは機能終了まで保持されます。",
    "WILDはScatter以外を代用します。WILD6個のライン配当は機能倍率適用前で25倍です。3～5個には配当がありません。",
    "各ラインの最高配当のみ有効。合計上限は{max}倍です。"
  ],
  "ko": [
    "대형 심벌",
    "심벌은 1×1~6×6칸을 차지합니다. 처음에는 1×1과 2×2가 나오며, 더 큰 심벌은 회전 중 인접 릴이 합쳐져 만들어집니다. 보이는 각 칸은 라인과 Scatter 조건에 포함됩니다.",
    "6×6 화면에 고정 라인 50개가 있습니다. 같은 심벌이 가장 왼쪽 릴부터 연속되어야 합니다. 라인마다 가장 높은 보상만 적용됩니다.",
    "WILD 변환",
    "큐레이터가 인물마다 WILD 변환을 시도합니다. 성공과 실패는 각각 결정되며 큰 인물은 블록 전체가 변환됩니다. 기본 게임에서는 확률로 발생하고 무료 회전에서는 매번 시도합니다. WILD는 변환으로만 생성됩니다.",
    "보이는 Scatter가 5칸 이상이면 무료 회전 6회를 받습니다. 2×2 Scatter는 4칸입니다. Scatter 자체 보상과 무료 회전 재발동은 없습니다.",
    "×1에서 6회 시작. 변환 후 보이는 WILD 한 칸당 1점을 모읍니다.",
    "12점을 미리 모은 상태로 ×2에서 9회 시작합니다. 변환 확률은 FREE GAME과 같습니다.",
    "누적 12점마다 3회가 추가되고 배수가 ×1, ×2, ×3, ×5, ×8, ×12로 올라갑니다. ×12 이후에도 12점마다 3회가 추가됩니다. 현재 회전 점수를 더한 뒤의 배수를 모든 라인에 적용합니다. 점수는 기능 종료까지 유지됩니다.",
    "WILD는 Scatter를 제외한 모든 심벌을 대체합니다. WILD 6개 라인은 기능 배수 적용 전 25배이며 3~5개는 보상이 없습니다.",
    "라인당 가장 높은 결과만 적용합니다. 총 보상 한도는 {max}배입니다."
  ],
  "id": [
    "Simbol besar",
    "Simbol menempati 1×1 hingga 6×6 sel. Gulungan awal menampilkan 1×1 dan 2×2; simbol lebih besar terbentuk dari penggabungan gulungan bersebelahan saat berputar. Setiap sel terlihat dihitung untuk garis dan Scatter.",
    "Kisi 6×6 memiliki 50 garis tetap. Simbol sama harus tersambung dari gulungan paling kiri. Hanya hasil tertinggi per garis yang dihitung.",
    "Konversi WILD",
    "Kurator mencoba mengubah setiap tokoh menjadi WILD. Setiap percobaan dapat berhasil atau gagal; tokoh besar berubah sebagai satu blok. Dapat terjadi di permainan dasar dan dicoba pada setiap putaran gratis. WILD hanya muncul melalui konversi.",
    "Sedikitnya 5 sel Scatter terlihat memberikan 6 putaran gratis. Scatter 2×2 dihitung sebagai 4 sel. Scatter tidak memberi hasil tersendiri dan tidak memicu ulang putaran gratis.",
    "6 putaran dimulai pada ×1. Setiap sel WILD hasil konversi yang terlihat menambah 1 poin.",
    "9 putaran dimulai pada ×2 dengan 12 poin awal. Peluang konversi sama dengan FREE GAME.",
    "Setiap 12 poin menambah 3 putaran dan menaikkan pengali melalui ×1, ×2, ×3, ×5, ×8, ×12. Setelah ×12, setiap 12 poin tetap memberi 3 putaran. Pengali baru berlaku pada semua garis putaran saat ini. Poin bertahan sampai fitur berakhir.",
    "WILD menggantikan semua simbol kecuali Scatter. 6 WILD pada satu garis memberi 25× sebelum pengali fitur; 3–5 WILD tidak memberi hasil.",
    "Hanya hasil tertinggi tiap garis dihitung. Batas hasil total: {max}×."
  ],
  "vi": [
    "Biểu tượng lớn",
    "Biểu tượng chiếm từ 1×1 đến 6×6 ô. Ban đầu cuộn có biểu tượng 1×1 và 2×2; biểu tượng lớn hơn hình thành khi các cuộn liền nhau hợp nhất trong lúc quay. Mỗi ô nhìn thấy đều được tính cho đường thắng và Scatter.",
    "Lưới 6×6 có 50 đường cố định. Biểu tượng giống nhau phải nối từ cuộn ngoài cùng bên trái. Mỗi đường chỉ tính kết quả cao nhất.",
    "Chuyển thành WILD",
    "Giám tuyển thử biến từng nhân vật thành WILD. Mỗi lần thử có thể thành công hoặc thất bại; nhân vật lớn chuyển cả khối. Có thể xuất hiện ở trò chơi cơ bản và được thử ở mọi lượt miễn phí. WILD chỉ sinh ra qua chuyển đổi.",
    "Ít nhất 5 ô Scatter nhìn thấy cho 6 lượt miễn phí. Scatter 2×2 tính là 4 ô. Scatter không trả thưởng riêng và không kích hoạt thêm lượt miễn phí.",
    "6 lượt bắt đầu ở ×1. Mỗi ô WILD được chuyển đổi và nhìn thấy cộng 1 điểm.",
    "9 lượt bắt đầu ở ×2, có sẵn 12 điểm. Xác suất chuyển đổi giống FREE GAME.",
    "Mỗi 12 điểm tích lũy cộng 3 lượt và nâng hệ số theo ×1, ×2, ×3, ×5, ×8, ×12. Sau ×12, mỗi 12 điểm vẫn cộng 3 lượt. Hệ số mới áp dụng cho mọi đường của lượt hiện tại. Điểm được giữ đến khi tính năng kết thúc.",
    "WILD thay mọi biểu tượng trừ Scatter. 6 WILD trên một đường cho 25× trước hệ số tính năng; 3–5 WILD không có thưởng.",
    "Mỗi đường chỉ tính kết quả cao nhất. Tổng thưởng tối đa: {max}×."
  ],
  "tr": [
    "Büyük semboller",
    "Semboller 1×1 ile 6×6 hücre kaplar. Başlangıçta 1×1 ve 2×2 semboller görünür; daha büyükleri dönen komşu makaraların birleşmesiyle oluşur. Görünen her hücre çizgi ve Scatter sayımına katılır.",
    "6×6 ızgarada 50 sabit çizgi vardır. Aynı semboller en soldaki makaradan kesintisiz bağlanmalıdır. Her çizgide yalnızca en yüksek sonuç sayılır.",
    "WILD dönüşümü",
    "Küratör her karakteri WILD yapmayı dener. Her deneme başarılı veya başarısız olabilir; büyük karakter tek blok olarak dönüşür. Ana oyunda rastgele, ücretsiz dönüşlerin her birinde mutlaka denenir. WILD yalnızca dönüşümle oluşur.",
    "Görünen en az 5 Scatter hücresi 6 ücretsiz dönüş verir. 2×2 Scatter, 4 hücre sayılır. Scatter tek başına ödeme yapmaz ve ücretsiz dönüşleri yeniden tetiklemez.",
    "×1 ile 6 dönüş. Dönüşen görünür her WILD hücresi 1 puan ekler.",
    "Önceden birikmiş 12 puanla ×2 ve 9 dönüş. Dönüşüm olasılığı FREE GAME ile aynıdır.",
    "Her 12 puan 3 dönüş ekler ve çarpanı ×1, ×2, ×3, ×5, ×8, ×12 sırasıyla yükseltir. ×12 sonrasında her 12 puan yine 3 dönüş ekler. Yeni çarpan mevcut dönüşün tüm çizgilerine uygulanır. Puanlar özellik bitene kadar korunur.",
    "WILD, Scatter dışındaki tüm sembollerin yerine geçer. Bir çizgide 6 WILD özellik çarpanından önce 25× verir; 3–5 WILD ödeme yapmaz.",
    "Her çizgide yalnızca en yüksek sonuç sayılır. En yüksek toplam ödül: {max}×."
  ],
  "ru": [
    "Крупные символы",
    "Символы занимают от 1×1 до 6×6 клеток. Сначала выпадают 1×1 и 2×2; более крупные образуются слиянием соседних барабанов во время вращения. Каждая видимая клетка учитывается в линиях и числе Scatter.",
    "Поле 6×6 содержит 50 фиксированных линий. Одинаковые символы должны идти подряд от крайнего левого барабана. На линии учитывается только наибольший выигрыш.",
    "Превращение в WILD",
    "Куратор пытается превратить каждого персонажа в WILD. Каждая попытка успешна или нет; крупный персонаж превращается целым блоком. В основной игре функция случайна, в бесплатных вращениях попытка происходит каждый раз. WILD появляется только при превращении.",
    "Не менее 5 видимых клеток Scatter дают 6 бесплатных вращений. Scatter 2×2 считается за 4 клетки. Scatter не платит отдельно и не запускает дополнительные вращения.",
    "6 вращений с ×1. Каждая видимая клетка превращённого WILD даёт 1 очко.",
    "9 вращений с ×2 и 12 начальными очками. Вероятность превращения такая же, как в FREE GAME.",
    "Каждые 12 очков добавляют 3 вращения и повышают множитель: ×1, ×2, ×3, ×5, ×8, ×12. После ×12 каждые 12 очков по-прежнему дают 3 вращения. Новый множитель применяется ко всем линиям текущего вращения. Очки сохраняются до конца функции.",
    "WILD заменяет всё, кроме Scatter. 6 WILD на линии дают 25× до множителя функции; 3–5 WILD не платят.",
    "На линии учитывается лишь наибольший результат. Общий предел награды: {max}×."
  ],
  "pl": [
    "Duże symbole",
    "Symbole zajmują od 1×1 do 6×6 pól. Początkowo pojawiają się 1×1 i 2×2; większe powstają z łączenia sąsiednich bębnów podczas obrotu. Każde widoczne pole liczy się do linii i Scatter.",
    "Siatka 6×6 ma 50 stałych linii. Jednakowe symbole muszą łączyć się od skrajnego lewego bębna. Na linii liczy się tylko najwyższa wygrana.",
    "Przemiana WILD",
    "Kustosz próbuje zmienić każdą postać w WILD. Próby mogą się udać lub nie; duża postać zmienia się jako cały blok. W grze podstawowej funkcja jest losowa, a w darmowych obrotach próba następuje za każdym razem. WILD powstaje tylko przez przemianę.",
    "Co najmniej 5 widocznych pól Scatter daje 6 darmowych obrotów. Scatter 2×2 liczy się jako 4 pola. Scatter nie płaci osobno i nie uruchamia kolejnych darmowych obrotów.",
    "6 obrotów od ×1. Każde widoczne pole przemienionego WILD daje 1 punkt.",
    "9 obrotów od ×2, z 12 punktami na start. Szansa przemiany jest taka sama jak w FREE GAME.",
    "Każde 12 punktów dodaje 3 obroty i podnosi mnożnik: ×1, ×2, ×3, ×5, ×8, ×12. Po ×12 każde 12 punktów nadal daje 3 obroty. Nowy mnożnik obejmuje wszystkie linie bieżącego obrotu. Punkty pozostają do końca funkcji.",
    "WILD zastępuje wszystko poza Scatter. 6 WILD w linii daje 25× przed mnożnikiem funkcji; 3–5 WILD nie płaci.",
    "Na linii liczy się tylko najwyższy wynik. Maksymalna łączna nagroda: {max}×."
  ],
  "fi": [
    "Suuret symbolit",
    "Symbolit kattavat 1×1–6×6 ruutua. Aluksi näkyy 1×1- ja 2×2-symboleja; suuremmat syntyvät vierekkäisten kelojen yhdistyessä pyörinnän aikana. Jokainen näkyvä ruutu lasketaan linjoihin ja Scatter-määrään.",
    "6×6-ruudukossa on 50 kiinteää linjaa. Samojen symbolien on jatkuttava vasemmanpuoleisimmalta kelalta. Vain linjan suurin voitto lasketaan.",
    "WILD-muunnos",
    "Kuraattori yrittää muuttaa jokaisen hahmon WILD-symboliksi. Kukin yritys onnistuu tai epäonnistuu; suuri hahmo muuttuu kokonaisena lohkona. Peruspelissä toiminto on satunnainen, ilmaiskierroksilla sitä yritetään joka kierroksella. WILD syntyy vain muunnoksesta.",
    "Vähintään 5 näkyvää Scatter-ruutua antaa 6 ilmaiskierrosta. 2×2-Scatter lasketaan 4 ruuduksi. Scatter ei maksa erikseen eikä käynnistä uusia ilmaiskierroksia.",
    "6 kierrosta alkaen ×1:stä. Jokainen näkyvä muunnettu WILD-ruutu antaa 1 pisteen.",
    "9 kierrosta alkaen ×2:sta ja 12 alkupistettä. Muunnoksen todennäköisyys on sama kuin FREE GAME -tilassa.",
    "Jokaiset 12 pistettä lisäävät 3 kierrosta ja nostavat kertoimen: ×1, ×2, ×3, ×5, ×8, ×12. ×12:n jälkeen jokaiset 12 pistettä antavat yhä 3 kierrosta. Uusi kerroin koskee nykyisen kierroksen kaikkia linjoja. Pisteet säilyvät toiminnon loppuun.",
    "WILD korvaa kaiken paitsi Scatterin. 6 WILD-symbolia linjalla antaa 25× ennen toimintokerrointa; 3–5 WILD-symbolia ei maksa.",
    "Vain linjan korkein tulos lasketaan. Suurin kokonaispalkinto: {max}×."
  ],
  "hi": [
    "बड़े सिंबल",
    "सिंबल 1×1 से 6×6 खाने लेते हैं। रील पर पहले 1×1 और 2×2 आते हैं; बड़े सिंबल घूमती हुई पास की रीलों के जुड़ने से बनते हैं। हर दिखने वाला खाना लाइन और Scatter की गिनती में शामिल है।",
    "6×6 ग्रिड में 50 तय लाइनें हैं। एक जैसे सिंबल सबसे बाईं रील से लगातार जुड़ने चाहिए। हर लाइन का केवल सबसे बड़ा परिणाम गिना जाता है।",
    "WILD रूपांतरण",
    "क्यूरेटर हर पात्र को WILD बनाने की कोशिश करता है। हर कोशिश सफल या असफल हो सकती है; बड़ा पात्र एक पूरे ब्लॉक में बदलता है। बेस गेम में यह कभी-कभी और हर मुफ्त स्पिन में कोशिश होती है। WILD केवल रूपांतरण से बनता है।",
    "कम से कम 5 दिखने वाले Scatter खाने 6 मुफ्त स्पिन देते हैं। 2×2 Scatter को 4 खाने माना जाता है। Scatter अलग भुगतान नहीं देता और मुफ्त स्पिन फिर शुरू नहीं करता।",
    "×1 से 6 स्पिन। बदला हुआ हर दिखने वाला WILD खाना 1 अंक देता है।",
    "12 शुरुआती अंकों के साथ ×2 से 9 स्पिन। रूपांतरण की संभावना FREE GAME जैसी है।",
    "हर 12 अंक पर 3 स्पिन जुड़ते हैं और गुणक ×1, ×2, ×3, ×5, ×8, ×12 तक बढ़ता है। ×12 के बाद भी हर 12 अंक पर 3 स्पिन मिलते हैं। नया गुणक मौजूदा स्पिन की सभी लाइनों पर लगता है। अंक फीचर खत्म होने तक रहते हैं।",
    "WILD, Scatter को छोड़कर सभी सिंबल की जगह लेता है। लाइन पर 6 WILD फीचर गुणक से पहले 25× देते हैं; 3–5 WILD भुगतान नहीं देते।",
    "हर लाइन का केवल सबसे बड़ा परिणाम गिना जाता है। अधिकतम कुल इनाम: {max}×।"
  ],
  "ar": [
    "الرموز الكبيرة",
    "تشغل الرموز من 1×1 إلى 6×6 خانات. تظهر أولاً رموز 1×1 و2×2، وتتكون الأكبر باندماج البكرات المتجاورة أثناء دورانها. تُحتسب كل خانة ظاهرة للخطوط ولرموز Scatter.",
    "تضم الشبكة 6×6 خمسين خطاً ثابتاً. يجب أن تتصل الرموز المتطابقة بدءاً من البكرة اليسرى. تُحتسب أعلى نتيجة فقط لكل خط.",
    "التحويل إلى WILD",
    "يحاول أمين المتحف تحويل كل شخصية إلى WILD. قد تنجح كل محاولة أو تفشل، وتتحول الشخصية الكبيرة كتلةً واحدة. قد يحدث ذلك في اللعب الأساسي وتُجرى المحاولة في كل دورة مجانية. لا يظهر WILD إلا بالتحويل.",
    "تمنح 5 خانات Scatter ظاهرة أو أكثر 6 دورات مجانية. يُحسب Scatter بحجم 2×2 أربع خانات. لا يمنح Scatter جائزة منفصلة ولا يعيد تفعيل الدورات المجانية.",
    "6 دورات تبدأ عند ×1. تمنح كل خانة WILD محوَّلة وظاهرة نقطة واحدة.",
    "9 دورات تبدأ عند ×2 مع 12 نقطة مسبقة. احتمالات التحويل مماثلة لـ FREE GAME.",
    "تضيف كل 12 نقطة 3 دورات وترفع المضاعف عبر ×1 و×2 و×3 و×5 و×8 و×12. بعد ×12، تستمر كل 12 نقطة في إضافة 3 دورات. يُطبق المضاعف الجديد على كل خطوط الدورة الحالية. تبقى النقاط حتى انتهاء الميزة.",
    "يحل WILD محل كل الرموز عدا Scatter. تمنح 6 رموز WILD على خط واحد 25× قبل مضاعف الميزة؛ ولا تمنح 3–5 رموز WILD جائزة.",
    "تُحتسب أعلى نتيجة فقط لكل خط. الحد الأقصى لإجمالي الجائزة: {max}×."
  ]
};
export const gameRulesText = (lang: RulesLang, T: Terms, social: boolean): GameText => {
 const key = social ? 'en' : lang;
 const t = COPY[key];
 return {
  lightTitle: t[0], light: [t[1], t[2]], beamsTitle: t[3], beams: t[4],
  scatter: () => t[5], tiers: [t[6], t[7]], ladderTitle: LADDER_TITLE[key], retrigger: t[8], wild: t[9],
  symbols: { W: 'WILD', ...(key==='zh'?theme.symbol_names_zh:theme.symbol_names) }, ptSpecial: '',
  ptFoot: (max) => key === 'en'
   ? `Only the highest result on each line is ${T.paid}. Maximum ${T.payout}: ${max}× ${T.baseBet}.`
   : t[10].replace('{max}', max),
 };
};
