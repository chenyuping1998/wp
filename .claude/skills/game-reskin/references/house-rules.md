# Stone 的固定規則（所有遊戲、每一款都適用）

每一條都是 Stone 說過「以後都要這樣」的規則，或同一個錯在兩款以上出現過。新遊戲從第一天就照做；
不要等被退件或被截圖才補。SKILL.md「製程總表」的索引指到這裡，這裡寫出處、做法和驗法。

和遊戲規格衝突時，Stone 當下的指示優先，並回頭更新這份。

## 目錄

- [A. 規格、數學、用語](#a-規格數學用語)
- [B. 角色](#b-角色)
- [C. 符號與背景](#c-符號與背景)
- [D. UI 與下注列](#d-ui-與下注列)
- [E. 數字與文字](#e-數字與文字)
- [F. 美術需求單與分工](#f-美術需求單與分工)
- [G. 商店圖、打包、上傳、送審](#g-商店圖打包上傳送審)
- [H. 已上線的遊戲、姊妹作、回報方式](#h-已上線的遊戲姊妹作回報方式)

---

## A. 規格、數學、用語

**A1. RTP 每個模式 96.00–96.10%，同一款內主遊戲最低、購買依價格遞增**（10-11、10-15）。例：96.04／96.05／96.06／96.08。全部模式同一個數字是錯的；主遊戲不要放在 96.10。不同遊戲可以用同一組數字。驗：`scripts/preflight.py --upload`（讀 `stakecli compliance`）。做法見 `math-retarget.md`。

**A2. 盤面「A×B」＝ A 列 × B 行**（10-27）。列是橫的 row，行是直的 column（＝輪）。「5×6」＝ 6 輪、每輪 5 格、共 30 格。Hypno Monkey 曾讀反，數學和前端整個重做。收到盤面尺寸先複述「A 列 × B 行（B 輪、每輪 A 格）」再動工。

**A3. 用語**（讀錯過、重跑過最佳化的）：

| Stone 說 | 意思 | 不是 |
|---|---|---|
| odds／賠率 | `game_config.py` 的 paytable 數值 | 命中率、最佳化切片的 hit-rate |
| feature | 這款的招牌機制（擴展 Wild、整盤大框…） | 免費遊戲觸發率 |
| 小圖／小圖騰 | 低分符號（A／K／Q／J） | |
| 大圖／大圖騰 | 高分符號 | |
| 輪 | 一條轉輪（reel／column） | 一次旋轉 |
| 手 | 一次旋轉（spin） | |
| 高均率 | 權重中「贏分高於該模式平均」的佔比 | 命中率 |
| 打包 | stage 到 `upload/<Game>/` 就停 | 壓 zip、上傳 |
| 上傳 | 用 stakecli 推到平台（plan → execute → publish；未上線的遊戲改完直接做，見 G4a） | 打包 |
| 上線 | 平台核准 | 已 publish |
| 換畫風 | 整個畫面全部換（見 D5） | 只換符號 |
| 摳爹 | Codex（生圖那邊） | |
| 第三版／第四版 UI、「新版 UI」「像酸黃瓜那樣」 | 下注列 v3 `MummyBar`／v4 `SplitBar`；新版＝v3，也是預設（見 D2） | |
| 照抄錄／動作完全一樣 | 眼睛看到的動作一樣（見 B10） | 骨頭名稱逐一對應 |

**A4. 自己的機制要自己對 books 驗**：工具鏈只證明 RTP 和內部一致，不知道說明頁答應了玩家什麼。寫二十行腳本走過 books 驗每一句（`review-findings.md`「The maths bug that survived three submissions」）。文案也是對 books 驗，不是對規格（SKILL.md step 6、step 9）。

**A5. 照參考遊戲的規格或節奏時**，整套只用同一款的時間（混用多款會節奏不一致）；只搬規格與節奏，不搬素材；Stake 做不到的機制（跨局狀態、玩家選擇影響結果）直接列進 SPEC 的「做不到」清單。細節在使用者層的 `xinstar-spec` skill。

**A6. 每款新規格先講定「期待點」，表演時特別放大**（11-12，Stone：「以後製程要思考溝通好該規格的期待點，在表演時著重強調」）。期待點＝玩家玩這款時會「等著它發生」的那一兩拍，通常是招牌機制最有戲的那一瞬間。例：龍潮＝龍王丟出高倍數珠（x100 以上）；Wild Alchemy＝大格圖騰、角色施法變牌（一格一格揭曉轉成 WILD）。
- **開工就定**（問卷 6b）：SPEC 開頭列 1–3 個期待點，每個寫：什麼時候發生、多常出現（數學數字：每幾手看得到一次、出現時有派彩的比例）、玩家在等哪一拍、表演怎麼放大、要哪些美術與音效。Stone 對這一節回「對」，SPEC 才算過。
- **數學要讓它看得到**：很少出現的期待點等於沒有。龍潮 math v2 讓沒派彩的 x100+ 珠約每 12 手出現一次；Wild Alchemy 方案 B 把施法次數加倍。這兩款都是發布後才補，以後在 SPEC 就和 Stone 對好頻率。
- **表演比一般中獎明顯一級**：出手前有預兆或蓄力，讓玩家知道要來了；出手那一拍有角色動作、音效，夠大時整個場景震動；結果落定後停一下，讓玩家看清楚數字或變化；分級遞增，越大越誇張（最高級要和次高級看得出差別）。同時發生的其他演出讓位，不搶畫面。turbo 可以縮短，但那一拍仍要讀得到（照參考遊戲 turbo 改的值，不整段加速）。Wild Alchemy 的施法揭曉原本像一起翻，Stone 11-11：「要像星城那樣一格一格揭曉才有期待感」。
- **需求單**：每個期待點的預兆、出手、命中、各級要的圖、特效、音效，在第一版需求單就列齊（`art-request-rules.md` §2 第 9 項）。
- **驗**：每個期待點的每一級，用真 book 在實機錄一段（桌機＋直式），和一般中獎並排比；回報時附上片段（驗收矩陣「狀態」一列）。
- **例外**：換皮沿用自家已經有的機台、機制沒變（例：Capo → Turf War、Go Banandit → 相撲猴），表演已經在了，不用另外做。換皮時加了新機制或改了機制的，新的那部分照這條做。

**A7. turbo 不是一味加速：期待點照樣要演好**（11-15，Bounty Blade：「turbo時no win的節奏太快 玩家根本看不出盤面是什麼就刷過去了」「turbo時對決可以慢一點點」「turbo時火焰外框預中效果也太倉促 turbo時該讓玩家期待的還是要表現好 不要一味的加速而已」）。turbo 只壓縮沒有懸念的部分（轉輪轉動、線獎重播、面板進出）；玩家在等的那一拍（A6 的期待點：預中外框、聽牌慢停、倍數砸下／翻牌、對決白閃前、大獎升級）保留大部分長度和音效，最多快到一般的 0.6–0.8 倍。沒中獎的盤面在 turbo 也要停約 0.5 秒讓人看清楚（自動轉與免費遊戲每一手之間都是）；0.5 秒是**總長**，每手結束本來就有的停頓（如 ROUND_END_HOLD）算在裡面，不要另外再疊（11-17 Obsidian Sun 疊成 0.8 秒，Stone：「主遊戲 turbo 節奏有點慢」）。上線版每手還要等網路：要結果的請求在舊盤面開始掉出時就送、end-round 和每手結束停頓同時跑，不要排在動畫後面（共用 utils-xstate createPrimaryMachines；本機 mock 用 &latency=250 量）。照星城抄錄的 turbo 數字也一樣：抄錄是參考，不是理由。驗：turbo 自動轉錄一段，空盤、聽牌、每種期待點各看一次。

**A8. 新做或重跑模擬的數學，主遊戲標準差 20–50**（12-03，Stone 選「從下一款開始 ≥20」）。
- 出處：`docs/revenue-levers-2026-12-03.md`。同一家工作室裡，主遊戲標準差 ≥20 的新作玩家數中位數約 1.08 倍；衝到 1,000 名玩家的比例是 16.9%，標準差以下的是 11.6%（218 個團隊）。我們 11 月前多數只有 9–18。
- 效果是小幅改善，不會改變量級。
- 上限 50 是 `stakecli compliance` 2-star 的主遊戲波動範圍。
- RTP 照 A1 不動：同團隊內 RTP 拉到 96.6% 以上沒有差別（0.98 倍），卻確定少收 17%。
- 最高倍數不必為此拉高：同團隊內 >20,000× 是 1.04 倍。
- 不追溯：已上線、已過審的不動。換皮只重新加權 RTP、沒有重跑模擬的，沿用來源的標準差，但 SPEC 要寫出數字。
- 量發布檔，不信估計（12-04 Starboard Sweetheart）：SDK 最佳化器會守住每個 fence 的機率和均值，卻把 FG／BONUS fence 擠成窄分布，主遊戲標準差從估計的 28 掉到 10.7，大獎頻率也跟著掉。做法：`math-sdk/games/YachtParty/design/natural_features.py` 接在 run.py 最佳化之後，把特色 fence 和一般遊戲 fence 都還原成模擬的自然分布（兩個平因子保住機率和均值，RTP 不動）。一般遊戲也會被擠歪：贏不到 1 倍的比例從 61% 變成 89%。
- 驗：`stakecli compliance upload/<Game>/math | grep '"base" volatility'` 的 sigma 在 20–50。SPEC 的機制數字一節寫目標值。

**A9. 建議：新機的免費遊戲／BONUS 週期先抓 150 手以內**（12-04，Stone：「以後的新機都先暫定150內」「不用擋 只是建議」；同日把相撲猴調到 100、Tunnel Teller 80、Hairpin Heat 120）。是建議起點，不是閘門：preflight 不檢查、超過也不擋，照該款規格可以不同，SPEC 寫明理由即可。
- 指主遊戲自然觸發的平均間隔，量**發布後**的機率表（book 依權重加總，含封頂局），不是最佳化設定的 `hr`、也不是原始模擬：相撲猴設 hr 276，發布後實際是 253。
- 開工問卷和 SPEC 的機制數字一節寫目標週期；購買模式不受這條限制。
- RTP 不變，所以週期短，單場平均就小。先保住大場面「每手」的機率（例如 100 倍以上、招牌事件），多出來的場次給小場；主遊戲裡已經定好頻率的事件（如倍數礦石、賽車、對決）也不動。數字要附給 Stone：單場平均／中位數、10 倍以下的比例、至少回本幾手一次。
- 和 A8 互相拉扯：週期越短，主遊戲標準差越低（相撲猴 15.98→12.94），兩條都要看。
- 已有的做法可以照抄：只重配主遊戲機率表的後處理，接在 run.py 的最佳化之後，可重跑也不會疊加。範例 `math-sdk/games/SumoMonkey/fg_cycle_profile.py`、`TunnelTeller/design/bonus_cycle.py`、`hairpin_heat/design/fg_cycle.py`。
- 不追溯：已上線的不動。
- 參考量法：上傳前用發布檔量平均觸發間隔，數字寫進 SPEC／回報（不擋）。

---

## B. 角色

**B1. 每款兩隻角色：MG 一隻、FG 一隻，兩個不同的人**（09-28）。同一人換打光不算。換人發生在 FG 開場／結束的轉場底下，不在轉動中、不在中獎時。例外要 Stone 明講（Hard Time 10-20：兩隻同時站盤面左右）。兩隻都不是高分符號的肖像。

**B2. 人物一律一眼就是成年人**（11-10，Engine self-check [217]）。需求單和提示詞不寫「學徒、小徒弟、少女、少年、小～」、不寫 apprentice／girl／boy／young；直接寫年齡（三十歲以上）和成人特徵（鬍子、皺紋、成人臉型與比例），提示詞加 `mature adult, not a child, not a teenager`。收圖第一步先看年齡（66 px 和放大都看）；有疑慮整張退、改角色設定重畫，不修臉。Wild Alchemy 的 H3「學徒」、H4「小徒弟」、FG「人造人少女」就是這樣畫成青少年。`scripts/preflight.py` 會掃需求單用字。

**B3. 先定動作，再定生圖姿勢**（10-27）。寫需求單前列出每隻要做的動作（預設六個＋這款的 reaction、cut-in、開場卡），照 `~/tools/spine-generator/docs/生圖交付規格.md`「第 0 步」把每個動作對姿勢的要求寫在需求單開頭，並確認模板做得到。相撲猴因為先生圖才想動作，生了兩輪才能動。

**B4. 零可見缺陷才算完成**（10-25，全文在 SKILL.md 開頭與 AGENTS.md）。殘影、白邊、碎片、肢體分離、接縫露底、破口、錯誤輪廓任何一個還看得到就不能回報完成、交件或打包。

**B5. 角色面向盤面**（09-27；之後在 Capo 09-28、Dragon Tide 11-09 又各錯一次）。站盤面右邊就面向畫面左邊。三次都錯在「看圖判斷」：
- 需求單寫明朝向。
- 裝進遊戲時查程式有沒有翻面（Capo 系 `Cast.svelte` 的 `flip`／`MIRROR_TO_FACE_BOARD`／`FACES_BOARD_AS_DRAWN`）。
- **不要用原圖、縮圖或裁切圖判斷朝向，也不要用道具或手在哪一邊判斷。** 把角色放進遊戲截圖，原尺寸看**臉（眼睛、鼻子）**朝哪裡。
- 角色出現的每個地方都要看：盤面旁、feature 卡、loading、開場卡、商店圖。

**B6. 角色本體和它演出的一切都不壓盤面**（09-25、10-04）。固定偏移量不行（手臂寬度每隻不同）。每個 `CastFigureMesh` 用 `innerEdge={boardInkRight}` 夾住墨跡範圍加動作餘量；側欄太窄就不畫，不是縮到看不見。**表演也算**：笑聲的「HA!」字、星星、對話、丟出去的道具都要夾在側欄內，用最大尺寸的半寬去夾（Go Banandit `Mascot.svelte` 的 `placement.minX/maxX`）。出拳可以稍微伸進盤面（Hard Time 10-20），待機和本體不行。驗：16:9、16:10、4:3（側欄最窄）各取動作中的格。

**B7. 角色不被背景吃掉**（10-01、10-04）。限色畫風的角色和背景用同一組墨色，人會溶進去。MG、FG 背景各看一次。**修背景，不是在人後面墊東西**：把背景往紙色退（整體約 25%，角色站的那三分之一漸進到約 45%，平滑漸層、沒有邊），角色後面的背景不加網點或紋理。Stone 不要人物後面有淡色面板或聚光圈（「怪怪的白底」）；硬邊墨色位移陰影可以。之後若拿掉描邊或陰影，同一次修改要補回別的分離手段。

**B8. 任何動作都不能有不合理的關節角度**（10-29）。手腕後折、手掌接在前臂中段、手肘反折、換手圖後手腕對不上袖口都算。交件或改動作後，用正式 rig 每 0.12 秒渲染全部動作排成表逐張看；數字和檢查器不能代替。修法與 Spine JSON 的坑：
- bezier `curve` 是**絕對值** `[t1, v1, t2, v2]`：只改 `value` 不改控制點，每段都會盪回舊姿勢（Hypno FG 手臂一圈 85 次反向）。用「每格方向反轉次數」檢查，不是看靜態格。
- 兩節 IK 把手舉過頭會讓手肘翻面、前臂轉一圈。舉手類動作把 IK mix 設 0、直接 key 上臂和前臂：手肘先上、前臂最後伸；放下時手肘先彎。IK 目標 ≤ 約 1.05 倍臂長。
- **換圖只能在「畫好的彎度」出現**（2026-12-03 Delft Tulips，Claude 複查 10 項全在換圖格；Stone：「這東西修好以後不能再犯」。取代 11-13 的「同一組骨架角度換圖、骨頭不跳」——那句正是病因：舉手圖在手肘還打直時就換上，再在 0.05 s 快揮裡彎 80°，2–3 格前臂橫出、手離開袖口、肩頭碎片）。舉手、出拳等換圖只畫了一個彎度，所以：① 換上那一格骨頭**一步**到換圖畫的姿勢（前一鍵 `stepped`，沒有中間格），換回那一格一步回到放下圖的姿勢——照黑帝斯「在揮得最快那格換」；② 換圖在畫面上的整段，換圖肢體下一節（手肘、手腕）維持畫的彎度（容許 ±20°），上一節（肩、髖）照動作走；③ 過渡格不准讓換圖肢體在空中僵直甩（11-13 Stone：「人物四肢不可以有任何不合理的角度跟動作」）——放下圖照自己的路徑抬到換圖點，換圖後不再揮。做法 obsidian-sun `art/cast-delft/tools/swap_cut.py`（finish_rig 接在最後）。**preflight A17**（`scripts/check_swap_pose.py`）掃遊戲裡每個 Spine 骨架：換圖期間手肘／手腕偏離超過 20° 就 FAIL；12-03 舊版 Delft 10 FAIL、修好 0；當天 Static Shift、Tunnel Teller 大獎手圖也被抓到。人物不是 Spine JSON 的（相撲猴、Hard Time）照 B8 逐格看換圖前後各兩格。遊戲裡被逐格手繪取代、骨架那段根本不顯示的動作（Static Shift `castBigWin.ts`、Tunnel Teller `castDrawn.ts` 的大獎）寫進 `<app>/design/swap_pose_overrides.json`（骨架路徑 → clips＋why），A17 改報 INFO；宣告前先在程式裡確認逐格圖涵蓋該角色、該動作且開局前已載入。
- **靜止畫面要逐像素等於核准母圖**，不是等於拆層輸出：拆層的補畫可能把畫在後面的肢體整片蓋掉（Obsidian 11-13 扠腰手臂被直線邊補丁蓋住）。交件前跑「圖層合成 vs 母圖」比對（obsidian `tools/master_diff.py`），再逐格掃一次浮動碎片（`tools/float_check.py`）；手腕、手肘轉到動作的最大角時，被拳頭／道具／前臂蓋住的地方要是連續的肢體，不是碎塊。
- **切線不能露出來**（Obsidian 11-13 晚：MG 小腿被圍裙多邊形切成直線、豹皮被腿多邊形切開、FG 辮子層帶著肩上羽毛；浮動碎片和靜止比對都抓不到）。拆層的分界要落在畫好的邊上（不同材質之間：用材質分類或分水嶺貼邊，不用多邊形直線）；同一片連續的東西被拆成兩層時（膝蓋、肩披和披風）要有重疊與補底。交件前跑接縫偵測（obsidian `tools/seam_check.py` ＋ `seam_summary.py`）：每格列出露出來的切口／被蓋住的邊，逐一看圖判定，沒有解釋的群不能交件。重拆後清掉舊的「原件」暫存（obsidian `layers_up/orig/`），否則後段工具會把舊圖層蓋回去。

- **量畫出來的手，不是骨頭**（2026-11-20 Static Shift，Stone「手平舉的手好像有點怪怪的 主遊戲跟免費遊戲都是 要驗出這種不合理的樣子或角度」）：手腕骨 0°、手肘 5° 也可能是錯的——換上的手圖畫成下垂、或在手臂還垂著時就換上「指」的手（指地板），0.12 秒表剛好有那兩格也被放過。從此每次角色交件、改動作、改手圖、上傳前跑 `scripts/limb_pose_dump.mjs`＋`scripts/check_limb_pose.py`（每 1/60 秒：食指軸對前臂 ≤12°、指向在水平下 40° 到上 60° 且朝盤面、手腕後手掌寬 ≥ 前臂 0.72 倍、手腕後沒被手蓋住的前臂 ≤ 0.05×前臂寬²、手肘不穿過伸直），FAIL 不交件；兩隻角色（MG＋FG）都跑；遊戲不播的動作用 `--skip` 排除並寫明原因。門檻是拿 Static Shift v19（壞）對 v21（好）定的。換手圖只在手臂到位時出現，途中用攤開手；手圖方向錯就把角度畫進圖層；手比前臂細就加一張收窄手腕的前臂一起換，靜止扠腰不動。

**B9. 修關節不可用直線切輪廓；一隻有問題，兩隻同部位一起查**（10-30）。全文在 SKILL.md 開頭。回報完成前，被點名的那隻和另一隻都要在遊戲裡（桌機＋直式）看過。
- **修一個部件，會被它露出來的鄰居也要查**（相撲猴 11-11「變成手有缺角」）：拿掉軀幹腋下的「葉子」後，原本被它擋住的上臂手肘下凹口在出拳時露出來，我只看了軀幹就上傳。隱藏區被露出的邊也是輪廓，一樣不可直線切，要用一條樣條曲線重畫。
- **交件、上傳前跑輪廓逐格比對**：`scripts/silhouette_diff.py <上一個發布版的逐格渲染> <新版逐格渲染> <輸出> --mirror`，它把每一格「身體變背景（LOST）／背景變身體（GAINED）」的每一塊都裁成前後並排；按部位分群後**每一群都要看過、說得出是有意的改動**，不能只看被點名的那一處。

**B10.「照抄錄」＝看起來是同一個動作**（09-17）。用抄錄的原始數值，不要「參考後自己詮釋」；本地閘門和抄錄數值衝突時，先懷疑閘門。逐名稱照搬和實際姿勢對不上時，兩種都渲染成並排 GIF 讓 Stone 選。

**B11. 拳套等手部道具疊在頭前面；身體層畫了袖肩時，壓在手臂上的那段不描邊**（10-28、11-07）。前者見 `spine-character`；後者見 `hacksaw-character-motion` 的零缺陷段落（紅藍染色檢查法、`fix_shoulder_ink.py`）。兩條都在需求單第一版就寫。

**B12. feature 演出裡的角色要會動**（10-16）。cut-in、開場／結束卡、升級疊層、獎牌上出現角色時，不能是一張只會滑動的靜態圖。拆層＋照那一拍的時鐘做預備、出手、收勢（SKILL.md step 5 第 6 項）。

**B13. 改動作不能讓角色在遊戲裡變小**（11-09）。側邊角色的縮放由動作包絡寬度決定；出拳加長 → 包絡變寬 → 角色自動縮 6%。改完量包絡寬度並和上一版比遊戲內 scale（`mesh-cast-rig` `references/layered-weighted-mesh.md` 第 10 點）。

---

**B14. 體型寫成數字，全身定稿圖先給 Stone 點頭**（酸黃瓜 10-21「太瘦」、相撲猴 11-07「四肢太細」、Capo 10-04「太細長」，三次都是整組重畫）。四肢與軀幹寬度對頭寬、肩寬腰寬對身高；回來先量。體型或姿勢不對就重生，不用程式角度補超過一輪，不用像素拉寬。

**B15. 動作幅度跟著事件頻率**（Static Shift 10-22，Stone：「FG 人物連線的動態太大」）。每一手都會觸發的反應用腳不離地的小動作；跳躍、大動作只給大獎或進場。待機照 Iron Jaw 的做法：2 秒、軀幹帶動、腳釘在地上。

**B16. MG 和 FG 各有自己的動作**，不整套共用一張動作表，也不沿用來源遊戲的動作檔（Go Banandit 10-04 Poor animations ×2）。

**B17. 換角色或換姿勢時，角色出現的每個地方一起換**：盤面旁、FG 開場與結算卡、loading、buy 卡、cut-in、大獎牌、規則頁、縮圖、封面。漏換發生過六次以上（Hard Time 的開場卡留著退役的角色、相撲猴換粗四肢後商店圖還是舊的）。

**B18. 角色進「動作修正入口」，上線就移出**（2026-11-17）。Stone 用 `/Users/stone/stake-engine/qc-hub/` 的入口網頁（雙擊 `開啟動作修正.command`）選遊戲、選角色，在動作修正器裡調動作，按「存到遊戲」把修正檔寫回遊戲資料夾。所以：新遊戲的角色一做出 Spine 4.3 骨架、裝進遊戲，同一輪就把兩隻加進 `qc-hub/games.json`（寫遊戲實際在用的骨架與圖，用 Bounty Blade、相撲猴那幾筆當範例；或用入口頁的「掃描工作區」加）；遊戲上線（平台核准，H1 的定義）就在入口按「已上線，移出清單」或把 status 改成 live。Stone 說「修正檔好了」時，照那筆的 apply 套用（相撲猴是 `node design/sumo_qc.ts`，其他是 `spine-motion qc`），重新產生動畫的流程也要接上這一步，再照 B4 逐格驗收。說明：`~/tools/spine-generator/docs/動作修正器.md`。

**B18a. 入口「存到遊戲」只調動作、改了就待驗收**（2026-11-22）。入口 11-22 起換成協作者的骨架編輯器（我們的分支 `claude/rig-editor-ours`，程式在 `~/tools/spine-generator-rig`，雙擊的 `開啟動作修正.command` 已指過去）：「看動作・調整」直接改遊戲用的骨架、「存到遊戲」直接寫回。兩條 Stone 定的規矩：
1. **只調動作**：我們的人物播放程式只吃骨頭動作（Bounty／Static Shift 遇到網格會讓人物整隻不見，黑曜／Hypno／龍潮不讀骨架裡的圖），所以清單角色預設 `edit: motion`——特效層、新圖、網格、造型、約束、改設定姿勢、刪改原本的動作都擋（編輯器收起來、存檔再比對一次）。真的要加光加圖＝先改那款遊戲的播放程式，再把那筆改 `edit: full`。
2. **改了就待驗收**：每次「存到遊戲」或「還原」改到檔案，`qc-hub/pending-acceptance.json` 記一筆；`preflight.py` **A15** 看到正在打包的遊戲有待驗收就 FAIL。Stone 說「入口有改」或 preflight 擋下時：`node ~/tools/spine-generator-rig/bin/spine-motion.js hub-pending` 看改了哪幾支、基準是哪一版（`rig-backup/` 裡），照 B4＋本檔角色驗收規則跑（全部動作逐格、關節與最大彎曲、`check_limb_pose`、`silhouette_diff` 對基準版本、遊戲裡桌機＋直式手機），沒問題才 `hub-accept <遊戲id/角色id> --note "證據在哪"`。數字健檢分數不算驗收。
**入口的修改只存在遊戲那份骨架裡，產生骨架的流程重跑就會蓋掉**，驗收時要把修改併回來源，並更新各款的版本基準（11-22 查）：相撲猴 `check_sumo_motion.mjs` 拿 `sumoMotion_*.json` 比動作、黑曜 `check_cast_revision.mjs` 和 Hypno `check_assistant_revision.mjs` 比骨架雜湊——入口一改 `pnpm build` 就失敗，驗收時一起更新基準；Bounty（`design/build_game_cast.py`）、Static Shift（`design/cast_v2/build_game_cast.py`）、Hard Time（`design/cast_v6/finalize.mjs`）的 build 會過，但重跑那支腳本就把入口的修改洗掉。相撲猴的 `apply`（`.base.json` 修正檔流程）重跑也一樣會蓋掉。已上線的遊戲入口不給寫（403）。說明：`~/tools/spine-generator-rig/docs/骨架編輯器.md`「只調動作與待驗收」。

---

**B18b. 動畫產出後直接跑 Claude API，報告納入角色驗收**（Stone，2026-11-28）。改完骨架、換手圖、手繪逐格或播放順序，產出遊戲實際用的角色資料後，製程直接呼叫 `qc-hub/claude-review/pipeline.py after-render <game-id>`：先以最新骨架／圖集重新渲染，再用 Claude API 看手腕、肘膝、接縫、換圖、循環與收勢。手繪演出要使用遊戲自己的 sequence／holds，不能只查已被替換的骨架動作。相同內容版本重用報告，不重複扣款；失敗不自動重試，缺金鑰、預算不足、API 中斷、來源又改或格式不支援都記未完成。
- 現有入口由 `qc-hub/claude-review/install_pipeline.py` 掛 hook（角色 runtime packer、相撲猴 exporter、Hard Time install、共用角色 GIF 與逐格 atlas）；新增遊戲／新產出入口時，同輪確認 hook 位於**最後寫完遊戲角色資料之後**，不要只開監看取代接線。來源尚未同步到遊戲時，不得拿舊 runtime 的報告當新角色證據。
- 報告與逐項確認放 `qc-hub/claude-review/acceptance/<game-id>.md`。API 查完不等於角色驗收過；可見缺陷照 B4 修來源再重出，疑似誤報需逐格／實機確認，使用 `pipeline.py resolve <game-id>/<character-id> --finding <id> --note "理由與證據"` 逐項記錄（同一個理由確實適用的多項可重複 `--finding`；`pipeline.py findings <game-id>` 列待確認清單），不可把真缺陷標成非缺陷。
- **12-01 起（複查器第二版）**：每個疑點再由第二輪查證看大圖、相鄰格與 60 fps 量測；判定「非缺陷」的移到報告的「第二輪查證判定非缺陷」區，**不擋打包但照列**，驗收時仍要掃過。60 fps 量測抓到的關節間隙、部件消失、單格錯位、重疊圖換序、手腕量測明顯超標，就算第一輪沒報也一定送查證；單一肢體一格跳超過身高 2.5% 的不能被第二輪自行排除。風格意見（節奏、預備、表情、腳不動）只進「風格建議」，不擋。逐格證據 SHA-256 完全相同的動作沿用前次結果與人工確認，不再扣款。
- **12-01 起，複查器自己的程式／提示詞更新不再讓報告失效**：A16 與 hub-accept 只比對遊戲角色內容（骨架、圖、逐格圖集、播放程式）；只有規則變了時 gate 會註明「由較舊的複查規則產生」，下次動畫產出才用新規則重查，要立刻重查就 `after-render <game-id> --force`。
- `preflight.py` **A16** 只讀當前版本檢查紀錄，打包時不額外呼叫 API；`spine-generator-rig` 的 `hub-accept` 解除待驗收前也核對當前報告、全角色範圍與未處理問題，並把 Claude 報告路徑附到原本的人工作業紀錄。B18a 的 A15、逐格、silhouette_diff、桌機與直式實機驗收照常保留。
- 導入當下未改動的舊版本記為起點；之後角色內容一改就失效。新登記遊戲沒有起點豁免，需完成首次 API 複查。月額度預設 US$90、每次 US$2（僅本工具的本機估算）；超過就保持未完成。改複查器的提示詞、量測或證據圖之後，先跑 `qc-hub/claude-review/eval_replay.py`（重播人工判定的誤報＋植入 7 種真破圖，約 US$1.9），誤報沒增加、植入的破圖全抓到才算改好。

## C. 符號與背景

**C1. 每個符號在停輪的盤面上都有自己的待機表演**（10-27，Turf War 5.3 分「too static」）。常駐的小循環＋每 4–8 秒一次的招牌動作，每個符號不同、依格子錯開。1% 的呼吸不算。build 鏈要有 `check_symbol_idle.mjs`（SKILL.md step 4「The symbols live too」）。

**C1b. 大圖騰和 feature 圖騰的招牌動作用逐格畫：畫的內容自己會變，每款都要**（11-19，Stone：「跟競品比起來我們圖騰都太靜態」→ Bounty Blade 鬼面張嘴咆哮、懸賞令被風掀起，front v12 →「這個要寫進 skill 以後每款都要」）。整張圖位移、旋轉、縮放做不到張嘴、倒酒、紙捲起；這一塊用生圖畫。
- **範圍**：每款的大圖騰（H1–H5）和 feature 圖騰（Wild、Scatter、收集／特殊圖騰）每個都要；小圖騰（A K Q J）不做（它們本來就要退後）。新款在第一批美術單就開（F2）；未上線的既有款 11-19 定先做 Static Shift、Plumed Altar、Pickle Panic，Sumo Monkey／Hypno Monkey／Turf War／Hard Time 等 Stone 看結果再定；已上線的不動（H1）。
- **用在哪**：一次性的短動作——停盤時的招牌動作（取代 C1 那個「整張抖一下」）、中獎、feature 圖騰落地。常駐的小循環照 C1 用程式（逐格慢循環線會抖）。
- **規格**：一個動作 8 張，第 1、8 張就是現有的圖，生圖只畫第 2–7 張；**8 張就夠，不補中間格**（Stone 看 8 張的並排影片說「好像夠了」）。只會剛體擺動的零件（穗子、吊繩、布尾以外的牌子本體）不畫動作，從原圖切件由程式擺。不動的部位一律用原圖像素。遊戲加在圖上的東西（WILD／SCATTER 緞帶、VS 字、數值牌）不能擋住動作，也不能被動到。
- **做法與坑**：`references/frame-animation.md`「圖騰也可以用」；實例與腳本 `new-games/bounty-blade/art/2026-11-19-symbol-frames/`；遊戲端 `symbolFrameAct.ts`＋`SymbolArt.svelte`（陰影、描邊要跟著換）。`check_symbol_idle.mjs` 認得 `frames: true`；`preflight.py` A14 沒找到逐格動作會 WARN。
- **驗收**：先做「現在版｜逐格版」並排影片（1920 實際大小＋放大，放在完整盤面上）；接進遊戲後在真的渲染器看停盤、中獎、落地、turbo，桌機與直式。一個圖騰約 2 張生圖、180 KB、GPU 4 MB。

**C2. MG、FG 背景都要有自己會動的東西**（10-20），慢慢平移不算。**背景交件要拆物件**（11-09）：每個會動的東西一張 PNG，共用 1920×1080 畫布（火焰、蒸氣、粒子、擺動的物件、遠景月亮…），前端一層一層動。圖層清單先寫進 ART_REQUEST（範本：`new-games/wild-alchemy/SPEC.md` §3.1）。不要再用「從平面底圖裁一塊出來動」的做法。會動的東西不放在盤面後面、不放在角色後面。**每種寬度都要數得到**：桌機、16:10、4:3、直式在 MG 和 FG 各自看得到至少 3 樣在動的東西；直式要有自己的底圖或物件位置（Static Shift 11-13 被評「background too static」：只有側帶兩樣在動、直式全關、MG 和 FG 同一張底圖）。MG、FG 不可共用底圖檔。

**C3. 大圖騰一律有框，和小圖同一款、同樣大小**（10-28），即使參考的原版大圖騰沒框。寫進符號需求單。

**C4. 符號上帶的數值每一階都讀得到**（10-20，Sushi Monkey 銅字在銅盤上＝什麼都看不到）。挑數字圖時就比字色和底色；說明頁列出每一個可能的數值，圖示和盤面上落下的樣子一致（含徽章）。

**C6. Scatter 一眼就要認得出是特殊圖騰**（11-11，Stone：龍潮「sc 辨識度不足，認不出來是特殊圖騰」，同一天 Wild Alchemy「SC 辨識度要高一點，像龍潮那樣，以後要記得」）。Scatter 不可以和其他符號同一種外形（同樣的方卡、同樣的牌框）。做法照龍潮 `wp-dragon/apps/DragonTide/design/scatter_badge/build_scatter_badge.py`：主圖放在**放射星盤**上（輪廓不是方的），下方加**紅色 SCATTER 緞帶**（用這款的標題字型，淺字墨邊）。顏色從這款自己的色票取；有「金箔只給 WILD」之類的規則時，星盤改用赭色／銅綠，亮度仍要低於 WILD、高於人物。符號需求單第一版就寫進去（外形不同、帶 SCATTER 字），收圖時在 66 px 盤面大小和全部符號並排看。2×2 以上的大 Scatter 用同一張圖放大。驗：盤面截圖（桌機＋直式）裡一眼能指出每一個 Scatter。

**C5. 大獎等級對照表要和數學的 winLevel 對上**（11-10，Dragon Tide）。數學用 1–5 級、前端沿用 base 的 10 級對照 → 獎牌顯示錯。換 base 或換數學時查 `setWin.winLevel` 的定義和前端的對照表是同一套，並強制每一級各看一次。

---

## D. UI 與下注列

**D1. 換皮的 UI 版面照「最近一款已過審的姊妹作」**（10-25，Stone：「不要每次都不一樣」）。下注列底板與圖示比例（整個畫布的圓盤，圖示才夠大）、Buy Bonus 底板幾何、盤面比例與位置、角色擺放規則都一樣，只有皮（配色、圖、字）不同。FG 開場的盤面大小要和 MG 一樣；feature 長出來的列不能讓開場盤面變小或角色變大。驗：過審款與新款同視窗並排截圖（1280×720、390×844），MG、下注列、FG 開場各一張。

**D2. 下注列預設用第三版（v3 `MummyBar`，像酸黃瓜那樣）**（11-11，Stone：「以後 UI 都先預設那樣」；取代 11-07 的「每款都問，不預設」）。新遊戲和換皮一開始就套 v3，穿上該款自己的配色和圖；Stone 指定別的版本才換。最新、修過最多範本問題的參考實作：酸黃瓜 `wp-banandit/apps/PicklePanic`（沒有共用鉤子的 worktree，自己掛 UI 根）、催眠猴 `wp-hypno/apps/HypnoMonkey/src/components/ui/MummyBar.svelte`（有共用鉤子）、龍潮 `wp-dragon/apps/DragonTide`。版本對照：v1 共用 `components-ui-pixi`；v2 GB 系 platformUx；v3 `MummyBar`（連在一起的浮動主控台）；v4 `SplitBar`（左下購買＋選單、底部三塊讀數、右下轉動＋turbo／auto）。Stone 要換成別版時，**先給他看版本截圖確認是哪一版**（催眠猴整套做完 v4、修完範本、打包好，當晚 Stone 看到的參考截圖其實是 v3，整輪改掉）。範本與移植步驟在 yuping 的主線：`git -C wp show origin/main:tools/ui-bar-v4/README.md`（本機 `capo-turf-hardtime` 分支沒有這個資料夾）；修好範本問題的 v3 在 `wp-hypno/apps/HypnoMonkey/src/components/ui/MummyBar.svelte`。移植需要共用鉤子 `uiTheme.customLayout`（各 worktree 不一定有，逐段移植，不整包複製 packages）。**範本本身的已知問題，套用時一併修**：
1. `{#if open}` 的點擊攔截層會蓋在下注列上面 → 自動轉面板和 Spin 點不到。改成常駐、用 `visible`／`eventMode` 切換。
2. turbo 第二段的「2」墨色畫在墨色上 → 看不見。
3. hover 用 `e4e4e4` 灰 → 改主題色（`preflight.py` 會掃）。
4. 餘額不足時按 Spin 沒反應也沒訊息 → 要能按並跳餘額不足提示（[222]）。
5. 選單用 🔊 emoji、選單面板半透明透出後面的東西。
6. v3 貼齊「標準框」底部而不是螢幕底 → 16:10 和手機上浮在半空。
7. 重播時 WIN 疊到 BALANCE 標題上；直式彈出選單太小（約 175 px 寬）。
8. 範本的 ∞ 字型沒有該字、`.selected` 類別會撞到遊戲的全域彈窗樣式。
9. 規則頁的操作說明還是舊圖示和「stop conditions」文字 → 要重做。
10. 每款要有自己題材的購買按鈕圖示（64 px 看得懂）。
11. 遊戲沒有接手重播（`stateReplay.enabled` 沒設）時，重播畫面用的是範本置中的 WIN／BET 疊層，盤面放大過的遊戲會被它壓到盤框。龍潮的做法：`uiTheme.customLayoutOwnsReplay`（共用包加的旗標，預設關）讓重播也用同一條下注列，下注控制全部拿掉（`MummyBar` 的 `bareReplay`）。
12. 從別款複製 `MummyBar` 時 `check_string_literals.mjs` 要一起帶（要把 `get／set` 存取子算成宣告，不然 `dialog` 會被誤報）。

**D3. 套用範本或新下注列之後，要看畫面合不合理**（11-09，Stone：「不要有東西歪歪的或是很怪」）。功能測過不夠。實際畫面放大看，尺寸：16:9、16:10、4:3、21:9、5:4、手機橫式、直式、pop-out S；狀態：待機、轉動、中獎、FG、選單／面板開啟、重播。看：字和圖示在底板裡置中對齊、間距一致；控制項沒壓到背景道具或角色（必要時移道具，用量的）；沒有 emoji；半透明面板沒透出殘影；兄弟按鈕隱藏時（FG／重播）沒有留下孤零零的控制項。

**D4. hover 不反灰**（10-01）。共用的半透明白框蓋在彩繪底板上看起來像停用。每款在 `uiTheme.ts` 設 `hoverPlateLight`（題材的暖色）＋ `buyBonusHoverSprite`；淡色紙面底板用 `hoverRimOnly: true`（只亮一圈，不填滿，圖示不會被蓋掉；Sumo 11-03）；hover 圖不能和靜止圖是同一個檔（Sushi 10-06）。驗：每顆按鈕用真滑鼠移上去截圖，靜止和 hover 要看得出差別。細節 SKILL.md step 4。

**D5.「換畫風」＝整個畫面一起換**（10-04）：符號、倍數框、背景、盤面外框、下注列與按鈕底板、Buy Bonus、標題／橫幅／Logo、轉場、特效顏色、兩隻角色。新圖還沒到的部分先用程式做過渡版（例如依明度轉灰階），不要讓舊配色留在畫面上。

**D7. 盤面、下注列、側邊人物的相對位置和大小照 Wild Alchemy**（11-15，Bounty Blade 連退兩次：「盤面跟UI怎麼沒對齊 看一下wild alchemy 盤面 下bar 人物的相對位置跟大小」「下bar太短 按鈕都超過了」「人物太小又離盤面太近」）。橫式：
1. **盤面水平置中**，下注列（含購買鈕）整組在盤面正下方、中線對齊；盤面站在下注列上方只留一點縫（約畫面高 2.5%），不浮在中間。不要為了給人物空間把盤面往旁邊推（Bounty 的 `BOARD_LEFT_SHARE` 讓盤面偏左、下注列卻對畫面置中，兩者錯開）。
2. **寬盤面要限寬**，兩側各留約畫面寬 20% 給人物（Bounty 用 `BOARD_MAX_W 0.58`）；4:3 也照這樣，人物照樣出現。
3. **人物約畫面高一半**（Wild Alchemy 1440×900 時 0.52），和盤框之間留約畫面寬 3% 的空隙，腳底對齊盤框下緣；FG 的計數牌／進度條從畫面頂端排，不從盤面頂端（盤面下移時會把人物擠小）。
4. **下注列的每顆按鈕都要落在底板裡**：底板是有端蓋的圖（九宮格）時，選單鈕、自動轉、加速不能壓在端蓋上 → 內容整組內移、底板加長，兩端留邊。看最近幾款 v3（酸黃瓜、Wild Alchemy）的右端怎麼收。
驗：和 Wild Alchemy（`new-games/wild-alchemy/qa/runs/built_1113_desk/00-board.png`）同尺寸並排截圖，1920×1080、1440×900、1280×720、4:3，MG 和 SFG（計數牌＋進度條）各一張；下注列放大看兩端。**版面一改就先對照，再上傳。**

**D8. 畫面上的框和牌不用程式畫線，用這款自己的手繪零件拼**（11-26，Engine 審核文件把「邊框效果」和標準字型、漸層、emoji 列在一起，算通用 AI 素材；相撲猴 v41–v43）。
- 範圍：中獎格框、FS 計數牌、預中框、各種讀數牌和標籤。
- 做法：用 builder 預先合成圖片，例如把木框九宮格切片包住手繪紙、平鋪手繪繩子、沿用下注列的獎牌圈；一種形狀一張圖。
- 驗證：`check_review_tags.py` 的 code-drawn frame WARN 要清零，沒清零的要逐條說明。
- 要換哪一版，先做 1:1 示意圖給 Stone 選；Stone 說「做到上傳發佈」時，照推薦的那版做完再附改前改後圖。
- 細節與陷阱在 `review-findings.md`「Sumo Monkey, 2026-11-26」：小圖要預縮、長語言要縮字、亮起來的狀態也要有手繪版。

**D6. 文字置中是量出來的**（10-16）。pixi 的 `anchor 0.5` 不是視覺中心。`stake-engine-slot/scripts/ui_center_audit.js`，容許 1 px。

---

## E. 數字與文字

**E1. 數字不壓在插圖上，放在乾淨的紙面／底板上並留邊**（10-29，Stone：「很多款都這樣」）。換圖後，重查每一個相對那張圖定位的數字（`grep -rnE 'InkNumber|max_win|toLocaleString\(|figure:'`）。用圖的 alpha 範圍算出空白處再放；不要用更粗的描邊、光暈或墊一塊底去救。驗：1440×900、390×844、320×568。
  - **例外：倍數寶石／球根上的倍數值**（11-26，Stone 在 Delft Tulips 選 A）：照 11-04 天使奧丁做法，大號數字壓在寶石／球根正中（金字＋深紅邊），盤面上最好讀；Pearl Storm、Delft Tulips 都是。放到球根下半素色條只剩約 15 px 高，不採用。例外只限盤面上的倍數物件本身；大獎金額、MAX WIN、讀取卡／購買卡插圖上的數字照 E1。

**E2. 要數字「更粗、更明顯」時，不可以墨字加墨色粗邊**（10-25）。字腔會被填滿成黑團。用字級、顏色，最多加一圈細的淺色邊（約字級的 0.1）。改完看最暗、最低那一階的實際大小並放大；畫面上任何沒預期的黑塊都要對節點樹查清楚，不能當成是圖。

**E3. 金額一律兩位小數，日圓也是**（10-23，覆蓋官方幣別表的 0 位）；**任何地方都不縮寫 K／M**（10-20）。`numberToCurrencyString` 已經這樣做，不要「修」回去；每個 worktree 確認有這版 `amount.ts`。計數動畫過程中也只顯示兩位（不是四位）。
  - **例外：中獎金額最多四位、需要才多**（Stake 審核 12-04 相撲猴：重播 0.5x × 0.01 SC 顯示成 0.01 SC 被退）。押注、餘額、購買價維持剛好兩位；中獎（盤面中獎牌、下注列 WIN、FG 結算、**重播卡與重播下注列的 Total Win**）用 `WIN_MAX_FRACTION_DIGITS`（0.005 SC 顯示 0.005 SC）。計數動畫的小數位由最終金額決定（`bookEventAmountToCountUpString`），所以大額計數中途仍是兩位。幣別符號照官方表（`studio.engine.io/docs/rgs#supported-currencies`，整張換、不逐列補；review-findings §3、§3e）。

**E4. 不用 emoji 當圖示、不用系統字型、不用漸層假底板、字不烤進 SVG**：`check_review_tags.py` 會抓。

**E5. 社交版（social=true）的禁用字，藏在連字號複合字裡也算**（11-18，龍潮被退：規則「a 6×5 pay-anywhere video slot」的 pay 被圈出來）。Stake 的對照表 pay → win，所以社交版寫「win-anywhere」；buy-in、pay-out 同理。
- 為什麼自檢 0 筆：兩支檢查（各遊戲 `design/check_social_words.mjs`、`stake-engine-slot/scripts/social_text_audit.js`）都用 `(?<![\w-])…(?![\w-])`，把連字號當成字的一部分。現在連字號算斷字，`social_text_audit.js` 也補了動詞變化（buys、costs、payouts、wagers…）。
- 舊 worktree 的 `check_social_words.mjs` 還是舊寫法：送審前換成新的（`wp-dragon/apps/DragonTide/design/check_social_words.mjs`），preflight A13 會擋。
- 相信 PASS 之前先做反向測試：在畫面上塞一段「a pay-anywhere slot」，確定稽核會 FAIL。
- runtime 稽核要掃到每個畫面，包括以前漏過的：FS 結算面板（一路點到結束，每 3 秒掃一次＋截圖）、下注選單、餘額不足提示（餘額要在登入前就設低）、重播卡。

---

## F. 美術需求單與分工

**F1. Codex（生圖端）只生圖，其他全部 Claude 做**（11-07、11-09）。
- 給 Codex 的單子＝輸入圖＋ Claude 寫好的提示詞（每張一個 txt）→ 生圖 → 交回**原始生成圖**。可以要它多生幾張候選。
- **送單由 Claude 直接叫 Codex，不再請 Stone 貼**（Stone 11-25）：`scripts/codex_imagegen.py batch <單子>/items.md --out-dir <單子>/delivery`（單張用 `one`）。它在背景叫 ChatGPT 附的 Codex 用內建生圖工具畫（Stone 的 ChatGPT 登入、不用金鑰、唯讀、專案外執行），原圖逐位元組搬進 `delivery/` 並寫 `manifest.json`；已有的檔不覆蓋，只補缺的候選。每張圖都對 Codex 自己的生圖紀錄核對：生圖模型收到的提示詞要和檔案一字不差、參考圖的路徑和指紋要對，不符的不收（放 `_rejected/`）。正確優先：一項叫一次，不把好幾項併成一次叫。
- **開單、畫完、接著做，全程不等 Stone 提醒**（Stone 11-25：「畫完自動通知，我們這邊要自己開始做」）。
  - 寫好單的那個對話直接在背景跑腳本，不先問、不等人貼。
  - 跑的時候不改這張單的輸入圖和提示詞。要改就等這輪跑完再重跑：腳本會把用舊版畫的判成過時，移到 `_superseded/` 重畫。驗收比對前，先確認 `manifest.json` 記的輸入圖指紋就是現在這版。11-25 補畫單中途改了 3 張輸入圖，有 8 張照舊版畫，還拿新版去比。
  - 畫完腳本自己跳 Mac 通知。Claude 收到背景工作完成的通知，就直接接著做：有退回或缺的先自己重跑一次；再對照輸入圖、驗收、挑候選、拆層或合成，做到下一個需要 Stone 決定的地方。
  - 要 Stone 決定時附圖、用問答問。他可能不在電腦前，所以同時發一則推播通知（一行：要他決定什麼）。不要停在「畫好了」等他來問。一次只跑一批（約 1.5 分鐘一張），先 `--dry-run` 看計畫。用量算在 Stone 的 ChatGPT 方案。坑見 `tooling-pitfalls.md`「直接叫 Codex 生圖」。
- 單子裡**不放**自查清單、不要求去背／透明／裁切／對位／修圖／跑檢查／寫報告。
- 拆層、對位到母圖座標、遮罩、決定歸哪一層、合成、補底、清碎點與白邊、跑檢查、逐格看、出對照圖與 GIF、寫驗收紀錄：全部 Claude。
- 純程式修得掉的（碎點、半透明白邊、小洞、掛點）直接修，不開生圖單。
- 「收圖要看什麼」寫在單子的 Claude 紀錄段，不寫成給 Codex 的檢查項。
- 原因：Dragon Tide 第 9–10 輪讓生圖端自己拆層、合成、跑檢查，結果改到授權區外、檢查報告比圖層舊、責任分散，一直退件。

**F2. 需求單第一版就寫完整**（10-28、11-05，Stone：「不要搞得來來回回」）。不要只寫姿勢和清單，等退件再補規格。角色單從 `~/tools/spine-generator/docs/需求單範本.md` 起稿；整款美術單照 `art-brief-template.md`。第一版就要有：畫風鎖（§0）、動作與姿勢、朝向、成年、每層畫法與禁止的缺陷、這隻角色的高風險部位、背景的物件圖層清單、每個符號的待機動作與支點、大圖騰的框、數字要放的空白處。完整清單在 `art-request-rules.md`。

**F3. 圖檔與來源層都留著**。封面被退時，攤平的圖救不回被裁掉的像素。生圖的提示詞存檔（每張一個 txt）。

---

## G. 商店圖、打包、上傳、送審

**G1. 每款都要封面**（10-04）：1920×1080，BG＋FG 兩層，右上約 16%×14%、左下約 24%×34% 留空。和縮圖分開做。封面可以放兩隻角色。

**G1b. 縮圖（thumbnail）只能放一個角色**（11-10，Stone：「規定是只能一隻」；龍潮第一版縮圖放了龍王＋龍女被退）。MG／FG 兩隻角色是遊戲內和封面的規則，1024×1024 縮圖的 FG 只放一隻，預設主遊戲那隻。生圖單寫商店圖時，縮圖要單人；交件若是兩隻黏在一起，不要硬切開（會切壞袖子、緞帶、四肢），改用那隻角色核准過的全身母圖做縮圖 FG。交件前看一眼縮圖預覽數角色。

**G2. 縮圖和封面都不可以暗**（10-11）。平台不會退件，會自動調亮 35%，變成沒人選過的灰白圖。`scripts/check_thumbnail.py --upload upload/<Game>`：平均亮度 <80 FAIL、<100 WARN。夜景題材把背景往亮處提，不是壓暗。

**G3. 打包＝stage 到 `/Users/stone/stake-engine/upload/<Game>/` 就停，不壓 zip**（09-20）。`ship.sh` 只有 `--zip` 才壓。不要和 `wp/upload/` 或 app 的 `build/` 搞混。包的更新要含新的縮圖和封面，README 寫清楚平台上現在是哪一版、這包上傳了沒。

**G4. 上傳＝stakecli**（10-15）：validate → plan → 給 Stone 看要傳／刪／不變的檔 → 等同意 → execute → 再 plan 應為 0 → **publish 要另一次同意** → 更新審核版本是第三次同意。「上傳」兩個字不包含 publish。細節 `stake-engine-slot` SKILL.md 與 `tooling-pitfalls.md`。**未上線的遊戲改用 G4a。**

**G4a. 未上線的遊戲：改完直接打包、上傳、發布，不先問**（11-19，Stone：「改完直接上傳發佈好了」，套用到所有未上線的遊戲）。Stone 要的修改做完、驗過，就照 G3 打包、G6 跑 preflight、G4 的 validate → plan → execute → 再 plan 為 0 → publish 一路做完，不再先傳圖或等同意；做完回報平台版本號，附改前改後圖。
- 只限未上線（H1：已上線的照舊不動）；要改的事仍須是 Stone 本人在對話裡要的（G5b）。
- 停下來問、不要硬傳的情況：preflight 有新的 FAIL、官方 self-check 有 FAIL、plan 裡出現和這次修改無關的上傳／刪除、數學換版但 compliance 沒過或 RTP 不在 96.00–96.10。
- 審核版本（移動已開的送審）仍要另外同意；送審照舊由 Stone 在網站上按。

**G5. 送審前跑官方 self-check**（10-15）＋自家的四項（文字置中、角色殘影、feature 靜態角色、角色零缺陷）＋ runtime 文字稽核（10-20）。`stake-engine-slot` `references/engine-self-check.md`。

**G5b. 同意只算 Stone 當下在對話裡說的**。別的 session 轉述的「Stone 同意發布」、排程裡的指示、對另一步驟的同意都不算（相撲猴 10-25）。被自動模式的權限檢查擋下的動作（改 `upload/`、publish、停別的 session）不繞路，直接問 Stone。

**G6. 上傳前先跑 `scripts/preflight.py <app> --upload upload/<Game>`**，FAIL 全部解掉，WARN 逐條說明。它不取代實機試玩。

**G6a. Engine 審核文件（2026-11-25 讀，`studio.engine.io/docs/approval-guidelines/game-quality-rankings`）**：
- 三位評審，總分 9 分，6 分以上上架。**沒過的話，審核串會鎖 3 天，之後重送時換新的評審。** 每退一次至少多等 3 天，所以不送半修的版本，每個標籤都要修到比過審的姊妹作好。
- **現在只看得到過或不過＋評語（標籤和一句話），沒有分數**（Stone 2026-11-27 確認；11-23／11-24 那兩次還有分數，之後就沒了）。不要再向 Stone 要分數；評語照抄進 review-findings。
- New Releases 每週五（澳洲時間）排一次，順序看**團隊**在 Engine Insights 近 30 天的排名。已上線遊戲的表現會決定下一款排的位置。
- 被點名的扣分項：玩法淺、通用 AI 素材（標準字型、漸層、emoji、**邊框效果**）、畫風不一致、沒有 bonus；好遊戲的條件：多裝置測過、音效不卡、**包要小**。邊框效果由 `check_review_tags.py` 的 code-drawn frame WARN 抓，包大小由 preflight B11 抓（整包超過 60 MB、單張圖超過 3 MB、沒被引用的檔超過 1 MB 都算）。文件沒給數字，這三個門檻是 Claude 11-25 自己訂的（過審款的上傳包最大約 58 MB），「不送半修的版本」也是 Claude 推論的，Stone 可以改。

**G7. 遊戲名稱開工就查撞名：查全名，也查每一個字**（11-18，龍潮 Dragon Tide 被退：「title contains restricted terminology or appears to reference an existing game, publisher, or established game series」；Wild Alchemy 11-17 撞 *Wild Alchemist* 也被退）。
- 全名查不到同名不夠：龍潮全網查無同名仍被退。審核沒說撞哪一款，我們推測（未證實）是 Stake 上同為海神題材的 Poseidon's Tide、Atlantis Tides（後者也是 Stake Engine 遊戲）共用了「Tide」。
- 做法：全名＋每個實字各查一次 `site:stake.com "<字>"` 和 slotcatalog。同題材的 Stake 遊戲已經在用的字不要用；不用系列字（Megaways、XWays、Enhanced、Boosted、RTP、Gates of…、…Bonanza），也不要「題材＋WILD」。候選名附查詢結果，用 AskUserQuestion 讓 Stone 選（問卷第 2 題）。
- **先查 Stake 上有沒有同名或近同名**（11-25 補）：Stake sitemap 有 Chaos Kings 的 *Dragon Tide*（`chaoskings-dragon-tide`，海龍題材）和 Pulse Gaming 的 *Wild Alchemist*——我們兩次因名字被退都對得上 Stake 上的同名／近同名，比「共用一個字」更像真正原因（Chaos Kings 那款上架日期未查證）。做法：抓 Stake sitemap 的遊戲 slug 清單，全名與每個字都 grep 一次；`site:stake.com` 搜尋常被搜尋引擎忽略，不能當證據。
- 改名範圍：logo 只重做字（`wp-dragon/apps/DragonTide/design/logo_pearlstorm/build_logo_pearlstorm.py`，亮底、暗底都放大看，飄帶和捲軸要接回、不留舊字殘片）；名牌、規則標題與內文、購買面板，以及任何沿用舊名的字（例：「THE DRAGON TIDE」）；送審描述、README。ship.sh 的殘字檢查加上舊名，preflight 的 `--source-names` 也帶舊名。Studio 標題由 Stone 在後台改；slug、資料夾、gameID 不動。

**G8. Engine Network 遊戲要有媒體素材包，沒有就上不了線**（2026-12-03，Engine 公告「Media assets will soon be required for all Network games」；Stone 當天決定只有走 network 的做）。
- **先分清發行範圍**（官方 Distribution 頁，12-03 讀）：送審第一次就要選「只上 Stake」（Only on Stake）或「Stake 和 network」；核准後固定，只上 Stake 的之後不能改走 network。**network 遊戲不可以是我們任何一款的換皮或複製**，所以換皮一律只上 Stake，network 只會是全新原創。開工問卷第 2b 題問定，寫進 SPEC，並在 `upload/<Game>/README.md` 寫一行「發行範圍：Only on Stake」或「發行範圍：network」（preflight B12 讀這一行）。
- **現況**：Stone 12-03 確認目前每一款都只上 Stake → 現在沒有遊戲要補素材包。只上 Stake 的遊戲不做整包；但 logo、角色、背景、大圖騰本來就分層交件（F2、C 段），來源要留著（F3），將來要用時一天內組得出來。
- **公告要的東西**（原文只有清單，沒有尺寸）：
  1. 團隊 Media：工作室 logo，SVG；全彩、白色、單色三種；透明底；不同版型。
  2. 遊戲 tile：方形、直式、橫式三種比例（各家營運商版面不同，不要以為 Stake 用的那張就夠）。
  3. 遊戲 logo 與美術分開交：logo、角色、背景、主要圖騰各一個檔，讓營運商自己組宣傳圖、banner。
  4. 標籤：單張遊戲素材標 `asset`，logo 標 `brand`；格式與長寬比在 Media 分頁上傳時自動標。
- **我們的做法**：資料夾、檔名、尺寸、誰上傳見 `packaging.md` §6d。尺寸是 Claude 12-03 自訂的（公告沒給、Media 頁也沒寫尺寸）；格式以下一條 Studio 實際畫面為準。素材包不靠 stakecli，由 Stone 在 Studio 的 Media 分頁手動上傳；README 寫清楚傳了沒。
- **Studio 實際畫面（2026-12-03 Claude 用 Stone 的 Chrome 看過，只讀）**：
  - 團隊 Media（`/teams/silver-stars/media`）只有一張：`silverstars_logo_black_2x`（1164×888，標 `brand`）＝白色描線星形＋777＋「SILVERSTARS STUDIO」，**黑底不透明**。團隊 Settings 的 logo 也是這張；Settings 寫「One colour, white, no background」，所以黑底不合規，透明底的同款在 `wp-skills/apps/GoBananasBoat/design/vendor_logo/silverstars_logo_2x.png`（同資料夾還有 SVG、1x、4x）。**這個描線字標才是平台上登記的工作室 logo**；商店縮圖包裡的彩色直式 `Silverstars-Logo.png`（金字 SILVER STARS）是另一款，兩者並存，以哪款為準要 Stone 定。
  - 上傳只收 **JPEG／PNG／WebP／AVIF 與 MP4／WebM／MOV，不收 SVG**（團隊與遊戲 Media 都是；Settings 收 PNG／JPG／GIF／WebP／AVIF）。公告說要 SVG，但介面傳不上去：交 PNG，SVG 原檔留在本機，等平台開放再傳。
  - 遊戲 Media（看了 Delft Tulips）：只有 tile 編輯器存出來的兩張（3:4 408×546 標 `tile-3:4`、16:9 640×360 標 `tile-16:9`）；篩選有 ratio、format。編輯器的背景可「Select from game assets」（所以先傳到遊戲 Media 的素材可以直接拿來組 tile），圖層可自由移動縮放（有 Snapping、Clip Overflow），不是固定置中裁切。
- **團隊 brand 包（第一款 network 遊戲開工時做）**：從平台現行的描線字標出白色、黑色單色、全彩 × 直式／橫式／只有星形，PNG（＋SVG 原檔），附圖讓 Stone 選；先問清楚以描線字標還是彩色金字版為準。

**G9. 每款新機都要配一組 X 宣傳：一則文案＋一支影片，核准前做好**（2026-12-03，Stone：「以後每款新機都要配一組文案跟影片」）。核准當天由 Stone 發（帳號 @silverstarslot）；Claude 只做稿和片，不發文。
- **放哪**：`/Users/stone/stake-engine/docs/x-posts/<Game>/`，`<Game>` 跟 `upload/<Game>/` 同名（例如 Pearl Storm 放 `DragonTide/`）。不放進 `upload/<Game>/`：stakecli 會看到，G4a 遇到無關檔案也會停。四個檔：
  - `post.md`：英文貼文（直接貼上的那段）＋中文說明（機制句出處、book、錄自哪一版、注意事項）。
  - `clip.mp4`：約 10–16 秒，1280×720，H.264，無聲（X 自動播放本來就是靜音）。
  - `sheet.jpg`：每 0.5 秒一格的總覽，用來驗收，不發。
  - `run.json`：錄影紀錄（book、模式、錯誤）。
- **什麼時候做**：送審那一包定了就做。之後前端改到片段裡的畫面就重錄（preflight B13 會比影片和前端的時間）。換名字也要重錄。
- **文案**：
  - 用 Stake 上的名字（Pearl Storm，不寫 Dragon Tide），每則 ≤280 字元（網址算 23、emoji 算 2）。
  - 結尾一律「18+ | Play responsibly」；畫面有中獎的再加「Selected gameplay highlight. Results not typical.」。
  - 不寫 hand-drawn／hand-animated（原圖是生圖再拆層上骨架）、不保證贏、不放推薦碼或聯盟連結。
  - 機制句照遊戲內規則頁或 FeatureIntro 原文改寫；盤面、最高倍數對 `game_config` 與規則頁。
- **影片**：
  - 拍這款的期待點（A6）那一拍，**大押配高倍數**（12-04 Stone：「不用是真的一局 要大押配開出高倍數的片段」）：押 $100（`--bet 100 --balance 25000`），挑期待點倍數最大、整局派彩最高的局，越少見越好；中間可硬切跳過計分，直接接大獎畫面的最終數字。結果仍從發布版數學的 book 裡挑（遊戲開得出來的），不自己拼盤面或改數字。
  - 用**發布版前端**（`upload/<Game>/frontend`）＋**發布版數學裡的真 book**（查表權重不為 0），不拍開發版。開發樹常常已經和發布版不一樣（12-03 盤點：Pearl Storm、Bounty Blade、Aurum Tower 三棵樹都有未提交的改動）。
  - **book 的模式要和錄影時玩的一樣**：主遊戲按轉就用 base 的 book（要拍免費遊戲就挑主遊戲自然觸發的局）；要用買 bonus 的 book 就得真的從購買選單買。12-03 Delft 第二版拿 bonus 的局在主遊戲按轉，餘額和流程都不是玩家會看到的，重錄了。`record_clip.mjs` 對不上時會在 `run.json` 的 problems 報 MODE MISMATCH。
  - `post.md` 記下 book 的模式、id、倍數，以及這個倍數以上有多常見。
  - 可以硬切，但只能接同一局的畫面（例如期待點之後直接接這一局的大獎結算），不剪假的中獎。畫面上不可出現舊名或被退的名字。
- **工具**：`scripts/promo/`。`pick_book.py` 找 book、驗權重、算多常見；`record_clip.mjs` 用無頭 Chrome 開發布版、在頁面裡假裝 RGS 送那一局，逐格錄下來；`cut_clip.py` 剪成 mp4 並出總覽。用法寫在 `scripts/promo/README.md`。
- **帳號層的東西**（X 自介、置頂、Stake 發行商頁）在 `docs/publisher-profile-and-x-copy-2026-12-03.md`。已上線遊戲的盤點與補做清單在 `docs/x-posts/README.md`。

---

## H. 已上線的遊戲、姊妹作、回報方式

**H1. 已上線的遊戲不動**（10-20）。審核發現的問題適用姊妹作時，只修還沒上線的。上線＝平台核准；已 publish 沒核准不算。動任何一款前先看那款的 memory／HANDOFF 確認狀態，不確定就問。遊戲一核准就到動作修正入口把它移出清單（B18）。

**H1b. 修一處，查四處**：另一隻角色的同部位、同元件的其他畫面與尺寸、所有還沒上線的姊妹作（列出來逐款打勾）、每棵 worktree 的共用 packages。新規則落地時也一樣：列出所有未上線的遊戲逐款套（「符號要會動」10-27 定下後 Static Shift 有補、相撲猴沒補，11-03 被打 5.3）。

**H1c. 同一個審核問題不准第二次被開：修完當輪就做成閘門，並修好每一款未上線遊戲的「上傳包」**（2026-12-04，Stone：「以後不能犯」）。起因：幣別表 11-17 Wild Alchemy 被開、12-03 Delft 又被開、12-04 相撲猴第三次被開；重播 Total Win 四位小數 Static Shift／Tunnel Teller／Hard Time／Hairpin Heat 早就修了，相撲猴和 Pickle Panic 的重播卡是另外寫的、漏掉。review-findings 寫了「送審前移植」，沒有人照做——寫在文件裡的提醒不算防護。
- **同一輪做三件事**：① 這款修好並發布；② 把它寫成 `scripts/preflight.py` 的 **FAIL** 檢查（原始碼一條、上傳包一條；先拿修之前的版本反向測試要 FAIL），已上線的不算；③ 對**每一款未上線遊戲的 `upload/<Game>/`** 跑這條檢查，FAIL 的就照 G4a 重建、只換程式檔、上傳發布（`docs/review-port-1204/port.py` 是範本：重建前快照 build、只准 index.html／version.json／bundle 變、規範化後的 bundle 差異只能是這次的修改、平台版本對得上、plan 只有程式檔、replan 0）。
- **以上傳包為準，不以原始碼樹為準**：樹修好了，包還是舊的（12-04 六款包都還是 ج.م）。
- 停下來問的情況：那款的上傳包或原始碼裡有還沒發布、和這次無關的改動（例：Hard Time 11-27 全面優化做一半，plan 54 檔）——原始碼先修，回報 Stone 決定什麼時候發。
- 已有的閘門：**A18／B14 幣別表＝官方 85 種**（`references/stake-currencies.json`，12-04 對過文件）、**A19 中獎金額不被兩位小數截掉**（含重播卡 Total Win，app 與樹的共用元件都掃）、**A20 六列重播卡**（Delft 12-03，review-findings §3d；12-04 只有 Hypno Monkey 沒有）。

**H2.「我也移植到姊妹作了」要有證據**：對姊妹作自己的 **build 產物** grep（SKILL.md「Cross-cutting principles」）。資產也要查（音效、圖只存在來源那款）。

**H3. 回報完成時附證據**：實際截圖、動作預覽、新舊對照、量測數字，並說明是在哪個尺寸、哪個狀態看的。沒驗的直接說沒驗、差什麼。不要拿舊預覽證明新版。

**H4. 回覆 Stone 一律繁體中文**，少夾英文術語；檔名、指令、程式識別字照原文。

**H5. 發現新的通則就寫回 skill**：Stone 說「以後都要」「記起來」時，同一輪就寫進這份或對應的 skill 段落，並在 memory 留索引。只記在 memory 的規則 Codex 看不到。

**H6. 相撲猴本輪修改一律先看示意再整合**（2026-11-30，Stone：「好 都要先給我看示意圖或示意影片」）。適用本輪核定的六步計畫：基準、美術品質、背景、角色、盤面與玩法期待點、整合驗收。先用實際素材／畫面做對照示意圖、分鏡或示意影片，明確標示哪些是現版、提案、借用既有動作，以及待製作內容；Stone 確認該項方向後才改正式遊戲。對計畫說「好」或「繼續」只授權製作示意，不等於核定尚未看過的具體畫面、動作、數學變更或發布；G4a 不可越過這個本輪先看示意的要求。這是相撲猴本輪的明確範圍，不自行擴張為其他遊戲的新限制。

## 要 Stone 決定的事一律附示意圖（2026-11-11，Wild Alchemy）

任何要 Stone 判斷的視覺問題（缺陷要不要修、和核定母圖不同的取捨、候選圖選哪張），提問的同一則訊息就附圖：缺陷類＝全身標位置＋原生 1:1＋放大＋遊戲實際大小；取捨類＝核定母圖｜現在的版本並排（同一裁切）＋一句換的理由。圖存進專案資料夾。只有文字不要問。告知過、對方沒反對的事不可寫成「已同意」——在交接與驗收指示裡要寫「已告知、待確認」。
