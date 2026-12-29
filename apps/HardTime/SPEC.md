# Hard Time — spec

Prison-themed reskin of **Capo Nostra**, started 2026-09-14. The narrative is the
sequel: the boss goes inside. That is why the cast is one figure with the same
body as Capo Nostra's boss and only the costume changes — the mesh rig's
daylight-under-the-arms margin is already proven on that silhouette and does not
need re-deriving.

This is **not** a pure reskin. The multiplier core is redesigned. Everything in
"Changed" below was confirmed with the user before any code was touched.

## 選角：三位囚犯（2026-12-20／21 三輪問答完成，第一輪 Stone 回「對」；12-23 人物、選角畫面、連線出手、兩個新模式的數學全部做完接進遊戲，還沒打包）

起因：協作者的 Hero Squad 英雄小隊（`origin/wip/20261129-wp-updates` 的 `apps/HeroSquad英雄小隊`）開場三選一、**只換外觀**。Stone 12-20 要在 Hard Time 做選角，但走另一條路：**每位囚犯是自己的下注模式、自己的數學**。這一節取代下面表格的「Bet modes 4 個」與「RTP spread 0.5%」兩行。

### Stone 12-20 的決定（逐題問答）

| # | 問題 | 決定 |
|---|---|---|
| 1 | 選哪一邊 | **MG 囚犯三選一，FG 典獄長不變**。MG、FG 兩個不同人（house-rules B1）照舊成立 |
| 2 | 換什麼 | **每位囚犯一套數學**（不是只換外觀） |
| 3 | 幾位 | **三位**：現在的抱胸囚犯＋新做兩位 |
| 4 | 購買 | **共用一套**（100／300／600×，FG 是典獄長的場，跟選誰無關）→ 共 6 個模式 |
| 5 | 怎麼分 | **探照燈多而小／少而大**：穩健的那位探照燈常出、倍數小；暴力的那位少出、倍數大。最高贏分三位都是 12,000× |
| 6 | 起伏 | 主遊戲標準差約 **17／21／26**（12-21 第三輪 #18 從 17／30／48 改小；12-20 先答 13，第二輪改成沿用現有數學 ≈ 17）。穩健那位沿用已發布數學、不重跑，A8（20–50）只管新做或重跑的主遊戲，所以不算違反；中等、暴力兩套新做的在 20–50 內 |

### 官方條件（2026-12-20 合規查核引用 studio.engine.io 文件；評審清單頁要登入，用的是本機 08-17 抄錄）

- 沒有規定禁止「好幾個 1.0× 模式」，官方文字寫的是「every 1.0× mode」。**但我們沒有任何一款送過這種做法，評審有裁量權。**
- 每個模式 RTP 96.0–96.7%，彼此可以不同。照 house-rules A1：三個囚犯模式在 96.00–96.10 的低端，三檔購買略高。
- 每個 1.0× 模式標準差 ≥ 0.6；任一模式標準差超過 60（非關鍵限制），**整款**用較低的下注上限。暴力那位目標 26（#18），離 60 很遠。
- 最高贏分要「實際打得到」（通常比一千萬分之一常見）。穩健那位沿用已發布數學，實測約每 786 萬手一次，已過；新做的兩位也要量。
- 規則頁要寫每個模式的價格、RTP、最高贏分；模式名稱在遊戲、重播、數學檔一致；最多 20 個模式，名稱 ≤32 字元、只用英數 `-` `_`、不分大小寫不可重複。
- **模式核准後不能再加**（合規查核的說法，**未附原文**；照它做是比較保險的一邊）：要在 Hard Time 第一次送審前做完。

### 前端要做的（推薦做法，待確認）

- 選角卡照 Hero Squad 的 `HeroPickCards.svelte` 做法（第一次進遊戲、讀取後出現；下注列「換囚犯」鈕與點盤邊人物再開；重播不開），但卡上要寫**每位的 RTP、最高贏分、起伏標籤**，不要讓玩家以為只是換外觀。
- 選定＝`stateBet.activeBetModeKey` 換成那位的模式，一直保持。共用套件在買完之後把模式改回 `'BASE'` 的四處（`utils-xstate/createIntermediateMachineBet.ts:11`、`components-ui-pixi/ButtonBetProvider.svelte:63`、`ButtonBuyBonus.svelte:58`、`components-ui-html/AutoSpinsStartButton.svelte:36`）要改成「回到選的那位」，**做成 opt-in**，其他款（含已上線的）行為不變。Hard Time 自己也有：`MummyBar.svelte:317／353` 改回 BASE；`bookEventHandlerMap.ts:97` 用「不是 BASE＝買的局」判斷、`Sound.svelte:631` 用「不是 BASE」挑音樂、`ReplayIntro.svelte:77`、`betModeMeta.ts:89／97`——三個囚犯模式都要算「主遊戲」，不能被當成購買。
- 續玩與重播從 `round.mode` 還原是哪位囚犯；社交模式的模式顯示名不能有 bet／buy／pay 字。
- 推薦三位共用同一張賠率表，只差探照燈的出現率、倍數梯度與輪帶，賠率表頁就不用分三張。
- 抱胸老大（穩健）的模式名沿用 `base`（官方慣例最便宜模式叫 base；也避開工具寫死 `base` 的風險）；新兩位各自一個新模式名（英數，社交模式顯示名不帶 bet／buy／pay）。

### Stone 12-20 第二輪決定（逐題問答，附圖：`research/英雄小隊選角參考/`）

| # | 問題 | 決定 |
|---|---|---|
| 7 | 現在的抱胸囚犯當哪位 | **穩健那位，數學不動**：已發布 math v3 的 `base`（RTP 96.05%、標準差 16.95、12,000× 約每 786 萬手一次）直接當他的模式。只新做兩個 1.0× 主遊戲模式；三檔購買也不動 |
| 8 | 新兩位是誰 | **中等＝越獄技師**（瘦高、眼鏡、握湯匙挖洞，精打細算）、**暴力＝刺青拳手**（光頭、滿身刺青、纏手布，一拳定勝負）。都是成年男性。暫名 THE BOSS／THE DIGGER／THE BRUISER（正式名稱要過 house-rules G7） |
| 9 | 新角色製程 | **新兩位用 spine-motion-kit**：拳手套 main 的「面向右側面拳擊架式」模板（遊戲裡站盤面右側，要鏡像成面向盤面）、技師套 stand34 正面 3/4 站姿（`~/tools/spine-generator-ss`，能換手圖拿湯匙）。老大的 v6 不動。Hard Time 的 `SpineCastFigure` 讀 Spine 4.3、網格和一般圖片都支援，kit 輸出**應該**能直接接，還沒實際試 |
| 10 | 選角畫面 | **A 三張卡並排**（直式改上下三列）：每張寫名字、起伏標籤（LOW／MEDIUM／HIGH＋三點）、RTP、MAX WIN 12,000×、探照燈特性；下方一行「每轉價格相同、可隨時從下注列換人」；START 鈕 |

### 老大的基準（2026-12-21 從已發布 `upload/HardTime/math` 的 base 書＋權重表量的）

探照燈：**26.15% 的手有（約每 3.8 手）**，有燈的手 67% 有派彩；一次幾盞 1 盞 79.5%／2 盞 17.5%／3 盞 2.8%／4 盞 0.2%。倍數 ×1 54.7%／×2 26.2%／×3 9.2%／×5 8.2%／×10 1.5%／×25 0.2%，平均 ×1.96（設定檔 `base_mult = {1:500, 2:280, 3:130, 5:60, 10:25, 25:5}`）。有燈的手撐起主遊戲 96.05 點裡的 55.3 點；FG 約每 216 手一次、佔 RTP 39.1%。中獎率 28.3%、中獎時中位 0.4×、p90 1.0×、p99 96.8×；≥100× 每 385 手、≥1,000× 每 20,646 手、12,000× 每 786 萬手。量法：`zstd -dc books_base.jsonl.zst` 逐行配 `lookUpTable_base_0.csv` 權重，只數 FG 之前的 `searchlight` 事件。

**變異拆解（決定 #18 的依據）**：E[x²] 288.4（SD 16.95）＝FG 的手 237.1（82%，頻率 0.46%、RTP 37.5 點、依 RTP 加權的平均贏分 631×）＋有燈沒 FG 的手 51.2（18%，RTP 54.4 點、加權平均 94×）＋其他 0.1。三位 FG 一樣時 237 固定，新兩位只能從有燈的手加：照倍數梯的 E[m²]/E[m] 粗估（老大 3.7、技師 11.6、拳手約 26–30）技師約 20、拳手約 24；要到 48，主遊戲得有約 19 點 RTP 來自上限級的贏分（12,000× 約每 6 萬手）。這是粗估，數學跑完以實測為準。沒有 FG 的手最大一筆 11,224×；≥1,000× 每 70 萬手。

### Stone 12-21 第三輪決定（逐題問答，轉輪附預覽頁 `research/英雄小隊選角參考/轉輪效果第一版/preview.html`）

| # | 問題 | 決定 |
|---|---|---|
| 11 | 技師的探照燈 | **少一點、倍數大一級**：約每 6 手；倍數 ×1 35／×2 28／×3 15／×5 12／×10 7／×25 2.5／×50 0.5（%），平均約 ×3.5；中獎率約 22%。是設計目標，數學跑完調到標準差約 21（#18） |
| 12 | 拳手的探照燈 | **很少、倍數到 ×100**，#18 再加一點 ×250：約每 10 手；初稿 ×1 18／×2 24／×3 18／×5 17／×10 12.5／×25 7／×50 2.5／×100 0.7／×250 0.3（%）；中獎率約 17%。調到標準差約 26（#18） |
| 13 | RTP、上限、FG | **全部一樣，只差探照燈**：三位 RTP 都 96.05%、上限都 12,000×；自然觸發 FG 的觸發率和內容三位相同（典獄長）。三檔購買 96.06／96.07／96.09%（設定檔目標值，沒重量）不動，仍高於三位（A1） |
| 14 | 連線演出 | **每位自己的東西沿線飛**：老大彈菸頭、技師甩湯匙、拳手打出拳風，帶拖影；每個中獎格閃一下、打一聲，一格比一格高（照 Hero Squad 的 `line_hit_<英雄>` 走音階、領頭線到底打 `line_end`）。要做三組小特效＋六支音效（每位命中＋到底），寫進新兩位的需求單 |
| 15 | 動作表 | **七個**：待機（含眨眼）、小獎、大獎、進 FG、探照燈落下、**選角進場**、**連線出手**（出手那一格對齊沿線飛的東西起飛，像 Hero Squad 把出手格時間寫進狀態、投射物等那一刻）。老大補後兩個，只調動作（`design/cast_v6/motions.py`），不重畫 |
| 16 | 選角時機 | **第一次進來選，之後記住**：第一次跳三張卡；之後直接用上次的人，下注列有「換囚犯」鈕（轉動中不能換）。續玩／重播以 `round.mode` 為準，不看本機記憶 |
| 17 | 轉輪 | **整套接「轉輪效果第一版」，光柱用探照燈的冷白光**（見下一節） |
| 18 | 起伏目標（量出衝突後再問） | **接受小一點的差距：約 17／21／26**。FG 維持三位一樣、只差探照燈；新兩套仍在 A8 的 20–50。原因見上面「老大的基準」的變異拆解：FG 一樣的話 FG 那份固定，30／48 只能靠主遊戲常打到接近上限 |
| 19 | 連線出手 vs 小獎點頭 | **出手取代點頭，一手丟一次**：第一條線起飛那一格角色丟出去，後面的線由特效自己飛；Turbo 兩倍速、等出手最多 0.3 秒；大獎、進 FG 照舊。點頭留給「探照燈亮了但沒中」這類小場合 |

動作內容初稿（需求單時再細修）：

| 動作 | 老大（現有 v6） | 技師 | 拳手 |
|---|---|---|---|
| 待機＋眨眼 | 抱胸呼吸 | 推眼鏡、指間轉湯匙 | 輕跳、晃肩 |
| 小獎 | 點頭 `nod` | 湯匙敲掌心 | 搖拳 |
| 大獎 | 偷笑 `chuckle` | 舉湯匙得意 | 雙拳敲胸 |
| 進 FG | 歡呼 `celebrate` | 往下挖兩下 | 大吼舉拳 |
| 探照燈落下 | 轉頭看 `look` | 躲一下偷看 | 抬眉振頭 |
| 選角進場 | 要補 | 翻湯匙接住 | 揮空拳三下 |
| 連線出手 | 要補：彈菸頭 | 甩湯匙 | 打出拳風 |

### 轉輪效果第一版（Reel FX v1）要怎麼接

來源：協作者的 `origin/wip/20261129-wp-updates`，`tools/reel-fx-v1/`（README、`preview.html`、`reelFxV1.ts`），節奏抄 Pupool Play《Silver Ricochet》；共用轉輪的三個**選用**參數 `reelStartRamp`、`reelStopSchedule`、`reelLandOvershoot` 在同一分支的 `packages/utils-slots`（`createReelForSpinning.svelte.ts`、`types.ts`、`sprayReelFx.ts`、`spinPush.svelte.ts`、`index.ts`；`components-pixi/SpinBoardLight.svelte`）。**這是 Reel FX v1 加上協作者的共用套件修改，不是 Hero Squad 自己的程式。**

| | Hard Time 現在 | 第一版 |
|---|---|---|
| 全速 | 每格約 33 ms（4.2×118/140 px/ms）；Turbo 約 24 ms | 每格 34 ms；Turbo 20 ms |
| 起轉 | 錯開 100 ms、backIn 滑一段 | 錯開 70 ms（Turbo 0）；速度用 back.in(1.25) 在 442 ms 內加上去，先往上回拉約 0.23 格 |
| 停輪 | 累積墊格，約 280 ms 一軸（`constants.ts` 註解寫的，Bananeon 節奏之後沒實測） | 拿到結果後 260＋235·i ms（Turbo 減半）；期待軸照舊用墊格 |
| 落地 | 彈 0.12 格、sineOut 回位 | 帶全速往下衝過頭（約 1.26 格）、停在 +0.06 格，170 ms 出、300 ms backOut 回位 |
| 按下 spin | 盤面沒反應 | 整個畫面 ×1.006、Logo ×1.0346（300 ms）；盤框白光 0.7（400 ms）；每軸光柱從中間往兩邊亮（0–720 ms），**顏色 12-21 改暖色鈉燈琥珀（冷白留給探照燈，§0）** |
| 按鈕 | — | 小方鈕按下 0.9（55 ms）放開回 1（155 ms、過衝 5%）；spin 鈕按住下沉約 3 px、spin↔stop 圖示 340 ms 交換（第三版 bar 的顏色回饋保留） |

動工前要先做的（2026-12-21 查到，都還沒做）：

1. **共用轉輪要手動合併**：我們 `wp/packages/utils-slots` 有一個**還沒提交**的 `keepCellsMounted`（12-13 從 Hairpin 移植、Hard Time v27 在用），和分支的第一版改到同幾個函式（`types.ts` 的 `SpinningReelCreateOptions`、`setSymbolsWithReelSymbols`、起轉那段）。分支的合併基準是 11-09。合完兩個都要是 opt-in——Capo、Turf 已上線，共用同一套件——然後重跑 `design/check_board_keyed.mjs`。不在選用參數裡的兩處（墊格 `symbolIndex < 0` 不落地、`land` 移到 `motion='stopped'` 之前）要確認對其他款沒影響。
2. **衝過頭會露出最上排上面約 1.26 格**：要對 Hard Time 的遮罩和 11-19「起轉黑格移植」的休息位墊格（`BoardBase` 邊緣裁切）看一遍，不能露出空白或黑格。
3. **現有的三組設定**：`landOnImpact: true`（衝擊那一刻壓扁）、期待軸（`reelSpinSpeedAnticipated`、墊格 ×3）、FG 的 Turbo（`SPIN_OPTIONS_FAST_FREEGAME`，一軸一軸停）都要跟第一版一起對過；Hero Squad 是「期待軸和 FG Turbo 只接落地，其他接整套」（它的 `stateGame.svelte.ts` 74–77 行）。
4. **工作區未提交的修改**：`stateGame.svelte.ts`、`BoardBase.svelte` 是 12-13 盤面鍵移植（v27 已發布、沒提交）；`WildColumns.svelte` 是 12-20 13:40 別人的重構（夾著 v29 的恢復修正）；`Searchlights`、`MummyBar`、`bookEventHandlerMap` 是 12-07 的。都已在發布版裡，改的時候在上面疊、不要還原；動手前看 HANDOFF 最上面、確認沒有別的工作階段正在改。
5. **老大的「連線出手」還沒看過做不做得到**：他是抱胸畫的（`fore_over`／`fore_under` 兩層前臂），彈菸頭要一隻手能伸出來。先看這兩層單獨的圖和最大伸展的算圖；手不夠用就要補畫，寫進需求單，不能只調動作。
6. 逐格升調命中音用每次播放的 `playbackRate`：`Sound.svelte` 的停輪音已經這樣做（Web Audio 路徑，389 行），所以每位一支命中音就夠，不用每個音階各一支。
7. 盤面倍數是文字（`WinLines.svelte` 的 `` `x${…}` ``），FG 的 wincap 梯度本來就有 ×50／×100，拳手的 ×100 應該不用新圖；接的時候還是看一眼探照燈倍數牌。
8. **不接**：Hero Squad 的「得分對拍音樂節拍」（`musicClock.ts`）它自己的交接寫未上機、未人耳試聽，Hard Time 的 BGM 速度和循環點也還沒量。逐格升調命中音（#14）不需要它。

### 轉輪效果第一版：已接（2026-12-21，已發布前端 v31；v30 同日先發）

**接法（照 Hero Squad 的分法）**：一般轉＝整套（起轉回拉、排程停輪、落地衝過頭、按 spin 的盤面推、盤框白光、光柱、Logo 呼吸）；期待軸和 FG Turbo 只接落地衝過頭（`SPIN_OPTIONS_ANTICIPATED_FX`、`SPIN_OPTIONS_FAST_FREEGAME_FX`）；落地閃光照 `!turbo || 最後一軸 || FG`、黏性 WILD 軸不閃。**光柱顏色：Stone 12-21 選暖色（鈉燈琥珀 `0xf2b661`，`constants.ts` 的 `SPIN_LIGHT_COLOR`）**——第三輪原選冷白，對照圖給他看並說明 ART_AUDIO_BRIEF §0（冷白是探照燈獨用的訊號色，光柱每一手都亮）後改選暖色；比較用的 `spinlight` 除錯參數已拿掉。

**共用套件**：`utils-slots` 手動合併（`createReelForSpinning.svelte.ts`、`types.ts` 只加選用欄位、`sprayReelFx.ts`、`spinPush.svelte.ts`、`index.ts` 匯出），我們未提交的 `keepCellsMounted` 保留；三個新參數沒給就走原本的路（Capo／Turf 都沒給；本款 `design/check_board_keyed.mjs` PASS）。分支的 `createReelForCascading` 不合（沒用到）；`components-pixi` 的 `SpinBoardLight`、`Button` 不改共用，光柱複製到本款 `src/components/SpinBoardLight.svelte`。

**按鈕手感**：`MummyBar.svelte` 的 spin／auto／turbo／buy／menu 按下 0.9（55 ms）、放開 155 ms 過衝回 1、往下沉；只縮美術、點擊範圍不動；空白鍵也會壓一下。**不適用**：spin↔stop 圖示交換（第三版 bar 沒有 stop 圖示，按下只變暗）；Jade 的 WebGPU 加色混合修正（`gpuAddBlend`）沒接，本款其他元件本來就用 `blendMode="add"`，一致。

**實測（無頭 Chrome，`design/qa/reelfx_1221/`）**：一般轉停輪 1172／1406／1656／1890／2123 ms（發布版 v29 是 1243…2043）；Turbo 495…979 ms（v29 611…1261）；FG Turbo 一軸一軸約 216 ms；吊輪第 4、5 軸 3.9 s、5.3 s 停；落地沒有空格（多出的上排是書自己的墊格）；直式各軸對齊；滑鼠按下有下沉。對照影片 `reelfx_before_after.mp4`（v29 對第一版**冷白**，給 Stone 選色用；出貨是暖色，見 `beam_warm_v31.jpg`；一般／Turbo／0.5 倍慢放）、光柱顏色對照 `beam_colour_compare.jpg`。

**修掉的問題：落地時 WILD 露出盤框**。落地會帶全速衝過頭約 1.26 格，而 W／S／SW 在衝擊那一刻就變 `land`、搬到沒有遮罩的上層，所以衝過頭那段帽子畫到盤框下面；衝過頭也會把藏在最上面那排（第 0 格、墊格）整格帶進盤面，那格的 WILD 一樣上上層，大一號的圖從上緣露出來。修法兩處，都在本款：
- `ReelSymbol.svelte`：只有看得到的四排（第 1–4 格）可以上上層；墊格本來就不得獎、不待機、不播落地動作（`Symbol` 的 `inView`），所以不會少任何演出。
- `SymbolWrap.svelte`：整格都在盤面內才上上層，跨邊緣時留在有遮罩的下層；停好時四排都在盤面內，得獎和落地動作照舊可以超出格子。

驗證（`design/qa/reelfx_1221/edge_guard.js`，`GUARD=1` 掛在 `fg_turbo.mjs`／`spin_capture.mjs` 上；除錯介面 `__HM_REELS__` 為此多給每格 `[列號, y]`）：每一格找上層裡、所在軸正在回彈的符號，(1) 是墊格、或 (2) 格子越過盤面上下緣 20 px 以上，就記一筆；另外每格記特殊符號的層與動作格號，換層那一刻格號往回跳就算「動作重播」。**沒修的對照版**：FG 一般／Turbo 越界 175／109 次、主遊戲探照燈／吊輪／滿燈書 3／7／6 次（最多 68 px）；**只修 `SymbolWrap` 的版本**：越界 0 次，但墊格 WILD 上上層 128 格（顧問點出、量到才改 `ReelSymbol`）。**兩處都修的版本**：FG（滿燈書一般／Turbo、買進 Turbo）與主遊戲三本書，越界 0、墊格上上層 0、換層 23–56 次、動作重播 0（換層前後格號只有相同或往前，例如 2→3、4→4）。FG 落地上緣與下緣逐格放大 `fg_wild_edges_fixed.jpg`：墊格 WILD 被盤框內緣切齊後退回去、最下排 WILD 停在框內。對照影片與光柱比較圖都是用兩處都修的版本重錄的。

**修掉的問題之二：落地壓扁動作重播（v30 有、v31 修）**。上面的修法讓第 3、4 排在衝過頭時離開上層又回來，每換一次層 `SymbolSprite` 就重新掛載；它的落地時鐘從掛載那一刻起算，所以壓扁、塵土疊圖和「落地→靜止」的交接都從頭再來一次（顧問點出；我原本的「動作重播」檢查只量逐格動作，那個本來就以格子為鍵，不會重播）。修法：`SymbolSprite.svelte` 的落地時鐘改用和逐格動作同一個格子物件當鍵（`Symbol` 傳 `landKey={actCell}`），重新掛載就接著原本的起點走；離開落地狀態時清掉。量法：`?hmdebug=1` 下 `window.__HM_LAND__` 記「新落地」與「接續」次數，每一次接續在 v30 都是一次重播——FG 滿燈書一般 271／123、Turbo 287／285、主遊戲兩手 62／19、吊輪 30／11；修後每次落地只有一個時鐘。暖色光柱實機截圖 `beam_warm_v31.jpg`（0.31 秒）。

共用轉輪裡唯一不在選用參數後面的是「列號小於 0 的格不落地」：列號小於 0 只會由 `removePaddingAndOvershoot`（給了 `reelLandOvershoot` 才跑）產生，其他地方列號都從 0 起算，所以沒給參數的 Capo／Turf 走不到這行。

### 選角畫面與連線出手：已接（2026-12-23，沒打包）

**選角畫面**（`src/components/ui/InmatePick.svelte`、`src/game/inmatePick.svelte.ts`、`src/game/inmates.ts`）：
- 三張卡並排，直式上下三列，第一次進來跳一次、之後記在這台裝置；存不了（無痕視窗）就只記這次。續玩和重播照那一局的模式顯示人物，重播不問。
- 每張卡：名字、起伏三點加標籤、RTP、最高贏分、一句探照燈特性。數字只從 `config.betModes` 讀。
- 下注列有換囚犯鈕（大頭照），轉動中、免費遊戲、自動旋轉中不能按；盤邊人物也能點。
- 起伏標籤 LOW 用藍色，不用綠色（本款不出現綠色，`check_ui_palette` 會擋）。
- 卡片圖由 `design/cast_v7/tools/pick_art.py` 從骨架用的同一份圖產生；人物圖有改就要重跑。

**連線出手**（`src/game/castThrow.ts`、`LineToken.svelte`、`LineHits.svelte`、`WinLines.svelte`、`castDirector.ts`）：
- 東西從手上飛到第一條線的第一格，再從左到右沿線走；每個中獎格閃一下、打一聲，一格比一格高，走完打到底音。
- 老大彈菸頭（出手 0.285 s；Stone 12-23 看過近看圖選「保留菸頭」）；拳手打出拳風（動作本身 0.342 s，遊戲裡加速到約 0.3 s）。
- 技師的湯匙會回來：出手 0.30 s、飛到盤面 0.20 s、沿線 0.54 s、飛回 0.13 s，約 1.18 s 接住。Turbo 全部減半。
- 一手丟一次，後面的線由特效自己飛。人物正在看探照燈時：反應剩最後 0.12 s 就等它做完，再把蓄力加快，出手還是在 0.3 s 內。36 局（三位 × 1／2／3 盞燈 × 一般／Turbo）量到 298–318 ms／147–183 ms。
- 看探照燈的反應不再排隊：已經在看時，再來一盞不重播。技師的偷看從 1.15 s 縮成 0.86 s，不然一般速度下 6 局有 6 局來不及丟。
- 大獎：人物照舊演大獎，東西自己從左邊進場沿線飛。免費遊戲和閒置重播沿用原本的亮光。
- 顏色只用骨白和火光；冷白留給探照燈。

### 兩個新模式的數學：已跑（2026-12-23，沒打包、沒上傳）

數學檔六個模式：`base`（老大，math v3 原封不動，八個檔逐位元組相同）、`digger`、`bruiser`、`bonus`、`bonus_hits`、`bonus_epic`。平台上仍是 math v3 四個模式。備份 `_upload_backups/20261223-hardtime-math-v3/`。

| | 老大 `base` | 技師 `digger` | 拳手 `bruiser` |
|---|---|---|---|
| RTP | 96.05% | 96.05% | 96.05% |
| 標準差 | 16.95 | 21.00 | 26.00 |
| 中獎率 | 28.3% | 22.1% | 17.0% |
| 有燈的手 | 每 3.9 手 | 每 6 手 | 每 10 手 |
| 燈的最高倍數（主遊戲） | ×25 | ×50 | ×250 |
| 進免費遊戲 | 每 216 手，占 RTP 37.5 點 | 同左 | 同左 |
| 12,000× | 每 786 萬手 | 同左 | 同左 |
| 不靠免費遊戲的最大一手 | 11,224× | 5,997× | 5,993× |
| 贏 ≥20× | 每 116 手 | 每 144 手 | 每 157 手 |
| 贏 ≥100× | 每 385 手 | 每 566 手 | 每 519 手 |
| 贏 ≥250× | 每 7,491 手 | 每 3,206 手 | 每 2,408 手 |
| 贏 ≥1,000× | 每 20,646 手 | 每 13,270 手 | 每 9,360 手 |
| 贏 ≥5,000× | 每 143 萬手 | 每 41 萬手 | 每 23 萬手 |

- **三位差在主遊戲的燈**；免費遊戲用老大那 4,038 手的同一批書、同一組權重，三位逐手相同（#13）。
- **100× 上下的獎老大反而多**；250× 以上才是拳手 > 技師 > 老大。原因是老大的 100× 多半來自很多盞小燈，新兩位的回報往上移到 250–6,000×。
- 起伏從哪裡來：老大 82% 在免費遊戲；技師免費遊戲 54%、2,500–6,000× 25%；拳手免費遊戲 35%、2,500–6,000× 41%。
- 新兩位不靠免費遊戲的手壓在 6,000× 以下（`INMATE_BASE_MAX`），12,000× 只從免費遊戲來，所以三位一樣常見。
- 大燈（25× 以上、單獨一盞）有一半的機會中獎，中了平均付燈倍數的 0.8 倍：×250 燈每 3,704 手一盞，中了平均 200×。
- 倍數上限 ×100 只管「加倍」（免費遊戲）；拳手的 ×250 是落地時就帶的。規則頁、開場卡、讀取畫面 16 種語言已改成 1×–250×。
- 做法：`run_inmates.py`（**不要用 `run.py`**，它會重跑四個已發布的模式）→ `design/build_inmates.py` 配權重 → `design/check_inmates.py` 量三位。改了書就要重跑 `sync_math_config.py`，它讀 `library/configs/inmates.json`（`check_inmates.py` 過了才會寫）。
- 檢查：`stakecli compliance` 六個模式 0 失敗 0 警告（2 星範圍）；`check_searchlight.py` 每一本書都過（第 6 條改成「加倍的上限」）；`check_math_bundle.py` 派彩差 0，並新增「前端有、數學檔沒有的模式」會擋；`check_rules_match_wins.mjs` 六個模式各兩萬局重算全對。

**前端**：玩家第一次進來會看到選角畫面（不用再加除錯參數）。買完免費遊戲、自動旋轉都回到所選囚犯的模式：`state-shared` 多一個 `stateBet.baseBetModeKey`，預設 `'BASE'`，其他遊戲不設就和以前一樣。規則頁列出三個主遊戲模式的價格、RTP、最高贏分，另有一段「The Inmates」。

### 還沒定

1. 正式名稱（G7；12-23 查到 Stake 已有 Orbis 的同名遊戲 *Hard Time*，**遊戲改名 RAP SHEET**，Stone 12-23 選；三位囚犯名風險低）；模式名用英數（推薦 `base`／`digger`／`bruiser`），社交模式顯示名不帶 bet／buy／pay。
2. 新兩位的生圖姿勢與需求單（spine-motion-kit 範本、`docs/需求單範本.md`）→ 概念圖給 Stone 挑長相 → 全身母圖點頭才拆層。三組連線特效和六支音效一起寫。
3. ~~數學~~（12-23 已跑，見上一節）。
4. 每位的**期待點**與表演分級（開工問卷 6b）：推薦沿用老大的分級，拳手的 ×50／×100 燈另給一段放大演出。

**現況**：平台是 front v31／math v3（12-21 轉輪效果第一版＋暖色光柱＋落地壓扁不重播；v29 是 12-20 的恢復卡死修正），未送審。`WildColumns.svelte` 有別人未提交的重構，動工前先看 HANDOFF 最上面和工作區時間戳。

## Unchanged from Capo Nostra

| | |
|---|---|
| Grid | 5×4 |
| Paylines | 14, fixed, left-to-right from reel 1 |
| Scatter triggers | 3 / 4 / 5 scatters |
| Retrigger table | 2/3/4/5 scatters → +2/+4/+6/+8 spins |
| Bet modes | 三位囚犯各一個 1× 模式（`base` 老大、`digger`、`bruiser`）＋ one buy per tier（6 modes；平台上的 v3 還是 4 個） |
| RTP spread requirement | all modes within 0.5% of each other |

## Changed

| Slot | Capo Nostra | Hard Time |
|---|---|---|
| Name / id | Capo Nostra / `capo_nostra` | **Hard Time** / `hard_time` |
| Multiplier carrier | Vault Frame, 1×1 / 2×2 / 3×3 | **REMOVED** — the searchlight carries it |
| Expanding wild | Tommy Gun, fills the whole reel | **Searchlight**, expands **downward only** |
| Wild stickiness | none | **sticky for the rest of the feature** (FG only) |
| Free spins per tier | 10 | **8** |
| Tier differentiator | frame count + doubling rule | **searchlight density** |
| Tier names | SOLDIER / CAPO / THE DON | **LOCKDOWN / RIOT / BREAKOUT** |
| Max win | 20,000× | **12,000×** |
| Paytable | H1 400/100/40 … | **lowered overall** (see "odds" below) |
| Transition motif | vault doors closing | **power cut → red alarm light** |
| Low symbols | ♠ ♥ ♦ ♣ | **kept** — inmates play cards, the theme carries it |

## The searchlight, exactly

This is the whole game now, so it is written out in full.

1. A searchlight lands on a cell `(reel r, row y)` and lights **from that row
   down to the bottom of reel r**. A light landing on row 0 covers 4 cells; one
   landing on row 3 covers 1. It does **not** fill the reel upward.
2. The lit segment carries **one multiplier M**, drawn from a ladder, written onto
   every cell in the segment.
3. **Same-reel doubling.** If a searchlight lands on a reel that already carries a
   lit segment, the cells where the two segments **overlap** have their existing
   multiplier **×2**. Cells the new light covers that were not already lit take
   the new light's own M.
   > 「輪」in the user's spec means **reel**, not spin — confirmed 2026-09-14.
   > Reading it as "spin" specifies a different game entirely.
4. **Line multipliers ADD — but a ×1 cell adds nothing.** A payline crossing a ×5 cell and a ×8 cell pays
   `line × 13`, not `line × 40`. A ×1 cell contributes 0, because the SDK's `multiplier_method="symbol"` skips multipliers of 1: ×2 + ×1 pays ×2, not ×3. Verified 2026-09-16 over every win in all four published book sets (0 exceptions; 55–65% of lit-cell wins cross a ×1 cell). Player-facing copy says "above 1×" for this reason. Same rule the Vault Frames used, chosen to keep
   the single-spin tail short enough for Stake's Tail Probability check.
5. Base game: searchlights clear between spins. Feature: they are **sticky until
   the feature ends**, which is what makes rule 3 fire — a light landing on an
   already-lit reel is common across 8 sticky spins and near-impossible in a
   single base spin.

### Rule 3's second half — confirmed, not assumed

A new light's non-overlapping cells take **its own M**. The alternative reading —
a second light on a lit reel contributes only the doubling and carries no value
of its own — was put to the user and rejected on 2026-09-14. Rule 3 as written
above is the confirmed behaviour.

## Why the frames could not just be deleted

Removing the frames removed the only multiplier in the game. Without a
replacement the ceiling is:

```
400×  max line pay (5×W or 5×H1)
 ×14  paylines
= 5,600×   — and that upper bound requires all five reels wild on all 14 lines,
             which downward-only expansion cannot even produce.
```

`run.py` requires a `payout == wincap` row in **every** mode's lookup table, and
`force_wincap` could never have produced one. Hence the searchlight multiplier,
and hence the cap dropping 20,000× → 12,000×.

## Tiers

All three award **8 spins**. Searchlights are sticky in all three. They differ by
how many searchlights the feature deals:

| Tier | Scatters | Mode | Searchlight density |
|---|---|---|---|
| LOCKDOWN | 3 | `bonus` | starts empty |
| RIOT | 4 | `bonus_hits` | first free spin is guaranteed 1 extra searchlight |
| BREAKOUT | 5 | `bonus_epic` | first free spin guaranteed 1 extra, highest forced-light density |

### BREAKOUT's per-spin guarantee is OFF — decided 2026-09-14

The tier was specified with "every spin is guaranteed at least one more
searchlight". Measured 2026-09-14, that guarantee is mathematically incompatible
with sticky beams: a guaranteed light every spin over 8 sticky spins means at
least 8 lights accumulating on 5 reels, which saturates the board. With it on,
**100% of generated BREAKOUT books hit the win cap**; with it off and nothing
else changed, 42%.

The user chose to keep it disabled and separate the tiers by density alone. It is
off in `tier_guaranteed_light`; the mechanism is kept because it is config-driven,
and anything that turns it back on must re-measure the cap rate first.

## Art direction notes that belong to the spec, not the brief

- **Symbols differ by silhouette and material, not hue.** Carried over from Capo
  Nostra's art brief, where ignoring it cost a full palette pass.
- **The transition must not be cell doors closing.** That is a recoloured vault
  door, and the skill is explicit that a reskinned source motif is the thing to
  avoid. Power cut → red alarm is mechanically equivalent and theme-native.
- **One signal colour is reserved for the searchlight** and used nowhere else, the
  way Capo Nostra reserved its alarm red for the Tommy Gun.

## Status

- [x] Scaffold — `wp/apps/HardTime`, `math-sdk/games/hard_time`, ids renamed,
      dev port 3017 / storybook 6017, build green through all 17 guards, page
      boots with canvas mounted (verified, not assumed)
- [x] Math (code) — frames removed, searchlight implemented, optimizer knobs
      renamed and re-ranged to the 12,000x cap; `verify_optimization_input`
      passes and all four modes generate books
- [x] Math (balance) — full run clean, zero violations. Final measured:
      | mode | RTP | etl10k (<=0.8) | etl40b (<=0.9) | max win |
      |---|---|---|---|---|
      | base | 94.5800% | 0.0021 | 0.7222 | 1 in 8,000,001 |
      | bonus | 94.6300% | 0.1648 | 0.4894 | 1 in 120,000 |
      | bonus_hits | 94.6700% | 0.5452 | 0.3000 | 1 in 40,000 |
      | bonus_epic | 94.7800% | 0.7540 | 0.0000 | 1 in 20,000 |
      Spread 0.200% (Stake limit 0.5%). Buy costs re-priced 100/300/600 for
      20x+ headroom against the 12,000x cap.
      **Watch item: bonus_epic's etl10k sits at 0.754 against a 0.800 limit —
      under 6% margin. Any regeneration must re-check it, not assume it holds.**
- [x] Mechanic assertion — `design/check_searchlight.py`, clean over 100,000
      books / 271,105 searchlights / 88,841 doubled cells
- [x] Art & audio brief — `ART_AUDIO_BRIEF.md`
- [x] Frontend rewiring — book events `newFrames`/`updateFrames`/`frameDoubling`/
      `wildExpand` replaced by `searchlight`/`updateLights`; `NeonFrames.svelte`
      became `Searchlights.svelte` (per-cell, not per-beam); `WildColumns.svelte`
      sweeps downward from the landing row with duration scaled to beam length;
      tiers renamed; all player-facing copy rewritten (intro, loading tips, rules
      modal). Build green through 17 guards; src type errors 60 vs the source
      game's 61.
      **Verified by playing real books in the playtest shell**, not by reading the
      diff: book 5 (full beam) rendered reel 3 rows 1-4 all Wild each showing its
      own 1x badge; book 28 (doubling) rendered reel 1 rows 3-4 at 2x, reel 2 rows
      1-3 at 1x and row 4 doubling 1x -> 2x with its own distinct burst, and paid
      53.80x against the book's own payoutMultiplier of 5380.
- [x] Frontend theming + art integration — prison art delivered and wired:
      symbols, cast (one prisoner), backgrounds, board frame, splash wordmarks,
      win banners, UI icons, searchlight beam and lit-cell plate. Title is now
      "Hard Time"; tier wordmarks resolve to hmTitleLockdown/Riot/Breakout.
- [x] Dead-asset audit (2026-09-14) — run against the BUILT bundle, not src:
      * `ModalPayTable` still named every symbol as Capo Nostra's — Signet Ring,
        City Skyline, Briefcase, Whiskey & Cigar, Black Sedan, Vault Door, Tommy
        Gun — shipping over completely different prison artwork. No guard catches
        this: the labels are valid strings and every asset resolves. Renamed from
        the DELIVERED ART, which disagreed with the brief on H5 (brief said
        uniform number patch, art drew tally marks -> "Tally Patch").
      * 4 modal border-images still pointed at `capoUi/buy_card_frame.svg` while
        `hardTimeUi/buy_card_frame.svg` sat unused. These are CSS `url()` strings,
        invisible to `check_assets_exist.mjs`, which only reads `assets.ts`.
      * `hmCastGuy` (the non-mesh fallback) still pointed at Capo Nostra's boss.
      * `fxLeaf` survived as an UNREACHABLE branch in FxBurst — the last of the
        GoBananas jungle carry-over, kept alive by a condition that could not fire.
      * 53 dead registry entries removed (111 -> 58); 12 old asset folders deleted.
        `static/assets/sprites` 56M -> 5.9M. Bundle now clean of every old-game
        name and folder.
      Remaining by design: `hardTimeUiIcons/spin.png` and `turbo.png` are
      delivered but unused — `uiTheme` draws both as vectors so turbo can toggle
      hollow/filled, which a static sprite cannot do.
PLACEHOLDER
- [~] Pre-submission QA (2026-09-15, partial)

      `review-findings.md` — the five items generic to this codebase:

      1. **Disclaimer — WAS BROKEN.** Shipped `TM and © 2026 Silverstars Studio.`,
         which is the wording review already rejected once; inherited through the
         scaffold copy. Now `TM and © 2026 Engine.` verbatim as dictated, verified
         against the BUILD (0 hits for Silverstars / Stake Engine).
      2. **Insufficient balance — WAS BROKEN.** `explainInsufficientBalance` was
         never set. Capo Nostra never opted in, so the reskin inherited the gap and
         all three bet routes (button / spacebar / autoplay) would have dead-ended
         on a short balance. Now set at module scope, outside the skin branch.
      3. Currency XOF/XAF/XPF — already correct in `packages/utils-shared/amount.ts`.
      4. Store tile — 1024×1024, alpha genuinely reaches 0, ONE character, no baked
         text or logo, no firearms, reads as a prison at 200px. **Headroom is 40px**,
         between the 8px that was rejected and the 86px that was fine. FLAGGED.
      5. Portrait controls after the first spin — PASS, every control survives.

      **Big-win banner over a busy board — PASS, measured.** 430 samples across a
      RIOT feature and an EPIC WIN banner: worst per-cell WORLD alpha 1.000, zero
      frames with a missing symbol. Both halves of the Capo Nostra fix (`untrack`
      in SymbolSprite, the `winCelebrationShow` gate) are inherited and working.

      The probe took three attempts and the first two lied, which is worth keeping:
      it captured the cell array once and spent a whole feature measuring nodes the
      board rebuild had detached (they report alpha 1 and no texture — a confident
      number about nothing), and a fixed tree path stopped resolving the moment a
      splash changed the tree. The working version re-resolves the board by SHAPE
      every sample and refuses an empty set.

      **All three tiers played end to end, each reconciled against its book:**
      LOCKDOWN 8/8 → $27.40 (book 11 = 27.4×); RIOT → EPIC WIN $4,143.27;
      BREAKOUT 8/8 → $6,153.90 (book 50 = 6153.9×). Retrigger (book 5313):
      "FREE SPINS 2 AWARDED", counter went 8 → 8/10, final $98.70 = 98.7×.

      **Bottom-bar menu overlap — PASS.** Capo Nostra's Buy Bonus button sat on
      top of the paytable/info icons when the menu opened; here it yields.

      **Pay table / rules copy — TWO MORE STALE NUMBERS FOUND AND FIXED.**
      `FREE_SPINS = 10` in ModalPayTable and `baseFreeSpins = 10` in
      ModalGameRules were both Capo Nostra's count, so two player-facing panels
      promised 10 free spins where the game awards 8. The Searchlight's pay-table
      line also still described the Tommy Gun ("fills its entire reel with
      Wilds") — which promises MORE than this game delivers.

      **Restricted-word guard — VALIDATED, not assumed.** Injected a banned
      phrase as literal template text (rule 1) and into `pick()`'s social branch
      (rule 2); the guard failed loudly on both and the clean run after restoring
      is therefore meaningful. Two earlier injection attempts silently did not
      apply, and produced a confident "the guard is broken" that was wrong.

      **The load-time console error is explained and is NOT a game defect.**
      It was a buffered message from the first load of that tab, which
      `preview_start` opened at the bare URL with no query string — with
      `rgs_url` empty the request escapes the stub and DNS-fails, exactly as the
      stub's own header documents. A fresh tab on the full URL logs nothing:
      zero errors, 7 fetches, 0 failures, measured at three levels (a fetch
      wrapper installed before the stub, the stub's own wrapper, and an
      `unhandledrejection` listener).

      REGRESSION I CAUSED AND FIXED: the dead-asset pass deleted `capoUiIcons`,
      but `ModalGameRules` builds that path as a template literal
      (`${ICONS}/${name}.png`), so the folder name and the filename never appear
      together and a path-literal grep found nothing. Every control icon in the
      rules panel was a broken image until it was repointed at `hardTimeUiIcons`.

      **Replay mode — PASS, end to end.** Driven at
      `?replay=true&game=hard_time&mode=BASE&event=50` (the BREAKOUT book, so the
      replay exercises a whole feature rather than one spin):
      * the loading screen — which `LoadingScreen.svelte`'s own comment records as
        "the actual, visible, only screen" in replay, and one of Stake's
        checkpoints — showed Hard Time's rewritten tips, not Capo Nostra's
        Vault Frame / Tommy Gun copy. That is the exact place the previous
        occurrence of this bug was caught.
      * start card: Payout Multiplier 6153.9x, Total Win $6,153.90, "No bets will
        be placed". The wrapped-response bug the stub's header documents
        ("Payout Multiplier 0x / Total Win $0.00") is not present.
      * the round reproduced faithfully through BREAKOUT 8/8 and settled at
        $6,153.90, matching the card and book 50.
      * replay-again resets the board AND the win meter to $0.00 — the probe's
        note warns that a leftover total from the first run is what makes a naive
        check report success.
      * no spin button and no balance in the bet bar, which is correct: replay
        wagers nothing.

- [x] Store tile headroom (2026-09-15) — recomposited, not regenerated. The
      foreground was scaled to 93% and anchored at the ink's BOTTOM, so the figure
      keeps standing on the same ground line and every pixel gained comes off the
      top, which is the only place the platform's title overlay needs it.
      Headroom **40px -> 104px**, past the 86px that was known-fine and far past
      the 8px review rejected. Canvas still 1024x1024, alpha still reaches 0,
      bottom margin unchanged (64 -> 65). Pre-scale original preserved at
      `design/source/hardTime/tile/tile_foreground_prescale.png` — out of
      `static/` so it cannot ship.
- [x] bonus_epic etl10k — ASSESSED, deliberately NOT tuned. The 0.754-vs-0.800
      "6% margin" was a misread: `etl10k_floor = wincap_slice_rtp x mode_cost`
      = 0.001 x 600 = **0.600 of it is arithmetic and cannot drift**. Only the
      0.154 band varies, and it would have to grow 30% to breach. Verified the
      relationship holds on all four modes. The finding worth keeping is the
      constraint it implies — **bonus_epic cannot be priced above ~646x** at this
      limit, which is why the first run failed at 1.4639 (the inherited 1000x
      price put the floor alone at 1.000, over the limit before a single book
      existed) and why re-pricing, not suppressor tuning, is what fixed it.
      Written into `game_optimization.py`'s header.
- [x] Thumbnail — `upload/HardTime/thumbnail/`: `HardTime-BG.png` 1024×1024,
      `HardTime-FG.png` 1024×1024 with alpha reaching 0 and 104px headroom,
      `Silverstars-Logo.png`. Stake composites the three; nothing is baked in.
      The upload's FG was found still at the pre-scale 40px version (470,309 B,
      the original's exact size) — the tile fix had not propagated past
      `static/`. Replaced and re-measured.
- [x] Package — `design/ship.sh`, 2026-09-15 run #4 from the final source:
      frontend 45.7 MB / math 100.3 MB / upload 148.3 MB, gate all clean (real
      exit 0). Shipped bundle content-matched against the final-source snapshot
      after normalizing build noise. Details and lessons in HANDOFF.md §6.
