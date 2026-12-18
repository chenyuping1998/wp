# Tan Lines — handoff

Aurum Tower 機台（6×6、50 線、大格、扣殺把人物卡變 WILD、FG 集點升階）的性感換皮，海灘排球、B2a 尺度。SPEC `new-games/tan-lines/SPEC.md`，美術總表 `new-games/tan-lines/ART_BRIEF.md`，數學 `math-sdk/games/tan_lines`（v1：七模式、全量 2★／3★ 過）。做到發布、不送審。
Aurum 的舊交接在 `wp-aurum/apps/AurumTower/HANDOFF.md`（Aurum 已上線，唯讀）。

## 現況（2026-12-17）——從這裡接

dev：`pnpm --dir apps/TanLines dev`（埠 3069），`?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop`，加 `&book=<devBooks 鍵>`、`&hmdebug=1`（`window.__HM_EMIT__`）。

| 部分 | 狀態 | 在哪 |
|---|---|---|
| 數學接線 | 七模式（WARM UP 3×、POWER SERVE 6×、QUALIFIER 100×、ROUND OF 16 250×、DRAW 500× 抽籤、SEMIFINAL 1,000×）、最高 25,000×、`rallyPoints` | `config.ts`、`betModeMeta.ts` |
| 角色待機 | 王牌 v13／隊長 v11（拆層定版）；FG 梯子移桌機左欄（Stone 12-17 選 B） | `new-games/tan-lines/art/cast/`、`design/build_game_cast.py`、0f3e5555 |
| 角色逐格 | 兩隻全部進遊戲（c1e00a72）：王牌 win01／02／03＋跳躍組、隊長 win025／03＋跳躍組，120 張 5.8 MB；量測框只排除淡出下的扣殺 f8；起手淡入在第一張圖內完成。隊長 win025 遠側耳環在 f2–f4 中間格被畫成皮膚色 → `fix_far_earring.py` 寫 `<name>.final.png`（export 優先讀它），edb5fdc0。量測框補進起跳後擺，所以王牌在橫式畫面是原本的 0.90 倍（直式不變；Stone 12-18 看對照圖 `qa_1217/ask_ace_size.png` 選維持）。驗收證據 `art/2026-12-17-cast-frames/qa_1217/`，Claude 複查 20261217-201954-1dbf92 無缺陷 | `new-games/tan-lines/art/2026-12-17-cast-frames/`（`cut_inb.py`→`export_game.py`） |
| 符號 | 四位選手半身卡、A K Q J 光字母、Scatter 救生員瞭望台、四張 WILD；C7 平塗格 | e97223fd、63c4d30f |
| 圖騰逐格 | H1–H4、W1–W4、Scatter 各 6 格（待機、中獎、Scatter 落地）；待機規格 `frames: true` | 51f2e204、c0ed60b9，`new-games/tan-lines/art/2026-12-17-batch1/tools/build_acts_F.py` |
| HUD | 盤框、合併框、記分板、賽程表、FREE SPINS 牌、面板、大獎字牌、logo C、Titan One；下注列 Fishnet 手繪零件版 | 63c4d30f、284b16f5 |
| 背景／轉場／大獎／購買卡 | 白天預賽／夜間決賽、沙浪轉場、海灘大獎、購買卡場景 | 9cd4e608 |
| 音效 | 自己合成的海灘排球音效 | 9bd394e7，`static/assets/audio/tan_lines` |
| 文案 | 16 語 70 鍵齊、佔位符一致；規則 16 語 | `src/game/i18nText.ts`、`rulesText.ts` |
| 商店圖 | 封面兩隻、縮圖王牌 | 6f93078c，`design/build_store_art.py` |
| 官方自查修正 | ERR_IPB／ERR_GLE 出玩家提示（不再出原始錯誤卡）、被拒那一轉盤面＋大格放回（`blocksRestore`）、jurisdiction 社交用語、繼續提示放不下才縮字、`build-version.txt` | 084d1cc3；靜態報告 `new-games/tan-lines/qa/1217-selfcheck/STATIC_REPORT.md` |
| 舊機台路徑 | `sprites/wildAlchemy*` 已刪；直式 logo 比例修正 | 06130f74 |

生圖紀錄：`new-games/tan-lines/art/2026-12-17-batch1/生圖單.md`。

## 還沒做

1. 實機半邊自查（`new-games/tan-lines/qa/1217-selfcheck/runtime/run_all.sh`，六份計畫）→ `REPORT.md` → stakecli 上傳、發布（不送審）→ X 宣傳包（G9）。
2. preflight WARN 的理由（12-17 已查）：A21 中獎角括號、A5 盤框環境光描邊＋重播空白卡（都是 Aurum 繼承）；A22 光字母 K 字形粗，誤報；A9 只剩內部識別字（打包版 PASS）；B10 `sounds.wav` 是 0.25 秒靜音占位檔（峰值 0）；B11 43 MB，剩 logo.png 1.5 MB＋bar_kit 11 個沒用到的檔 1 MB。
3. B16 量測注意：試玩 stub 69 MB（buy 模式每局書大）會把手機記憶體灌高約 190 MB（閒置 1168 → 981）。12-17 用只縮 buy 模式的 11.9 MB stub 量（主遊戲書全留，量測只玩主遊戲），兩組數字見自查報告。
4. 主遊戲命中率每 2.46 手：Stone 12-17 選維持（Aurum 2.47 過審）。
