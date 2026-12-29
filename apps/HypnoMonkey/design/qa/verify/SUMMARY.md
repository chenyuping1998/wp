# 一鍵驗包 HypnoMonkey（2026-12-23 02:13，5.6 分鐘）

上傳包：`/Users/stone/stake-engine/upload/HypnoMonkey`

| 步驟 | 結果 | 怎麼來的 |
|---|---|---|
| 0. ship.sh（SKIP_STUB） | OK | 重跑 19 秒，紀錄 /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ship.log |
| 1. 手機記憶體（B16） | OK | 重跑 142 秒，紀錄 /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/phone.log |
| 2. 下注列字級（B17） | OK | 重跑 39 秒，紀錄 /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/bar.log |
| 3. 打包版截圖（D9） | OK | 重跑 108 秒，紀錄 /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui.log |
| 4. preflight | OK | 重跑 6 秒，紀錄 /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/preflight.txt |

preflight：5 WARN · 3 INFO · 1 SKIP · 51 PASS

    WARN [A21] 程式畫的小圖示或線 4 處（有手繪件時換掉）
    WARN [A5] check_review_tags.py：5 WARN（要逐條決定）
    WARN src/components/ui/BarIcon.svelte:106  emoji glyph in a string/markup — must never be the shipped icon ｜ WARN src/components/ui/MummyBar.svelte:507  emoji glyph in a string/markup — must never be the shipped icon ｜ WARN src/components/ui/MummyBar.svelte:508  emoji glyph in a string/markup — must never be the shipped icon ｜ WARN src/components/ui/MummyBar.svelte:513  emoji glyph in a string/markup — must never be the shipped icon
    WARN [A9] src 還有來源遊戲名稱（4 檔）
    WARN [B11] 上傳包偏大
    WARN [B13] X 宣傳包缺 post.md, clip.mp4, sheet.jpg

注意：
- 試玩資料：數學檔與產生程式都沒變 → SKIP_STUB=1

## 要打開看的（自動檢查過了也要看；總覽是原尺寸，細節開單張）

- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_01_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_02_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_03_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_04_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_05_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_autoplay.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_base.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_betmenu.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_buy.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_confirm.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_intro.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_menu.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_paytable.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_rules.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/ui_shots/1440x900_settings.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_06_390x844.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_07_390x844.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_08_390x844.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/ui_09_390x844.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/bar_01_1000x452.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/bar_shots/1920x1080_bar.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/sheets/bar_02_390x844.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/phone-memory_shots/1_idle.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/phone-memory_shots/2_rules.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/phone-memory_shots/3_paytable.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/phone-memory_shots/4_after_3_spins.png`
- `/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/phone-memory_shots/5_after_context_restore.png`

preflight 列的「只能人工看的閘門」照舊逐條回報：/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/verify/preflight.txt
