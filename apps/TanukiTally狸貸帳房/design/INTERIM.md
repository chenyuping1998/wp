# Tunnel Teller — 過渡資產清單結案

2026-11-29：過渡資產已全部替換，沒有待交美術、待補語系或靜音佔位。
11-27 原始資產契約與灰版紀錄在 INTERIM_LEGACY_1127.md；那些歷史敘述不代表最終遊戲。

正式圖騰、木刻背景與獨立物件、轉場、大獎面板、logo和UI均在 static/assets/tunnel/；圖騰逐格在 static/assets/symbolFrames/，角色在 static/assets/castSpine43/。Archivo／Anton字體的interim目錄名稱僅為歷史路徑，字體已採為正式OFL字體。

## Sound contract

61 effects與2 music位於 static/assets/audio/tunnel/。Sound.svelte將所有來源送入總音量／效果／音樂bus；check_audio.mjs保留以下42cue契約並驗證映射、實檔與來源發送。

Contract cues: `reel_stop_1..5`, `dynamite_land_1..3`, `sack_land`, `ore_land`, `ore_flip`, `sack_forecast`, `fuse_light`, `spark_fly`, `spark_hit`, `line_win`, `ore_prize`, `bonus_trigger`, `panel_bonus_in`, `panel_settle_in`, `transition_in`, `transition_out`, `upper_out`, `upper_stop`, `key_fly`, `rock_blast`, `coin_drop`, `coin_upgrade`, `sack_collect`, `teller_land`, `teller_collect`, `vault_open`, `vault_collect`, `bonus_end_flash`, `max_win`, `big_win_2..5`, `ui_press`, `ui_press_spin`, `ui_hover`；music `bgm_base`、`bgm_bonus`由scene控制。

授權與每檔來源在 new-games/tunnel-teller/audio/；全靜音WebAudio量測見 final-matrix-1129/report.json。
