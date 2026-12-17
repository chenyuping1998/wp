# Tan Lines — 繼承清單（2026-12-16 scaffold）

來源：`wp-aurum/apps/AurumTower`（branch `aurum-tower` bcdc2248；Aurum Tower／Wild Alchemy 11-17 已上線、不動）。數學：`math-sdk/games/aurum_tower` → `math-sdk/games/tan_lines`（只複製程式與輪帶，library 重跑）。
規格：`new-games/tan-lines/SPEC.md`。每一行標 **換／留／刪／改**；打包前（step 6）每一行都要結清。

| 項目 | 現在是誰的 | 處理 | 狀態 |
|---|---|---|---|
| 名稱、package、開發埠 | Aurum（aurum-tower、3062／6062） | 改：`tan-lines`、3069／6069；`app.html`、規則頁標題 | ✅ 12-16 |
| `design/ship.sh` | Aurum（wp-aurum、aurum_tower、20,000×、`--filter wild-alchemy` 其實對不到 package） | 改：wp-tanlines、tan_lines、25,000×（比對 `max_win:` 鍵、各模式一致）、`--filter tan-lines`、rg 防呆、Aurum／煉金字樣進污染字表、舊素材資料夾加 alchemy／alchemist／homunculus、角色 manifest（沒有就 FAIL）、商店圖四張、staged math 必須等於 library | ✅ 12-16 |
| `design/sync_math_config.py` | Aurum（aurum_tower、前端 id WildAlchemy／wild_alchemy） | 改：tan_lines、TanLines | ✅ 12-16 |
| `pick_dev_books.py`、`sync_story_books.py`、`stage_frontend.py`、`package_manifest.py`、`check_math_bundle.py`、`check_rules_match_wins.mjs`、`build_playtest_stub_data.py` | 讀 Aurum 的數學／上傳資料夾 | 改：路徑換成 tan_lines／TanLines／tanlines-playtest | ✅ 12-16 路徑；dev books 待數學 |
| 規則回歸 `new-games/aurum-tower/qa/regress_books.py` | Aurum 兩檔購買 | 換：複製成 `new-games/tan-lines/qa/regress_books.py`，加四檔購買、DRAW、POWER SERVE、25,000× | 待數學 |
| `design/` 底下 Hard Time／Capo／Hot Miami／Aurum 的美術與音效工作腳本（build_*、generate_*、install_*、cut_*、check_cast_*、check_capo_win_audio、check_wild_alchemy_audio…） | 更早的來源 | 刪：新美術進來、`package.json` 與其他腳本不再引用時刪；刪之前 `grep` | 待換皮 |
| 其他 `design/check_*`（undefined_refs、assets_exist、sprite_keys、symbol_weight、social_words、symbol_motion、reel_motion、anticipation、symbol_idle、idle_breathe、idle_sway、source_art、sounds、reel_stop_sound） | 檢查程式結構，部分讀 Aurum 素材清單 | 留；換圖、換文案後重跑，第一次用先塞一個錯的確認會響 | 待換皮 |
| 符號圖（`static/assets/sprites/wildAlchemy`）、L1–L4 煉金符號牌 | Aurum | 換：H1–H4 四位選手頭到腰半身卡、L1–L4 A K Q J 光字母（C7）、Scatter 救生員塔（C6 放射星盤＋紅緞帶）、WILD 金卡 | 待美術 |
| 符號落地／中獎／待機動作表（`symbolLandMotion.ts`、`symbolWinMotion.ts`、`symbolIdleMotion.ts`）、逐格招牌動作 | Aurum 物件 | 換：照新物件重定；每個大圖與 Scatter 有逐格招牌動作（C1b） | 待美術 |
| 背景（`wildAlchemyScene/mg`、`fg`、`sceneLayout.json`、`SceneLife.svelte`） | Aurum 實驗室／塔頂 | 換：SPEC 第 2 節白天預賽球場／夜間決賽，拆物件、自己會動 | 待美術 |
| 盤框、大格框、HUD（`wildAlchemyHud`、`LadderHud`、`hudLayout.ts`）、大獎五級、轉場（`wildAlchemyScene/transition`） | Aurum | 換：記分板、賽程表階梯、沙塵、開燈轉場 | 待美術 |
| 扣殺變 WILD 演出（`WildTransfer.svelte`、霧） | Aurum 煉金霧 | 改：沙塵蓋住、球砸進盤面；失敗＝司線紅旗；節奏照 Aurum（SPEC 第 0 節） | 待美術 |
| 角色（`castSpine43/alchemist`、`homunculus`、`CastAlchemy.svelte`、`castRig43.ts`、`castSpine43.ts`） | Aurum 老術士／人造人 | 換：MG 王牌攻擊手、FG 決賽對手隊長；spine-motion-kit＋大動作手繪逐格；動作表 SPEC 第 3 節 | 待美術 |
| 音效、音樂（`static/assets/audio/tan_lines`、`sounds.json`／`sounds.wav`） | Tan Lines（合成，design/generate_tan_lines_audio.py） | 已換（12-17） | 已換 |
| 字型（Saira） | Aurum | 換：待樣張一起定；換完跑 16 語字型覆蓋 | 待樣張 |
| 配色常數（`uiTheme.ts`、`palette.ts`） | Aurum 紫金 | 換 | 待樣張 |
| 規則頁、賠率表、購買卡、開場卡文案（`ModalGameRules`、`ModalPayTable`、`ModalBuyBonus`、`IntroFeatures`、`i18nText.ts`、`rulesText.ts`、`featureRules.ts`、16 語） | Aurum（兩檔購買、20,000×） | 換：名稱、加注 WARM UP／POWER SERVE、四檔購買含 DRAW 神秘、25,000×、選手名 | 待數學定價 |
| 模式資料（`betModeMeta.ts`） | Aurum 三個模式 | 改：base、ante、power、bonus、round16、draw、semifinal（名稱待定） | 待數學 |
| 下注列（`MummyBar.svelte`、`mummyBarGeometry.ts`、`BarIcon.svelte`） | Aurum 11 月版 | 改：照 Fishnet 最新的第三版（D2、D10／B17 字級） | 待移植 |
| 工作室 logo 讀取畫面 | 我們的 | 留 | — |
| favicon（`static/favicon.svg`） | Aurum | 換 | 待美術 |
| 商店圖腳本 | Aurum（在 new-games/aurum-tower/art/tools） | 換：`design/build_store_art.py`，TanLines-*；縮圖只放 MG（G1b） | 待美術 |
| `design/UPLOAD_README.md` | 沒有 | 新寫：發行範圍只上 Stake | 待打包 |
| 共用 packages | Aurum 11 月（含 banandit 空白鍵查餘額） | 移植 Fishnet 12 月的共用修正（下方） | ✅ 12-16（下方） |
| Aurum 上線後其他款才有的修正（幣別 A18、中獎四位 A19、D9／B15、G10／B16、D10／B17、開轉卡頓盤面鍵、平塗格 C7、bar_checks） | 不在 Aurum 裡 | 移植：preflight 列出的每一條 | 見 preflight 報告 |

## 共用 packages 移植（12-16）

對 `wp-fishnet`（branch `fishnet-fatale`，Fishnet Fatale、最新）的 packages 三方合併（共同祖先 04d1d2fe）；`git apply -3` 留下 16 個檔衝突，全部手合。兩邊各自的修正都留：

- 從 Fishnet 拿來：`Popup` 不再把面板畫第二份（相撲猴 iPhone 12 當機，B16）、`textureMemory.ts`＋`InitialiseApplication`（貼圖記憶體回收，預設不開，要在 app 設 `setTextureMemory`）、`stateConfig`／`stateUrl`（`useJurisdictionSocial` 社交字從 authenticate 讀、`replayAmountFallback` 重播金額後備值，兩個都預設關）、`requireAffordablePlay`（每條入口送出前查餘額，含購買價）、購買確認先查餘額、`turboLevel`／`turbo.ts`／`cycleTurbo`（預設一段，照舊）、`reelFallInLeadMs`、開轉請求跟盤面離場同時送（Obsidian 11-17）、自動轉與下注選單的字位、下注列按鈕一排的主題鍵（`inkCenter.ts`、`barCellPlates`、`barMessage`、`barCapButtonScale` 等，預設不開）、下注列字級、hover 用 `plateBlend` 疊加光（另有 `hoverRimOnly`）、`valuePop`、`labelHoverColor`。
- Aurum 自己的、保留：`UiSprite` `tint ?? 0xffffff`（轉完圓鈕回全亮）、`buttonCornerRadius`、方向鍵在視窗開著時不改注（Engine [222]）、選單／面板開著不連轉（[228]）、`createIntermediateMachineBet`（banandit 版，兩邊相同）、自訂下注列行為匯出（wp-dragon 80395e5e，現在多匯出 `cycleTurbo`）、`smallViewportReadouts`、重播摘要小螢幕三欄＋短標、flank 時的重播位、`UiLabel` `centerGroup`／`stackedTextScale`、`externalFreeSpinCounter`、`barTurboInset`、`buyBonusYFraction`、`buyBonusHideInFreeSpins`、BUY 轉盤 `buyBonusHoverSpinSpokes`（取代 Rays）、`rgsFetcher`、`createReelForCascading` 用盤面索引。
- 手合，一處一行：
  - `theme.svelte.ts`：Aurum 版被排成兩格空白＋雙引號，先用 prettier 轉回 tab 再三方合；`hoverPlateLight` 取 Fishnet（含 `hoverRimOnly`）；`buttonCornerRadius`（Aurum）與 `barCapButtonScale`（Fishnet）並存；`stepperLayout`／`buyBonusHideInFreeSpins` 兩邊同值取 Fishnet 註解；乾淨合併後重複的 `buyBonusDisabledFill`、`customLayout`、`customLayoutOwnsReplay`、`barReadoutOffsetY`、`stackedTileTextOffsetY` 各留一份；`portraitStepScale` 併進 Fishnet 的 `portraitStepButtonScale`。
  - `components-ui-pixi/index.ts`：取 Fishnet（多匯出 `cycleTurbo`）。
  - `UI.svelte`、`LabelWin`：兩邊同碼，取 Fishnet 寫法。
  - `UIDefault`：取 Fishnet（`compactBottomSmallFallback`），留 Aurum 的 customLayout 註解。
  - `ButtonBuyBonus`：停用色取 Fishnet（`buyBonusDisabledTint ?? 0x767670`）。
  - `EnableShortcuts`：取 Aurum（`event.repeat` 之外再加 `stateModal.modal === null`）。
  - `LabelBet`：`centerGroup`（Aurum）與 `pop`（Fishnet）都傳。
  - `UiLabel`：props 取聯集；疊字用 Aurum 的 `stackShift` 外層（已含 `stackedTileTextOffsetY`），拿掉 Fishnet 的 `tileTextY` 免得位移算兩次；數值乘 `popScale`、加 `valueTint`。
  - `UiButton`：外框用 `plateActive`（Fishnet）＋`buttonCornerRadius`（Aurum）；hover 取 Fishnet（`hoverRimOnly` 分支、`plateBlend="add"`）；沒有底圖的亮框留 Aurum 的圓角矩形。
  - `UiSprite`：`tint ?? 0xffffff`（Aurum）＋`rotation`／`plateBlend`（Fishnet）；Aurum 多轉送的 `blendMode` 照 Fishnet 拿掉（Tan Lines 用自己的下注列，不經過它）。
  - `LayoutBottomBar`：讀數縮放 `smallReadouts ? 0.85 : uiTheme.readoutScale`；位移兩種鍵都讀（`barReadoutOffsetY ?? readoutOffsetY`）；flank 幾何取 Fishnet（Win→步進鈕那格留給 `barMessage`；Aurum 是把 Balance／Win 撐寬，兩者互斥），`STEP_R` 留 Aurum 含 `railButtonScale` 的算法（按鈕實際大小），留 Aurum 的 flank 重播位與 `centerGroup`；重播摘要兩邊各寫一份，留 Aurum 的（小螢幕三欄、短標）再加 Fishnet 的 `barHideCapRule`／`cellPlatesOn` 濾線；乾淨合併多出的 `UiLabel` import 和一個 `{/if}` 刪掉。
  - `LayoutPortrait`：步進鈕縮放用 `portraitStepButtonScale`；免費轉計數加 Aurum 的 `externalFreeSpinCounter`，留 Fishnet 註解。
  - `stateConfig`／`stateUrl`：取 Fishnet；Aurum 的 `useRgsSocialCasino`（同義、沒人用）刪。
  - `createPrimaryMachines`：取 Fishnet（`requireAffordablePlay`＋請求與離場同送）；Aurum 手算購買價的守門不需要了，`betCost()` 本身已含購買倍數。
- `components-ui-html`、`components-ui-pixi` 的 `i18n/messagesMap/{en,zh}.ts` 照 Fishnet 刪：兩邊 `index.ts` 早已內含 16 語（含原本的 MASTER VOLUME／SETTINGS），沒有檔案 import 它們。
- `pixi-svelte/dist/textureMemory.{js,d.ts}`：Fishnet 的 commit 沒帶（`dist/` 在 .gitignore，只存在 wp-fishnet 磁碟上），少了它 dev server 載不起來；從 src 重新轉譯後與 wp-fishnet 那份逐字相同，`git add -f` 收進來。
- app 端只改一行：`uiTheme.ts` `portraitStepScale` → `portraitStepButtonScale`（0.55 不變）。
- 畫面上唯一的差別：買 FEATURE 那一局，下注列 BET 顯示購買價（$1 買 100× 顯示 $100.00，`qa/1216-packages/compare/bar_bought_round_after.png`），局末回 $1.00；以前整局顯示 $1.00（由原本 `betCostMultiplier` 只算 activate 推得，沒截圖）。這是 Fishnet `betCost()` 含購買倍數的結果，Fishnet 自己的下注列也一樣，先照 Fishnet；要回到 $1.00，改 `MummyBar.svelte` BET 數值那行（約 856 行）不用 `betCost()`。
- 驗證：`check:types` 0 錯（只看 app 的檔；故意在 `LayoutBottomBar` 放一個型別錯它也照樣 0，所以另對 components-ui-pixi、state-shared、utils-xstate、pixi-svelte、components-ui-html、components-shared 各跑 svelte-check。剩下的錯都不是這次合出來的：`$app/state`／`$env`／`pixi.js`／Lingui 設定找不到（單包跑的環境）、`strokeThickness`、`pixi-svelte` 的 `App` 重複匯出、`EnableHotkey` `tagName`、`UiButton` `iconText` 宣告順序（Fishnet 原有）、`LayoutBottomBar` `REPLAY_END` 宣告順序與 `Authenticate` 型別（Aurum 原有）；兩個宣告順序都在惰性 `$derived` 裡，執行不會錯）；1440×900、390×844 前後各走一遍（開場卡→空白鍵三轉→hover 轉／turbo／自動／BUY→下注選單→BUY 選單→自動轉面板），版面相同、零頁面錯誤、hover 會亮、轉完圓鈕全亮；截圖在 `new-games/tan-lines/qa/1216-packages/`。下注列是 app 自己的 `MummyBar`，這些只證明 app 沒被動到，上面手合的共用元件一個都沒畫出來。
- 待做：app 端開 `setTextureMemory` 並跑 `phone_memory_probe.py`（B16）；下注列換 Fishnet 第三版（上表）；共用 `LayoutBottomBar`／`LayoutPortrait`／`UiLabel`／`UiButton`／`ButtonBuyBonus` 的手合在 Tan Lines 畫面上看不到（`customLayout: MummyBar` 全方向接手），只驗過編譯；mock 買 FEATURE 只收 $1、出主遊戲盤（mock 的限制，等數學 dev books）。
