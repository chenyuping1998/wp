# Fishnet Fatale — 繼承清單（2026-12-13 scaffold）

來源：`wp-delft/apps/DelftTulips`（branch `delft-tulips` 7908239d，Delft Tulips 已上線、不動）。數學：`math-sdk/games/delft_tulips` → `math-sdk/games/fishnet_fatale`。
規格：`new-games/fishnet-fatale/SPEC.md`。每一行標 **換／留／刪／改**；送審前（step 6）每一行都要結清。

| 項目 | 現在是誰的 | 處理 | 狀態 |
|---|---|---|---|
| 名稱、package、開發埠 | Delft（delft-tulips、3063） | 改：`fishnet-fatale`、3068 | ✅ 12-13 |
| `design/ship.sh` | Delft（wp-delft、delft_tulips、20,000×、Delft 角色 manifest、Delft 商店圖檔名） | 改：wp-fishnet、fishnet_fatale、25,000×、讀 `design/cast/runtime-manifest.json`（沒有就 FAIL）、FishnetFatale 商店圖檔名；污染字表加上 Delft 字樣 | ✅ 12-13 |
| `design/sync_math_config.mjs` | Delft（delft_tulips、前端 id obsidian_sun） | 改：fishnet_fatale | ✅ 12-13 |
| `design/check_audio.mjs` | 讀 `new-games/delft-tulips/audio/validation.json` | 改：讀 `new-games/fishnet-fatale/audio/`；音效全換後重寫清單 | 路徑 ✅、清單待音效 |
| `design/check_cast_revision.mjs` | 讀 Delft 的 `cast_obsidian/runtime-manifest.json` | 改：新角色進來時改成讀 `design/cast/`；在那之前它驗的是 Delft 角色，不算數（ship.sh 的角色檢查會擋） | 待角色 |
| `design/pick_dev_books.py` | 讀 `games/delft_tulips` | 改：fishnet_fatale | 待數學 |
| 其他 `design/check_*`（animation、assets、background、motion、multiplier、pearl_timing、presentation、social_words、string_literals、symbol_idle、tumble_rule、undefined_refs、font_coverage） | 檢查的是程式結構，不綁 Delft 資料 | 留；換圖、換字型、換文案後重跑，第一次用先塞一個錯的確認會響 | 待換皮 |
| `design/` 底下 Delft／Dragon／Hypno 的美術工作資料夾（art1109、art1112、cast_dragon、cast_obsidian、delft、board_preview_*、style_study_four、demedusa_1028…） | Delft 與更早的來源 | 刪：新美術進來、腳本不再引用時刪；刪之前 `grep` 有沒有人 import | 待換皮 |
| 符號圖（`static/assets/sprites/dragonSymbols`）、符號逐格動作（frames） | Delft 鬱金香 | 換：SPEC 5.2 的 H1–H4、L1–L5、Scatter；每個大圖與 Scatter 有逐格招牌動作（C1b） | 待美術 |
| 符號落地／中獎／待機動作表（`symbolIdleMotion.ts`、`symbolFrameAct.ts`；`SymbolIdleAccents.svelte` 12-13 已刪：只剩程式畫的 S 光弧，違反 A21） | Delft 物件的動作 | 換：照新物件重定（高跟鞋不該繼承鬱金香的開花） | 待美術 |
| 每個符號的顯示比例常數（`artGeometry.json` 等） | Delft 圖的比例 | 換：新圖量過再填（量法留） | 待美術 |
| 倍數物件（`pearl_t1..t5`、`bloom`、`MedusaThrow.svelte` 的 bloom 演出） | Delft 鬱金香球根開花 | 換：水鑽籌碼 5 級；落地演出改成籌碼落桌＋水鑽閃 | 待美術 |
| 背景（`dragonBackground`、`dragonArt/bg`、`backgroundScene.ts`） | Delft 運河＋畫室 | 換：SPEC 5.4 霓虹秀場／午夜酒廊，拆物件 | 待美術 |
| 盤框、井、計數牌、TOTAL 徽章、大獎橫幅、開場三張、FS 開場／結束卡、購買卡圖（`dragonArt/*`） | Delft | 換 | 待美術 |
| 轉場（`portal_in/out`、`Transition*.svelte`） | Delft | 換 | 待美術 |
| 角色（`dragonCast` atlas、`dragonKing*`／`dragonPrincess*` 骨架資料、`dragonCastScene.ts`） | Delft 太陽祭司／羽蛇女祭司 | 換：頭牌＋酒廊歌手；待機骨架（spine-motion-kit）＋大動作手繪逐格（SPEC 6.2） | 待美術 |
| 角色動作表 | Delft（idle 2.05、cast 0.85、ready 0.52／1.02、transform 1.6） | 留時間軸（SPEC 6.2），動作內容換 | 待角色 |
| 音效、音樂（`static/assets/audio/dragon`，92 個） | Delft | 換：SPEC 7 全部錄音原創；開發期可暫用，打包前全換（check_audio 擋） | 待音效 |
| 字型（Rye、Ultra、TitanOne、Nunito） | Delft 與更早 | 換：六〇年代拉斯維加斯感的標題字＋清楚的數字字（OFL）；換完跑 `check_font_coverage` 16 語 | 待定 |
| 配色常數（`uiTheme.ts` 的 cobalt／navy／gold／Delft white） | Delft | 換：SPEC 5.2 色票 | 待樣張 |
| 規則頁、付費表、購買卡文案（`ModalGameRules.svelte`、`ModalPayTable.svelte`、`ModalBuyBonus.svelte`、i18n 16 語） | Delft（寫著 Delft Tulips、2 張購買卡） | 換：名稱、5 張購買卡、FS 局數依模式（10／15／20）、MIDNIGHT GALA 籌碼 ×10 以上、25,000× | 待數學定價 |
| 模式資料（`betModeMeta.ts`） | Delft 四個模式 | 改：六個模式（base、ante、matinee、bonus、super_bonus、gala） | 待數學 |
| 下注列（`MummyBar.svelte`、`BarConsoleArt.svelte`、`bar_strip.png`） | Delft 版（12-03 前） | 改：照 Ahoy Sweetheart 12-07 的相撲猴式重排（SPEC 0 #12）＋ D10／B17 字級＋重播列等移植；圖換 | 待移植 |
| 工作室 logo 讀取畫面（`WildPartyLoader.svelte`、`loader.gif`） | 我們的 | 留 | — |
| favicon（`static/favicon.*`） | Delft | 換 | 待美術 |
| 商店圖腳本（`design/build_store_art.py`、`design/delft/build_store_art.py`） | Delft | 換：新腳本，檔名 FishnetFatale-*；縮圖只放頭牌 | 待美術 |
| `design/UPLOAD_README.md` | Delft | 換：寫這款、發行範圍：只上 Stake | 待打包 |
| 送審說明 | — | 不送審（SPEC 0 #15）；要送時再寫 | — |
| Delft 12-03 之後其他遊戲才有的修正（幣別表 A18、中獎四位 A19、D9／B15、G10／B16、D10／B17、bar_checks、Starboard 自查） | 不在 Delft 裡 | 移植：preflight 列出的每一條 | 見 preflight 報告 |

## 共用 packages 移植（12-13）

對 `wp-banandit`（Tunnel Teller、Ahoy Sweetheart 所在、最新）的 packages 三方合併（共同祖先 3c00577a）；兩邊各自的修正都留：

- 從 Banandit 拿來：`Popup` 不再把面板畫第二份（相撲猴 iPhone 12 當機，B16）、`textureMemory.ts`＋`InitialiseApplication`（貼圖記憶體回收，預設不開，要在 app 設 `setTextureMemory`）、`stateConfig`／`stateUrl`（社交字從 authenticate 讀、重播金額後備值，兩個都預設關）、按住空白鍵連轉先查餘額（Go Banandit 10-15 審核）、自動轉三個面板與下注選單的字位、下注列按鈕一排（`inkCenter.ts`、`barCellPlates` 等主題鍵，預設不開）。
- Delft 自己較新、保留：`requireAffordablePlay`（每條入口送出前查餘額，含購買模式的價格）、`turboLevel`／`turbo.ts`、`reelFallInLeadMs`、購買確認先查餘額。
- 兩處衝突手合：`LayoutBottomBar` 讀兩種讀數位移鍵名；長訊息照 Delft 捲動、放在牌上時照 Banandit 縮到牌高。`createPrimaryMachines` 留 Delft 的守門。
- `pixi-svelte/dist` 照 Banandit（src 只差這三個檔，等同重編）。
- 待做：編譯與實機驗證（等數學模擬跑完再編，避免同時吃記憶體）；app 端開 `setTextureMemory` 並跑 `phone_memory_probe.py`（B16）。
