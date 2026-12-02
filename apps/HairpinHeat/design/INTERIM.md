# 過渡素材清單（Hairpin Heat；送審前要清空）

規則：新圖未到 → 過渡版（定稿圖縮圖或程式畫），不可沿用來源遊戲（Bounty Blade）的圖上架。每一列寫：畫面上哪裡、現在畫的是什麼、等哪一張圖、接圖時改哪個檔。
（11-23 重寫：原本那份是 Bounty Blade 自己的清單，已不適用。Bounty 的圖、音效、文字整批要換，記在 `INHERITED.md`，不重複列在這裡。）

## 賽車這條線（1123A；1123B 更新）

| 位置 | 現在 | 等的東西 | 接的時候改哪裡 | 狀態 |
|---|---|---|---|---|
| `CAR` 圖示（轉輪上）＋賽車本體（`CarRun`） | **1123B 換成手繪逐格**：`static/assets/sprites/hairpinHeat/car/`（`car_rest.png`＝第 1 張，轉輪／賠率表／規則／購買卡／開場卡；`car_launch` 8 張、`car_drive` 4 張循環，每格錨點＝地面線中點）；`interim/car.png` **已不用**（鍵 `hhCar` 已移除；11-25 搬到 `new-games/hairpin-heat/_removed_from_app_1125/`） | 落地招牌動作逐格（轉輪上的車） | — | 定稿（起步、行駛） |
| 起步動作 | **1123B 手繪**：順序 `[0,1,2,3,2,3,4,5,6]`、各停 `[8,10,5,5,4,4,6,7,5]` 格（turbo／第二台 ×0.55、至少 2 格）；程式縮放抖動已刪 | — | `carTimeline.ts` `CAR_SHEET_TIMELINE`（`car_timeline.json` 的副本，`design/check_car_timeline.mjs` 對照） | 定稿 |
| `CAR` 待機／落地動作 | 程式（畫在手繪第 1 張上）：待機＝引擎怠速細抖＋每 5.2 s 一次 0.7 s 轟油門（左右抖、往下沉），**1123B 起回合進行中不動**（接手才不跳）；落地＝往下彈一下 | 落地招牌動作逐格 | `symbolIdleMotion.ts`、`symbolLandMotion.ts` 的 `CAR` | 過渡 |
| WILD 路面磚 | **1123C 定稿圖**：`fx/road_tile.png`（448×294）＋`hud/wild_wordmark.png`（0.6 格寬，平常置中、倍數牌伸進來那格讓開）；天然 W 的卡片 `card_W` 畫滿整格，兩者同一條路 | — | `CarRun.svelte`（`tiles`）、`constants.ts` `CARD_FILL_BY_NAME` | 定稿 |
| 煙 | **1123C 定稿圖**：`fx/smoke_00..11`（一般混合，`SMOKE_FIT` 0.68）＋起步 `fx/burnout_0..7`（底邊對齊、一般混合）；位置與時間照 1123B | 胎痕 `fx/skid_*` 還沒用 | `CarRun.svelte` | 定稿 |
| 倍數牌 | **1123C 定稿圖**：`hud/multiplier_plate_0/1/2`（200× 用 2 號、字更大），數字程式排（賽車紅＋墨邊，`featureStage.plateNumberStyle`）；50× 以上的牌比一格寬 | — | `CarRun.svelte` plate、`carTimeline.ts` `CAR_STAGE.plate` | 定稿（大小待 Stone 看） |
| 預兆紅框 | **1123C 程式**：紅白路緣框會爬動（`featureStage.drawKerbFrame`）＋四角 `fx/spark_*`；每秒 3 下照舊。同一個框也用在聽牌、SLASH 線、得分預告（`flameFrame.ts`） | — | `CarRun.svelte` omen、`flameFrame.ts` | 程式（定稿做法） |
| 里程進度條 | **1123C 定稿圖**：`hud/meter_holder.png`＋`meter_pip_lit/unlit`（10 格，manifest `sockets`）；**1123D 放大**：1440×900 約 285 px（pip 約 22 px）、390×844 約 215 px | —（1123E 起字是 `FEATURE_NAMES.extra`＝EXTRA LAP，`SlashMeter.svelte` 讀名稱表；11-26 1126J 更正這格） | `hudLayout.ts`、`SlashMeter.svelte` | 定稿 |
| 賽車音效 | **1125I 錄音版**（鍵名照舊）：預兆 `wild_charge`＝直列六缸高轉速以漸快速率播放（轉速拉高 5 個半音）＋性能車拉轉速；起步 `volley_expand`＝原地催一下→+0.55 s 全油門＋輪胎短促尖叫→轉速拉高；每過一格 `wild_pop`＝輪胎「吱」＋路面悶響（0.30 s）；倍數牌 `volley_multiplier`＝金屬路牌拍下＋觀眾「嘿」 | 出框沒有獨立的音；倍數三級共用一個檔（`CarRun` 只播一個 cue） | `CarRun.svelte` 的 `soundCue`（沒動） | 定稿候選（等 Stone 聽 `audio/audition-1125/`） |
| 文案 | **1123E 全部改寫**（名稱集中在 `featureRules.ts` `FEATURE_NAMES`，16 語，購買卡、規則、賠率表、開場卡、載入提示）；**1126J** 規則加兩句：倍數只有的 15 個值、每場第 3 次 EXTRA LAP 起只有 ×2–×10 的 8 個值（都由 `FEATURE_RULES` 產生） | 母語者校稿（HANDOFF 1123E、1126J 名單） | `rulesText.ts`、`i18nText.ts`、`betModeMeta.ts` title | 定稿（待母語者看） |

## 1123C 換皮後的佔位（下一輪 1123D 或新圖）

| 位置 | 現在 | 等的東西 | 接的時候改哪裡 | 狀態 |
|---|---|---|---|---|
| 圖騰招牌動作（H1–H5、VS、KILL、S） | **1124F 接上手繪逐格**：`static/assets/sprites/hairpinHeat/symbolFrames/<碼>_f2…f7.webp`（48 張；第 1、8 張＝盤面原圖），`symbolFrameAct.FRAME_ACTS` 八個都有（`holds [5,4,5,12,6,6]`、`peak 3`；H4、H5 用 640 畫布 `BIG`，其他 512 `WIDE`），待機（`symbolIdleMotion.ts` `drawn(...)`、`frames: true`）、落地（S、VS、KILL）、中獎都播。動作伸出格子時那格移到不遮罩的那層（`frameActLive.svelte.ts`、`ReelSymbol liftForAct`） | — | `symbolFrameAct.ts`、`symbolIdleMotion.ts`、`assetsBounty.ts` | **定稿** |
| 圖騰招牌動作（W） | 程式動作（`symbolIdleMotion.ts` 的 `W`：橫向撐開；落地照 `symbolLandMotion.ts`）。這款的 W 沒有逐格圖 | 要不要畫 W 的逐格（Stone） | 同上 | 程式 |
| 對決整輪 | **1123D 演出**：路面往上捲、紅車（左＝`top`）藍車（右＝`bottom`）停進起跑格→蓄力→白閃起跑→交替領先→分勝負（勝方衝出輪底、敗方打滑＋胎痕＋大團煙退出輪頂）→每格 WILD＋勝方倍數牌。時間軸照來源（對飆只有 0.35 s，見 HANDOFF 1123D）；音效 cue 鍵名照舊（`sword_draw`、`sword_cut`、`duel_fall`…），**1125I 起播的是賽車錄音**（左右聲道兩台引擎、換檔、收油、觀眾、喇叭） | 對決音效（起跑燈／旗、衝線）；要不要把分勝負往後挪（Stone） | `DuelReel.svelte` | 定稿圖、程式演出；音效 1125I 錄音版（等 Stone 聽） |
| 額外一轉整輪 | **1123D 演出**：路面＋輪頂布條＋0.36 輪高終點線；SFG 的藍車由上往下起步、在白閃那一格過線、出輪底；方格旗＋彩帶紙花；每格 WILD＋倍數牌。音效 cue 鍵名照舊（`door_slide`、`slash_startle`、`slash_cut`、`slash_multiplier`），**1125I 起播的是賽車錄音**（W125 逼近、收油回火、呼嘯過線＋方格旗、翻牌） | 衝線音效 | `SlashReel.svelte` | 定稿圖、程式演出；音效 1125I 錄音版（回火要 Stone 聽） |
| 側邊角色（主遊戲） | **男車手 art sha1 `eaff097b…`（11-25 晚重新匯出，第三輪修圖）**（Spine 4.3，`static/assets/cast43/driver/`，`design/build_game_cast.py` 匯出，不鏡像）。照 Stone 11-25 定的原尺寸標準，獨立檢查 0 處原尺寸看得到的缺陷；胯下一個 1–3 px 淺點（淺底、知道位置才看得到）Stone 11-25 定「不用修」。四種尺寸遊戲內逐格 0 問題（`new-games/hairpin-heat/qa/1125d/game/overview.jpg`） | — | — | 定案 |
| 側邊角色（FG／SFG） | **11-26 女車手已匯出**：art sha1 `aae93d51aacfdb97152c7cdd6d08b2119033fe8d`（`static/assets/cast43/rival/`，prefix `hh43fg_`，不鏡像；閉眼 b、握拳 b；彎肘換圖試過後拿掉＝和男車手同一種圓角平底手肘，獨立檢查說換圖變黑洞）；左腰分叉第三輪、頸後頭巾尾楔形第四輪修好。主遊戲→FG 換場時男車手在方格旗全蓋住時換下，女車手同樣規則出現 | 遊戲內 FG／SFG 四尺寸包絡（1126K 整合驗收） | — | 定稿（原尺寸獨立檢查兩處已修） |
| 角色事件音效 | **1125I 接上**：`nod`→`cast_nod`（皮手套輕響，音量 0.45）、`pump`→`cast_pump`（手套拍＋觀眾短「嘿」，0.5）、`land`→`cast_land`（靴子踩柏油，0.55）；只在角色那條帶子顯示時（`props.visible`）播 | 女車手骨架匯出後自動適用（同樣三個事件名） | `CastSpine.svelte`：`mounted.onEvent` → `soundCue` | 程式接好；遊戲裡沒聽過 |
| 角色大反應 | `win_big` 播骨架自己的（握拳到胸前），**沒有**手繪逐格大反應（Bounty 的 `cast43/bigwin` 不載；`castBigTimeline.ts` 的 `CAST_BIG` 是空的） | 要不要畫大反應逐格（Stone） | `castBigTimeline.ts` 登記＋資產表 | 程式 |
| 開場卡／FG 開場／結算卡人物 | **1126J 換成女車手骨架**（`CardCast.svelte`，和側邊角色共用同一份載入）：位置、大小照原本的靜態圖（站姿量起來和 `people/rival.png` 的裁切同高 1330 單位）；**1126L** 橫式鏡像成面向卡片（直式在卡片正上方，照靜態圖朝向），傾斜角沒翻（翻了帽子會進卡片後面）。結算卡的星星 1126L 起在她後面（zIndex −1）；側邊的她在兩張卡出現時退場（主線 11-26），按 START 後才演 `enter`（1126L）。開場：飛進來時開始 `win_big`，握拳落在「10」砸下那一刻，之後 `idle` 等 START；結算：數錢時 `watch`→`watch_loop`，總額落地時 `win_big`，之後 `idle`。照卡片自己的時鐘（turbo 一起快）。骨架沒匯出或還沒載完的那一次才用 `people/rival.png` | 瀏覽器看（HANDOFF 1126J） | `FreeSpinIntro.svelte`、`FreeSpinOutro.svelte`、`CardCast.svelte`、`game/cardCast.ts` | 程式接好，沒在瀏覽器看過 |
| 大獎人物 | **1126J 換成骨架**：主遊戲 BIG＝男車手、SUPER＝女車手、MEGA／MAX＝男車手（`Win.svelte` `LEVEL_WHO`）；**1126L** 起免費遊戲裡每一級都是女車手；略過時直接跳到最後一級，每一級一出來就 `win_big` 再 `idle`，保留從腳底慢慢推近（`pushAt`）；位置、大小、朝向照原本的靜態圖。`WinFigure`（靜態圖網格變形）只當沒骨架時的備用 | 瀏覽器看 | `Win.svelte`、`CardCast.svelte` | 程式接好，沒在瀏覽器看過 |
| 轉場 | **1126J 這款自己的**：方格旗變成一塊布（網格 24×36），兩條自由邊會飄、描墨線，布面有波紋；進場時煙（`fx/smoke_00..11`）被推在前緣前面、出場時留在後緣後面，煙整層一起淡出。時間與換場那一刻照舊（400／400／400 ms，turbo 減半；`onblack` 在 400、`onclear` 在 800）。`design/check_transition_cover.mjs`（已進 build 鏈）證明 11 種尺寸×一般／turbo 從換場到掀開每個像素都蓋住、沒有摺疊、掛上和拿掉時畫面上沒有東西 | 瀏覽器看（Stone） | `TransitionAnimation.svelte`、`game/transitionFlag.ts` | 程式（定稿做法），沒在瀏覽器看過 |
| 方格旗（對決分勝負／衝線過線） | **1123D**：`flag/flag_wave` 圖集，盤框右上外側、手臂藏在框後；順序 `00 01 02 03 06 05 06 03 02`（拿掉 `flag_timeline.json` 裡的 `04` 和緊接在後的那個 `05`＝第 7、8 個：布翻到旗桿下方再翻回會跳），json 待 Stone 改 | `flag_timeline.json` 改成定案順序 | `flagTimeline.ts`（`FLAG_SEQUENCE`／`FLAG_HOLDS_60FPS`）、`FlagRun.svelte` | 定稿圖 |
| 場景物件 | MG 揮手 `wave_*`（沒身體）、mg 旗子（被 Logo 蓋）、下注列那排的 crowd／pennants_01、船三艘、fg pine_01：都沒放；1123D 再拿掉 FG `flag_03`、SFG `flag_02`（伸到下注列後面），SFG 方格旗／彩帶、FG 松樹移位縮小 | 揮手要補身體或觀眾席 | `qa/1123c/tools/build_scene_layout.py` | 部分 |
| `hud/amount_plate.png` | **不用**（1123D 照簡報：WIN／金額讀數後面的牌，Bounty 沒有對應；BALANCE／WIN 是藍底米白字，放米白框要整組反色） | 要用再由 Stone 指定位置 | `MummyBar.svelte` | 不用 |
| `scene/mg/wave_*` | **不放**（只有手臂、從下緣切直，放在 MG 會浮在半空） | 補身體或觀眾席 | `qa/1123c/tools/build_scene_layout.py` `SKIP` | 不用 |
