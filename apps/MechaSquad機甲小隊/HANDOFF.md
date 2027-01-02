# Mecha Squad 機甲小隊 — handoff

前款的交接記錄在 `design/HANDOFF_HeroSquad_source.md`，裡面的像素管線照樣適用。

## 現況（2027-01-01，玩法已接）
- 前端改用**殭屍圍城**當底（不再是英雄小隊），六個模式、16 語文案、規則頁、賠率表、讀取頁、選角卡都已換成機甲。
- 機甲圖層：`src/components/MechStage.svelte`（畫）＋`MechLayer.svelte`（事件）；書本事件接在 `src/game/bookEventHandlerMap.ts`（`reveal.mech`、`mechMove`、`freeSpinTrigger.mech`）。
- 規則數字在 `featureRules.ts` 的 `MECH_RULES`，要跟 `math-sdk/games/MechaSquad機甲小隊/game_config.py` 一起改。
- 超過 5 條線時，每種獎圖只出一張合計金額牌（`WinLines.svelte`），不然牌子會蓋滿盤面。
- 本機看：`pnpm exec vite dev --port 3072`，開 `/?mock=1&skipLoading=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&book=mechBig`；`book` 的名稱見 `design/pick_dev_books.py`（要用 `math-sdk/env` 的 python 跑）。

## 還沒做
1. **正式逐格**：收到圖後跑 `python design/cels/build_mecha_inputs.py && python design/cels/build_mecha_game.py`，再 build。還在用暫代格的清單在 `design/source/mecha-squad/cut/interim.txt`；`node design/check_mecha_motion.mjs --final` 會因為缺格而失敗，送審前要過。
   **動態特效（2027-01-01，第一輪）**：`node design/build_mecha_fx.mjs <資料夾>` 重產 `scene/fx.webp`（15 種，另出總覽圖）。蓄能 gather → 命中 zap／burst，合體 clap＋slam＋整盤閃白；腳步犀牛噴蒸氣、陸龜磨火花、隼留殘影；得獎獎圖的重點拍在 `symbolBits.ts` 的 `EFFECTS`；大獎畫面機甲落地歡呼是 `MechHero.svelte`。圓窗位置在 `MechStage.svelte` 的 `GLASS`，換機甲圖要重量。

   **技能演出（2027-01-02，第二輪，使用者看過影片已定案）**，都在 `MechStage.svelte`：
   - 長大前駕駛員特寫橫幅 `cutIn`（HORN QUAKE／TALON DIVE／SHELL BARRAGE；合體三格 TITAN COMBINE，英文招式名不翻譯）。
   - 1→2 各有一招：犀牛躍起砸地、隼衝出盤面再俯衝留爪痕、陸龜逐格砲擊（`shells`）；2→3 另外兩台飛進來撞在一起（`converge`），FINAL FORM 開場同一套，泰坦升倍率胸口光束 `beam`。泰坦的合體逐格仍是暫代，靠這些演出遮著，正式圖到了直接換。
   - 吸核心三種：犀牛電弧、隼氣旋、陸龜磁環。招式只碰會變 WILD 的格子，其他獎圖只被震起再落回（`game/boardJolt.svelte.ts`，floor／gust／burst），不影響結果。
   - 倍率打到金額：`WinLines.svelte` 先顯示原金額，機甲倍率牌（`game/mechSpot.ts`）射光彈，落在下一個八分音符才變成乘完的金額；待機重播直接顯示最終值，封頂局不演。
   - 機棚 `Background.svelte`：受擊時吊勾擺、天花板落灰、警示燈閃；平常偶爾有工作台焊接、海面反光、白天海鷗；直式有落灰、海面、海鷗。`sceneLight` 讓合體時背景變暗。
   - SUPER 與 MAX 大獎由三台飛入合成泰坦（`MechHero.svelte`），MEGA 起加光束。

   **獎圖動作（2027-01-01，做法照奪寶騎士）**：`design/cels/mecha_symbol_motion.py` 從靜止圖拆零件，一秒 30 張：停輪 1.3 秒（每次停輪都演，760 ms 落地）、中獎 1.6 秒（重點在 253 的倍數，1267 落地）、待機 1.3 秒。只看接觸表：`python design/cels/mecha_symbol_motion.py <資料夾> [H1,H2] [d|w|j]`；寫進遊戲：`python design/cels/build_mecha_game.py`。改時間要同步 `symbolBits.ts`（火花）與 `landCues.ts`（聲音）。手繪獎圖格只剩取用打開的面罩、手指、蓋子、螺絲，以及 W 的停輪和核心被吸走；獎圖不再等補圖。

2. **聲音已換成機甲專屬（2027-01-01），但還沒人試聽**。
   - 音樂和音效：`python design/build_mecha_squad_audio.py`（約半分鐘，後面加名稱只做那幾支）。三首曲子 A 大調 116、F 小調 138、升 F 小調 144；有音高的音效都以 A 為根音、只用根音和五度，由 `Sound.svelte` 的 `KEYED` 移到當下的調。改速度要同時改 `musicClock.ts` 的 `BPM`。
   - 駕駛員喊聲（沒有字）：`python -X utf8 design/build_mecha_voices.py`，加 `--reshape` 只重做語氣；改段數要同步 `Sound.svelte` 的 `VOICE_TAKES`。
   - **節奏**：停輪是一小節鼓（咚、噠、咚、噠、重擊），音階音跟在停輪當下；機甲每步落在八分音符、吸核心和變大的重擊落在拍上（`MechStage.svelte` 的 `onGrid`）；重擊時音樂讓位（`Sound.svelte` 的 `PUMP`）。音樂關掉或還在載入時 `musicClock` 自己往前走。`design/check_reel_beat.mjs` 在 build 裡守著。
   - 2027-01-02 加 15 支：特寫、三招、砲擊、噴射、飛掠、光束、倍率彈、震後鏈條聲、行進鼓 `march_loop`（長路線才響，`soundMarch`）。長大固定「特寫在八分音符 → 兩拍後重擊」，合體四拍，快轉減半，重擊前四個十六分音符鼓花。低頻為主的聲音要過 `forward()`，不然手機喇叭聽不到。
   - 聽感檢查：網址加 `&hmdebug=1`，`__HM_CUES__()` 會列出每個聲音的時間、拍點、播放速度。
3. 正式 build＋假 RGS 測過一般局與「從頭續玩」；免費遊戲打到一半的續玩、重播、真 RGS 沒測過，手機記憶體沒量。
4. 封面。（書本已精簡：254 → 81 MB，282,000 本不變，見數學資料夾 `slim_books.py`。）

## 第 0 批收圖（2027-01-01）

- 7 張已回，總覽與量測用 `design/cels/mecha_batch0.py <輸出資料夾>`。**使用者 2027-01-01 已確認造型與畫風（陸龜的頭要改）。**
- P1–P3 可用；M1–M3 原圖細節多過一格能放的點數，1×1 補畫成 `M?-small.png`，原圖改當 2×2 造型；M4 只改胸前的角（`M4-direction-v2.png`）；M3 頭沒接好，先改 `M3-direction-v2.png`（加脖子與整圈領口）再畫 1×1。
- 補畫單：`proposals/MechaSquad機甲小隊/MECHASQUAD_第0批補畫單.md`（由 `design/write_mecha_batch0_redo.py` 產生）。
- 第 1 批風格樣張 8 張已開單（`design/write_mecha_batch1_sheet.py`），圖放 `design/source/mecha-squad/batch1/`。
- 補畫 5 張已回並採用：`M1-small`、`M2-small`、`M3-small`（1×1）、`M3-direction-v2`（2×2）、`M4-direction-v2`（3×3）。2×2 犀牛、隼用 `M1/M2-direction`。
- 收圖時要做：隼的喙在 1×1 是琥珀色，2×2 和泰坦是象牙色，由程式統一改成琥珀色。
- 第 1 批 8 張尚未收到（2027-01-01 15:40 `batch1/` 是空的）。
- 第 1 批 8 張已回（2027-01-01 15:48）。收圖與真盤面樣張：`design/cels/mecha_batch1.py <預覽資料夾>`；共用檔 `mecha_common.py`；暫定色票 41 色 `design/palette_mecha.json`（使用者點頭才定案，**之後不要再 --retune**）。
- 採用 H1、L2、S、CORE、bg-parts；重畫 bg-main（右側加碼頭）、frame（加粗）、W（腳印像牛排），單子 `MECHASQUAD_第1批修改單.md`，新檔名 `-v2`，放好後腳本會自動改用。
- 隼 2×2 與泰坦的喙改琥珀色還沒做。

## 第 2 批（2027-01-01 開單，使用者已確認盤面風格與色票）

- 色票 41 色定案，**不要再跑 --retune**。隼 2×2、泰坦的喙已改琥珀色（`cels/mecha_refs.py` → `batch2/ref_*.png`，之後都用這兩張當參考）。
- 姿勢表 `design/mecha_poses.py`；生圖單 `design/write_mecha_batch2_sheet.py`（129 張）；切格與中間格輸入 `design/cels/build_mecha_inputs.py`（370 張）。
- 等圖期間可先做：前端接玩法（暫代演出）、音效。收圖後：補收圖腳本（讀 `inbetween/*.json` 的 box、z、seq 貼回畫格）→ 排圖集。
- 獎圖收圖時注意：靜止圖要改用動作圖的靜止格，不然開始演出會跳一下（殭屍圍城的經驗）。
