# 動作與特效庫（wp/library）

> 所有拉下來的效果庫（Effekseer、Ink Studio、Kenney、Hacksaw 參考包…）的型態、用途、授權總表：見 [LIBRARIES.md](LIBRARIES.md)。

做新遊戲時**先來這裡找**，找到就直接搬，不用重新進 Blender。瀏覽：用瀏覽器打開 `gallery.html`（序列圖會動、可上色的效果能切主題色、能搜尋）。機器可讀的目錄是 `catalog.json`。

素材更新後在 `wp/` 跑：

```bash
python library/build_library.py
```

## 分類

| 類別 | 資料夾 | 內容 |
|---|---|---|
| 角色動作 | `characters/motions/` | 24＋1 支正面吉祥物動作（mascot-rig），每支一條 8 格預覽（示範角色 Volt） |
| 角色疊加特效 | `characters/overlays/` | 幽靈、電流、冒煙、沙塵、沙旋、蝙蝠群、落地塵、接觸陰影、腳踝浮塵、火把煙 |
| Line 連線 | `wins/lines/` | 能量光束／接點放電／光球（白芯＋光暈，遊戲內上色）、繃帶光帶、絲絨緞帶；**12 種風格**（`styles/`：火焰、水流、冰晶、鎖鏈、金幣、麻繩、藤蔓、花瓣、沙流、霓虹、水墨、粉筆），每種有光帶／線頭／接點三段、各自的動作設計，細線寫實質感 |
| Ways 連線 | `wins/ways/` | 轉輪光柱、中獎格背光、路徑光點、金額光痕（新做） |
| 遊戲端元件 | `wins/runtime/` | `WinBeams.svelte`（line）、`WinWaysFx.svelte`（ways）範本 |
| 獎圖演出（參考） | `symbols/<款>/win|idle/` | 三款的 Blender 中獎／待機演出；美術是該款專屬，做法可照抄。單張扁平獎圖（沒有分層）的做法另見 `tools/blender-fx/acts_putt_saucer.py`（加權網格變形代替切件、遊戲自己的球當道具、描邊 metaball 液體），一鍵重跑 `build_putt_saucer_acts.py` |
| 音效 | `sounds/` | **Kenney.nl 全部 10 個音效包、753 個 OGG（CC0 可商用）**：籌碼、介面、撞擊、數位、樂句、語音播報…；`sounds/listen.html` 試聽、`sounds/README.md` 有老虎機用途對照 |
| 工具 | （目錄裡列出路徑） | 角色融入、動作放大、布料烘焙、背景布條、火光重打光、底圖原地動作、獎圖演出 |

## 怎麼套

**角色動作**（正面角色、照 mascot-rig 模板畫）：`node tools/mascot-rig/mascot.ts build 角色資料夾` 會自動帶入模板動作；演出動作用 `tools/mascot-rig/inject_acting.mjs` 注入已安裝骨架。遊戲端用 Mummy／Volt 的 `Mascot.svelte` 狀態機（`LOOPS`、`LOCKED`、各情境的 `bag()`），mix 0.2 s。側面角色走 spine-generator，不在這裡。

**角色疊加特效**：全部是逐格圖集，格數規格寫在目錄裡。掛法照對應元件：疊在角色上面的放在 SpineProvider 裡（每格複製 Spine 的 position/scale），要在角色後面的掛在 SpineProvider 前面（例：`MummySwirl` 前後兩半、`CharacterGround` 的 shadow／haze）。

**Line 連線**：把 `wins/lines/energy/*.webp` 放到 app 的 `static/assets/sprites/winFx/`，註冊 `winFxBeamCore`… 等鍵，拷 `WinBeams.svelte`；各款 `WinLines.svelte` 只決定線長到哪、哪些格亮。glow 上主題色、core 保持白。

**Line 風格**：把 `wins/lines/styles/<風格>/` 的圖註冊進 assets.ts，`WinBeams` 傳 `style={{ beam, head, node, beamGlow?, headGlow?, nodeGlow?, tintGlow? }}`（值是素材鍵；只有霓虹 `tintGlow: true`）。線頭在連線延伸時自動貼在最前端；接點 0.8 s 演完就收。建議 `width` 0.24–0.3（線要細）。重算：`tools/winline-fx/render_line_styles_v3.py` → `pack_line_styles.py --v2`。

**Ways 連線**：把 `wins/ways/*.webp` 註冊成 `waysPillarCore`／`waysPillarGlow`…（`WAYS_FX_KEYS`），拷 `WinWaysFx.svelte`，掛兩個：`layer="under"`（在獎圖下面，中獎格背光）和 `layer="over"`（光柱、路徑光點、金額光痕）。每筆 ways 中獎推一個 `{ cells, startedAt }`。**2026-11-22 起高爾夫猴改用由遊戲時間表驅動的版本（飛碟 2026-12-05 起改用自己的電波環＋霓虹線，不再用這套）**：`apps/PuttMonkey迷你高爾夫/src/game/winLight.ts`＋`components/WinLight.svelte`（背光掛在 Board 的 WinScrim 後面、光點／光柱／光痕在 WinWays；時間點由 WinWays 依各組的實際打擊時間給），有逐組編舞的 ways 遊戲優先抄這個；兩款都還沒上機看過節奏。

**審查常見評語 → 用哪個工具**

| 評語 | 工具 |
|---|---|
| 角色跟背景不融合 | `tools/blender-fx/grade_character.py`＋接觸陰影／腳踝浮塵＋角色色調跟場景光同步 |
| 角色動作生硬、次級動作不夠 | `amplify_acting.py`、布料烘焙 `cloth/`、mascot-rig 演出動作 |
| 獎圖太靜態 | `render_acts.py`（中獎出格＋待機小戲），白色掃光不要用 |
| 連線動畫太簡單 | Line：WinBeams；Ways：WinWaysFx |
| 背景太靜態 | 火光重打光、背景布條布料、底圖原地動作（`build_tomb_fields.py` 的 act 欄位） |

## 規矩

- 動態要節制：演一下、長時間靜止；只動主角，不動邊框裝飾。
- 不要小星星、硬邊光環、方框特效；用柔光、光澤、背光。
- 白色掃光（TileSheen）已從三款拿掉，不要再用。
