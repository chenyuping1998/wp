# Static Shift 官方 self-check（front v31／math v3 上傳包）— 2026-12-17

**更新（12-17 10:30）：這兩項 FAIL 已在 front v32 修好，實機重跑通過（見下面「修正狀態」）。其他項目沿用 v31 的結果。**

**v31 的結論：照 v31 送審會被退。** 有兩項 FAIL，實機都重現了：
- [222]：購買確認框開著時按 Shift+↑，會送出餘額不夠的購買。
- [171]：重播結束後，用快捷鍵還能打開購買選單和自動轉面板。

兩項都是同一個原因：鍵盤快捷鍵在不該作用的時候還在作用。另外有 4 項 AT RISK。

清單以外還有一個玩家一定聽得到的問題：**在 Chrome 上，FG 結束回到主遊戲後，背景音樂就沒了**，量到的輸出是 0。

- **對象：** `upload/StaticShift/frontend`（front v31）＋ `upload/StaticShift/math`（math v3），2026-12-15 22:12 發布，未送審。
- **怎麼查的：**
  - 讀程式：[STATIC_REPORT.md](STATIC_REPORT.md)，有逐行證據。
  - 實機：上傳包放在平台深層路徑 `/games/studio/game-slug/1/`，用試玩假伺服器回真的 books，無頭 Chrome 依序跑，沒有和其他工作階段同時開 Chrome。
    - 第一輪 64 頁；腳本修正後分四批重跑 21＋3＋1＋2 頁（見文末），被重跑取代的舊頁已刪。
    - 有效結果共 67 頁、515 次社交用語掃描：513 次 PASS，另外 2 次是故意塞禁字的反向測試，有被抓到。
- **檢查本身沒改遊戲程式。** 之後 Stone 選「先修兩項快捷鍵」，改完發布 front v32（見下節）。**沒有送審**，照 12-16 的決定等賽車診斷；H1c 移植也還暫停。

## 修正狀態（12-17 10:30，front v32 已發布、未送審）

Stone 選「先修兩項快捷鍵」。v31 的兩項 FAIL（[222]、[171]）在 v32 實機重跑都通過（`runtime/out_fix1217/`、`runtime/out_fix_small/`、`runtime/out_fix_reg/`）。其他項目沿用 v31 的結果：4 項 AT RISK 和 A1 還沒修。
- **[222] → PASS：**
  - bal 120 確認框按 Shift+↑，下注仍 $1.00、框上寫 $100.00，只送 1 筆 `1000000:BONUS`。
  - SUPER 只送 `1000000:SUPERBONUS`。
  - Shift+↓ 也不再改價。
  - 截圖：`runtime/out_fix1217/fix_b222_up_fs_confirm_after_keys.jpg`。
- **[171] → PASS：**
  - 社交重播播完後，Shift+B／F／A 都沒打開面板。
  - 按住 Space 0 筆錢包請求。
  - 截圖：`runtime/out_fix1217/fix_r171_keys_social_1440_kA.jpg`。
- **空盤面快捷鍵照常（回歸）：** Shift+↑／↓、Shift+B 開關、Shift+A、Shift+I 都正常；Space 送 1 筆。
- **改動後的迴歸（`runtime/out_fix_reg/`）：**
  - 買完 FREE SPINS（bal 120 → 20.70）回主遊戲，點 Space 和按住 Space 都照常送 `BASE`，每手 $1，沒有誤跳餘額不足。送出前的全價檢查不會擋到買完之後的主遊戲。
  - v31 經過這幾個檔的舊頁重跑，結果都和 v31 相同：bal 2.5 按住 Space（1440、390）、149.99 購買卡變灰、餘額 0、面板開著按 Space、Space 下注。
  - 餘額 0 那頁有一處行為改變：餘額不足提示開著時 Shift+A 不再作用，要先關提示。
  - 社交模式確認框寫「100,000,000.00 GC」，兩次用語掃描 PASS（`runtime/out_fix_reg/fix_confirm_social_1440_confirm.jpg`）。
- **沒實際觸發過的兩道備援：** 確認框的再檢查、送出前的全價檢查。從畫面上已經走不到，所以只有程式證據。
- **改了哪裡：**
  - 共用 `EnableShortcuts.svelte`：有視窗或重播時，改價、開購買、開自動轉的鍵不作用。
  - 共用 `createPrimaryMachines.ts`：送出前用模式全價檢查餘額。
  - Static 自己的 `ModalBuyBonusConfirm.svelte`：寫出金額（A14），CONFIRM 時再檢查一次。
  - `StaticUI.svelte`：重播時不掛按住 Space。
- **確認框新加的金額：** 在 400×225 到 1440 的六種尺寸都看得到金額和 CONFIRM。400×225 的說明文字要在框內捲動（`runtime/out_fix_small/fix_confirm_400225_confirm.jpg`，同 [195]）。

---

## 1. 總結

**32 PASS · 2 FAIL · 4 AT RISK · 2 NEEDS A HUMAN · 1 N/A**（41 個 guideline ID，程式＋實機都跑過）

和昨天只讀程式時比：
- [171] 從 AT RISK 升為 FAIL（實機確認）。
- 原本列「需實機」的五項：[274]、[194]、[243] 通過；[193]、[195] 是 AT RISK（購買選單在矮畫面要捲才看得到 BUY 鈕）。

| 模式 | RTP | 最大獎 | stakecli |
|---|---|---|---|
| base（1×） | 96.05% | 10,000× | PASS（2★／3★） |
| bonus（100×） | 96.07% | 10,000× | PASS |
| superbonus（150×） | 96.09% | 10,000× | PASS |

---

## 2. FAIL 與 AT RISK

### [222] Insufficient balance sends no play request：**FAIL**（實機重現）

**Found：**
- **重現一：** `bal=120`，下注 1.00。
  1. 開購買，按 FREE SPINS（100×，卡上寫 $100.00）。
  2. 確認框出現後按一次 **Shift+↑**，下注變 2.00。
  3. 按 CONFIRM。

  結果送出一筆 `/wallet/play {amount: 2000000, mode: BONUS}`。實際要 200，餘額只有 120，靠伺服器回 `ERR_IPB` 才擋下來。
  - 截圖：`runtime/out_extra/b222_up_fs_confirm_after_keys.jpg`、`runtime/out_extra/b222_up_fs_later.jpg`。
- **重現二：** `bal=150`，SUPER FREE SPINS（150×），同樣步驟。送出 `SUPERBONUS 2,000,000`，實際要 300。
- **被拒之後：** 玩家看到一個**關不掉**的「Sorry, something went wrong.」，只能重新整理。
  - 框裡寫「[object Object]」，是因為試玩假伺服器把錯誤包成物件。正式伺服器應該會顯示錯誤碼。
  - 關不掉這點和伺服器無關。
- **原因（程式）：**
  - `packages/state-shared/src/stateBet.svelte.ts:86-91` 的最後一道守門把購買當 1 倍算。
  - `components-ui-html/ModalBuyBonusConfirm.svelte` 按 CONFIRM 時不再檢查。
  - `components-ui-pixi/EnableShortcuts.svelte:112-118` 的 Shift+↑／↓ 只看是不是閒置，不看有沒有視窗開著。
- **反方向也有問題（A14）：** 同樣步驟改按 Shift+↓，卡上寫 $100.00，實際只扣了 $50（下注 0.50）。玩家看到的價錢和實際扣的不一樣。
- **其他路徑實機都有擋：**

  | 情境 | 結果 |
  |---|---|
  | `bal=2.5` 按住 Space 24 秒（1440、390 兩種尺寸） | 只送 2 筆，0 筆 ERR_IPB |
  | `bal=149.99` | SUPER 卡變灰；選單裡 ＋ 到 2.00 時兩張都灰，回 1.00 恢復 |
  | 餘額 0 | Space、自動轉 START、購買卡都只跳提示，0 筆下注 |

**Fix（第一個最小）：**
1. `EnableShortcuts.svelte`：有視窗開著（`stateModal.modal !== null`）時，方向鍵和 a／b／f 不作用。
2. `ModalBuyBonusConfirm.svelte`：送出前再算一次「下注額 × 模式倍數 ≤ 餘額」，不夠就跳餘額不足提示。確認框順便寫出金額（A14）。
3. 穩健版：照 wp-fishnet 的 `requireAffordablePlay()` 移植，`betCostMultiplier` 對所有模式都乘倍數。
4. 修完寫成 preflight 閘門（H1c），並移植到其他未上線款。

### [171] Replay URLs load and play the event：**FAIL**（實機確認，評審撞到的機率低）

**Found：**
- 重播本身沒問題：
  - 只打 `/bet/replay/static-shift/31/{mode}/{event}`，0 筆 `/wallet/*`。
  - 先出開場卡，再出重播卡，按 Start Replay 後照 book 播完，結果留在畫面上。
  - 下注列換成六列重播資訊。
- 問題在**重播播完之後**（社交模式、1440）：
  - 按 Shift+B，打開購買選單「CHOOSE YOUR FEATURE」。兩張卡都是 INSUFFICIENT BALANCE。
  - 按 Shift+A，打開自動轉面板，「START AUTOPLAY」可以按。按下去會跳「Insufficient balance … top up your balance」。
  - 按住 Space 3 秒：沒有送出任何請求。
  - 截圖：`runtime/out_rerun2/r171_keys_social_1440_kB.jpg`、`runtime/out_rerun2/r171_keys_social_1440_kA.jpg`、`runtime/out_rerun2/r171_keys_social_1440_kA_start.jpg`。
- 條文要求「All betting controls are hidden or disabled, and there's no way into normal play」。
  - 錢包確實打不到，所以「進不了正常遊戲」這半句成立。
  - 但自動轉的 START 鈕既沒藏也沒停用，所以「hidden or disabled」這半句不成立。
  - 要評審在重播裡按快捷鍵才會看到。
- 原因：`src/components/ui/StaticUI.svelte:33-35` 在重播時照樣掛上快捷鍵和按住 Space 連轉。

**Fix：** `StaticUI.svelte:34` 改成 `{#if platformUx()?.shortcuts && !stateReplay.enabled}`，`EnableSpaceHold` 包進同一個條件。修完重跑這一頁。

### [193] Laptop 1024×576 ＋ [195] Popout S 400×225：**AT RISK**（購買選單要捲才看得到 BUY 鈕）

**Found：**
- **1024×576：** 購買選單打開時，兩顆 BUY 鈕在 543–597 px，畫面只有 576 px 高，按鈕被切掉一半。
  - 選單本身可以捲（內容 622 px，可見 488 px），捲一下就看得到。
  - 截圖：`runtime/out_sizes/long_CAD_1024576_buy.jpg`。
- **400×225：** 選單變成單欄，捲動內容 1,120 px，可見只有 183 px，要捲大約五個畫面。
  - 第一個畫面只看得到標題和 FREQUENCY SELECT。
  - 卡片圖、說明、BUY 鈕從來不會同時出現在畫面上。
  - 截圖：`runtime/out_rerun/buy_scroll_400225_*.jpg`。
- **800×450：** 兩顆 BUY 鈕都在第一個畫面，這個尺寸沒問題。
- 原因：`ModalBuyBonus.svelte:203` 的精簡版面只在「寬 ≥ 47rem 且高 ≤ 32rem」時啟用。
  - 1024×576 的高度是 576，大於 32rem（512），沒吃到。
  - 400×225 的寬度小於 47rem，也沒吃到，反而套到直式的單欄規則。
- Deadwood 被打過「poor UI」，原因就是按鈕在畫面外，所以列為風險。

**Fix：**
- 精簡版面的條件改成「橫式且高 ≤ 600 px」，不再限寬。
- 400×225 改成兩欄並排、拿掉卡片圖，讓 BUY 鈕在第一個畫面。
- 改完用 `runtime/plan_rerun.json` 的 buy_scroll 三頁重查。

### [107] Sound can be turned off：**AT RISK**（桌機確認可以全靜音；iPhone 還沒驗）

**Found：**
- **桌機 Chrome（實機量輸出）：**
  - 開聲音時，閒置輸出峰值 0.063。
  - 按 Shift+S 把主音量關到 0 後，下列全部是 0：閒置、轉輪、大獎、FG 開場卡、24 段 FG。
  - 只有一段是 0.00001，可以忽略。
  - 測的是 Shift+S（主音量），沒有測選單裡的音樂滑桿。
- **iPhone／iPad：** 背景音樂在非 Chromium 的 WebKit 只靠 `audio.volume`（`Sound.svelte:216-224, 528-533`），iOS 會忽略這個值，所以靜音可能無效。這台機器測不出來，要真的 iPhone。

**Fix：**
- 音量同步改用 `setMediaLevel()`，走增益節點。
- WebKit 那條路加 `audio.muted = level <= 0`。
- 這個修法同時修 A1（見第 6 節第 1 條）。

### [235] Every control is explained：**AT RISK**（只讀程式的結果，沒變）

- 購買選單裡的 −／＋（FREQUENCY SELECT）沒寫進操作說明。
- 社交版的名稱對不起來：選單寫「WIN TABLE」，標題和說明寫「PLAY TABLE」。
- 詳見 [STATIC_REPORT.md](STATIC_REPORT.md) 第 2 節。
- **Fix：** Buy Bonus 那一列補一句 −／＋ 的作用；`socialTerms.ts` 的名稱改成和選單一致。

---

## 3. 完整表（照 checklist 順序）

程式層的證據在 [STATIC_REPORT.md](STATIC_REPORT.md) 第 3 節。這裡只寫實機看到的，或判定和那份不同的地方。

| ID | Guideline | Verdict | Evidence |
|---|---|---|---|
| 181 | Authenticates with the RGS on launch | PASS | 開局打 `rgs_url` 的 authenticate；正常頁 0 個外部請求。 |
| 274 | Fails correctly with an invalid rgs_url | PASS | `rgs_url=example.com`：錯誤框「Sorry, something went wrong. TypeError: Failed to fetch」一直留著。Shift+I、Escape、Space、點畫面都關不掉，背後也點不到；只打了 example.com 這個指定的主機（1440、390 兩種尺寸）。昨天讀程式以為 Shift+I 能把它換掉，實機不會。 |
| 183 | Pressing bet sends a successful play request | PASS | Space／Spin 送 `/wallet/play {amount, mode: BASE}`，金額、餘額都對。 |
| 275 | No Stake Engine loader | PASS | 載入畫面是自家的；包裡沒有 Engine loader。 |
| 213 | Title is unique and avoids restricted terms | PASS | Static Shift。 |
| 217 | No offensive or inappropriate content | NEEDS A HUMAN | 見第 4 節。 |
| 253 | Distinct from existing titles | NEEDS A HUMAN | 見第 4 節。 |
| 242 | Uses every bet parameter from authenticate | PASS | 只給四級（1、1.25、1.5、2）、預設 1.5：開局 $1.50；Shift+↑ 停在 $2.00、Shift+↓ 停在 $1.00；實際送出 2,000,000 和 1,000,000（1440、390）。 |
| 187 | An active round restores its bet amount | PASS | 未完成的 BASE、BONUS 回合以 5.00 恢復：畫面 $5.00，下一手送 5,000,000 BASE（1440、390）。 |
| 219 | Supports and displays currencies correctly | PASS | MX$260,300,000.00、CA$、€、¥（兩位小數）、SC／GC，在 1024／800／425／400 寬都沒被截掉。下注列是 canvas 畫的，網頁檢查量不到，所以 400×225 的 MXN、JPY 兩頁用 3 倍解析度重拍：餘額 ¥260,300,000.00／MX$260,300,000.00、贏分 ¥61,300,000.00／MX$61,300,000.00（1,000,000 × 61.3）、押注 ¥1,000,000.00／MX$1,000,000.00，第一個貨幣符號到最後一位小數都在框內（`runtime/out_rerun4/long_JPY_400225_base.jpg`、`runtime/out_rerun4/long_JPY_400225_afterwin.jpg`、`runtime/out_rerun4/long_MXN_400225_afterwin.jpg`）。購買卡 ¥100,000,000.00 取自網頁文字。這個尺寸的字非常小（附註 A20）。 |
| 273 | Sub-cent payouts display correctly | PASS | 程式層（最多 4 位小數）。 |
| 221 | Zero-win rounds send no end-round | PASS | 兩手零派彩 0 筆 end-round，一手中 $61.30 送 1 筆。 |
| 222 | Insufficient balance sends no play request | **FAIL** | 見第 2 節。 |
| 228 | Space bar places a bet | PASS | Space 送一筆下注。下注清單、購買選單、規則頁、自動轉面板開著時按 Space：0 筆、頁面不捲（四張截圖都確認面板是開的：`runtime/out_extra/s228_panels_*.jpg`）。 |
| 227 | Main frame doesn't scroll | PASS | 每個尺寸、每個畫面 `scrollY` 都是 0。 |
| 104 | Autoplay needs a confirmation step | PASS | Shift+A／Auto 只打開面板，要按 START AUTOPLAY 才開始。 |
| 31 | High-cost modes need confirmation | PASS | 卡片 → 確認框 → CONFIRM。附註 A14：確認框沒寫金額。 |
| 107 | Sound can be turned off | **AT RISK** | 見第 2 節。 |
| 25 | RTP and max win are stated | PASS | 96.05／96.07／96.09%、10,000×，和 stakecli 一致。 |
| 24 | Every symbol's payout is shown | PASS | 程式層。 |
| 26 | Win combinations are explained | PASS | 程式層；實機中獎金額＝下注 × 倍數（$1 × 61.3 = $61.30；€5 × 61.3 = €306.50；封頂 10,000.00 GC）。 |
| 27 | Every mode has a description and cost | PASS | 程式層。 |
| 29 | Free games and re-triggers are explained | PASS | 程式層＋books 逐本核對。 |
| 235 | Every control is explained | **AT RISK** | 見第 2 節。 |
| 185 | General disclaimer is present | PASS | 規則 DETAILS 分頁。 |
| 266 | Mystery Mode chances are accurate | N/A | 沒有神秘模式。 |
| 193 | Laptop 1024×576 | **AT RISK** | 主畫面正常、不捲、盤面在框內；購買選單的 BUY 鈕被切掉一半，要捲一下（第 2 節）。 |
| 195 | Popout S 400×225 / L 800×450 | **AT RISK** | 800×450 正常；400×225 的購買選單要捲大約五個畫面（第 2 節）。開場卡在 400×225 點得過去。 |
| 194 | Mobile 425×812 | PASS | MXN 長金額放得下；購買選單卡片直排、可以捲；盤面在框內。 |
| 223 | Double-tap zoom is disabled on mobile | PASS | viewport `user-scalable=no`。 |
| 239 | English is supported | PASS | 規則、賠率表、購買選單都是英文。 |
| 240 | Invalid languages don't break the display | PASS | `lang=zz`、de、ar、ja、ru 都正常開；規則與賠率表在 1024、400、425、320 寬都能捲到底。 |
| 77 | All text uses social wording | PASS | 社交模式在 1440、390、1000×452 三種尺寸各掃 51 個畫面；`jurisdictionSocial`（網址不帶 social）5 個；餘額不足 2 個；FG、大獎、封頂、收集 147＋59 個；重播 140 個：**全部 PASS**。反向測試：故意塞進「a pay-anywhere slot」（畫布）和「Total bet 1.00」（DOM），兩個都被抓到。 |
| 78 | SC and GC currencies, no "$" | PASS | 「1.00 SC」「10,000.00 GC」，社交畫面沒有 $。 |
| 225 | Mode names use social wording | PASS | 重播卡、購買卡、確認框都是 Base Game／Free Spins／Super Free Spins。 |
| 188 | The replay has no restricted words | PASS | 社交重播卡：Play Replay／Base Play／Feature Multiplier／Total Play Amount／Final Multiplier，掃描全部 PASS。 |
| 171 | Replay URLs load and play the event | **FAIL** | 見第 2 節。 |
| 172 | Optional parameters are applied | PASS | `amount=-1`、`abc`、不帶 → $1.00；`currency=EUR&lang=fr&amount=5000000` → 法文卡「Mise de base €5.00」「Coût total de la mise €500.00」。附註 A21。 |
| 173 | The replay can be watched again | PASS | 播完後按下注列的重播鈕，從觸發那一手重新播（1440、400×225、社交 super 都有截圖：`runtime/out_rerun/replay_*_again*.jpg`）。 |
| 174 | Bet cost and multiplier are shown | PASS | 卡片和下注列都有 Mode、Base Bet、Cost Multiplier、Total Bet Cost、Payout Multiplier（0.7x、61.3x、1.9x，單位正確）、Total Win。正式伺服器的回放沒有驗。 |
| 243 | Replays work at popout S (400×225) | PASS | 重播卡六列＋Start Replay 都在畫面內，不捲。 |

**清單外的必查：**
- **外部主機：** 正常頁 0 個外部請求；包裡也沒有任何檔案缺漏（「requests the package could not answer: 0」）。
- **Console：** 沒有錯誤，只有警告（附註 A18、A19）。

---

## 4. 給人看的（NEEDS A HUMAN）

- **[217]：** 圖騰（含逐格動作）、兩個角色的全部動作、FG 開場卡、大獎與 MAX WIN 牌、商店圖。看有沒有不當內容，人物是不是都是成年人。
- **[253]：** 拿名稱、logo、「Wild 收集數值符號＋計數器升級」這個機制，和 Big Bass 一類作品比，判斷會不會被認為太像。
- **iPhone 靜音（[107]）：** 真的 iPhone 用 Safari 開，主音量拉到 0、音樂滑桿拉到 0，主遊戲、FG、大獎時都要完全沒聲音。

---

## 5. 這次沒有涵蓋的

- **人物動作（poor animations）：** house 簡報檢查的第 3、4 項這次沒有重跑。
  - v31 的人物在發布前已經過 API 動畫複查和 silhouette diff。
  - v29 被打 Poor animations ×2 這件事，照 12-16 的決定，等賽車診斷（`new-games/hairpin-heat/qa/review-1216/`）找出共同原因再一起修。
- **正式伺服器：** 回放資料和錯誤格式只用試玩假伺服器驗過。
- **真 iPhone：** 見 [107]。

---

## 6. 附註（不在 checklist，但值得修）

- **A1 FG 結束後主遊戲背景音樂消失（Chrome 確認）：**
  - 主遊戲閒置時有音樂（峰值 0.066）。
  - FG 打完、按掉 TOTAL WIN 回到主遊戲後，閒置連量 14 段（約 70 秒）全是 0。
  - 再轉一手主遊戲，轉輪時有音效（峰值 0.18），停下來又是 0。
  - 截圖 `runtime/out_rerun/a1_music_after_fg_after_fg_shot2.jpg` 確認當時就是主遊戲閒置畫面。
  - 原因：換曲時新的那首增益節點設成 0（`Sound.svelte:497-499` 交叉淡入），之後的淡入只改 `.volume`、不改增益節點（`:531`），所以一直是 0。
  - 影響 Chrome 桌機和 Android。和 [107] 是同一段程式，一起修。
- **A14 購買確認框只寫倍數、沒寫金額：** 配合 [222]，確認框加上「Total: $100.00」。
- **A15 錯誤框關不掉：** `ERR_IPB`（別的分頁用掉餘額）、`ERR_GLE`（損失上限）時，玩家只能重新整理。主 wp 已經把這兩種換成提示並重抓餘額，這個 worktree 沒有。
- **A18 PixiJS 棄用警告：** 每頁 4 條（載入畫面的 `beginFill／drawRect` 寫法），重播頁多 1 條（文字樣式）。只是警告。
- **A19 lingui「Uncompiled message」警告：** 下注列的 BUY BONUS／BALANCE／WIN／BET 每次重畫都印一次，一手 FG 可以印上千條。評審開 console 會看到一大片警告，建議把共用列的字串編譯或改成不走 lingui。
- **A20 400×225 的長金額很小：** MX$260,300,000.00 沒被截掉，但字大約 5 px 高。
- **A21 法文重播卡的模式名稱還是英文**「Free Spins」，其他欄位都翻了。
- **A22 社交模式押注最大時，購買選單的「1,000,000.00 GC」會把 GC 擠到第二行。**
- 置中檢查只找到 1–6 px 的小偏移（購買選單底部的 RTP 那行、右上角 ×、規則分頁標籤），畫面上看不出來，不列為問題。
- 文字超框檢查（67 頁、226 次）：
  - 右上角「×」每次都報超出按鈕 5 px（各尺寸共 61 次）。這是字形外框比按鈕大，截圖上 × 完整。
  - 規則頁內文報超框（1024×576、320×568、社交 CONTROLS 分頁）：內文在捲動區裡，下面還沒捲到，正常。
  - 真的超框只有一處，就是 A22 的「1,000,000.00 GC」（390×844 押注選單，超出 17 px）。
- 其餘附註（範本死網址、`toLocaleString` 沒指定語系、沒有 `<title>`、SIGNALS 分頁的 Pack 圖沒有章……）見 [STATIC_REPORT.md](STATIC_REPORT.md) 第 6 節。

---

## 7. 下一步

照官方流程「先報告，再一條一條修」。建議的修正順序：
1. [222]＋[171] 一起修，都是快捷鍵的守門：有視窗開著或在重播裡時不作用，確認框再算一次全額並顯示金額。
2. A1＋[107]：音量走增益節點，WebKit 加 `muted`。
3. [193]／[195]：購買選單在矮橫式畫面改成精簡兩欄。
4. [235]：補 −／＋ 說明，統一社交版名稱。

每一條修完都用 `runtime/` 裡對應的頁重跑。**送審照 12-16 的決定，等賽車診斷完再說。**

---

## 測試腳本的修正紀錄（給下一次跑的人）

- `run_all.sh` 原本用 `GROUPS` 當變數名，那是 bash 內建的變數（使用者群組 id），四組都沒跑。已改成 `AUDIT_GROUPS`。
- 第一輪重播、社交 FG、音量的頁沒有按掉「PRESS ANYWHERE TO CONTINUE」，量到的是停在開場卡上的畫面。已加 `CONT()`：只在畫面上有那行字時才點那行字，閒置盤面不點，不會多下注。法文是「APPUYEZ N'IMPORTE OÙ」。
- 第一輪那些頁的輸出已經刪掉，報告只引用重跑的結果。
- 400×225 的 JPY 那頁第一輪也卡在開場卡，補跑過一次（rerun3）。
- 下注列是 canvas，1 倍截圖在 400×225 看不清第一個字。`pkg_audit.mjs` 加了 `AUDIT_DPR`，MXN／JPY 兩頁用 `AUDIT_DPR=3 AUDIT_GROUPS=rerun4` 重拍，取代 rerun3 和第一輪的 MXN 頁。
- 試玩假伺服器的 `ERR_IPB` 回的是 `{error:{code,message}}`，所以畫面上出現「[object Object]」，不能當正式行為。
- 指令：`cd runtime && AUDIT_GROUPS="errors social replay sizes extra" ./run_all.sh`。它會等別的無頭 Chrome 結束才開始，不會同時跑。
