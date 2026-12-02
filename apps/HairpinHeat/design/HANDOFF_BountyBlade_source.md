# Bounty Blade — handoff

## 現況（2026-11-13）——從這裡接

**Step 0：這個資料夾還是 Wild Alchemy，只改了套件名（`bounty-blade`）和埠（3064）。** 開得起來（`bountyblade-dev`，畫面是 Wild Alchemy），還沒有任何 Bounty Blade 的規則、事件或美術。

- 企劃書：`/Users/stone/stake-engine/new-games/bounty-blade/SPEC.md`（v0，等 Stone 回「對」）。
- 數學：`/Users/stone/stake-engine/math-sdk/games/bounty_blade/`：規則、事件、5 個模式的骨架都在；`design/regress_reference.py` 把參考遊戲 322 局餵進本款的回合邏輯，事件逐一相同（322/322）。輪帶與權重是第一版，還沒過最佳化（`design/measure_raw.py` 的原始數字偏高，見 SPEC 第 8 節）。
- 繼承清單：`design/INHERITED.md`，每一項都還沒處理。
- 來源遊戲的交接檔：`design/HANDOFF_WildAlchemy_source.md`（只供查來源怎麼做，不是這款的現況）。
- 共用套件：`wp-bounty/packages` 帶著 `wp-alchemy` 未提交的四個檔（`EnableSpaceHold.svelte`、`EnableShortcuts.svelte`、`stateUi.svelte.ts`、`createPrimaryMachines.ts`），和已發布的 Wild Alchemy front v7 一致；這棵樹裡也還沒提交。
- 平台 slug 還沒建（請 Stone 建 `bounty-blade`）。

## 2026-11-14：對決演出的素材與時間軸

- Stone 看過離線算的完整對決影片（兩種結局）並說「可以，照這個接進遊戲」。
- 素材：`static/assets/sprites/bountyBlade/duel/`：四個動作各一張圖集（`ronin_strike`、`rival_strike`、`ronin_falls`、`rival_falls`，各 15 格，pixi spritesheet JSON，每格帶 `anchor`）＋四張靜態圖（`standoff_ronin`／`standoff_rival`／`victory_ronin`／`victory_rival`）。來源與匯出腳本在 `new-games/bounty-blade/art/2026-11-13-duel-frames/review/`。
- 時間軸常數：`src/game/duelTimeline.ts`（和離線算圖 `review/build_duel.py` 同一組數字，要一起改）。
- **還沒有任何元件使用它們**：盤面仍是來源遊戲的 6×6，要先照 `design/INHERITED.md` 換成 5×5 與這款的事件，再做 `DuelReel` 元件。

## 2026-11-14 — frontend-presentation（照 design/FRONTEND_BRIEF_1114.md 改成 Bounty Blade）

**Did:** 盤面 5×5／3:2、14 個符號、新事件（fireReel／duelReel／duelProgress／duelSpin／wincap）全部接上 handler；FG／SFG 流程、SLASH SPIN 進度條、DUEL 整輪（照 duelTimeline.ts＋build_duel.py）、VOLLEY／SLASH 整輪（過渡版）、報獎三段＋得分預告、五個下注模式的 betModeMeta。舊遊戲的寬轉輪／大格／合併路徑／WILD 轉換／階梯 HUD／側邊 rig 已刪。

### 六步狀態
| 步驟 | 狀態 | 怎麼驗 |
|---|---|---|
| 1 盤面、揭曉、線獎、WIN、finalWin | **完成、已跑** | headless CDP 1440×900（`qa/1114/tools/play_books.mjs`）：base 全部 14 類 26 本 book 跑完、0 console 錯誤、WIN 欄＝finalWin。停輪：第一輪 0.88 s、之後每 0.30 s；沒贏結束 2.4 s（規格 2.3）、線獎 3.3 s（規格 3.4）；聽牌每輪 +1.8 s 一次一輪；turbo 全部約 0.6 s 一起停 |
| 2 FG／SFG 進出、計數、加局、進度條、wincap | **大部分跑過** | bonus、bonusRetrigger×2、superNoSlash、superSlash1[0] 跑完、WIN＝finalWin、0 錯誤（含 duelSpin→SLASH SPIN 盤）。**沒跑完**：superSlash1[1]、superSlash2、superSlash3、naturalFg、naturalSfg、wincap（收工時中斷）。進場卡等 START，用 `?autostart=1`（只在 dev）或自動模式自己按 |
| 3 DUEL | **完成、已跑** | 截圖 `new-games/bounty-blade/qa/1114/duel_standoff.png`、`duel_after_flash_strike.png`、`duel_winner_portrait.png`；duelReel 到 winInfo 5.3 s＝0.2 漩渦＋duelDuration 5.08 |
| 4 VOLLEY／SLASH | **舊版（過渡）已跑；真圖版只寫了草稿** | 過渡版 VOLLEY（FIRE 符號大圖＋程式畫苦無）時間照 REF_TIMING 跑過；SLASH 過渡灰板在 superSlash1 裡跑過。**照 volleyTimeline.ts／slashTimeline.ts 用真圖的新版在 `design/drafts_1114/`（VolleyReel.svelte、SlashReel.svelte、flameFrame.ts、newkeys.txt＝要加進 assets.ts 的 key），沒套進 src、沒編譯、沒跑** |
| 5 報獎三段、得分預告 | 寫好、跑過時間 | midWin 10–25× 中央數字、big/super/mega 每級 3 s、得分預告（≥100× 燒框 1.7 s）在 book 跑過且回合完成；**沒截圖目視**。用真大獎背景的 Win.svelte 草稿在 drafts_1114，未套 |
| 6 五模式、購買選單、規則文字 | **一半** | betModeMeta 五模式＋英文確認文字已改；載入畫面、開場卡文字已改成本款。**購買選單（ModalBuyBonus）仍只顯示舊兩張卡的版型、規則／賠率表（rulesText.ts）仍是舊遊戲文字**：草稿 `drafts_1114/patch_buy.py`、`rulesText.ts`，未套 |

### 我自己決定的（Stone 沒回）
- SLASH SPIN 盤：book 的 anticipation [1,2,3,4,5] 只當「五輪起火框」，輪照一般 0.3 s 停，不每輪加 1.5 s（否則一盤 9 s）。
- 對決勝方與輸方倍數的種子：client 拿不到 book id，用「該局第一盤盤面＋finalWin」雜湊當局 id，再混盤號（`bookEventHandlerMap.boardSeed`）。重播一樣。
- DUEL 由 VS 那一格長成整輪（離線影片是由輪中央長）；倍數字超出輪寬時往內收（Saira 比 Impact 寬）。
- 動作 spritesheet 的 meta.scale 已讓 pixi 以 1x 載入，所以 DUEL 圖集畫 scale 1（不是 duelTimeline 的 artScale 0.5）；靜態圖照尺寸畫。
- 第一輪停輪提前：`FIRST_STOP_LEAD = -0.12`（headless 量 1.33 s → 0.9 s）。
- 本款 turbo 會加速演出（timeScale.ts），和來源遊戲相反。
- config.ts：math 還沒產 config_fe，`design/sync_math_config.py` 改成從 game_config.py／paylines.json／reels 直接組；之後有 config_fe 會優先用它。

### 還是來源遊戲（Wild Alchemy）東西的（送審前要換）
下注列板子與圖示（`assetsHud.ts` 的 wa* key）、音效／BGM、符號待機／落地動作表、fx_glow 等粒子貼圖、`static/assets/castSpine43`、`sprites/wildAlchemy*` 檔案還在 static（已不註冊的也還沒刪）、rulesText／ModalPayTable／ModalGameRules 文字、ModalBuyBonus 背景 key。i18nText 裡大量舊 key 未清。

### 新到的美術（ASSETS_1114.md）接了哪些
接了：H2／H3／H5／KILL 符號（同檔名自動生效）、DUEL 圖集。**沒接**：volley/、slash/、scene/、hud/、fx/、people/ 全部（清單在 design/INTERIM.md；key 清單在 drafts_1114/newkeys.txt）。協調者更正：兩個側邊角色都站盤面**右邊**面向盤面；ronin.png 照畫、kunoichi.png 要左右翻。

### 已知問題
- 兩個 headless 批次曾同時跑過一次（我第一次背景啟動沒有真的停），違反「一次一個瀏覽器」；結果兩份一致。
- 開場卡 BUY BONUS 小牌字看不見（墨底墨字）。
- 側邊角色過渡剪影在 1440×900 放不下（側邊不足 110 px）所以沒畫；16:9 寬螢幕才會出現。
- svelte-check／build 都沒跑（記憶體規則＋時間），只靠 dev server 實跑；刪掉的檔案若還有型別引用會在 build 時出現。
- 另外有一個不是我開的 headless Chrome（pid 2943，wa-qa1111，390×844）一直在跑，沒動它。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1114/tools/cdp_lib.mjs`、`play_books.mjs`，結果在 `qa/1114/runs/`，截圖三張在 `qa/1114/`。
- 沒改 `packages/`、math-sdk、其他 app。沒 commit。

## 2026-11-14 round B — frontend-presentation（照 design/FRONTEND_BRIEF_1114B.md：接上整批真圖＋本款音效）

**Did:** 盤框、Logo、三個場景（物件層、各自會動）、側邊角色靜態圖、下注列 v3 換裝、四張卡購買選單、面板／計數牌／SLASH SPIN 進度條與卷軸、懸賞令轉場、三級大獎畫面、火框、VOLLEY／SLASH 整輪改真圖並照 volleyTimeline.ts／slashTimeline.ts；本款 58 個音檔照 `design/AUDIO_MAP_1114.md` 接上；協調者 03:40 審圖的六點全部修完並重拍；直式 390×844 修好盤面超出畫面；svelte-check 0 錯誤、建置通過。

### 證據（全在 `new-games/bounty-blade/qa/1114b/`；`superseded/` 是修正前的舊圖，保留不刪）
| 步驟 | 狀態 | 證據 |
|---|---|---|
| 1 VOLLEY／SLASH | 完成、已跑 | `step1/baseVolley0_0_fireReel_t0.35`（跪）`t1.95`（扇開＋×2）`t2.80/t2.86/t3.20/t3.26`（擲刀、命中爆開）`t4.60`（擲完）；baseVolleyTwo／buyVolley `*_fireReel_t*`；SLASH `superSlash30_0_duelReel-duelSpin_t0.60`（門關）`t1.50`（平靜）`t1.75`（驚嚇）`t1.98`（閃白）`t3.10`（垮下＋×7）；`baseDuelShown0_0_duelReel_t1.20`＝強制 200x／100x 的對峙（數字縮在角落、不蓋臉；強制只改顯示，QA 工具 `--force-duel`） |
| 2 場景 | 完成、已跑 | `step2/{mg,fg,sfg}_{1920x1080,1440x900}_{a,b}.png`（a、b 相隔 2 秒，物件有動）。FG／SFG 這組是直接設 `stateGame.gameType/bonusType` 截的；真的進場轉換在 step3 bonus 截圖 |
| 3 HUD | 完成、已跑 | `step3/bar_idle_*`、`bar_hover_buy_*`（吊牌自己亮）、`bar_hover_menu_*`、`buy_menu(_hover)_*`、`intro_card_1920x1080`（BUY BONUS 吊牌字可讀）、`loading_*`、`payTable*`、`gameRules*`（兩頁打開 0 錯誤）、`bonus0_0_freeSpinTrigger+1.9/+2.4/+3.4/+4.6`（閃、懸賞令轉場、面板）、`updateFreeSpin+1.2`（計數牌）、`freeSpinEnd+1.2/+3.0`（結算，小判在面板後）、`superSlash30_0_duelProgress+1.6`（進度條）`freeSpinRetrigger+0.5/+1.6`（卷軸 +3）`duelSpin+0.4`（火線）、`megaWin0_0_setWin+0.8`（板上數字）`+2.6/+5.6/+8.8`（BIG／SUPER／MEGA） |
| 4 補跑 | 完成、已跑 | `step4/run_normal.log`：superSlash2、superSlash3、naturalFg、naturalSfg、wincap 一般速度全完成、WIN＝finalWin、0 console 錯誤，音檔請求全在 `bounty_blade/`、200/206（report 的 `audio` 欄；superSlash1[1] 在 step1 那批）。turbo：`step4/turbo/run_pass1_feature_books_not_turbo.log`（23 類；base 類有 turbo，但**功能類那次沒真的進 turbo**：舊 QA hook 設的 isTurbo 被 stopButtonEnable 清掉）＋`run_pass2_features.log`（9 個功能類用 persistent turbo 重跑：bonus 58→20.6 s，全完成、WIN＝finalWin、0 錯誤）。截圖是審圖前拍的，已移到 `superseded/` |
| 5 直式 390×844 | 完成、已跑 | `step5/`：idle `bar_idle_390x844`、線獎 `baseWin0_0_winInfo+0.8`、DUEL `baseDuelShown0_0_duelReel_t*`、VOLLEY `baseVolley0_0_fireReel_t*`、購買 `buy_menu_390x844`、大獎 `bigWin0_0_setWin+*`、SFG 條帶 `naturalSfg0_0_*`。全部回合完成、0 錯誤 |
| 6 檢查／建置 | 完成 | `step6/svelte-check_3_final.txt`（0 錯誤，1 個 tsconfig 警告是原本就有的）、`gates_final.txt`（build 的 15 個 gate 全 exit 0）、`vite_build_final.txt`（建置成功）。**注意**：`pnpm run check:types` 指向的 svelte-check 路徑在這棵樹的 node_modules 不存在，所以 `pnpm build` 會在那一步失敗；我用 `wp-alchemy` 同版本 svelte-check（4.7.6）跑，再 `pnpm exec vite build`。建置跑了兩次（第一次後又改了 fx 貼圖路徑與註解，第二次是最終版） |

### 我自己決定的
- 橫式盤面往左：盤框左邊留「盤框外剩餘寬度」的 28 %（style frame 量的），盤面大小不變（`stateGame.svelte.ts` BOARD_LEFT_SHARE）；盤框比例用真圖（`constants.ts` FRAME_INK_W/H），cornerLogo／hudLayout 跟著改。
- 直式：盤面也要塞進螢幕寬（3:2 格子比高寬；原本只看高度，390×844 跑出三輪）。
- 側邊角色：在盤框墨線**和下注列右端**的右邊（審圖第 4 點：1920 時袴蓋到 auto/turbo），寬 ≤ 右帶 94 %、高 ≤ 畫面 80 %、腳在 95 % 高；右帶 < 130 px 不畫；直式不畫。**女忍者不翻轉**（協調者更正：照原圖她的頭和鼻子已朝盤面；round A 那段「kunoichi.png 要左右翻」作廢）。
- 免費遊戲計數牌與進度條：橫式放右帶上方、女忍者縮到下面（16:10 左帶只剩約 40 px）；右帶太窄才回左邊。直式用整條上方條帶（原本只用左半，字讀不到）。
- Logo：橫式左上、時鐘下，只蓋盤框木邊；免費遊戲中收起。時鐘列不再打字 BOUNTY BLADE。
- 盤面底 #181e48＋細亮分隔線。VOLLEY 輪底：整片 #2b3a67、腳下地帶 #222f56（審圖第 2 點）。
- 倍數：DUEL 對峙 ≤ 46 % 輪寬靠上角；VOLLEY／SLASH 縮在 tag_plate 72 % 內。
- 大獎：人物在左三分之一，標題吊牌與金額在右三分之二；BIG 墨字米紙邊、SUPER／MEGA／MAX 朱紅墨邊；金額在 panel.png 紙面墨字（審圖第 3 點）。小判雨用 `symbols/H5.png` 縮小（`WinCoins.svelte`／`WinCoinsLayer.svelte`），舊 coin 圖集已不註冊。層級之間直接換，**沒做撕紙轉場**。
- 購買卡：圖示掛在繩子三角區，名稱／倍數／金額在吊牌紙面，長名稱縮字（審圖第 5 點）；hover 換 buy_plate_lit。引言 16 語改「直接進入其中一個玩法」。
- 下注列：bar_plate 九宮格、Buy 用吊牌＋苦無圖示；BET 框等程式色改靛藍系；turbo 仍是程式畫閃電（要顯示開關）。
- 場景物件位置全寫在 `design/scene/build_scene_layout.py`（產生 `sceneLayout.json`、`assetsScene.ts`）；SceneLife 新增 drift／fall／fly／fireflies／brazier。
- 音效：照 AUDIO_MAP；turbo 不放分數預告音、DUEL turbo 不放拔刀與倒地；斬擊音提前 0.07／0.10 s 對咬點；SLASH SPIN 換 bgm_slash，下一個 updateFreeSpin 換回。
- gate：`check_reel_stop_sound.mjs` 改成本款契約（沒有合併大格；拍子木 1–5 依序；聽牌輪用重音）；`check_symbol_weight.py` 原本量的是來源遊戲「不透明方卡」階梯，對本款去背符號不成立，**改成只報數字不判定**（等本款的階梯定案）；`check_sounds.mjs` 訊息字改名。`ResumeBet.svelte` 重播重置改成本款（清展開輪、SLASH 進度條），原本送的是來源遊戲的 blocks／ladder 事件。
- 通用粒子貼圖（fx_glow 等 4 張）複製到 `sprites/bountyBlade/fx/soft/`，src 已不引用任何 `wildAlchemy*`／`wild_alchemy` 路徑。

### 還沒做／已知問題
- 規則頁 Controls 段仍是舊文字（「marked with a flask」「either of the two free-spin features」「3, 4, 5 and 6 of a kind」）——協調者的檔，沒動。見 `step3/gameRules_1920x1080.png`。
- `static/assets/audio/wild_alchemy/`、`static/assets/sprites/wildAlchemy*`、`static/assets/castSpine43`、`sprites/bountyBlade/bg_mg_interim.png` 都還在磁碟（build 會整包複製 static/）；`stage_frontend.py` 沒有排除機制，**打包前請協調者刪或移走**。
- 大獎層級間撕紙轉場、側邊角色動作（rig）沒做。直式不畫側邊角色。
- 截圖用 headless setTimeout 對事件，pixi extract 要 0.2–0.5 s，短窗（刀在空中 0.1 s）是靠連拍幾張抓到，沒有逐格驗時間。所有時間點都是 headless CDP，不是可見視窗。
- 一個不是我開的 headless Chrome（pid 2943，wa-qa1111）一直在跑，兩次建置時它也在；沒動它。
- 音效只驗了「請求的檔都在 bounty_blade/ 且 200/206、checker OK」，**沒有人耳試聽**。

**Next:** 協調者：規則 Controls 段文字、打包前清掉 wild_alchemy 等來源素材、修 `check:types` 的 svelte-check 路徑（或在這棵樹裝 svelte-check）。美術：側邊角色 rig、（可選）大獎撕紙轉場。QA：可見視窗目測 VOLLEY 擲刀與 SLASH 的節奏、音畫同步。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1114b/tools/`（`play_books.mjs`＝1114 版加 `--after`／`--at`／`--force-duel`／persistent turbo／音檔請求紀錄；`cdp_lib.mjs` 複製；`scenes.mjs`、`probe_bar.mjs`、`ui.mjs`、`intro.mjs`、`portrait.sh`、`reshoot.sh`），結果在 `qa/1114b/`。
- 沒改 `packages/`、math-sdk、其他 app。沒 commit、沒 push、沒上傳。

## 2026-11-14 round C — frontend-presentation（照 design/FRONTEND_BRIEF_1114C.md：修自我檢查的 13 項）

**Did:** 13 項全部處理（11 項改好、第 10 項判定為量測假象不改、第 3 項的字下限照下注列自己的字）。證據全在 `new-games/bounty-blade/qa/1114c/`（工具 `tools/`）。svelte-check 0 錯誤、`pnpm run build` 15 個 gate 全過；沒跑 ship.sh。

### 逐項
| # | 結果 | 改了什麼 | 證據（qa/1114c/） |
|---|---|---|---|
| 1 H14 FG 後殘留贏線 | 修好 | `bookEventHandlerMap.ts`：reveal、freeSpinTrigger、freeSpinEnd（進 FG 結算前＋換回主盤後）都清 `lastWinLines`／贏格／線；`utils.ts` 閒置輪播每一輪都確認名單還是同一盤，盤換了就停 | `item1/1440x900_bonus_idle{00,05,10,15}s.png`（買 BOUNTY HUNT 到底、BACK 後 0/5/10/15 s）、`item1/1440x900_wincap_idle*.png`；兩者 lines=0、cells=0、畫面上只剩下注列三個金額 |
| 2 H13 4:3 FG HUD | 修好 | `hudLayout.ts` 橫式改用畫面 px 決定：A 盤面右帶頂端（16:9/16:10，牌寬 ≥200 px 時）；B 近正方形畫面（4:3、5:4）盤面佔滿寬時，計數牌放下注列**左邊**、SLASH 量表放下注列**右邊**（FG 時購買吊牌本來就收起），都在盤框下方；兩者取牌較大的；盤面不縮（FG 開在 MG 盤面大小）。右帶有人物（≥130 px）時不用 B。`MummyBar.svelte`/`barFootprint` 多報 left/top。計數牌標題字 0.2→0.23 倍牌高 | `item2/<size>_{FG,SFG}_hud.png` 七個尺寸（SFG 量表 3/6＝半滿）；字高：1920 19–33、1440 15–27、1280×960 19–33、1024×768 16–31、800×450 12–24、400×225 7–11、390×844 9–16 px；全部 offscreen=0。實際 book：`item2_real/1280x960_superSlash2_*.png` |
| 3 [195] pop-out | 修好 | HUD：400×225 牌吃滿右帶寬（人物在 <130 px 帶本來就不畫），標題 7 px／數字 11 px／SLASH SPIN 9–10 px＝等於下注列自己的字（BALANCE 7–8、金額 11–13 px），這是我定的「下限」。時鐘：`GameClock.svelte` 壓到盤框時先縮到盤框旁或上方放得下，<0.5 倍就不畫（1280×960、1024×768、400×225 不畫；800×450 0.63 倍；1440 0.9 倍）。購買選單：矮橫式（≤34rem 高）四張卡一排、BUY 鈕緊接在牌下、說明在鈕下；≤17rem（pop-out S）說明與引言收起（確認窗有同一段字）；仍超出時底部釘「SCROLL FOR MORE」＋箭頭 | `item2/400x225_*`、`item2/800x450_*`、`item3/400x225_en_buymenu(_x2).png`（四張全見、不用捲）、`item3/800x450_en_buymenu.png`（四顆 BUY 都在第一屏、捲動提示） |
| 4 [243] 重播卡 | 修好 | `ReplayIntro.svelte` 矮橫式改兩欄（左成本、右贏分）、全部收緊 | `item4/400x225_replay_card.png`（鈕 155–180／225）、`800x450`（306–349／450）、1440、390；卡片都不捲動 |
| 5 H15/H16 封頂 | 修好 | winInfo 後面跟著 wincap 的那一盤：線照畫、**不畫每線金額**，線畫完在盤面中央一個總額牌＝封頂金額，接著 MAX WIN 畫面；閒置輪播同樣不畫每線金額。FG 被封頂結束時結算卡不寫「IN N FREE SPINS」 | `item1/1440x900_wincap_winInfo#2+1.2.png`（19 線＋單一 $20,000.00）、`wincap+0.8`（MAX WIN）、`freeSpinEnd+3.4`（結算無局數行） |
| 6 [194] 觸控 BET | 修好 | 原因：手指放開時開選單，瀏覽器隨後補發的 click 打在剛出現的背景鈕上把它關掉。`InlineBetMenu.svelte` 開啟後 450 ms 內的 click 一律吃掉 | `item6/390x844_bet_touch_after.png`；log：短按、250 ms 長按都開、點金額改注、DONE 關閉（390×844、425×812） |
| 7 H3 hover | 修好 | BET 框 hover：自己的邊框亮金、底色只亮一階靛藍、字不變黑 | `item7/bet_rest_vs_hover.png` |
| 8 H4 | 修好 | 載入畫面整段字（格數／線數／MAX WIN、進度、提示）放在 `hud/panel.png` 九宮格紙牌上，牌頂離 logo 6 px；DUEL 三個倍數字各墊一塊墨色小牌（金邊），牌也算進 46 % 寬度限制 | `item8/loading_sheet.png`、`item8/duel_plates_sheet.png` |
| 9 重複倍數 | 修好 | `WinLines.svelte` 線金額牌在「倍數」那一拍不再換成「×N」，倍數只在展開輪的牌上 | `item9/volley_mult_sheet.png`（+0.5/0.9/1.3 s） |
| 10 H12 置中 | **判定不改** | 兩個都是逗號尾巴：同一字型「,」下伸 6.2 px。下注表長金額 dy 1.26 px，拿掉逗號量＝0.01 px；短金額 0.01。下注列餘額 glyphs 7 %，拿掉逗號＝0.0 %，數字上伸 29.2 與大寫 28.9 一樣。把整串連逗號一起置中反而會讓數字偏高 | `item10/audit_as_selfcheck_1440x900.log`、`betmenu_digits_only_1440x900.log`、`bar_balance_comma_1440x900.log` |
| 11 [274] 無效 rgs_url | 修好 | 姊妹作 Wild Alchemy 沒有連線錯誤提示（同樣行為被批准過），所以沒東西可移植；自己做 `ui/ModalError.svelte` 取代共用的：連不上→「Connection problem / The game could not reach its server…」＋RELOAD；RGS 回錯誤碼→「The game server reported an error…」＋小字錯誤碼。16 語（`i18nText.ts` errorTitle/errorConnection/errorServer/errorReload）。疊在開場卡上面（zIndex.modal+40），不用先點掉開場卡 | `item11/1440x900_en_invalid_rgs_0.png`、`400x225_de_*`、`1440x900_ar_*`＋log：rawTypeError=false、RELOAD 在最上層。測法用 `rgs_url=localhost:9`（不送到外部主機） |
| 12 買卡長字 | 修好 | 檢查無重疊無裁切；另外讓四張卡的 BUY 鈕對齊同一高度（說明區吃剩餘高度） | `item12/summary.txt`＋`item12/<size>_{en,de}_buymenu.png`（1920、1440、1280×960、390×844、800×450、400×225） |
| 13 音檔名 | 修好 | `vial_fill.wav`→`multiplier_stamp.wav`、`ladder_step.wav`→`board_number.wav`（Sound.svelte、generate_bounty_blade_audio.py、AUDIO_MAP_1114.md；產生器的亂數種子字串保留舊名，重建仍逐位元相同；沒重產任何檔）。checker 不用改（它沒寫死這兩個名字） | `gates/build.txt` 第 31 行 `OK: 58 Bounty Blade audio files` |

H17（開場卡內文）：德文、阿拉伯文四張卡內文都是該語言（`introH17/1440x900_{de,ar}_intro.png`）。

### 我自己決定的
- 4:3 的 FG HUD 用「下注列兩旁」而不是縮盤面（縮盤面會讓 MG 也跟著縮）。
- pop-out S 的字下限＝下注列自己同尺寸的字（標題 7 px、數字 11 px），因為右帶只有約 95 px 寬，牌的比例固定。
- 時鐘在會壓到盤框又縮不到一半時直接不畫（1280×960、1024×768、400×225）。
- 第 10 項不改（理由見上表）。
- 封頂盤的總額牌用程式畫的深色圓角牌（和線金額牌同一套），不是新圖。

### 驗證
- 修完後（瀏覽器全關、dev server 關）：`node design/run_svelte_check.mjs` 0 錯誤 1 警告（原本就有的 tsconfig 警告）→ `qa/1114c/gates/svelte-check.txt`；`pnpm run build` 15 個 gate 全 OK、vite 建置成功 → `qa/1114c/gates/build.txt`（`build/` 已重建）。
- 之後 dev book baseWin、baseVolley、baseDuelShown、bonus、superSlash2、megaWin、wincap 在 1440×900 與 390×844 各跑一次：14 局全完成、WIN 欄＝finalWin、0 console 錯誤、音檔請求全 200（含改名後的 `multiplier_stamp.wav`、`board_number.wav`）→ `qa/1114c/play/run_{1440x900,390x844}.log`＋各局結束截圖。
- 全部是無頭 Chrome＋CDP（`qa/1114c/tools/`，一次一個瀏覽器）；時間點截圖是 setTimeout 對事件，不是逐格。

### 沒驗到的
- 真手機觸控（只有 CDP 觸控模擬 390×844、425×812）；BET 防誤觸 450 ms 是否會吃掉極快的第二下沒測。
- 封頂畫面只用 dev book `wincap`；打包後的 BASE 1875 由協調者再跑。
- 1024×576、425×812、320×568 的 FG HUD 沒拍（量了 1920、1440、1280×960、1024×768、800×450、400×225、390×844）。
- 打包版（`dist/`、`upload/`）沒重做，self-check 工具 `selfcheck-1114/tools` 是對打包版的，沒重跑。
- 沒人耳聽。

### 看到但不在清單上的
- dev 的 mock RGS 重播卡寫「Payout Multiplier 119510x / Total Win $119,510.00」（superSlash2 實際 1,195.10×）：mock 給的 payoutMultiplier 單位沒除 100；打包版 stub 的自我檢查是對的，所以應該只是 dev mock。
- 開場卡第四張「BUY BONUS」標題在德文、阿拉伯文仍是英文（其他三張是遊戲名詞 VOLLEY／DUEL／BOUNTY HUNT，照原文可以；BUY BONUS 是說明字）。
- DOM 彈窗（購買選單、錯誤窗）每個都有兩份，一份在畫面外（版面元件掛了兩次）；不影響畫面，但測試工具要取最後一份。
- 共用 Authenticate 失敗時 `console.error(TypeError: Failed to fetch)` 仍會出現在 console（玩家看不到）。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1114c/`（工具與證據）。附加 `docs/handoff/bounty_blade.md` 一段。
- 沒改 `packages/`、math-sdk、其他 app。沒 commit、沒 push、沒上傳、沒跑 ship.sh。

**Next:** 協調者：重新打包後用 `selfcheck-1114/tools` 重跑 §7 的五個指令＋BASE 1875 封頂；決定開場卡「BUY BONUS」要不要翻譯。QA：真手機點 BET、pop-out S 實機看 FG 計數牌是否夠讀。

## 2026-11-14 round D — frontend-presentation（照 design/FRONTEND_BRIEF_1114D.md：側邊角色改成 Spine 4.3 rig）

**Did:** 浪人（主遊戲）、女忍者（兩種免費遊戲）改用 spine-motion-kit rig（vendored spine-core 4.3.13），兩個都左右翻、面向盤面；五種反應（enter／watch→watch_loop→watch_end／win_small／win_big）接到 book 事件與既有演出；淡入淡出先壓平再整張淡（AlphaFilter）；腳下墨色接觸陰影。

### 改了哪些檔
- `src/components/Cast.svelte`：只算位置（右帶、地板線、高度上限、FG 計數牌／進度條下方、直式與右帶 <130 px 不畫），換角色用 `{#key who}`；開場先載入兩個 rig。
- `src/components/CastSpine.svelte`（新）：rig 播放器、反應狀態機、位置（量過所有動作的範圍）、遮罩、陰影、淡入淡出。dev 才有 `window.__BB_CAST__`（QA 用）。
- `src/game/castRig43.ts`：量測改成 toward（rig +x＝翻轉後朝盤面）／away，`enter` 不算在左右範圍內。`castSpine43.ts`：加 `reachX()`；註解改成「a sibling app」。
- `src/game/stateGame.svelte.ts`：CastCue 換成 `enter|watch|watchEnd|winSmall|winBig`（`__HM_CAST__` 註解跟著改）、新 `sceneCovered`、新 `housingInkBottom()`。
- `src/game/bookEventHandlerMap.ts`：fireReel／展開的 duelReel（DUEL、SLASH）開始 watch、這盤最後一個演出結束 watchEnd；聽牌在 reveal 停輪後 watchEnd（後面還有演出就不放）；winInfo <10× 每盤一次 winSmall；setWin ≥10×（中央數字或大獎）winBig；freeSpinEnd 總額 ≥10× winBig；進／出 FG 換場後 enter。拿掉舊的 `feature`/`trigger`/`win`/`bigWin`。
- `src/components/Anticipations.svelte`：聽牌開始（第二顆 scatter 落下、下一輪開始聽牌）發 watch。`EntryReveal.svelte`：盤面第一次出現發 enter。`Transition.svelte`／`TransitionAnimation.svelte`：`sceneCovered`（加 `onclear`，海報開始飛走時）。
- `src/game/assetsBounty.ts`：註冊 `bbCast43Ronin`／`bbCast43Kunoichi`（type `sprites`）；**移除 `bbRonin`／`bbKunoichi`**（沒有別處用；PNG 還在 static，沒刪）。
- `static/assets/cast43/{ronin,kunoichi}/`：`design/build_game_cast.py` 產出（ronin rig sha 5ffa695db4c152f4、kunoichi c834083548d032bb，17:32 的版本）。rig agent 改完後重跑同一指令即可。
- `design/check_assets_exist.mjs`：路徑規則加 `cast43`（否則新資產不被檢查）。

### 我自己決定的
- **浪人的 `enter` 是從盤面那側走進來**（rig 空間起點 x=+793、休息 +375；翻轉後＝從盤面裡出來）。不能為了它把人縮小 36 %，所以：左右範圍不算 `enter`；`enter` 開始後先隱藏，等他身體回到量測範圍內（reachX ≤ toward×1.02，約 0.4 s）才淡入；再加一個遮罩保底（盤框墨線以右、盤框下緣以下改成右帶左緣以右）。結果浪人的進場實際上只看到後半段「站定」＋淡入。女忍者 `enter` 從畫面右外側進來（正確方向），整段都看得到。
- `enter` 碰到換場轉場時等海報開始飛走（`sceneCovered` 變 false）才播，不然整段在遮罩下播完。
- 沒收到 enter 的路徑（例如 finalWin 直接改回 basegame）2.5 s 後直接以 idle 淡入。
- win 在 watch 中：先 watch_end 再 win。watchEnd 在 watch 前段：排在 watch 之後。
- 反應一律用 rig 自己的速度（turbo 也是），沒有東西等它。
- FG 結算（freeSpinEnd）總額 ≥10× 也放 win_big（簡報沒寫，順手；<10× 不放）。觸發 FG 時不放任何反應（舊的 `trigger` 拿掉）。
- 開 dev server 用 Bash 背景跑而不是預覽窗格：預覽窗格本身是第二個瀏覽器，違反 8 GB 一個瀏覽器規則。

### 驗證（證據全在 `new-games/bounty-blade/qa/1114d/`，工具 `tools/`）
- 1920×1080、1440×900，主遊戲＋免費遊戲（1920 FG、1440 SFG）：`<size>_{mg,fg,sfg}/`：`sheet_enter.png`（live 3 張＋時間凍結精確 3 張 t=0.05/0.35/0.7）、`sheet_idle.png`（6 張隔 0.5 s）、`sheet_cues.png`（win_small、win_big、watch、watch_loop、watch_end）、`log.json`（每張的 clip、時間、外框、重疊）。idle：雙腳骨骼 6 張完全不動（不滑），衣擺／袖／穗／頭在動。
- 臉朝盤面：`heads_native_board_on_left.png`（四張原尺寸頭部，盤面都在左邊；鼻子、眼睛都朝左）。
- 真 book 1440×900（`books_1440x900/`，`cast_shots.jsonl`）：baseWin(3)、baseDuelShown(3)、baseVolley(3)、baseScatter2(2)、bonus、superSlash1(2)、megaWin，**16 局全完成、WIN＝finalWin、0 console 錯誤**。抓到：DUEL 中 watch_loop、VOLLEY 中 watch_loop、聽牌中 watch_loop（baseScatter2_0，第 3–5 輪聽牌）、win_small、win_big（megaWin setWin、SFG setWin）、FG 進場女忍者 enter（海報飛走時）、FG 退場浪人 enter（`*_cast_end`）。`sheet_cues_books.png`、`sheet_fg_change.png`。
- 重疊：每張截圖都量人物外框 vs 下注列各板、計數牌、進度條、logo、右帶左緣、畫面右緣：**一般動作 0 重疊**。只有 `enter` 有 `pastBandEdge`（浪人 t≈0.05 被遮罩切掉＋此時是隱藏的）和女忍者進場前段 `pastScreenRight`（從畫面外進來，刻意）。
- 1280×960、1024×768、390×844：`absent/`：人物不畫（visible=false、可見 mesh 0）、0 錯誤。Cast 只讀版面不寫版面，所以其他東西不會動；沒和 round C 截圖逐像素比。
- 瀏覽器、dev server 都關掉後：`gates/svelte-check.txt` 0 錯誤 1 警告（原有）；`gates/build.txt` `pnpm run build` 全部 gate OK、建置成功。

### 沒驗到的
- 浪人 enter 的前半段實際上被隱藏，我只截到淡入中與站定，沒有逐格看淡入時的接縫（截圖 0.1–0.3 s 一張）。
- 時間凍結的精確格：設定後 0.12 s 才截，女忍者／浪人在凍結時淡出邏輯可能已動作，精確格主要是看姿勢。
- 只有無頭 Chrome＋CDP，沒有可見視窗、沒有實機。1440×900 以外的尺寸沒跑完整 book。turbo 沒跑。
- 沒逐關節檢查 rig 本身的破圖（那是 rig agent 的事）。

### rig 本身看起來不對的（給 rig agent）
1. **浪人 `enter` 方向反了**：從 rig 的 +x（＝盤面那側）滑進來，起點 x=+793（休息 +375）。遊戲裡會從盤面裡走出來；請改成從 -x（遠離盤面那側）進場，像女忍者。
2. **浪人反應幅度太小**：遊戲裡他約 370 px 高（1440×900）／約 470 px（1920），win_small／win_big／watch 和 idle 幾乎看不出差別（`1440x900_mg/sheet_cues.png`）。女忍者的反應看得出來（甩苦無、雙手）。
3. 浪人 `報告.md` 自己標「頭頸交界 @0s 368px²」接縫警告、「持道具 R 前臂沒有朝上」，遊戲尺寸下沒看到明顯破洞，但沒放大逐格查。
4. 女忍者 `enter` 0.6 s 時 tassel 往盤面伸到 406（其他動作最多 357），超出量測範圍一點，會被遮罩切掉幾 px（看不出）。
5. 女忍者 rig 有 `flip`／`guard`／`land` 事件，遊戲沒用。

**Next:** rig agent：上面 1、2。協調者：rig 定稿後重跑 `design/build_game_cast.py`（不用改程式），再跑一次 `qa/1114d/tools/idle_cues.mjs` 與 `play_books.mjs ... --when=...`；`static/assets/sprites/bountyBlade/people/{ronin,kunoichi}.png` 已無引用，打包前可刪。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1114d/`（工具與證據）。附加 `docs/handoff/bounty_blade.md` 一段。沒改 `packages/`、math-sdk、rig 資料夾、其他 app。沒 commit、沒 push、沒上傳、沒跑 ship.sh。

## 2026-11-15 round E — frontend-presentation（照 design/FRONTEND_BRIEF_1115E.md：側邊角色的逐格大反應）

**Did:** `winBig` 不再播 rig 的 `win_big`，改播 14 張手繪大反應（`static/assets/cast43/bigwin/`），畫在 rig 自己的翻轉容器裡（跟 rig 一樣翻、一樣淡入淡出、一樣被遮罩、直式一樣不畫），播完回到 rig idle t = 0（不混接）。程式效果：浪人刀光弧＋白閃，女忍者擲出苦無＋邊緣閃光，全部只在側邊帶內。

### 改了哪些檔
- `src/game/castBigTimeline.ts`（新）：每張停幾格（依圖集張數選表，浪人 `[10,4,8,3,4,2,2,2,22,3,8,4,6,4]` 1.37 s、女忍者 `[8,4,6,4,8,2,3,2,8,4,6,4,14,5]` 1.30 s；其他張數用每張 5 格的保底）、每圖集 px 的骨架單位（2.572／2.525）、對位修正 `CAST_BIG_FIT`、效果參數 `CAST_BIG_FX`（只在 14 張的圖集上用，張數不同就不畫效果）、`CAST_BIG_PLACE`（'clip'＝現在出貨的；'fit'＝把逐格範圍算進擺位）。
- `src/components/CastSpine.svelte`：大反應播放器與狀態機、刀光弧／白閃／苦無／閃光、擺位可選擇算入逐格範圍、dev 的 `__BB_CAST__.big()`／`bigAt(frame|null)`／`bigExtents()`／`fitBig(bool)`。
- `src/game/castSpine43.ts`：加 `setRigVisible()`（藏／顯 rig 自己的圖層）、`settledOn(name)`（軌道在該動作且沒有混接殘留）。
- `src/game/assetsBounty.ts`：註冊 `bbCastBigRonin`／`bbCastBigKunoichi`（type `spriteSheet`）。

### 行為（我自己決定的寫在這）
- `winBig` 來時：先讓 rig 落在 idle 開頭（看盤中就先 `watch_end`；其他狀態用 rig 預設 0.16 s 混接進 idle），落定後藏 rig、顯示第 0 張（＝rig 的休息圖）。所以第 0 張會晚 0.16–0.45 s 出現；換手那一下看不出跳動。
- 播放中：`watch` 等它播完才接（回到 idle t = 0 後立刻 watch→watch_loop）；`watchEnd` 取消排隊中的 watch；再一個 `winBig` 從頭重播；`winSmall` 丟掉（大反應優先）；`enter`／`idle` 直接中止它。
- rig 在播放期間藏著、從 idle t = 0 跑（不會眨眼，眨眼在 2.6 s，播放 ≤1.37 s）；結束時再 snap 到 idle t = 0 顯示。rig 沒有物理約束，所以 t = 0 的姿勢是確定的。
- 圖集載入失敗時退回 rig 自己的 `win_big`（原 round D 行為）。
- turbo 一樣速度，沒有東西等它。
- **刀光弧**：簡報寫「跟著刀從第 5 張到第 8 張」。刀尖在 5–8 張幾乎是水平往前伸（角度 5°–13°），沿刀尖路徑畫的月牙只是一面小旗子，看不出是一刀。改成「以握柄為心的扁橢圓（高寬比 0.3）」，弧頭永遠在當張的刀尖、弧尾隨張數往身前長（-10°→-50°→-80°→-100°），從第 8 張（停住）起 16 格淡出；刀尖座標是在圖集上量的（`tips`）。
- **白閃**：第 6 張開始 2 格，以刀身中段為心的白色放射漸層（不是整帶白框：側邊帶沒有框，硬邊白矩形會像破圖），半徑夾在帶內。
- **苦無**：第 6 張（手伸直張開）從手掌飛向盤面 9 格（0.15 s）、微降，在「帶的內緣」消失並閃一下；可飛距離不足苦無長 0.6 倍時只閃不飛。內緣用的是人物自己遮罩的那條線（盤框旁＝盤框墨線，盤框下方＝帶左緣），再留 4 px。苦無長 70 圖集 px（含環與紅布，和她手上畫的那把同大）。
- 效果都畫在 rig 的翻轉容器裡，所以跟人一起翻、一起淡、一起被遮罩。刀光弧不夾邊，超出部分由同一個遮罩和刀一起切掉。

### 對位（rig idle t = 0 vs 第 0 張；`qa/1115e/overlay/`）
- 方法：同一畫面三張（rig 凍結在 idle t = 0、第 0 張、人物不渲染的背景），用背景相減取人物，再分五段（帽／頭、胸／手、腰帶、腿、腳）在 ±6 px 內找讓兩張像素最吻合的位移。
- 浪人：不用修。1920×1080、1440×900 五段位移都 ≤1 px（帽頭 dy 1 px），輪廓 IoU 0.974／0.977。
- 女忍者：第一次量到頭頂高 3 px、全身偏外 1 px → `CAST_BIG_FIT.kunoichi = { dx: 2.3, dy: 0, scale: 0.995 }`（骨架單位，以腳為中心縮）。修後兩個尺寸五段都 ≤1 px。（輪廓 IoU 只有 0.91，是背景竹子在三張之間在動，像素對位才準。）
- 臉朝盤面：`head_*_rig_vs_big0_x3.png`（原尺寸放大 3 倍，盤面在左，兩人都朝左）。
- 回到 rig：`cmp_*_big13_vs_after.png`：最後一張（收刀／收手的中間格）→ rig idle t = 0，腳完全不動，上身是設計好的最後一步（和 Stone 看過的影片第 14→15 張一樣）。結束後軌道 = idle、t = 0。
- 附帶發現：逐格圖比 rig 的圖軟（rig 有清楚墨線）；女忍者在 1920 是 1 圖集 px ≈ 1.12 畫面 px（放大），浪人 ≈ 0.99。看得出換手時線條變軟，但不是位置跳。

### 範圍：**沒有縮小，用遮罩切（需要 Stone 決定）**
| | rig（現在） | 加上逐格 | 1920×1080／1440×900 要縮 |
|---|---|---|---|
| 浪人 toward／away／高（骨架單位） | 389／392／1400 | 682／545／1400 | **36.3 %** |
| 女忍者 | 356／324／1369 | 563／356／1369 | **26.0 %** |

兩個尺寸都是帶寬在限制，所以比例一樣，遠超過 8 %，照簡報不縮：`CAST_BIG_PLACE = 'clip'`。後果（截圖 `qa/1115e/decision/clip_vs_fit_{1920x1080,1440x900}.png`，上排＝出貨的、下排＝如果縮）：
- 浪人第 2–9、12 張刀與袖往盤面那側被盤框墨線切掉（最多 103 px@1920、72 px@1440，以圖框算）；**遠側袖子被畫面右緣切掉**最多 49 px@1920、34 px@1440（第 4–8 張）。簡報只講了內緣，右緣這個也要讓 Stone 知道。
- 刀光弧在 1920 只看得到身前那段，弧頭和刀尖一起被切；1440 更少。
- 女忍者第 6–8 張手臂伸到盤框墨線被切；**苦無沒有空間飛**（手掌已經在邊上，1920 時離墨線只剩幾 px）。程式規則：可飛距離不到苦無長度的 0.6 倍就不畫飛行（否則苦無會停在半空 9 格），只在邊緣閃一下。所以 1920 和 1440 出貨版都只有放手瞬間邊緣的閃光，看不到苦無飛。要看到簡報說的「飛向盤面」就得選 'fit'（`seq_*_fit/sheet_kunoichi_fx.png` 有飛行）。
- 'fit' 時（一行改 `CAST_BIG_PLACE = 'fit'`）：浪人平常就小 36 %、女忍者小 26 %（平常的 idle 也一樣小），但刀、弧、苦無都完整。
- 擺位不在播放時改：兩種模式都整局固定，不會在換手時跳。

### 驗證（證據全在 `new-games/bounty-blade/qa/1115e/`，工具 `tools/`）
- `overlay/`：上面的對位，兩人兩尺寸。
- `seq_1920x1080/`、`seq_1440x900/`：每一張凍結時間各截一張（`sheet_<who>_drawings.png`）、效果格（`sheet_ronin_fx.png`：白閃 2 格、弧第 7 張、第 8 張 +0/+6/+12/+16 格；`sheet_kunoichi_fx.png`：放手後 0–18 格）、回到 rig（`sheet_<who>_swap_back.png`）。`log.json` 每張都量重疊：**和盤面、盤框、下注列、計數牌、進度條、logo 都是 0 重疊**；只有 `pastBandEdge`（被遮罩切掉的部分，見上）和浪人的 `pastScreenRight`。`seq_*_fit/` 是 'fit' 的同一組（只供比較）。
- `cues/cues.json`：狀態機實測：單發 winBig（等 0.2 s → 14 張 1.35 s → idle t=0.02）、看盤中 winBig（watch_end → idle → 14 張）、播放中 watch＋winSmall（watch 等到結束才播、winSmall 被丟掉）、0.6 s 時再 winBig（從頭）。
- `books_1440x900/`：真 book 1440×900（`run.log`、`cast_shots.jsonl`、`report_*.json`，最後一版程式）：megaWin、bonus、bonusRetrigger:0、superSlash1:0 **全部跑完、WIN＝finalWin（15190／430／2270／8020）、0 console 錯誤、音效請求全 200/206**。大反應在 megaWin 的 setWin（浪人）、bonusRetrigger 與 superSlash1 的 FG setWin 與 freeSpinEnd（女忍者）實際播放，每次輪詢截到的那張都存成 `<book>_big_<who>_d<張>.png`；live 的張數與時間表一致（例：女忍者第 7 張在第 35 格出現）。**dev 的 `bonus` 這本總額只有 4.3×，沒有任何 ≥10× 的贏分，所以它不會播大反應**——這是加跑 bonusRetrigger:0、superSlash1:0 的原因。和盤面／盤框／下注列／計數牌／進度條／logo 0 重疊；`megaWin_0_big_ronin_d8.png` 放大看刀正好切在盤框墨線外。
- `absent/`：1280×960、1024×768、390×844 人物不畫、在那時發 winBig 也沒有任何可見的大反應物件，0 錯誤。
- `extents/measure_*.json`：上表的數字。
- 瀏覽器、dev server 都關掉後：`gates/svelte-check.txt` 0 錯誤 1 警告（原有）；`gates/build.txt` `pnpm run build` 全部 gate OK、建置成功（SSR 的 "AlphaFilter/Graphics never used" 提示 round D 就有）。

### 沒驗到的
- 沒有可見視窗、沒有實機，只有無頭 Chrome。turbo 沒跑（程式上 turbo 不影響它）。
- 1440×900 以外沒跑完整 book；FG 只用 FG 背景（SFG 的進度條位置沒有在大反應時截）。
- 我只看形狀與位置；順不順要 Stone 看。換手那一下的「線條變軟」是我目測。
- 沒有幫大反應加音效（簡報沒要求）。

**Next:** 協調者／Stone：選 'clip'（現狀）或 'fit'（`CAST_BIG_PLACE`），看 `decision/clip_vs_fit_*.png`。若要第三條路（例如只在大反應時讓人物往外挪、或改畫比較收的姿勢），是美術或版面的決定。asset-pipeline：逐格圖比 rig 軟，女忍者在 1920 被放大 1.12 倍；要更清楚可用較大 `--scale` 重出圖集（程式不用改，比例常數照新圖集改 `CAST_BIG_UNITS_PER_PX`）。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1115e/`（工具與證據）。附加 `docs/handoff/bounty_blade.md` 一段。沒改 `packages/`、math-sdk、`new-games/bounty-blade/art/`、其他 app。沒 commit、沒 push、沒上傳、沒跑 ship.sh。

## 2026-11-15 round E2 — frontend-presentation（協調者 E2：浪人重畫版大反應、拔刀一筆、女忍者維持）

**Did:** 浪人換成重畫的第二版（刀往上舉、沒有比休息姿勢寬），拔刀改成「一筆閃過」：新時間表、拔刀白閃、從刀鞘口往上到高舉刀尖的月牙弧、敬禮落定時刀尖閃星。舊的水平斬弧整個拿掉。女忍者照 Stone 的決定不動（'clip'、原尺寸、邊緣閃光不飛）；協調者改過的 0.75 圖集與數字沿用。

### 改了哪些檔
- `src/game/castBigTimeline.ts`：
  - `CAST_BIG_PLACE` 改成每人一個：`{ ronin: 'fit', kunoichi: 'clip' }`。浪人新圖不比休息姿勢寬，'fit' 不縮他（1920 仍是 0.285、1440 仍是 0.2647），只是讓高舉的刀算進高度限制。
  - 浪人時間表 `[10, 4, 12, 1, 1, 2, 3, 2, 24, 3, 8, 4, 6, 4]`（照協調者的表，沒改；逐格看過：第 2 張停 12 格蓄勢，第 3、4 張各 1 格藏在白閃下，第 5 張出光，第 6 張高舉，讀起來是一筆）。
  - 新效果型別 `CastBigDraw`（取代 `CastBigSlash`），數字在新圖集上量：刀鞘口 (37, 285)（第 2 張）、弧的控制點 (68, 360)、刀尖第 4 張 (57, 445)、第 5 張 (40, 559)、第 6 張 (3, 599)、第 8 張刀尖 (6, 586)（圖集 px，y 向上）。
- `src/components/CastSpine.svelte`：
  - `drawSlash` 換成 `drawDraw`：白閃＋拔刀弧＋刀尖閃星。
  - 擺位改成依角色讀 `CAST_BIG_PLACE`；dev 的 `fitBig(true|false|null)` 改成覆寫值。
  - 閃光橢圓只夾在帶本身的左緣（`bandEdgeX(y, true)`），不用遮罩那條線。

### 效果細節（我決定的）
- **拔刀白閃**：從第 3 張第一格起 3 格（第 3、4 張全亮，第 5 張第一格降到 0.6）。白色放射漸層橢圓，中心在刀鞘口與握柄之間 (28, 335)，半徑 135×190 圖集 px，內 45% 幾乎不透明，把第 3、4 張的刀整個蓋住。寬度夾在帶左緣與畫面右緣內（1920、1440 都 0 超出）。
- **拔刀弧**：一條平滑曲線，從刀鞘口往盤面那側鼓出、往上到第 6 張刀尖。
  - 第 3、4、5、6 張分別畫到 45%、50%、75%、100%。
  - 從第 7 張第一格起 14 格淡出（第 8 張敬禮前 12 格還看得到一點）。
  - 月牙的肚子放在路徑「外側」（遠離揮刀中心那側）：放內側會蓋住刀本身，第 6 張看不到刀身。
  - 刀尖路徑上有一條亮邊。
- **敬禮閃星**：第 8 張第一格起 10 格，四芒星加一個小斜十字，3 格長大、7 格縮小，微轉。

### 驗證（證據全在 `new-games/bounty-blade/qa/1115e2/`，工具 `tools/`）
- **對位**（`overlay/`），rig idle 0 對第 0 張，五段像素比對：
  - 浪人：1920 帽頭 dy 2 px，其餘四段 0 px；1440 帽頭 1 px，其餘 0 px。在 3 px 容許內，沒加修正常數。
  - 女忍者（0.75 圖集）：兩尺寸五段都 ≤1 px。
- **回到 rig**：結束後軌道＝idle、t = 0、大反應不在播。腳在 14 張之間左右邊界差 ≤2 圖集 px。最後一張到 rig 的上身差是設計好的最後一步。
- **每張凍結截圖**（`seq_1920x1080/`、`seq_1440x900/`）：`sheet_ronin_drawings.png`、`sheet_ronin_fx.png`（第 2 張最後一格、白閃 3 格、弧第 5、6 張、淡出第 7 張起 +0/+8/+14、閃星 +2/+5/+9/+10）、`sheet_*_swap_back.png`、女忍者同 round E。
- **浪人 0 px 被切**：1920、1440 每張（30 張）都沒有任何 `pastBandEdge`／`pastScreenRight`／重疊。人物外框 x 1619–1909（1920，帶左緣 1600）、1231–1432（1440，帶左緣 1217）。round E 的 103 px／49 px 都歸零。
- **高度**：高舉的刀最高點在畫面 y 430（1920，效果 423）與 y 399（1440，效果 394）。休息時帽頂分別是 492／442。主遊戲人物上方沒有任何東西（計數牌與進度條只在 FG），離畫面頂還有 400 px 左右，刀尖不會被切。'fit' 也把它算進 maxHeight，但高度限制不是瓶頸。
- **女忍者**：和盤面等 0 重疊；照 Stone 接受的方式，手臂與閃光在盤框墨線外被遮罩切。
- **真 book**（`books_1440x900/`）：megaWin 1440×900 跑完、WIN＝finalWin＝15190、0 console 錯誤、音效全 200。大反應在 setWin 播放，截到第 0、1、2、6、8、9、11、13 張，0 重疊。
- **給 Stone 的影片**：`ronin_big_1920.mp4`（144 格＝2.4 s）、`kunoichi_big_1920.mp4`（138 格＝2.3 s），520×700，60 fps，OpenCV avc1。
  - 做法：時間凍結，大反應時鐘每次走 1/60 s，每格擷取側邊帶。
  - 前面 0.5 s 是 rig idle 3.5–4.0 s（剛好接回 idle 0＝第 0 張），後面 0.5 s 是 idle 0–0.5 s。
  - 女忍者在 FG 背景。逐格 PNG 在 `video/frames_*`。
  - 注意：背景與盤面在擷取時是實際時間在動，不是同一個時鐘，所以背景的動態比例不準；人物與效果的時間是準的。
- 瀏覽器、dev server 都關掉後：`gates/svelte-check.txt` 0 錯誤 1 警告（原有）；`gates/build.txt` 全部 gate OK、建置成功。

### 沒驗到的
- 沒有可見視窗、沒有實機；turbo 沒跑。1440 以外沒跑 book；女忍者這輪沒跑 FG book（她的程式沒動，round E 已跑過）。
- 女忍者的閃光：1920 的新圖集下，手和盤框墨線之間有約 30 px 空隙，閃光出現在空中、離指尖一小段（影片第 64–66 格）。這是 Stone 接受的「邊緣閃光」，但他看影片時可能會注意到。
- 順不順要 Stone 看影片。

**Next:** Stone：看 `qa/1115e2/ronin_big_1920.mp4`、`kunoichi_big_1920.mp4`。若拔刀的白閃太大或太亮，可調 `CAST_BIG_FX.ronin.fx.flash`（rx／ry／frames）；弧的長短調 `grow`／`fadeFrames`。

### 改到 app 資料夾外的檔案
- 新增 `new-games/bounty-blade/qa/1115e2/`；附加 `docs/handoff/bounty_blade.md` 一段。沒改 `new-games/bounty-blade/art/`、`packages/`、math-sdk、其他 app。沒 commit、push、上傳、ship.sh。
