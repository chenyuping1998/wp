# 2026-12-28 免費遊戲後畫面停住：修好，**front v39 已上傳並發布／math v4，未送審** → `upload/HardTime/README.md` 最上面一則

- 改到的檔：`src/components/SceneLife.svelte`（assetKey、mode 改用 `$derived` 取出）、`wp/packages/pixi-svelte`（`bindGroupGuard`，src＋dist）、`design/cast_v7/tools/verify_stubs.py`（替身資料夾補完整，B22 才不會停在選囚犯畫面）。都沒提交 git。
- 量法：`wp/.claude/skills/game-reskin/scripts/freeze_probe.mjs`（house-rules A39）。結果 `new-games/lake-thing/qa/freeze-1228/HardTime-v38.json`、`HardTime-v39.json`。
- 還沒做：官方自查重跑（上次是 v35）、X 宣傳包（B13）、Studio 的標題／封面／Media／送審描述（Stone 手動換）、B23 兩條 WARN（等 Stone 決定）。

# 2026-12-25（22:50） front v38 進過免費遊戲後畫面會停住（最長 13.3 秒）— **v39 已修（12-28）** → `/Users/stone/stake-engine/docs/rap-sheet-release-1224/render-freeze-v38/README.md`

- 錄效果影片時發現，兩次錄影位置相同；v35 同一段沒有。最可能是 v37 的 `SceneLife.svelte:150` 銷毀光照圖的來源（推論，還沒用修正版驗）。
- 效果影片：`docs/rap-sheet-release-1224/RapSheet_實機效果-v38.mp4`（另有 `-手機版`，內容相同、27 MB；149 秒、有聲、發布版前端＋真牌局；凍住的地方剪掉了）。不是 X 宣傳包，B13 還是缺。

# 2026-12-25（晚） 老大彈菸頭的舉手、收手補順，**front v38 已上傳並發布／math v4，未送審**（Stone：「補」）→ `upload/HardTime/README.md` 最上面一則、`design/cast_v7/拆層紀錄.md`「第十四輪」

- 改到的檔：`design/cast_v6/{flick.py,mend_fold.py（新）}`、`design/cast_v6/{src,out}/prisoner/`、`static/assets/castLayers/v6/prisoner/`（多 `flick_under.png`）、`src/components/CastFigureV6.svelte`（`LAYERS.prisoner`）、`src/game/assets.ts`。改之前的檔在 `/Users/stone/stake-engine/docs/rap-sheet-release-1224/before-v38/`。原始碼仍沒提交。
- 重建老大：`assemble.py prisoner` →（毛巾原圖有換才跑 `mend_fold.py`）→ `flick.py` → `finalize.mjs --install`。最後一步會自動送動畫複查，第一次一定失敗（舊錄影作廢）：重錄 `design/qa/cast_evidence_1217/make_evidence.py prisoner`，四位重綁，再跑 `pipeline.py after-render hard-time`。
- 加圖層要三處一起改：骨架、`CastFigureV6` 的 `LAYERS`、`assets.ts`；少一處遊戲裡那一層不會出現。
- 前後對照影片 `docs/rap-sheet-release-1224/老大收手_前後對照-v38.mp4`。下面 v37 那則寫的「老大收手那兩格換圖還在」已解掉。
- 還沒做：X 宣傳包（B13）；Studio 的標題、封面、Media、送審描述要 Stone 手動換。

# 2026-12-25 慢網路缺圖＋背景會動，**front v37 已上傳並發布／math v4，未送審**（Stone：「修好發佈」）→ `upload/HardTime/README.md` 最上面一則

- 改到的檔：`game/inmatePick.svelte.ts`（開場要等的圖 `openingPiece`、拿著不放的 `heldPictures`、選了才抓的 `fetchInmate`＋進度 `stateSheet`）、`components/ui/InmatePick.svelte`（START 等人到齊）、`components/ui/IntroFeatures.svelte`（等載完、20 秒沒動靜跳訊息）、`game/i18nText.ts`（`loadProgress` 16 語言）、`routes/+layout.svelte`、`components/SceneLife.svelte`（整支重寫）、`design/motion_boxes.json`（新）。改之前的檔在 `/Users/stone/stake-engine/docs/rap-sheet-release-1224/before-v36/`。原始碼仍沒提交。
- `heldPictures` 一定要有元件去讀（InmatePick 開場跑一圈），不然打包工具會整段刪掉，圖又會被丟掉。
- `SceneLife` 的光照圖用小畫布（`CanvasSource`）；`BufferImageSource` 在這個 Pixi 版本什麼都沒畫，畫面只會整片變亮。直式要另外看：燈的位置照畫面算，斷電的光束在直式比較寬、比較斜。
- 沒碰 `CastFigureV6`、`castSheet`（碰了動畫複查 A16 會失效）。老大收手那兩格換圖還在（B22 WARN）。
- 直式的背景圖本來就是整張壓窄（1920×1080 直接塞滿直式畫面），這次沒動；要改得重選裁切位置。
- 還沒做：X 宣傳包（B13）；Studio 的標題、封面、Media、送審描述要 Stone 手動換。

# 2026-12-24 官方自查做完，**front v35 已上傳並發布（18:29）／math v4，未送審** → `/Users/stone/stake-engine/docs/rap-sheet-release-1224/selfcheck-v34/REPORT.md`

- 官方清單 41 項：v34 有 3 項 FAIL（[77] 地區設定的社交模式沒換用字、[235] 規則頁缺換囚犯按鈕、[274] 登入失敗時錯誤訊息被開場卡和選囚犯畫面蓋住），v35 修好並重測，現在 0 FAIL；[213] [217] [253] 要人看。
- 同一包：自動轉面板開著按空白鍵只關面板；選囚犯時快捷鍵不作用；選囚犯卡片的標籤固定一行（德、俄文在 400×225 會掉出框）；Scatter 文字改「主要在第 3–5 輪」；購買選單買不起的一律深灰。
- 改到的檔：`game/uiTheme.ts`、`rulesCommon.ts`、`rulesText.ts`、`components/Game.svelte`、`components/ui/{IntroFeatures,InmatePick,ModalGameRules,ModalBuyBonus,MummyBar,HardTimeUI}.svelte`、`routes/+layout.svelte`、共用 `components-ui-html/ModalError.svelte`（只多一段，印得出錯誤名稱）。改之前的檔在 `docs/rap-sheet-release-1224/before-v35/`。原始碼仍沒提交。
- 實機測試可重跑：`docs/rap-sheet-release-1224/selfcheck-v34/runtime/`（`make_plan.py` → `run_all.sh`；做過的頁會跳過，要重跑先把 `out/` 改名）。
- 還沒做：X 宣傳包（B13）；平台版沒開過；Studio 的標題、封面、Media、送審描述要 Stone 手動換。

# 2026-12-24 **RAP SHEET 已上傳並發布 front v34／math v4，未送審**（Stone：「上傳發佈」）→ `upload/HardTime/README.md` 最上面一則、`/Users/stone/stake-engine/docs/rap-sheet-release-1224/`

- 平台現況＝`upload/HardTime`：選角三位、連線出手、六個模式的數學、改名、下一則的共用修正（長按空白鍵）全部帶上。上傳後比對 0 差異，數學先發布、前端後發布。下面各則寫的「平台仍是 v31」「沒打包」都是當時的狀態。原始碼仍沒提交。
- **要 Stone 在 Studio 手動做**：遊戲標題改 Rap Sheet、換封面（`upload/HardTime/cover/`）、其他人物圖放 Media（`upload/HardTime/media/asset/characters/`）、送審描述換成 `SUBMISSION_TEXT.md`。縮圖不用換。送審由 Stone 決定。
- v32（13:51）→ v33（14:16，只有前端）：發布後補掃社交模式才看到開場卡社交版還是「1× to 100×」（應為 250×）、規則頁 `inmatesRule` 用了禁用字 cost；都改了。多一支建置檢查 `design/check_social_numbers.mjs`；整包社交掃描 `docs/rap-sheet-release-1224/social_scan.py`（45 個畫面 0 個；沒開地區社交）。**以後社交掃描要在上傳前跑。**
- 檢查：preflight 0 FAIL／8 WARN（逐條說明在 README）；手機記憶體 PASS，但這次是螢幕鎖著量的；打包版桌機、直式各走一次（選角 → 三位各一手 → 技師進免費遊戲 → 回來）0 錯誤，圖 `design/cast_v7/qa_game/v32打包版_*.jpg`。
- preflight B4 改過：同價（最低價）的主遊戲可以同一個 RTP（這款三位都是 96.05%，SPEC 選角 #13），購買仍要高過每一位、越貴越高；其他 24 個包新舊判定相同。
- 上傳清單有 153 個檔不是異常：平台會清掉放久的上傳暫存檔，只剩 54 個，其餘補傳（`scratch_vs_v31.py` 可查）。
- **送審前要處理**：官方 self-check 還沒對這版跑；`digger`、`bruiser` 只跑過替身伺服器，沒在平台上玩過。
- v33 → v34（15:42，只有前端）：規則頁「Retriggers」16 種語言改成只寫 2 個 +2、3 個 +4（Stone：「改」）；免費遊戲只有第 3–5 輪有 Scatter，六個模式的牌本最多只出現 3 個。`check_rules_match_wins.mjs` 會拿文字和牌本對。`rulesCommon.ts` 從此和 Capo Nostra、Turf War 那兩份不同（已上線，不動）。
- 彈窗在畫面外有一份隱藏副本（`popupGhost.ts`）：測試用 `scrollIntoView` 會把它拉進畫面、看起來像兩份規則頁疊在一起；玩家捲不到（html／body 都鎖住，桌機、直式用滾輪試過）。測試要捲 `.top-layer` 裡那份。
- 還沒做：X 宣傳包（B13）；自動轉面板開著單按空白鍵就開始自動轉（[228]）；圖集偏大（B11）。
- 重打包：`design/ship.sh` → `verify_package.py`（設定 `design/verify.json`）→ `docs/rap-sheet-release-1224/upload_publish.py --dry-run`／`--go`（只發前端加 `--front-only`）。上一版備份 `_upload_backups/HardTime-v31-before-rapsheet-20261224.tgz`。

# 2026-12-24 長按空白鍵誤下注＋共用修正移植（來源 Sold to the Swan，`wp-earlybid`）：**只改原始碼，沒打包、沒上傳、沒提交**
- **長按空白鍵**：下注列選單開著時長按空白鍵，關掉選單後鍵盤的重複會直接下注；回合中開選單再長按，會在選單後面一直轉。`packages/components-shared` 的 `types.ts`、`EnableHotkey`、`OnHotkey`、`EnableSpaceHold` 已改，**現行 `upload/` 的包還有這個錯**。
- 同一批：放開空白鍵還原玩家原本的加速、買特色後回到原本的模式、下注被拒不停在購買價、已結束的上一局不帶回注額與模式、登入 15 秒沒回應跳通知、讀圖失敗重試（`pixi-svelte` 的 `src`＋`dist`）、注額與餘額用百萬分之一比較、下注列與快捷鍵照地區開關（加速／自動轉／購買／停輪／空白鍵）。
- 驗證與還沒驗的：見 `/Users/stone/stake-engine/docs/held-space-port-1224/README.md`（含移植前的檔案備份）。
- `stateBet.leaveBuyMode()` 在這棵樹回到 `baseBetModeKey`（選到的囚犯），不是寫死 BASE。
---

# 2026-12-23（深夜）**遊戲改名 RAP SHEET（Stone 選）**，打包前檢查做完；**平台仍是 front v31／math v3（還叫 Hard Time），沒打包、沒上傳、沒提交** → `design/cast_v7/拆層紀錄.md`「12-23 第十三輪」

- **名稱**：Stake 上已經有 Orbis 的 *Hard Time*（`orbis-hard-time`，12-04、12-10 兩份遊戲名單都有；https://stake.com/casino/games/orbis-hard-time）。照 G7 前例（Dragon Tide、Wild Alchemy），用原名送審很可能被退。Stone 12-23 選 **RAP SHEET**（另外兩個候選是 LIFE SENTENCE、HEADCOUNT），在 Stake 名單和一般網路搜尋都沒找到同名老虎機；slotcatalog 沒有直接查。逐字查 Stake 名單（12-10）：rap、sentence、headcount 0 款，sheet 只有 Spread Sheets，life／head／count 各有十幾款但沒有監獄題材的。已被用掉的：Lights Out、Lockdown、The Slammer、Contraband、Prison Break。
- **已改**：logo（`design/logo_rapsheet/build_logo_rapsheet.py --write`，同字型、同材質、同範圍，版面數字不用動；舊的留在同資料夾）、網頁標題、規則頁標題與內文、開場卡、左上角名稱、`build-version.txt`、封面腳本。建置檔裡搜 `Hard Time` 0 處；桌機和直式的開場、遊戲、規則頁都看過（`qa_game/改名後_開場_遊戲_規則.jpg`）。
- **沒改（內部用，玩家看不到）**：資料夾 `apps/HardTime`、`upload/HardTime`、素材資料夾 `hardTime*`、數學 `hard_time`，和 Pearl Storm、Aurum Tower 改名時一樣。`qc-hub/games.json` 的名稱也先不改：它算在動畫複查的指紋裡，一改關卡就失效，等下次重跑複查時一起改。
- **Studio 上還要 Stone 改**：遊戲標題（網址代稱 `hard-time` 能不能改要看平台）。打包時 `upload/HardTime/README.md` 的標題、送審描述、封面檔（檔名改成 `RapSheet-Cover-*`）要一起換；preflight 的 `--source-names` 加上 `"Hard Time"`。縮圖沒有名字，不用換。
- **封面（已定）**：Stone 12-23「封面規定只能放一個人物，其他人物圖可以放 media 區」（house-rules G1b）→ `design/build_cover_art.py` 只放老大、不放字（舊封面把 logo 畫進去，違反「封面不含字」），輸出 `design/cover/RapSheet-Cover-{BG,FG}.png`，亮度 134 PASS。其他人物：`design/build_media_art.py` → `design/media/asset/characters/`（老大、技師、拳手、典獄長各一張去背全身＋三位合照 16:9），由 Stone 在 Studio 的遊戲 Media 分頁上傳、標 `asset`。總覽 `qa_game/封面與media圖_1224.jpg`。都還沒 stage 到 `upload/`。
- 開場卡維持只放老大（點一下就是選角畫面），對照 `qa_game/開場卡_兩種排法.png`；Stone 沒另外指示。
- 靜態大圖用拆層前的原稿 `design/cast_parts/crossed_arms/full.png`（腳本補掉脖子 y 387 的 1 px 亮線），**不要用 `cast_v6/src/prisoner/full.png`**：那是拆層疊回去的，放大看得到左手下方袖子的拼接、右手指尖少墨線。遊戲裡的老大就是那些圖層，高解析螢幕原尺寸幾乎看不到，v31 就這樣，這次沒修；下次要動老大圖層時一起修（改了要重錄證據、重跑付費複查）。商店縮圖的 FG 也有那條脖子亮線，200 px 看不到，下次重出時順手換。
- 囚犯名 THE BOSS／THE DIGGER／THE BRUISER 是遊戲內角色名，不是標題，撞名風險低，建議保留（Hacksaw 有 *Le Digger*；Stake 名單裡十幾款標題有 digger，bruiser 0 款）。
- 檢查結果：和 v31 的輪廓比對只剩刻意修的地方；老大和典獄長各修了幾處 v31 就有的邊緣瑕疵；老大彈菸頭換圖那幾格的摺痕、選角卡老大浮空都修掉；四位網格／手部檢查通過；動畫複查 `20261223-225734-2d1b20` 0 個待確認。
- **手機記憶體：PASS**（12-23 23:53，改名後的 `build/`，同一次遊玩裡三位都換過、停在拳手；回收後）：閒置 890／規則 1,061／賠率表 1,051／玩三手 1,177／玩後開規則 1,274 MB，上限 1,150／1,250／1,250／1,350／1,350；v31 是 770／905／869／869／954。最緊的是「玩後開規則」，只剩 76 MB，之後再加圖要先量。掉線還原 OK，五張截圖看過（`qa_game/手機記憶體_三位_1223.jpg`＋`.json`）。量的時候另一個工作階段的無頭 Chrome 中途開了，打包後對正式包還要再量一次（B16）；重量時把 `design/cast_v7/tools/phone_memory_three_prefix.js` 接在 `dist/hardtime-playtest/stub.js` 最前面，才會三位都載入。
- 記憶體截圖裡規則頁和賠率表會透出後面的盤面：量測工具的截圖不畫 `backdrop-filter` 模糊（別款也一樣），程式和 v31 相同、Chrome 直式截圖是模糊的。沒在實體 iPhone 上看過。
- **打包前還要**：封面和 media 圖 stage、數學 stage、對正式包重跑手機記憶體（B16）和 preflight。

# 2026-12-23（深夜）三位囚犯做完：選角、連線出手、兩個新模式的數學，**平台仍是 front v31／math v3，沒打包、沒上傳、沒提交** → `SPEC.md`「選角畫面與連線出手：已接」「兩個新模式的數學：已跑」、`design/cast_v7/拆層紀錄.md` 第十一、十二輪

- **下一次打包，玩家第一次進來就會看到選角畫面**（三位的數學都在 `config.ts` 了，不再需要除錯參數）。前端和數學要**一起**上傳：前端會送 `digger`、`bruiser`，平台上的 math v3 沒有這兩個模式。
- 數學在 `math-sdk/games/hard_time/library/publish_files`，六個模式；四個舊模式和 math v3 逐位元組相同。**還沒 stage 到 `upload/HardTime/math`**。重跑用 `run_inmates.py`，不要用 `run.py`。備份 `_upload_backups/20261223-hardtime-math-v3/`。
- 連線出手：老大彈菸頭、技師甩湯匙、拳手打出拳風，三位都裝好。圖 `design/cast_v7/qa_game/連線出手_*.jpg`、`選角進場_*.jpg`、`選角畫面_各尺寸.jpg`、`規則頁_三位囚犯.jpg`。
- 動畫複查 `20261223-220709-76ac66`（四位、含新動作）0 個待確認問題，關卡通過；完整 `pnpm build` 通過。
- 老大彈的是菸頭：看過遊戲近看圖後 Stone 選「保留菸頭」（12-23），不用再問。
- 共用套件只加一個選用欄位：`stateBet.baseBetModeKey`（預設 `'BASE'`）；其他遊戲不設就和以前一樣。
- 老大前臂下面的方角缺口（v31 就有）已修來源圖：`design/cast_v6/mend_cuff.py`，原圖留在 `src/prisoner/*.cut.png`。
- 試玩：`dist/hardtime-playtest` 是這一版；局號資料用 `build_playtest_stub_data.py <math-sdk 的 publish_files> <輸出>` 重產。
- 打包前還要的項目見最上面那則（12-23 打包前檢查）。

# 2026-12-23（晚）三個新動作接進遊戲＋兩位的腿部接縫重做，**平台仍是 v31，沒打包、沒上傳、沒提交** → `design/cast_v7/拆層紀錄.md`「12-23 第十輪」

- 拳手大獎＝雙拳敲胸；技師進免費遊戲＝往下挖兩下；技師被探照燈照到＝縮一下從鏡框上方偷看。圖 `design/cast_v7/qa_game/新動作_{桌機,直式}實拍.jpg`、`新動作預覽.gif`。看法同下一則（`&hmdebug=1&inmate=…`），玩家看到的還是抱胸老大。
- **還在暫代**：技師連線中獎用推眼鏡（要改成甩湯匙，跟出手特效一起開單）；拳手進免費遊戲用舉雙拳、探照燈用受擊。
- 腿：蹲下時膝蓋旁突出的一條、鞋旁細線、技師褲襠的縫，舊動作也有，一起修掉（`tools/knees.py`；重建腳本已接上，原始腿部圖層在 `<who>/layers_split/`，不可刪）。
- 動畫複查 `20261223-164916-9b1647` 四位 0 個問題，關卡通過。圖集顯示記憶體變成拳手 13.9 MB、技師 7.9 MB，手機還沒量。

# 2026-12-23 兩位新囚犯接進遊戲（只有除錯開關叫得出來），**平台仍是 v31，沒打包、沒上傳、沒提交** → `design/cast_v7/拆層紀錄.md`「12-23 第九輪」

- 玩家看到的還是抱胸老大。看新囚犯：遊戲網址加 `&hmdebug=1&inmate=digger` 或 `inmate=bruiser`；主控台 `__HM_INMATE__('digger')` 即時換人。模式、選角卡、數學都還沒做（SPEC 選角 #1–#19）。
- ~~動作有暫代~~（晚上換了三個，現況見上一則）。
- 順手修掉 v31 就有的一處：直式時老大的鞋尖從盤框右下露出來（人物在盤框上緣以下不畫）。老大在 1440×900、1024×768、390×844、360×640，典獄長在 390×844，位置大小和 v31 逐數字相同；動作錄影逐位元組相同。**近方形的直式視窗（600×800）有刻意的改變**：老大左移 10 px、典獄長左移 33 px（大小不變），不然會站到盤框外側、被切在半空。典獄長桌機沒有跟 v31 對數字，只看過實拍。
- **拳手大小 Stone 12-23 選 B，已改**：出拳壓到盤框的金屬邊、不蓋圖騰。身高是老大的 76%（16:9 是 82%，4:3 是 66%）；人畫在盤框和圖騰之間，圖騰永遠在他上面；待機和舉雙拳不碰框。800×450 小視窗和橫拿手機沒有變大（舉雙拳會碰到 Logo），只往盤面靠，出拳同樣落在框上。直式不變。圖 `design/cast_v7/qa_game/拳手B_遊戲實拍.jpg`。
- 重建：`design/cast_v7/tools/build_{bruiser,digger}.sh` → `export_game.py` → `finalize_game.mjs --install`（最後會自動送動畫複查；要先重錄 `design/qa/cast_evidence_1222/make_evidence_v7.py`、四位都重綁錄影）→ `pnpm build`。
- ~~下一次打包會被擋~~（12-23 深夜解掉：`cast_gate` 技師手部已 PASS；`hub-accept` 只用在動作編輯器存檔的修改，這款沒有待驗收項目，A15 不會擋）。
- `hmdebug` 開關在發布版也有效（這款一直如此）：下次打包時兩位的圖（約 4 MB）和換人開關會跟著出去，玩家不加網址參數看不到。
- `dist/hardtime-playtest` 現在是這一版，不是 v31。
- 打包前還要：手機記憶體量測（兩張圖集只在換到那位時才載入，現在 13.9 MB／7.9 MB 顯示記憶體，量測結果見最上面那則）、開場卡的 VOLATILITY 一排（house-rules D11；已拿掉）。

# 2026-12-22 拳手半舉過渡圖加畫完成，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-22 第八輪」

- `celebrate`：護臉 → 半舉（三格）→ 舉雙拳 → 半舉（三格）→ 護臉。拳頭單格位移最大 478 px → 267 px。第 6 批交件在 `design/cast_brief/inmates_1221/batch6/`（選 a）；重建還是 `design/cast_v7/tools/build_bruiser.sh`。
- 上線動作和上一版差 0。技師的半舉過渡 Stone 先不做。
- `check_swap_pose`（A17）跑了，但**沒有量到任何關節**（姿勢圖都是整片掛胸口，工具只量手臂骨上的換圖），不能當通過；A17 靠做法成立：畫好的關節從不彎。其他還剩的見下一則。

# 2026-12-22 三套換圖做完（技師推眼鏡、技師舉湯匙、拳手舉雙拳），**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-22 第七輪」

- 姿勢圖整片換掉胸口那層，沒有肩縫。技師 `idle_fidget`、`win_big`／`win_big_loop`／`win_big_end`，拳手 `celebrate`（改成**播一次**，接遊戲不要設 loop）都用新工具 `design/cast_v7/tools/{poses,add_poses}.py` 重寫，已接進兩支 `build_*.sh`。
- 60 fps 455 格：沒墨線 0、碎片 0；上線動作（技師 idle、拳手 idle／punch／hit）和上一版差 0。圖：`design/cast_v7/digger/qa/b2/三套換圖_修前修後.png`＋三個 gif。
- 半舉過渡：Stone 選「拳手加畫」，已做（見上）。
- 還剩：需求單動作表的新動作（技師敲掌心、甩湯匙、往下挖、縮一下偷看、拋湯匙；拳手敲胸、搖拳等）、`check_limb_pose`、接進遊戲、after-render 複查、兩位的數學（跑之前先問）。

# 2026-12-22 技師湯匙手旁暗影、近袖子暗塊修掉，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-22 第六輪」

- 外套底換成乾淨的一片，接觸陰影拆成跟著手走的半透明層（只在 idle）；兩隻手外框重描、袖口和手腕重新歸屬。待機 25 fps 101 格、60 fps 241 格：外框沒墨線 0、碎片 0。圖：`design/cast_v7/digger/qa/b2/技師_修前修後.png`、`技師_待機.gif`。
- 重建：`design/cast_v7/tools/build_digger.sh`。共用的 `castsplit.py` 有改，拳手重建後逐位元組相同。
- kit 報告總結論仍是「需要看一下」：不上線的 idle_fidget、gaze 接縫 ⚠（手肘大彎露底），等換圖；idle 和其他動作 ✓。影子層 `crease_r` 只在 idle 開，其他動作外套近袖子底下有一條透明，換圖時要處理。
- 還剩：~~兩隻舉手換圖、技師推眼鏡換圖~~（第七輪已做）；其他見最上面。

# 2026-12-22 拳手出拳換成伸直手臂、第 4 批 9 張收完併層，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-22 第五輪」
- Stone 選「加畫伸直手臂」。出拳 0.35–0.69 s 換整條伸直的手臂（第 4 批選 c），腋下、手肘內側、喉嚨也用新畫的補底；胯下、前髖、後肩、後手肘角、肩帶等動作中的小破綻一起修掉。
- 重建：`design/cast_v7/tools/build_bruiser.sh`。每格檢查：`design/cast_v7/tools/frame_check.py`（98 格，外框沒墨線 0、碎片 0）。對照圖和動態預覽在 `design/cast_v7/bruiser/qa/b2/`（`拳手_新圖對照.png`、`拳手_待機出拳受擊.gif`、`rest_change_b4.png`）。
- 靜止姿勢和原圖差 0.9% 像素（接縫旁，腋下陰影變淺最多；後頸、前髖外框動 1–3 px），不再是逐像素相同。
- Stone 再選「加」半伸過渡：第 5 批 3 張收完選 c，去程 0.317–0.333 s、回程 0.700–0.733 s 各插一段（`拳手_換圖那一格.png`）。
- 還剩：~~技師湯匙手旁暗影和袖口暗塊~~（第六輪已修）；兩隻舉手換圖、技師推眼鏡換圖；`check_limb_pose`、after-render 複查；然後新動作、接進遊戲、兩位的數學（跑之前先問）。

# 2026-12-22（凌晨）兩位新囚犯第四輪：前臂旁淡邊修掉，拳手靜止合成回到等於原圖，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-22 凌晨 第四輪」
- 拳手護臉前臂旁一圈淡色硬邊（每格都有）和前腋下一小塊階梯膚色，原因是第 2 批合併時把看得到的像素也往交件提亮 → 只在被擋住的地方用交件、墨線外的暗柔邊歸手臂、手臂底下延續原圖柔影。拳手 `assembled.png` 現在看得到的像素和 `approved/full.png` 逐一相同；技師同樣修了湯匙柄旁和前臂下的淡邊，靜止只剩刻意補的袖子細縫 161 px。
- 第三輪那兩句更正：技師 kit 八個動作全 ✓（沒有前手腕 ⚠）；拳手「受擊乾淨」只在灰底看過，淡邊是這一輪才修掉的。前臂影子不用等 Stone 決定了（已回到原圖柔影；celebrate 舉手時影子留在背心上，跟 raise-a 換圖一起）。
- 檢查：兩隻 layers 和 spine images 逐位元組相同、kit 重跑（拳手 idle 90 其他 100；技師全 100）、`check_outline_ink` 兩隻 PASS、逐格表和露出圖都重出。
- **還不能交件**：拳手出拳的前腋下、吊袖尖／衣襬兩處要補畫，跟兩隻的褲襠／膝蓋／腳踝／褲頭一起開第 4 批（**單子還沒寫、沒送**；查過沒有別的 Codex 在跑）；拳手出拳伸直的前手肘（折角＋刺青接縫）補底救不回來，**要不要加畫伸直的前手臂等 Stone 決定**；拳手出拳時護臉拳頭底下的領口是拆層端的直線切、技師 idle 3.36 s 湯匙手旁的暗影階梯，下一輪自己修；舉手和推眼鏡的換圖、`check_limb_pose`、after-render 複查都還沒做。

# 2026-12-22（凌晨）兩位新囚犯第三輪逐格修完，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「12-21 深夜 第三輪」

- 合成差兩隻都回到 0：刻意改靜止姿勢的兩處（拳手護臉前臂旁的背心影子提亮——**12-22 撤掉**、技師近袖子裡母圖本身的透空細縫補上）併進新的比對基準 `approved/full_b3.png`；對照圖 `design/cast_v7/{bruiser,digger}/qa/b2/rest_change_b3.png`。
- 拳手修了：袖口縫、前臂吃的背心（右側＋手肘下）、袖尖小舌、上臂翻邊（改一條曲線）、袖洞滾邊、上臂點狀墨線、手肘藏起來的邊；受擊原尺寸 9 格看過（12-22 更正：只在灰底看，前臂旁淡邊第四輪才修）。技師修了：藏起部分補實心、袖子細縫、軀幹在袖子下的洞、前臂上緣缺角；待機透空洞只剩手臂和身體間本來的空隙邊上 14 px（1:1 看不到）。
- **還不能交件**：拳手出拳時前手腋下、吊袖尖／衣襬壓後大腿兩處 1:1 看得到 → 要補畫，跟兩隻的褲襠／膝蓋／腳踝／褲頭一起開第 4 批（**單子還沒寫、沒送**）；兩隻的舉手換圖、技師推眼鏡換圖還沒做；`check_outline_ink`／`check_limb_pose`／after-render 複查沒跑（12-22：outline_ink 已跑 PASS）。

# 2026-12-21（晚）第 2 批 27 張＋第 3 批 3 張收完、兩位新囚犯併層完，**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`「第 2 批」
- 額度補上後第 2 批重送、全交；技師推眼鏡的湯匙畫成一半大 → 第 3 批重畫（3 張，選 a）。各項選哪張、為什麼不用另一張，寫在拆層紀錄的表。技師沒眼鏡的臉（face-a）**不用**：遠眼移了約 13 px，從它取會出淡框殘影 → 改用程式從頭自己的像素往內補（cv2 Telea），眼鏡改沿量出的鏡框中心線取窄帶重拆。
- 交件只放在靜止時被蓋住的地方，看得到的像素一律母圖；洞外圈只抬亮影子（低頻差），所以 `approved/full_b2.png` 是合成比對的基準（和 `full.png` 只差影子那圈）。兩隻合成差異 0。
- 拳手逐格看（1:1／3×／分層上色）修了六個拆層錯誤（拳頭層吃了喉嚨和脖子刺青、耳朵後半在脖子、前手肘的鰭、腋下那段直線、脖子在頭底下的顏色／上緣／後頸縫、下巴底下的鬍子黑刺），都改在 `design/cast_v7/tools/split_bruiser.py`，細節在拆層紀錄。
- 套 kit：拳手（main 樹）idle 90、其他 100；技師（stand34 樹）八個動作都 100；接縫、翻面都 ✓（12-22 更正：最終版技師八個動作也全 ✓）。證據 `design/cast_v7/{bruiser,digger}/qa/b2/`（每 0.12 s 的表；露出圖改看 `expose_ship/`）。
- **還不能交件**：兩隻的褲襠、膝蓋大腿端、腳踝、褲頭露出的還是最近色暫補（拳手褲襠約 2,000 px、技師約 1,700 px 最大）→ 要再開一張單（兩隻一起）或程式補；技師推眼鏡和舉手、拳手舉手的換圖還沒做；`check_outline_ink`／`check_limb_pose` 沒跑；API 動畫複查（after-render）沒跑：qc-hub 的 hard-time 只登記遊戲裡的 v6 兩位，新囚犯進遊戲、登記後才跑得了。
- 下一步：補褲子那幾塊 → 三套換圖（技師 glasses-push a、技師 raise a、拳手 raise a；拳手畫布往上加約 340 px 用 main 的 `_up` 槽）→ 新動作 → 接進遊戲 → 兩位的數學（跑之前先問）。

# 2026-12-21 新囚犯粗拆＋套 kit、第 2 批生圖備好但**沒畫成：Codex 額度用完**（12 項 27 張，補額度後重送），**前端仍是 v31，沒有改遊戲** → `design/cast_v7/拆層紀錄.md`
- 拳手 B、技師第 2 輪 A 粗拆完：合成對母圖差異 0、每層一塊，被擋處暫補最近色（只為了套 kit 看哪裡會露，不能交件）。拳手用 main 樹的拳擊架式；**技師用 `~/tools/spine-generator-stand34`**（`claude/stand34-robe`，扠腰手的 `backHandPlant` 只有這棵有；需求單原寫 `-ss`），`digger/kit_tree` 記著。
- **main 樹加參數 `guardFollow`**（`fighter-idle-bounce`，預設 0）：拳手護臉手折得很緊，待機時上臂擺 ±28° → 設 1 後拳跟頭走、±1°。npm test 81/81，沒提交（main 本來就有一批未提交的修改），差異 `design/cast_v7/tools/kit_main_guardFollow_1221.diff`。
- 逐格看＋露出圖（`tools/expose_map.py`，新增「洞」偵測）找到的都開進第 2 批（`design/cast_brief/inmates_1221/batch2/`，輸入圖 `cast_v7/tools/order2_inputs.py`、提示詞 `make_prompts_b2.py`）：兩位的身體無手補底、技師舉湯匙過頭＋推眼鏡半舉兩套手臂、技師沒眼鏡的臉＋眨眼、兩隻空手、整支湯匙；拳手兩隻完整上臂、褲頭、雙手舉拳、眨眼。
- 拆層修了三處：技師眼鏡拆成獨立一層（推眼鏡才有目標）、遠手腕點移到前臂與手交界（第 0 格接縫消失）；拳手護臉手上臂吃到的背心肩帶與斜方肌刺青、軀幹吃到的前手上臂內側一半，都改回正確的層。
- **拳手舉手**：kit `celebrate` 的後手姿勢會橫過臉（模板的後手在頭後、他的護臉手在頭前），改畫自己的 V 字；這隻手舉起來平面上手肘會反過來，要用換圖＋骨頭直接 key（黑帝斯做法），kit 的翻面檢查要改成換圖期間量那套圖的彎度——收圖後的 kit 工作。
- 粗拆的套 kit 沒跑 after-render 複查（暫補圖給 API 只會是雜訊），第一版真圖才跑。
- 下一步：收第 2 批 → 補洞併層 → 套 kit 逐格看 → 新動作（湯匙敲掌心、甩湯匙、往下挖、拋接；拳手搖拳、敲胸）→ 接進遊戲 → 兩位的數學（跑之前先問）。

# 2026-12-21 已上傳並發布前端 v31／math v3（轉輪效果第一版、暖色光柱；v30 同日先發、落地壓扁會重播），**未送審**＋新囚犯母圖點頭
- **v31（14:17）**：v30 的落地壓扁在第 3、4 排會重播——衝過頭時符號換層、`SymbolSprite` 重新掛載、落地時鐘從頭算。改成用格子物件當鍵接續（`SymbolSprite.svelte` `landClocks`，`Symbol` 傳 `landKey`）；`?hmdebug=1` 的 `__HM_LAND__` 量到 v30 會重播的次數：FG 一般 123、Turbo 285、主遊戲兩手 19、吊輪 11，修後 0。越界、墊格上上層、逐格動作重播都還是 0；兩手間隔拉長後第二手正常開轉（v30 那次第二手沒轉，是按在得獎演出中被吃掉）。閘門：preflight 0 FAIL／同樣 5 WARN；A16 沒失效（這次改的檔名不在角色複查範圍）；下注列、打包版截圖 OK；手機記憶體鎖屏 probe_occ 回收後 770／905／869／869／954 MB、GPU 還原 OK；**數學 plan 0 個動作**（math v3 確定沒變）。上傳只換 bundle、index.html、version.json，重排 0（`design/qa/reelfx_1221/upload_v31.log`）。
- **沒重跑**：社交文字稽核（social_text_audit）、官方 self-check——這兩版沒有新字串、沒有改玩家看得到的文字，送審前照規定要跑。 → SPEC.md「轉輪效果第一版：已接」、`design/cast_brief/inmates_1221/需求單.md`「收圖紀錄」
- 共用 `utils-slots` 手動合併第一版（全部選用；Capo／Turf 沒給新參數，走原本的路）；本款 `constants.ts` 四組 FX 設定、`stateGame` 落地閃光、`actor`／`bookEventHandlerMap` 盤面推、`Game.svelte` 盤面縮放＋光柱＋Logo 呼吸、`MummyBar` 按鈕手感、本地 `SpinBoardLight.svelte`。
- 修掉落地衝過頭時 WILD 露出盤框（`ReelSymbol.svelte` 只讓看得到的四排上上層、`SymbolWrap.svelte` 跨邊緣留在遮罩層）；`design/qa/reelfx_1221/edge_guard.js` 對照版抓得到、修好版越界／墊格上上層／動作重播都 0。
- **Stone 12-21 定案**：光柱用暖色（冷白留給探照燈，§0；`SPIN_LIGHT_COLOR`，比較用除錯參數已拿掉）；拳手 B、技師第 2 輪 A（第 1 批三張都畫成鏡像退掉）。母圖點頭了、還沒拆層。照 G4a 打包上傳發布轉輪效果。
- **閘門**：preflight 0 FAIL／5 WARN（A21、A9、B10、B13 舊的；A5 新的＝`SpinBoardLight` 第 27 行是每按一次 0.4 秒的盤框閃光，疊在畫好的盤框上的加色光，不是拿程式畫的框取代美術，留著）；A16 先失效（改了 `bookEventHandlerMap.ts`）→ 重錄 `cast_evidence_1217`（逐位元組和 12-17 相同）、bind-media、after-render 報告 20261221-133541-5f22bf 0 個問題；下注列、打包版截圖 OK（桌機／直式看過）；手機記憶體螢幕鎖著用 probe_occ 量：回收後 761／904／860／871／1004 MB（v28 鎖屏 760／902／869／871／998），GPU 還原 OK，五張截圖看過。量的時候另一個工作階段的 Fishnet play_matrix 無頭 Chrome（pid 65378）卡了兩個多小時沒關，不是我的、沒動。
- **上傳包實機**（`dist/hardtime-playtest`，bundle 和上傳包同一個）：主遊戲、吊輪、FG 滿燈書都跑 `edge_guard`：越界 0、墊格上上層 0、動作重播 0。
- **上傳**：只換 bundle、index.html、version.json，刪舊 bundle 1 個，重排 0（`design/qa/reelfx_1221/upload_v30.log`）；approval column new、locked、open false。試玩殼對照版都已刪。

# 2026-12-21 選角第三輪＋轉輪／連線參考 Hero Squad：問答完成，還沒動工 → SPEC.md「選角：三位囚犯」
- 老大的基準從已發布 base 書量出（探照燈每 3.8 手、倍數平均 ×1.96、FG 每 216 手）。Stone 逐題選推薦：技師每 6 手、到 ×50、平均 ×3.5；拳手每 10 手、到 ×100、平均 ×6；三位 RTP 96.05%、上限 12,000×、自然 FG 一樣；**連線演出依囚犯換**（菸頭／湯匙／拳風＋逐格升調命中音，三組特效六支音效）；動作七個（五個對齊老大＋選角進場＋連線出手，老大補兩個只調動作）；第一次進來選、之後記住；**轉輪整套接協作者的「轉輪效果第一版」**（`tools/reel-fx-v1`，Silver Ricochet 節奏），光柱用探照燈冷白光。
- 轉輪動工前：共用 `utils-slots` 要跟我們未提交的 `keepCellsMounted` 手動合併、維持 opt-in（Capo／Turf 已上線）、重跑 `design/check_board_keyed.mjs`；落地衝過頭露出約 1.26 格，要對遮罩和 11-19 休息位墊格；`landOnImpact`、期待軸、FG Turbo 三組要對過；stateGame／BoardBase（12-13 盤面鍵）、WildColumns（12-20 別人的重構）都未提交但已在發布版裡，疊上去改、不要還原。Hero Squad 的音樂對拍不接（它自己也沒驗過）。
- **量出衝突再問（#18、#19）**：老大的變異 82% 來自 FG，FG 三位一樣就到不了 30／48 → Stone 選**起伏目標改約 17／21／26**（FG 仍一樣、拳手加一點 ×250）；**連線出手取代小獎點頭、一手丟一次**（Turbo 兩倍速、最多等 0.3 秒）。老大抱胸、彈菸頭的手還沒確認做得到。
- 下一步：寫新兩位的需求單（含連線特效與音效）、轉輪移植；數學跑之前先問。

# 2026-12-20 23:3x 選角（三位囚犯、每位一套數學）兩輪問答完成，還沒動工 → SPEC.md「選角：三位囚犯」
- Stone 逐題答（12-20 兩輪）：MG 囚犯三選一、FG 典獄長不變；每位囚犯自己的 1.0× 模式、購買共用（6 模式）；探照燈多而小／少而大，最高贏分都 12,000×。**抱胸老大＝穩健、沿用現有 base 數學（標準差 16.95）**；新做中等＝越獄技師、暴力＝刺青拳手，用 spine-motion-kit（拳擊架式／stand34）；選角畫面＝三張卡並排。下一步：新兩位的機制數字與動作表。**模式核准後不能再加（合規查核說的，未附原文）：送審前要做完。**

---

# 2026-12-20 已上傳並發布前端 v29／math v3（恢復一局卡死修正＋續玩防呆＋lingui），**未送審**
- **卡死（既有 bug，v28 就有）**：authenticate 交回未完成的 BONUS（event 為 0／null，真 RGS 的常態）時，恢復後停在免費遊戲 1/8，主控台 `DataCloneError: Failed to execute 'mark' on 'Performance'`。原因是 `src/components/WildColumns.svelte` 的 `performance.mark('hardtime:searchlight-cell', { detail: cell })`：恢復時 cell 是 Svelte 代理物件，瀏覽器複製不了，例外丟在掃光的 rAF 迴圈裡。修法：改成 `detail: $state.snapshot(cell)`，再包 try，量測失敗也不會停掉掃光。**沒提交**：這行在別人未提交的 WildColumns 重構裡（v28 已含），單獨拆不出來，和那段重構一起留在工作區。其他未上線款 grep 過，沒有把 state 當 detail 的 `performance.mark`。
- 一起出的還有續玩防呆（47396aa7）和 lingui message compiler（216cfc3b，preflight A25／B20）。
- **實機（上傳包＋假 RGS，`qa_resume=BONUS:5022:5`）**：
  - 不給 event、event:0、event:40 三種都演完：最後入帳 1631（$5 × 326.2），第一次付分在第 34／34／22 步（不是載入當下就付），主控台 0 錯誤，lingui 警告 0。
  - 一般觸發的免費遊戲（forceBook=11）入帳 27.4，0 錯誤，沒有退步。
  - 證據在 `docs/social-lingui-port-1220/out_HardTime_v29/`。
- **閘門**：
  - preflight 0 FAIL／4 WARN（A21、A9、B10、B13，都是舊的）。
  - 下注列 PASS。
  - 手機記憶體（`--intro-click`）802／955／970／1021／1090 MB，GPU 還原 OK，五張截圖看過。
- **上傳**：只換 bundle、index.html、version.json，刪舊 bundle 1 個，重排 0。
---


# 2026-12-20 續玩防呆移植（Tan Lines 12-18 自查）：只改原始碼，沒打包、沒上傳
`src/game/utils.ts` convertTorResumableBet：authenticate 交回沒有 `event` 欄位的未完成局時 `Number(undefined)`＝NaN，每個事件都被前後兩個篩選丟掉，這局沒演就直接結算付分。改成沒有可用的事件編號就從第 0 個事件開始演（同 wp-tanlines b8a9ebf8）。真 RGS 多半會給 event 或 null（null 本來就是 0），屬防呆；平台上的版本不變，下次出包才生效。驗證：讀程式（函式與 Tan Lines 範本同邏輯）＋邏輯單元測試（undefined／null／'abc'／'-2'→0、'3'→3）；沒重建、沒用 qa_resume 實機跑。
---

## 2026-12-17 17:0x 台北時間　已上傳並發布前端 v28 ／math v3（快捷鍵修正）

只改快捷鍵（移植 Static Shift 12-17 官方自查 [171]／[222]）：Shift+↑／↓ 改下注、Shift+B／F 開購買、Shift+A 開自動轉，只在空盤面才有作用——開著任何視窗、重播中都不動（主 wp 共用 `packages/components-ui-pixi/src/components/EnableShortcuts.svelte` 的 betKeysLive；已上線的 Capo／Turf War 沒重建，不受影響）；送出前用模式全價比餘額（主 wp 共用 `createPrimaryMachines` 的 playCost，買 100× 就看 100× 下注）。
- **實機（修正後的上傳包，深層路徑＋假 RGS）**：購買確認視窗按 Shift+↑／↓ 下注不變、照 $1 買 BONUS；重播結束（USD 1440、社交 SC 1440、390）Shift+B／F／A 都不開東西、↑／↓ 不改、空白鍵只重播；空盤面 ↑／↓／B／A 照常；買 BONUS 打完回主遊戲點空白鍵、按住都送一般轉、沒有餘額不足提示；餘額 0 什麼都不送。這款沒有修正前的舊包可以重跑（重建前沒先跑），同樣的問題在 Hairpin v20、Tunnel v36、Ahoy v18 的舊包都重現過。證據 `new-games/hairpin-heat/qa/shortcut-1217/runtime/out_hardtime_*`。重播頁只有 Pixi 文字樣式的舊警告；主控台的 lingui「Uncompiled message」警告（BET、AUTO SPINS、BUY BONUS 等）：v26 備份 bundle 的語系表寫法一模一樣（字串直接放、不預先編譯，各語言字串都在），這次沒動這段；非英文頁這次沒實跑。
- **閘門**：preflight 0 FAIL／4 WARN（A21 程式畫 UI 16 處＝12-11 先只提醒、A9、B10 一個音檔和 Capo 相同、B13）；新閘門 A24／B19 PASS；下注列、打包版截圖 OK；手機記憶體螢幕鎖著用 probe_occ 量：回收後 760／902／869／871／998 MB（v27 未鎖 816／923／925／936／1020），五張截圖看過。
- **角色複查證據重做**：ship.sh 開頭的 Claude 複查閘門停在「角色驗收缺少來源」——12-07 綁的錄影在根目錄 `qa-1207-static-hardtime/cast/`，那個資料夾已被清掉。用遊戲自己的 CastDirector（`design/cast_v6/sim.mjs`）＋算圖（`render.py`）重錄囚犯、典獄長各 18 秒（`design/qa/cast_evidence_1217/make_evidence.py`，眨眼照遊戲時間表），重新 bind-media、after-render：報告 20261217-153555-8d3ee0 兩隻 0 個問題，閘門通過。人物、動作都沒改。
- **上傳**：只換 bundle、index.html、version.json（刪舊 bundle），`new-games/hairpin-heat/qa/shortcut-1217/hardtime/upload_v28.log`；get_game approval column new、locked、open false。**未送審**。

---

## 2026-12-07 04:49:41 台北時間　已上傳並發布前端 v24 ／math v3

發行範圍：Only on Stake

探照燈掃過時逐格翻 Wild 並顯示 book 倍率，暖光和碰撞音提示相疊。加入 8 套圖騰逐格動作，橫式縮窗第一屏完整顯示三檔購買按鈕。

Stake Engine 已核對前端 v24、math v3。上傳 54 檔、移除 3 個舊檔，發布後重排 0。審核單維持關閉，Studio 商店圖沿用平台現況。縮圖與封面已在本機上傳包內。

前端 preflight 3 WARN · 41 PASS。iPhone 12 尺寸 WKWebView 玩三手後開規則 985 MB，WebGL 還原通過。[驗收與警告處理](/Users/stone/stake-engine/qa-1207-static-hardtime/REPORT.md)

---

# Hard Time — 交接文件

## 2026-10-30 — 數字壓圖修正（skill 步驟 5 第 7 項），已上傳並發布 front v20

- 直式載入頁：`MAX WIN 12,000X` 與提示列原本壓在囚犯手臂／身上。`LoadingScreen.svelte` 直式時文字移到上方，人物改站下方 58% 高；橫式不變。開場卡、購買卡、賠率表無問題。
- 證據：`design/qa/number_audit_20261030/`。stage_frontend.py 0 新素材、177 檔雜湊相符，`ship.sh --check` all clean。10-30 Stone 同意後 stakecli 上傳（4 actions，重新 plan 0）並發布 front v20；數學不變，未動審查版本。

## 2026-10-29 — 平台已上傳並發布 front v19

依 Stone「做完的話上傳發布」指示，silver-stars / hard-time 前端發布 **v19**（原v18）。16檔上傳／1舊JS刪除／156不變，7,423,871 bytes；上傳後plan差異0，publish與get_game均確認v19。數學9檔完全不變，沿用math v3；CLI compliance PASS、0 warnings。177檔staging雜湊及角色runtime gate通過。

本次未更新關閉的審查單，也未建立新送審／變更已核可live channel設定。無session直接讀CDN回403，不把API確認當作真實RGS試玩。完整官方自檢與上傳回執：`design/qa/release_20261029/RELEASE.md`。以下較早「未更新平台」為當時紀錄。

## 2026-10-29 — 角色缺陷修正與最終驗收：PASS

修掉囚犯前臂破洞／碎片、毛巾分離、上臂抹痕，及典獄長袖子手指／褲子鑰匙殘影。主盤與桌機功能進場統一最終 Spine；警棍與握棍手在頭前。依完整動作範圍平移位置，修正外側手掌裁切及進場鞋子裁切，沒有縮小角色或動作。骨架、動畫、IK、physics 與修前相同。

每人四 clips × 四待機相位共 3,872 格量測、968 格實際渲染；零翻面、來源部件零內洞，逐層亮暗底及過渡／極值重看。桌機／直式手機 MG、FG、RIOT 進場與結算實測，console error 0。完整 build 通過，最後進場定位修改後 types／Vite 重新通過；types 0 errors / 1 warning。

43 個角色檔在 source／build／最終預覽／upload 一致；`upload/HardTime/` 已更新（177 檔雜湊核對），縮圖／封面與 math 保留既有版本。**未產生 zip，未上傳／更新平台。** 本機 stub 預覽：`http://localhost:8177/hardtime-cast-final/?hmdebug=1&rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`。

證據與限制：`design/qa/character_fix_20261029/REPORT.md`。下方 FAIL 為修前歷史，已由本次修正處理。

## 2026-10-29 — 最新角色標準複查：FAIL

35 個來源層已看亮／暗底；現有兩人的 idle／react／reactBig／blink 以實際 4.2 runtime 新擷取 968 格。零翻面、腳踝固定、靜止零洞皆通過，但可見缺陷仍阻擋交付：囚犯 `forearm_over` 的 493 個透明像素在 setup 被毛巾碎片 493/493 填住，動作時錯位露破口；warden 上臂混手指像素；1280×720 reaction 外側手掌 x≈-24 被裁切；桌機 feature cut-in 仍使用 8 層舊 mesh；主骨架警棍 slot 仍在 head 前面（背後），尚未完全符合 10/28 手部道具在頭前規則。43 個 runtime 素材檔在 source／build／preview／upload 相同，但不能代表兩套呈現路徑都驗收通過。

詳見 `design/qa/character_audit_20261029/REPORT.md`，含來源亮暗底圖、新 GIF、眨眼序列、固定 viewport 截圖及實際 runtime 數值。spine-motion 4.3 checker 拒絕現有 4.2 約束格式，未拿不適用檢查器當通過。此次僅檢查及更正載入結論，未改角色素材／rig／動作、未打包或上傳。

## 2026-10-29 — 手機進場、符號待機及檢查流程優化

- 手機 feature entry 改為 88% 寬的說明卡；內距按卡寬縮放，修正 RIOT 說明逐字換行，桌機維持原寬度比例。
- 新 `symbolIdleMotion.ts`：12 種符號各有 ambient／act；鑰匙頂端懸擺、手銬短促震動、鐵盒移重、杯口蒸氣、布章反光、帽沿提起、牢門震動、探照燈掃動、四種花色各自變化。共用原 idle clock；轉動、落地、dim、tease 時停用。新增 build gate，檢查覆蓋、差異、幅度、錯峰及時鐘換圈。
- 背景用原 1920×1080 場景裡的燈具／火光像素做局部亮度變化：base 電燈、lockdown 警報燈、riot 火光、breakout 塔樓燈。移除舊的通用飄粒與未使用的遊艇近景計算；手機背景模糊改為 quality 1。沒有宣稱實機 FPS 提升。
- 將舊角色 sprite／warden layers 移出 preload 階段；9 個不同檔案合計 1,862,988 bytes。2026-10-29 角色複查更正：AssetsLoader 仍會在一般階段下載全部註冊素材，這不是總下載節省；warden 舊圖層仍被桌機 feature cut-in 使用。角色來源圖、骨架與動作未改。
- 型別檢查只涵蓋遊戲執行程式，排除 design/Storybook，加入 SvelteKit 產生的環境宣告；實際錯誤逐項修正（readonly config、font weight、死掉的 symbol rig 分支與舊事件）。目前 0 error、1 warning；型別檢查接入 build，未關閉 strict 或用 ignore 壓掉錯誤。
- 數學檢查／報表預設改成 HardTime，最高獎與 RTP 讀前端生成設定。線獎檢查另從 searchlight/updateLights 重算倍率，核對實際 payline 位置。10 萬本書逐 ID 對帳通過；84,013 局中獎局、2,284,946 筆線獎完整重算通過。另注入錯誤 lookup payout，確認 gate 拒絕。
- ship 在複製數學前後檢查並跑完整線獎核對；新增 `stage_frontend.py`，程式碼完整更新，保留既有壓縮美術、僅於來源變更時更新素材；每次 staging 後自動產生／核對雜湊清單。隔離測試確認保留壓縮圖、來源變更更新、移除舊 JS 以及攔截被改動的 manifest 檔案。
- 本機確認：1280×720 主盤、390×844 主盤／RIOT 進場／完整 FG 至結算、1024×768 結算，檢查時 console error 0。驗證紀錄在 `design/qa/optimization_20261029/`。本機是 stub；不宣稱平台 RGS 或全部角色動作重新驗收。

**數學權重／RTP 未改；本次沒有重製 upload、沒有產生 zip、沒有上傳平台。** 新版預覽：`http://localhost:8177/hardtime-audit/?hmdebug=1&rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`。

## 2026-10-20 — Spine v2 重切、補畫及動作接入

依 `design/cast_brief/spine_v2/README.md`：內建 imagegen 產出 P1–P4、W1–W4 及獨立的 P2_under，
保存在 `design/_incoming/spine_v2/`。囚犯 15 層、典獄長 20 層，來源切件與 atlas 均可重建。
兩節腿以四個 IK 約束固定腳踝；雙臂、手掌、毛巾及配件獨立；3–6 秒隨機眨眼。
保留先前兩人在盤面兩側與共用待機時鐘的工作，典獄長修正為朝盤面；警棍前臂在軀幹前，
反應時只將該前臂、棍與手指疊到盤框前，與本體共用已解算矩陣，不會整個人蓋住盤面。

修掉把全身圖裁成褲子時、誤把垂下手掌留在大腿切片的殘影；guard 會檢查這個區域。
`pnpm build` 與 `pnpm check:cast-spine` 通過；實際 runtime 每人 363 格、零翻面、腳踝誤差 < 1e-6 art px。
4:3／16:10／16:9 都已看反應峰值，眨眼已看；本機 stub 轉一局完成且 console 零 error。
完整型別檢查仍有既有 design／共享套件診斷，新 CastSpine 元件沒有型別錯誤。

殘影複查（同日晚）：囚犯軀幹接縫、左上臂裡的右手手指、毛巾殘條三處會在手臂收緊／毛巾晃動時露出，已修；
典獄長警棍改到軀幹後、前景副本只疊在轉輪層之上。`design/check_cast_spine_holes.py` 量靜止時與原圖一致（0 破洞）。
詳細重建步驟、提示詞、標準 underlay audit 對交叉手臂的誤報說明、六組 GIF 及盤面截圖：
`design/source/spine_v2/README.md`。本機 playtest 已更新；**未重新打包、未上傳或發布平台版本**。

## 2026-09-25 角色分層完成

囚犯改用 `CastFigureMesh.svelte` → `LayeredFigure` 四層網格、共用骨架；圖層與 PSD 在 [design/cast_parts/base](design/cast_parts/base/README.md)，遊戲資產在 `static/assets/castLayers/prisoner/`。待機／win／winBig／trigger 已接線，外側手掌在最大動作仍保留螢幕留白。原有 `castMotion.ts` 的並行修改未回退，新手臂幅度及解剖左右適配在 `layeredCastMotion.ts`。

新增 `check_layered_cast.mjs` 已加入 build：3,232 姿勢、1×/2×/4×、翻面 0、面積比 0.862–1.147；PNG／PSD／空隙驗證在 `check_layered_art.py`。正式建置與新角色 TS 模組通過，整個專案的 `check:types` 仍有其他診斷，詳見交付 README。瀏覽器已看過三種反應與完整盤面事件。尚未上傳 Stake。

首次打包記錄：2026-09-15；後續修正以各日期段落為準。

Capo Nostra 的換皮，但**數學核心重寫**：Vault Frame 整個拿掉，改由探照燈（Searchlight）
承載倍率。完整規格見 [SPEC.md](SPEC.md)，美術與音效規則見
[ART_AUDIO_BRIEF.md](ART_AUDIO_BRIEF.md)。

> 這份檔案在 2026-09-15 以前是 **Capo Nostra 的 HANDOFF.md 原封不動的副本**（與
> `wp/apps/CapoNostra/HANDOFF.md` 逐位元組相同、零處提到 Hard Time），跟
> `ART_BRIEF.md`、`ART_STATUS.md` 一起被 scaffold 帶進來。原件仍在 CapoNostra，
> 本檔從此只記 Hard Time。

---

## 1. 與 Capo Nostra 的差異

| 項目 | Capo Nostra | Hard Time |
|---|---|---|
| 倍率來源 | Vault Frame 1×1/2×2/3×3 | **無框**；探照燈照到的每一格各帶倍率 |
| 擴展 Wild | Tommy Gun，填滿整列 | 探照燈，**只從落點往下** |
| FG Wild | 不黏 | **黏到 FG 結束** |
| 同輪再落燈 | — | 重疊格 ×2（「輪」＝輪軸，見記憶 `lun-means-reel`） |
| FG 手數 | 10 | **8** |
| 層級 | SOLDIER / CAPO / THE DON | **LOCKDOWN / RIOT / BREAKOUT** |
| 上限 | 20,000× | **12,000×** |
| 買入價 | 100 / 500 / 1000 | **100 / 300 / 600** |

## 2. 數學（目前出貨設定）

2026-10-29 重新核對 publish_files 與 upload：base 96.05%、bonus 96.06%、bonus_hits 96.07%、bonus_epic 96.09%；成本 1／100／300／600，最高獎均 12,000×。10 萬本書與權重表逐 ID 一致。下表為 09-15 調整時的歷史量測，不代表目前 RTP。

### 2026-09-15 歷史調整結果

| mode | cost | RTP | etl10k (≤0.8) | etl40b (≤0.9) | max win |
|---|---|---|---|---|---|
| base | 1 | 94.58% | 0.0021 | 0.7222 | 1 / 8,000,001 |
| bonus | 100 | 94.63% | 0.1648 | 0.4894 | 1 / 120,000 |
| bonus_hits | 300 | 94.67% | 0.5452 | 0.3000 | 1 / 40,000 |
| bonus_epic | 600 | 94.78% | 0.7540 | 0.0000 | 1 / 20,000 |

四模式差距 0.20%。`design/check_searchlight.py` 驗機制：10 萬本書、271,105 盞燈、
88,841 個翻倍格，零違規。

### 每次重跑都會再撞到的四件事

1. **賠付值必須是 0.1 的倍數**——`verify_lookup_format` 在書和 Rust optimizer 都跑完
   之後的最後一步才斷言 `payout % 10 == 0`。
2. **`etl10k` / `etl40b` 不是機率**，是「≥門檻的贏分帶走的回報」，不除以成本。
3. **三個 freegame criteria 都需要頂段抑制器**——母體只調過 strong。
4. **scale_factor 與指標不是 1:1**——砍 3 倍只換到 1.4 倍改善。

### 硬約束：頂層買入價 ≤ ~646×

```
etl10k 地板 = wincap 切片 rtp × 模式成本
```

四個模式實測成立。bonus_epic 在 600× 時地板 0.600（算術、不會漂移），只有 0.154
會變。**價格本身就是上限**：第一次跑失敗在 1.4639，是因為繼承的 1000× 讓地板單獨就
1.000——在產出第一本書之前就超標，任何 scale_factor 都救不回來。已寫進
`game_optimization.py` 檔頭。

### 已決定、不要翻案

- **BREAKOUT 的「每手保證一盞」關閉**——與黏性在數學上互斥（開著 100% 撞頂）。
- **0.754 / 0.800 不是 6% 餘裕**——不要再壓 `(10000, 11999)` 抑制器，那是在打可動的 20%。

## 3. 前端

- 書事件 `newFrames/updateFrames/frameDoubling/wildExpand` → `searchlight/updateLights`。
- `NeonFrames.svelte` → `Searchlights.svelte`（**逐格**，不是逐光束）。
- `WildColumns.svelte` 從落點往下掃，時長隨光束長度縮放。
- 取消母體「轉輪還在轉就先畫框」——光束是燈落下之後的因果結果。
- 音效：`sfx_light_land` → `sfx_light_sweep_{1..4}`（依光束長度）→ `sfx_light_double`，
  以 AudioBuffer 時長實測驗證。

### 3.1 角色網格（2026-09-17 移植 Capo 的修正）

原狀：`meshRigs/cast_guy/guy.rig.json` 跟 Hot Miami v0 的
`guy_full_standalone_sleeveless.rig.json` **逐位元組相同**——綁的是另一個人。
手臂骨頭落在囚服前襟和褲管上（arm_l+fore_l 擁有左上袖 0.13、左前臂+手 0.32；
右側 0.00 / 0.13），動作表是 Capo 09-10 的 raw-Spine 版，gate 沒有網格規則。
**線上版本 trigger 摺到 3.6%**。

現狀（`design/_legacy_assets/cast_guy_hotmiami_v0_rig/` 留舊版）：

- `design/build_cast_guy_rig.py`：Capo 的量測骨架線方法，**rig 空間維持 512x1024**
  （使用者決定；prisoner.png 是 441x1100，一直被拉寬 16% 顯示），`figure_box` 保留
  舊值 (134,86,403,887) 以免人物在畫面上縮小、位移。平滑 2 次——他的**手離褲管只有
  5–10px**，一格 32px，剪力只能選擇落在手指還是褲邊；2 次是兩者都 1.36 的點，
  依實際 trigger 姿勢渲染選定。手臂自有權重 0.58 / 0.69 / 0.56 / 0.72。
- `src/game/castMotion.ts` / `skinnedFigure.ts`：Capo 的移植版（程式碼與 Capo 相同，
  只有註解不同），**arm_l 主動**（使用者選 B；網格上 A/B 幾乎打平 72.2% vs 71.0%）。
- `design/check_cast_motion.mjs`：Capo 改寫過的規則 1/3/6/6b/8/10，加上**規則 11：
  手臂骨頭在手臂上**（`design/cast_guy_arm_regions.json`，建 rig 腳本讀同一份）。
  已注入驗證：舊 rig 會被規則 11 擋、舊表會被規則 1/6/6b 擋。規則 10 **擋不住**
  舊 rig（骨頭不在手臂上時什麼都不會摺，也什麼都不會動）。
- `JOINT_LIMIT_DEG` 在新 rig 上**幾何 + 目視**重量：arm 4.5/4.5、fore 7/6、
  chest 8、neck 9、head 20、hips 8、waist 12。幾何值（`design/measure_joint_limits.mjs`）
  arm_l 7.5 但 -5 度手指就變尖——面積沒變，所以只有目視抓得到。
- `design/measure_cast_travel.mjs`：呼叫共用數學、預算頭部**自身**擺動（扣掉根部抬升），
  上限 3.0 / 4.5 / 6.0%（實測 2.57 / 3.87 / 5.17 的 1.15 倍）。
- 規則 10：idle 84%、win 79%、winBig 75%、trigger 71% / 1.28x，0 翻轉。
- 瀏覽器（playtest 殼、兩次 win）：抬升 18.0px（= win 層 2.25%×801）、主動左臂肩到指尖
  1.022x、支撐右臂 0.980x、無 glow。trigger 層未在瀏覽器觸發，只有 gate 量測。

重畫囚犯時：重描 `cast_guy_arm_regions.json` 和 `ARMS` 關節線，重跑
`measure_joint_limits.mjs`，再**目視**一遍——rig、權重、極限都屬於那張圖。

## 4. 換皮繼承、而且沒有任何 guard 抓得到的缺陷

全部修正並對 build 驗證。字串都合法、資產都解析、build 全綠——所以 guard 看不見：

- 免責聲明用了**審查已退過的** `Silverstars Studio`（應為審查指定的 `TM and © 2026 Engine.`）
- `explainInsufficientBalance` 從未 opt-in——**CapoNostra 本身也還沒修**
- 賠付表整張是 Capo 的符號名（Signet Ring / Briefcase / Tommy Gun…）
- `FREE_SPINS = 10`、`baseFreeSpins = 10`、三處 `?? 20000` fallback
- 賠付表把 Tommy Gun 的「填滿整列」寫在 Searchlight 名下
- `wp/apps/HardTime/math/` 整包是 **Hot Miami 的數學**（`game_id = "hot_miami"`），已刪
- 出貨包帶著 `audio/capo/`（含 `sw_gunfire.wav`）、Hot Miami 女性角色的 spine + mesh rig
- 角色 mesh rig 是 Hot Miami 的、骨頭不在囚犯手臂上，動作表是 Capo 已退件的 09-10 版
  （2026-09-17 修，見 §3.1）

## 5. QA 結果

| 項目 | 結果 |
|---|---|
| review-findings 五項 | ①②原本壞、已修；③④⑤通過 |
| 三層 + retrigger | 書 11 / 195 / 50 / 5313 全對帳 |
| 大獎橫幅雙層變暗 | 430 幀最差世界 alpha 1.000、零缺符號 |
| 直式控制項 | 首轉後全部存活 |
| 限制詞 guard | 注入驗證兩條規則都會叫 |
| Replay | 六項全過（含重播 WIN 歸零） |
| 商店縮圖頭頂 | 40px → 104px（縮 93% 底部對齊，原圖在 `design/source/hardTime/tile/`） |

## 6. 打包

`design/ship.sh`（第一次打包就寫成腳本）。`./design/ship.sh --check` 只跑 gate。

### 2026-09-15 第一次打包

最終出貨（ship run #4，2026-09-15 20:50，從最終 src 建出）：

| zip | 大小 |
|---|---|
| `upload/HardTime-frontend.zip` | 45.7 MB |
| `upload/HardTime-math.zip` | 100.3 MB |
| `upload/HardTime-upload.zip`（frontend + math + thumbnail + README） | 148.3 MB |

gate `all clean`（腳本真正結束碼 0，讀自 log 而非背景通知）。出貨 bundle 與最終 src
快照做正規化比對內容相同。

出貨包清掉的東西（全部是換皮繼承、gate 原本看不到的）：

| 移除 | 大小 | 為什麼沒被抓到 |
|---|---|---|
| `assets/audio/capo/`（含 Tommy Gun 的 `sw_gunfire.wav`） | 11 MB | gate 只掃 `assets/sprites` |
| `assets/spines/cast_guy` + `cast_girl` | 5.4 MB | 帶 `preload: true`、每次開機都載入，但 `CastFigureSpine` 從未掛載 |
| `assets/meshRigs/cast_girl`（Hot Miami 的女性角色） | 7.5 MB | `new URL(..., import.meta.url)` 會被 Vite **無條件打包**，即使 `who` 寫死 `"guy"` 從不 fetch |
| `wp/apps/HardTime/math/`（Hot Miami 的數學原始碼） | — | 不在出貨包，但放在 app 目錄裡看起來像權威來源 |

出貨 frontend zip 68 MB → 46 MB。

### build 不是確定性的——不要直接比 hash

同一份 src 建兩次，`index.html` 的 sha 一定不同。三種雜訊：

- `__sveltekit_xxxxxx`——每次 build 隨機產生的全域名
- `cY="1789…"`——13 位數的 build 時間戳
- `bundle.XXXXXXXX`——chunk 內容雜湊（chunk 內嵌了上面兩個，所以跟著變）

要證明「兩次 build 內容相同」，先把這三種正規化掉再比，並**確認正規化器真的有命中**
（否則空集合比對會假通過）。2026-09-15 用這個方法證明：只改註解後重建，內容與已上傳的包
完全一致（正規化後 sha `c1a476b74529d0f9`；三種雜訊各命中 7／1／63 處）。直接比 hash
那一次回報的 `DIFFERENT` 從一開始就證明不了任何事。

### 刻意保留

`assets/sprites/uiSlotsAssetsBespoke/`（152 KB，autospin/turbo 啟用狀態圖）沒有任何引用，
但它是**樣板層級**、主題中立（灰底紫光圈），8 個兄弟 app 都有，包括通過審查的 Hot Miami。
不是換皮殘留，所以不刪。

### gate 自己出過的錯（修 gate 時請先注入污染證明它會叫）

- 第一版 grep `"12000"`，但 minifier 寫成 `12e3` → 把正確的包報成壞的。
- 第一版只掃 `assets/sprites` → 對一個正在出貨 `audio/capo/` 的包報「all clean」。
  是**列 zip 內容**抓到的，不是 gate。

## 7. 測試環境的坑

- `preview_start` 開的是**不帶查詢字串的裸網址**，會留下一條
  `ERR_NAME_NOT_RESOLVED / Failed to fetch` 緩衝訊息——不是遊戲缺陷。
  一律用 `?hmdebug=1&rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`。
- 改完 `dist/hardtime-playtest/stub.js` 要加 `?v=` 版本號，否則瀏覽器跑快取的舊版。
- 抓場景樹的探針要**每次取樣重新解析**；存下的節點參照在盤面重建後就脫離了。

## 8. 2026-09-20 重新打包（09-17 的角色 rig 修正終於進包）

Capo Nostra 清掉兩項換皮殘留之後，順手檢查 Hard Time —— **這兩項在 09-15 的 ship run
就已經從原始碼清掉了**，這次沒有東西可刪：

- `static/assets/spines/`：不存在（`CastFigureSpine.svelte` 也不在）。
- `sprites/hotMiamiParts/`：不存在，`assets.ts` 只剩一行孤兒註解。
- `assets/audio/capo/`：不存在。

所以這次打包的實質內容是**把 2026-09-17 的角色 rig 修正送進出貨包** —— 那一輪（§3.1，
rig 重綁、手臂骨真的落在手臂上、規則 11）做完之後沒有重打，線上包一直是 09-16 的版本。

`./design/ship.sh` 一次跑完，`checks` 回報 `all clean`：

| zip | 09-16 | 09-20 |
|---|---|---|
| `HardTime-frontend.zip` | 45.7 MB | **44 MB** |
| `HardTime-math.zip` | 100.3 MB | 100 MB（math 未動） |
| `HardTime-upload.zip` | 148.3 MB | **147 MB** |

實機驗證（playtest shell）：開場頁與盤面都正常，轉三手（餘額 1000→997），探照燈照亮
一整輪、格子帶 1x、兩條線各中 $0.20，**console 零錯誤**；
`performance.getEntriesByType('resource')` 實測 spines 0 筆、hotMiamiParts 0 筆、
`capo/` 音效 0 筆，`guy.rig.json` 有載入。

**未上傳到平台。**

⚠ **未決**：Hard Time 的 `castMotion.ts` 仍是抄錄版（`fromReference` + 擠壓拉伸），
也就是 Capo Nostra 在 2026-09-20 被使用者要求換掉的那一套。這次沒有動它 —— 使用者只
交代清資產與打包。要不要跟著改成 Hot Miami 的寫法，等使用者決定。


## 2026-09-23 — 手臂改剛性＋FG 結算置中（跟 Turf War 同一批問題）

使用者在 Turf War 回報「手很怪，很像沒骨頭一樣，參考 miami 或 deadwood」與「FG 結束後贏分沒置中」，要求檢查 Hard Time。兩項都有。

**手臂。** 量描好的手臂區域（`design/cast_guy_arm_regions.json`）內的頂點，偏離「最佳剛體擬合」的最大距離，以身高的千分比表示：
反應時左上袖 10.7‰→4.5‰、右前臂＋手 7.6‰→3.1‰；待機時左前臂＋手 4.9‰→2.8‰。
原因跟 Turf 一樣：抄錄版讓主動臂沿著自己拉長 1.23x（16x40 的格子上整條手臂沒辦法一起縮放，所以會彎）；
待機手臂 1.6／1.2／1.5／1.1°，大約是 Hot Miami 的兩倍。
改法：`castMotion.ts` 的 `ARM_BONES` 不吃擠壓伸展（`BODY_SCALE_SHAPE`），待機四根手臂骨改用 Hot Miami 的值（0.88／0.66／0.825／0.605）。
脊椎、頭、抬升、側移、胸頸擠壓和反應角度仍是抄錄版。
gate rule 6 原本「要求一定有一隻手臂拉長」，現在**反過來**改成「手臂不得有擠壓伸展」；
新增 `--motion=` 參數，已驗證舊的動作表會被擋下。修改前的 castMotion 備份在 `design/_legacy_assets/cast_motion_transcription_20260923.ts`。

**FG 結算。** `fs_sign.png` 是空白牌子，TOTAL WIN／金額從 0.02／0.28 改成 −0.18／0.08（跟 Turf 用同一組數值；兩邊的 FreeSpinAnimation 除了一行註解外完全相同）。
在 playtest 用 `__HM_EMIT__` 叫出結算畫面，確認已置中。

`./design/ship.sh`（無 zip）全綠、playtest 已部署。未上傳。

## 2026-09-24 — 手臂擠壓改成參考的真實軸向＋分層重繪需求單

使用者給了新版研究包（`hacksaw-motion-kit.zip`，內含 Miami 六隻角色的動作包）。用動作包量出：
skill `rig/motion.py` 的 REACTION_SCALE **把 Spine 的 scaleX／scaleY 讀反了**（scaleX＝沿骨頭、scaleY＝垂直骨頭）。
Miami 扛球棒男在反應最高點：上臂 `arm_r` 長度不變（肩→肘 231.09 → 231.09）、**變粗 1.229**；
支撐側前臂 `arm_l_2` 沿骨頭 1.063、**變細 0.799**。舊表卻是「沿骨頭拉長 1.23」——這正是「手像沒骨頭」的源頭。
四隻有反應動作的 Miami 角色，沒有一隻的手臂沿骨頭拉長超過 6%。

本款改成：主動臂上臂**垂直骨頭鼓起**（1.00, 1.23）、支撐側前臂（1.06, 0.80），k 與 flutter 沿用。
量測（仿射殘差，只算真正的彎）：鼓起 ≈ 不擠壓，約是舊拉長版的一半以下。gate 與 `pnpm run build` 全綠。
在目前的圖上，鼓起幾乎看不出來（手臂貼身）→ 真正的解法是重畫：
**需求單在 `/Users/stone/stake-engine/docs/cast-layers-brief/README.md`**（三款共用，附標註圖）。
收到分層圖之後，程式要改成「每個圖層一張網格、共用一副骨架」。

未重新打包：upload/ 仍是上一版，要出貨時跑 `./design/ship.sh`。
gate rule 6 再改：從「手臂不得擠壓」改成「手臂沿骨頭不得超過 ±6.5%，且主動臂要垂直骨頭鼓起 ≥2%」。
已驗證：舊的抄錄版與 09-23 的不擠壓版都會被擋下。


## 2026-11-02: Neon spin-feel local trial

Stone requested the same GoBananeon spin treatment used on corrected Turf, Pickle and Sumo. Added ReelMotion/reelMotion actual-velocity sampler with padding-key rebase,45ms build/24ms sharpen and smaller bounce blur. Removed SymbolSprite's two translucent ghosts,30% vertical stretch and15% motion opacity reduction. Normal profile converts Neon's140px-cell speeds by118/140: pre2.8, sweep4.2, brake2.8, settle0.22 times scale; normal padding1, start stagger100ms, rebound0.12cells. Hard Time's landOnImpact, anticipation/Turbo profiles, character art/rig, sound, feature logic and math are retained.

Full build/guards PASS, including existing cast Spine/hole/source-art checks and added Neon blur regression check. svelte-check0 errors/1 warning. Actual production Chrome:3 complete normal spins, median stop gap200ms, first-to-last799–801ms. Viewed moving desktop frame, settled desktop and390x844 portrait play. Caught window errors empty. Explicit scene check after settling: all5 labelled reels stopped with empty filter lists. This covers base-game presentation, not complete bonus/physical-device/platform acceptance.

Preview http://localhost:8021/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en ; files `dist/hardtime-neon-motion/`, build/timing/screenshots/source hashes in `evidence/`. Local trial only: no upload staging or platform upload/publication; no thumbnail/cover changes.


## 2026-11-02: Neon motion uploaded and published

Stone requested publication of all3 new trials. Uploaded the exact tested frontend to silver-stars/hard-time; publish success **front v21**, get_game confirmed **math v3** unchanged. Plan3 uploads +1 obsolete-bundle deletion; post-upload replan0 actions, math replan0 actions. Existing thumbnail/cover retained; no platform store-art replacement, approval-version update or new review submission. Build/source hashes and incremental official checklist (with inherited coverage gaps clearly marked) are in `design/qa/neon_release_20261102/`; release receipt and self-check copied to `upload/HardTime/`. No ZIP produced.


## 2026-11-12 — 改造成像 Turf：v6 人物（各一隻）＋Turf 節奏＋下注列 v3

Stone 11-11 23:3x：「把 hardtime 改造成像 turf 類似，保留規格跟美術風格，人物動作跟節奏那些全部學 turf 複製成功經驗，人物也改回 MG FG 各一個，UI 順便改成新版的，不要有需要我確認的事就一路先做下去」。05:30 排程只跑了 3 分鐘就停，09:05 起在對話中做完。math 未動（upload/HardTime/math 與 math-sdk publish_files 逐檔相同，平台 math v3）。進度與決策全文：`design/turf_port_20261112/進度.md`。

**人物（Turf War design/cast_v6 的做法）** — `design/cast_v6/`：
- `compose.py`：v2 拆件（現在放 `design/cast_v6/pieces/<who>_spine_v2`，已移出 static）合成 Turf 式大圖並逐像素證明等於 v2；`repair_prisoner` 修三處原圖（毛巾補丁直線方塊、毛巾尖端下衣服布片鉤、左肩灰色羽化尾）。
- `build_v6.py`：自建骨架、harmonic 權重、接縫規則、physics（毛巾獨立一層、鑰匙、哨子）。腿是**單骨壓縮 IK**（直腿用兩節 IK 膝蓋會側甩 60–85 px）。`motions.py`：Iron Jaw 節奏；囚犯 nod／chuckle／celebrate／look，典獄長 tap／point／celebrate／look；典獄長手肘鎖死、上臂 ≤ −7°（原圖限制，見檔頭）。`assemble.py` → `finalize.mjs --install` → `static/assets/castLayers/v6/`。
- 執行端：`src/game/castDirector.ts`／`spineCastData.ts`／`spineCastFigure.ts`（Turf 版，加眨眼、`wild`＝探照燈落下）、`src/components/CastFigureV6.svelte`、`Cast.svelte`（MG 囚犯／FG 典獄長，一次一隻，右側）、`FreeSpinIntro`（典獄長 v6）、`castPlacement.ts`（地面線＝人物底下下注列零件最高點−12）。`@esotericsoftware/spine-core 4.3.13` 加進 package.json（鎖檔只加 HT 三行）。
- 閘門：build 串 `check_cast_v6.mjs`（快）；`pnpm check:cast-spine`＝`check_spine_motion_cast.mjs`（全動作×中斷×兩倍速，兩隻各 33,900 姿勢全過）。舊人物閘門與舊資產移到 `design/_legacy_assets/cast_spine_v2_20261112/`。
- QA 工具：`design/cast_v6/qa_sheets.sh`、`qa_zoom.py`、`pose.mjs`、`sim.mjs`、`render.py`；證據 `design/qa/turf_port_20261112/`。

**節奏（Turf 11-06/07）**：`WinLines.svelte` 中獎數值改成純數字、一次一個、最大先、全部跑完才出、淡入淡出；`utils.ts` 待機重播逐條念。

**下注列 v3**：`src/components/ui/MummyBar.svelte`＋`mummyBarGeometry.ts`＋`HardTimeUI.svelte`（酸黃瓜那份換 HT 鋼板九宮格／鋼框按鈕／黃銅掛鎖購買格；hover 黃銅不反灰）；`Game.svelte` 改掛 HardTimeUI；`stateGame.svelte.ts` 盤面保留高度 192（縮放 1.088），直式盤面站在按鈕列上方；規則頁自動遊戲說明 16 語言改成「局數＋START」、拿掉獨立音效鈕列、購買列畫掛鎖；`Modals.svelte` 補掛 `ModalMessage`（原本開了 explainInsufficientBalance 卻沒掛，餘額不足按轉動沒反應）。

**驗收**：無頭 Chrome `design/turf_port_20261112/qa_cdp.mjs`（16:9／16:10／4:3／21:9／390×844／375×667／320×568、FG、選單、自動面板、hover、重播、社交模式稽核）；試玩 `dist/hardtime-turfport-20261112`（launch `hardtime-turfport-1112`，port 4231）。

**2026-11-12 PUBLISHED front v22**（Stone「上傳發佈看看」；math v3 未動；審核單關閉未更新；receipt `upload/HardTime/RELEASE-RECEIPT-20261112-turfport.json`）。上傳前把 stage 裡 build 已沒有的 58 個舊人物檔移除（stage_frontend.py 只增不刪，日後換掉資產要記得清）。未 commit。

## 2026-12-13 開轉卡頓修正 → PUBLISHED front v27／math v3（未送審）

- 移植 Hairpin Heat review-1211：BoardBase 用 id 當鍵＋共用轉輪 opt-in `keepCellsMounted`（主 wp `packages/utils-slots`，預設關，已上線遊戲不變）；閘門 `design/check_board_keyed.mjs` 接在 build。
- 量測、畫面驗證、各閘門數字與紀錄位置：`upload/HardTime/README.md` 最上面一段。
