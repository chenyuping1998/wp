# Static Shift 官方 self-check：靜態半（讀程式／上傳包／數學）

**結論：照目前的 v31 送審，靜態看會被退（would fail）。** 擋件只有一項：[222]，在購買確認框裡按 Shift+↑ 調高下注額，就能送出餘額不夠的購買。另有 3 項 AT RISK（[107] iOS 音樂靜音、[235] 購買選單 −／＋ 沒說明、[171] 回放裡快捷鍵還有作用）。數學、規則數字、社交用語、外部主機、Engine loader 都沒問題。

- 對象：front v31／math v3（2026-12-15 22:12 發布，未送審）。
- 範圍：只讀原始碼（`wp-banandit/apps/StaticShift/src`、`wp-banandit/packages`）、上傳包 `upload/StaticShift/frontend`、`upload/StaticShift/math`。**沒有開遊戲、沒有起伺服器、沒有 build**。
- 寫入：只有這個檔。`docs/handoff/StaticShift.md` 沒動（寫入範圍限這個資料夾），交接段落放在文末。

## 包的狀態（先確認讀的就是發布的）

- `upload/StaticShift/frontend` 是 `apps/StaticShift/build` 的子集（`diff -rq` 只有 46 行「Only in build」，都是 ship.sh 剪掉的檔，沒有內容不同的檔）。`index.html` 12-15 16:50；src／static／packages 沒有比它新的檔。關鍵字串（例如 "The recorder sign on the wall beside the board"、"FREQUENCY SELECT"、"Total Play Amount"）都在包裡，所以原始碼＝發布的前端。
- `upload/StaticShift/math` 和 `math-sdk/games/StaticShift/library/publish_files` 完全相同（`diff -rq` 乾淨）。
- 上傳包裡每個資源路徑都解析得到：bundle 裡 189 個 `new URL("../../assets/…")`、原始碼裡 `${base}/assets/…`、`art()`、規則圖示、`CN_SFX_FILES`／`BGM_FILES` 共 247 個實際參照全部解析得到（另有 5 個是 `audio/${…}`、`card_${…}` 這類範本字串，不是真的路徑）；atlas／clip／`sounds.json` 內部參照的圖檔與 `sounds.wav` 也都在。

---

## 1. 總結

**29 PASS · 1 FAIL · 3 AT RISK · 2 NEEDS A HUMAN · 1 N/A · 5 需實機**（共 41 個 guideline ID）。只讀程式碼，加上串流全部 200,000 本 books。

| 模式 | RTP（查表重算） | stakecli | 最大獎 | 最大獎機率 | 零派彩占比 |
|---|---|---|---|---|---|
| base（1×） | 96.050000% | 96.0500% | 10,000× | 1／981,660 | 0.7058（每 3.40 手中一次） |
| bonus（100×） | 96.070000% | 96.0700% | 10,000× | 1／19,558 | 0.0011 |
| superbonus（150×） | 96.090000% | 96.0900% | 10,000× | 1／13,021 | 0.0007 |

- `stakecli compliance`：**Result: PASS**，2 星、3 星都符合，0 failures、0 warnings。模式間差 0.04%。
- 規則頁（`ModalGameRules.svelte`）、購買選單頁尾、購買確認視窗的 RTP 和最大獎都從 `game/config.ts` 讀，和上表一致；`config.ts` 又和 `game_config.py` 一致。規則只有英文一份，RTP 數字只出現在這一份（16 個語系沒有各自的 RTP 字串）。

**books 逐本核對（`/private/tmp/claude-501/s/320878795226/scratchpad/ss/books*.py`）：**
- 每本 `payoutMultiplier`＝查表那一列、`finalWin`＝派彩：0 筆不符。
- 路數贏分＝賠率表 × 路數 × 100：**抽樣**，base、bonus 各前 30,000 本，194,164 筆全對。路數贏分的 `globalMult` 永遠是 1（全部 200,000 本，628,704 筆；倍數只乘收集，和規則說的一樣）。
- Scatter：base 3／4／5 個 → 10／12／15 轉（8,168／1,614／318 次）；兩種購買都是 3 個 → 10 轉。FG 盤面可見列 0 個 Scatter（不會再觸發）；base 五輪都有 Scatter。
- Relay（Wild）只出現在第 2–5 輪，base 和 FG 都一樣。
- 電台計數（全部 200,000 本）：FG 每轉「加的數＝盤面可見 Relay 數」489,593 次全對（base 觸發的 FG 50,536、bonus 227,848、superbonus 211,209）；只在 FG 計數，主遊戲 0 次。升級點在 4／8／12，每次 +10 轉、倍數 ×2／×3／×10；升級那一轉的收集用舊倍數（全部 63,739 次，＝規則說的「下一次收集起生效」）。superbonus 開局計數 4、倍數 ×2。
- FG 最多轉數：Scatter 觸發 45、100× 購買 40、150× 購買 30＝規則算出來的上限。
- Pack 數值：base 盤面 {1,2,3,4,5,10,15,20,25,50}，FG 再多 {100,250}；購買模式的觸發手用 base 那組。和規則逐值列的完全相同。
- 收集金額＝每個 Relay 的 Pack 總值 × Relay 數 × 倍數；不符的 100／50／50 筆全部是封頂書裡封頂的那一次收集。封頂之後還有一個 `banditMeter` 事件（100／50／50 本），全部沒有升級、0 轉，畫面上不會多跳「+10」。

### 指定要查的 house 項目

| 項目 | 結果 | 證據 |
|---|---|---|
| 兩位小數（[219]，JPY 也是） | PASS | `packages/utils-shared/amount.ts`：餘額、下注一律 2 位，中獎最多 4 位；沒有 K／M 縮寫（`amount.ts` 和 app 都沒有 `compact` 或「K」「M」後綴）。 |
| 社交用語 | PASS（code） | 見 [77]／[225]／[188]；`check_social_words.mjs` OK。名稱不一致（WIN TABLE 和 PLAY TABLE）記在 [235]。 |
| 帶數值的符號（Pack） | PASS | 規則寫出 Pack 這個名字、說明數值印在章上、逐模式列出全部數值（`ModalGameRules.svelte:273-279`），和 books 的數值集合完全相同。章的三種底色（`:281-282`）和 `SackBadge.svelte:17-21` 一致。賠率表的 Pack 圖有 5× 章。附註：SIGNALS 分頁那張沒有章（A11）。 |
| 購買卡在下注額 × 成本 > 餘額時變灰 | PASS（卡片本身） | `ModalBuyBonus.svelte:93-94` 在畫面上直接讀 `stateBet.betAmount`／`balanceAmount`，在選單裡按 −／＋ 會即時重新判斷。**但是**確認框之後沒有再檢查，這就是 [222] 的 FAIL。 |
| 規則的 RTP＝數學 | PASS | 96.05／96.07／96.09%、10,000×，從 config 讀，和查表重算、stakecli 一致（第 1 節）。 |
| 禁止的玩法 | 沒有 | bundle grep `jackpot`、`gamble`、`cash out`、`double up`、`MAJOR`、`GRAND`：0 筆（`MINI` 那 1 筆是瀏覽器偵測的「Opera Mini」）。沒有固定金額的獎金梯。 |
| certification.md 的禁用詞 | PASS | 名稱、規則、購買選單、回放卡都沒有禁用詞（[213]、[77]、[188]）。 |
| book 事件都有處理 | PASS | books 裡的 11 種事件（reveal、winInfo、setTotalWin、freeSpinTrigger、collect、banditMeter、updateFreeSpin、freeSpinEnd、setWin、finalWin、wincap）在 `game/bookEventHandlerMap.ts:128-446` 都有對應的處理。 |
| sprite key 都存在 | PASS（靜態） | 程式裡用引號寫的 124 個 `gb…`／`ss…` 名稱：102 個是 `game/assets.ts` 的 key，22 個是 `gameText` 的文字 key 或人物代號，不是圖。動態的 key（選單圖示、贏分框、大獎牌、鴿子、符號表、`uiTheme`）也都在。 |

---

## 2. FAIL 與 AT RISK

### [222] Insufficient balance sends no play request：**FAIL**（程式碼證據明確，等實機重現）

**Found：**
- 這個 worktree 的最後一道守門只按 1 倍算購買。`packages/state-shared/src/stateBet.svelte.ts:86-91`：`betCostMultiplier()` 只有 `type === 'activate'` 才回傳模式成本，`buy` 模式回傳 1，所以 `isBetCostAvailable()` 檢查的是「下注額 ≤ 餘額」，不是「下注額 × 100／150 ≤ 餘額」。`packages/utils-xstate/src/createPrimaryMachines.ts:146` 的守門用的就是它。
- 真正按全額算的檢查只有購買卡本身：`src/components/ui/ModalBuyBonus.svelte:93-94`（`betAmount * costMultiplier <= balanceAmount`），按卡之後進共用確認框 `packages/components-ui-html/src/components/ModalBuyBonusConfirm.svelte:19-29`，CONFIRM 時**不再檢查**，直接設模式並送 `bet`。
- 確認框開著時下注額還改得動：鍵盤快捷鍵在這款有開（`src/game/uiTheme.ts:31` `shortcuts:true`，`src/components/ui/StaticUI.svelte:34` 掛上），`packages/components-ui-pixi/src/components/EnableShortcuts.svelte:112-118` 的 Shift+↑／↓ 只看 `isIdle`，不看有沒有視窗開著；確認框（`Popup.svelte`）也沒有攔鍵盤。
- 重現路徑：餘額 120、下注 1.00 → 開購買 → FREE SPINS（100×）卡可按 → 確認框出現 → 按 Shift+↑（下注變 2.00）→ CONFIRM → 守門看到 2.00 ≤ 120 放行 → 送出 `/wallet/play {amount: 2000000, mode: BONUS}`，實際要 200 > 120，只能靠 RGS 回 `ERR_IPB`。Engine 的文字：「Relying on the RGS's ERR_IPB reply is a FAIL」「uses the mode's real cost (bet × cost multiplier)」。
- 確認框文字只寫「100× your bet」，沒有金額，所以玩家也看不到成本已經變了（見 [31] 附註）。
- 被 RGS 拒絕之後更糟：這個 worktree 的 `createPrimaryMachines.ts:36` 對每一種錯誤都開 `ModalError`，而它是 `persistent`（`components-ui-html/ModalError.svelte:10`），所以玩家會看到一個關不掉的「Sorry, something went wrong.」加上 `"ERR_IPB"`，只能重新整理。主 wp 的版本已經把 `ERR_IPB` 換成餘額不足提示並重抓餘額，`ERR_GLE` 換成損失上限提示，這裡沒有。
- 評審自己撞到的機率低（要在確認框裡按 Shift+方向鍵，而且餘額要剛好介於一倍和兩倍購買價之間），但條文本身沒有過。v29 的評審沒有提，不代表下一位評審不會。

**Fix（擇一，第一個最小）：**
1. `packages/components-ui-pixi/src/components/EnableShortcuts.svelte`：方向鍵（和 `a`、`b`、`f`）在 `stateModal.modal !== null` 時不處理；**並且**在 `ModalBuyBonusConfirm.svelte` 的 `confirm()` 送 `bet` 前再算一次 `betAmount × selectedBetModeData().costMultiplier ≤ balanceAmount`，不夠就開 `insufficientFunds` 訊息。共用元件改動，其他從這個 worktree 打包的款也會吃到，要跑兄弟款 build。
2. 穩健版：照 `wp-fishnet` 的做法移植——`stateBet.svelte.ts` 的 `betCostMultiplier` 對所有模式回傳 `costMultiplier`（wp-fishnet `stateBet.svelte.ts:93-96`），`createPrimaryMachines.ts` 在送 `requestBet` 前呼叫 `requireAffordablePlay()`（wp-fishnet `createPrimaryMachines.ts:9-20`），並在 `endGame` 把購買模式重設回 BASE（否則買完之後閒置時 Spin 會被誤判為餘額不足）。
3. 修完寫成 preflight 閘門（house-rules H1c），並移植到其他未上線款。

### [107] Sound can be turned off：**AT RISK**（iPhone／iPad 的音樂可能關不掉）

**Found：**
- 背景音樂一律用 `<audio>` 元素播（`src/components/Sound.svelte:488-514`）。在非 Chromium 的 WebKit（iOS Safari、iOS 上的 Chrome「CriOS」、iPadOS）`routeMediaThroughLimiter` 為 false（`:216`），音樂不走 Web Audio，音量只靠寫 `audio.volume`（`setMediaLevel` `:219-224`；同步音量的 effect `:528-533` 也只寫 `.volume`）。
- iOS 上 `HTMLMediaElement.volume` 是唯讀的（永遠 1），程式裡也沒有 `muted` 或「音量 0 就暫停」的退路（`grep muted` 0 筆）。所以在 iPhone／iPad 上把選單的音樂滑桿或設定裡的主音量拉到 0，**音樂可能照樣在響**。
- 其他聲音沒問題：短音效走 Web Audio 緩衝與 `effectBus`，跟著 `volumeSoundEffect()`（`:262-269`、`:313-345`）；循環音效 `loopNodes` 也跟著（`:265-269`）；`stateSoundDerived` 的音樂、音效音量都乘上主音量（`packages/state-shared/src/stateSound.svelte.ts:10-13`）。Howler 的 `game/sound.ts` 只做 stop／fade，不播任何東西。
- 桌機 Chrome 能不能靜音，取決於 Chromium 會不會把元素的 `.volume` 套到 `MediaElementSource` 的輸出（我的理解是會，但沒驗證）。
- 附帶（不算 [107]、但可能是「音樂不見」）：在 Chromium 上，音樂接進 Web Audio 後那個增益節點只在開播時設定一次（`:499`），之後只改 `.volume`。換曲時有交叉淡入（`:494` `musicFade = previousBgm ? 0 : 1`），新曲的增益節點因此被設成 0、而且不會再改。FG 結束後回主遊戲的那首音樂很可能整首是靜音的（FG 進場前有先 `stopBgm()`，所以 FG 音樂本身不受影響）。另外，開場時音樂音量是 0、之後再拉高，也會一直聽不到。

**Fix：**
- `Sound.svelte` 的音量同步 effect 改成對 `bgmAudio`／`previousBgm` 呼叫 `setMediaLevel()`（走增益節點），不要直接寫 `.volume`。
- WebKit 直連路徑要加 `audio.muted = level <= 0`（iOS 只有 `muted` 有效），或在音量為 0 時暫停音樂、拉回來時恢復。

### [235] Every control is explained：**AT RISK**（偏低，v29 評審沒提）

**Found：**
- 購買選單裡的下注額 −／＋（`ModalBuyBonus.svelte:115`，標題叫「FREQUENCY SELECT」，用共用的 `BetMenuAmountToggle`）是玩家可以按的鈕，但操作說明完全沒寫。說明裡 Buy Bonus 那一列（`ModalGameRules.svelte:46-50`）只寫「Opens the feature menu… The cost is shown before you confirm.」。Engine 原文：「Any button left out FAILS」。
- 社交模式的名稱對不起來：選單那一列寫「WIN TABLE」（`packages/components-ui-pixi/src/i18n/i18nDerived.ts:31`），點開後的標題是「PLAY TABLE」，操作說明叫「Play table」（`src/game/socialTerms.ts:43-46`；那裡的註解說「matches the bar button, which already reads PLAY TABLE」已經過期）。三個名字都不是禁字，但玩家照說明找不到那個字。
- 其餘按鈕都有寫，而且說明用的圖示和下注列畫的是同一批檔（`staticShiftIcons/spin|autoSpin|turbo|menu|payTable|settings.png`；購買用的 `s_icon.png` 就是盤邊吊牌上那台錄音機 `ssSymSIcon`）。逐一對照過：Spin／Stop、−／＋、BET 框、盤邊錄音機吊牌（直式是按鈕列左邊的錄音機格）、Auto Spin、Turbo、Menu（Info／Pay table／Settings＋兩條音量滑桿，`MummyBar.svelte:393-397`）、Settings、點畫面略過中獎演出。

**Fix：**
- Buy Bonus 那一列加一句：「Inside the menu, − / + change the bet the prices are worked out on.」（社交版用 `T.bet`）。
- `socialTerms.ts` 的 `payTable`、`payTableCaps`、`payTableUpper` 改成「win table／Win table／WIN TABLE」，和選單一致。

### [171] Replay URLs load and play the event：**AT RISK**（偏低；回放裡鍵盤可以叫出下注面板）

**Found：**
- 回放本身的流程沒問題：不呼叫 authenticate，只打 `GET {rgs_url}/bet/replay/{game}/{version}/{mode}/{event}?lang=…`（`packages/rgs-requests/src/rgs-requests.ts:86-90`；`Authenticate.svelte:137-182`）；end-round 在回放裡直接 return（`createPrimaryMachines.ts:43`）；下注列在回放時藏掉購買、−／＋、Auto，Spin 換成回放鈕（`MummyBar.svelte:565, 793, 830-834, 946`）；`BuySign.svelte:35` 也藏；取資料失敗會開錯誤視窗（`Authenticate.svelte:178-181`）。
- 但遊戲自己接管回放時（`ResumeBet.svelte:26-31` 設 `stateReplay.enabled = true`），`StaticUI.svelte:30-35` 判斷不是 `bareReplay`，所以照樣掛上 `EnableShortcuts` 和 `EnableSpaceHold`。回放跑完、狀態回到閒置後：
  - Shift+B／F 會打開購買選單（`EnableShortcuts.svelte:103-111`）；
  - Shift+A 會打開共用的自動轉面板（`:89-95`）。
- 這兩個面板都沒辦法真的送出下注：回放沒有登入，餘額是 0，購買卡全部顯示「INSUFFICIENT BALANCE」；自動轉按 START 會跳餘額不足；`newGame` 的守門也會擋。所以不會打錢包。可是 Engine 要的是「All betting controls are hidden or disabled, and there's no way into normal play」，評審在回放裡按到快捷鍵，就會看到下注面板。

**Fix：** `StaticUI.svelte:34` 改成 `{#if platformUx()?.shortcuts && !stateReplay.enabled}`。回放也不需要 `EnableSpaceHold`（`:33`），一起包進同一個條件。

---

## 3. 完整表（照 checklist 順序）

| ID | Guideline | Verdict | Evidence |
|---|---|---|---|
| 181 | Authenticates with the RGS on launch | PASS（code） | 主機只從 `rgs_url` 來，沒有 scheme 就補 `https://`（`packages/rgs-fetcher/src/rgsFetcher.ts:36-37`）。程式裡沒有寫死的 RGS 主機；bundle 裡的外部網址都是用不到的範本字串（見附註 A2）。 |
| 274 | Fails correctly with an invalid rgs_url | 需實機 | 登入失敗會開一個不能關的錯誤視窗「Sorry, something went wrong.」加上原始錯誤文字（`Authenticate.svelte:131-134`，`ModalError.svelte:10-19` `persistent`）。但 `authenticated = true`（`:193`）不管成功失敗都會把遊戲掛在它底下；Shift+I／P 可以把錯誤視窗換成規則頁（`EnableShortcuts.svelte:96-102`），關掉之後就回到底下的遊戲（餘額 0，送不出下注）。 |
| 183 | Pressing bet sends a successful play request | PASS（code） | `createPrimaryMachines.ts:9-17`：`requestBet` 帶 `sessionID`、`mode`、`currency`、`amount`，送到 `rgs_url`；`rgs-requests.ts:69` 把金額換成微單位。 |
| 275 | No Stake Engine loader | PASS | 包裡找不到 `stake engine`、`stake-engine`、`stakeengine`、`powered by stake`、`engine-loader`、`engineLoader`，也沒有 loader 圖檔。App 根目錄的 `stake-engine-loader.gif`、`loader.gif` 沒有被參照，也不在包裡。載入畫面是自家的 Silverstars 777 星＋遊戲 logo（`WildPartyLoader.svelte:27`，`LoadingScreen.svelte:255`）；`routes/+layout.svelte:31-33` 註明 Engine splash 已拿掉。回放走同一條 layout。 |
| 213 | Title is unique and avoids restricted terms | PASS | 「Static Shift」：logo 圖（`staticShiftUi1104/logo.png`，看過）、購買選單副標「STATIC SHIFT · PICK YOUR BROADCAST」。沒有任何禁用詞。附註：`index.html` 沒有 `<title>`（A5）。 |
| 217 | No offensive or inappropriate content | NEEDS A HUMAN | 我看過的圖：商店縮圖、封面前景與背景、UI 底板、W／S／P／H1。人物都是成年人，沒有不當內容。完整的圖騰、人物動作和大獎畫面沒有逐張看。 |
| 253 | Distinct from existing titles | NEEDS A HUMAN | 主題是電台錄音室，5×4、1,024 ways，Relay 收集 Pack 加計數器升級。要和市面上的「Wild 收集數值符號」類遊戲（如 Big Bass 系列）比對機制與畫面。 |
| 242 | Uses every bet parameter from authenticate | PASS（code） | `Authenticate.svelte:69-96` 讀 min／max／step／default／levels，開局用 `defaultBetLevel`；`correctBetAmount` 先夾在 min／max 之間，再往下貼到最近的級距（`stateBet.svelte.ts:25-60`）。會改下注額的地方：下注列 −／＋（`MummyBar.svelte:241-267`，到兩端就停）、清單（`InlineBetMenu.svelte:22-26`，只列伺服器給的級距）、購買選單的 −／＋（`BetMenuAmountToggle`，`options=betAmountOptions`）、Shift+↑／↓（`EnableShortcuts.svelte:42-60`）。沒有自由輸入欄，長按也不會連續跳（`platformUx.svelte.ts` 的 `createBetRepeat` 不做事）。 |
| 187 | An active round restores its bet amount | PASS（code） | `Authenticate.svelte:118-129` 用 `round.amount` 和 `round.mode`；`createPrimaryMachines.ts:183-187` 恢復時再釘一次。結束後只有 Spin／Space／自動轉把購買模式改回 BASE，下注額不會被重設成預設值。 |
| 219 | Supports and displays currencies correctly | PASS（house rule） | `packages/utils-shared/amount.ts`（和 `wp/packages` 那份相同）：CA$、MX$、¥、`XSC/XGC/XEC` → 數字後面接「SC／GC」（`:40-50`、`:119-121`）；餘額和下注一律兩位小數，JPY 也是（house note：`¥1,000.00` 判 PASS）。app 程式裡沒有寫死的 `$`。CA$、MX$ 長金額會不會被截掉，列在需實機。 |
| 273 | Sub-cent payouts display correctly | PASS（code） | 中獎金額最多顯示 4 位小數（`amount.ts:163-205` 的 `WIN_MAX_FRACTION_DIGITS` 加 `decimalsNeeded`）。下注列 WIN、`Win.svelte`、`FreeSpinOutro`、`BanditCollect`、回放卡的總贏分都用這一組。 |
| 221 | Zero-win rounds send no end-round | PASS（code） | `noWin.endGame` 什麼都不做；只有 `payoutMultiplier > 0` 或進行中的 bonus 才送 end-round（`createPrimaryMachines.ts:91-138`）；回放不送（`:43`）。 |
| 222 | Insufficient balance sends no play request | **FAIL** | 見第 2 節：購買確認框裡按 Shift+↑ 就能送出餘額不夠的購買。其他路徑都有擋：Spin 和 Space 會跳說明（`MummyBar.svelte:841-853`，`explainInsufficientBalance=true`，`uiTheme.ts:35`）；按住 Space 連轉每一輪前都檢查（`createIntermediateMachineBet.ts:8-27`）；自動轉在開始時和每一輪前都檢查（`MummyBar.svelte:338-341`，`createIntermediateMachineAutoBet.ts:16-21`）；購買卡會變灰並寫「INSUFFICIENT BALANCE」（`ModalBuyBonus.svelte:93-94, 121-156`）。 |
| 228 | Space bar places a bet | PASS（code） | 監聽器掛在 `window`，Space／↑／↓ 會 `preventDefault`（`components-shared/EnableHotkey.svelte:9-35`）。Space 走的是 Spin 鈕同一個 `press`；選單、任何視窗開著，或司法管轄關掉空白鍵時不作用（`MummyBar.svelte:856`）。附註：按住 Space 會連轉，這件事操作說明沒寫（A10）。 |
| 227 | Main frame doesn't scroll | PASS（code） | `app.html:9`：`html, body { width:100%; height:100%; overflow:hidden }`；`:23`：`body` 的 margin 0、overflow hidden；canvas 設成 `display:block`。四種尺寸列在需實機。 |
| 104 | Autoplay needs a confirmation step | PASS（code） | Auto 鈕只會打開回合數面板（`MummyBar.svelte:321-331`），要再按 START 或 Spin 才開始（`:336-351`, `:844-847`）。Shift+A 打開的是共用面板，同樣要按「START AUTOPLAY」（`AutoSpinsStartButton.svelte`）。 |
| 31 | High-cost modes need confirmation | PASS（code） | 100×、150× 兩種：卡上的按鈕先顯示金額（`ModalBuyBonus.svelte:153-156`）→ `buyBonusConfirm` 確認框（`Game.svelte:76-77`），寫「Buy direct entry into 10 FREE SPINS for 100× your bet…」再按 CONFIRM（`betModeMeta.ts:87-92, 125-129`）。附註：確認框裡只有倍數、沒有金額；[222] 那條路徑讓這兩者可能對不上（A14）。 |
| 107 | Sound can be turned off | **AT RISK** | 見第 2 節（iOS 的 `<audio>.volume` 寫了也沒用）。 |
| 25 | RTP and max win are stated | PASS | 規則的「RTP & Max Win by mode」表：96.05／96.07／96.09%，每種模式 10,000×，單位寫「× base bet」（`ModalGameRules.svelte:128-148, 233-258`），全部從 config 讀，和查表重算、stakecli 一致。說法是「× base bet」不是「total bet」（`socialTerms.ts:16`），對購買模式也正確。 |
| 24 | Every symbol's payout is shown | PASS | 9 個付分符號的 3／4／5 連賠率從 config 讀（`ModalPayTable.svelte:81-90, 132-135`），和 `game_config.py:42-52` 相同；books 的路數贏分也照它算。W、S、P 另外說明（`:124-131`）。 |
| 26 | Win combinations are explained | PASS | 4×5、1,024 ways 從 config 算（`ModalGameRules.svelte:89-97, 169-176`）；說明從最左邊相鄰輪起算、各輪個數相乘、每個符號只算最高；收集和路數贏分相加；示範小盤面是 config 的 4 列（`ModalPayTable.svelte:53-75`）。 |
| 27 | Every mode has a description and cost | PASS | 規則表「Buy for 100× bet／Buy for 150× bet」，購買段落寫轉數和計數器起點（`ModalGameRules.svelte:139-147, 347-371`），和 `index.json` 的 cost 100／150 相同。 |
| 29 | Free games and re-triggers are explained | PASS | 3／4／5 個 → 10／12／15 轉；4／8／12 個 Relay 各 +10 轉、×2／×3／×10；Scatter 不會再觸發；最多 45／40／30 轉（`ModalGameRules.svelte:293-345`）。每一項都和 books 對過（見第 1 節）。「EXTRA SPINS」這個加轉升級也有說明。 |
| 235 | Every control is explained | **AT RISK** | 見第 2 節（購買選單的 −／＋沒寫；社交版 WIN TABLE／PLAY TABLE 名稱不一致）。 |
| 185 | General disclaimer is present | PASS | 規則 DETAILS 分頁顯示共用的 `LEGAL_NOTICE`（`ModalGameRules.svelte:389`；`packages/state-shared/src/legal.ts:20-28`）：「Malfunction voids all wins and plays.…TM and © 2026 Engine.」七個要點都有。 |
| 266 | Mystery Mode chances are accurate | N/A | `index.json` 只有 base、bonus、superbonus 三種模式；規則和購買選單都沒有顯示任何機率。 |
| 193 | Laptop 1024×576 | 需實機 | — |
| 195 | Popout S 400×225 / L 800×450 | 需實機 | 購買選單在矮的橫式畫面有收緊間距的 media query（`ModalBuyBonus.svelte:203-229`）。 |
| 194 | Mobile 425×812 | 需實機 | — |
| 223 | Double-tap zoom is disabled on mobile | PASS | 上傳包 `index.html` 有 `maximum-scale=1, user-scalable=no`（`app.html:20`），canvas 另外設 `touch-action: manipulation`（`:10`）。 |
| 239 | English is supported | PASS（code） | 規則、賠率表、購買選單都是英文；`gameText` 每個 `{…}` 佔位都有填（`LoadingScreen.svelte:283`、`FeatureIntro.svelte:18-20`、`WinWays.svelte:287`）。 |
| 240 | Invalid languages don't break the display | PASS（code） | 不認得的語言碼回到 `en`（`packages/state-shared/src/stateUrl.svelte.ts:31-45`）；`LoadI18n` 失敗也退回 en；`gameText` 用 `table[lang] ?? table.en`（`i18nText.ts` 文末）；app 的語系表把 14 種語言都指到 en（`src/i18n/messagesMap/index.ts`）。 |
| 77 | All text uses social wording | PASS（code） | `+layout.svelte:18` 打開 `useJurisdictionSocial`，所以 `?social=true` 或 authenticate 回 `socialCasino` 都會切社交用語（`stateUrl.svelte.ts:28-29`），社交模式也強制英文。`node design/check_social_words.mjs`：「OK: no restricted words in social-facing copy」。我另外掃了 app 字串和共用的 i18n。社交版會看到的字：AMOUNT、PLAY BONUS、WIN TABLE、CHOOSE YOUR FEATURE、TOTAL MULTIPLIER、PLAY 100×、PLAY AMOUNT／TOTAL PLAY AMOUNT、Base Play／Feature Multiplier／Total Play Amount／Final Multiplier，以及餘額不足那句社交版。我看過的圖：主遊戲與 FG 的橫式、直式背景 4 張，14 個圖騰和外框，5 張大獎牌，購買卡，UI 底板，logo。上面烘進去的字只有 WILD、SCATTER 和 logo，沒有 BUY、BET。人物 Spine 的 atlas 沒有逐張看。附註：錯誤視窗會原樣顯示 RGS 的訊息（A7）。完整稽核要實機跑 `social_text_audit`。 |
| 78 | SC and GC currencies, no "$" | PASS（code） | XSC → `10.00 SC`，XGC → `10.00 GC`（`amount.ts:119-121`）。 |
| 225 | Mode names use social wording | PASS | 在規則表、購買卡、確認框標題（社交版是「FREE SPINS／SUPER FREE SPINS」）、回放卡（`ReplayIntro.svelte:66-70`）一律叫 Base Game／Free Spins／Super Free Spins；不會直接顯示 `index.json` 的模式名。「BONUS BUY ACTIVATED」只出現在非社交版。 |
| 188 | The replay has no restricted words | PASS（code） | 社交版回放卡的字：REPLAY、Play Replay、Mode、Base Play、Feature Multiplier、Total Play Amount、Final Multiplier、Total Win、Start Replay，以及「This is a replay of a previous round. No plays will be placed.」（`ReplayIntro.svelte:36-49`）。下注列也顯示同樣六列（`MummyBar.svelte:671-696`）。 |
| 171 | Replay URLs load and play the event | **AT RISK** | 見第 2 節（回放裡鍵盤快捷鍵還會作用）。 |
| 172 | Optional parameters are applied | PASS（code） | 回放的幣別讀 URL（`Authenticate.svelte:140-141`）；`amount` 缺少、負數或不是數字時當成 1.00（`:146-149`，`+layout.svelte:19`）；非社交版的卡片文字跟著 `lang`（`ReplayIntro.svelte:50-61`）。 |
| 173 | The replay can be watched again | PASS（code） | 下注列的回放鈕會把 `startRequested` 設起來，同一局從頭再播（`ButtonReplay.svelte`，`ResumeBet.svelte:37-52`）；播放中這顆鈕不能按。 |
| 174 | Bet cost and multiplier are shown | PASS（code） | 卡片和下注列都顯示：模式、Base Bet、Cost Multiplier、Total Bet Cost（下注額 × 倍數）、Payout Multiplier、Total Win（`ReplayIntro.svelte:101-110, 119-145`）。payoutMultiplier 的單位要用正式 RGS 的回放確認。 |
| 243 | Replays work at popout S (400×225) | 需實機 | — |

---

## 4. 需實機（給跑瀏覽器的那一半；照重要性排）

試玩用 route B：`?rgs_url=stub.local&sessionID=playtest`，可以加 `&bal=`、`&resume=<mode>&ramt=<stake>`，用 `window.__stub.setBalance(v)`、`__stub.stats()` 數下注請求。

1. **[222] FAIL 重現（最重要）：** `&bal=120`，下注 1.00 → 開購買 → 按 FREE SPINS（100×）卡 → 確認框出現後按一次 **Shift+↑** → CONFIRM → `__stub.stats()`。照程式碼推，會有一筆 `/wallet/play {mode:BONUS, amount:2000000}`，這就是 FAIL；不應該有這筆。對照組：同樣步驟改按 Shift+↓（下注變小，應該正常買）。再試 `&bal=150`、下注 1.00 的 SUPER（150×）卡＋Shift+↑。
2. **[222] 其他路徑確認：**
   - `&bal=2.5`、下注 1.00，按住 Space ≥20 s：只送 2 筆下注，出現餘額不足提示，沒有 `ERR_IPB`。
   - `&bal=149.99`：SUPER 卡變灰、寫 INSUFFICIENT BALANCE，FREE SPINS 卡可以按；在購買選單的「FREQUENCY SELECT」按 ＋ 到 2.00，兩張都要變灰，按回 1.00 要恢復。
   - 餘額 0：Spin、Space、Auto 的 START、Shift+A 面板的 START AUTOPLAY，都只出現提示，0 筆下注。
3. **[107] 靜音：**
   - **真 iPhone（Safari）**：選單音樂滑桿拉到 0，或在 Settings 把主音量拉到 0，主遊戲、FG、大獎時背景音樂都要停。這台機器的模擬器或 WKWebView 測不出來，因為只有真 iOS 會無視 `.volume`。
   - 桌機 Chrome：用 `addInitScript` 改寫 `AudioNode.prototype.connect`，凡是接到 `ctx.destination` 的連線，同時多接一個 `AnalyserNode` 掛到 `window`。量主音量 100 和 0 時的輸出 RMS：轉輪、FG 開場、大獎、閒置時的音樂都要是 0。
   - 同一個探針順便量：買一場 FG 打完回到主遊戲後，等下一次主遊戲中獎（會換回主遊戲音樂），音樂 RMS 是不是 0。如果是 0，就是第 2 節說的換曲後增益節點卡在 0。
4. **[171]／[188] 回放裡的鍵盤：**
   - 網址：`?replay=true&game=StaticShift&version=3&mode=bonus&event=<id>&rgs_url=…&currency=XSC&amount=1000000&lang=en&social=true`。
   - 播完之後依序按 Shift+B、Shift+F、Shift+A、Shift+↑，再按住 Space。照程式碼推，購買選單和自動轉面板會打開，這就是 AT RISK 的實證。
   - 不管面板有沒有開，都不能出現任何 `/wallet/*` 請求。
   - 每個畫面都跑 `__textAudit.scan()`。
5. **[274]：**
   - 網址：`?rgs_url=example.com&sessionID=x`。
   - 錯誤視窗要一直留著，背後不能點；Network 面板裡不能有打到其他主機的請求。
   - 再按 Shift+I，然後關掉規則頁：看是不是回到一個能操作的遊戲畫面。
6. **[174]／[172] 回放參數：**
   - 有正式 RGS 的回放連結的話，「Payout Multiplier」要等於 book 的 payout/100（例如 23.2x，不是 2320x），Total Win 要等於下注額 × 倍數。
   - 回放請求多帶了 `?lang=`（`rgs-requests.ts:86`），確認正式 RGS 不會因此回 404。
   - `amount` 拿掉、設成 -1、設成 abc：都要顯示 1.00。
   - `currency=EUR&lang=fr&amount=5000000&mode=bonus`：Base €5.00、Total €500.00，卡片是法文。
   - 回放鈕可以再播一次（[173]）。
7. **[193]／[195]／[194]／[243] 尺寸：**
   - 尺寸：1024×576、400×225、800×450、425×812（觸控、`device=mobile`）。
   - 寬畫面購買吊牌在盤邊，直式在按鈕列；兩者都不能壓到盤面或下注列。
   - 800×450 時購買選單兩顆 BUY 鈕要在第一屏。
   - 規則五個分頁可以捲動、字看得清楚。
   - 開場卡（FeatureIntro）在 400×225 要能點過去（Capo 2026-10-14）。
   - 回放卡在 400×225 要看得到 Start 和六列資訊。
8. **[219] 長金額：**
   - 幣別：CA$、MX$、JPY（`¥1,000.00`）、XSC、XGC。
   - 位置：下注列 BALANCE／WIN／BET、購買鈕上的金額、下注清單、回放卡與下注列六列。
   - 不能被截掉或互相重疊；社交模式不能出現 `$`。
9. **[242]／[187]：**
   - 改寫 authenticate：`betLevels` 只留 1.00–2.00 四級、`defaultBetLevel` 1.50，開局要是 1.50。下注列 −／＋、清單、購買選單 −／＋、Shift+↑／↓ 都只能停在這四級，到兩端就停。
   - `&resume=bonus&ramt=2`：恢復時和結束後下注額都要是 2.00，下一手 BASE 也是 2.00。
10. **[77] 社交稽核：**
    - `?social=true&currency=XGC`，每個畫面跑 `__textAudit.scan()`：開場卡、主遊戲、下注清單、購買選單＋確認框、自動轉面板、Shift+A 的共用面板（有 LOSS LIMIT）、Settings、規則五個分頁、賠率表、FG 開場與結算、大獎、回放卡、餘額不足提示。
    - 另跑一次「URL 不帶 social、但 authenticate 回 `jurisdiction.socialCasino=true`」，要看到英文社交用語。
11. **Pack 數值等級：** 強制一本有 100×、250× Pack 的 FG book，用原生解析度抓 canvas，確認底色：1–5× 黃、10–50× 橘、100／250× 黑底黃字（`SackBadge.svelte:17-21`），每一級的數字都讀得到。
12. **封頂 book：** 播任一本封頂的 book，MAX WIN 之後計數器不能再跳數字或「+10」（books 裡封頂後還有一個不升級的 `banditMeter` 事件）。
13. **Console 與 Network：** 開局、一手主遊戲、一次購買、一次回放。不能有請求打到 `use.typekit.net`、`fonts.googleapis.com`、`staging-1-0.twist-game.app`、`test-fart-cdn-bucket…`，也不能有 404（靜態檢查 247 個參照全部解析得到）。Console 不能出現 `key "…" is not found in the loadedAssets`（靜態比對：程式裡用到的 sprite key 都在 `game/assets.ts` 裡）。
14. **[228]：** 下注清單、購買選單、規則頁開著時按 Space：不能開轉，頁面也不能捲動。

---

## 5. 給人看的（NEEDS A HUMAN）

- **[217]：** 看完所有圖騰（含逐格動作）、兩個角色的全部動作、FG 開場和大獎畫面、商店圖：有沒有不當內容，人物是不是都是成年人。
- **[253]：** 拿名稱、logo、「Wild 收集數值符號＋計數器升級」這個機制，和市面同類作品（特別是 Big Bass 一類）比較，判斷會不會被認為太像。
- **商店圖（不在 checklist）：** 縮圖背景是偏灰的藍，請 Stone 判斷是否符合「不暗、明亮」（store-art-not-dark）。背景和封面都沒有文字或倍數；縮圖前景只有 DJ 一個人，封面兩個人。Studio 上目前掛的是不是這版沒有驗證。

---

## 6. 附註（advisory，不是 Engine checklist 的擋件）

- **A1 Chromium 換曲後音樂可能是靜音：** 見 [107] 的附帶說明（`Sound.svelte:494-499`、`:528-533`）。
- **A2 bundle 裡用不到的外部網址：**
  - `staging-1-0.twist-game.app`、`test-fart-cdn-bucket.s3…`，以及一段範本規則「SUPER SPIN … 97.0% … 5000x」，都來自 `packages/state-shared/src/constants.ts` 的 `DEFAULT_BET_MODE_META`／`DEFAULT_GAME_RULE_META`。前者在 `context.ts` 被換掉，後者沒有任何地方用到。
  - `use.typekit.net`、`fonts.googleapis.com` 是 webfontloader 的預設值，`fonts.ts:16` 的 `setFontKit(null)` 已經讓它不發請求。
  - 建議把範本常數清掉，讓評審 grep 網址時乾淨。
- **A3 寫死的數字（目前都對）：**
  - 載入提示 ssTip1／4／5（`i18nText.ts:488, 542, 560`；16 個語系的數字一致：10／12／15、4／8／12 +10、×2／×3／×10）。
  - `BoardFrame.svelte:73` 的 `(1024)`、`betModeMeta.ts:43` 的 `'10,000×'`。
  - 改數學時要記得一起改（trap #4）。
- **A4 `toLocaleString()` 沒有指定語系：** `ModalGameRules.svelte:146, 156, 170, 376`、`ModalPayTable.svelte:142, 181`、`ModalBuyBonus.svelte:162`。德文瀏覽器上會顯示「10.000×」。建議改成 `'en-US'`。
- **A5** 上傳包 `index.html` 沒有 `<title>`。
- **A6** 規則、賠率表、購買選單都只有英文，其他 15 種語言的玩家看到的也是英文。不在 checklist 裡（[239] 只要求英文）。
- **A7 錯誤視窗原樣顯示 RGS 的訊息，而且關不掉：** `ModalError.svelte:15-19`（`persistent`）。社交模式下，如果伺服器訊息帶禁字就會露出來。在別的分頁用掉餘額（`ERR_IPB`）或碰到損失上限（`ERR_GLE`）時，玩家只會看到這個關不掉的框。主 wp 的 `createPrimaryMachines.ts:36-82` 已經把這兩種錯誤換成固定提示，並且會重抓餘額（`requestBalance`），這個 worktree 還沒有。
- **A8 下注金額沒有四捨五入：** `rgs-requests.ts:69` 送 `amount × 1e6`，例如 2.01 會變成 2009999.99…。標準級距不會遇到。共用程式碼。
- **A9** 封頂後還有一個 `banditMeter` 事件（不升級），畫面確認見需實機 12。
- **A10 鍵盤快捷鍵沒寫進操作說明：**
  - 快捷鍵：Shift+I／G／P／T／S／A／B／F／↑／↓，以及按住 Space 連轉。
  - Shift+A 打開的是另一個自動轉面板（有 LOSS LIMIT、SINGLE WIN LIMIT），和下注列那個只選回合數的面板不一樣。
  - Sumo 用同一套快捷鍵也過審，所以只列附註。
- **A11** 規則 SIGNALS 分頁的 Pack 圖（`ModalGameRules.svelte:160`）是空白牌子，沒有數值章。house 規則是「圖示要和盤面一致（含章）」；賠率表那張有 5× 黃章，是對的。
- **A12** 操作說明 Volume 那一列用 `soundOn.png`，但選單裡畫的是程式畫的喇叭和音符，兩者對不上。
- **A13** 共用的 `ModalAutoSpin` 只能用 Shift+A 打開。
- **A14 [31] 確認框只寫倍數：** 建議在確認框加上金額，例如「Total: €100.00」，修 [222] 時一起做。
- **A15 主 wp 和這個 worktree 的共用套件分歧（Shared fixes don't reach worktrees）：**
  - `diff -rq -x node_modules` 兩邊共有 36 項不同，我讀了跟 checklist 有關的 8 個檔：`createPrimaryMachines.ts`、`createIntermediateMachineBet.ts`、`ModalError.svelte`、`Popup.svelte`、`rgs-requests.ts`、`rgsFetcher.ts`、`stateConfig.svelte.ts`、`stateUrl.svelte.ts`。
  - 只有這個 worktree 有的：`newGame` 前的餘額守門與按住 Space 的餘額檢查；`useJurisdictionSocial`／`replayAmountFallback`（主 wp 對應的叫 `useRgsSocialCasino`，沒有回放金額預設值）；`Popup` 不再把內容重複畫一份。
  - 只有主 wp 有的：`ERR_IPB`／`ERR_GLE` 轉成玩家提示，以及 `requestBalance`；`ModalError` 遇到物件型錯誤時印出 JSON。
  - 兩邊的 `betCostMultiplier` 都只算 activate，按全額算的版本只在 wp-fishnet。
  - 其餘 28 項（UI 按鈕、版面、pixi 初始化、音效）沒有逐一讀。

---

## 7. 我實際做了什麼／沒做什麼

**做了：**
- 讀了檔案：`engine-self-check.md`、`docs/stake-submission-rules.md`、交接檔、10-25 與 11-14 的 self-check、Fishnet 的範本報告。
- 逐行讀了 app 的規則、賠率表、購買選單、下注列、BuySign、StaticUI、Modals、ReplayIntro、ResumeBet、Sound、socialTerms、betModeMeta、i18nText，以及共用的 Authenticate、stateBet、stateUrl、stateConfig、createPrimaryMachines、各中介 machine、EnableShortcuts、EnableSpaceHold、EnableHotkey、ButtonBetProvider、ModalBuyBonusConfirm、ModalSettings、ModalAutoSpin、AutoSpinsStartButton、ModalError、legal、amount、rgs-fetcher、rgs-requests。
- 跑了 `stakecli compliance upload/StaticShift/math`（離線）和 `node design/check_social_words.mjs`（唯讀）。
- 自己寫的檢查：查表重算 RTP；串流全部 200,000 本 books；資源路徑解析；bundle 網址與 loader 字樣 grep；build 和上傳包的 diff；`wp-banandit/packages` 和 `wp/packages`、`wp-fishnet` 的比對；看過 UI 底板、logo、W／S／P／H1、商店縮圖與封面。

**沒做：**
- 沒有開遊戲或瀏覽器。
- 沒有跑 `pnpm build` 或 package.json 裡的 build 閘門；`sync_math_config.mjs` 會寫檔，所以刻意沒跑。
- 沒有跑 `preflight.py`、`ship.sh --check`、`bar_audit`、`ui_center_audit`、`phone_memory_probe`、`check_cast_underlay`。
- 沒有呼叫平台 API 核對 Studio 上目前發布的版本，只依 README 寫的 v31／v3。

---

## 8. 下一步

可以一次修一條、修完重查：
1. [222]：鎖住確認框裡的快捷鍵，加上全額複查。
2. [107]：音量同步改走增益節點，WebKit 加 `muted`。
3. [171]：回放不掛快捷鍵。
4. [235]：補購買選單 −／＋ 的說明，統一社交版的 Win table 名稱。

這些都是前端的改動，不在我的工作範圍，交給 frontend；修完由 QA 照第 4 節重跑。

---

## 交接段落（沒有寫進 `docs/handoff/StaticShift.md`，因為這次只准寫這個資料夾；要的話貼上去）

```markdown
## 2026-12-16 — stake-compliance（官方 self-check 靜態半，front v31／math v3 上傳包）
**Did:** 讀程式碼、上傳包、數學做官方 self-check 靜態半；串流全部 200k books；結果在 wp-banandit/apps/StaticShift/design/qa/selfcheck-1216/STATIC_REPORT.md。
**Found:**
- [222] FAIL（blocking）：buy 模式的最後守門只按 1 倍算（packages/state-shared/src/stateBet.svelte.ts:86-91 → createPrimaryMachines.ts:146），確認框 CONFIRM 不複查（components-ui-html/ModalBuyBonusConfirm.svelte:19-29），確認框開著時 Shift+↑ 仍能改下注額（components-ui-pixi/EnableShortcuts.svelte:112-118）→ 餘額不夠的購買會送出。
- [107] AT RISK：WebKit 非 Chromium 的音樂只靠 audio.volume（Sound.svelte:216-224, 528-533），iOS 上 volume 是唯讀，靜音可能無效；Chromium 換曲後增益節點卡在 0（:494-499，advisory）。
- [235] AT RISK：購買選單的 −／＋（FREQUENCY SELECT）沒寫進操作說明；社交版選單 WIN TABLE ≠ 標題與說明的 PLAY TABLE（socialTerms.ts:43-46）。
- [171] AT RISK：回放仍掛 EnableShortcuts／EnableSpaceHold（StaticUI.svelte:33-35），Shift+B／A 可開下注面板（送不出請求）。
- Advisory：範本外部網址的死字串、寫死的提示數字、toLocaleString 沒指定語系、沒有 <title>、ModalError 顯示原始訊息、金額沒四捨五入、SIGNALS 分頁的 Pack 圖沒有章。
**Verified:** RTP 96.05／96.07／96.09、max 10,000×（查表＋stakecli PASS）；sprite key 與 11 種 book 事件的處理都對得上；books：派彩＝查表、路數贏分＝賠率表、Scatter 10／12／15、W 只在 2–5 輪、FG 無 S、計數器 4／8／12 +10 ×2／×3／×10、最多 45／40／30 轉、Pack 數值集合、封頂；build⊇上傳包、math＝publish_files；252 個資源參照都解析得到；social guard OK。
**Unverified:** 所有瀏覽器項目（[274]、尺寸、回放、長金額、社交執行期稽核、console／network、真 iPhone 靜音）；build 閘門、preflight、平台上的發布狀態。
**Next:** frontend 修 [222]／[107]／[171]／[235]；QA 照報告第 4 節重跑；修完把 [222] 寫成 preflight 閘門並移植到未上線款。
```
