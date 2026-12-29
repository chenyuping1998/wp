# 催眠猴 12-09 整批重畫清單（從 src/game/assets.ts 清點，art-request-rules §2.7）

Stone 12-09：保留兩隻角色（hypnoCast mg／fg atlas、逐格動作），其餘照角色卡通描線畫風重畫。
style frame（`style-frame/`）過了才開這批；畫風、配色、線寬以 Stone 選的那組為準。

| 現在載入的 | 問題 | 整批要畫的 |
|---|---|---|
| hypnoSymbols h1–h5、s（＋frames 逐格 6 組） | 圖騰有噴槍光澤（水晶球、鈴）；直接貼在灰底 | 大圖騰卡框＋中獎亮框；圖騰本體重畫與否看 style frame 對照（重畫＝逐格動作 6 組也要重畫） |
| hypnoSymbols l1–l4（四色票券） | 卡上再放票券不合；沒有中獎逐格 | 小圖卡 4 張（星、月、菱、心，欄位色不同）＋中獎逐格（C1b） |
| hypnoWatches t1–t5、bronze／silver／gold | 立體光澤錶框 | 懷錶 8 階平塗重畫（×100+ 那階最搶眼，A6） |
| hypnoFrame corner／side／top | 木框寫實 | 盤框（九宮格）＋盤面底 |
| hypnoBackground bg_base／bg_free＋bunting、curtain、prop_* | 厚塗寫實帳篷，和角色不同畫風（G6a） | MG、FG 背景各拆物件層（天空雲、遠景帳篷、攤位、地面、彩旗兩串、氣球、旗子）；轉場布幕；道具列 |
| hypnoUi bar_strip、buybonus_plate(_lit)、button_single(_on).svg、ticker_plate、total_plate*、fs_counter_panel、fs_sign | 絨布漸層、程式圓鈕 | 下注列零件組（主控台、讀數牌一般／中獎、圓鈕一般／亮、轉動鈕一般／亮、直立 BUY BONUS 牌一般／亮）；FG 計數牌、FG 標牌、中獎金額牌三階 |
| medusaUiIcons 11 個 | 梅杜莎通用白色剪影（重複素材） | 手繪墨色圖示表 16 個 |
| medusaFx crack／rubble／glow／star／streak／vignette | 梅杜莎石化碎裂特效（題材不合、重複素材） | 馬戲團特效：彩紙、螺旋閃光、亮點、光束（平塗） |
| hypnoWinBanners big／mega／epic／superwin／max | 絨布漸層 | 大獎牌 5 階（字由遊戲排） |
| hypnoIntro intro_1–3 | 粉紅光暈生成插圖 | 開場頁／購買卡插圖 3 張（角色照母圖，不重畫角色本身） |
| 面板（HTML） | 範本深色面板 | 彈窗框、選項格一般／選中、按鈕一般／亮、功能卡 |
| 商店圖 | — | 縮圖（只有 MG 一隻）、封面 BG＋FG |
| anticipation、reelhouse_glow、symbols3 explosion（Spine） | 範本特效 | 先量現在畫面上看起來怎樣再決定 |
