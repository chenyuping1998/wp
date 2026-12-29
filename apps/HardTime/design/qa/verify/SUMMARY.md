# 一鍵驗包 HardTime（2026-12-28 17:15，3.6 分鐘）

上傳包：`/Users/stone/stake-engine/upload/HardTime`

| 步驟 | 結果 | 怎麼來的 |
|---|---|---|
| 1. 手機記憶體（B16） | exit 3 | 重跑 0 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/phone.log |
| 2. 下注列字級（B17） | OK | 重跑 38 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/bar.log |
| 2b. 按鈕反應（B23） | OK | 重跑 29 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/feedback.log |
| 3. 打包版截圖（D9） | OK | 重跑 108 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui.log |
| 3a. 人物動作與背景動態（B22） | exit 1 | 重跑 1 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/motion.log |
| 4. preflight | exit 1 | 重跑 6 秒，紀錄 /Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/preflight.txt |

preflight：1 FAIL · 12 WARN · 2 INFO · 2 SKIP · 59 PASS

    FAIL [B16] 手機記憶體量的不是這一包（上傳包換過）
    WARN [A21] 程式畫的 UI 17 處（Stone 12-11：這款先只提醒，下一輪改版時換手繪件，換好就把它從 preflight.py CODE_DRAWN_LEGACY 拿掉）
    WARN [A28] 圖騰中獎演出是舊做法 1 處（這款先只提醒，下一輪改版時移植，移完從 WIN_MARK_LEGACY 拿掉）
    WARN [A29] 拿清單位置和牌本編號互比 1 處：重播／恢復時差一格，寫明那一行影響什麼
    WARN [A36] 贏線是程式描的線 1 處（這款先只提醒，下一輪改版時換手繪帶子，換完從 WIN_LINE_LEGACY 拿掉）
    WARN [A5] check_review_tags.py：1 WARN（要逐條決定）
    WARN src/components/SpinBoardLight.svelte:27  code-drawn frame: 1 stroked rect(s) (lines 27) and no painted art in this component — 'border effects'; paint the frame/plate, or draw the stroke on the game's painted art
    WARN [A9] src 還有來源遊戲名稱（40 檔）
    WARN [B10] 1/51 個音檔和 CapoNostra 位元組相同
    WARN [B11] 上傳包偏大
    WARN [B13] X 宣傳包缺 post.md, clip.mp4, sheet.jpg
    WARN [B22] 人物動作和背景動態量的不是這一包
    WARN [B23] turbo 剛按完、滑鼠還在鈕上時看不出開了沒（hover 色蓋掉開著的顏色）：平常↔一階（滑鼠在鈕上） 8%
    WARN [B23] BUY BONUS 牌面和旁邊顏色太接近（色差 5.2，要 ≥ 25；D13）

## 要打開看的（自動檢查過了也要看；總覽是原尺寸，細節開單張）

- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_01_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_02_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_03_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_04_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_05_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_autoplay.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_base.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_betmenu.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_buy.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_confirm.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_intro.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_menu.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_paytable.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_rules.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/ui_shots/1440x900_settings.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_06_390x844.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_07_390x844.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_08_390x844.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/ui_09_390x844.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/bar_01_1000x452.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/bar_shots/1920x1080_bar.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/sheets/bar_02_390x844.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/phone-memory_shots/1_idle.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/phone-memory_shots/2_rules.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/phone-memory_shots/3_paytable.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/phone-memory_shots/4_after_3_spins.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/phone-memory_shots/5_after_context_restore.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/feedback_shots/turbo_states.png`
- `/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/feedback_shots/buy.png`

preflight 列的「只能人工看的閘門」照舊逐條回報：/Users/stone/stake-engine/wp/apps/HardTime/design/qa/verify/preflight.txt
