# PuttMonkey迷你高爾夫 交接

## 2026-12-26 人物即時骨架、停輪落拍、音效（Claude，比照夜博物館）

使用者：「參照另一個session對博物館做的優化方式，來優化高爾夫那一款，特別是人物動作要更多樣、流暢、自然」。

**人物（取代 12-05 的全身逐格）**
- 高爾夫猴與球童都改成分層網格骨架，由 `src/game/castActor.ts` 即時演出：Spine 4.2 只負責畫，AnimationState 沒有軌道。換動作時帶著上一支動作的速度接過去，呼吸、眨眼、眼睛注視（轉輪、得獎線、玩家）、旗子／毛巾／球袋擺動都是即時疊加。
- `src/game/castFigures.ts` 是兩個人物的設定，`src/components/CastFigure.svelte` 是播放元件，`Mascot.svelte` 的 `ACTS` 是動作袋，`onBeat()` 讓動作的重點落在拍點上。
- 動作 30 支（高爾夫猴）＋ 28 支（球童）。產生流程在 `design/cast_v3/`：`bash design/cast_v3/rebuild.sh [clips]`（= `npm run cast:build`）。**不要再跑 `wp/tools/build_cast_mesh.py` 或舊 `design/frames`**，會蓋掉新骨架。
- 預設表情從一直眨單眼改成雙眼睜開的笑臉，眨單眼改當點綴；球桿握把補長、拿掉手旁多出的一截。
- 已刪除：`static/assets/sprites/golferFrames`（26 MB）、`GolferFrames.svelte`、`golferPlayer.ts`、`golferFrames.json`、`mascotMotion.ts`、`design/frames/`、`polish_cast_motion.mjs`、`check_cast_flow.mjs`、`swing/check_pops.mjs`（git 都找得回來）。
- 守門：`design/cast_v3/check_cast.mjs --full`（build 內）檢查破圖／關節範圍、每支動作每 0.1 秒切斷換別支不能跳、遊戲會叫到的動作名稱都存在。
- **坑**：spine-pixi 只在貼圖「順序」改變時重建批次。表情移到淡出插槽、或在兩格之間試算新動作，順序沒變但插槽換了，整格會畫不出來（`Cannot read properties of undefined (reading '_batcher')`）。`actor.step()` 會回報插槽有沒有換，`CastFigure` 據此設 `spineAttachmentsDirty`；`check_actor.mjs` 的 `pieces:` 行在守。

**停輪落拍**
- `src/game/reelBeat.ts`：結果一到就排好五軸，八分音符停、第五軸落在拍點上；等太久就改三連音提早一拍。Turbo 用十六分。期待軸等 2 拍、最後一軸 3 拍。平均停輪時間跟原本差不多（一般速度約 1.2 秒）。
- 主遊戲 120 BPM、免費遊戲 140 BPM。停輪聲由 `stateGame.svelte.ts` 的 `cueStops()` 提前 60 毫秒排進音訊時鐘，不等畫面落定（等畫面會固定晚一個輸出延遲加一格）；玩家提早按停就立即改播。守門 `design/check_reel_beat.mjs`（build 內）。
- 大獎牌落定（重擊聲、震動、放大）對到八分音符，之前震動比落定早 0.38 秒；關閉後多等 0.24 秒。

**音效**
- `design/build_beat_audio.py`（接在 `audio:build` 最後）：`reel_stop`、`reel_last`（新，第五軸收尾）、`win_wake` 改用 CC0 錄音疊層，來源與授權在 `design/source/putt/audio/beat_raw/LICENSES.json`。原本停輪聲比其他音效小 6–8 dB、1 kHz 以上只有 24%。
- 大笑被收集動作接走時，笑聲會一起停。

## 2026-10-17 兩段 Turbo（Claude，比照 Saucer）

- 關 → 單顆閃電 → 並排雙閃電 → 關（共用套件的 `turboTiers`／`turboLevel`／`cycleTurbo`，Saucer 那次已加）。本款 `turboTiers: 2`、`turboKeylineColor: 0x3fb4e8`；兩段都保留原本的藍色亮底，只用一顆／兩顆閃電區分（示意 `design/qa/turbo_two_tier_putt_20261017.png`）。
- Turbo 2：停輪 `SPIN_OPTIONS_FAST_T2`／`SPIN_OPTIONS_TURBO_FREEGAME_T2`（轉速 ×1.2、輪間隔 ÷1.2）；高爾夫球收分 1.5 倍（Turbo 1 仍正常速度）。規則頁 Turbo 說明改三段。

## 2026-10-17 使用者追加五項（Claude，比照 Saucer）

- **低獎字母在旗面內**：另一個 session 已把字母烤進 `l*_flag_v2.png`（build_putt_art.py 安全矩形），Symbol 不再疊字；實測字母離旗邊 ≥5.7px（140 格），網格動作中字母跟旗布一起擺，間距不變。補修：WinWays 小圖示原本會在已有字母的旗子上再排一次字（雙字），已改成不排。
- **Turbo 不加速收分**：`BanditCollect.svelte` 虛擬時鐘拿掉 `isTurbo?2:1`；動畫需求單 218／230 行同步。
- **露齒笑＋笑時晃動加大**：`wp/tools/cast_mesh_spec.py` 的 putt mg/fg 加 `teeth_split`（237／269）與 `laugh_gain=2`，`build_cast_mesh.py Putt` 重建；只有 chestbeat 改變，其他動作與舊檔逐一比對相同。影格 `design/qa/laugh_teeth_{mg,fg}_20261017.png`。
- **獎圖網格更生動**：`meshWin/puttWins.ts` 各圖一次性動作加大，H1/H2/H4/W 加整體傾斜（順風、撲咬、乾杯、歪頭），都在 `--limits` 上限內、動完靜止。`design/qa/mesh_wins_livelier_20261017.png`（渲染工具對 H4/W 預設畫 l1 底牌，遊戲中沒有）。
- `npm run build` 通過（`design/build_20261017_five.log`）；未上機。

## 2026-10-17 動畫與音效覆核

- 收分音效按動作分段：飛碟有獨立週期吸力底音；高爾夫有碰球、草地滾動底音與 91% 動作進度的進洞音，抵達後才響加分音。收分停止／清理會結束循環音，並移除原本重複疊上的高爾夫杯聲。原創合成來源與格式在 `design/source/putt/audio/collection/`；`audio:build` 已包含新腳本。
- 播放中的單次音效與複製音效即時跟隨靜音；隱藏頁面會暫停自訂播放器與 AudioContext，離開元件會清理複製音效、事件和循環聲。首次互動可恢復瀏覽器音訊。
- 實機抓到並修正：進度小圖直接設 Sprite scale 導致回到原圖大小、遮擋盤面；兩款字圖 +/$ 索引反置；飛碟升級船身與標題碰撞。字圖建置改以 v8Digits 的實際字元排字，不再使用另一份順序表。
- 技術驗收：`animation-audio-verification.log` 全套通過；後續修正型別與聲音門檻見 `animation-audio-final-checks.log`，最終打包 `animation-audio-final-bundle.log`。既有14項型別錯誤，無新增。
- `qa/audio-level-audit.json`：所有本款 PCM 解碼、無削波；兩首 BGM 約 -18 LUFS，真峰值 <= -1 dBTP。僅代表音訊檔技術品質，不等於人工聽感定稿。
- 本機假 RGS 上跑過觸發、轉場、兩收集者收分、兩段升級、免費遊戲結算與回主場景。縮短驗收情境 900010／最高獎 900011 僅放 `build-playtest`，不是正式數學。音訊觀測器、假資料不進 `build/`。
- 最高獎已實機觀測兩款6秒 `win_max.wav` 完整播放與自然結束，記錄 `qa/audio-max-browser-log.json`。長金額縮至版面46%安全寬，標題改深墨色並避開上方主題圖；升級獎勵牌手機尺寸與位置也縮回卡片內。
- 實際瀏覽器播放／停止記錄在 `qa/audio-feature-browser-log.json`；高爾夫已觀測20次進洞與20次抵達加分。靜音按鈕驗收在高爾夫 `qa/audio-mute-browser-log.json`。GIF 為無聲畫面，不能當成音訊錄音。

## 2026-10-17 收尾與使用者追加

- 三格說明頁最高倍率：使用者要求數字必須在紙上且清晰。依本款原稿紙面單獨量測位置，改用深色實心Anton數字；手機第三格插圖加大、說明移到右側。入口 `src/components/FeatureIntro.svelte`。
- 購買按鈕文字回到可見牌面內；背景記分牌避開購買按鈕，窄螢幕隱藏背景記分牌。
- 免費遊戲進度圖示換成實際W，不再畫保齡球瓶；手機上方專注顯示主題收集進度，剩餘局數由下方介面呈現。
- 升級表演已移除保齡球與斜切紙牌：飛碟以光束吸起低獎牌並轉換乳牛，高爾夫以球洞／球旗與滾球完成替換；保留原book事件與計量規則。
- 本機驗收腳本 `design/prepare_local_review.py` 產生 `build-playtest/` 與 `build-replaytest/`，以少量既有book檢查呈現。兩者均不屬於正式數學包、不應上傳；`build/` 不注入mock。測試目錄已排除於型別檢查和Git追蹤。
- 最終建置 `pnpm preview:build` 已通過（exit 0）：資產、音效、引用、文案、型別門檻、mesh、Spine flow、收分路徑、Vite及Spine壓縮。最高倍率桌面／手機實機截圖在 `design/qa/intro_maxwin_*_final.jpg`。
- 完整檢查紀錄 `design/final-verification.log`。型別門檻沿用底版；目前既有14項型別錯誤，無新增，不等於零錯誤。
- 密集收分：以18顆P、2個W的獨立合成呈現案例900002驗證Turbo，兩組各44、合計88，結束後原盤面恢復，console無error。此案例不屬於正式數學；測試圖片 `design/qa/dense_turbo_motion.jpg`、`dense_turbo_final.jpg`。
- 收分動態驗收：`design/qa/golf_collection.gif`。舊回放截圖不代表本次最高倍率排版的最終畫面。

## 2026-10-16 正式製作（Codex）

使用者已核准兩張風格稿並指示開始製作；其後追加飛碟「太空船吸上去」與高爾夫特色收分動畫，兩款均以專業動畫完成度為目標。

- 正式獨立符號、低獎底牌、背景、角色與8張表情、開場三格、購買海報、UI與封面已製作並替換runtime。原稿、prompt及原runtime備份在 `design/source/putt/`。
- 低獎：旗桿、旗面、草皮、球與球座，程式排字保持清楚。
- 本款角色使用連續加權mesh，沒有沿用Strike切割片；動畫由 `design/build_putt_cast.py` 重建，表情換圖僅更動內臉，身體與外輪廓保持註冊。
- 兩款分別產生自己的47支音樂／音效；音樂母帶與正規化紀錄在 `design/source/putt/audio/`。動物聲為合成設計，非實錄。
- 專屬收分程式、虛擬時鐘、來源符號暫暗、多收集者、Turbo與逐顆抵達才加分已接入。詳見動畫需求單末節。
- 重建：`pnpm art:build`、`pnpm audio:build`；檢查及完整打包：`pnpm preview:build`。當次紀錄 `design/production-build.log`。
- 資產與前端正在遊戲內驗證；未宣稱上傳或送審完成。

## 2026-10-16 開案（Claude）

- 從 `StrikeMonkey保齡球館` 複製（Strike 的前端在 git 上是乾淨版本，含送審修正、BGM 修正、每手音效截斷、網格動態、觸頂數學）。Strike 的施工紀錄移到 `design/HANDOFF_from_Strike.md`，那裡寫的是保齡球版的歷史。
- game_id `PuttMonkey`、dev 埠 3040（storybook 6040）、launch.json `puttmonkey-dev`。數學在 `math-sdk/games/PuttMonkey迷你高爾夫`，junction `games/PuttMonkey`（別刪）。
- 已換：玩家可見文字（英中日）、W=高球猴 Golfer、P=高爾夫球 Golf Ball、S=金球旗 Golden Flag、買入 Birdie Round 100×／Hole in One 150×、擬聲字、介面配色、Logo 文字、背景螢幕欄名；保齡球專屬音效 cue 已改名（見音效需求單「轉場與 FG」）。
- 以下為複製當下的歷史；正式資產已依上方施工紀錄替換。原始需求單：`PUTT_美術需求單.md`、`PUTT_音效需求單.md`、`PUTT_動畫需求單.md`。
- `pnpm build` 通過（含全部守門腳本）。

## 還沒做

- 數學 books：只產了前端 config，**上傳前要跑** `run.py --books 100000 --threads 8`（約 12 分鐘），再跑 `pnpm check:claims`。
- 標題字型仍是 Bowlby One；換字型要重烘低分字母網格（Q／J）。
- `design/GAME_DESCRIPTION.md`、`design/cover/game_spec_en.txt`、`SPEC.md` 內文仍是 Strike 的說法，美術定案後改寫。
- 內部相容名稱 `BowlingScoreboards.svelte`（新版已替換視覺）、未使用的底版 `strikeWins.ts`、`FxBurst` 的 `'strike'` 分支等內部名稱未改，動畫需求單裡有對應的替換項目。

## 2026-10-17 高爾夫收分改為逐球推桿

- 使用者認為多球同時移動太亂；改成包含起球在內、任何時間最多一顆球移動的推桿佇列。獎值由小至大，最高獎值留最後。
- 第一桿建立動作，中段依球數加快，最後一球以1.32秒完成繞洞、洞邊兩次輕晃及下沉；旗幟在實際抵達時輕跳。移除交錯尾跡、抵達大圓環，縮小數字彈跳，收分擬聲牌只出現一次。
- 每顆球進洞才計入原book獎值；多收集者、Turbo及取消清理沿用。1–20球各佇列移動段無重疊，單位收集者移動排程低於7秒；Turbo及第二位收集者更快。
- `check_collection_motion.mjs` 增加排程互斥、快速與收尾路徑連續性，以及長盤面時間上限；檢查通過。型別／音效記錄 `putt-queue-checks.log`，建置 `putt-queue-build.log`。

- 實機驗收：一般速度2W／5P正確32×；手機390×844、Turbo、2W／18P正確88×、餘額1000−1+88=1087，瀏覽器錯誤0。一般速度無聲片段 `design/qa/putt-queue-normal.gif`；密集完成截圖 `design/qa/putt-queue-dense-turbo-final.jpg`。


## 2026-10-17 小白球與旗內低獎

- P獎圖改用內建imagegen生成的白色凹洞球，移除紅色粗帶與大面積空白徽章；原稿保留在 design/source/putt/symbols/p_white_v2.png，完整提示詞在 design/source/putt/prompts/symbol_p_white_v2.txt。舊原稿p.png保留。
- A／K／Q／J／10以原生字型排進三角旗面的安全範圍；gbL1..5一對一對應正確旗面，使用版本化檔名避免舊圖快取。
- 低獎改用puttFlags.ts完整旗子網格，字與旗面同步飄動；移除Symbol及BanditMeter重複字與旗底。小白球獎值置中並加細白描邊。逐球收分排程保持原設定。
- 驗證：preview:build全套檢查通過（49音效、全部網格與收分動作檢查、型別維持既有14項）；實機球面及倍率見 design/qa/white-ball-flags-prizes.jpg，五種旗面見 white-ball-flags-desktop.jpg。

## 2026-10-18 使用者五項（Claude）

- **過場不丟東西**：`TransitionAnimation.svelte` 拿掉丟出的金旗與 `mascotThrow`（LEAD 0，球直接滾入；蓋住時間改 IN+80）。Mascot 的 throwit 處理仍在但沒人觸發。
- **HA 對齊笑聲**：`Mascot.svelte` 的 HA 只在 `animationName === 'chestbeat'` 時畫；任何切走（大獎 cheer 蓋掉、動畫播完回 idle、FG 換角色）都會停掉字幕時鐘；已在笑時再觸發不再重啟時鐘（Spine 同名動畫不會重播，舊版會讓字幕跑在臉前面）。HA 壽命 420→360ms，最後一聲在 settle 臉之前消失。原 bug：collect 觸發笑＋同一手大獎 cheer → 臉已停但 HA 還在跳。
- **獎圖網格加強**：`meshWin/puttWins.ts` 改用本檔 `strongLeap`（蹲更深、上升拉長、頂點放大 9%、落地重壓扁＋落地後小搖），跳高 14–22→24–32；整體旋轉（不會撕網格）各加大一倍左右；關節表上限照 `--limits` 實測調整（H1 帆 8、H2 鼻 10／顎 11、H3 球桿 14、W 毛球 17、S 旗尖 15）。S 旗尖再大會在旗尖折到 <50%，已退回 13°。`check_mesh_wins` 通過。
- **FG 牌子重做**：新 `design/build_putt_fg_sign.py`（已接進 `art:build`，在 build_putt_art 之後）。fg_intro／fg_total 改成 Buy Bonus 明信片卡的橫式版：上方是球場風景（開場用夕陽 FG 背景、結算用白天背景）、下方是卡片原畫的紙面（左右角草叢 1:1，中段拉長）、墨框照卡片實測。角落小圖拿掉，decor 圖寫成空白並重跑 `make_decor_meshes.py`（只有 FG 兩塊變 0 個）。FreeSpinAnimation 的 PAPER 改成 x200–1400／y452–950，標題改紅字墨邊（同 logo）。FG 計數牌也改成卡片紙＋卡片草皮表頭（`fg_counter.png`／`v8FgCounter`），拿掉紅色錯位印與平塗色帶。
- **升級動畫重做**：`BanditMeter.svelte` 改在明信片牌子上演：牌子落下回彈 → 低獎旗卡在風景草地上彈出 → 球童從右邊進場、後擺推桿 → 真的高爾夫球滾過草地（白色速度線）撞飛旗卡（翻滾飛出＋FxBurst＋框震）→ 獎球從上方落進空位、壓扁回彈、金色光芒在後面轉＋一圈金環 → 三段金旗 rung 點亮。結算：「+N SPINS」字圖落在獎球旁，拿掉紅色方塊印章。時間點與音效（roll／cup／ladder／stamp）完全照舊。
- `pnpm preview:build` 通過（`design/build_20261018_fg.log`，型別仍是既有 14 項）。**未上機**：升級動畫與 FG 牌子的版面位置只算過、沒在瀏覽器看過。（大獎牌匾見下一節）

## 2026-10-18 大獎牌匾重做（Claude）

- 新 `design/build_putt_win_plaques.py`（已接進 `art:build`，在 build_putt_fg_sign 之後；`board()` 改成可指定尺寸／比例／風景橫向範圍）。五級都是明信片：上方風景、下方卡片紙面，等級靠風景內容與外框印色往上爬，不再塞小圖：big 白天風車／米框、super 白天恐龍＋火山／米框紅線、mega 夕陽圍籬／紅框米線、epic 火山噴發／綠框金線、max 整片夕陽球場／金框墨線。
- decor 圖全部空白並重跑 make_decor_meshes（WIN_DECOR 全為 0）；Win.svelte 拿掉 PropMesh 迴圈。等級名放在風景與紙面交界（`SEAM_Y -0.057`），紅字墨邊、epic/max 金字；金額在紙面 `bh*0.22`。
- `pnpm preview:build` 通過（`design/build_20261018_winplaques.log`，型別仍 14 項）；未上機。

## 2026-10-18 細節（Claude）

- `art:build` 原本會跑 Codex 的 `build_putt_cast.py`，把人物 Spine 寫回舊版（6 拍笑、無露齒，HA 對齊會再壞掉）。已在後面接 `../../tools/build_cast_mesh.py Putt`；重跑後 monkey.json 雜湊與現有檔相同。Saucer 同樣修了。
- 升級動畫：球童 x .35W→.30W（直式畫面全寬時右緣會出框）、球起點跟著移、三段金旗往左收（-.29／-.12／.05W），避開球童與紙面左下草叢。

## 2026-10-18 工具列與 COURSE CARD（Claude）

- **COURSE CARD 移到 Buy Bonus 正下方**：`BowlingScoreboards.svelte` 改用 standard 主版面座標（與 bet bar 放 Buy Bonus 同一個 box：x=railWidth/2，牌底由 buyBonus* 主題鍵算出，下方留 14），並從 Background（模糊層）移到 Game.svelte 背景之後、盤面之前，字不再被背景模糊。空間不夠時縮小、比底部列頂端高 12；直式仍隱藏。
- **BALANCE／WIN／BET 上移**：`readoutOffsetY: -8`（同 Saucer）。
- **BET 右邊下箭頭 hover 反灰**：共用套件新增 `uiTheme.labelChevronHoverColor`（預設 undefined＝不變，UiLabel 只在 hovered 時換箭頭色）；本款設 0x67645c（步進鍵停用的灰）。
- Putt `preview:build` 通過（`design/build_20261018_bar.log`）；Saucer、JadeTeahouse `vite build` 通過；其他款未逐一建置（新鍵預設不生效）。未上機。

## 2026-10-18 笑聲對齊 10 拍 HA!（Claude）
- 笑臉動畫照 `laughTiming.json` 跑 10 拍（首拍 480ms、每 280ms、3650ms 收），舊 `putt/voice_laugh.wav` 太短（≤1.45s）且無分明音節，第三個 HA! 之後無聲張嘴。比照保齡球猴重做。
- `design/generate_laugh_voice.py`（從 StrikeMonkey 移植，原創共振峰合成，讀 laughTiming.json）：10 聲各對一拍，每聲個別拉平音量、音高中段最高，尾巴吸氣；3.73s。本款音色：明亮俐落的「哈」（基頻 275Hz、/a/、每聲 0.2s）。舊檔備份在 session scratchpad。改 laughTiming 後要重跑。接法未動；未上機聽過。

## 2026-10-19 笑聲與 Turbo（Claude）

- **笑聲換成 Diner 的錄音式笑聲並重新對齊**：原本是共振峰合成的 10 拍「HA」（3.7 秒、每 280ms 一聲，generate_laugh_voice.py），聽起來機械。改用 Diner 的 voice_laugh（`design/source/putt/audio/voice_laugh_recorded.wav`，由 `design/install_laugh_voice.py` 安裝，已接在 `audio:build` 最後）。從波形量到 5 聲 HA 的起音在 0／210／420／630／840ms、約 1150ms 收尾，`laughTiming.json` 改成 startMs 260、gapMs 210、beats 5、endMs 1500、`voiceDelayMs 260`（聲音在 chestbeat 開始 260ms 後才播，先吸一口氣）。人物 Spine 用 `build_cast_mesh.py Putt` 重建：張嘴露齒格在 0.26/0.47/0.68/0.89/1.10s，正好是 5 聲起音；動畫長 1.85s。HA 字幕同一份時間表，壽命改成 1.5 倍拍距。
- 共用工具 `wp/tools/build_cast_mesh.py`：起笑時間與身體抖動寬度、張嘴停留改成跟拍距走（`min(原值, 依拍距)`），Saucer 重建後 monkey.json 雜湊不變。
- **Turbo 改成只亮閃電**：`activeByIconOnly: ['turbo']`（同飛碟）——開啟時圓盤維持未開啟的綠色，閃電內部填滿奶油白；Turbo 2 前閃電的切口色改為綠盤色 0x3e7a45（print skin）。Autoplay 仍是藍色亮盤。
- `pnpm preview:build` 通過（`design/build_20261019_laugh_turbo.log`，型別 14 項同基準）；未上機。

## 2026-11-06 音效重做＋節拍同步（Claude）

使用者：「動態跟動畫跟音效節奏方面要更強」。盤點發現音效是最大弱點：舊 `generate_putt_audio.py` 把大部分 cue 都丟進同一個 fallback 分支（190Hz 木頭聲＋雜訊＋三個撥弦），警鈴、門、期待、計數、收集等十幾支**頻譜一模一樣**；停輪與撞擊 80% 以上能量在 400Hz 以下，手機喇叭等於沒聲；五軸停輪共用一個 `<audio>` 元件，後一軸會把前一軸切掉。

- **新產生器** `design/generate_putt_audio_v2.py`＋`design/putt_dsp.py`（純 numpy：模態合成、FFT 濾波、逐週期 Karplus-Strong、加法銅管、逐拍手合成的掌聲）。每支 cue 各自設計：推桿 tink、球落地 clack、空心球洞＋球在洞裡彈跳、草地滾動（週期雜訊、無縫）、會館鐘、銅管樂隊號角、群眾 ooh／掌聲、遠處鳥叫。全部 C 大調／C 五聲音階。響度改用「最響 100ms RMS」對齊＋軟限幅（打擊聲峰值因子高，舊的用峰值對齊會小 4dB）；需要被聽到的 cue 守門 ≥55% 能量在 400Hz 以上（腳本內建，不過就 exit 1）。舊檔備份在 `design/source/putt/audio/gen1_20261106/`。`audio:build` 已改成 v2＋install_laugh_voice（笑聲、voice_hup 不動）。
- **BGM 分軌**：base 120bpm、FG 140bpm，各 16 小節，各出 bed＋groove 兩支等長 MP3（`bgm_*_groove.mp3`）。Sound.svelte 在同一個 AudioContext 時間點啟動兩軌；groove 增益是自適應的：靜止 0.32（FG 0.62）、按 Spin／轉動／期待／收集／中獎／大獎牌時升到 1（τ 0.05s），全部結束後停 0.9s 再回落（τ 0.55s）。本機試玩殼量到兩軌同 `when`、解碼長度剛好 32.000s。
- **播放引擎**：一次性音效改 Web Audio buffer（mount 時全部解碼），POLY 名單可疊音（停輪、球、prize、scatter、win_wake…），其餘同名互切；每 cue 上限 6 聲部。靜音即時、每手淡出（SPIN_SCOPED）都涵蓋 voice。AudioContext 未 running 時走舊的 `<audio>` 路徑（避免解鎖瞬間佇列一起爆出）。
- **節拍時鐘** `src/game/musicClock.ts`：Sound 登記 BGM 起點與 bpm；`msToNextGrid`／`nextGridTime`／`secondsSinceBeat`／`barPhase`。沒有音樂時全部回「無格線」，呼叫端照舊時間走。
- **接上節拍的地方**：
  - 停輪五軸音高改 C D E G A（rate 1／1.1225／1.2599／1.4983／1.6818；原本 0.92–1.3 落在音和音之間）。prize 進袋 `coin_in` 也走五聲音階。
  - `winInfo` 先等到下一個十六分音符（≤125ms）才開始；WinWays 逐軸亮起間隔＝十六分音符（FG 140bpm 107ms；fast／turbo 為三十二分），每亮一軸播一個 `win_wake` 音符沿五聲音階往上。待機重播（utils.ts `replay: true`）不出聲。
  - 計數：`presentDuration ≥ 1s` 的金額滾動會起 `count_loop`（一小節 120bpm 木魚＋沙鈴），**依音樂的小節相位與速度起播**（FG 會 ×140/120），數完響 `count_end`；按掉／換手會停。金額字每拍一個 1→1.06 的脈衝（只動數字，牌匾不動）。
  - 期待鼓滾 `reel_tension` 也是一小節循環，同樣相位對齊。
- **動態**：停輪框震 0.1＋0.025×軸序（越後面越重）；S 落地框震隨個數增強（0.28→0.52）；W 落地 0.3。turbo 主遊戲照舊不震。
- 驗證：`pnpm build` 通過（`design/build_20261106_audio_rhythm.log`，型別 14 項同基準）。本機假 RGS（launch.json `puttplay`、port 4193、`build-playtest/` 加了 `qa_rhythm_probe.js`，不出貨）實際轉過：停輪五個音高與疊音、中獎五音約 125ms 間隔、groove 起落、大獎計數循環 offset 對齊小節、收尾鐘，console 無錯誤。瀏覽器窗格是隱藏狀態，rAF/計時被節流，**停輪間隔與牌匾 380ms 時點不能用那次量測判斷**。**沒有人耳聽過**：音色、混音比例、BGM 旋律好不好聽需要上機確認。

## 2026-11-22 審查評語：獎圖靜態／人物生硬／連線太簡單（Claude，照 Volt 做法）

- **人物（評語：待機／期待／中獎切換生硬、要 easing／交叉淡入／次級動作）**：共用 `wp/tools/build_cast_mesh.py` 新增 14 支動作（lookout、peek、weightShift、headBob、dance〔循環〕、stretch、nodOff、hopHop、wiggle、taDa、bow、sigh、shakeHead、anticipation〔循環〕）。單張圖網格關節空間小，幅度放在 root（以腳為支點傾身、跳、擠壓），軀幹晚 0.05s、頭晚 0.1s、配件再晚（錯時＝次級動作）；曲線改 `flow`（Catmull-Rom，中間鍵不死停）與 `hump2`（sin²，起訖速度 0）。產生器輸出的 30fps 鍵現在都帶 Catmull-Rom 貝茲曲線（循環在接縫處繞回）。每支動作仍由產生器的蒙皮檢查自動縮到不撕圖。
- **狀態機**（`src/components/Mascot.svelte`，照 Volt）：待機 9–16 秒抽一次待機變化（袋子抽、不連續重複），40 秒沒轉就換無聊動作（伸懶腰、打瞌睡）；中獎依金額分小／中／大三袋；期待＝peek→anticipation 循環，期待落空 70% 機率嘆氣或搖頭；大獎＝跳（或大笑）→ 計數期間 dance 循環 → 結束鞠躬；轉動開始偶爾 peek。`src/game/mascotMotion.ts` 依目標動作給混合時間（進打擊點 0.1s、回待機 0.38s）。**待機重播（replay）不再觸發反應**（Volt 當時的舊病：同一筆中獎每兩秒反應一次）。
- **連線（評語：太簡單）**：`src/game/winLight.ts`＋`src/components/WinLight.svelte`，用庫存 `wp/library/wins/ways` 的 Blender 光效（`static/assets/sprites/winWays/`）：中獎格背光（掛在 Board.svelte 的 WinScrim 後面＝壓暗的格子上、中獎獎圖下）、格到下一軸同符號格的光點導引、金額下的光痕。
- **獎圖（評語：Static symbols）**：H1–H4、W、S 改用 Blender 物件演出（`wp/tools/blender-fx/acts_putt_saucer.py`，render_acts.py 載入；中獎 36 格 1.5s、待機 24 格 1s，320px，win VIEW 1.5 可出格、idle 1.25）→ `static/assets/sprites/symbolActs/*_win.webp`／`*_idle.webp`，`src/components/SymbolFlipWin.svelte` 播放（完成走計時器、吃 Turbo／編舞速率、格間補間、畫中獎框）。`Symbol.svelte` 有圖集就用、沒有退回網格；落地、Scatter 期待、P、低獎仍是網格。
- 備份：`design/source/_before_20261122/`（四個骨架、Mascot、WinWays）。
- 驗證：`pnpm build` 全部守門通過（`design/build_20261122_motion.log`；型別錯誤數低於基準）、check_cast_flow／check_seams／check_reach 全過、獎圖逐格總表看過。Blender 一鍵重跑：`python wp/tools/blender-fx/build_putt_saucer_acts.py`。
- **未上機**：動作節奏、光效強度、出格大小需要上機看。
- 本款特有：高爾夫猴手部動作在 `design/swing/build_golfer_swing.mjs` 的 `library()`（推桿點地、轉推桿、單手揮、紳士鞠躬掃桿…，IK 解）；球童旗子在 `design/swing/build_caddie_flag.mjs` 的 WRIST。`design/polish_cast_motion.mjs` 不再從 idle 重做 anticipation（改用產生器的）。路線改細線（`drawWayPerformance.ts`），光效時間點掛在 `winChoreography` 的 focus／summary cue；中獎演出時間改讀 `SymbolFlipWin` 的 FLIP_HIT_MS。
- 獎圖演出：風車被風吹兩圈＋門口滾出高爾夫球彈跳；恐龍接球咀嚼再吐出；球袋球桿跳出再落回、毛巾慢半拍；檸檬水乾杯傾斜、檸檬片在杯緣轉、液面晃、氣泡、濺起再落回；W 脫帽致意、毛球彈、臉轉向玩家；S 旗子迎風、球掉到洞緣繞一圈進洞、旗桿抖。球用遊戲自己的 flag_ball.png。
- 重建順序：`python ../../tools/build_cast_mesh.py Putt` → `node design/swing/build_golfer_swing.mjs` → `node design/swing/build_caddie_flag.mjs`（build 會再跑 polish_cast_motion）。

### 同日第二輪（使用者：光太重、要圖案本身動作大、停輪每個圖案都要動、讀取頁照吸血鬼）
- **獎圖幅度加大**：acts_putt_saucer.py 的共用抬升 DEP/SCL 加大（最高 0.48、放大 1.18）、所有傾轉 ×1.4（ROT_GAIN）；待機小戲每張加一個小跳（IDLE_DEP/IDLE_SCL）並加大招牌動作（風車轉半圈、恐龍連咬兩下、球桿跳高、檸檬片轉一圈、帽子掀一下、天線彈…）。用 `python wp/tools/blender-fx/build_putt_saucer_acts.py <暫存資料夾>` 重算。
- **停輪反應**：Symbol.svelte 在格子從 land 回到 static 時立刻播該格的待機小戲（高獎用 Blender idle、其他用網格 idle），每列晚 55ms 像漣漪；有中獎就由中獎演出接手。
- **讀取頁照 FangFrenzy**：`LoadingPoster.svelte`（背景＋`game/loadingVeil.ts` 暈影，取代米白薄霧；主遊戲人物 `static/assets/sprites/<款>Loading/poster_hero.webp`＝cast mg normalized.png 加印刷錯版影子，站右側淡入上升＋呼吸）、`LoadingGauge.svelte`（主題讀取計，用獎圖自己的精靈圖）、`LoadingScreen.svelte`（字標、規格行、讀取計、提示輪播；讀完仍是 FeatureIntro → PressToContinue → 原本的轉場）。
- 本款：亮光只留金額下的淡光痕（strength 0.55），背光與光點都拿掉（Board.svelte 的 under 層已移除），路線靠滾動的球。海報背景疊 BgMotion（風車葉片轉動）。讀取計＝球沿果嶺滾進洞、旗子飄，滿格掉進洞。人物站 0.77W。舊 LoadingScreen 沒有完整備份（覆寫前只讀過去掉註解的版本：米白薄霧＋字標＋細讀取條＋FeatureIntro＋PressToContinue＋TransitionAnimation）。

### 同日第三輪（使用者：高爾夫的揮桿不見了、人物動作再頻繁一點）
- 推桿不見的原因：收集時 bookEvent 先觸發大笑（chestbeat，LOCKED），緊接著 BanditCollect 的 mascotCollect 想播推桿（cheer）被鎖擋掉；一般中獎袋裡也沒有推桿。修：mascotCollect 強制播推桿（收集本來就是他把球推進腳下球洞）；cheer 加進中、大獎反應袋（各兩份），待機袋也加兩次「練習推桿」。
- 頻率（兩款）：待機變化 9–16s → 4–8s（FG 下限 2.8s、隨計量表升級更短）、無聊門檻 40s → 30s、轉動開始 peek 機率 0.2 → 0.4（閒置 3.5s 後）、FG 中獎反應門檻 2× → 1×、間隔 8s → 4s。飛碟 cheer（遙控器叫飛碟）加進大獎袋。
- pnpm build 兩款通過（design/build_20261122_pass3.log）；未上機。

### 同日第四輪（使用者：還是沒看到人物動作）
- **根因**：Mascot.svelte「換角色時重設待機」的 `$effect` 裡呼叫 `play('idle')`，而 play() 會讀 `animationName`（鎖定檢查）和 gameType → 變成這個 effect 的依賴；人物每開始一個動作，effect 就重跑把他拉回 idle，所以畫面上從來沒動過（守門腳本全綠）。修：`cast.key; untrack(() => play('idle'))`；期待的 effect 也只讓 `watching()` 當依賴。兩款都修。
- **實機驗證**（本機假 RGS 試玩殼 build-playtest，`design/prepare_local_review.py`；飛碟新增 launch.json `saucerplay` port 4197）：在頁面記錄人物 Spine 軌道名稱——高爾夫 idle→cheer（練習推桿）→idle→lookout→weightShift→peek（轉動開始）→nod（中獎）；飛碟 weightShift→alert→peek→chestbeat（收集）。停輪那 3 秒內同時最多約 9 格 Blender 小戲＋11 格網格小戲在播（停輪反應有作用）。

### 同日第五輪（使用者：人物動作幅度再大一點，但不能破圖）
- **只放大不會撕圖的部分**：build_cast_mesh.py 新動作＋nod/glance/alert/flinch 的 root 傾身／位移／跳 ×1.7（spec 可設 root_gain）、頭 ×1.35（head_gain，仍夾在量到的上限內）；軀幹、手臂、root 擠壓不放大（那些會剪開切件關節）。朝盤面傾的 lookout／peek／bow 用較小底數，讓 check_reach 不越框。
- **破圖檢查加嚴**：產生器的蒙皮檢查原本只看實色三角形，audit_rig 抓到高爾夫猴頭部輪廓（含透明區）有 7–12 個翻面 → 產生器改成**所有三角形不得翻面**（實色的仍要 0.58–1.5），頭部上限自動收到不翻面（高爾夫猴往盤面 2°）。golfer 腳本寫死的推桿／比距離頭部角度壓到 2.6°；球童 signal 前臂 ×0.4（原本 33 個翻面，改前就有）；taDa 配件甩動收小（球童尾巴毛巾拉開到 167%）；飛碟 taDa 拿掉軀幹轉動、艦長 throwit 前臂預備 14°→8°（縫隙）。
- 高爾夫猴手部 IK 加 `ride`：library 動作的手跟著 root 傾身走，不會黏在原位。
- 結果：兩款 audit_rig 翻面 0、check_cast_flow 全過、飛碟 check_seams 0／check_reach 無越框、離線逐格圖目視無撕裂；pnpm build 兩款通過（design/build_20261122_pass5.log）。

### 同日第六輪（使用者：手臂重新分層切件，讓手勢可以做大；只做高爾夫）
- **重切**（`design/swing/cut_golfer_arms.py`，舊零件與舊腳本備份在 design/source/_before_20261122/swing_cut/）：前臂兩端原本的「關節蓋」是從原圖挖一塊圓（手肘帶到上臂的毛、手腕帶到一片手掌橘色），大角度彎曲會凸出。改成前臂只留自己的像素，兩端各補一個合成圓頭：大小＝前臂該處截面、內容＝前臂的毛沿切線**鏡射**（筆觸和輪廓繞過去）、補不到的用鄰近毛色長滿、手腕附近的皮色改毛色、外圈 3px 上墨；前臂切線不再畫墨線。手腕圓頭 +5.5px 墊在手的羽化邊下。肩膀靠身體已補畫的襯衫肩，舉到過頭也不露縫。
- **大手勢**（`build_golfer_swing.mjs`，IK 解、身體在腳本裡寫）：victory（雙手高舉、推桿從身體這側甩成直立像旗子、跳兩下）、fistPump（右手舉過頭揮兩下）、wave（揮手）、shrugBig（攤手聳肩）。新 clip 不經產生器，腳本會自己建動畫。
- **狀態機**：進場 1.4s 揮手；待機袋加 wave；中獎 fistPump／cheer；大中獎 victory；大獎 big/super 改 victory、mega 以上仍大笑；落空 shrugBig。球童沒有這四支 → play() 自動換成他的 cheer／hopHop／headBob／sigh。
- 驗證：kit 平滑度 4 支都 100、check_cast_flow 全過、audit_rig 兩隻 0（含關節角度）、離線逐格放大目視肩肘腕無縫；試玩殼記錄到進場 wave。pnpm build 通過（design/build_20261122_pass6.log）。

### 同日第七輪（使用者：不要讓人物手抬起來，會破圖；推桿要常出現）
- 四個舉手手勢（victory／fistPump／wave／shrugBig）不再建進骨架（函式留在腳本當參考）。library 動作的手一律經 `clampHands`：最多上抬／外擺 8px、手轉 ≤10°；dance 的右手幅度直接改小，避免硬夾產生折點。前臂鏡射圓頭保留。
- 推桿（cheer）加重：待機袋 3/8、小獎 2/5、中獎 3/5、大中獎 2/4、Big/Super 大獎＝推桿、進場 1.4s 先推一桿。
- check_cast_flow 全過、audit_rig 0；pnpm build 通過（design/build_20261122_pass7.log）。

## 2026-12-04 審查 "The main character is breaking mid-animations"（Claude）
- 逐支動作 audit_rig 0、表情圖只差臉部；**根因是打斷**：推桿雙手合握時手臂接近打直（IK 敏感點），0.1–0.14s 的快速混合讓手部目標每幀移 26px、前臂一幀轉 29°、推桿頭一幀甩 ~200px。
- 已改（未 build、未上機）：`src/game/mascotMotion.ts` 加 MIX_OUT_OF（離開 cheer/throwit 0.5s、hopHop/taDa/nodOff 0.3s），打擊類進場混合 0.08–0.14 → 0.12–0.22；`Mascot.svelte` play() 用實際顯示中的 clip（shown）算混合、大獎推桿遇到手上動作改排隊（queue）等做完再接。備份 `design/source/_before_20261204/`。
- 新檢查 `design/swing/check_pops.mjs`（每幀加速度、模擬所有切換）、`mix_frames.mjs`（切換逐格圖）。剩下的標記多是線性交叉淡入的速度突變；IK softness 加大更糟。
- 使用者選**全身逐格**（12-05 完成）：
  - 高爾夫猴（MG）不再用 Spine 播：`design/frames/bake_golfer_frames.mjs` 用遊戲同一個 spine-core 逐格擺姿勢（12fps，track 0），`render_golfer_frames.py` 2 倍超取樣算繪、0.6 倍出圖（webp q72），`pack_golfer_frames.py` 複製到 `static/assets/sprites/golferFrames/`（37 張圖集、609 幀、21.7MB）並寫 `src/game/golferFrames.json`。一鍵重跑 `design/frames/rebuild.sh`（改過骨架就要跑；JSON 存骨架 sha1，過期 build 會擋）。
  - 播放規則 `src/game/golferPlayer.ts`：一次性動作只在離休息姿勢 ≤12 單位的格（或最後一格）交接，被打斷時 3 倍速跑到那格；idle 也等接近休息格；anticipation／dance 偏離休息姿勢，進出用烘好的過渡格（in 3–4 格、每 4 格一個 out 過渡 6 格）。交接時 90ms 淡出上一格。
  - `src/components/GolferFrames.svelte`：按需載入圖集（idle 常駐＋最多 4 張），2.5 秒後逐張預抓進 HTTP 快取；Mascot 的 gbBandit 分支改用它，FG 球童仍是 Spine。大笑的語音＋HA! 改在逐格真的開始大笑時才觸發。assets.ts 拿掉 gbBandit 的 Spine 預載（骨架留在 static 當烘焙來源）。
  - 守門 `design/frames/check_golfer_player.mjs`（已接 build）：每支動作在每一格被打斷 → 0 次不乾淨交接，最長等 1.2s。
  - 代價：build 68→89MB；收集推桿若碰上進行中的動作最多晚約 0.9s 才揮桿。**未上機**。

## 2026-12-05 獎圖手繪逐格（像 Tunnel Teller，動作加大）— 已接進遊戲、build 過、未上機
- 使用者：「獎圖動態也用逐格做大一點，像 tunnel 那樣」。做法照 frame-animation skill「圖騰也可以用」（Pickle 版面：去背物件、一張 4 格、第 1、8 張＝現有圖）。
- 生圖單：`design/圖騰逐格_20261205/`（`build_order.py` 產生 ref-*.png、14 份提示詞、`MESSAGE_to_codex.txt`）。七張：H1 風車壓扁拉長＋葉片甩半圈、H2 恐龍仰頭大咬、H3 球袋跳＋三支球桿噴高扇開、H4 檸檬水濺起皇冠＋冰塊/檸檬片飛起、W 脫帽露齒笑、S 一桿進洞＋旗子跳出、P 球壓扁彈跳（正面空白留給倍數）。
- 收圖後：寫 `process.py` 呼叫 skill 的 `scripts/symbol_frames.py`（對位、不動部位用原圖、殘影檢查）→ 圖集 → 遊戲端照 Tunnel `symbolFrameAct.ts`（停格表 [90,80,90,140,140,90,80,90]ms、落地 2 倍速、中獎全長、等待保護 actsRemainingMs）取代現在的 Blender 演出（SymbolFlipWin）。
- 已完成（12-05）：
  - `process.py`：七款對位。H1–H4、S 用不動部位對位（底座／袋底／罐底／草皮洞）；P（整顆球在動）與 W（徽章壓扁）沒有固定部位，改用「同一張生圖上的位置」：每張的休息格對到原圖，其餘三格沿用同比例與垂直位置。P 的生圖是奶油色＋紅藍套色偏移，轉中性灰並對齊原圖亮度。畫布 MARGIN 160（動作會衝出方格）。選用 H1 b、H2 a、H3 b、H4 a、W b、S b、P b（P 生成檔 a 版對不上）。中間檔在 D:/stake-tmp/symframes/work。
  - `export_game_frames.py` → `static/assets/sprites/symbolFrames/<code>.webp`（6 格 3×2，384 空間，共 0.85 MB）＋ `src/game/symbolFrames.json`（每款偏移；P 另有每格球心/縮放給 SackBadge，倍數數字跟著球跳；P 每格水平置中）。
  - 遊戲端：`src/game/symbolFrameAct.ts`＋`src/components/SymbolFrameAct.svelte`。Symbol.svelte 優先順序：逐格 > Blender > 網格。落地 2 倍速（400ms，取代網格落地，oncomplete 交回輪軸）；待機（idle director）全長；落地後的漣漪待機對逐格款跳過（不重複演）；中獎在第 3 格等 beat，第 4 格（最大張）落在 beat 上，WinWays actor 回報 durationMs 960 / hitMs 260。S 的期待抖動仍是網格。
  - 舊 Blender 演出圖（symbolActs，4.1 MB）移到 `design/source/_before_20261205/symbolActs`，assets.ts 改登錄 symFrame*；SymbolFlipWin 留著當備援（沒資產就不走）。注意：重跑 `wp/tools/blender-fx/build_putt_saucer_acts.py` 會把 symbolActs 寫回來。
  - 已知取捨：落地／待機在盤面內（有遮罩），最上排往上衝的部分（H3 球桿、H4 水花、P 彈高）會被盤面頂端裁掉；中獎在無遮罩前景不受影響。build 86 MB（−4.1 +0.85）。


## 2026-12-05 高爾夫猴逐格閃爍修正 — build 過、未上機
- 使用者：看人物動作有時會閃爍。三個原因，都修了：
  1. 換動作時的 90ms 溶接把新格也做半透明淡入，疊在淡出的舊格上 → 整個人半透明一下（背景透出來）。改成新格不透明、舊格只在底下淡出（GolferFrames.svelte）。
  2. 圖集 webp 品質 72、每格位置不在 16px 區塊上 → 每格壓縮雜訊不同，不動的地方也在閃。格子補到 16 的倍數＋品質 85（render_golfer_frames.py）。待機幀間雜訊 10.8→4.1（p99 38→17）。
  3. 烘圖取樣由最近點改雙線性（細格紋不再跳動）。
  另外：舊格來源的圖集不會在淡出中被釋放；釋放中的圖集要等釋放完才重新載入。
- 圖集 21.7→26.6 MB，build 86→90 MB。
