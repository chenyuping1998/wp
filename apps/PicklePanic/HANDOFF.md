# 2026-12-29 全面優化第三輪（Stone「酸黃瓜還有能優化的嗎 參考現在新做的瘋狂優化他」）：**只改原始碼＋build/，沒打包、沒上傳、沒提交**
平台仍是 front v29／math v4；`upload/PicklePanic` 仍是 12-22 手繪包（不含這一輪）。數學不動，`packages/` 不動。改之前的 src：`_upload_backups/PicklePanic-src-before-1229.tgz`。

**擋出包的事：角色動畫複查（A16／B18b）**。動到 `Mascot.svelte`、兩副骨架的手臂圖、新增 `castWarp.ts`／`CastDrawing.svelte`／`castDrawn/warp.json`，12-22 的複查作廢；複查 API 金鑰 401，要 Stone 換。換好後：錄新影片（換檔名）→ `pipeline.py after-render pickle-panic` → `design/stage_pickle_package.py` → 對新包跑 B12–B24、`phone_memory_probe.py`（這一輪沒量，要對包量）。

改了什麼
- **手繪大獎／觸發／升級補格**：`design/人物逐格_20261209/warp_table.py` 算每一對相鄰手繪圖怎麼互相變形 → `castDrawn/warp.json`（330 KB）；`castWarp.ts` 查表、`CastDrawing.svelte` 畫 25×37 網格。手繪圖重畫後一定要重跑 warp_table.py（`check_cast_warp.mjs` 在 build 裡擋）。
- **兩個角色的手臂關節從源頭重畫**（平台 v29 就有的破綻，補格時逐格看到的）：`design/arm_joints_1229/`。辣椒手肘橫線＋尖角、左手指撕裂、舉手露白片；廚師腋下綠色台階、手肘尖角、領巾上綠線、肩外碎墨、肚子左側沒描邊。只動圖層像素和手臂網格權重，骨骼、動畫曲線、物理、圖片尺寸都沒動。改前原檔在 `before/`。
  - 重跑順序：`design/arm_joints_1229/pepper.py` → `cook.py` → `design/人物逐格_20261209/hf/rebuild_1229.py`（52 張重拼，在 hf/ 底下跑）→ `design/人物逐格_20261209/export_game.py`（會把 rest.webp 寫回舊身體）→ `design/arm_joints_1229/rest.py`（再把新身體寫進兩張 rest.webp，所以一定排在 export 後面）→ `design/人物逐格_20261209/warp_table.py` → build。漏掉後面幾步，手繪和骨架交接會跳。
  - 這一輪也補了：辣椒脖子和上衣之間的領口線、廚師圍裙蝴蝶結右緣的墨線和雜點、廚師胸側兩條柔邊相接透出的淡線。
  - `design/人物逐格_20261209/frames/rest_*.png` 還是 12-21 的舊身體（`rebuild_1229.py` 調色、`rest.py` 對位都讀它），不要換掉。
  - 查法：最終版全部動作每 0.12 秒一格、含物理，兩人各 208 格逐格看過，並把和舊版輪廓不同的地方標色一起看（`silhouette_diff.py` 列出 973 塊，都落在手肘、腋下、肩外、指間、肚子左緣，沒有新露出的缺口）；遊戲內桌機 1440×900 與直式 390×844 也看過。
- **52 張手繪格重拼**（12-22 包裡就有的破綻）：舊的 `hf_build.py` 把疊在身上的手和前臂挖掉換成骨架身體 → 辣椒叉腰的手斷在腰邊、廚師觸發時前臂沒進肚子、大獎時手被挖掉一塊、圍裙蝴蝶結有接縫毛邊。原圖都完整，沒有重新生圖。新程式 `hf/rebuild_1229.py`：身體、圍裙、腿仍是骨架（照 Stone 12-21「只重畫手和臉」），手和前臂沿原圖墨線整塊取。輸出 `frames_hf_1229/`；舊的 `frames_hf/` 和遊戲內舊檔（`design/arm_joints_1229/before/`）都留著，`DRAWN_SRC=frames_hf` 可匯出回舊版。
  - 52 張的頭、手、身體都放大看過；和舊拼法比輪廓 254 塊也都看過，沒有新缺口。對照 `design/qa/opt-1229/drawn_hands_before_after.png`。
- **轉輪只掛看得到的格子**：`ReelStrip.svelte`＋`BoardBase.svelte`；`stateGame` 要 `keepCellsMounted: true`。
- **下注被拒**：停輪補 `paddingPositions`（原本第一輪空掉＋主控台 87 個錯）；錯誤改用面板 `ModalError.svelte`。
- **免費遊戲音樂**：回主遊戲時跟著場景換回主遊戲音樂（原本一直播到下一次有贏分的手；Static Shift 12-28 同一個錯）；觸發鐘聲時就先讀免費遊戲音樂。
- **下注列**：開著的 turbo／自動轉＝亮檸檬綠面＋墨色圖示（`design/build_button_on.py`），hover 再亮一階；WIN 跟大獎單子同步滾（`winRoll.svelte.ts`）；長金額不斷行；自動轉面板開著按空白鍵不會開轉。
- **BUY BONUS 牌**：芥末黃底（`design/build_buy_sign_plates.py`；候選圖 `design/qa/opt-1229/buy_sign_candidates.png`）。餘額不足鈕的字改深色。
- **文字**：29 組字補齊 16 語；俄文畫面字原本一直是系統字（`src/app.html` OswaldCyr 範圍沒含空格，載入器拿空白去要字型就不載）；社交地區字眼；開場卡 VOLATILITY 排拿掉；送審描述拿掉 RTP／Max Win。
- **規則頁**：Controls 說明、附註、頁尾從小一號的半透明字拉到接近正文。
- **PRESS ANYWHERE**：在下注列上緣之上，等單子落定才出現。

量到的（1440×900，同一局、同一量法，舊＝12-22 包）
- 跳格：廚師大獎歡呼 25 → 0；廚師觸發大笑 13 → 0；辣椒大獎＋升級同一段 12 秒 40 → 4（1 次是升級看板出現，3 次是舉拳／放下的換圖：垂手和舉拳差太遠，補格會拉壞圖所以限制在 1.6 倍，要再順得多畫一張中途圖；當時人在看板暗幕後面）。待機與日常動作本來就 0。
- 轉輪 8 手（CPU 放慢 3 倍）：長工作 12 次、最長 168 ms → 2 次、最長 77 ms；慢格 38 → 8。
- preflight 原始碼：5 FAIL → 1 FAIL（A16）。
- held_space 七種情境全過（12-22 包 FAIL）；bar_audit 三尺寸過；重播、免費遊戲 WIN 只增不減、1024×576 購買選單都看過。
- 對照：`design/qa/opt-1229/` 的 `arm_joints_before_after.png`（手臂）、`cheer_before_after.png`、`cheer_old_left_new_right.mp4`（大獎歡呼）。
- 以上都是對這一輪的候選建置量的，不是上傳包；打包後要對包重跑。

沒做／還留著
- A21 程式畫的 UI 23 處、A28 中獎框 `SymbolWinAnim.svelte` 是程式畫的四角框（只提醒，等 Stone 決定要不要換手繪件）。
- 沒有真手機實測；Stone 沒聽過音效。
- 測大獎跳格要拍歡呼那一段：`motion_life.py` 預設視窗落在歡呼之前，量到 0 不代表順。
- 測重播：第一下按掉開場畫面，重播卡出現後才按 START REPLAY。
---

# 2026-12-24 長按空白鍵誤下注＋共用修正移植（來源 Sold to the Swan，`wp-earlybid`）：**只改原始碼，沒打包、沒上傳、沒提交**
- **長按空白鍵**：下注列選單開著時長按空白鍵，關掉選單後鍵盤的重複會直接下注；回合中開選單再長按，會在選單後面一直轉。`packages/components-shared` 的 `types.ts`、`EnableHotkey`、`OnHotkey`、`EnableSpaceHold` 已改，**現行 `upload/` 的包還有這個錯**。
- 同一批：放開空白鍵還原玩家原本的加速、買特色後回到原本的模式、下注被拒不停在購買價、已結束的上一局不帶回注額與模式、登入 15 秒沒回應跳通知、讀圖失敗重試（`pixi-svelte` 的 `src`＋`dist`）、注額與餘額用百萬分之一比較、下注列與快捷鍵照地區開關（加速／自動轉／購買／停輪／空白鍵）。
- 驗證與還沒驗的：見 `/Users/stone/stake-engine/docs/held-space-port-1224/README.md`（含移植前的檔案備份）。
---

# 2026-12-21 參考相撲猴全面優化出包：**PUBLISHED front v29／math v4**（21:53 台北）
Stone 12-21「酸黃瓜繼續全面優化 不要有任何會被挑毛病的地方 瘋狂優化」。這一包＝12-09 參考相撲猴大改（數學 A 版 SD 13.01→15.61、下注列重排、面板進手繪框、背景退淡、貼圖記憶體）＋下面兩條 12-20 只在原始碼的修正（lingui 編譯、續玩防呆，連同 A24 快捷鍵防護、全價檢查、keepCellsMounted）＋打包版截圖抓到的兩個毛病：賠率表特殊／大圖騰名稱米色字壓米色紙（平台皮的彈窗標題色規則蓋掉，改 inline 墨色）、手機直式設定頁 ON／OFF 鈕太窄（最小 3.4 rem，OFF 在 390×844 和 360 高小視窗都量過離邊 7–9 px）。一鍵驗包 0 FAIL／6 WARN（逐條見 design/UPLOAD_README.md 頂端），合規 76 PASS、RTP 96.02／96.04／96.06。上傳：數學 3 張查表、前端 6 上 3 刪、重排 0／0；紀錄 design/ship_1221/upload_log.jsonl、upload/PicklePanic/PLATFORM_RELEASE.json。審核單沒動、未送審。
**12-21 22:3x Stone 決定（問答，附圖 design/人物逐格_20261209/決定_手繪逐格怎麼辦.jpg）：手繪逐格「只重畫手和臉」**——現有手繪每張整張重生，A27 量 28–59%（上限 2%）；腿換骨架後辣椒 0%、廚師 3.7–5.4%（圍裙下緣），身體也換骨架的試拼（held_puppet.py）手臂比骨架身體粗壯、肩和圍巾有直線接縫。改成：Codex 以骨架休息圖為底只畫手臂姿勢＋表情頭，Claude 拼成身體／腿／圍裙固定的逐格。
下一包（角色手繪逐格：大獎歡呼／慶祝、廚師 FG 觸發大笑、辣椒升級舉拳）**12-22 凌晨已打包到 upload/PicklePanic、未上傳**（平台仍是 front v29；G4a 不適用，Stone 要先看圖）：52 格「只重畫手和臉」在 design/人物逐格_20261209/frames_hf/（做法與逐格檢查紀錄 hf/README.md；拼格 hf/hf_build.py、重建 hf/review_hf.py）；pending/ 五檔已套進 src（含 castDrawn.ts drawnAway、stageLayout.ts portraitCastX：直式站位 390×844 由 296 → 267 px，手繪動作最右墨線留在螢幕內）、export_game.py 已匯出 54 張到 static/assets/pickle/castDrawn、A27 六段 0.0%。B18b：全動作錄影（骨架逐格＋1440×900 實機手繪段）design/qa/hf-1221/cast_review/{cook,pepper}_20261222.mp4 綁定這版程式，兩隻 0 缺陷（報告 qc-hub/claude-review/reports/pickle-panic/20261222-012635-951917；重跑要換檔名，見 cast_review/README.md）。verify_package：B16 PASS（峰值 924 MB）、B17 PASS、打包版截圖 30 張錯誤 0、preflight 0 FAIL／6 WARN（同 v29）。待 Stone：直式骨架歡呼／丟東西右手出界（廚師 ≈3、辣椒 ≈16 px）怎麼處理、橫式遠側手出畫面、上傳發布。
---

# 2026-12-20 lingui message compiler：12-21 隨 front v29 發布（原本：只在原始碼，Stone 12-20：先擱著）
`src/routes/+layout.svelte` 設定 `stateI18n.i18n.setMessagesCompiler`（07890a69），主控台的 lingui「Uncompiled message」警告歸零（preflight A25 PASS）。上傳包仍是舊版，B20 FAIL；上架包已有 B19×2、B17 FAIL。沒出包的原因：重建後和上傳包差 10 段（A24 快捷鍵防護、全價檢查、keepCellsMounted 群組、續玩防呆、lingui 等），混著別的未發布改動，照 H1c 停下。這個修正和上面的續玩防呆一起，等這款下次因為自己的原因出包時才會帶上。`build/` 已重建，比上傳包新。
---

# 2026-12-20 續玩防呆移植（Tan Lines 12-18 自查）：12-21 隨 front v29 發布
`src/game/utils.ts` convertTorResumableBet：authenticate 交回沒有 `event` 欄位的未完成局時 `Number(undefined)`＝NaN，每個事件都被前後兩個篩選丟掉，這局沒演就直接結算付分。改成沒有可用的事件編號就從第 0 個事件開始演（同 wp-tanlines b8a9ebf8）。真 RGS 多半會給 event 或 null（null 本來就是 0），屬防呆；平台上的版本不變，下次出包才生效。驗證：讀程式（函式與 Tan Lines 範本同邏輯）＋邏輯單元測試（undefined／null／'abc'／'-2'→0、'3'→3）；沒重建、沒用 qa_resume 實機跑。
---

# 2026-12-04 相撲猴審核問題移植：**PUBLISHED front v24 → **v25****（數學不動）
共用 amount.ts 換官方幣別表＋ReplayIntro 的 Total Win 改四位（和相撲猴同一個兩位小數 bug）（EGP 原本顯示阿拉伯字 ج.م、缺 AUD…XCD／加密幣／XRC／WRW）。只換 index.html／version.json／bundle，規範化後 bundle 差異只有這次修改；preflight 0 FAIL（新閘門 A18／A19／B14 PASS）；plan 3 傳 1 刪、replan 0。做法與紀錄 `/Users/stone/stake-engine/docs/review-port-1204/`，規則 house-rules H1c。未 commit。
---

# 2026-12-03 角色動態優化｜已發布 front v24／math v2

台北時間 00:42:11 由 Stake Studio 回讀確認。兩位角色在開轉時各自留意盤面，收罐前做準備，最後一罐落下才按價值做反應。大笑留給進免費遊戲。兩位沿用原有骨架及圖層，重新安排動作的觸發與節奏。

桌機正常速度及 Turbo、直式 250× 收罐和加轉已用正式牌局驗證。兩位各 13 段、307 格檢視與全身輪廓比對通過，Claude 複查 0 項待處理。打包後預檢 0 FAIL／2 WARN，詳 `design/qa/motion-1202/REPORT.md`。

正式包在 `/Users/stone/stake-engine/upload/PicklePanic/`。前端 337 檔與 build 逐檔相符，上傳 3 檔、移除 1 個舊 bundle，重排 0 項。商店縮圖與封面沿用現版，審核單保持關閉。平台收據在 `design/qa/motion-1202/PLATFORM_RELEASE.json`。

---

# 2026-12-02 相撲猴參考改版｜已發布 front v23／math v2

台北時間 18:52:58 已由 Stake Studio 回讀確認前端 v23。改版涵蓋太空餐廳背景與盤面層次、三檔收罐撞擊、每位廚師的收據、封頂收罐總額，以及免費遊戲 4／8／12 計數與砸牌後同步加轉。

桌機與直式觸控模擬用正式數學牌局驗過單／雙廚師、高額罐、三次升階、10,000× 封頂及最後一手續局。八尺寸切換、社交小視窗、重播與購買確認通過。打包後預檢 0 FAIL／2 WARN，逐項處置與畫面見 `design/qa/sumo-reference-1202/REPORT.md`。型別檢查保留 14 項既有基線診斷。

打包在 `/Users/stone/stake-engine/upload/PicklePanic/`。正式前端 337 檔，逐檔核對 SHA-256，保留縮圖三層與封面兩層。Stake Studio 上傳 3 檔、回收 1 個舊 bundle，上傳後計畫 0 項。math v2、商店縮圖與封面沿用現版，審核單保持關閉。當輪收據在 `design/qa/sumo-reference-1202/PLATFORM_RELEASE.json`。

---

# 2026-11-27 已發布 front v22／math v2（本輪紀錄）

本輪授權：直接優化、生圖、上傳與 publish；沒有待 Stone 確認的動作。最後版本與收據見 `design/qa/review_1126/REPORT.md` 與 `PLATFORM_RELEASE.json`。本輪已於 2026-11-27 09:01:24（台北）上傳並publish，get_game確認front v22／math v2。平台尚未核准；下方為歷史紀錄。

- 五套 Codex 遊戲 skills 已同步 Claude 正本。35 張無損 WebP、56 個 AAC，前端76,020,815→48,786,471 bytes（減少35.8%），原件保留。
- 新墨線中獎框／預中／滿級票與黃色啟用鈕；五種低分配件動作與12符號待機覆蓋；WAYS紙票、單數WAY、Spin按每幀時間旋轉。
- 修 portrait→landscape mask殘留當機、canvas4px基線、HTML標題與規則feature menu用字；退役6素材，完整rsync staging。
- 角色13 clips×307格×2角、亮暗底、與v21剪影差異已檢視；無角色來源／rig／motion修改。八尺寸同頁切換、桌機完整FG330.4×與最高10000×、手機完整FG330.4×、實際聲音／靜音與AAC解碼通過。
- 0FAIL preflight；2WARN（煙霧端點／直式比例、封面刻意黑墨）逐項解釋見REPORT，31項packages差異INFO已檢查，沒有整包覆蓋。
- math v2不變，平台縮圖／封面沿用現行圖，本地stage包含完整圖層。未產ZIP、未commit／push、不變更Engine approval；Studio publish不代表平台核准或賭場上線。

HardTime後續：已排定2026-11-27 10:02（台北）在本對話開始，使用者已授權直接優化、必要生圖、上傳及publish。

---

## 2026-11-19 — 4.3 review fixes published as front v19 (math v2)

Rejected 11-18 at 4.3/9. Diagnosis by filming v17 (design/qa/review_1118/診斷_1118.jpg). Fixed: whole-card win pop + beads/shards, small-win amount on the painted ticket, board-only big-win scrim with a cheering cook, moving plaques/intro/FG cards, Codex background objects + 9:16 portrait plates (design/art_request_1118/), Game Info redesign, audio v3 on Web Audio (design/generate_pickle_audio_v3.py; preview design/audio_preview_2026-11-18.m4a — Stone has not listened), reel-start holes (SymbolWrap culling ±1 cell). Evidence in design/qa/review_1118/ (film_*, sheet_*, 對照_1118.jpg). Staged upload/PicklePanic (backup upload/_backup_PicklePanic_1118_pre); uploaded 111 files / 3 deletes as v18, then the final-build fixes (fidget gate for padding rows, wind-up kept, slow drift, shorter lamp; shared packages untouched) as v19. Final build proven: book 74 desktop + portrait, Extra Dill buy, max tier, turbo, mute, social audit. Approval closed — resubmission is done on the website. Nothing committed.

## 2026-11-02 — 腳踝修正已發布 front14／math2

v13的角色腳踝驗收已撤回：裁平鞋口與分開襪鞋造成使用者截圖的斷腳。兩角四條腿已重畫完整大腿至鞋底來源，改連續 weighted mesh；腿權重重建，骨骼／動畫曲線／physics／動作幅度不變。舊 apply_review_1101.mjs 已阻擋還原退役鞋層，後續使用 apply_ankle_review_1101.mjs。

每角13 clips／837 runtime格、亮暗底／alpha移除差異／完整身形關鍵格及腳踝放大圖已檢視。手機補明確盤框後半身裁切，保留原角色尺寸，移除與mask衝突的portrait DropShadowFilter。最新production build已實跑桌機1280×720與直式425×812完整book74（派彩330.4、結餘1329.4、各9cut-in、pageerrors=[]），手機不再透腿／浮空／消失。來源、atlas、build及stage hash一致，數學不變。

已打包 /Users/stone/stake-engine/upload/PicklePanic/，上傳12actions/5,494,948bytes、重排0；發布front14、math2，get_game確認。平台tile106674／cover106675已更新選用。正式證據：design/qa/review_1101_ankles/REPORT.md、SELF_CHECK.md、PLATFORM_RELEASE.json及studio-media-final.png。原始逐格runtime證據保留runtime-frames.tar.gz。v13與失敗mask原型不能作新版驗收依據。

closed approval未更動；Engine藝術評分、真實RGS、實體舊手機／耳機仍屬既有人工範圍。Studio發布不等同casino正式上線。

---

## 2026-11-01 — v13 ankle acceptance withdrawn; corrective work in progress

Stone supplied a screenshot showing disconnected/cut-flat shoes. The previous whole-body contact-sheet visual acceptance was wrong and must not be reused as proof of clean ankles. v13 is published but NOT accepted for character quality. Known defect: MG left shoe source is clipped through its collar, and separate sock/foot skinning makes the seam visible. Both roles must receive source and joint inspection at native scale. Original bone motions/amplitudes remain the baseline. Repair source anatomy and continuous ankle skinning, then inspect isolated ankle close-ups across all clips plus actual desktop/portrait gameplay. WORK_IN_PROGRESS blocks packaging until repaired. Prior math/UI/RGS evidence remains valid in its stated scope; prior character acceptance claims are superseded.

## 2026-11-01 06:55 Taipei — published front v13 / math v2, platform artwork updated

The five-hour continuation finished source repairs and final rendered acceptance. Final script: design/apply_review_1101.mjs; source raw/backup/prompt provenance in design/source/review_1101/. Important: top/sock resize must use fit:fill, never default cover. Both leg crops have expanded vertical overlap, width/height changes update weighted rest positions, and the right green upper leg has native affine registration to tuck under the apron. No bone, animation, amplitude, UV topology or vertex-weight change. Old 1021 exporter and older source previews must not replace this revision.

Final build: /tmp/picklepanic-build-1101-release.log, ✔done, 15 existing type baseline. All source/atlas invariants, source alpha diffs/light-dark,380 actual motion renders, full desktop/portrait feature, currencies/social/UI/replay/contract, subcent and audio checks completed. Official report and final evidence: design/qa/review_1101/SELF_CHECK.md and ACCEPTANCE.json. User authorized upload AND publish; front13 is now published, math2 unchanged. Upload16 actions/5,691,823bytes and post-upload0actions verified; get_game confirms versions. Approval closed+locked, do not update approval-version or imply certification. Package stage /Users/stone/stake-engine/upload/PicklePanic/. Final remote result: design/qa/review_1101/PLATFORM_RELEASE.json (also in staged package). Store thumbnail/cover rebuilt, staged AND applied in Studio Media Editor: tile105451, cover105453. Selected links and studio-media-final.png prove platform update. Five-hour automation id automation deleted. Unauthenticated CDN403, so real live-RGS/CDN hash verification is not claimed. No ZIP produced. Existing unrelated shared-package edits preserved.

Earlier pause notes and historical failures below are superseded by the final evidence above; they are not current acceptance results.

# Pickle Panic — release handoff

2026-10-18 latest repair: F–H implemented and verified (quiet tile, 894x200 phone tickets, narrow bottom-anchored rays). Print theme now maps base_ticker to the actual ticket sprite. H4 middle spear rotates independently +/-0.22 rad. Steam 1/5/6 soft: 20.7/20.8/29.9%; FG wall peak local contrast: 5.31%; tile inner luminance range: 5.04%. Nine UI/steam style gates pass. Production build passes with 15 existing type diagnostics, no new errors; review tags: 0 FAIL / 8 WARN (7 retired assets and existing portrait sizing reminder). Alpha/atlas audits pass. Local MG/FG, 375x812 tickets, EPIC/MAX and H4 book preview inspected with no observed console errors. Evidence: design/qa/review_1018/. Originals and exact prompts: design/source/review_1018/prompts_full.json. Package: /Users/stone/stake-engine/upload/PicklePanic/, including current 10/17 cover and thumbnail. Math unchanged. Platform NOT updated. Three-unfamiliar-human H4 recognition and real platform/touch-device checks remain outstanding.

Earlier audit/history below is superseded by the repair results above.

Additional scope found in current HEAD `86131c1`: `design/ART_REQUEST_2026-10-18.md` adds F low_label, G ticker and H ray. All three assets are byte-identical to the versions before A–E (`97dddce`), so F–H are NOT implemented. Ticker remains 900×130 rather than requested 894×200; ray alpha bounds remain (0,6)–(256,240), rather than the requested narrow centered bottom-anchored wedge. Current asset registration and runtime components still use these old files. The earlier “all requirements complete” statement does not cover these new requirements.

2026-10-18 audit correction: A–E artwork is integrated, but acceptance is incomplete. Newly expanded style check finds steam frames 1/5/6 exceed soft<=38% (42.4/40.0/47.4%). H4 middle spear has a separate layer but its local win rotation remains zero; only left/right rotate. Three unfamiliar-human recognition checks remain undone. FG right-wall sampled local-contrast peak is 9.09% under the existing smooth-reference measurement, so the <=8% target is not fully established. Torso underlay remains 0% both arms; frame alpha audit passes; cast heights 849/856 (<1% difference), cover 854/827 (<5%); all 279 package hashes and selected source/stage artwork match. Earlier completion notes below describe integration and must not be read as full acceptance.

Latest local revision (2026-10-17): A–E art request implemented and staged in `/Users/stone/stake-engine/upload/PicklePanic/`. New layered parallel H4 spears/boat, FG chef vest in all runtime illustrations and cover, re-inked doors/hardware/steam with large medallion, olive/plum enamel frame and quiet wall details in both backgrounds. Skeleton/motion/math unchanged. Recoverable inputs and selected imagegen sources/prompts: `design/source/review_1017_ae/`; checks and browser evidence: `design/qa/review_1017_ae/`. Production build/guards, exact frame/torso alpha audit and cast-underlay checks pass; 15 preexisting type diagnostics remain. Desktop and 390×844/320×568 local previews checked. Independent three-person H4 recognition test is still a human task. Platform NOT updated by this revision. Full current handoff: `/Users/stone/stake-engine/docs/handoff/PicklePanic.md`; notes below are historical.

Completed 2026-10-13. Source app: wp-banandit/apps/SushiMonkey. New app: wp-banandit/apps/PicklePanic. Math: math-sdk/games/PicklePanic. Stage: upload/PicklePanic.

User approved third style frame (design/style_concept_v3.png): rough American underground sci-fi comic, cold lilac/blue fermentation station and green cast separation. Both MG male boss and FG female spicy chef use own #7 standing pose and motion structure. Original art and prompts saved in design/source/production. No research reference artwork or monkey atlases shipped.

## Math

Published book bytes and all payouts remain identical to the source, preserving its 5×4/1,024-ways mechanics. Weights retargeted ONCE from the original 94.50% tables, not already tilted 96.02% tables. Original weights retained under design/math_original; provenance in design/math_metrics.json. RTP base 0.9600000002396396, bonus 0.9599999999997415, superbonus 0.9599999999993862. All modes 10,000× base-bet cap and nonzero max-win probability. Costs 1/100/150. Full bundle audit: 200,000 books and LUT IDs agree, zero payout mismatches. check_plate_replacements and complete book event assertions passed. No new mechanics or retriggers added.

## Art, rig, build

16 original raster production assets plus native thin icons and flat printed UI. Foreground inks olive/cream/mustard/brick, background cold blue/lilac/plum. Symbol measured colors95 54–123, soft 22.9–34.8%, palette fit 63.3–88.8%; relative gates ≤140 / ≤38% / ≥60%. Archive template unused static assets under design/_template_reference. Sprite registry 106 resolving paths, audio 39 resolving cues. Fonts Bungee/Archivo/Anton and licensed fallback originals. Own cast JSONs each 24 bones and 3,242 weighted vertices; maximum weight error 1e-8. All required motion names exist. Layer cuts lose zero opaque source pixels. Runtime matches measured throw origins and fist impacts.

Build10 passes asset, audio, undefined-reference, social-word and mesh guards, with 15 preexisting type errors (no new error per-file). Review tags: 0 FAIL, 16 WARN. Native UI/icon/particle geometries intentionally use 1–5 spot colors; they are small functional line symbols, printed blanks and solid comic chips. Background/frame/cast/food use original rough ink drawings. Mobile control hierarchy warning requires visual QA below.

Thumbnail and cover separately generated bright key art, BG + actual RGBA FG; thumbnail one boss, logo separate. Cover both cast with top-right/bottom-left safe areas. Luminance mean 155.7/145.0, dark fraction 12.5/12.3%; p10 24.0/23.1 accepted for deliberate sparse black ink shapes after composite inspection.

## Local verification

Offline published-book preview at http://localhost:4197/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en . Scripts injected into dist only, never upload. Base book 74 completes natural 10-spin entry through all three upgrades to 40 spins and total $330.40 at $1 stake; returns to male boss, controls and $1,329.40 balance. Female chef swaps under transition, jars collect and display their values. Old diagonally cut geometry replaced with jagged fist-impact burst. Corrected free-spin and big-win text safe margins. Final local audit follows.

## Platform

Platform NOT updated; no live RGS session or approval performed. No ZIP requested or produced. Use design/stage_pickle_package.py to restage verified code and explicitly owned assets without copying source leftovers. Local generated stub is for presentation QA only.


2026-10-13 final local verification: Superbonus book 2 enters with 10 spins, presents opening replacement with no extra award, reaches its two remaining upgrades and finishes at 30 spins/$280.30 with the correct balance. Natural base max-win book 1875 completes 42 spins and settles $10,000.00 at $1 base bet (phone_maxwin_10000.jpg). Book 12 replay shows entry stake/mode/cost/payout, requires Start Replay, settles $4.20, and can play again. Final 320×568 opening text and in-game cast clear the board; a base spin settles $4.20 and restores all controls with $1,003.20 balance. 390×844 and desktop previously checked. No new console errors in these final sessions. Original font/preload errors were fixed before production verification; older console entries remain dated 2026-10-12 15:11 UTC.

Desktop and phone collections, three upgrade stages, entry/outro/return, generated store composites and max-win totals were viewed. Review warning on native flat UI is intentional printed geometry; portrait controls visually fit, remain present after the spin and feature return. Browser tools emulate viewport and mouse, not a physical touch device. Real platform/RGS/touch-device integration remains a deployment verification gap, not a claim of platform approval.

Production source role: design/_template_reference is a recoverable archive of removed source material. Only explicitly registered new pickle assets and licensed fonts enter upload. Existing source book event identifiers are retained for protocol compatibility.

Final rules modal opened in the running build: all DOM images loaded (zero broken/incomplete images); 96.00% RTP, base-bet cap units, jar ranges and maximum-spin limits rendered correctly. Menu clears Buy Bonus while open. Native mouse tools do not expose an isolated hover-only movement (dragging into CTA releases as a press); no claim of every control hover screenshot. Both CTA rest/hover PNGs are independent and their sprite hook remains wired. This remains a manual pointer/device spot-check before platform publishing.


## 2026-11-02: Neon spinning-feel local trial

Stone requested the same GoBananeon spin treatment on Pickle Panic after Turf's corrected v34. Existing BoardBase had fixed-state12px/3px/0px blur; replaced with GoBananeon's actual-displacement ReelMotion/reelMotion sampler, including padding-key rebasing and45ms build/24ms sharpen. Removed the remaining8% symbol stretch; plates and art retain their proportions. Both games use140px cells, so normal profile matches Neon directly: pre2.8px/ms, sweep4.2, brake2.8, settle0.22, normal padding1, start delay100ms, rebound0.12cells. Pickle's anticipation/Turbo profiles, audio and existing dirty character/ankle/art changes are preserved.

Build/guards PASS; preexisting type guard remains at15 baseline errors (no new per-file diagnostics). Ported Neon check_reel_motion.mjs passes and is in build. Production preview Chrome measured3 complete normal spins: median stop gap200ms; first-to-last798–800ms. Viewed moving-reel frame, desktop settled and390x844 portrait play. Caught window errors empty. Explicit labelled-reel scene check after settling found5 stopped reels with empty filters. Generic whole-scene blur samples also include existing ambient filters and must not be quoted as reel-stop leakage. No complete bonus/real-device/platform QA in this trial.

Preview: http://localhost:8019/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en ; files `dist/picklepanic-neon-motion/`, actual clip `neon-motion-preview.gif`, logs/timing/screenshots/source hashes in `evidence/`. Local trial only: no upload staging, no platform upload/publication, no cover/thumbnail changes.


## 2026-11-02: Neon motion uploaded and published

Stone requested publication of all3 new trials. Uploaded the exact tested frontend to silver-stars/pickle-panic; publish success **front v15**, get_game confirmed **math v2** unchanged. Plan3 uploads +1 obsolete-bundle deletion; post-upload replan0 actions, math replan0 actions. Existing thumbnail/cover retained; no platform store-art replacement, approval-version update or new review submission. Build/source hashes and incremental official checklist (with inherited coverage gaps clearly marked) are in `design/qa/neon_release_20261102/`; release receipt and self-check copied to `upload/PicklePanic/`. No ZIP produced.
