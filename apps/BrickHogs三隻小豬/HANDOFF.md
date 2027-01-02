# Brick Hogs 三隻小豬 — handoff

規格與需求單在 `E:\stake\proposals\BrickHogs三隻小豬\`。

## 現況（2027-01-02）
- 從機甲小隊複製後改玩法；六個模式、16 語文案、規則頁、賠率表、讀取頁、選角卡都已換成三隻小豬。**圖是程式畫的暫代圖，音樂和部分音效還是機甲小隊的檔案，不能出貨。**
- 房子與狼：`HouseLayer.svelte`（事件）→ `HouseStage.svelte`（畫、節拍、倍率牌）；狼 `WolfFigure.svelte` 讀 `stateGame.wolf`；書本事件在 `bookEventHandlerMap.ts`。
- 房子那格會暫時改成 W；吹氣前、起轉前用 `liftHouses()` 還原原本的獎圖，不然房子倒下會露出另一間房子。
- 主遊戲重轉也是 `reveal`，所以**不能用共用的 `checkIsMultipleRevealEvents` 判斷免費遊戲**，改用 `isFeatureRound`。
- 規則數字在 `featureRules.ts` 的 `HOUSE_RULES` 和 `modeText.ts` 的 `MODE_FIGURES`，要跟 `math-sdk/games/BrickHogs三隻小豬/game_config.py` 一起改。
- 本機看：`pnpm exec vite dev --port 3073`，開 `/?mock=1&skipLoading=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&book=houseStand`。`book` 名稱見 `design/pick_dev_books.py`（用 `math-sdk/env` 的 python 跑）；`&resume=<事件序號>` 模擬中途離開再續玩。

## 產生器
| 指令 | 產出 |
|---|---|
| `python design/build_interim_art.py [--only=…]` | 全部暫代圖、`assetsPigs.ts`、`symbolMotion.ts`、`actSheets.ts` |
| `node design/build_pig_fx.mjs <資料夾>` | `scene/fx.webp`、`pigFx.ts`（資料夾會多一張總覽） |
| `python design/build_interim_audio.py` | 27 支暫代音 |
| `python design/sync_math_config.py` | `config.ts` |

正式圖照暫代圖的畫布、錨點、畫格名稱替換：房子 `bhHouse<級>_<動作><n>`（格中心）、狼 `bhWolf_<動作><n>`（腳底）、小豬 `cast/p<n>_<動作>`。改張數要同步 `actSheets.ts`。

## 已看過
無頭 Chrome 截圖：主遊戲（吹倒、撐住、三口氣）、免費遊戲開場到結算、免費遊戲中途續玩、BRICK NIGHT、BIG WIN、直式一局。

## 還沒做
1. 正式圖、正式音效與音樂、小豬哼聲、封面。
2. WOLF MOON 開場嚎叫、吹氣倒數表、吸氣時獎圖被吸過去（動畫需求單標「待做」）。
3. 沒實機確認、沒試聽；重播、真 RGS、Turbo 全程、手機記憶體沒測。

## 第 0 批收圖（2027-01-02，造型使用者已定稿）
- 8 張在 `design/source/batch-00/`；量測與縮圖 `python design/cels/pig_batch0.py <輸出資料夾>`。結果記在美術需求單 §7。
- 原圖顏色比暫定色票好，第 1 批收齊後照實圖重抽 `palette_pigs.json`。
- 接正式圖時要改：小豬站高 150→112、狼 176→132（`actor`／`WolfFigure` 的 STAND 與畫布）；橫式人物放大約 1.25 倍並往上移到按鈕上方；木屋牆改褐、磚屋去掉外圈黑線；WILD 字改成小字帶。
- 第 1 批生圖單由 `design/write_batch1_sheet.py` 產生。

## 第 1 批收圖、第 2 批開單（2027-01-02）
- 第 1 批 7 張全部採用。使用者說之後**不用再拼盤面給他看**，收圖自己檢查完就往下做。
- 正式色票 `design/palette_pigs_final.json`（45 色，`cels/pig_palette.py` 抽的，已鎖定，不要重跑）。接正式圖時 `check_pig_assets.py`、`build_pig_fx.mjs` 要改讀這份。
- 第 2 批：關鍵格 101 張（`design/write_batch2_sheet.py`，姿勢表 `design/pig_poses.py`）、中間格 229 張。切格和輸入圖 `cels/build_pig_inputs.py`，收中間格 `cels/receive_pig_inbetweens.py`；已用假關鍵格測過，還沒用真圖跑。
- 圖放 `design/source/batch-02/`；`ref_B2.png`、`ref_B3.png` 是修過的木屋、磚屋，由 `cels/make_refs_b2.py` 產生。
- 張數：房子中獎 15 張（現在暫代圖是 16）、狼待機 12 張（暫代 8），接圖時改 `actSheets.ts`。
- 蘋果樹冠會壓到左上角字標，接背景時把樹冠縮小或往下移。
