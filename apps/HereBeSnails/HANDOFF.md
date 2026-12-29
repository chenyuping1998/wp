# Here Be Snails — 交接

規格正本 `new-games/marginalia/SPEC.md`，事件合約正本 `new-games/marginalia/EVENTS.md`（都在這個庫外面）。這份只寫「接手的人會踩到的事」。

## 位置

| 什麼 | 在哪 |
|---|---|
| 前端 | `apps/HereBeSnails`，`pnpm --filter here-be-snails dev`（3071） |
| 數學 | `math-sdk/games/here_be_snails`；設定由 `design/sync_math_config.py` 寫進 `src/game/config.ts`，不要手改 |
| 測試用的真實 book | `src/dev/devBooks.json`，由 `design/lift_dev_books.py` 從 `dist/snails-playtest` 取；用情境名，不要用編號 |
| 圖 | `design/slots/slots.py` 是槽位表；`design/slots/build_slots.py` 寫登記表 `src/game/margAssets.ts` 並檢查（現在 0 張占位圖）。換圖＝同檔名蓋掉，不改程式。血條徽章用的小圖 `fears/` 是從 `symbols/` 縮的：圖示改了要跑 `build_slots.py small`，不跑 `check` 會擋。從別張圖剪出來或改色的（獎勵牌與翻頁用的空殼 `reward/shell.webp`、GILT TRIP 的金色顏料罐 `scenes/paint.webp`）由 `design/slots/derive.py` 做，來源圖換了要重跑 |
| 骨架 | 兩個主角、六隻怪物都有。`design/build_game_cast.py` 從骨架正本匯出到 `static/assets/castSpine43/<誰>/`（縮放 `SCALE`、要帶的動作 `CLIPS` 都在檔頭），`--registry` 重寫 `src/game/castRigs.ts`（產生的，不要手改），`--check` 量八張圖解開後的大小。不在舞台上的頁面（規則、說明卡）用靜止圖 `beasts/*_idle.webp`，由 `design/build_cast_stills.py` 從骨架畫，換骨架後要重跑 |
| 角色伸多遠 | `design/cast_rig.mjs` 用遊戲自己的程式播真的骨架，量每隻所有動作的外框，主角另外分「不動的／常出現的／少見的」三類、怪物另外量「只在呼吸的」，寫進 `design/cast_reach.json`，再由 `build_game_cast.py --registry` 帶進 `castRigs.ts`；版面全部從那裡算，換骨架後兩支依序重跑 |
| 聲音 | `design/sync_audio.py` 把交件的聲音複製進 `static/assets/audio/marg` 並重寫 `src/game/soundCues.ts`；交件更新後再跑一次（`check:design` 會擋落後） |
| 文案 | `src/game/snailCopy.json`（16 語），由 `design/sync_copy.py <資料夾>` 寫，正本是庫外的 `new-games/marginalia/qa/copy/<語言>.json`：改字改正本再同步，不要直接改遊戲裡的。規則頁共用的骨架（按鍵說明、RTP 表、故障條款）在 `src/game/rulesCommon.ts`，短字在 `i18nText.ts`，社交版的換字在 `socialCopy.json` |

## 誰負責哪裡

- `src/game/handlers/board.ts`：盤面和金額；`handlers/beasts.ts`：怪物、大筆、獎勵；`handlers/features.ts`：兩個特色。`bookEventHandlerMap.ts` 只合併。
- 每個事件先由 `roundView.ts` 把「桌面」往前推一格（`stateGame.before`／`stateGame.view`），演出再把畫面帶到那裡；`?hmdebug=1` 時 `tableCheck.ts` 逐事件比對。
- 頁面上所有東西的位置只從 `src/game/marginLayout.ts` 拿。
- 被點名的怪物往前站一步放大多少，由 `marginLayout.ts` 的 `nearOf` 算（不蓋上一排血條、不出畫面、不壓框內側），打中時的爆開由 `blastOf` 封頂（不落到圖騰上）。不要改回固定倍數，`check_margin_layout.mjs --prove` 會擋。
- 劍（h1）是整支不變形地揮，補間資料由 `new-games/marginalia/art/2026-12-27-v3/rigid_h1.py` 寫。重跑 `art/tools/flow_snails.py ts` 之後一定要再跑它，不然 h1 會不見。
- 主遊戲底圖和 BIG WIN 底圖是程式組出來的：`new-games/marginalia/art/2026-12-27-v3/` 的 `build.py`、`big_page.py`。樹梢在底圖第 304 px（`sceneLayout.ts` `TREETOPS`），換底圖時一起改，雲才不會飄進樹裡。
- 花瓣（`PageLife.svelte` 的 `petals`，片數在 `sceneLayout.ts` `PAGE_ART.mg.petals`）不在 `actors` 裡，`check_scene_layout.mjs` 查不到：改了要自己看 16:9 書邊和右欄價格牌。圖由 `art/2026-12-27-v3/blossom.py` 切。
- 從盤面框後長出來的東西（`sceneLayout.ts` 裡標 `tucked` 的常春藤、藤蔓）在載入頁不畫：那時還沒有框，會懸在半空（`Background.svelte` 的 `bare`）。新加的裝飾如果靠著框，一定要標 `tucked`。
- 秒數只寫在 `src/game/timing/`，三欄是一般／加速／超級加速。

## 下注、按鍵、斷線

- 翻頁還蓋著（`pageTurn.cover` 不是 0）時，點擊和按鍵都被那一頁收走（`PageTurn.svelte`），翻完立刻開放；開場、進特色、回主遊戲同一條。只收「按下」，不收「放開」：翻頁前就按著的鍵要能放開。錯誤卡開著時按鍵歸錯誤卡。
- 下注列每一顆鈕都要在自己身上按下、又在自己身上放開才算（`MummyBar.svelte` 的 `letGo`）：在翻頁上按下、翻完才放開，不會下注。加新的鈕照做，`check_safe_play.mjs` 會擋。
- 開場卡按空白鍵或 Enter 會關，那一下不下注（按著不放也不會），放開再按才算。
- 按住的鍵在視窗失去焦點、換分頁、在輸入框裡放開、按下 Command 時都當作放開（`packages/components-shared/src/keyboard.ts`，全部快捷鍵共用）。回到頁面要重新按。
- 任何面板、選單、自動轉面板、錯誤卡開著時，改押注、買特色、自動轉的快捷鍵都不動作，也不會換掉它（`EnableShortcuts.svelte`）。
- 下注和結束回合都只等 30 秒（`createPrimaryMachines.ts` 的 `ANSWER_MS`），到了就停自動轉、跳連線錯誤卡。下注不重送；結束回合失敗才重試一次，沒有回應的不重試。真的伺服器對「重複結束回合」的反應沒有試過，這裡假設第二次會被拒絕、不會多付。
- 重播網址的幣別是 XGC、XSC、XEC 就用社交版的字，就算沒有帶 `social=true`（`stateUrl.svelte.ts`，只在重播時）。模式打錯的重播網址只出錯誤卡，不出空的重播卡。
- `?hmdebug=1` 和它打開的 `window.__…` 探針只在開發版有，開關只有 `src/game/debug.ts` 一處。正式版只剩 `__HM_TRACE__`：有人先在主控台把它設成陣列，才會記下每個事件的進出時間，不改任何東西。
- 假伺服器可以演斷線：主控台設 `window.__line = { play: ['hang'], end: ['fail', 'ok'] }`（一次一格，最後一格會一直用），`window.__ends` 是結束回合被叫了幾次。

- 開場頁一出現就開始算斷線（`IntroFeatures.svelte`，約 20 秒沒有進度就跳 CONNECTION PROBLEM），不等載圖器報出總數：字型還沒到就斷線時，總數永遠是 0。
- 牌子藏起來時要自己清掉滑鼠停留的亮面（`MummyBar.svelte` 的 `hover`）：東西在滑鼠底下消失時，瀏覽器不會送離開的事件。
- `packages/pixi-svelte` 的 `bindGroupGuard`（`src/lib` 和 `dist` 都有）：字圖被銷毀後，套件遇到空位會丟錯、畫面停住但照樣下注，這支讓它不丟錯。preflight A39 會查 `dist`，更新套件時不要弄掉。

## 字級和版面

- 面板的字級下限只有一處：`src/app.html` 的 `--marg-least`（橫式 13 px、直式 12 px、400×225 那種 10.5 px）。寫 `font-size` 時用 `max(…rem, var(--marg-least))`。1440×900 以上根字級跟著視窗放大（`Modals.svelte`），購買選單和規則頁一起變大。
- 購買選單和押注清單：「往下捲還有」只在下面真的還有東西時出現，捲到底就消失、位置留著，其他字不會跳。購買選單的 MAX WIN 固定在捲動區外面：橫式和提示各站一端，直式各一行，沒有東西可捲時只有 MAX WIN 在中間。667×375 的卡片不寫 SPINS／PAGES 那個字（圖太窄），旁邊那句話開頭就是。
- 押注清單上面的金額一定是一行：先縮字，縮到 16 px 還放不下就自己站一行。
- 選單的寬度跟著最長的那行字走（葡文最長）。
- 重播列的六項都是標題和數值同一行：橫式兩欄三排、佔整個下注列，直式六排一欄（所以直式的重播鈕和旁邊的鈕一樣大，讓高度給字）。直式整個下注列最高 436 單位，再高鈕會壓到盤框下那條藤；320×568 那種又窄又短的藤比較高，讓到 472（`mummyBarGeometry.ts` 的 `isTiny`），字才讀得到。
- 面板標題的字體：英文用遊戲的花體字，其他語言整行用 Josefin（花體字沒有 Ç、Ã、Ę）。語言要等頁面知道自己的網址才看得到，所以在 `routes/+layout.svelte` 設，不能放回 `game/fonts.ts`（那支太早執行，讀到的一律是英文）。大寫字上面的符號（Ö、İ、Ã）會超出行高，標題上面緊貼捲動框就會被切掉：`copy_audit.mjs` 會量。
- 特色卡的規則左右各留 4%（`cardRules.ts` 的 `RULES_WIDE`）；插圖裡的數字只有一種大小（`SCENE_NUMBER`，插圖高的 0.46），畫面上至少 12 px：一張紙放不到這個大小就改成兩張（320×568 大多是這樣）。
- 正文一律 600：Josefin 只有 600 和 700 兩種，俄文等走系統字，寫 400 會比旁邊的數字和英文名細。

## 看起來像寫錯、其實是故意的

- 大筆探頭用 20（`handlers/beasts.ts` 的 `PEEK_HP`），規則頁寫「30 以下」：30 是數學會補刀的上限，20 是演出要不要先吊一下。剛被打到、剩 1–20 就探頭，補不補刀看起來一樣長；剩 21–30 又真的補刀時，筆在那一刻才探頭再打。`check_show_timing.mjs` 擋兩件事：20 被改掉、探頭看得出會不會補刀。
- 沒得分的主遊戲大約每四手有一隻怪物做鬼臉（`handlers/beasts.ts` 的 `taunt`）。哪一手、哪一隻由盤面算出來，重播一樣；只在一般速度，沒有人等它，下一手開轉也不打斷它。蝸牛做鬼臉時騎士會怕。
- 大獎橫幅的門檻是「基本押注」的 25／50／100／200 倍（和 book 的 `winLevel` 同一張表，加碼模式的確認卡也這樣寫），買進特色時不換算成買價。這是定案（SPEC §10 第 23 條，和底版 EarlyBid 同一套）：橫幅講的是「這一手」對基本押注的倍數，整局值不值得由特色總額卡講（沒到買價不撒紙片、不歡呼）。只有 `handlers/common.ts` 的 `showBanner` 一處決定。
- 特色總額卡看這一局實際付了多少：總額沒到就只報數，不撒紙片、不歡呼（`handlers/features.ts` 的 `covers`）。
- 骨架的動作銜接由 `castSpine43.ts` 自己混合，不用骨架執行檔內建的混合，而且每一格先回到預設姿勢再套動作：書記官的筆有三個插槽、怪物外觀會被動作換掉，中途被打斷時才不會出現兩支筆或外觀跳回完好。
- 特色裡大手拿大筆出現時，書記官手上仍拿著自己的筆。劃掉怪物的是大筆，她只往上敲一下倍數牌（SPEC §11 第 4 條）。
- 大獎橫幅上的主角一路歡呼到橫幅收起（`Win.svelte`），不在數完錢時停；特色總額卡則是數完就收（書記官站著本來就在笑）。
- 倒下的怪物不褪色；蝸牛裂開的殼留到下一隻進場。頭目第四級的寶箱跳到盤面中央，其他三級掛在牠身前。
- 開 mipmap 的是八張骨架圖和血條那幾張小圖（`assets.ts`），因為畫出來只有原圖的幾分之一；其他圖不開。
- 同一次消除有好幾組打同一隻時，數學只給一筆扣血；`src/game/volleyPlan.ts` 把它分給每一組，倒下、換階、王冠只發生在真的打到的那一組。`check_replay_order.mjs` 用真的 book 對。
- 頭目掉王冠那 0.6 秒左右不接下一個動作：`beastShow.svelte.ts` 的 `act()` 自己排隊等王冠落地，呼叫的人不用管，也沒有人等它。
- 掉血的數字自己一層（`LostHealth.svelte`，在 `Projectiles` 之後），才會在爆開的圖上面；獎勵要升起來時它往上讓或先淡掉。
- 主角手上的道具只能在 `rig.onPosed` 裡定位（骨架算完姿勢之後）；別處讀骨頭會慢一格，`check_cast.mjs` 會擋。
- 大獎每升一級，主角從高舉的手接著再跳一下（`castActs.ts` 的 `HOP_AT`），不從頭歡呼；其他動作接動作時跳過開頭 0.2 秒（`SKIP`），事件時刻不變。
- 翻頁的紙上一定有東西：進特色和特色→總額卡印徽章和特色名，其他印蝸牛殼（`pageTurn.print`）。`pageTurn.cover` 的意思：0 不在畫面上、1 全蓋、1→2 翻走、翻完歸 0。全蓋只停 0.1 秒（`FEATURE.hold`），看起來久是因為起步和收尾慢。
- 大獎的字牌落下時整塊都在畫面裡、也不蓋主角的臉（`winTitle.ts`）；放不大的部分改成從上面掉下來。
- 中獎圖騰演到高點之後還會小幅擺動，直到被丟出去（`symbolWinMotion.ts` 的 `afterglow`）；大 WILD 也是。
- 投射物的墨線在打中的那一刻就畫完（`Projectiles.svelte`）：打中後畫面會定格，晚一點收就會卡在怪物身上。
- 蝸牛倒下時頭上的牌子是一個蝸牛殼：基本遊戲裡裝什麼要等殼裂開才知道，不能提早畫出來。
- 到頂之後所有金額都寫封頂後的值（`roundView.ts` 的 `underCap`），MAX WIN 橫幅一局只出一次；大獎的信號曲等書一到就先解碼好那一局要用的，沒解好時背景音樂不壓低。
- MAX WIN 的底圖是一個空蝸牛殼（右下是殼口），沒有臉；橫式的牌子會蓋住殼的中央，是維持現況。
- 盤面上每組贏分墊一張平的小紙條（`InkText` 的 `slip`）：亮燈時底下還有圖示，金額不能直接壓在圖上。
- 牌子上寫字的位置都在 `src/game/artMetrics.ts`。`spins`（加局吊牌）已經照真圖量好，字在吊孔下面。
- 頭目的獎金牌擋在牠自己的肚子前、臉的下面；小視窗放不下時改掛在冠的上方（`marginLayout.ts` 的 `bossSign`）。會蓋到牠自己的身體，不會蓋到任何一隻的臉、血條、標題、盤面。
- 「PRESS ANYWHERE」的位置由 `fullPage.ts` 的 `press` 給：直式在最上面時鐘下面，橫式在字卡下面。底板不透明，後面不管是什麼都看不到；字的呼吸最暗停在 0.65（對比 7:1）。一行放不下 11 px 的長語言自動分兩行。
- HEAD COUNT 總額卡的劃記是「打倒幾隻」，自己一行，前面有一隻被劃掉的怪物（牠先站著再倒下，站著時也不能碰到上面那行字）；不要搬回「IN n SPINS」旁邊，會被當成局數。超過 60 隻排兩行；數學跑出來最多 96 隻（封頂局）。

## 改東西之後

- `pnpm --filter here-be-snails check:design`、`check:prove`、`check:types`。
- 版面由 `check_margin_layout.mjs` 量（33 個尺寸 × 3 個場景，用角色所有動作的外框；也量小字下限、大手和 STRUCK OUT、投射物聚攏點、大獎字牌、翻頁上的字），角色的銜接由 `check_cast.mjs` 量（每個動作在每 1/30 秒被每個動作打斷：一支筆、兩隻手、一個頭；外觀跟著血量；圖夠大）。兩支都有 `--prove` 反例。
- 主角的站位是三類規則（`marginLayout.ts` 的 `STAND`），在規則裡取最大，上限是視窗高的一半：
  - 不動的（待機、小動作、準備）：左右都不切，離盤框外緣 3 px 以上。
  - 常出現的（丟、彈、蓋章、劈……）：右邊可以進到盤框木邊的六成，永遠不碰圖騰；左邊一點都不切。
  - 少見的（害怕、大獎、中特色、打倒歡呼）：右邊同上，左邊最多切身高的 2%。
  - 直式右邊是怪物：不碰牠們只在呼吸時的外框；左邊最多切 2%。
- 現在的大小：1440×900 是 331 px、1920×1080 是 476 px（騎士；書記官大 1 px）；390×844 騎士 150 px、書記官 147 px。大小由四個動作決定：騎士的 `scared`（左）和 `ready`（右），書記官的 `win_big`（左）和 `idle_fidget`（右）。這四個再伸出去一點，主角在每個尺寸都會變小；`check_margin_layout.mjs` 會擋（規則和這三個尺寸的下限都寫死）。
- 換手的圖時，整條手臂要在同一格一起換：手、前臂、上臂任何一層晚一格，中間就少一截。`check_cast.mjs` 會擋；動作之間的混合由 `castSpine43.ts` 的 `FOREARM` 處理。
- 人畫在盤框之上、圖騰之下（`Game.svelte` 裡 `Lead` 在 `BoardFrame` 和 `Board` 中間）。
- 特色開場卡的三條規則一定有字：先試三欄（字 13 px 以上），不行就一列一條（12 px 以上），再不行換紙張排法（`src/game/cardRules.ts`、`fullPage.ts` 的 `sheetsOn`）。改文案或加語言後跑 `node design/qa_tools/card_text.mjs`：16 語 × 16 個尺寸 × 兩個特色。
- 頭目的四個換階記號站在血條上緣外，不蓋血；位置和大小在 `beastBox.ts`，扣血的數字也在那裡（永遠在臉的上面）。
- 怪物旁邊的小字有下限：橫式 13 px、直式 12 px，放不下就整個不出現（`beastBox.ts` 的 `placeOn`）。頭目下一階的獎金寫在頭冠上方自己的小紙條上（兩隻一起出現或一起不出現，844×390、800×450、740×360、667×375、480×320、400×225 沒有，1000×452 有），剩 30 血以下的小旗收在自己的血條寬度內。
- `node design/qa_tools/play.mjs --books base.strikeOut,headcount.seasonTypical`：播一局、和 book 逐事件比對，連 WIN 和餘額一起查。
- `design/qa_tools/flows.mjs`：每一局之間的操作（快點兩下、長按空白鍵、失去焦點、斷線、被拒絕的購買、面板開著時的快捷鍵、壞的重播網址；檔頭有清單）；伺服器不在 3071 時加 `--url`。全部跑一次超過 5 分鐘，用 `--only` 分批。
- 下注列按鈕的顏色語意：深皮＝平常、黃＝開著（turbo 一階、自動轉進行中）、朱紅＝turbo 二階和 BUY BONUS、銅綠＝滑鼠移上。規則頁 16 語寫的是「亮起」，改顏色邏輯時文字要一起看。
- 所有面板共用一張羊皮紙卡（`Modals.svelte` 的 `.ui-popup-standard-content-wrap`；INFO、PAYTABLE 再加 `.marg-book`／`.marg-book-scroll`）。用這張九宮格框的地方，底下一定要墊 `--marg-kit-panel-under`，不然一般解析度的螢幕會看到幾條細格線。
- 改字、字級、面板或下注列後：`buy_menu.mjs`（每顆 BUY 看不看得到、MAX WIN 整行、捲動提示對不對）、`bar_words.mjs`（選單每一行在自己的牌子裡、下注列標題和金額夠大；加 `--replay` 量重播列），都在 `design/qa_tools/`，16 語、視窗大小自己給。不開瀏覽器的部分在 `check_words_fit.mjs`；上面「下注、按鍵、斷線」那一節由 `check_safe_play.mjs` 擋。兩支都有 `--prove`。
- 改文案後：`check_social_words.mjs`（含在 `check:design`；反向測試在 `check:prove`；打包前另加 `--also new-games/marginalia/qa/forbidden_words.txt`，那份是不能寫進這個庫的字）、`design/qa_tools/copy_audit.mjs`（16 語 × 三個尺寸，`--sizes` 可以換：賠付表、規則、購買選單、確認卡、押注選單、重播卡有沒有出框、疊字、太小、大寫字上面的符號被切掉；規則頁按鍵小圖裡的字不算字級，名稱就寫在旁邊），再到 `new-games/marginalia/qa` 跑 `rules_vs_books.py --write`：英文規則句換過而沒有對應的事件證明就不會產表。
- 數學重跑後：`sync_math_config.py` → `lift_dev_books.py` → `check_replay_order.mjs`。
