# Tunnel Teller — 繼承清單結案（2026-11-29）

來源 Pickle Panic；以下為最終交件狀態。11-27 灰版紀錄保留在 INHERITED_LEGACY_1127.md，不代表現在版本。

| 項目 | 處置 | 最終內容／驗證 |
|---|---|---|
| 盤面、玩法、賠率 | 換，完成 | 5×3／50線、ore flip、sack multiplier、6×4 hold-and-win；config由本款數學同步 |
| 原 ways、meter、free-spin 元件 | 刪，完成 | 以 WinLines、BonusBoard、BonusPanel及本款17事件替代 |
| 模式 | 換，完成 | base 1×／buy_coin 30×／bonus 55×／bonus_plus 79× |
| 原圖騰與 mesh 動畫 | 刪／換，完成 | 11本款木刻圖騰；8大／feature符號各8格；48獨立WebP＋rest；低圖各自待機 |
| 角色、rig、動作 | 換，完成 | 成年礦工／出納，Spine4.3，來源分層與 runtime atlas一致；8clips、60fps及實機慢速驗收 |
| 背景、活動物件 | 換，完成 | MG／FG獨立橫直背景，各3活動物件；320／425直式BONUS實機確認 |
| 轉場 | 換，完成 | 木刻爆破碎石入場、金庫關門退場；舊佔位圖不出包 |
| 大獎／面板 | 換，完成 | 25／50／100／200×四級、從0數，僅暗盤面；真15000×完整BONUS驗證 |
| logo、favicon、調色 | 換，完成 | Tunnel Teller木刻標誌，ink／red／ochre／paper；無原遊戲玩家可見內容 |
| 音效、音樂 | 換，完成 | 61effects＋2music，本款CC0錄音剪輯；42cue；總音量實測全靜音 |
| 字體 | 換，完成 | Archivo／Anton（OFL）＋OswaldCyr；原Bungee不出包；interim為歷史目錄名稱 |
| 注單列機制與佈局 | 留／換皮，完成 | bar v3，木刻正式素材；9尺寸、確認面板、餘額與jurisdiction控制實機通過 |
| 工作室loader | 留，完成 | Silverstars工作室loader；無Stake Engine品牌loader |
| 規則、paytable、購買、重播文案 | 換，完成 | 本款config＋16語，未知語言英語fallback；social分支實機通過 |
| Resume | 換，完成 | 真BONUS snapshot續局、原下注0.2、只結算一次、不新下注（contracts-1129d） |
| 提交描述 | 換，完成 | GAME_DESCRIPTION.md，本款機制與數字 |
| ship.sh、package gate | 換，完成 | 正確upload/TunnelTeller，15000×、4模式、5商店圖、hash及無stub核對 |
| 原美術檢查器 | 刪／換，完成 | retired_checks不出包；本款asset／frame／idle／cast／book／locale／audio guard |
| 原 make_replay_harness | 刪除使用，完成 | 不執行舊stories來源；本款CDP contract＋production_cdp驗真books重播 |
| Math bundle | 換，完成 | 本款160000 books全檢、reference1000／1000、4模式LUT；11-29不重算 |
| Mock／stub／備份 | 留在design供QA，完成 | production tree-shake dev mock，stage明確排除stub／dev／備份 |
| 縮圖、封面 | 換，完成 | 縮圖單礦工FG＋BG＋工作室logo；封面雙成年FG＋BG，200px亮度與辨識已驗 |

實機證據與限制見 new-games/tunnel-teller/QA_ACCEPTANCE_1129.md；平台發布狀態以 UPLOAD_README.md 為準。
