# Pixel Heist 像素金庫 — 交接

## 現況（2027-01-02）

- 前端已接完：5×4、1,024 ways、6 個以上金庫進 HOLD & SPIN（HS／BIG VAULT／CENTRAL BANK）、GRAND 1,000×、封頂 10,000×。`build/` 可直接上傳。
- 桌機、直式都已接上動態背景、警衛和開門過場。角色技能對準 book 指定的格子，賠率、金額和功能觸發條件維持原設定。
- 本機 Chrome 模擬 RGS 驗收過一般中獎、自然觸發、桌機一般速度 H&S、Turbo 10,000× 封頂及直式 Turbo。桌機與直式結算回主遊戲都確認 20 格獎圖完整。正式建置版另測過開局與一般中獎。
- 先前也看過讀取頁、選角、聽牌、GRAND、BIG／SUPER／MEGA、買入選單、規則頁。封面與拆件在 `封面圖/`。
- 未 commit。

## 1 月 2 日停輪動作與三人技能重做（以本節為準，下面各節的獎圖格數、`lootMotion.ts`、鈔票支線等舊做法已取代）

- **獎圖**：`design/cels/heist_capers.py` 把每張獎圖拆成零件（零件由 `treasures.mjs` 的 `p_*` 匯出），停輪／中獎 1.3 秒、待機 1 秒，30 fps 整格畫好，可以離開自己的格子。主題是「贓物想逃」：金磚疊羅漢、鑽石用尖角打轉、懷錶彈出錶面、珠寶箱跳出珍珠、四顆寶石各有花招、蒙面大盜被發現就噴煙躲起來。重建：`python -c "import build_heist_game as g; g.symbols()"`（在 `design/cels`），寫出 `symbols/motion.*` 和 `src/game/symbolMotion.ts`。
- **停輪節奏**：轉輪停穩後 330 ms 才起跳，760 ms 全部落回底牌（`LAND_DOWN_MS`），贏分只等到落地，人物在最後 400 ms 就開始出手。Turbo 隔張播、不丟碎屑。
- **盤面反應**：碎屑 `symbolBits.ts`、大特效 `symbolBlasts.ts` → `BoardBlasts.svelte`（素材 `design/build_caper_fx.mjs`）、旁邊格子被震跳 `cellKick.svelte.ts`。
- **技能**（`crewTricks.ts` 畫、`CrewStrike.svelte` 排程）：駭客丟晶片、電路沿格縫接到每個得獎格、畫面撕裂；鎖匠丟鑰匙逐格彈射，每格掛鎖轉開後飛散；爆破手丟一捆雷管，炸開後散成單支連環爆。每格的中獎動作在被打到時才開始（`strikeHits.ts`）。下一組得獎用 `crewChain` 從上一組接過去。命中全部在 0.56 秒內。
- **聲音**：新增 10 支（`hit_*`、`act_*`），排在 `landCues.ts`；每輪挑一張獎圖出聲，落地各一個音組成短句。1 秒以上的音效改存 m4a，總量 6.6 MB。
- **警衛表情**（同日晚）：`design/build_guard.mjs` 加 80 格、8 段。沒人玩時輪流吹口哨、起疑挑眉、打哈欠、捻鬍子、打瞌睡（3.5 秒後開始，每 6.5 秒一段）；贏分氣到冒煙、金庫全開與大獎嚇飛帽子、聽牌落空擦汗。瞌睡中開轉會驚醒。時機在 `sceneTiming.ts` `makeGuardReaction`，手電筒位置與停格表由產生器寫到 `src/game/guardCels.ts`。監視器下移 9 點。
- **人物台詞**（同日晚，共 66 句）：`design/crew_lines.json` → `build_crew_voices.py --record <hero>`（一句約 7–20 秒）→ 不帶參數重跑就裝進遊戲。時機：選角、出手、大廳開門、歡呼、聽牌、落空、大獎。誰說、說哪句由 `src/game/crewVoice.ts` 決定：說完一輪才重複、同級不搶話、快轉時間隔加倍。遊戲只載入所選人物的 22 句，加另外兩位的選角句。守門 `check_crew_voices.mjs`。
- **坑**：在 `$effect` 裡送事件，接收端讀自己的 `$state` 會變成那個 effect 的相依，造成無限更新、整盤卡死（WILD 落地時發生過）。`BoardBlasts`、`cellKick` 都已 `untrack`。
- 驗收：本機沙盒逐格看過三人一般中獎、駭客 Turbo、爆破手 HOLD & SPIN（炸藥、收鑰匙）、鎖匠觸發六個金庫。守門全過、打包完成。未上機、聲音未試聽、重播與續玩未看、未 commit。

## 1 月 1 日技能和得分動作

- 角色由當下的觀望姿勢接回出手，伸手、踢擊和壓下引爆器的重點格停 8 格，開鎖停 9 格。收勢等量縮短，釋放和結束時點不變。警衛在角色準備時盯著工具，於釋放時後仰。
- 參照 `archive/research/raygun-riot/動畫節拍對照.md` 免費試玩取樣所見的蓄力、首發、命中後彈出及結算先後順序。分岔路徑、現金飛行及鑽石轉場為本案設計。
- `CrewStrike.svelte` 從選角的手部或工具發射，沿同一條路徑分出支線，主目標選得獎組中最靠近組中心的實際格。鎖定角框對準格子，金庫命中點上移 6 點，避開金額。後續得獎組從前一組最近的亮格接續。
- `WinLines.svelte` 以命中時間為基準，讓翻面的鈔票在獎圖彈起時匯入金額牌。一般速度一拍、Turbo 半拍出金額，入表維持原時點。音檔、book、派彩與功能條件未變。
- `diamondFlare.ts` 的鑽石從右方門內放大，在換場前以內層完全覆蓋畫面。動作檢查涵蓋五種視窗的四角、觀望接收勢、出手格和技能圖形。桌機 Chrome 本機模擬 RGS 驗收 2.60× 一般得分、72× 鑰匙、Turbo 空轉及 Turbo 1,073.60× GRAND。每局 20 格都有落地記錄，回主盤後金額符合 book。

## 12 月 31 日獎圖、表情與聲音

- 參照《英雄小隊》在一般停輪也演出完整動作的做法。四種高階獎圖、四種寶石與 WILD 的新圖和逐格演出由 `design/cels/treasures.mjs` 繪製，納入 `design/cels/build_heist_game.py`。一般停輪用 29 格，Turbo 取 15 格，兩者都保留最大姿勢。金庫循固定金額牌的上鎖動作。
- 角色工具蓄力、出手音、飛行與命中由同一次出手驅動。重建 PixelFX 特效用 `node design/build_skill_fx.mjs`。音效來源和三位角色的英文台詞見 `design/CREDITS_SKILLS.md`。語音跟隨音效音量，出手語音間隔至少 7 秒，Turbo 維持人聲原速。
- 警衛依正在轉動的輪數、聽牌與角色技能做反應。進入 HOLD & SPIN 時由昏倒、落地、開門、放光接管。門聲和開門台詞同拍。
- 主盤與 HOLD & SPIN 共用 `src/game/cashPlate.ts`。金額以倍數分色，未滿 5× 白色，5× 起綠色，15× 起青色，50× 起紫色，100× 起金色。金額在 52×14 點的黑底內縮至 44×11 點範圍，兩側刻度提示級別。
- 1280×720 Chrome 模擬 RGS 驗收空轉、一般 2.60×、Turbo 五金庫聽牌、一般 72× 含鑰匙及 Turbo GRAND 1,073.60×。每局記錄到 20 格落地，總額與 book 相符。另用瀏覽器測試值檢視主盤、H&S 的五色和 $10,000.00 留白，未寫入 book。正式版使用本機模擬 RGS 驗收 2.60×，試聽爆破手選角、出手和得分，該段混音真峰值約 −4.8 dBTP。
- 正式建置驗證通過，Svelte 檢查 0 錯誤、9 警告。以下為歷次記錄，獎圖格數與聲音以本節為準。

## 12 月 30 日動態加強

- 一般獎圖與 WILD 落地使用 12 格短動作，中獎才播 15 格大動作。圖集和色票沿用本案原畫。每張的上下位移及高點在 `symbolFrameAct.ts`，物件高光在 `lootMotion.ts`，亮框置於物件後方。轉輪以兩側像素線顯示速度。待機每 650 毫秒輪到下一格，20 格為一輪，同時最多兩格。
- 有金額的金庫用 `lockInPlace()`，前兩格先轉盤再上閂。只有空槽新落下的金庫從 k1 開始播放，等門落定再放金額。
- 角色每人從原圖集編排兩段工具或觀察動作，穿插原本的招牌動作。駭客查看手機和筆電，鎖匠回望、檢查開鎖針，爆破手整裝、扶好安全帽。待機不發射技能，備戰細節由 `crewAccent.ts` 繪製。小獎和大獎各有交替反應。再次進入結算頁時保留第一段歡呼。
- 進入金庫時角色跟著警衛受驚，金光分段退開。回程的 `vaultLift.ts` 讓兩扇電梯門合攏後才轉動刻度、抽回門閂。關門與開門沿用本案音效。沒有改動數學、派彩或 book 事件。
- 節拍參照工作區 `archive/research/raygun-riot/動畫節拍對照.md` 中免費試玩的命中亮點、彈起及後續得分聚焦。上述動作、停格時間與金庫機關為本案設計。
- GRAND 門片獨立遮罩，位於獎圖上方、金額和標題下方。桌機一般速度和 Turbo 都跑過 `bonusGrand` 第 0 局，確認關門、轉鎖、GRAND 1,000×、開門與回主盤，整局合計 1,073.6×。
- 本機 Chrome 模擬 RGS 測過桌機一般速度 72×、Turbo 封頂 10,000×、直式 Turbo 自然觸發 64×，正式建置版測過一般局 2.6×。獎圖高點另用固定盤面分別看一般速度與 Turbo。

## 音效節奏

- 角色工具聲跟出手畫格，光流送出時接短音，命中後再接翻倍、鑰匙吸收或收錢音。每組 Ways 金額亮起有提示，飛進 WIN 欄時落收銀音。回放輪播保持安靜。
- 第六顆金庫有較重的鎖扣，後續金庫用較短的提示。回程電梯各在關門、解鎖和開門時發聲。Turbo 縮短會撞到下一拍的尾音，技能、翻倍與 GRAND 仍各有落點。
- 混音沿用本案音檔。爆炸、加值與大獎時背景音樂短暫降低，兩者共用帶餘裕的輸出。一般速度 72× 固定局的 Chrome 混音真峰值約 −3.6 dBTP。
- 沿用 Raygun Riot 免費試玩的畫面取樣核對蓄能、命中與結算順序。音色及聲音時間依本案動畫編排。

## 金庫盤面演出

- 入室後，一般獎圖先沿斜向出現裂紋，再分塊墜落並露出空槽。保留的金庫依序上閂，金額牌上方的像素反光隨鎖定出現。
- 火焰沿列推進，受影響的格在原有 ×2 與走數時加上灼熱的邊角。鑰匙吸收由近至遠，鈔票匯入後呈現加值。收錢時金庫依序清空，錢袋收到鈔票才反彈並更新總額。
- 結算板走數時亮起側邊刻度，定格後以金色角框短暫收尾。像素特效使用本案色票與既有圖集。
- 依 Raygun Riot 免費試玩的畫面取樣確認先命中再彈起和更新數字的順序。裂紋、門閂和現金收集為《像素金庫》的演出。以 Chrome 模擬 72× 桌機一般速度、72× 直式 Turbo、10,000× 桌機 Turbo 核對回主盤與總額。

## 主盤音效節拍

- 煞停特效與音效共用實際停輪事件。五輪各有固定音高，聽牌輪和最後一輪額外疊上短金屬重音。若快速停輪集中觸發，Turbo 的扣件聲以 40 毫秒分隔。
- 聽牌底音沿著輪位升高，掃光穿過輪框上、下兩段時各有一聲短扣。停輪後底音淡出。鈔票入表時先響收銀扣聲，接上結算尾音。
- 參照 Raygun Riot 免費試玩的停輪與得分畫面節奏。聲音沿用本案音檔，音色、音高與節拍由本案設定。

## 主盤停輪與獎金入表

- 每一輪碰到實際停輪點時，盤框上下的煞停扣件和兩側短光一起動，最後一輪與聽牌輪用金色，其他輪用青色。
- 聽牌掃光沿仍在轉動的輪框往下跑。只有先前已停住的金庫有金色邊角，金額牌保留淨空。採用 Raygun Riot 免費試玩取樣所見的逐輪停定與後續聚焦順序，煞停與金庫燈號為本案設計。
- Ways 獎金牌以階梯像素位移轉向 WIN 欄，沿途留下短暫的鈔票軌跡。最後一組入表時，WIN 欄下方亮起短線，原有金額事件負責顯示總值。

## 角色、盤面與過場

- 從本目錄執行 `node design/build_guard.mjs` 可重建 `static/assets/sprites/pixelHeist/scene/guard.png` 與 `guard.json`，共 5 格巡視、15 格昏倒與 20 格盤面反應。
- `src/game/sceneTiming.ts` 統一畫面定位與時間，`sceneLife.ts` 畫場景。進入 H&S 由 `holdSpinTrigger` 啟動，警衛落地後才開門，強光蓋滿全螢幕時換盤。回主遊戲保留電梯過場。
- `src/game/crewSheets.ts` 記錄工具出手格和發射點，`src/components/CrewStrike.svelte` 與 `src/game/heistFx.ts` 負責蓄力、飛行與命中。`WinLines.svelte` 把分組獎金送進 WIN 欄，`HoldSpinStage.svelte` 依事件呈現鑰匙加值與個別格的 ×2。
- 桌機固定盤驗收可在開發伺服器使用 `/?mock=1&skipLoading&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&book=bonusKey&bookIndex=1&hero=locksmith`，選鎖匠後旋轉。該局合計 72×。

## 檔案

- 美術：`design/cels/build_heist_game.py`（遊戲圖）、`design/cels/build_heist_ui.py`（bar、按鈕、面板 32 張）→ `static/assets/sprites/pixelHeist/`。色票 `design/palette_heist.json`。
- 字型：`design/build_heist_font.py`（用 math-sdk 的 python）→ `static/fonts/PixelHeistPixels.ttf`。
- 音效：`design/build_pixel_heist_audio.py` → `static/assets/audio/pixel_heist/`（76 音效＋3 首 BGM；語音另由 `build_crew_voices.py` 產生）；授權與量測在 `design/source/pixel_heist_audio/`。BGM 拍速 104／116／120，`src/game/musicClock.ts` 要一致。
- HOLD & SPIN：`src/components/HoldSpinStage.svelte`；人物 `CrewFigure.svelte`＋`src/game/crewSheets.ts`。

## 守門（`pnpm build` 會跑）

- `design/check_heist_assets.py --build`：圖都在自己資料夾、顏色在色票內、static 沒有沒用到的檔、src／static／build 沒有前款名稱、所有圖和聲音與其他各款沒有位元組相同的檔。
- `design/check_heist_motion.mjs` 檢查 48 組獎圖動作、待機時程、工具出手位置、警衛 40 格、五種畫面尺寸與一般／Turbo 開門時序。
- 另跑 `design/check_math_bundle.py` 核對六模式共 259,890 本 book 與賠付表，這次檢查為零筆差異。
- 例外：build 的 JS 裡有共用套件 `state-shared/src/constants.ts` 的範例文字（SAMURAI SPIN、3 Scatters），開機就被換掉，不會顯示。

## 踩過的坑

- 沒人套用的 pixi 遮罩會直接畫成白塊。
- `boardWithAnimateSymbols` 會覆寫 `winningCells`：分組播要帶 `lit`，不然前一組被壓暗。
- 金庫價格字 11 點剛好一格一像素；鎖門畫格的牌子比較矮，字的 y 不能低於 13.5 點，否則 $2 像 $7。
- 續玩清單前面多一個 snapshot，找事件要用 `event.index`，不能用陣列位置。
- `SymbolCard.svelte` 與 `SymbolArt.svelte` 保留獎圖容器。H&S 結束後切換金庫和一般獎圖時，若依圖種移除再掛載，主盤可能出現空格。

## 還沒做

- 尚未驗收平台連線、實機、重播與續玩，也未經團隊人工聽審。
