# 2026-12-29 全面優化第三輪｜草稿：未打包、未上傳

發行範圍：Only on Stake

平台現況：front v29／math v4。這一輪只動前端，數學不動；還沒 stage（角色動畫複查要重跑，API 金鑰 401）。這一輪也重畫了兩個角色的手臂關節、重拼 52 張手繪格（12-22 包裡手和前臂被挖壞）。內容與量測見 HANDOFF.md 第一節；打包後把這段改成實際檔數與閘門結果。

---

# 2026-12-22 角色手繪逐格（大獎歡呼、FG 觸發、升級）｜已打包、未上傳

發行範圍：Only on Stake

平台現況：**未上傳**；平台上仍是 front v29／math v4（2026-12-21）。這一包只動前端（數學沒動）。

起因：Stone 12-21「酸黃瓜繼續全面優化 不要有任何會被挑毛病的地方」，手繪逐格選「只重畫手和臉（推薦）」：身體、腳、圍裙就是骨架的像素，只換手和頭。
- 廚師：大獎歡呼、大獎慶祝、FG 觸發大笑（HA!）；辣椒：大獎歡呼、大獎慶祝、升級舉拳。日常反應（轉輪張望、小獎點頭／歡呼、收集、丟東西）照舊骨架。
- 骨架↔手繪一格換一格（拿掉溶接，不再兩副手臂疊在一起）。
- 廚師 FG 觸發：大笑拉長蓋滿鐘聲，取代原本的胸前連拍（每個仰頭格一個 HA!）；辣椒 FG 再觸發照舊胸前連拍。
- 直式：HA! 頭上放不下時放頭左邊（不撞標誌）；兩隻同一站位，手繪動作的最右墨線留在螢幕內（390×844 站位 296 → 267 px）。
- 驗證：下半身沸騰 A27 六段 0.0%；Claude 動畫複查 B18b（全動作實機錄影綁定這版程式）兩隻 0 缺陷；1440×900、1920×1080、1024×768、390×844、430×932、768×1024 實機慢錄看過交接、HA!、大獎、升級、加速觸發。

---

# 2026-12-21 參考相撲猴全面優化（12-09 大改出包）｜已發布 front v29／math v4

發行範圍：Only on Stake

平台現況：**front v29／math v4 已發布（2026-12-21 21:53 台北）**＝這一包；前一版 front v28／math v3（12-07）。數學上 3 張查表；前端上 6 檔（程式＋面板框）、刪 3 個舊程式檔，其餘 364 檔不變；上傳後重排 0／0。合規 76 PASS／0 FAIL、2★＋3★。審核單關閉、未送審（送審由 Stone 決定），商店縮圖與封面沿用現版。紀錄 design/ship_1221/upload_log.jsonl。

起因：Stone 12-09「參考相撲猴的優點全面優化」（qa-1209-sumo-ref/PLAN.md，四題全選推薦）與 12-21「繼續全面優化 不要有任何會被挑毛病的地方」。
- 數學照相撲猴 A 版：主遊戲標準差 13.01 → 15.61，事件頻率不變、只重配查表；RTP 96.02／96.04／96.06（qa-1209-sumo-ref/math_A.md，stakecli 2★＋3★ PASS）。
- 下注列照相撲猴重排（橫跨盤面下方，BALANCE／WIN／訊息／BET 各一格，買入改盤邊吊牌），用本款手繪零件。
- HTML 面板掛進本款手繪框、背後留暗掉的遊戲；背景退淡降飽和，角色更跳。
- 舊手機記憶體：圖片上傳 GPU 後釋放解碼暫存、貼圖解析度上限 2 倍（pixi-svelte setTextureMemory）。
- 12-20 只在原始碼的兩項一起帶上：lingui 訊息編譯（主控台警告歸零，A25）、續玩防呆（沒有事件編號的未完成局從第 0 個事件演，不直接結算）。
- 12-21 打包版截圖找到兩個毛病，修好再出包：
  - 賠率表特殊圖騰（COOK／PICKLE JAR／ORDER BELL）和大圖騰卡的名稱原本是米色字壓在米色紙上、看不見（12-09 面板改紙面後，舊的深色面板標題色規則還在蓋）；改成墨色，三個尺寸截圖都看得到。
  - 手機直式設定頁的開關鈕只分到 15% 寬（27 px），「ON」頂到兩邊、「OFF」（30 px）放不下；鈕最小 3.4 rem，OFF 在 390×844 和 360 高小視窗都離邊 7–9 px（Tunnel Teller 12-06 同一修法）。
- 驗證（verify_package.py）：手機記憶體 B16、下注列字級 B17、打包版截圖 30 張都 PASS，頁面錯誤 0；preflight 0 FAIL／6 WARN——蒸氣第一／最後一格平塗（小到只剩一團，和其他格同一套墨線，v28 起就有）、X 宣傳包未做（送審那包定了才做）、商店圖亮度接近門檻（v28 起就有）三項同 v28；程式畫的 UI（A21／B18，Stone 12-11 這款先只提醒）、src 內部識別字有來源遊戲名（A9，上傳包裡沒有）、直式轉鈕層級（沒設 portraitMenuScale，相撲猴同樣沒設；390×844 截圖看過：轉鈕最大，±、自動、加速同一級）是 v28 之後新加的閘門。
- 角色手繪逐格（大獎歡呼、FG 觸發、升級）下一包上。

---

# 2026-12-07 晚 Starboard 自查四項移植｜已發布 front v28／math v3

發行範圍：Only on Stake

平台現況：**front v28／math v3 已發布（2026-12-07 18:19 台北）**＝這一包（自查四項修正，數學沒動）；發布後重排 0 項。審核單關閉、未送審，商店圖沿用現版。前一版 front v27。

起因：Starboard Sweetheart 12-07 跑官方 self-check 找到下注列四個問題，Tunnel Teller v18 先修，這款照搬（new-games/tunnel-teller/review-1207/peer/port_bar.py）。
- 重播時下注列顯示重播卡的六項（模式／基本注／成本倍數／總成本／派彩倍數／總贏分；self-check [174]，Deadwood 10-04 退件同一條）：三欄兩行，標籤與數字同一行；1000×452 標籤 6.5 px、數字 7.5 px，390×844 5.6／6.5 px，德文直式最小 4.0 px。
- 自動轉與加速兩顆鈕的觸控圈不再重疊（[193–195]）：兩圈會碰到時各自切平在中線；1000×452、1440×900、390×844 中線兩側點下去都按到對的那顆。
- 選單開著時按空白鍵不再開轉；管轄區關掉空白鍵時也停用。
- 規則頁原本就有 BET 那一條（[235] 不用補）。
- 量測：`design/qa/bar-checks.json`（new-games/tunnel-teller/review-1207/tools/bar_checks.mjs，en／de／ru）PASS、`bar-audit.json` PASS、`phone-memory.json`（鎖屏版探針）PASS、打包版介面 28 張 0 錯誤；preflight 0 FAIL、3 WARN 同 v27（蒸氣圖平塗、X 宣傳包未做、商店圖亮度接近門檻）。紀錄 new-games/tunnel-teller/review-1207/peer/PicklePanic/。

---

# 2026-12-07 下注列放大字＋WIN 常駐＋買入鈕寫字（Tunnel Teller 退件移植）｜已發布 front v27／math v3

發行範圍：Only on Stake

平台現況（當時）：front v27／math v3 已發布（2026-12-07 15:40 台北），只改下注列；發布後重排 0 項。審核單關閉、未送審，商店圖沿用現版。前一版 front v26。

起因：Tunnel Teller 12-07 退件「Poor bet UI bar」（Hairpin 12-03、12-06 同一個標籤）；Stone 選「版型不動，只放大字＋加 WIN」「全部改，preflight 擋」（house-rules D10、preflight B17）。
- BALANCE／WIN／BET 標籤 1000×452 從 6.2 px 到 8.8 px、1920×1080 從 14.7 到 21；WIN 平常也顯示（$0.00），中獎時轉紅；BET 框加寬、標籤與金額照框寬縮放（德文 EINSATZ、MX$ 不碰框）；BALANCE 與 WIN 之間一條細分隔線。
- 買入鈕：酸黃瓜罐縮小上移，墨色標籤改兩行「BUY／BONUS」（玩家語言），字 5.6 px → 9.1 px。
- 量測 `design/qa/bar-audit.json`（scripts/bar_audit.mjs）；紀錄 new-games/tunnel-teller/review-1207/port/PicklePanic/。

---

# 2026-12-06 擷取已上線款優點大改｜已發布 front v26／math v3

發行範圍：Only on Stake

台北時間 05:24 上傳並發布（math v3 05:24:34、front v26 05:24:50），發布後重排兩邊都是 0 項。審核單關閉、未重送審，商店縮圖與封面沿用現版。差距量測（對 Sumo v50）與逐項處理見 `/Users/stone/stake-engine/qa-1206-optimize/diag/REPORT.md`。

- **數學（Stone 選「每 120 手」）**：免費遊戲每 249 手 → 每 120 手。只重配 base 查表，book 與兩個購買表不動。RTP 96.02% 不變；主遊戲 SD 13.13 → 13.01；FG 平均 92.6× → 54.0×；100× 以上的大場面仍是每 896 手一次。合規 pass（0 失敗、0 警告）。報告 `math-sdk/games/PicklePanic/library/fg_cycle_applied.json`。
  - 代價：每場 FG 變平淡。零派彩的 FG 8.1% → 9.7%，不到 10× 的 10% → 23%，100× 以上的比例 27.8% → 13.4%（但以每手算的 100× 頻率不變），最高層級 4.5% → 2.2%。
- **小圖中獎**：L1–L5 各一套手繪逐格，只在中獎時演。
- **中獎框**：程式畫的圓和三角換成遊戲自己的手繪星（兩顆沿框跑、四顆在角上輪流亮）。
- **下注列**：底條、下注框、P 與 MENU 彈窗改用手繪九宮格（`assets/pickle/ui1206/`），版型不變。
- **FG 觸發**：按下到開場卡 13.9 s → 約 8.5 s（Sumo 8.8 s）。Scatter 一次彈起、盤框受擊，不再空等 3 s 和重播三次。
- **FG 開場卡與結算卡**：卡片落定後持續有背光光條呼吸旋轉、四角星輪流亮。
- **角色**：每手開轉都會環顧；待機穿插較大的環顧和點頭；1 倍起就歡呼（原 2 倍），FG 最多每 3.5 秒一次。
- **音效**：71 個檔換成錄音版（rec-1206）。12 個人聲保留原本的 CC0 真人錄音。舊檔備份在 `qa-1206-optimize/audio_backup_before_rec1206/pickle/`。

**Claude 複查（B18b）沒跑**：`after-render pickle-panic` 不能執行，因為遊戲不在 `qc-hub/games.json`。這輪角色只改觸發（沿用原有動作片段，骨架與算圖都沒動）。

**驗證**：桌機 1440 與直式畫面已看；手機記憶體 B16 PASS（`design/qa/phone-memory.json`，截圖沒有空白或缺圖）。打包後 preflight 0 FAIL／3 WARN／2 INFO：A5（蒸氣平塗、直式轉鈕列，都是既有的）、B6（封面亮度，既有）、B13（X 宣傳包，核准前才要）。

**沒驗**：FS 結算卡實際畫面（與開場卡同一份程式）、官方 self-check、social_text_audit、ui_center_audit、真手機、錄音沒人用耳朵聽過。

---

# 2026-12-03 角色動態優化｜已發布 front v24／math v2

台北時間 00:42:11 由 Stake Studio 回讀確認。兩位角色在開轉時各自留意盤面，收罐前做準備，最後一罐落下才按價值做反應。大笑留給進免費遊戲。兩位沿用原有骨架及圖層，重新安排動作的觸發與節奏。

桌機正常速度及 Turbo、直式 250× 收罐和加轉已用正式牌局驗證。兩位各 13 段、307 格檢視與全身輪廓比對通過，Claude 複查 0 項待處理。打包後預檢 0 FAIL／2 WARN，詳 `design/qa/motion-1202/REPORT.md`。

正式包在 `/Users/stone/stake-engine/upload/PicklePanic/`。前端 337 檔與 build 逐檔相符，上傳 3 檔、移除 1 個舊 bundle，重排 0 項。商店縮圖與封面沿用現版，審核單保持關閉。平台收據在 `design/qa/motion-1202/PLATFORM_RELEASE.json`。

---

# 2026-12-02 相撲猴參考改版｜已發布 front v23／math v2

台北時間 18:52:58 已由 Stake Studio 回讀確認前端 v23。改版涵蓋太空餐廳背景與盤面層次、三檔收罐撞擊、每位廚師的收據、封頂收罐總額，以及免費遊戲 4／8／12 計數與砸牌後同步加轉。

桌機與直式觸控模擬用正式數學牌局驗過單／雙廚師、高額罐、三次升階、10,000× 封頂及最後一手續局。八尺寸切換、社交小視窗、重播與購買確認通過。打包後預檢 0 FAIL／2 WARN，逐項處置與畫面見 `design/qa/sumo-reference-1202/REPORT.md`。型別檢查保留 14 項既有基線診斷。

打包在 `/Users/stone/stake-engine/upload/PicklePanic/`。正式前端 337 檔，逐檔核對 SHA-256，保留縮圖三層與封面兩層。Stake Studio 上傳 3 檔、回收 1 個舊 bundle，上傳後計畫 0 項。math v2、商店縮圖與封面沿用現版，審核單保持關閉。當輪收據在 `design/qa/sumo-reference-1202/PLATFORM_RELEASE.json`。

---

# 2026-11-27 已發布 front v22／math v2（本輪紀錄）

本輪授權：直接優化、生圖、上傳與 publish；沒有待 Stone 確認的動作。最後版本與收據見 `design/qa/review_1126/REPORT.md` 與 `PLATFORM_RELEASE.json`。本輪已於 2026-11-27 09:01:24（台北）上傳並publish，get_game確認front v22／math v2。平台尚未核准；下方為歷史紀錄。

- 五套 Codex 遊戲 skills 已同步 Claude 正本。35 張無損 WebP、56 個 AAC，前端76,020,815→48,786,471 bytes（減少35.8%），原件保留。
- 新墨線中獎框／預中／滿級票與黃色啟用鈕；五種低分配件動作與12符號待機覆蓋；WAYS紙票、單數WAY、Spin按每幀時間旋轉。
- 修 portrait→landscape mask殘留當機、canvas4px基線、HTML標題與規則feature menu用字；退役6素材，完整rsync staging。
- 角色13 clips×307格×2角、亮暗底、與v21剪影差異已檢視；無角色來源／rig／motion修改。八尺寸同頁切換、桌機完整FG330.4×與最高10000×、手機完整FG330.4×、實際聲音／靜音與AAC解碼通過。
- 0FAIL preflight；2WARN（煙霧端點／直式比例、封面刻意黑墨）逐項解釋見REPORT，31項packages差異INFO已檢查，沒有整包覆蓋。
- math v2不變，平台縮圖／封面沿用現行圖，本地stage包含完整圖層。未產ZIP、未commit／push、不變更Engine approval；Studio publish不代表平台核准或賭場上線。

HardTime後續：已排定2026-11-27 10:02（台北）在本對話開始，使用者已授權直接優化、必要生圖、上傳及publish。

---

# Pickle Panic — PUBLISHED 2026-11-20 00:36: front v21 (math v2 unchanged)

Hand-drawn frame acts (house rule C1b) for the seven premium / feature symbols: H1 burger pops apart, H2 hot dog squeezes, H3 rings tossed, H4 spears fan, W chomps, S bell dings, P lid flips. 8 drawings each (1 and 8 = the resting art), 42 files in frontend/assets/pickle/frames/ (4.4 MB; H2 H3 H4 W lossless, H1 S P q92). Played on a settled board (one cell at a time), at the start of a win, and as S / W / P land (P not in the free game: the collection is the beat there). Spec src/game/symbolFrameAct.ts, gate design/check_symbol_frames.mjs (in the build chain).

Pacing changes that come with it (all bounded by one act, about 0.5 s): the next free spin, the next autoplay / Space-hold round and the base-game collection wait until running landing / win acts have shown their last drawing. A round started by a press is never held back.

Verified on this staged build (isolated headless Chrome, design/qa/1119-symbol-frames/out/*_final, *_built3, *_passive3; scripts film.mjs + analyze.py): 390x844 whole bonus 34/34 acts 2..7; 1920x1080 whole bonus 34/34, win 13/13 (passive log), idle 25/25, Space-hold 20/20 over 4 rounds (turbo holds 0.7x); 0 ghost frames, every round reached end-round, no console errors. ship.sh all clean; preflight 1 FAIL (A3, the documented false positive on the sound-on icon) / 4 WARN (A1 no check_symbol_idle in the build chain; A5 steam and button art read as flat fill, by design; A9 internal identifiers named after the source game, none in the bundle; B6 cover background p10 = 23). Upload 45 files / 7.6 MB + 1 old bundle deleted, re-plan 0; math plan 7 unchanged.

Not verified: autoplay itself (the same code path as Space-hold, which was filmed), a real phone (GPU memory +36 MB of textures), turbo outside the Space-hold run. Open for Stone: acts from a top-row cell rise over the board frame (in portrait the rings reach the Cook's apron); in a win the rings cross the winning card above. Not submitted for review; Studio store art untouched. Backup of v20: _upload_backups/PicklePanic-frontend-v20-20261119. PLATFORM_RELEASE.json is the 11-02 record and was not regenerated.

---

# Pickle Panic — ankle correction candidate

The v13 ankle acceptance below is withdrawn. Current correction uses newly painted continuous thigh-to-shoe source and one weighted mesh per leg, on both characters. Bones, animation curves, physics and motion amplitude are unchanged; leg weights were rebuilt. Current evidence: design/qa/review_1101_ankles/. Platform store art updated: tile106674 / cover106675. Frontend correction published as v14 on 2026-11-02; math remains v2. Desktop1280×720 and portrait425×812 completed book74, payout330.4 and balance1329.4, no pageerrors. Source/build/stage hashes match; scratch replan0.

---

# Historical v13 release (character acceptance withdrawn)

Current release candidate: final cast source/atlas repairs, complete prize-jar rules and centred amount example. Original bones, animation curves and amplitude retained. MG torso/hand/scarf fragments, FG shoulder caps, both characters’ leg silhouettes and raised flex arms repaired. Buy cards, thumbnail FG and cover FG rebuilt from current source. Built-in imagegen source/provenance: design/source/review_1101/PROMPTS.md. Prior revisions are preserved as history below and are not current acceptance evidence.

Validation: production build + configured guards PASS (15 existing type diagnostics, no new errors); all 200000 books/LUT payout matches, RTP96.02/96.04/96.06%, max10000x; official self-check39 PASS /1 NEEDS A HUMAN /1 N/A. Thirteen motions per role,190 actual Pixi renders per role including joint extrema, source light/dark and alpha diffs reviewed. Desktop1280×720 and portrait425×812 complete natural feature book74 with330.4 payout and no pageerrors. Seven currencies, dynamic ladder, resume, low balance/Space hold, replay, social screens, invalid RGS and subcent .001 verified. Mute has positive audio sample then zero output. Evidence: design/qa/review_1101/SELF_CHECK.md and ACCEPTANCE.json.

Stage: /Users/stone/stake-engine/upload/PicklePanic/ (frontend, unchanged math, thumbnail BG/FG/provider logo, cover BG/FG). No offline stub. No ZIP. Studio publication completed: front v13 / unchanged math v2. Upload16 actions/5,691,823bytes, replan0 actions. Final result: PLATFORM_RELEASE.json. Platform thumbnail105451 and cover105453 were also updated through the Studio Media Editor using final staged foregrounds and verified as selected. The square/local layer package and platform 3:4/16:9 compositions share the same final source revision; platform title/placement are editor compositions, not byte-identical PNG exports. Closed approval is not reopened or changed. Studio publishing does not mean Engine certification or casino release.

Remaining manual scope: Engine originality/rating, real RGS session, physical older Android/iOS and audible headset checks. None is represented by an offline mock test.

---

2026-10-18 latest repair: F–H implemented and verified (quiet tile, 894x200 phone tickets, narrow bottom-anchored rays). Print theme now maps base_ticker to the actual ticket sprite. H4 middle spear rotates independently +/-0.22 rad. Steam 1/5/6 soft: 20.7/20.8/29.9%; FG wall peak local contrast: 5.31%; tile inner luminance range: 5.04%. Nine UI/steam style gates pass. Production build passes with 15 existing type diagnostics, no new errors; review tags: 0 FAIL / 8 WARN (7 retired assets and existing portrait sizing reminder). Alpha/atlas audits pass. Local MG/FG, 375x812 tickets, EPIC/MAX and H4 book preview inspected with no observed console errors. Evidence: design/qa/review_1018/. Originals and exact prompts: design/source/review_1018/prompts_full.json. Package: /Users/stone/stake-engine/upload/PicklePanic/, including current 10/17 cover and thumbnail. Math unchanged. Platform NOT updated. Three-unfamiliar-human H4 recognition and real platform/touch-device checks remain outstanding.

Earlier audit/history below is superseded by the repair results above.

Latest local package: 2026-10-17 A–E art revision. H4 now has three independently animated parallel blunt-cut spears in a paper boat; female chef wears a tomato-red high-neck sleeveless chef vest in every runtime illustration and the cover; door panels/hardware/steam are re-inked with a large cast-iron badge; the board uses an olive/plum enamel casing with the original transparent opening; both backgrounds have faint wall details, with background-motion masks regenerated against the final plates. Thumbnail remains the existing single male boss, so it needs no clothing change; the staged cover foreground is updated. All selected imagegen originals, condensed prompts and before-images are retained under design/source/review_1017_ae/. This A–E revision has NOT been uploaded, published or submitted on the platform. Math unchanged.

Validation: production build and asset/audio/reference/social/type-baseline/mesh guards pass (15 existing type diagnostics, no new errors); H4 colors95 74, soft 37.1%, palette fit 61.9%; original frame alpha preserved pixel-for-pixel; cast underlay L/R 0%; desktop and 390×844 / 320×568 local book preview inspected with no browser errors. The three-new-viewer H4 recognition survey and real platform/touch-device verification remain human checks. Evidence: design/qa/review_1017_ae/.

Release staging: /Users/stone/stake-engine/upload/PicklePanic/ (2026-10-13).

- frontend/: static game, original pickle assets and licensed fonts. No offline server stub.
- math/: 100,000 base, 50,000 bonus and 50,000 superbonus books, matching LUTs and index.json.
- thumbnail/: 1024×1024 BG, transparent single pickle boss FG, separate Silverstars provider logo.
- cover/: 1920×1080 BG and transparent cast FG. Separate overlay-safe layers.

5×4, 1,024 ways. Every Cook collects all Pickle Jars at ×1. In Free Spins, meter 4/8/12 adds 10 spins per newly reached stage and replaces all 10/J/Q symbols respectively on later spins. Three/four/five Scatters award 10/12/15 spins. No free-spin Scatter retrigger. Diner Service costs 100× and opens at meter 0; Extra Dill costs 150× and opens at meter 4 with 10 already replaced, without extra opening spins. Both buys start with 10 spins. RTP: base 96.02%, Diner Service 96.04%, Extra Dill 96.06%; max win 10,000× BASE bet.

User-approved rugged underground American sci-fi comic. Two different original pickle characters, own #7 cast rigs, new food and jar symbols, cool fermentation-station backgrounds, new transitions, UI and original synthesized sound (v2, 2026-10-14). Original raster sources, prompts, measured cuts and export scripts remain in the app design directory.

All 200,000 published books match their LUT payouts. Existing 15 type-check baseline issues remain; the build introduces no new errors. Local preview checks and remaining integration limitations are documented in /Users/stone/stake-engine/docs/handoff/PicklePanic.md.

Store BG luminance: thumbnail mean 155.7, cover mean 145.0; dark fractions 12.5% / 12.3%. Low p10 is deliberate solid comic ink, visually checked with both composites.

2026-10-13 21:4x review pass (code only, no math, no new thumbnail/cover requested): larger symbol plates and food, jar value fitted to the label, duplicate top-right title removed, FS counter clear of the title, Scatter on the intro card, cast + jars on the buy cards, ringing bells on the FS intro, portrait cast waist-up behind the housing, cast steps back for throw/cheer so no motion touches the board, mipmapped cast atlases, portrait FS label no longer over Balance. New art/audio is requested in design/ART_REQUEST_2026-10-13.md (not yet delivered).

2026-10-14 sound v2 (design/generate_pickle_audio_v2.py + generate_pickle_music.py, brief design/ART_REQUEST_2026-10-13.md §S): every cue rebuilt from physical models (service bells, glass jars, steel trays, blast door, steam), 48 kHz stereo, BS.1770 loudness-matched, no two files identical (design/audio_v2_report.json). Main score 61 s in 2 stems, free-spin score 64 s in 3 stems layered by the Cook meter (AAC, seamless Web Audio loops); five big-win fanfares cut to their presentation lengths with music ducking; separate voices for both characters. Template sounds.wav reduced to 0.1 s of silence.

2026-10-14 production v2 (design/ART_REQUEST_2026-10-13.md A–I, sources and prompts in design/source/production_v2/): drawn royals; five distinct big-win objects with animated debris; hand-drawn UI set (Spin 4 states, buttons, Buy Bonus, 13 icons); blast-door transition with wheels, latch, steam; layered symbols with land/win performances; new free-spin background; drawn logo; four new motions per character (reach-clamped off the board); ink/paper/brine FX. Sound reworked again: main score 3 stems, character voices from CC0 human recordings (provenance in design/source/production_v2/voice_sources/LICENSES.md). 46 unreferenced intermediate images moved to design/_runtime_unused_20261014 so they do not ship.

2026-10-15 background motion (src/components/BackgroundFx.svelte, cut-outs from design/build_bg_fx.py; nothing newly painted): free spins — the brine gush flows (displacement over its own cut-out), drops swell, fall, splash and ripple the puddle; base game — bubbles rise inside the two fermentation tanks, sky stars glint. Flat inks, hard edges, no glow.

2026-10-15 UI: Buy Bonus label centred on the hanging sign's paper (offset + size 0.44); bet bar end-cap rivets painted out (original kept as design/source/production_v2/ui_bar_v2_with_rivets_backup.png) and the menu/turbo buttons enlarged 1.4x in landscape so they sit on the caps.

Platform: math v1 + front v1 published 2026-10-15 00:35 via stakecli; this UI update is published as the next front version. No ZIP files were requested or produced.


2026-10-21 chef revision: fuller red-vest FG chef, waist indentation removed; synchronized rig/atlas, buy card, animated cut-in, MAX plaque layers and cover foreground. Existing single-boss thumbnail included. See design/ART_REQUEST_2026-10-21.md and design/qa/review_1021/. Local staged package only; platform NOT updated.


2026-11-02 Neon spin update: published frontend v15, math v2 retained. See RELEASE-RECEIPT-20261102-neon.json.

2026-11-07 UI update: bar cap rule removed (black line), cap ghost discs cleaned, all bar icons re-inked in the relish/ink style. Frontend only; math v2 retained.

2026-11-10 Bet bar v3: the connected console (jar buy tile, menu, BALANCE/WIN, BET box, steppers, Spin, Auto Spin over Turbo) in the game's print dress; board and cast re-placed for the room it leaves on every screen; rules page controls guide rewritten for it. Frontend only; math v2 retained.

2026-11-18 review fixes (rejected 4.3/9: low quality assets, poor animations, bad sound design): winning symbols pop out on their whole paper card with running beads and ink shards, small-win amounts on the painted order ticket instead of over the art; the cook cheers on wins of 2x and up (also in free spins) and keeps celebrating, fully lit, through a big win; big-win plaques sway, bob and catch a light sweep; intro and free-spin cards keep moving while they wait; loading scrim covers every aspect. Backgrounds: drawn hanging lamps, kitchen clock with ticking hands, a flying saucer through the space windows, wall fan, drawn steam and slime-drip loops, and new 9:16 portrait plates for both scenes. Reel start: no more empty cells (symbols half inside the window were culled). Game Info redesigned (feature cards, symbols on their paper cards, large pay figures, illustrated rules). Sound rebuilt (v3, design/generate_pickle_audio_v3.py + generate_pickle_music_v3.py): one key family across scores and cues, a win ladder that climbs without clipping, audible reel-stop pitch steps, medium wins now voiced, all one-shots on Web Audio (mute works on iOS). Frontend only; math v2 retained.

Platform 2026-11-19: front v19 published (math v2 unchanged; v18 superseded the same night); approval closed, not resubmitted.

2026-11-19 self-check fixes (official self-check 38 PASS / 0 FAIL, design/ENGINE_SELF_CHECK_20261119.md): pressing Spin while the last win is replaying no longer drags the lit Wild down and out under the board frame; settings, insufficient-balance notice, autoplay notice and error card now wear the game's paper ticket (cream stock, ink edge, red knobs) instead of the platform's grey panel; pop-out S (400×225) bet list keeps DONE in view with four amounts a row, the buy confirmation puts cost and CONFIRM side by side at the foot; landscape phones (≤440 px tall) see the whole BUY button. Frontend only; math v2 retained.

Platform 2026-11-19: front v20 published (5 up / 3 del, re-plan 0; math re-plan 0 = v2 unchanged); approval closed, not resubmitted.
