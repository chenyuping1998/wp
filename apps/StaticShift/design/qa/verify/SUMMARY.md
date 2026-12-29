# 一鍵驗包 StaticShift（2026-12-29 13:09，4.1 分鐘）

上傳包：`/private/tmp/claude-501/s/390134969743/scratchpad/pkg/StaticShift`

| 步驟 | 結果 | 怎麼來的 |
|---|---|---|
| 1. 手機記憶體（B16） | exit 3 | 重跑 0 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/phone.log |
| 2. 下注列字級（B17） | OK | 重跑 40 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/bar.log |
| 2b. 按鈕反應（B23） | OK | 重跑 29 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/feedback.log |
| 3. 打包版截圖（D9） | OK | 重跑 116 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui.log |
| 3a. 人物動作與背景動態（B22） | exit 1 | 重跑 2 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/motion.log |
| 4. preflight | exit 1 | 重跑 9 秒，紀錄 /Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/preflight.txt |

preflight：2 FAIL · 5 WARN · 4 INFO · 1 SKIP · 61 PASS

    FAIL [A16] Claude 動畫複查驗收狀態
    FAIL [B16] 手機記憶體量的不是這一包（上傳包換過）
    WARN [A21] 程式畫的 UI 18 處（Stone 12-11：這款先只提醒，下一輪改版時換手繪件，換好就把它從 preflight.py CODE_DRAWN_LEGACY 拿掉）
    WARN [A5] check_review_tags.py：1 WARN（要逐條決定）
    WARN src/game/uiTheme.ts  portrait spin row at template sizes (menu 1.0 > autospin 0.7 > ± 0.5) — check the hierarchy, portraitMenuScale/portraitStepScale
    WARN [A9] src 還有來源遊戲名稱（5 檔）
    WARN [B11] 上傳包偏大
    WARN [B13] X 宣傳包缺 post.md, clip.mp4, sheet.jpg

## 要打開看的（自動檢查過了也要看；總覽是原尺寸，細節開單張）

- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_01_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_02_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_03_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_04_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_05_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_06_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_autoplay.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_base.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_betmenu.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_buy.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_confirm.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_intro.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_menu.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_paytable.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_rules.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_rules_controls.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/ui_shots/1440x900_settings.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_07_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_08_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_09_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/ui_10_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/bar_01_1000x452.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/bar_shots/1920x1080_bar.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/sheets/bar_02_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/phone-memory_shots/1_idle.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/phone-memory_shots/2_rules.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/phone-memory_shots/3_paytable.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/phone-memory_shots/4_after_3_spins.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/phone-memory_shots/5_after_context_restore.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/feedback_shots/turbo_states.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/feedback_shots/buy.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_idle_00000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_idle_02500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_idle_05000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_idle_07500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_idle_10000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_intro.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1024x768_loading.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_idle_00000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_idle_02500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_idle_05000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_idle_07500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_idle_10000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_intro.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1280x800_loading.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_autoplay.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_base.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_betmenu.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_buy.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_confirm.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_idle_00000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_idle_02500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_idle_05000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_idle_07500.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_idle_10000.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_intro.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_loading.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_lowbal.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_menu.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_paytable.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_replay_card.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_replay_later.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_replay_playing.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_rules.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_rules_controls.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/shots/1440x900_settings.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_01_320x568.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_02_320x568.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_03_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_04_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_05_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_06_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_07_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_08_390x844.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_09_400x225.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_10_425x812.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_11_425x812.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_12_425x812.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_13_800x450.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_14_800x450.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/shots_15_800x450.png`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1024x768_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1024x768_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1280x800_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1280x800_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1440x900_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1440x900_fg.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1440x900_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1440x900_top.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_1440x900_win25.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_320x568_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_320x568_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_390x844_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_390x844_fg.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_390x844_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_390x844_top.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_390x844_win25.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_400x225_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_400x225_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_425x812_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_425x812_small.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_800x450_dead.jpg`
- `/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/matrix/sheets/film_800x450_small.jpg`

preflight 列的「只能人工看的閘門」照舊逐條回報：/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/qa/verify/preflight.txt
