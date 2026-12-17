# 繼承清單（Wild Alchemy → Bounty Blade）

2026-11-13 scaffold。每一項標 換／留／刪；送審前（step 6）每一列都要結案。11-14 前端代理結了玩法／事件列，細節見 HANDOFF.md。

## 玩法與事件（全部換）

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 盤面 6×6、50 線、寬轉輪與大格 | `Blocks.svelte`、`WideReels.svelte`、`createAlchemyReel.svelte.ts`、`mergePath.ts`、`constants.ts` | 換：5×5、19 線；整輪展開用大格層的做法改成 1×5 | 已換（11-14，刪除舊檔；createBountyReel） |
| 事件 `wildTransfer`、`bloodPoints`、階梯倍數 | `bookEventHandlerMap.ts`、`WildTransfer.svelte`、`LadderHud.svelte`、`hudLayout.ts` | 換：`fireReel`／`duelReel`／`duelProgress`／`duelSpin`；階梯 HUD 改成 SFG 進度條 | 已換（11-14，過渡版圖） |
| 大獎級距（5 級含 EPIC） | `Win.svelte`、`BigWinFx.svelte`、所有讀 `winLevel` 的地方 | 換：4 級（無 EPIC）＋10–25× 中央大數字＋每級 3 s 撕紙 | 已換（撕紙未做，過渡圖） |
| 時間常數與 TURBO | `refTiming.ts`、`timeScale.ts`、`reelMotion.ts` | 換：套用檔的 `ZHOU_TIMING`；這款 TURBO 會加速整輪演出 | 已換（11-14） |
| 聽牌 | `Anticipation*.svelte`、`anticipationFocus.ts` | 換：整輪火框、一次一輪加轉 1.5 s；SLASH SPIN 五輪同框 | 已換（程式火框，fx 圖未接） |
| FG 進出場、計數 | `FreeSpinIntro/Outro/Counter/Animation.svelte`、`Transition*.svelte` | 換：FG／SFG 兩種、加局 +2／+4／+3、結算畫面 | 已換（過渡板） |
| 購買選單（2 檔） | `ui/ModalBuyBonus.svelte`、`betModeMeta.ts`、`buyIcon.ts` | 換：4 檔（60／60／100／200） | betModeMeta 已換；購買選單畫面未換（草稿 drafts_1114） |
| 開發用 book | `src/dev/devBooks.json`、`design/build_playtest_stub_data.py`、`sync_story_books.py` | 換：參考 322 局＋自己的 book | 未處理 |
| 數學設定同步 | `design/sync_math_config.py`、`src/game/config.ts` | 換：指向 `bounty_blade` | 已換（11-14） |

## 美術與音效（全部換；不沿用來源）

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 符號圖、符號待機／落地／得分動作表 | `static/assets/sprites`、`symbolIdleMotion.ts`、`symbolLandMotion.ts`、`symbolWinMotion.ts`、`symbolParts.ts` | 換（每個動作要適合新物件） | 未處理 |
| 側邊角色 rig 與動作表 | `static/assets/castSpine43/{alchemist,homunculus}`、`CastAlchemy.svelte`、`castMotion.ts`、`castRig43.ts`、`castPlacement.ts` | 換：浪人、女忍者；動作表見 SPEC 第 4 節 | 未處理 |
| 背景與場景物件 | `Background.svelte`、`SceneLife.svelte`、`sceneLayout.json`、`assetsScene.ts` | 換（引擎留、內容換） | 未處理 |
| 框、Logo、HUD、色票 | `BoardFrame.svelte`、`assetsHud.ts`、`palette.ts`、`ui/uiTheme`、`cornerLogo.ts` | 換 | 未處理 |
| 轉場、開場卡、loading | `TransitionAnimation.svelte`、`ui/IntroFeatures.svelte`、`LoadingScreen.svelte` | 換 | 未處理 |
| 音效與 BGM | `static/assets/audio/wild_alchemy/`、`sounds.json`、`sounds.wav`、`sound.ts`、`design/generate_wild_alchemy_audio.py` | 換（對每個姊妹作比 sha，不可相同） | 未處理 |
| 字型 | `fonts.ts` | 換或確認授權後留 | 未處理 |
| favicon、頁面標題 | `static/`、`src/app.html` | 換 | 未處理 |
| 商店圖 | `design/build_cover_art.py`、`build_store_cast_thumbnail.py` | 換（縮圖只放一個角色、不可有武器特寫） | 未處理 |

## 文案

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 規則、賠率表、購買卡、開場卡文字（16 語） | `rulesText.ts`、`rulesCommon.ts`、`featureRules.ts`、`i18nText.ts`、`src/i18n`、`ui/ModalGameRules.svelte`、`ui/ModalPayTable.svelte` | 換；文案對 books 驗 | 未處理 |
| social 模式用字 | `socialTerms.ts`、`design/check_social_words.mjs` | 留機制、換詞表內容 | 未處理 |

## 留下來的

| 項目 | 位置 | 處置 |
|---|---|---|
| 工作室 logo 的 loader | 共用 loader（layout 有 import，刪之前先 grep） | 留 |
| 下注列第三版 | `ui/MummyBar.svelte`、`mummyBarGeometry.ts` | 留版型、換這款的衣服 |
| 重播、續局、餘額不足、快捷鍵等過審行為 | `ReplayModeGuard.svelte`、`ResumeBet.svelte`、共用 packages | 留 |
| spine-core 4.3 runtime | `src/vendor` | 留 |

## 工具（讀的是誰的資料）

| 項目 | 現況 | 處置 | 狀態 |
|---|---|---|---|
| `design/ship.sh` | 路徑 `wp-alchemy/apps/WildAlchemy`、`GAME=wild_alchemy`、回歸跑 `new-games/wild-alchemy/qa/regress_books.py`、build filter `wild-alchemy`、污染字清單是 Hard Time 的 | 換：路徑、遊戲名、封頂、回歸改 `math-sdk/games/bounty_blade/design/regress_reference.py`、污染字加 `alchemy|alchemist|homunculus|wild_alchemy` | 未處理（**改好之前不要跑**） |
| `design/check_*`（33 支） | 多數是 Capo／Hard Time／Wild Alchemy 的機制與素材（`check_capo_win_audio.py`、`check_wild_alchemy_audio.py`、`check_rules_match_wins.mjs`、`check_math_bundle.py` …） | 逐支看：讀哪個路徑、驗誰的機制；不適用的刪，不可留著綠燈 | 未處理 |
| `design/build_*`（Capo／Hard Time 時代的角色與素材腳本） | 這款用不到 | 刪 | 未處理 |
| `package.json` 的 `build` 鏈 | 串了來源的檢查 | 換成這款的閘門 | 未處理 |

## 過渡素材

還沒有（新圖未到之前的灰階過渡版做出來時，列在 `design/INTERIM.md`，送審前要清空）。
