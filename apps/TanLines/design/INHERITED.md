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
| 音效、音樂（`static/assets/audio/wild_alchemy`、`sounds.json`／`sounds.wav`） | Aurum（合成） | 換：SPEC 第 4 節 | 待音效 |
| 字型（Saira） | Aurum | 換：待樣張一起定；換完跑 16 語字型覆蓋 | 待樣張 |
| 配色常數（`uiTheme.ts`、`palette.ts`） | Aurum 紫金 | 換 | 待樣張 |
| 規則頁、賠率表、購買卡、開場卡文案（`ModalGameRules`、`ModalPayTable`、`ModalBuyBonus`、`IntroFeatures`、`i18nText.ts`、`rulesText.ts`、`featureRules.ts`、16 語） | Aurum（兩檔購買、20,000×） | 換：名稱、加注 WARM UP／POWER SERVE、四檔購買含 DRAW 神秘、25,000×、選手名 | 待數學定價 |
| 模式資料（`betModeMeta.ts`） | Aurum 三個模式 | 改：base、ante、power、bonus、round16、draw、semifinal（名稱待定） | 待數學 |
| 下注列（`MummyBar.svelte`、`mummyBarGeometry.ts`、`BarIcon.svelte`） | Aurum 11 月版 | 改：照 Fishnet 最新的第三版（D2、D10／B17 字級） | 待移植 |
| 工作室 logo 讀取畫面 | 我們的 | 留 | — |
| favicon（`static/favicon.svg`） | Aurum | 換 | 待美術 |
| 商店圖腳本 | Aurum（在 new-games/aurum-tower/art/tools） | 換：`design/build_store_art.py`，TanLines-*；縮圖只放 MG（G1b） | 待美術 |
| `design/UPLOAD_README.md` | 沒有 | 新寫：發行範圍只上 Stake | 待打包 |
| 共用 packages | Aurum 11 月（含 banandit 空白鍵查餘額） | 移植 Fishnet 12 月的共用修正（下方） | 待移植 |
| Aurum 上線後其他款才有的修正（幣別 A18、中獎四位 A19、D9／B15、G10／B16、D10／B17、開轉卡頓盤面鍵、平塗格 C7、bar_checks） | 不在 Aurum 裡 | 移植：preflight 列出的每一條 | 見 preflight 報告 |
