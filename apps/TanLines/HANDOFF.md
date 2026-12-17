# Tan Lines — handoff

Aurum Tower 機台（6×6、50 線、大格、扣殺把人物卡變 WILD、FG 集點升階）的性感換皮，海灘排球、B2a 尺度。SPEC `new-games/tan-lines/SPEC.md`，美術總表 `new-games/tan-lines/ART_BRIEF.md`，數學 `math-sdk/games/tan_lines`（v1：七模式、全量 2★／3★ 過）。做到發布、不送審。
Aurum 的舊交接在 `wp-aurum/apps/AurumTower/HANDOFF.md`（Aurum 已上線，唯讀）。

## 現況（2026-12-17）——從這裡接

dev：`pnpm --dir apps/TanLines dev`（埠 3069），`?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop`，加 `&book=<devBooks 鍵>`、`&hmdebug=1`（`window.__HM_EMIT__`）。

| 部分 | 狀態 | 在哪 |
|---|---|---|
| 角色 | 王牌 v13／隊長 v11 待機進遊戲（拆層定版） | `new-games/tan-lines/art/cast/`、`design/build_game_cast.py` |
| FG 梯子 | 移到桌機左欄（Stone 12-17 選 B） | 0f3e5555 |
| 符號 B 批 | 四位選手、A K Q J、Scatter 救生員瞭望台；C7 平塗格 | e97223fd |
| C 批 HUD | 盤框、合併框、記分板（12 燈）、賽程表、FREE SPINS 牌、面板、大獎字牌、logo C、字型 Titan One | 63c4d30f |
| WILD | 四張金卡（字牌後製加高＋Titan One 烤字） | 63c4d30f |
| 預告欄、轉換特效 | 手繪合併框取代程式畫；沙塵雲一團（fx 圖已裁，assets 待接） | b6b2c5ba |
| 文案 | 鍊金術士→扣殺、塔→救生員瞭望台、圖騰名＝球場位置（16 語） | b6b2c5ba |
| 下注列 | 移植 Fishnet 手繪零件版進行中（C2 零件 `static/assets/sprites/tanLinesUi/bar_kit/`，`design/tanlines/build_bar_kit.py`） | 未提交 |

生圖紀錄：`new-games/tan-lines/art/2026-12-17-batch1/生圖單.md`（B、B2、C、C2 收圖紀錄）。

## 還沒做

1. **前端還是 Aurum 的兩個模式**：`config.ts`（最高 20,000×，數學是 25,000×）、`betModeMeta.ts`（FREE GAME／SUPER FREE GAME）、事件 `bloodPoints`（數學已改名 `rallyPoints`）。要照 Fishnet 的做法接七模式：加注開關 WARM UP 3×（`ante`）、POWER SERVE 6×（`power`，每手必扣殺），購買 QUALIFIER 100×（`bonus`，×1 開始）、ROUND OF 16 250×（`round16`，×2）、DRAW 500×（`draw`，起跳階隨機：×1 30%、×2 30%、×3 20%、×5 12%、×8 6%、×12 2%，要有抽籤揭曉）、SEMIFINAL 1,000×（`semifinal`，×5）。數字一律從 `math-sdk/games/tan_lines/library/publish_files` 同步，不手打。
2. 背景 D 批（白天賽場／夜間決賽＋會動的物件）生圖中，收圖後換掉 `assetsScene.ts` 的 `wildAlchemyScene/*` 與 `sceneLayout.json`。
3. E 批：轉場（換掉燒瓶徽章）、大獎四級、購買卡、開場卡；F 批圖騰逐格；G 批商店圖。
4. A21 還剩：`LoadingScreen.svelte` 進度條、`WinLines.svelte` 中獎線金額牌（下注列零件註冊後改用 bar_kit）。
5. 音效、自我檢查、preflight、打包、上傳、發布（不送審）。
