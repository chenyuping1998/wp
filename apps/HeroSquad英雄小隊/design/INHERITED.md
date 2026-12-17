# 繼承清單（Hairpin Heat front v9 → Loot Knight）

2026-12-04 scaffold 時列。每一行要在送審前處理完（換／留／刪）。Hairpin 自己的繼承歷史在 `INHERITED_HairpinHeat.md`。
需求單：`E:\stake\proposals\LootKnight像素地城\`。

## 玩法與事件（數學全等：事件與時間軸結構留，演出換）

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 賽車 `carReel`（CAR） | `CarRun.svelte`、`carTimeline.ts`、`car/` 圖集 | **換**：衝刺斬（騎士拔劍蓄力→往下衝→鋪 WILD 石磚→倍數寶石）。停格表、順序表照用 | 未處理 |
| 對決 `duelReel`（VS） | `DuelReel.svelte`、`duelTimeline.ts`、`castbig/*_lose` | **換**：魔王戰（騎士上、魔王下）；`hitFeel` 定格留 | 未處理 |
| 額外一圈（KILL）＋10 格進度條 | `SlashReel.svelte`、`slashTimeline.ts`、`SlashMeter.svelte` | **換**：寶箱連開、10 把鑰匙 | 未處理 |
| WILD 方格小旗 | `wildPennant.ts`、`symbolFrames/wild_pennant_*` | **換**：WILD 小火苗（同停格） | 未處理 |
| 獎圖逐格引擎 | `symbolFrameAct.ts`、`frameActLive.svelte.ts`、`ActShadowClip.svelte` | **留**引擎；`FRAME_ACTS` 換成新獎圖；新增像素畫布規格；**高點的程式縮放 pop 改成白閃＋整點震** | 未處理 |
| 獎圖程式動作 | `symbolIdleMotion.ts`、`symbolLandMotion.ts`、`symbolWinMotion.ts` | **換**：像素風不旋轉、不非整數縮放；待機改成逐格循環 | 未處理 |
| 角色手繪大反應 | `castBigTimeline.ts`、`CastSpine.svelte`、`CardCast.svelte` | **留**播放器（`sequence`、`low`、`peakS`）；**骨架改成全逐格**（像素角色不用 Spine），`CastSpine` 要改成純逐格播放器 | 未處理 |
| 盤面配色 B（深色卡） | `boardLook.ts`、`cards_dark` | 留做法、換圖 | 未處理 |
| 購買選單、規則、賠率表、開場卡 | `ui/*`、`betModeMeta.ts`、`rulesText.ts`、`rulesCommon.ts`（16 語） | 換文案（DASH／BOSS BATTLE／LOOT），規則數字照 math v2 | 未處理 |
| 開發 book、stub | `src/dev/devBooks.json`、`mockRgs.ts` | 留（數學全等，book 一樣），拿到 LootKnight 數學後重產 | 留 |
| `config.ts` | `src/game/config.ts` | gameID 手改成 `LootKnight`，其餘是 hairpin_heat 的；**拿到數學後用 `sync_math_config.py` 重新同步** | 部分 |

## 像素風要新增或拿掉的（Hairpin 沒有的問題）

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 整數倍縮放、nearest 取樣、`roundPixels` | 盤面縮放（`stateGame.svelte.ts` 版面計算）、資產載入 | **新增** | 未處理 |
| 盤面濾鏡、背景模糊、轉輪模糊 | `Game.svelte` backgroundBlur、轉輪模糊 | **刪**（會糊掉點）；轉輪改 smear 版獎圖 | 未處理 |
| 半透明淡入淡出 | 各元件 alpha tween | **換**成抖色溶解 | 未處理 |
| 中獎線（細抗鋸齒線） | `WinLines.svelte`、`WinLineRunner.svelte` | **換**成 2 點寬階梯折線＋調色盤循環 | 未處理 |
| 點陣字型 | `GoldText`、倍數牌、金額框 | **新增**點陣數字（規則頁仍用一般字型） | 未處理 |
| 像素網格檢查 | `design/check_pixel_grid.py` | **新寫** | 未處理 |

## 美術與音效（全部換）

| 項目 | 位置 | 處置 | 狀態 |
|---|---|---|---|
| 所有圖 | `static/assets/sprites/hairpinHeat/`（215 個載入項）、`assets*.ts` | 換到 `sprites/lootKnight/`；鍵名可留 | 未處理 |
| 場景物件層 | `sceneLayout.json`、`SceneLife.svelte` | 換：地城走廊／岩漿層／魔王房，動態只放左右 | 未處理 |
| 音效 | `static/assets/audio/hairpin_heat/`（49 支 sfx＋3 條 BGM）、`sounds.json/wav`、`Sound.svelte` | 換到 `audio/loot_knight/`，cue 名留；一支都不沿用 | 未處理 |
| 字型 | `static/fonts/Saira-*` | 換（點陣字＋規則頁字型） | 未處理 |
| favicon、標題 | `static/favicon.svg`、`src/app.html` | 標題已改 Loot Knight；favicon 未換 | 部分 |
| 讀取頁 | `LoadingScreen.svelte` | 換海報式；工作室 loader 留 | 未處理 |
| 外部素材出處 | `design/CREDITS_PIXELFX.md`、`design/source/loot_knight_audio/LICENSES.json` | **新增** | 未處理 |

## 工具

| 項目 | 處置 | 狀態 |
|---|---|---|
| `design/ship.sh` | 開頭已加 `exit 1`；路徑、遊戲名、wincap、污染字表要改成本款 | 鎖住 |
| `package.json` build 鏈：`check_car_timeline`、`check_hairpin_audio.py` 等 | 讀的是 Hairpin 的資料：改寫或刪，不能留著綠燈 | 未處理 |
| `design/sync_math_config.py`、`check_math_bundle.py`、`pick_dev_books.py` | 指向 hairpin_heat：改指 LootKnight | 未處理 |
| 舊資料 `symbolFrameData.ts`（Bounty 流蘇）、`design/*BountyBlade*`、`static/assets/cast43/` | 沒引用的刪（刪前 grep import） | 未處理 |
| Mac 路徑（`/Users/stone/...`、`/Applications/anaconda3`） | `package.json` 已改成 `python`；其他腳本裡的照用到時改 | 部分 |
