# Hypno Monkey 圖騰逐格生圖單（2026-11-20）

house-rules C1b：大圖騰和 feature 圖騰每個一個 8 張逐格招牌動作，第 1、8 張用現有圖，生圖只畫 2–7。做法照 `wp/.claude/skills/game-reskin/references/frame-animation.md`「圖騰也可以用」。這款**沒有 WILD**（`config.ts` 只有 H1–H5、L1–L4、S）。小圖騰 L1–L4 不做。

重建：`/Applications/anaconda3/bin/python3 build_order.py`。它會重寫參考圖、提示詞、`order_overview.jpg`、`order_items.json`，以及兩款合併的訊息 `new-games/_symbol-frames-rollout/MESSAGE_to_codex_20261120_sumo_hypno.txt`。

## 版面與底色

全部用**範本 A（去背物件，一張四格：1–4、5–8）**。參考圖是遊戲出貨圖 `static/assets/sprites/hypnoSymbols/<sym>.png`（512 px）放大到 1024。

底色依量測決定：量不透明像素中，色相 250–335°、飽和 > 60、亮度 > 60 的比例。

| 圖騰 | 紫色到洋紅佔比 | 底色 |
|---|---|---|
| H3 水晶球 | 68% | **綠 #00FF00** |
| S 漩渦拍 | 26% | **綠 #00FF00** |
| H1、H2、H4、H5 | 0% | 洋紅 #FF00FF |

**注意**：`symbol_frames.py` 的 `load()` 只認洋紅（`frame_anim.key`）。H3、S 收圖時要先自己做綠色去背，再交給對位步驟。不要先把綠底換成洋紅再丟進工具，紫色主體貼著洋紅一樣會被吃掉（坑 12）。

## 六個圖騰

| 圖騰 | 動作（檔名） | 不動的部位（對位用） | 會超出格子 | 遊戲疊在上面的東西 |
|---|---|---|---|---|
| H1 魔術高帽 | `h1-hat-pop`：折疊歌劇帽，帽身先壓扁，再彈起拉高到約 1.4 倍、頂端外擴，回彈 | 帽簷 | 帽身最高約帽高的 0.4 | 沒有 |
| H2 漩渦棒棒糖 | `h2-lolly-boing`：糖棍像彈簧彎下去，糖盤甩到右上（軟糖般變形）再彈回；漩渦不轉 | 糖棍下三分之一 | 糖盤往右上約 0.25 | 沒有 |
| H3 水晶球（紫，綠底） | `h3-crystal-mist`：球裡升起一縷白霧，捲成一個大漩渦再散掉 | 黃銅底座、球的外框、兩個反光點 | 不會 | `SymbolIdleAccents` 在球面畫兩顆繞圈的淡色墨點 |
| H4 手搖鈴 | `h4-bell-ring`：鈴身像果凍被搖得變形、鈴口張開，鈴錘左右甩出鈴口 | 木柄、鈴頂 | 鈴錘稍微出鈴口 | `SymbolIdleAccents` 在鈴口兩側畫兩道墨線弧 |
| H5 剝一半的香蕉 | `h5-banana-peel`：三片皮往外攤開垂下、果肉伸直拉長，再啪地合回 | 還包著皮的下半段 | 果肉約 0.2 | 沒有 |
| S 漩渦拍 SCATTER（紫，綠底） | `s-paddle-wind`：漩渦盤先縮、再轉緊鼓起到約 1.1 倍、再鬆開 | 太陽芒、木柄、緞帶 | 不會（鼓到剛好碰到太陽芒的金邊） | 緞帶上的 **SCATTER 是畫在原圖上的**；`SymbolIdleAccents` 在盤上畫一道淡色弧 |

## 出貨圖從哪來、要注意的事

- **H1–H5**：出貨圖由 `design/build_hypno_symbols.py` 從 `design/board_preview_v5_6x5/symbols/*.png` 等比放大到 420 px、置中在 512 畫布。**這些來源只有 80–127 px**（H1 111×96、H2 80×103、H3 83×99、H4 94×104、H5 100×97、S 127×102），所以遊戲裡的圖本來就偏軟。提示詞寫了「畫一樣簡單的形狀、線要乾淨」，生圖還是會比第 1、8 張（遊戲原圖）銳利。收圖後先把每一格縮到和原圖相同的有效解析度再放大回來，或輕微模糊，連播檢查會不會閃。
- **S**：出貨圖是 11-18 的 `s.png`＝漩渦拍＋程式畫的太陽芒（`design/scatter_badge/build_scatter_badge.py`，拍子左移 20 px）＋緞帶。參考圖用的是出貨圖，不用 `scatter_badge/src/s.png`（那張頂端被切平，位置也差 20 px）。SCATTER 字已用 `build_order.py` 的 `blank_letters()` 從參考圖塗掉，因為提示詞要生圖畫空白緞帶。收圖後太陽芒、木柄、緞帶（字一起）都用出貨圖的像素，只從生圖取漩渦盤。

## 遊戲疊在圖騰上的東西

- `SymbolIdleAccents.svelte` 會在 H3、H4、S 上畫小墨點和弧線。逐格動作播放時要關掉，或確認不會和畫出來的霧、鈴錘、漩渦打架。
- 中獎時走 `SymbolWinAnim` → `SymbolArtMesh`（依名稱做網格變形），接著石化碎裂（`Crumble`／`SymbolFragments` 用 assetKey 的貼圖），S 不石化。逐格只用在停盤和落地，不改中獎這條路。
- `design/hypno-symbols-manifest.json` 存了每個圖騰的外框 hull，`check_symbol_idle.mjs` 會檢查動作不出格（±0.505 格）。H1、H2、H5 會超出格子，接進遊戲時要更新它，或讓逐格動作走自己的檢查。

## 沒有開單的：懷錶倍數

`static/assets/sprites/hypnoWatches/watch-t1..t5.png` 是倍數物件，這批**沒有開單**，原因：

- 它不在 `SYMBOL_INFO_MAP` 裡，佔格時 `Symbol.svelte` 不畫圖騰。
- 由 `MedusaThrow.svelte` 畫，已經有自己的落下、敲擊、碎裂演出。
- 五個等級是同一張 `design/watch_art/source-bronze.png` 用 `build_tiers.py` 改色出來的。
- 錶面整面是數值區。

會動的只剩錶冠和吊環，太小（frame-animation.md「會動的部分太小就不要做成逐格」）。要做的話得重新設計，例如加一個會彈開的錶蓋，這要 Stone 決定。

## 接進遊戲要注意

- 現有程式動作在 `src/game/symbolIdleMotion.ts`（帽子傾斜、棒棒糖擺、鈴搖等）。逐格只取代停盤招牌動作那一段，待機循環照舊。
- 收圖後用 `wp/.claude/skills/game-reskin/scripts/symbol_frames.py`。範本是 Pickle Panic 的 `process.py`。必查：分寬、高量主體大小；數洋紅殘留（綠底的那兩個改數綠色殘留）；疊回時只在「這張＝靜止張」的像素用遊戲圖。
