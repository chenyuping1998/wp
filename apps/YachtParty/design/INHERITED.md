# Starboard Sweetheart — 繼承清單（step 1 scaffold，2026-12-04）

來源：`apps/TunnelTeller`，複製時間 2026-12-04 15:56（wp-banandit HEAD `4287f539` 加上當時工作樹裡尚未 commit 的改動；Tunnel Teller 當天還在改，所以以複製時間為準，不以 commit 為準）。
目前這份 app **仍然是 Tunnel Teller 換了名字**：config、devBooks、圖、音效、角色、文案、事件處理都是來源的。下表每一行在 step 6 之前都要處理完（house-rules：繼承清單清零）。

處置：**換**＝要換成這款自己的（或改寫）；**留**＝通用、不帶來源遊戲內容，可以直接用；**刪**＝不要，刪掉或不帶。

## 複製時沒帶的（不在這個資料夾）

| 項目 | 處置 | 理由 |
|---|---|---|
| `node_modules`（目錄） | 刪 | 改成 symlink 到 `apps/GoBanandit/node_modules`，跟 TunnelTeller／PicklePanic／SushiMonkey 一樣；依賴與 GoBanandit 完全相同，lockfile 不用動 |
| `build/`、`.svelte-kit/`、`build-replaytest/` | 刪 | 產出物，會重新產生 |
| `design/_inherited_pickle_static/`（43 MB） | 刪 | 來源再上一代的素材備份，只服務來源的歷史 |
| `design/_placeholders_replaced_1128/` | 刪 | 來源的灰版佔位圖備份 |
| `design/*_LEGACY_1127*`（INHERITED／INTERIM／WORK_IN_PROGRESS） | 刪 | 來源的舊紀錄 |
| `design/castDrawnReview/`（27 MB） | 刪 | 來源角色的逐格審圖 |
| `design/symbol_frame_source_png/`（17 MB） | 刪 | 來源圖騰逐格的原始檔 |
| `design/win_1202/` | 刪 | 來源中獎框零件的原始檔與產生器 |
| `design/cover/`、`design/thumbnail/TunnelTeller-*` | 刪 | 來源的商店圖；只留工作室 logo（見下） |
| `design/INHERITED.md`、`design/INTERIM.md` | 刪 | 來源的結案清單；本檔與新的 INTERIM.md 取代 |
| `design/UPLOAD_README.md` | 刪 | 來源的平台狀態，帶過來會誤導；打包時寫這款的 |
| `design/GAME_DESCRIPTION.md`（送審描述） | 刪 | 來源的機制與數字；step 9 照這款的 config 重寫 |

## 數學資料與事件

| 項目 | 處置 | 理由 |
|---|---|---|
| `src/game/config.ts`（產生檔） | 換 | 來源數學產生的（gameID TunnelTeller、50 線、15,000×、4 個模式）。等 YachtParty 數學出來、`sync_math_config.mjs` 後半改寫後重新產生，不手改 |
| `src/dev/devBooks.json` | 換 | 來源的 15 本 catalogue book，app 現在靠它開得起來；`build_playtest_stub_data.py` 改寫後用這款的 books 重產 |
| `src/dev/mockRgs.ts` | 留 | 通用的 dev 假 RGS（`?mock=1`）；埠號註解已改 3067。`window.__tt`／`__TT_TRACE__` 只是內部名字 |
| `src/game/typesBookEvent.ts` | 換 | 來源的 17 種事件；換成 EVENTS.md 的 22 種（對照表見 MECHANICS_MAP.md） |
| `src/game/bookEventHandlerMap.ts` | 換 | 來源的礦石翻面、炸藥、錢袋、金庫；逐項見 MECHANICS_MAP.md |
| `src/game/utils.ts`（播放、resume 轉換） | 換 | `playBookEvent` 留（沒對應的事件會 console.error 後跳過，不會卡住）；resume 的 BONUS 快照只懂來源的金庫盤，要改成 FG 與 BONUS 都能續局 |
| `src/game/betModeMeta.ts` | 換 | base／buy_coin／bonus／bonus_plus → base／ante（EXTRA BET，activate 型）／buy_fg／buy_bonus |
| `src/game/types.ts`、`stateGame.svelte.ts`、`stateFx.svelte.ts` | 換 | 狀態形狀是來源的（礦石、錢袋、上排、金庫、出納） |
| `src/game/refTiming.ts` | 換 | 來源量的節奏；換成 SPEC §2 的時間（照參考遊戲的原值） |
| `src/game/winLevelMap.ts` 的門檻與秒數 | 留 | 大獎 25／50／100／200× 四級、每級跑分 2／2／3／3 s 停 1／1／2／2 s，SPEC §2.5 明定沿用 |
| `src/game/winLevelMap.ts` 的 `art: ttWinTier*` | 換 | 來源的大獎標題圖，跟 BigWin 美術一起換 |

## 圖騰與動作表

| 項目 | 處置 | 理由 |
|---|---|---|
| 圖騰顯示對照 `constants.ts` `SYMBOL_KEY`（11 個 tt* 圖） | 換 | 這款是 H1–H4、F、L1–L5、S1、S2、W（13 個） |
| 每格顯示比例 `constants.ts` `SYMBOL_SCALE = 0.94` | 換 | 依新圖量；跑車、香檳這類寬窄不同的物件可能要每個圖騰各自的比例 |
| BONUS 盤幾何 `constants.ts` `BONUS`、`UPPER_KEY`、`LOWER_KEY`、`bonusColX/RowY` | 換 | 來源是 6 輪×（上排＋4 列）＋金庫列；這款是 5 輪×3 座位＋包廂列 |
| 待機表 `symbolIdleMotion.ts` `SYMBOL_IDLE` | 換 | 來源 11 個圖騰的週期與長度；每個新物件要有自己的待機（玫瑰、名錶不能繼承礦車的動作） |
| 逐格動作 `symbolFrameAct.ts`（8 個圖騰各 6 張） | 換 | 來源的逐格；新大圖騰／feature 圖騰要重畫（house-rules C1b） |
| 中獎表演 `symbolWin.svelte.ts` | 換 | 打擊／閃光的程式可沿用，但每個圖騰的動作要照新物件重定 |
| 低圖待機 `SymbolIdle.svelte`、圖騰元件 `Symbol.svelte` | 換 | 帶著礦石翻面、錢袋倍數、炸藥光暈；F（女生＋回應牌倍數）、S1／S2、W 是新的 |
| 落地動作（`Symbol.svelte` 內） | 換 | 同上；情書／邀請卡落地兩種音與動作（SPEC §5） |

## 角色

| 項目 | 處置 | 理由 |
|---|---|---|
| 角色 rig `static/assets/castSpine43/{miner,teller}` | 換 | 來源的礦工／出納；這款是 MG 型男、FG 女船長（SPEC §4） |
| 角色動作表 `stateFx` `CastActName`（strike／nod／light_fuse／shrug／trigger…） | 換 | 換成 SPEC §4：待機、丟名片、期待、小獎反應、觸發；船長待機、開香檳、歡呼 |
| `Cast.svelte`、`CastFigure.svelte` | 換 | 動作對應與「引信手」掛點是來源的；面向盤面、不壓盤面的程式邏輯可沿用 |
| `castSpine43.ts`（Spine 4.3 載入器本體） | 留 | 通用載入器 |
| `castSpine43.ts` 讀的 metadata 鍵 `tunnelTeller`（含 `fuse` 掛點） | 換 | 換角色時連 `build_game_cast.py` 寫出的鍵一起改名 |
| `castMeasure.ts`、`castDrawn.ts`、`castDrawnData.ts`、`static/assets/castDrawn/` | 換 | 來源角色的量測與手繪大動作 |
| `src/vendor/spine-core-4.3.13` | 留 | 執行環境 |

## 美術、場景、UI

| 項目 | 處置 | 理由 |
|---|---|---|
| `static/assets/tunnel/`（119 檔含 `ui/`、`scenery/`，36 MB：圖騰、盤框、背景、UI 套件、大獎、轉場） | 換 | 全是來源的木刻礦坑美術 |
| `static/assets/symbolFrames/`（72 檔） | 換 | 來源圖騰逐格 |
| 色票 `uiTheme.ts` `UI_GREY`、`constants.ts` `GREY`（墨／紅／赭／紙） | 換 | 來源的印刷色；向量與文字顏色在程式裡，換圖不會換到（stake-submission-rules trap 6） |
| UI 套件 `uiParts.ts`、`inkCentre.ts`（`PLATE_FIELDS` 是量來源底板的） | 換 | 底板換了量測就失效 |
| 字型 `fonts.ts`＋`static/fonts/interim/`（Archivo／Anton／OswaldCyr） | 換 | house-rules：字型不沿用來源 |
| favicon `static/favicon.svg` | 換 | 而且是再上一代（酸黃瓜）的圖，來源一直沒換 |
| 工作室 loader `WildPartyLoader.svelte` | 留 | 工作室 logo 的 loader 是我們的，必須留 |
| 開場卡 `LoadingScreen.svelte`（礦石／錢袋／炸藥三張說明＋logo） | 換 | 來源的機制說明 |
| `EntryReveal.svelte`（START 後揭幕） | 換 | 揭幕程式可留，但用來源的紙紋圖（`ttBgGrit`、`ttBgGrain`）和礦工點頭那一拍 |
| `Background.svelte`、`backgroundScene.ts` | 換 | 礦坑／金庫背景與會動的物件；這款要碼頭（MG）、甲板（FG）、船艙包廂（BONUS）三個，拆物件層 |
| `logoSign.ts`、`LogoSprite.svelte` | 換 | logo 吊在礦坑橫梁上；logo 圖也是來源的 |
| `BoardFrame.svelte` | 換 | 盤框美術；5×3 版面邏輯可留 |
| `BoardBase`、`BoardContainer`、`BoardMask`、`BoardScrim`、`ReelMotion.svelte`、`ReelSymbol.svelte`、`SymbolWrap.svelte`、`reelMotion.ts` | 留 | 通用 5×3 轉輪 |
| `Board.svelte` | 換 | 盤底畫的格子 `ttBoardWells`＋暗化色、炸藥預告層 |
| `ReelDust.svelte`（停輪落塵） | 換 | 礦坑的塵土，遊艇上要換成水花或拿掉 |
| `TeaseColumns.svelte`（預告慢停整輪光） | 換 | 邏輯可留（照 `anticipation`），用的是來源畫的中獎框零件 |
| `WinLines.svelte` | 換 | 線數從 config 讀的邏輯可留；線上跑的是畫的引信火花與引信繩（`ttSpark`、`ttFuseCord`）、金額底板 `ttPanelButton` |
| `WinRope.svelte`（中獎線＝畫的引信繩） | 換 | 礦坑主題的線 |
| `WinBursts.svelte`、`FxLayer.svelte` | 換 | 機制通用，但畫的是來源的爆光與火花（`ttBurst`、`ttSpark`），FxLayer 的彗星是炸藥引信那一拍 |
| `impact.ts` | 換 | 震動機制可留；震動表的項目是來源的拍子（dynamite、dynamiteThird、sparkHit、BONUS 鑰匙／金庫） |
| `BigWin.svelte`、`bigWinFx.ts`（金塊噴泉） | 換 | 程式留、美術換（金塊、光芒、標題字）。跳過大獎：Space 依 `disabledSpacebar`，Enter／點擊仍可跳，合規沒確認過（來源 handoff 留下的） |
| `Banner.svelte`（MAX WIN 橫幅） | 換 | 程式通用，底板借用來源的大獎圖 `ttWinTier4` |
| `Transition.svelte`（炸開碎石入場、金庫關門退場） | 換 | 這款：FG 遊艇出港、BONUS 走進包廂（SPEC §3） |
| `BonusBoard.svelte`、`BonusPanel.svelte` | 換 | 來源的金庫盤與面板；見 MECHANICS_MAP.md |
| `PaintedPlate.svelte`、`GameNameClock.svelte` | 留 | 通用（九宮格底板工具、角落時鐘） |
| `PressToContinue.svelte` | 換 | 程式通用，底板 `ttUiPromptTag` 與墨／紙色是來源的 |
| 下注列版型與行為（`ui/MummyBar.svelte`、`gameUi/*` 的邏輯，第三版） | 留 | house-rules D2 預設第三版 |
| 下注列美術與色票（MummyBar 內 41 處 tt* 底板／色碼、炸藥購買圖 `ttS`、`gameUi/*` 的 tt* 圖） | 換 | 來源的木刻 UI 套件 |
| `ui/Modals.svelte`（木刻彈窗外觀） | 換 | 外觀是來源的 |
| `ui/ReplayIntro.svelte`、`ui/InlineBetMenu.svelte` | 換 | 邏輯通用；CSS 裡寫死的灰階色碼（16／26 處）是來源灰版的外觀 |
| 版面 `stageLayout.ts` | 換 | 大致可留，但寫死「盤面左邊沒有計數器」；FG 的等級表要放左側（SPEC §0） |
| `vite.config.js`（下注列私有元件覆寫） | 留 | 通用 |

## 音效

| 項目 | 處置 | 理由 |
|---|---|---|
| `static/assets/audio/tunnel/`（65 檔：61 效果＋2 音樂＋2 環境音）、`Sound.svelte` 的對照 | 換 | house-rules：音效不沿用來源；新做的要對來源與每款姊妹作比 sha |

## 文案（16 語，每語 105 個 key）

| 項目 | 處置 | 理由 |
|---|---|---|
| 規則／說明 `locales/*.json`、`ModalGameRules.svelte`、`ModalPayTable.svelte` | 換 | 內容全是來源的機制（ores、sackWild、dynamite、vault、teller…）。名字已改 Yacht Party（暫名，見 INTERIM.md） |
| 購買選單文案 `ModalBuyBonus.svelte`、`ModalBuyBonusConfirm.svelte`、`betModeMeta.ts` | 換 | 來源的 Assay Spin／Vault Bonus／Grand Vault；換成買 FREE GAME、買 BONUS、EXTRA BET |
| `i18nText.ts`（畫面上的字） | 換 | 有來源的字（RESPINS、TOTAL 留；金庫相關換） |
| `copy.ts`、`src/i18n/` | 留 | 通用 |
| `socialTerms.ts` | 換 | 社交版用詞對照通用，但寫著來源的模式名（Vault Bonus、Grand Vault） |
| `app.html` 標題 | 換 | 已改 Starboard Sweetheart（12-04 定名） |

## 工具（`design/`）

| 項目 | 讀誰的資料／模擬誰的機制 | 處置 | 現況 |
|---|---|---|---|
| `sync_math_config.mjs` | 讀 `math-sdk/games/YachtParty`；前半（盤面、10 線、13 個符號、4 個模式）已是這款；後半讀 game_config.py 常數的部分還是來源的 | 換 | 已改路徑與前半；後半用 hard fail 擋住。數學不在時 exit 1「not found」 |
| `check_book_events.mjs` | 讀 YachtParty 的 `event_config_{base,ante,buy_fg,buy_bonus}.json`＋devBooks（目前是來源的） | 換 | 已改；數學不在時 exit 1 |
| `check_math_bundle.py` | 通用；預設 `upload/YachtParty/math` | 留 | 已改預設；沒有 bundle 時 exit 1 |
| `check_package.py` | `upload/YachtParty`；商店圖名、角色資料夾、模式價格 | 換 | 已改寫；角色與兩個購買價格未定，故意 FAIL |
| `ship.sh` | YachtParty 路徑、名稱、`--source-names TunnelTeller,"Tunnel Teller",Tunnel,PicklePanic,Pickle`、`--docs new-games/yacht-party` | 換 | 已改；`design/WORK_IN_PROGRESS` 存在就不准 stage；qc-hub 角色清單還沒登記這款，`--check` 會在第一步停 |
| `check_audio.mjs` | 這個 app 的 `Sound.svelte`；模擬來源的 42 個 cue 契約 | 換 | 已加 INHERITED 擋（exit 1），改寫後拿掉 |
| `check_symbol_idle.mjs` | 這個 app 的圖騰表；模擬來源的 11 個圖騰 | 換 | 已加 INHERITED 擋（exit 1） |
| `check_cast_spine.mjs`＋`measure_cast.mjs`＋`castDrawnExtents.json`＋`swap_pose_overrides.json` | 來源兩隻 rig、8 個動作、事件、對來源美術資料夾查是否過期 | 換 | 已加 INHERITED 擋（exit 1） |
| `build_game_cast.py` | 打包來源的 rig（在 repo 外） | 換 | 已加擋（exit 1），不會再悄悄把來源角色打進來 |
| `build_playtest_stub_data.py` | 預設讀 YachtParty；挑書規則模擬來源事件 | 換 | 已改預設＋擋（exit 1） |
| `check_assets.mjs` | 這個 app 的 `assets.ts`／`static`；HTML 圖寫死 `assets/tunnel` 與 `tt` 前綴 | 換 | 現在 PASS（315 路徑）。換圖改資料夾或前綴時要一起改，不然會瞎掉 |
| `check_sprite_keys.mjs` | 同上，只抓 `tt` 開頭的 key | 換 | 現在 PASS（323 參照）。前綴一換就要改 regex |
| `check_locales.mjs` | 這個 app 的 16 語 | 留 | PASS |
| `check_reel_motion.mjs` | `reelMotion.ts` | 留 | PASS |
| `check_social_words.mjs` | Stake 社交禁用字表 | 留 | PASS |
| `check_types.mjs` | svelte-check，每檔基準 | 留 | PASS（8 個錯誤，全在基準內） |
| `check_undefined_refs.mjs` | 這個 app 的 svelte 樣板 | 留 | PASS |
| `build_app.mjs`（原 `build_tunnel.mjs`） | 跑 package.json 的 build | 留 | 改名；內容通用 |
| `playtest_stub.js` | 通用離線試玩殼 | 留 | 檔頭註解提到更早的遊戲，不影響 |
| `make_replay_harness.mjs` | 讀 `src/stories/data`（不存在） | 刪 | 從來源起就是死的；`package.json` 的 `replay:harness` 一起拿掉 |
| `make_placeholders.py` | 產生來源的灰版佔位圖（寫 TUNNEL TELLER） | 換 | 可當這款灰版的範本；`package.json` `placeholders` 指向它 |
| `build_cover_art.py` | 再上一代的封面產生器 | 換 | step 7b 改成這款的 |
| `symbol_frames_installed.json`、`batch_b_installed.json` | 來源的安裝紀錄 | 刪 | 只描述來源的圖 |
| `design/thumbnail/Silverstars-Logo.png` | 工作室 logo | 留 | 商店圖要用 |
| `.storybook/` | 沒有 story | 留 | port 改 6067；沒實際開過 |
| `package.json` | 名稱 yacht-party、dev 3067、storybook 6067 | 換 | 已改；`cast`／`placeholders` 兩個 script 指向上面要換的工具 |
| `loader.gif`、`stake-engine-loader.gif`（app 根目錄，17／30 bytes） | 模板留下的路徑文字檔 | 留 | 沒有東西讀；不出包 |

## 2026-12-04 第二步（灰階過渡版）之後的狀態

- **已換成這款的**：`config.ts`（`sync_math_config.mjs` 後半重寫）、`devBooks.json`（`build_playtest_stub_data.py --dev-only`，全部來自 YachtParty 的 smoke books）、`types.ts`、`typesBookEvent.ts`、`bookEventHandlerMap.ts`（EVENTS.md 22 種事件全有 handler；來源 8 個已退：coinReveal、potMultiplier、cloverKey、bonusUnlock、bonusDrop、bonusCollect、bonusCollector、bonusVault）、`stateGame`／`stateFx`、`Symbol.svelte`、`BonusBoard.svelte`、新增 `YachtFx.svelte`、`BonusPanel` 文字、`LoadingScreen` 三張卡、買特色選單（Buy FREE GAME／Buy BONUS／EXTRA BET）、`betModeMeta`、`socialTerms`、規則頁／賠率表、16 語文案（來源遊戲專用的 39 個鍵已刪）。
- **轉灰沿用、記在 INTERIM.md 的**：背景、盤框、下注列零件、兩個角色、轉場、面板、大獎牌、音效。
- **還是來源遊戲、沒動的**：`Cast.svelte`／`castSpine43`／`castDrawn`（礦工＋出納的動作表與 hook；本作角色到了要整組換）、`Transition.svelte`（礦坑火花轉場的鏡頭腳本）、`Background.svelte`／`backgroundScene.ts`（礦坑物件動畫）、`check_audio.mjs`／`check_symbol_idle.mjs`／`check_cast_spine.mjs`（仍是 INHERITED 擋下）。
