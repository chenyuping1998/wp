# LakeThing — 交接

規格、事件合約和節奏研究的正本都在這個庫外面。這份只寫「接手的人會踩到的事」；還沒換掉的東西在 `design/INTERIM.md`。

玩家看到的是一座少一塊的長櫃；程式裡沿用舊的內部名，不改：`lake`＝盤面上方的牆，`jam`＝螺絲紙袋（圖騰 J），`backs`＝加高的櫃身，`log`＝單獨一節（凳子），`B`＝零件板，`hold`＝LEAVE IT UP，`big`＝TALLER THAN THE DOOR。

## 位置

| 什麼 | 在哪 |
|---|---|
| 前端 | `apps/LakeThing`，`pnpm --filter lake-thing dev`（3072） |
| 名稱 | 只在 `src/game/gameName.ts`。分頁標題、時鐘列、規則頁、檢查都讀它。內部名 `lake_thing` 不改 |
| 數學設定 | `src/game/config.ts` 由 `design/sync_math_config.py` 寫，不要手改 |
| 測試用的真實牌局 | `src/dev/devBooks.json`，由 `design/pick_dev_books.py` 從數學的正式檔挑；用情境名（`base.stirHit`；數學自己挑的叫 `base.fx-stir-filled`），不要用編號 |
| 圖 | `design/slots/slots.py` 是槽位表。換圖＝同路徑、同尺寸蓋掉，不改程式；`build_slots.py registry` 只在加減槽位時跑，`list` 列出全部，`memory` 把每個槽的顯示記憶體加總。場景裡會動的東西，尺寸和掛點在 `src/game/sceneArt.ts`，占位圖和量尺都讀它。牆上零件的尺寸由 `design/layout_table.mjs --art` 從 `src/game/cabinet.ts` 算出來，不要在槽位表另填 |
| 其他定稿圖 | `design/slots/install_art.py <交件資料夾> <組名…>` 把圖單的 PNG 依槽位表縮到位、存成 webp（小圖無損，其餘畫質 94–98），順手量縮圖誤差和邊緣染色，太大的標 LOOK。換過窗簾就跑 `design/slots/curtain_sides.py`（寫 `src/game/curtainSides.ts`，`check:design` 會對）；圖示改了跑 `design/slots/make_favicon.py` |
| 顏色 | `src/game/palette.ts` 是唯一的來源，值取自定稿。**芥末黃＝選中、番茄紅＝可以按、墨色＝不能誤認成按鈕的底**。文字對底色量過：紙色配番茄紅 4.6、墨色配芥末黃 8.9、墨色配橄欖綠 4.7 |
| 櫃子的定稿圖 | 牆上 20 格、大獎印的三座櫃子不是灰階，是 `design/slots/cabinet_art.py` 用 `art/s8` 的程式和定稿直接畫的（23 格）。零件板 B、H1、SCATTER 的圖騰現在用圖單交的定稿，它不再寫這三張。改了 `cabinet.ts` 或 `art/s8` 就重跑它，再跑 `build_slots.py placeholders check` |
| 骨架 | 兩具都是真的（男主人 `host`、鄰居 `neighbour`）。來源在庫外美術夾的 `cast/<誰>/`（`canvas.json`、`spine/`），`design/build_game_cast.py --no-review` 匯出到 `static/assets/castSpine43/<誰>/` 並重寫 `src/game/castRigs.ts`。動作改了就從來源重出再匯出，匯出的檔不要手改 |
| 人物槽 | `cast/host`、`cast/neighbour` 兩張是骨架的靜止圖，600×1200，腳底中線在下緣中點（750×1500 單位）；`castRigs.ts` 裡沒有那個人時 `Figure.svelte` 才會畫它，兩具都在就看不到，但照樣會載 |
| 聲音 | `design/sync_audio.py` 複製交件並重寫 `src/game/soundCues.ts` |
| 文案 | `src/game/lakeCopy.json` 由 `design/sync_copy.py` 從 `research/copy/locales/` 寫，16 語都在；共用的按鍵說明在 `rulesCommon.ts`，短字在 `i18nText.ts` |

## 一局怎麼跑

- 事件型別在 `src/game/typesBookEvent.ts`。`handlers/board.ts` 管盤面和金額，`handlers/lake.ts` 管再找一次（`lakeStir`）、紙袋爆開（`jamBurst`）、結算（`lakePay`）、櫃子加高（`backsGrow`），`handlers/features.ts` 管兩個免費遊戲；`bookEventHandlerMap.ts` 只合併。
- 每個事件先由 `roundView.ts` 把「桌面」往前推一格（`stateGame.before`／`stateGame.view`），演出再把畫面帶到那裡。演出不可以回頭在事件清單裡找東西：重播和續局會演錯盤（`check_replay_order.mjs` 擋）。
- 哪幾輪連成一段只有一支函式 `segments.ts`：牆上的櫃子、結算、檢查都用它，不要另寫。
- 停頓的長短只能看「落下之前的盤面」：再找一次之後有沒有零件，等的時間、畫面、聲音都一樣（`check_show_timing.mjs` 擋）。
- 再找一次補進來的格子一格一格落，最後一格等 `GAP.last` 才落；落地那格就揭曉。每一格何時落、落多久由 `timing/lake.ts` 的 `refillBeats()` 算，只吃「缺幾格、速度、連續第幾手」。6 倍模式自動轉時從第 2 手起單拍打八折（`OFTEN`），第一手不打。
- 時間都從 `restClock.ts` 的 `oneClock()` 算，不要用一串 `wait` 接：每次等待多出來的零頭會累積。盤面最後一次落地後的安靜（`ROUND.rest`）由 `rested()` 補足，演出花掉的算在裡面；得分停留（`ROUND.winHold`、`stoolHold`）用 `holdFor()` 記下到何時，和結束回合的請求同時跑，不要改回先等完再送；同一手又中免費遊戲時，`freeSpinTrigger` 開頭的 `held()` 會先等它停完；事件之間的 `settled()` 在 `utils.ts` 統一等，只有 `lakeStir` 不等。
- 沒有一般得分、牆上又有缺口時，「再找一次」的虛線框在最後一輪落地那格就亮，`lakeStir` 進來時不再另外開場。
- 第 6 輪多停一下：前五輪落定後都開著、第 6 輪在這次落下之前沒開。條件只在 `timing/board.ts` 的 `lastReelWaits()`，它只拿得到前五個數字和第 6 輪落下前的狀態；長度是 `LAST_REEL.hold`，和 SCATTER 的等待撞在一起時取長的那個。只有開轉會等，連消補圖不等；TALLER THAN THE DOOR 六輪一開始就開著，不會等；LEAVE IT UP 裡第 6 輪開過也不等。`endtoend` 模式一律不等（`SURE_MODES`）：那個模式第 6 輪一定會來，停了是假懸念。加新模式時，第 6 輪保證會來的也要放進 `SURE_MODES`。加速時整盤一起落、只有一聲，被多等的那一輪另有自己的停輪聲。
- 封頂：櫃頂標籤照寫沒封頂的乘積，WIN 只收剩下的額度。被砍到時 `view.over` 是真，多一張小紙寫 `introMaxWin` 那句 MAX WIN（放哪裡見下面「MAX WIN 提示」）；看的是「剩下的額度夠不夠付」，不是乘積有沒有過 25,000。畫面和牌本對不上時 `lakedebug=1` 會報。
- 紙袋加值用 `raise()`，不會重播落地；`change()` 會。
- 頁面上所有東西的位置只從 `src/game/pageLayout.ts` 拿；秒數只寫在 `src/game/timing/`，三欄是一般／加速／超級加速。

## 盤面上方那一排

- 節數固定的東西（六個框、六節、五顆卡榫、標籤）開場就掛好，用 `visible` 開關，演出中不掛新元件。會連續滾動的數字用 `InkText` 的 `rolls`：字形由 `game/inkFigures.ts` 先畫好，只有數字、逗號、小數點、×、貨幣符號那一組。丟掉一組字形只能用那裡的 `throwAway`，不要直接叫 `BitmapFont.uninstall`：Pixi 會把同一張畫布留給下一組字，卻沒有還原縮放，手機轉一次方向之後 WIN 的金額會整個不見（12-26 修；`qa_tools/turned.mjs` 量）。
- 狀態在 `game/lakeShow.svelte.ts`，畫在 `components/LakeRow.svelte`（六個虛線框、卡榫、數字、標籤、「＋」、短句）、`LakeSection.svelte`（一節櫃身和腳，或一張凳子）、`LakeDoor.svelte`（門、圓鈕、鉸鏈、空孔）。
- 虛線框永遠六個、永遠最先畫，每一種模式都一樣：不能只點出會來的那幾輪，也不能在櫃子站上去時拿掉（`check_page_layout.mjs` 會讀原始碼擋）。
- **櫃子的每一個數字都在 `game/cabinet.ts`**，別處不准再寫：高度（從盤框上緣往上量）、門、壞法、鉸鏈、孔、圓鈕、卡榫、腳、書、標籤、凳子。單位是「一輪寬」，角度是度、逆時針為正，門一律用「鉸鏈在左」的方向寫，右邊三輪鏡像。數字來自 `art/s8/cabinet.py`，`design/slots/cabinet_table.py` 逐一對帳（在 `check:design` 和 `build` 裡）。`pageLayout.ts` 的 `buildOf()` 給出每一塊離盤框多高。改一個數字就跑 `layout_table.mjs`、`cabinet_table.py`、`cabinet_art.py`、`check_page_layout.mjs`、`check:cabinet`。
- **裝錯是程式掛出來的，不是圖**：六節共用一扇門、一顆圓鈕、一種鉸鏈、一支腳，差別只在怎麼掛（`cabinet.ts` 的 `WRONG`、`HUNG`）。第 2 輪 `corner` 只剩下鉸鏈、斜掉一角；第 3 輪 `cross` 橫的門被直著裝，太長也太窄；第 5 輪 `fell` 整扇掉下來。第 1、4、6 輪是好門。前三輪鉸鏈在左、後三輪在右。加高時腳變短，門心換成 `low` 那一組。
- **門先裝正，那座櫃子站定才「咔」一聲掉歪**：什麼時候掉由 `timing/lake.ts` 的 `dropsAt` 算（一般是那一節站好；補缺口時等三節齊高），掉多久在 `DROP`，回彈在 `HUNG.*.jolts`。沒有任何處理程序等它，總長不變。原本就站著、只是變長的櫃子不會再裝一次。聲音借用 `tumble_land_1`。`check_show_timing.mjs` 第 10 項擋。
- 數字永遠是正的、永遠在同一條線上，不跟門轉；壞門上的兩位數壓窄不變矮（`numberNarrow`）。
- `check:cabinet`（要開著 `pnpm dev`）把遊戲畫的 14 面牆逐部件和 `art/s8` 比，中心差超過 1 px 就不過：六輪全開比的是 `s8/pick/two.png`，其餘比 `cabinet.py` 現畫的。它量的是 59 px 一格的畫面；電腦螢幕一倍時遊戲的邊會比定稿軟一點，是縮圖造成的。
- 結算：凳子全部一起先付（`PAY.each`），再由左到右付每一座。卡榫從櫃子站好就在、× 看得到、浮著；結算輪到它才扣緊。LEAVE IT UP 裡變暗的節不佔一步，合起來一聲輕扣（`PAY.ripple`）。六節第一次全開多一拍 `SIX.show`。
- 櫃頂標籤從櫃子立起來那一刻就寫著正確的乘積，數字變它就變，不倒回 1 重乘；結算時一步一步往上跳的是 WIN（`handlers/lake.ts` 的 `winAt`，不會超過封頂剩下的額度）。
- 牆上的短句一次只有一句（`writeLine`）：LOOK AGAIN 在再找一次開始時出、開獎前收，16 語都是英文（和規則頁、買特色的名字同一個詞）；ALL ONE CABINET 在立起來合成一座之後；TECHNICALLY A STOOL 在這一轉第一張凳子付錢時。新的一轉開始就清掉。位置由 `lineOver`、`lineBeside` 決定，擠到「＋」時「＋」先收，旁邊有凳子時移到標籤上方；`lineBeside` 回傳空值＝真的放不下，不畫。紙至少有 `LINE.low` 個字高，矮視窗放不下就由 `lineSize` 把字縮小。字寬照字的種類估（`wordWidth.ts`：拉丁大小寫、西里爾、阿拉伯、天城文、中日韓各一種），只可以估寬、不可以估窄；`qa_tools/wall_lines.mjs` 拿瀏覽器量的來比。手機上下限 11.5 px；放不下的語言列在 `check_page_layout.mjs` 的 `TOO_LONG`，每次跑都會印，多列少列都不過。現在是空的：總數四位數以內不准有任何一條，五位數放不下才可以列（那一次整句不出，不縮字）。
- **MAX WIN 提示**由 `maximumAt` 決定：總數旁邊放得下就分兩行貼在那裡；放不下就寫成一行，放在 WIN 欄正上方（矮的畫面會蓋到盤框下緣的邊，不蓋到圖騰）。字級任何視窗都 ≥ `NOTE.least`（11.5 px），彈出小視窗也一樣，因為那裡牆上的字更小，所以一律放 WIN 上方。WIN 欄在哪由下注列自己報（`mummyBarGeometry.ts` 的 `winSpot` → `barSpots.win`），不要另外算。只在總數旁邊時才會擠掉「＋」和 ALL ONE CABINET；在 WIN 上方時兩個都照常。
- 櫃腳站在盤框上緣，整支看得到；最左邊沒有腳，墊的是疊起來的說明書。往上衝過頭時腳由程式拉長，圖不用多畫。門上數字和櫃頂總數的筆畫高：320 寬 ≥ 17 px，其他手機與桌機 ≥ 20 px；橫放的手機一格不到 55 px，門只有那麼高，所以是 19 px（`NUMBER.most`）。凳子標籤另有規矩（下面）。20、21 太寬時只壓窄，不變矮。
- TALLER THAN THE DOOR 六節同高，看最大的數字：.90 到 1.18 格。每節門下面疊「自己的數字減 1」片，最多畫 5 片，六節對齊、從底板往上疊。最後一局付款前壓到 1.02 格，付款的標籤才放得下。
- **凳子標籤貼在凳面上**，跟著凳面歪（`tagOf`、`TAG`）：數字 .24 格高、最少 14 px，寬不超過虛線框（.80）；手機上太寬時 `tagNarrow` 只壓橫向，不縮字高。凳子變成櫃子的一節時標籤先收。
- **先收 0.x×，才有 ×。** 什麼時候標籤收完、什麼時候那一節站直有數字、卡榫什麼時候出來，只有 `timing/lake.ts` 的 `tagLeft`、`standsAt`、`crossAt` 算得出來，畫面和 `check_show_timing.mjs` 用同一支（檢查逐格掃三種速度）。`lakedebug=1` 時同一格兩個都看得到會寫進 `__LAKE_CHECK__().problems`。
- 虛線框是外伸的頂線加兩側（`OUTLINE`），底下不封口。
- 卡榫鬆開（付款時一節一節錯開）的那一刻，兩節中間後面墊一塊深色木板（`LakeRow.svelte` 的 `TONGUE`、`cabinet.ts` 的 `PAINT.gap`），不會露出牆。凳子的標籤飛去 WIN 的時候，原本那張先不在（`away`），飛完才彈回來，同一個數字不會疊兩張。

## 圖騰的逐格

- 八格：第 1 格就是圖騰本來的圖，第 2–7 格是 `acts/<名字>_f2`–`_f7`（`lkAct_*`，384×384；定稿圖佔正中間 80%，所以畫出來是圖騰平常大小的 1.25 倍），第 8 格又是本來的圖；J 的第 8 格是爆開的空袋 `lkJam_burst`。有逐格的是 H1–H5、B、J、S，圖都是定稿。
- **一個圖騰是一疊剪好的零件，不是一整張去彎**（`game/flowWarp.ts`）。每件有自己的一組三角形，記在它有把握的幾個位置上（1–8，可以是 2.5 這種）；中間的樣子由「這件的中心、轉角、外形」各自平滑地走過去。每件從哪個位置起改用哪一張圖也寫在件上，換圖是一刀切，不淡入淡出。不動的東西（B 的鉸鏈、S 的星盤和緞帶、J 的標籤）是只有一個位置的件，永遠疊在會動的上面。
- 零件在 `design/acts/cut_acts.py` 裡剪（`cutlib.py` 是工具）：`cut_acts.py [名字]` 寫 `rigs.json`，`node design/flat_acts.mjs` 打包成 `game/flowWarpSymbols.ts`，不要手改。`look.py <名字> <圖> --at 4,4.25,4.5 --size 400 [--wire]` 不開遊戲就看得到任何一個中間位置。`flat_acts.mjs --check`（在 `check:design` 裡）量：開頭和結尾就是靜止圖、沒有翻面和拉長的三角形、不動的件不動、沒有跑出畫布。
- 剪的時候學到的：能用一張圖走完全程就不要換圖（B 的門板、S 的封面、螺絲都是）；圖上後來才出現的東西（捲角、眼皮、書頁、從袋裡戳出來的尖）另做一件，從邊上的零厚度長出來；被別件蓋住的地方用同一張圖別處的乾淨平塗補滿；兩件相接的邊要共用頂點，或上面那件多蓋 1 px。
- 哪一刻放第幾格在 `game/actTimeline.ts`，一個圖騰一張自己的時間表。待機那一段的總格數要等於 `symbolIdleMotion.ts` 的 `drawn(N)`（`check_symbol_idle.mjs` 擋）。中獎放 1–5 再停在第 5 格輕輕晃到格子離開；加速和超級加速的中獎燈都是 .42 秒，用同一張 `turbo`。`superTurbo`（只放 8-7-6-5）是燈短於 .3 秒才會用到，現在沒有一種速度那麼短。
- **B 的數字永遠最後畫**：待機、落地、中獎、補成櫃子都一樣。凳子補成櫃子那一刻 `handlers/lake.ts` 呼叫 `callParts(reel)`（`partCall.svelte.ts`），那一輪的零件板各演一次；不等它，不加時間。數字的位置（`constants.ts` 的 `VALUE_FIELD`）是照每一格都還乾淨的那一塊量的，換圖要重量。
- **J 的逐格只在爆開那一段**（`JamSpray.svelte`）：鼓起來時走第 1–7 格（`actTimeline.ts` 的 `bagTrack`，長短照 `JAM.swell`），下一格就是爆開的空袋。這段時間格子裡那一袋不畫（`SymbolSprite.svelte` 的 `elsewhere`），不然底下會露出一個沒鼓的。圖還沒載到時退回把圖騰放大。爆過的袋子就空著留到這盤離開（`EMPTY_BAG`，封口和滿的那一袋一樣寬、一樣高；不寫 +N、不做待機的踢動）；沒有打到零件的袋子沒有爆，照樣是滿的。這件事記在 `roundView.ts` 那一格的 `spent`，所以續局和重播也一樣。
- 爆開時那一圈白點（`lkJam_area`）往外散、在螺絲落下之前就沒了；落在零件板上的螺絲只落在門的四個角。兩件都是為了讓變大的那個數字一直看得到。
- S 的逐格在觸發免費遊戲的中獎動作裡，和其他圖騰走同一條路。
- 中獎的格子收掉時不是一格消失：`game/winLeaving.svelte.ts` 記下是哪幾格，`WinLeaving.svelte` 讓框、圖、贏分紙條縮小轉走（`timing/board.ts` 的 `CLEAR.leaves`，不加時間）。贏分紙條貼在自己那一格的下緣（`game/groupSlips.ts` 的 `LOW`），不蓋住圖騰。
- 期待光欄是一張畫好的燈光（`TeaseLight.svelte`、`fx/tease`），從上面照下來、會呼吸；`BoardFrame.svelte` 只剩框。
- `flowWarpSymbols.ts` 的打包字母不含母音（`flowWarp.ts` 的 `packBytes`）：以前壓出來的字串裡偶爾湊得出限用字，社交用語的檢查會被它擋。
- **圖騰伸出自己那一格的時候不能被切。** 每格的底板全部先畫（`GroundLayer.svelte`，還在盤面的遮罩裡），圖都在它們上面，隔壁的底板就蓋不到跳起來的木榫。落在最外圈的格子，從碰地到站定這段時間把圖放到 `LiftLayer.svelte`（待機的逐格也用這一層），可以壓到盤面的框上；還在掉的格子照舊由遮罩切。改落地動作或畫的順序以後，看 `h5-land`、`h5-land-top`、`s-land` 三張印樣。
- 加速時落地常常還沒結束就中獎、紙袋就爆。接手的那一個從落地當下的姿勢接過去，.13 秒內帶平（`game/landingNow.ts`），不加時間；不接的話圖會一格跳回正。同一刻落地的那張圖不再畫，不然紙袋會有兩份螺絲（看 `h4-super`、`j-super` 的頭幾格）。
- 看動作：`node design/qa_tools/acts_film.mjs` 把遊戲實際畫出來的每一格（一秒 60 格）排成印樣，附變化最大的三處放大三倍，放在 `design/qa/acts/`。時鐘是一步一步走的（`stepped.mjs`），畫面是遊戲自己的渲染器畫的。
- 每個圖騰的待機、落地、中獎動作值照 `art/ORDERS.md` §2.2 的九行表；`check_symbol_motion.mjs` 會和姊妹款（`wp-snails/apps/HereBeSnails`）的每一段、和本款彼此比，太像就擋。
- 改了 `cut_acts.py` 或 `cutlib.py`，最後要不帶名字整個重剪一次再打包，不然 `--check` 會擋。剪的時候印的「marks past its outline」要看：件裡面的點跑到輪廓外，會把後面那件的一小塊一起帶走（圓面邊緣的幾點是正常的）。
- 剪一片時，圖要從「它後面沒有東西」的那一格拿：疊在別的零件上剪的，邊緣會帶一圈底下的顏色，一離開就變成淺邊（B 的門把因此從離開靜止位置起都用第 5 格那顆）。輪廓的長邊中間也要有點，不然網子會漏一小塊三角形（H4 的螺紋）。

## 背景裡會動的東西

- 房間的圖是空的，所有會動的東西都是另外的圖，疊在上面：位置和動法在 `game/sceneLayout.ts`（`actorsOf` 給位置、`poseOf` 給某一秒的姿勢，都是純函式），畫在 `components/SceneLife.svelte`。直式高手機的房間被矮牆擋住，地上那幾樣由 `Game.svelte` 再畫一層 `front`。
- 三個房間的牆上都有窗外那棵樹的影子（`components/TreeShade.svelte`，算法在 `game/treeShade.ts`，顏色和濃淡在 `palette.ts` 的 `TREE_SHADE`）：白天和清晨是影子，半夜是透過葉子的月光。它貼在牆的圖上、所有東西的下面；TALLER THAN THE DOOR 跟著牆往下捲，被天花板蓋掉。沒有它，待機時背景只有 6.5% 的空白牆面在動，出包後的檢查要 13% 以上；現在主遊戲約 27%、LEAVE IT UP 約 29%、TALLER THAN THE DOOR 約 20%（1440×900）。
- 窗簾是三張圖交替：一張網照 `curtainSides.ts` 的輪廓把三張套成同一個形狀再換，換圖時輪廓差 3 px 以內；網比畫好的邊外推 3 px，推太多會露出透明邊，推太少會切到布。
- 吊燈會被扯下來，但線長有上限（`SceneLife.svelte` 的 `NEAR`）：平常不蓋到局數牌和人物，天花板壓到頁面最上面四分之一時才跟著牆走。
- 主遊戲：吊燈、窗簾、盆栽的葉子、會慢慢倒又彈回來的立燈；掛歪的畫每一轉被扶正、兩秒後又歪；多出來的一支木榫不時滾過去。LEAVE IT UP：吊燈、窗外的雲、地上的月光，對面每多站一節就多亮一扇窗。TALLER THAN THE DOOR：掉下來的灰泥、地上的光、破頂之後的太陽和雲。盤框被敲或櫃子站起來時吊燈會多晃（`sceneSignals.ts`）。
- 橫式照 `art/ORDERS.md` §3 的位置，兩側窄了就靠攏，放不下的不出：4:3 沒有立燈，吊燈在 x 16.5% 以右（16% 以左會被切到）。直立平板的盆栽、立燈、夜裡的窗在下注列兩旁（牆上會被櫃子擋住）；矮的直式手機沒有地板可用，窗、光、吊燈都在人物旁邊那塊牆上；LEAVE IT UP 時局數牌上面太矮，窗移到牌子右邊、一路到矮牆，吊燈換到左邊，雲最少 11 px 厚（`THICK`）。夜裡窗洞最後面鋪一塊天空 `palette.ts` 的 `NIGHT_SKY`；白天的窗玻璃畫在窗的圖裡。`FARTHER` 只壓暗房間裡的東西，不壓光、天空和窗外。
- 夜房左邊有一扇紅門，畫在 `scenes/hold_wide` 裡（`sceneArt.ts` 的 `NIGHT_DOOR`，直式那張沒有門）。鄰居在 LEAVE IT UP 橫式會往右讓開（`pageLayout.ts` 的 `standIn`），做任何動作都離門至少 4 px；`check_cast_room.mjs` 擋，站在進場卡、總額卡旁邊時也量。換夜房的圖之後跑 `design/slots/win_sheet.py`，門變寬、直式多出門都會擋。
- 清晨的窗光躺在地上（`sceneLayout.ts`、`sceneArt.ts` 的 `DAWN_DOOR`）；矮視窗地板太窄時照在門旁邊的牆上，矮的直式手機照在盤面上方的牆上，天花板壓到那裡就收掉（`SceneLife.svelte` 的 `onWall`）。吊燈的線、時鐘、掛畫彼此不碰，連晃動一起算。
- 橫式的背景鋪滿畫面，比 16:9 扁的視窗（橫放的手機、超寬螢幕）上下會被切掉，地板就掉到人物腳底以下。所以整個房間往上移到腳踩得到地板為止（`sceneLayout.ts` 的 `roomUp`，最多移到圖的下緣貼齊畫面）；背景、會動的東西、破頂的天花板（`wallDown`）、標題後面的天空都吃同一個數。16:9 和更方的視窗是 0。
- 樹影蓋滿整面牆，`scene_moves.mjs` 量每一樣東西時會先把它收掉（`__LAKE_FEATURE__.shade(false)`），不然每個人都沾到它的光；要連它一起拍加 `--shade`。
- 改版面、改位置之後跑 `check_scene_layout.mjs`（在 `check:design` 裡）：每種視窗、每個場景，看得到又一直在動的至少三樣，`--report` 印是哪幾樣；也擋夜裡窗洞後面沒有天空。這是照版面算的；真的畫出來有沒有在動，用下面的 `scene_moves.mjs`。
- 新圖要照場景加進 `warmUp.ts`：`lkScene_day_` 在主遊戲，`night_`、`dawn_` 在免費遊戲。

## 直式（矮牆）

- `pageLayout().behind` 有值就是矮牆版面（`column`）；橫式和短平板（`strip`）是 `null`，照舊由 `Lead.svelte` 畫人。
- 順序：背後的牆 → 人物 → 矮牆（一整張不透明的圖，最上面是樺木壓條）→ 盤框、櫃子。全部在 `LowWall.svelte`，它在 `Game.svelte` 裡自己一個 `Container`，不要搬。背後的牆在直式照場景壓暗（`palette.ts` 的 `FARTHER`：白天一點點、半夜多一點、清晨的 TALLER THAN THE DOOR 完全不壓），天空和地板不壓。
- 矮牆圖三張：`scenes/low_mg`、`low_hold`、`low_big`，1080×1840，寬度貼齊畫面寬，圖的最上緣就是壓條的上緣；踢腳線在盤框正下方。
- 人物站的地方、大小在 `LOW`、`BEHIND`、`FREE`：390×844 和 320×568 是核可圖的數字（檢查裡的 `APPROVED` 逐一比對），其他尺寸同一套算式。鄰居的比例不一樣：壓條＝她抱的木板的下緣。
- 鄰居在轉場蓋著時就在畫面外，進場卡收掉後走進來，把木板往壓條上一頓（`timing/features.ts` 的 `COMES_IN`、`comesIn`）；和第一轉的等待同時跑，不加時間。轉螢幕、續局時直接站好。木板碰到壓條的那一格 `LowWall.svelte` 送一次 `nod`，只有直式、一次進場只有一次。第一轉的 `ready` 緊接著就到，`castActs.ts` 讓點頭做完才起手，最多 `NOD_FIRST`（.35 秒）；轉輪不等她。這個 `nod` 是遊戲送的，骨架的 `feature_start` 只用在進場卡上。
- **人物能動的空間很小**：男主人頭頂上只有 4 px。所以骨架的「整隻位移」全部放在一根叫 `hop` 的骨頭上，版面給它四個方向的係數（`pageLayout().travel`，橫式和平板都是 1），`castSpine43.ts` 每一格套完動畫後乘上去；轉動、換圖、換表情不乘。`Lead.svelte`、`LowWall.svelte` 傳版面的係數，大獎頁和總額頁不傳（＝1）。
- 係數由 `travelIn` 算：剩下的空間扣掉原地動作要用的（`BEHIND.*.acts`），除以 `hop` 最大的位移（`BEHIND.*.hop`），往下取到四分之一。每個尺寸的數字在 `new-games/lake-thing/research/layout/layout.md` 第 6 節。骨架的動作改大了，就改這兩組數字，不要在別的地方補。
- `design/check_cast_room.mjs` 把每一段動作、每個指令打斷另一個都走一遍，看有沒有碰到時鐘、標題、局數牌、櫃頂標籤、頁邊；`--table` 印每個視窗的空間。骨架還沒有的角色用替身量（`design/cast_standin.mjs`，只有檢查會載入，不會進遊戲）。替身只證明空間夠，`hop` 變 0 之後看不看得懂要用真的骨架看。
- 替身現在只剩 `--prove` 的反例在用。量兩具真的骨架時空間很緊：412×915 男主人「退一步再倒抽一口氣」時頭髮離時鐘不到 .1 px，390×745 離頁邊 .6 px，沒有碰到。動作再大一點就會擋。大獎那一段只量到大獎頁蓋滿為止（`Win.svelte` 的 .2 秒），剛好蓋滿的那一格已經看不到人。
- 骨架交件（`design/build_game_cast.py`）要有 `hop` 這根骨頭；`root`、`body`、`torso` 不可以有位移的關鍵格；`canvas.json` 要寫 `height`＝男主人站直的高度（1500 單位），兩個人用同一個數，鄰居才不會被拉到和男主人一樣高。

- 凳子畫在櫃身後面，櫃身升起來時會把它蓋掉，不需要淡出。補缺口時中間那一節比兩邊早站起來，所以它左邊接縫下的腳先由它自己帶（`LakeSection.svelte` 的 `first`），鄰居上來後才還給鄰居。

## 轉場和大獎

- 轉場是一張從左邊打開的說明書（`SceneCover.svelte`），八摺、兩摺一拍共四拍（`FOLDS`、`FOLD_BEATS`），加起來剛好是 `FEATURE.cover`；關也往同一個方向。兩摺是一頁，綠色欄裡各印一步（`fold/steps`，四步橫排在一張，由 `cabinet_art.py` 的 `steps` 畫）；一張圖切兩半，跟著各自的摺一起壓扁。直式一頁放得下幾步就印幾步。
- 大獎頁整張不透明：從上面滑下來、往上滑走（`Win.svelte` 的 `away`，各 .2 秒），下緣是畫好的紙邊（`win/edge`），不是淡入淡出。
- 往外攤的紙一張接一張，尾巴壓在前一張底下；最前面那條邊用 `win/edge`（紙邊和它的影子，`artMetrics.ts` 的 `SHEET_ART.edge`），半開時照 `palette.ts` 的 `foldLight` 變暗。`WinPieces.svelte` 的散件不會被紙切一半：後面的停在紙蓋不到的地方或被整件蓋掉，前面的走左邊空的那一條；直式從紙的下面丟進來。
- 破頂是一個事件，不是慢慢捲過去（`timing/lake.ts` 的 `BIGGER.roof` 和 `ROOF`、`RoofBreak.svelte`、`handlers/lake.ts` 的 `throughTheRoof`）：天花板砸下來一頓、裂、炸開、掉灰泥，再看到天空。用 `BIGGER` 自己的時間，三種速度都在，超級加速 .8 秒。
- 大獎的金額、標題、摺紙是同一個時鐘：標題在那一摺攤平時落下（`BIG_WIN.fold` × `FLAT`）。第一下點把剩下的摺全部在 `FOLD_ALL` 內一起攤完、金額同時到底；第二下關。TALLER THAN THE DOOR 結尾已經在牆上數過，`banner.counted` 讓大獎頁一開就是最後金額，總額卡也只從那個數補到全場總額（`featureTotalCount.from`）。
- TALLER THAN THE DOOR 的背景（`Background.svelte`、`game/tallWall.ts`）是三張接起來往下捲，看的是六個數字真的乘積：4、12、25 天花板各近一截，50 裂，100 破頂，之後每翻一倍再捲一截；地板那條不動；不佔拍。天空那張上下緣要能自己接自己。
- 第一次畫才上顯示卡的圖會卡一格，所以先偷偷畫一次（`WarmUp.svelte`、`game/warmUp.ts`）：主遊戲和大獎的在開場卡底下畫，免費遊戲的從 SCATTER 中獎那刻開始畫。加新圖時照場景加進 `warmUp.ts`，不要全部都加（手機記憶體）。
- 角色的指令在 `castActs.ts` 的 `CastCue`，對到哪些動作段在 `CLIPS`；`design/build_game_cast.py` 的 `CLIPS` 要同步。手已經舉著時：下一段自己也舉手的，從手是同一張圖的那一格開始播（最多跳過 `SKIP` 秒）；下一段手是垂著的，另外疊一段只有遠手的 `arm_drop`（第二軌），從現在那張圖一路放下來。手不會一格就掉下去，也不會先掉再舉。每個人收到的指令和當時在播的段記在 `__LAKE_CAST__().rows`（`lakedebug=1`）。
- 會等前一段的指令只有這幾個，其他都是馬上換：
  - `BEFORE_NOD`：點頭要等「六節全開退一步」踏回來（.6 秒）、等「沒來」的表情被看見（.5 秒）。凳子常在同一刻付錢，以前那個表情一格就被點頭蓋掉。
  - `NOD_FIRST`：見上面「直式」。
  - 大獎跳起來的途中數完了（`cheerEnd`）：等這一跳播完才收。
  - `RAISED_AT`：大獎一開始就被跳過，手還沒舉、眼罩還沒滑下，直接回待機，不播收尾那段。
  - `KEEPS_UP`：六節全開那一局，「補上」的倒抽一口氣才 17 格就接「退一步」。他舉著扳手退，舉滿那段本來有的時間才放下來（中途圖一張不少）；以前是一舉到頂就抽回去。手還在往上時也等它到頂才退。
- 男主人舉手的圖：垂下 → `arm_far_mid1`～`8` → 半舉 → `arm_far_high1`～`4` → 舉高，一張站一格（1/60 秒；兩段加速會跳過其中幾張，手還是連著走）。它們排在拳心和扳手尖走的路上、每張隔一樣遠（1440×900 扳手尖一格最多 32 px、拳心 19 px），所以少一張或多一張都要整段重排，不是插一張進去；來源夾的檢查有一道「步幅」會擋。扳手是往鏡頭這邊翻上來的，不往盤面掃，直式才放得下；右邊離界線不到 1 px，`check_cast_room.mjs` 的「往右」最先不過。
- 一張只站一格的換圖，時間點放在兩格正中間，中途接進來也一樣（`castActs.ts` 的 `MIDWAY`）：剛好踩在格線上，會變成停一格、下一格跳兩張。
- 他的近手從口袋到端出說明書有五張中途圖（`arm_near_out1`～`5`），說明書就畫在那幾張手裡；腋下那本（`manual`）、腋下的影子在第一張那一格收起，收手時反過來，所以任何一格都剛好一本。口袋那片布多蓋一格。
- 等的時候人是活的：男主人的 `lean_hold` 2.4 秒一圈，會湊過去、縮回來、眨眼、眼鏡滑下來。第 0 秒是最往右、最高的一格，別的格都比它低、比它裡面。等到一半又落一顆 SCATTER，`handlers/board.ts` 送 `spot`，他跳一下再繼續等（`lean_see`）；只有正在等的時候才理會，鄰居沒有這一段（她等的時候本來就在動）。`spot` 在那顆落定、大家都看得到之後才送，不透露還沒開的輪。
- 已經在等，又來一個 `lean` 不重播。`win_big` 還沒跳起來就換字頭，不重來（`HOP_AT` 之前的 `cheer` 不理）。
- 人物一出現就是實的，不可以用整隻的透明度淡入：身體是很多片疊起來的，一半透明時每一片都會透出底下那片（`RigView.svelte`）。真的要淡，先畫成一張再淡。
- 夜裡沒事時鄰居打瞌睡（`doze`），那一段自己循環，不從中間重來；`idle_fidget` 只在醒著的待機裡出現。
- 接段的混合在 `castSpine43.ts` 的 `settle()`：換段的那一格就算第一格，不從 0 起算，不然每次接段都會停一格。播放器自己不混（`alone()` 把它的混合鏈剪掉）：同一格來兩個指令時（大獎頁收起的 `settle` 接 `ready`），鏈上第一段會用整份力量多留一格，下一格人就跳一截。
- 進場卡和總額卡的鄰居從頁面外走進來，.3 秒起步、.8 秒到位，兩腳一步一步踩（`castStride.ts` 的 `walkIn`）：著地的腳釘在地上不滑，走幾步看路多長（橫式 4 步、390 寬直式 6 步），最後一步後腳跟上來併攏。板子把她遮到腳踝，所以腿就是一隻鞋加上面那截褲管：播放器把褲子那張圖從褲襠切成左右兩半，各自跟著一隻腳（`castSpine43.ts` 的 `stride`、`LEGS`），走完就回到原來那一張。改褲子或板子的圖，`LEGS` 的褲襠位置要重量。橫式這兩張卡後面就是盤面，所以她站得比大獎頁靠外（`fullPage.ts` 的 `besideBoard`），夾在頁邊（或夜房那扇紅門）和盤框中間；總額卡後面掉的零件從同一個位置讓開（`WinPieces.svelte` 的 `past`）。接近方形的視窗（寬高比 1.5 以下，如 1024×768、1180×820、900×900、480×320）那一條放不下，她就等比縮到動作最大時也不壓盤面、不出畫面（`besideBoard` 的 `SWINGS`＝動作往左右最多伸多遠），腳照樣踩在原本的地板線；放得下的視窗大小不變。`check_cast_room.mjs` 用每一段動作量，沒有例外的視窗。直式回到主畫面那次在矮牆後，腿看不到，不走。
- 進場卡收掉時，卡上那個她用 `GOES_BACK`（.28 秒，不加在流程上）從卡旁的位置、大小一路走到盤面旁的位置（`fullPage.ts` 的 `goesBack`、`stateGame.leadOnCard`、`Lead.svelte`），不會一格變大小。`qa_tools/one_of_her.mjs` 逐格量兩個方向的交接。
- 大獎頁捲走時，頁上那個人搭著頁面升到他在牆邊站的那條地板線就下來，站到盤面旁的位置（`Win.svelte` 的 `lead`）；盤面旁那個等頁面全走完才出現（`stateGame.leadOnPage`），所以任何一格只有一個他。這 .2 秒裡他聽的是盤面旁那個人的指令，交接那一格兩邊姿勢相同。直式他站在矮牆後面，沒有地方可以下來：頁上那個跟著頁面走，牆後那個等頁面走完，再從壓條後面站起來（`LowWall.svelte` 的 `RISES`，.18 秒，不加在流程上）。
- 整頁上兩個人的腳底在畫面高 .992 的地方（`fullPage.ts` 的 `SOLES`），整隻腳都在頁面上：頁面捲走時不會被切，也不會踩到底下主畫面的人。散落的零件（`WinPieces.svelte`）一律從人的兩旁過，不從背後過。
- 總額卡（`FeatureTotal.svelte`）：贏得不夠本時先 `lean` 看著它數，數完 `join`（夠本）或 `settle`；一毛沒贏是 `dud`；大獎級是 `cheer`，數完 `cheerEnd`。`join` 要從 `lean` 的姿勢接，直接從待機接會跳。
- `design/check_cast_cues.mjs`（在 `check:design` 裡）用遊戲自己的播放器演「同一格兩個指令」和「六節全開」：人不可以跳一截，扳手舉起來要看得到。
- 兩具骨架接段的來龍去脈、每段的量測在庫外骨架夾的筆記裡。改了 `castActs.ts` 或 `castSpine43.ts` 要重量一次（那邊的工具直接讀這裡的檔）。
- 大獎是攤開的說明書（`WinSheet.svelte`）：第一級圖放反、第二級少一節、第三級完整、第四級以上往外再攤開。說明書底下的桌面，BIG、SUPER 是綠的（`win/room`），升到 MEGA 時換成夜房的石板藍（`win/room_mega`），照 EPIC 攤紙的做法一摺一摺從紙底下往外鋪（同一支 `goOut`；進度是 `Win.svelte` 的 `laid`，接著升 EPIC 時繼續鋪完；點掉而沒經過 MEGA 就不鋪）；EPIC 以上整張是紙。藍的那張不是另外畫的：顏色在 `palette.ts` 的 `SHEET.table`，改了就跑 `design/slots/win_table.py` 從綠的那張換色、留下紙紋。`win_sheet.py` 擋三件事：圖和顏色對不上、和 BIG 或 EPIC 的底色太近、紙紋不見。飛散物畫在紙的後面，金額下面不可以有東西。
- **大獎的版面全在 `game/winTitle.ts`**：摺線上半是印刷欄（櫃子），下半由上到下是標題、金額、葉綠頁腳帶。標題和金額直接印在紙上，沒有牌子、沒有描邊。印刷欄和頁腳帶在圖上的位置寫在 `artMetrics.ts` 的 `SHEET_ART`；頁腳帶已經畫在 `win/lower` 裡，程式不要再畫一條，`win/more` 沒有。`design/slots/win_sheet.py` 量圖，換圖後不合就擋。
- 金額的字級整次跳數只算一次：用最後那個金額、每一位都當成最寬的 0（`widestOf`、`amountSize`），所以跳數途中不會變大變小，也不會超出紙邊。字形照滿版大小先畫好再縮（`Win.svelte` 的 `setAt`），很長的金額用一半大的另一組。金額離頁腳帶任何時候至少 6 px（`OVER_BAND`，含呼吸和震動）；橫式的標題和金額不可以進畫面左邊 30%（`CLEAR`），那裡是人物。`check_page_layout.mjs` 用 13 種金額、35 個視窗擋。
- 第四級上下兩條是色塊（`palette.ts` 的 `SHEET.beyond`），不是圖。
- **MAX WIN 的翻頁聲跟著畫面停**（`game/pagesStop.ts`）：`max_win` 這個檔前 1 秒是翻頁，1 秒整停住，所以在畫面停下前 1 秒起播，剩不到 1 秒就從檔案中間切進去。點擊會改變結束的時間，要再通知一次（`runOut`）；檔案解碼晚了也從該在的位置進來（`audioEngine.ts` 的 `title`）。`check_sounds.mjs` 把每一個點擊時刻都算過，差超過 .06 秒就擋。
- **收尾那一聲之後不會全靜**：總額卡和大獎頁的最後一聲開始變小時（各聲第幾秒在 `sounds.ts` 的 `TAILS`），音樂就在底下小聲回來（`soundMusicUnder` → `audioEngine.ts` 的 `under`，低 12 dB）；總額卡帶的是主遊戲那首，大獎頁帶的是原本那首。卡片或頁面收掉才慢慢回到正常音量（`soundRelease` 2.4 秒），由收卡片的那一段流程送，不用計時器，所以提早點掉、連續兩張、快速模式都不會留在小聲。`listen.mjs` 量最長全靜，超過 .5 秒就擋。

## 開場卡和讀取畫面

- 標題有三色，跟場景走（`Logo.svelte`：白天 `lkLogo`、半夜 `lkLogo_hold`、清晨 `lkLogo_big`，後兩張在特色開始時才載，載到前先用白天那張）。清晨的第一行是紙色，天花板或天空捲到它後面的那一截改畫白天的墨色；第二行三種底都看得清楚，不換。天花板裂開、深色屋樑捲到頁面最上面的那一段（`wallNow.svelte.ts` 的 `underBeams`），標題整張淡出、時鐘改成紙色，看到天空再回來。第一、二行之間的空隙在 `artMetrics.ts` 的 `LOGO_ART.line`。
- 卡片、面板的紙最上面是一條色帶、最下面露出第二張紙，字不可以壓上去：畫布上的卡片用 `PANEL_SLICE.inset`，各自那一行小字用 `PagePanel` 的 `head` 寫在色帶上（色帶位置在各張的 `band`）；網頁面板的上框要比左右厚（`barKit.ts` 的 `popPanel.field`，上 .88、左右下 .45 個框寬）。
- 面板的紙卡、按鈕、選項牌、滑桿都是九宮格（`border-image`），寫法只有一份：`components/ui/_nine.scss` 的 `card`、`pill`、`tile`、`groove`。畫面以非整數倍放大、或按鈕按下縮小時，九塊之間會露出後面的底，像一條淡淡的線；所以每一種底下都鋪了同色的平塗（顏色在 `htmlKit.ts` 的 `GROUND`），離畫好的邊再往內 1 px。加新的九宮格就用這四個，不要直接寫 `border-image`；換圖、換色之後改 `GROUND`，跑 `qa_tools/seams.mjs` 和 `seams.py`。
- 等第 6 輪時那一格直欄亮的是芥末黃（`BoardFrame.svelte`），不是紙色：白底在深色盤面上會閃。
- 買特色選單的四張卡一排時，名字的字級跟著卡片寬走（`cqi`），最長的 TALLER THAN THE DOOR 才放得下；兩張加注票的左右有咬口，字和鈕要留在咬口裡面。
- 卡片下面那一行「按任何地方繼續」在橫式會蓋到下注列，它在的時候下注列整條淡出（`barCover.svelte.ts`），不然會露出半個金額。
- 讀取畫面（`LoadingScreen.svelte`）的提示卡用 `fitLines` 把字縮進紙面，三種版面：直式紙高、「最高贏分」另起一行；橫放手機（`low`，一單位不到 .6 px）標題縮小、紙加大；其他照舊。400×225 沒有提示卡。
- 卡片是上下兩張紙時（直式、1440×900、1024×768），下面那張塞在上面那張後面（`fullPage.ts` 的 `APART`）：兩張都會晃，中間留縫會露出後面的盤面，像一條黑線。
- 「按任何地方繼續」（`PressToContinue.svelte`）一行會小於 11.5 px 時分兩行，讀取畫面和卡片共用同一支。
- 開場卡（`IntroFeatures.svelte`）高度不到 700 px 的直式視窗用 `small`：標題欄靠近圖、行距收緊。放不放得下由 `measure` 一步一步試：有空位時圖先放大（`--more`），放不下先把圖、LOGO、框、留白調小（`--k`，到 .76 為止），還不行才輪到字（`--w`）。字在每一種手機尺寸（最小 320×568、667×375、740×360）十六語都有 13 px；最緊的是橫放手機的第三張卡，改那一條文案就要重量 667×375。**不要改回 `transform: scale`**：九宮格的框縮放後會露出一像素的接縫。橫放手機的最高贏分和「點擊繼續」排同一行，把高度讓給圖：俄、波兩語那兩句是照這個寬度選的。手機上的插圖是一個窗口（`.lake-panel-icons` 的 `--tall`、`--from`：原圖 400 px 高的哪一截），只開到凳子腳和櫃腳，標籤上的 0.2× 才讀得到；換插圖要重對這幾個數字。
- 高度不到 360 px 的橫式視窗（400×225、480×320、568×320），開場卡（`compact`）只有圖和標題，規則內文放不下；下面那張多一行「3 SCATTER 開哪一個、4 SCATTER 開哪一個」，是別的尺寸第三張卡最後那句。完整規則按一下就有。
- 20 秒沒有新的一張圖到，開場卡會出「請重新載入」的錯誤卡（`IntroFeatures.svelte` 的 `STALL_MS`），線通了就自己收掉；連圖的清單都還沒開始載就斷線也算。`qa_tools/boot.mjs --stall 40` 和 `--stall 120` 兩種都要看得到。一張圖連續四次抓不到就跳過，遊戲照開。
- `fitText.ts` 的 `fitLines` 自己決定在哪裡換行，回傳 `{ text, style }`（`text` 已經放好換行）：行數最少、各行最平均、不會剩一個字或一個數字在最後一行；日文在文節後面換（助詞、標點、假名接漢字），中文在標點或詞後面換，這款自己的詞寫在 `OURS`；真的放不下才切開詞，`card_text.mjs` 會擋。阿拉伯文每一行各有自己的方向記號。`fonts.ts` 依網址的語言把日文、繁中的系統字型寫在前面：畫布不知道頁面是哪一種語言，日文會拿到中文的逗號。開場卡的標題是網頁字：`word-break: keep-all`，日文可以換行的地方由 `twoLines.ts` 的 `phrases` 標（詞尾的假名後面），文案不改。

## 下注、按鍵、斷線

- 轉場還蓋著（`sceneCover.shut` 不是 0）時，點擊和按鍵都被它收走，開完立刻開放。只收「按下」，不收「放開」。錯誤卡開著時按鍵歸錯誤卡。
- 下注列每一顆鈕都要在自己身上按下、又在自己身上放開才算（`MummyBar.svelte` 的 `letGo`）。加新的鈕照做，`check_safe_play.mjs` 會擋。
- 特色場景的圖是遊戲開始後才抓的：一直掛在畫面上的元件要用那些圖，先等 `loadedAssets` 有了再畫（`RoofBreak.svelte`、`SceneLife.svelte`），不然每一格都報缺圖。
- 開場卡按空白鍵或 Enter 會關，那一下不下注，放開再按才算。
- 下注列 WIN 只有在跳數的時候用先畫好的字形（`inkFigures.ts`，跳數才不會慢）；停下來就換成和 BALANCE、BET 同一種文字（`MummyBar.svelte` 的 `plateWords`），不然會比旁邊兩個糊。
- 說明（INFO）、賠付表、設定是同一張紙卡：前兩張用 `Modals.svelte` 的 `.lake-book`（框和標題固定，`.lake-book-scroll` 在裡面捲），外框、手機尺寸、背後變暗都跟著 `.ui-popup-standard-content-wrap` 走，不要另外寫一份。
- 設定和六張「確認」卡打開就要看得完：它們捲得動，但是卡上沒有東西說它能捲，切掉的那一行等於沒寫（加注票切掉的正好是「會一直開著」）。高度 420 px 以下外框改細、確認卡加寬；`qa_tools/opens_whole.mjs` 量十二種視窗、16 語。
- 自動轉的鈕上面是還剩幾局、下面是 `/ 10`（總共幾局）。
- 會捲動的面板，捲軸都有自己的一條空位（`scrollbar-gutter`），阿拉伯文在左邊；`qa_tools/scroll_strips.mjs` 會量。
- 按住的鍵在視窗失去焦點、換分頁、在輸入框裡放開時都當作放開（`packages/components-shared/src/keyboard.ts`）。
- 任何面板開著時，改押注、買特色、自動轉的快捷鍵都不動作，也不會換掉它。
- 下注和結束回合都只等 30 秒，到了就停自動轉、跳連線錯誤卡。下注不重送；結束回合失敗才重試一次。

## 開發用的網址

`/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop`，再加：

- `book=base.stirHit` 指定牌局；`resume=3` 從第幾個事件續局；`skipLoading=1`；`social=true`；`replay=true`
- `lakedebug=1`：每個事件演完，畫面逐格和牌本比對，`__LAKE_CHECK__().problems` 要是空的；`__LAKE_EMIT__({type:'bet'})` 開一局；`__LAKE_PANEL__({name:'buyBonus'})` 開面板；`__LAKE_FEATURE__.page({ gameType, lake, over })` 直接擺一個畫面，`.hold(秒)` 讓演出的時鐘停在那一秒（`null` 放開），`.things()` 列出背景每一樣東西現在在哪
- `headless=1`：頁面在背景時也照演
- 主控台設 `window.__line = { play: ['hang'], end: ['fail', 'ok'] }` 可以演斷線

`__LAKE_TRACE__` 是正式版唯一留著的探針：有人先在主控台把它設成陣列，才會記下每個事件的進出時間，不改任何東西。

## 改東西之後

- `pnpm check:design`、`check:prove`、`check:types`。`check:art` 看圖、動作、聲音是不是都是正式的，`ship.sh` 打包時會跑。
- 換了 `win/` 或 `scenes/hold_*` 的圖：`python3 -B design/slots/win_sheet.py`（在 `check:design` 裡）量印刷欄、頁腳帶、紅門還在不在程式以為的位置。
- `pnpm check:cabinet`（要開著 `pnpm dev`）：遊戲畫的櫃子和定稿逐部件比位置，連反例一起跑。截圖在 `design/qa/cabinet/`。拍之前會先把免費遊戲盤框後面的光關掉，那圈光會把腳和書的顏色量偏。
- `design/qa_tools/play.mjs --books base.stirHit,base.trigHold`：播一局，畫面上的每個數字和牌本比對，連 WIN 和餘額一起查。
- `design/qa_tools/matrix.py --lanes 1`：196 場一次跑完（這台約 55 分鐘），跑過的不重跑，中途停掉再下同一行就接著跑。`play.mjs` 找字時會跳過長度 0 的事件（例如旁邊沒有門板的紙袋）：櫃子可能要到派彩那一格才站好，乘積那時候才看得到。
- `design/qa_tools/walk.mjs --books base.stirHit --turbo 0,1,2`：量一局從按下到能再按多久、每一段多久、最長一格幾毫秒、顯示卡最久幾毫秒，晚了的格子列出時間點；`--fresh` 每局用新頁面（第一次最容易卡），`--cues` 列出角色收到什麼。
- `design/qa_tools/flows.mjs`：每一局之間的操作，檔頭有清單，用 `--only` 分批。
- `play.mjs` 數 WIN 跳幾步時，LEAVE IT UP 裡變暗的節（數字 1）不算：它們本來就沒有自己的一步。以前把它們也算進去，`base.fx-scatter-3-hold` 會誤報少一步。
- 換字、換字型、換卡片的圖之後量 16 語：`cards_fit.mjs`（讀取畫面三則提示、進場卡、結算卡、MAX WIN 提示；字區直接讀 `artMetrics.ts`，換圖不用改它）、`play.mjs --keep-loading --lang all`（開場卡）、`card_text.mjs`（進場卡的三條規則）、`wall_lines.mjs`（牆上短句和 MAX WIN 提示的估寬）。
- `design/qa_tools/turned.mjs`：把手機轉過去再轉回來（兩倍、三倍螢幕），比對牆上和 WIN 的數字有沒有缺。兩張圖之前時鐘先停在同一秒，所以會動的東西不算差異，容許 1%；另拍一張沒轉過的當對照。`--prove` 把還原縮放那一行拿掉再送給瀏覽器（不改檔），一定要抓得到。動到數字字形、字級、旋轉重排時跑。
- `design/qa_tools/states.mjs --only scenes,bar,menus,panels,cards,fold,wins,wall --sizes 1440x900,390x844 --out <資料夾>`：把每一種畫面各擺一次、各拍一張（三個場景、下注列每一種狀態、選單、每個面板從頭捲到尾、卡片、八摺、大獎每一級、破頂的每一段）。換圖、換色之後拍一輪，一張一張看。
- `design/qa_tools/round_film.mjs --book base.stirHit --on lakePay --from 0 --to 60 --every 3 --out <資料夾>`：一局裡某個事件前後，整個視窗一格一格拍（一秒 60 格，時鐘是走一步拍一步）；`--jobs` 一次給很多場。看飛過盤面的東西、大獎頁、破頂用這支。
- `design/qa_tools/buy_menu.mjs --lang all`：買特色頁的鈕、價錢、RTP 那一行、捲軸、票根有沒有互相蓋到或被底邊切到，八種視窗、16 語。
- `design/qa_tools/opens_whole.mjs`：設定和六張確認卡一打開有沒有東西在邊緣底下、關閉鈕有沒有壓到字，十二種視窗、16 語。改文案、外框、字級之後跑；`--prove` 多塞一行，一定要抓得到。
- `design/qa_tools/scroll_strips.mjs`：每個會捲的面板，捲軸有沒有壓到東西；規則頁的表有沒有超出卡片；押注清單（真的點 BET 開）有沒有蓋到下注列。
- 開發伺服器開著時改過檔，工具裡 `import('/src/game/….svelte.ts')` 拿到的會是另一份狀態，畫面不會跟著動。要動到遊戲自己的狀態時用 `page.mjs` 的 `its()`。
- `design/qa_tools/scene_moves.mjs`：讓時鐘停在九個相隔 1.3 秒的時刻各拍一張，逐一量背景每一樣東西的範圍裡，前後兩張有多少像素不一樣；被別的東西擋住或重疊的不算。少於三樣就不過。`sky` 是破頂之後的 TALLER THAN THE DOOR。
- `design/qa_tools/wall_shots.mjs --out <資料夾>`：重拍 `research/layout/` 的版面截圖；`--walls 4,6 --lang ru` 只拍其中幾面牆、換語言（看長字的 MAX WIN 提示用這個）。
- 數學重跑後：`sync_math_config.py` → `pick_dev_books.py` → `check_segments.mjs`、`check_replay_order.mjs`、`check_show_timing.mjs`。
- 試玩版可以直接開在一局的中間：`&forceBook=<編號>&resume=<第幾個事件>&resumeMode=<模式>`，例如 `&forceBook=41410&resume=4&resumeMode=HOLDSTILL` 一進去就是免費遊戲、鄰居在台上。
- 試玩用的假伺服器資料由 `ship.sh` 第 3 步重做：數學那邊的 `check_books.py --rows` 先寫每一本的事實，`build_stub.py` 再照權重抽牌池、挑情境。情境名和 `devBooks.json` 同一套；數學重跑過，舊的 rows 會被拒收。
- 打包前改 `design/release.json`（前端、數學各是第幾版、改了什麼）：`ship.sh` 第 4 步用 `design/stamp_version.py` 寫成 `static/build-version.txt`，還寫著 greybox 的話 `check:art` 不給過。縮圖、封面、媒體圖、說明檔、送審描述放在庫外，第 6 步抄進包裡；說明檔和送審描述只在包裡沒有時才抄，之後直接改包裡的。
- 驗包的設定：`design/verify.json`（參數；裡面只有自己家的遊戲名，完整的舊名名單放在庫外，驗包時用 `--source-names` 帶進去）、`ui_shots.json`（打包版每個面板的截圖步驟）、`motion_boxes.json`（主遊戲，男主人）、`motion_boxes_neighbour.json`（免費遊戲，鄰居；一鍵驗包只讀前一份，這份要自己用 `--boxes` 跑一次）、`play_matrix.json`。裡面的牌局編號和按鈕位置，數學重跑或下注列改版後要重挑。
- `design/qa_tools/listen.mjs --books base.stirHit,base.maxWin`：一局裡每一聲的時間、大獎的號角齊不齊；同時記畫面上每一輪什麼時候落地、牆上什麼時候立起來，和聲音差超過三格、有聲音不屬於任何事件、輸出到頂都會報。每一格也量音量：最長全靜超過 .5 秒、音樂從收尾回來得太急、結束後還留在小聲，都不過。`--tap 250` 一路點掉、`--at-once` 一局接一局、`--no-music` 關掉音樂。它不能代替耳朵。
- `design/qa_tools/one_of_her.mjs`：進場卡（`--total` 是總額卡）和盤面旁的鄰居交接時，逐格量她的位置和大小：一格變太多、跳開、同時出現兩個都不過。
- `design/qa_tools/seams.mjs --out <資料夾>` 再 `seams.py <資料夾>`：六個面板、開場卡、重播卡在七種螢幕倍率下，九宮格有沒有露出接縫、底下的平塗有沒有跑出畫好的邊。
- `ship.sh` 要兩個環境變數：`MATH_PYTHON`（數學 SDK 的 Python）、`HOUSE_SCRIPTS`（放 `check_thumbnail.py` 的資料夾）。

## 送審前要人看或聽的

工具量不到，打包不等它們。

- 名稱送審當天再查一次
- 牆上的樹影是 12-27 為了讓背景不要太靜加的，還沒有人點過頭。不要它就把 `Background.svelte` 裡的兩處 `TreeShade` 拿掉，但背景會退回只有 6.5% 在動，出包後那一關過不了，要換別的東西動
- 說明和賠付表 12-27 從深色整頁改成和設定同一張紙卡，也還沒有人看過
- 16 語（`lakeCopy.json`、`rulesCommon.ts`）沒有母語的人看過；六語的開場第三張卡 12-27 又縮短過
- 沒有人用耳朵聽過整局。門掉歪那一聲借用 `tumble_land_1`，要不要有自己的一聲由聽的人決定
- 總額卡和大獎頁收尾時，音樂在最後一聲底下小聲回來（低 12 dB）、收掉後 2.4 秒內回到正常：量過沒有全靜、沒有兩首疊在一起，大小聲合不合適還沒有人聽過
- MEGA WIN 的桌面 12-27 換成石板藍（和 BIG、SUPER 分開），還沒有人看過
- TALLER THAN THE DOOR 破頂時，鄰居的紅髮後面有約 0.8 秒是紅磚牆，髮和牆的對比只有 1.2 左右；眼罩和臉還是看得清楚
- 節拍 `src/game/timing/*.ts` 是照節奏研究填的，沒有人對著正式的圖逐段調過
- 進場卡在 768×1024，德文、俄文的上一行小字和標題的字框疊到 1 px，看不出來；`cards_fit.mjs` 的容許是 2 px
- 牆上短句、卡片的中日韓、阿拉伯、天城文是用這台電腦的系統字量的，別的手機字型寬度沒有量
- storybook 的設定（6072）是沿用的，沒有啟動過；這個 app 沒有任何 story
