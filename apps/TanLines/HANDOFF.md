# Tan Lines — handoff

Aurum Tower 機台（6×6、50 線、大格、扣殺把人物卡變 WILD、FG 集點升階）的性感換皮，海灘排球、B2a 尺度。SPEC `new-games/tan-lines/SPEC.md`，美術總表 `new-games/tan-lines/ART_BRIEF.md`，數學 `math-sdk/games/tan_lines`（v1：七模式、全量 2★／3★ 過）。做到發布、不送審。
Aurum 的舊交接在 `wp-aurum/apps/AurumTower/HANDOFF.md`（Aurum 已上線，唯讀）。

## 現況（2026-12-17）——從這裡接

dev：`pnpm --dir apps/TanLines dev`（埠 3069），`?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop`，加 `&book=<devBooks 鍵>`、`&hmdebug=1`（`window.__HM_EMIT__`）。

| 部分 | 狀態 | 在哪 |
|---|---|---|
| 數學接線 | 七模式（WARM UP 3×、POWER SERVE 6×、QUALIFIER 100×、ROUND OF 16 250×、DRAW 500× 抽籤、SEMIFINAL 1,000×）、最高 25,000×、`rallyPoints` | `config.ts`、`betModeMeta.ts` |
| 角色待機 | 王牌 v13／隊長 v11（拆層定版）；FG 梯子移桌機左欄（Stone 12-17 選 B） | `new-games/tan-lines/art/cast/`、`design/build_game_cast.py`、0f3e5555 |
| 角色逐格 | 兩隻全部進遊戲（c1e00a72）：王牌 win01／02／03＋跳躍組、隊長 win025／03＋跳躍組，120 張 5.8 MB；量測框只排除淡出下的扣殺 f8；起手淡入在第一張圖內完成。驗收證據 `art/2026-12-17-cast-frames/qa_1217/`，Claude 複查 20261217-200311 無缺陷 | `new-games/tan-lines/art/2026-12-17-cast-frames/`（`cut_inb.py`→`export_game.py`） |
| 符號 | 四位選手半身卡、A K Q J 光字母、Scatter 救生員瞭望台、四張 WILD；C7 平塗格 | e97223fd、63c4d30f |
| 圖騰逐格 | H1–H4、W1–W4、Scatter 各 6 格（待機、中獎、Scatter 落地）；待機規格 `frames: true` | 51f2e204、c0ed60b9，`new-games/tan-lines/art/2026-12-17-batch1/tools/build_acts_F.py` |
| HUD | 盤框、合併框、記分板、賽程表、FREE SPINS 牌、面板、大獎字牌、logo C、Titan One；下注列 Fishnet 手繪零件版 | 63c4d30f、284b16f5 |
| 背景／轉場／大獎／購買卡 | 白天預賽／夜間決賽、沙浪轉場、海灘大獎、購買卡場景 | 9cd4e608 |
| 音效 | 自己合成的海灘排球音效 | 9bd394e7，`static/assets/audio/tan_lines` |
| 文案 | 16 語 70 鍵齊、佔位符一致；規則 16 語 | `src/game/i18nText.ts`、`rulesText.ts` |
| 商店圖 | 封面兩隻、縮圖王牌 | 6f93078c，`design/build_store_art.py` |
| 舊機台路徑 | `sprites/wildAlchemy*` 已刪；直式 logo 比例修正 | 06130f74 |

生圖紀錄：`new-games/tan-lines/art/2026-12-17-batch1/生圖單.md`。

## 還沒做

1. 官方 self-check＋house checks（ui_center_audit、social_text_audit 反向測試、check_cast_underlay）、preflight `--upload`、打包 `upload/TanLines`、verify_package、stakecli 上傳、發布（不送審）。
2. preflight 剩下要寫理由的 WARN：A21（SymbolWinAnim 中獎角括號）、A22（光字母 K 字形粗，誤報）、A5（BoardFrame 環境光描邊；重播專用空白卡平塗）。
