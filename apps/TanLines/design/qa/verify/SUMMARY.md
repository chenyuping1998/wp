# 一鍵驗包 TanLines（2026-12-29 06:02，3.1 分鐘）

上傳包：`/Users/stone/stake-engine/upload/TanLines`

| 步驟 | 結果 | 怎麼來的 |
|---|---|---|
| 1. 手機記憶體（B16） | exit 3 | 重跑 0 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/phone.log |
| 2. 下注列字級（B17） | OK | 重跑 46 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/bar.log |
| 2b. 按鈕反應（B23） | OK | 重跑 31 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/feedback.log |
| 3. 打包版截圖（D9） | OK | 重跑 25 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/ui.log |
| 3a. 人物動作與背景動態（B22） | OK | 重跑 36 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/motion.log |
| 4. preflight | exit 1 | 重跑 16 秒，紀錄 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/preflight.txt |

preflight：2 FAIL · 8 WARN · 2 INFO · 64 PASS

    FAIL [B16] 手機記憶體量的不是這一包（上傳包換過）
    FAIL [B22] 人物一格一格跳，或背景太靜（Engine 12-24 就是這兩句退件）
    WARN [A2] ship.sh 用到 rg，但這個 shell 找不到 rg
    WARN [A22] 小圖騰像放在底板上（墨跡佔外框 > 75 %）
    WARN [A36] 贏線是程式描的線 1 處（這款先只提醒，下一輪改版時換手繪帶子，換完從 WIN_LINE_LEGACY 拿掉）
    WARN [A5] check_review_tags.py：1 WARN（要逐條決定）
    WARN static/assets/sprites/tanLines/blank.png  flat-fill art (3 fill colours) — reads as vector/placeholder next to painted art; texture it from the game's own painted material or regenerate
    WARN [A9] src 還有來源遊戲名稱（31 檔）
    WARN [B10] 1/31 個音檔和 AurumTower 位元組相同
    WARN [B13] X 宣傳包缺 post.md, clip.mp4, sheet.jpg
    WARN [B24] INFO／PAYTABLE／SETTINGS 是不是同一套沒量到（缺截圖）

注意：
- 有卡死的無頭瀏覽器沒有等它（pid 34408，開了 213 分鐘，由 （孤兒） 開的）：它還在吃 CPU／記憶體，會把手機記憶體的原始峰值墊高；確認不是在用的就關掉：`kill 34408`
- 有卡死的無頭瀏覽器沒有等它（pid 60956，開了 22 分鐘，由 （孤兒） 開的）：它還在吃 CPU／記憶體，會把手機記憶體的原始峰值墊高；確認不是在用的就關掉：`kill 60956`
- 沒有 /Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/ui_shots.json：打包版截圖只有各尺寸的開場頁，購買／選單／規則沒截到（D9 要的面板要寫進 ui_shots.json）

## 要打開看的（自動檢查過了也要看；總覽是原尺寸，細節開單張）

- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/sheets/ui_01_1000x452.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/ui_shots/1440x900_intro.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/sheets/ui_02_390x844.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/sheets/bar_01_1000x452.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/bar_shots/1920x1080_bar.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/sheets/bar_02_390x844.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/phone-memory_shots/1_idle.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/phone-memory_shots/2_rules.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/phone-memory_shots/3_paytable.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/phone-memory_shots/4_after_3_spins.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/phone-memory_shots/5_after_context_restore.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/feedback_shots/turbo_states.png`
- `/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/feedback_shots/buy.png`

preflight 列的「只能人工看的閘門」照舊逐條回報：/Users/stone/stake-engine/wp-tanlines/apps/TanLines/design/qa/verify/preflight.txt
