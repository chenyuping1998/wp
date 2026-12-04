# 續作狀態（2026-11-27，未發布）

授權：Stone 原始要求全面優化 HardTime，生圖直接做、做到上傳發布、不要確認。最新「繼續」。不能再用 final 回覆後讓工作停住。上次狀態查詢已坦白說未完成；繼續直到真正 publish。

- Pickle 已發布 front22/math2，現在不再改 Pickle。
- HardTime 平台仍front23/math3、未核准。階段：新圖騰／時間修正已建置、stage；正在QA。不要誤報完成。
- `REPORT.md` 是進行中草稿。來源與stage目前同一個 build-raf 修正；下一步先看 runner / matrix / showcase logs。
- 目前 runner exec session39957（Python PID10845，Node10847，Chrome10848/port9946，截至寫檔，可能後續下一個job已換pid）。最早server62575、port4217，本輪自己開的，最後才關掉。不要關別人的Chrome/server。
- 所有正式QA走 localhost4217/upload/HardTime/frontend，CDP preload真book fixture dist/hardtime-playtest/stub-data.js + app/design/playtest_stub.js；不在frontend放stub。基準完整副本 _upload_backups/HardTime-frontend-v23-20261127。
- jobs.json 現在15個：matrix、desktop showcase全9局、mobile3tier、cast-render、de/ru/zz/social smoke、fast4g、兩個 replay、social feature、controls/audio/lowbalance、full cast numeric guard、mobile touch-close。runner啟動時只讀一次joblist；本次啟動時14個，後加 mobile-close 未在該process內，結束後用 `runner.py jobs.json --resume` 補剩的。runner-results.json 可能仍顯示前一次matrix FAIL，直到當前job完成才覆寫；要配合log看。
- matrix 已保留真正通過的1024x768及390x844；MATRIX_RESUME=1不重跑，後跑425/320/800/1024x576/400/1440。測試book49派彩0.6。首次matrix色彩例外已修；其次工具只退一層popup，另一次touch關閉在跨尺寸重設時仍留下buy menu。改為在尺寸切換前用真正頂層DOM ×、native mouse循環關閉；另外新mobile-close job專測冷mobile真touch關閉確認→清單→遊戲，不能用mouse當touch證明。
- 改過的QA工具smoke會逐snapshot做social/centre audit；non-social也查金額縮寫。canonical scripts已知正向canary支援。預先plan-front-preview.json（52actions，約5.85MB）只讀未execute。再次plan確定未漂移再用；math必須0actions。
- 新資產：8套動作，48WebP共2520466 bytes；全部contact已看過，SW低alpha灰矩形已清掉。原始raw+prompts保留。check_symbol_frames missing-file canary已驗。人物16runtime檔與v23 byte-identical、14PNG與design/cast_v6/out來源相同、四支cast程式同source-before快照。還要完成實際全部clips/extrema、silhouette_diff及視覺檢視。
- cast-render.mjs 用真SpineCastFigure/Pixi類別；已bundle，bone extrema取 getAppliedPose().rotation。before/after每clip每.12s加60fps極值＋transition，自動寫兩版PNG。結束後跑 tools/make-artifacts.py（同一時刻不要和Chrome重工作競爭），生成正本silhouette_diff、正向缺口canary、完整角色contact及UI/showcase contact。原生可透明背景render，不要直接把RGB透明區餵silhouette_diff；script先合成標準BG。
- 必須逐張view角色動作contact全部、再視覺看UI/showcase；regions非0就看每區，不能拿檢查器100分當通過。通用limb_pose_dump只支援region、mesh會skip，這款v6全mesh，所以不可把0hands當PASS。完整本款numeric guard會檢查所有姿勢和interruption，但仍需實際圖。
- 所有package.json guards在build-final.log前半過了；其後Rosetta Python讓universal Node變x64，Rollup缺optional對應native，環境假錯61筆。直接從原生shell的node再check+vite成功（build-arm64.log）；後改rAF，build-raf.log再0錯誤且Vite成功。發布前再完整跑正式guards一次，確保最後source全鏈成功。避免Python subprocess呼叫universal node；runner已改指定Codex arm64-only Node。不要install或動lock。
- 最終完整build可以在app cwd直接由shell `node...`，如果用Python驅動則PATH首位要arm64-only /Users/stone/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin，node24.22.1。shell原生/usr/local/node是arm64，但Python Rosetta子程序會選x64。
- 本輪源碼：metalText.ts+GoldText/FS3元件修陣列漸層；symbolFrameAct.ts/liveSet+48registry+Symbol/ReelSymbol/SymbolSprite/WinAnim/Art整合；actor/reveal等動作收完；app.html；MummyBar、LoadingScreen、BigWinFx全rAF；SymbolSprite dimu夾0..1。frameLoop.ts新增。未改人物或數學音效。
- 前端size原31MB，新增2.5MB動作合理；stage_frontend.py保留舊壓縮素材，不能盲目rsync原始PNG覆蓋。stage舊檔差1個bundle，helper已清掉；沒其他retired資產。
- preflight-before-package-final 0FAIL/1WARN（來源內部名稱）；正式 --upload還要跑。共用聲音B10是 sounds.wav 0.2秒22050Hz mono peak0、純靜音fallback，所有真HardTime音效自有；不要當偷用Capo音效。所有WARN要在報告解釋。
- canonical tooling-pitfalls已補Rosetta/負rAF時間/Hard popup退兩層，sync已跑5skills current。
- 後續：剩餘QA全PASS→view圖並修缺陷→fullguard/build（無新變更可不要再build，但完整guards必要）→preflight最終0FAIL→manifest/source-staged/storeart比對→self-check完整表/REPORT/HANDOFF/readme→freshget_game23/3、validate/plan→execute（52action白名單，無math變）→replan0→publish confirmtrue→get_game24/3，留receipts；不要改closed approval。縮圖封面platform沿用，stage必須包含五層且報告講清楚。
- 最後收掉自己的QA browser/server，更新工作狀態與報告實際發布收據；不ZIP、不commit/push、不碰他人dirty變更。自動化hardtime已在最初觸發時刪除，不要重建。

- 補充：8尺寸一般UI/派彩已PASS，但matrix原本沒把confirmGate列入fail條件，400×225首次confirmGate=false因BUY按鈕在popup內容下方需捲動，非不能買。已改smoke在按鈕不在畫面時用原生mouseWheel捲動popup再點，新增jobs第16個smoke-small-confirm；一定要補測通過，不能把舊400確認當PASS。目前runner在desktop showcase，16個完整joblist之後 --resume補後加的15/16。

- 最後新增源碼改動尚未build/stage（要在目前QA queue跑完再做）：SymbolSprite DIM_TINT從來源紫色0x6a5aa0改HardTime中性暖灰0x9a9284；同元件landing elapsed、SymbolWinAnim elapsed、BigWinFx dt加下界0，補同類rAF時間邊界。需最後完整guard+check/types+Vite→stage→preflight，再補桌機h5/h1及手機riot等針對性回歸，確認暖灰dim與零例外。這些是純色彩/負時間防護，其他完整QA仍驗了同一套素材、布局、數學和流程，但報告要說明最後回歸使用最終build。plan-front-preview將失效，要fresh plan，白名單仍48新素材+3code/HTML（52 actions含舊bundle刪除）。

- jobs第17個 paid-buy：冷profile餘額10000、原生點選100/300/600三張卡→確認→完整結算，真book低派彩id BONUS4081=.4、BONUS_HITS12065=1.4、BONUS_EPIC7204=3.6，避免重複巨大獎。新增 selected-fixture-books.json，另read-only串流比對本次全部QA所選的12個books事件+payout與stage math，結果 fixture-vs-published-books.json；exec9435正在跑（若尚未完成需poll）。
- 桌機showcase已通過h5/h4/h3/h1/h2/lockdown，下一局riot；無遊戲例外。symbols-in-game-first.jpg已看，來源紫色dim殘留已列入最後源碼改動（尚未stage），最後必做灰色dim回歸。

- paid-buy的最高檔真book BONUS_EPIC7204含1次freeSpinRetrigger，已會錄整局1280×800，因此付費三檔QA也補到重觸發。retrigger-candidates.json保留候選，不另灌假事件。fixture-vs-published-books.json十二局已全部嚴格比對PASS。

- 第18個job replay-bonus：400×225重播bonus/4081、amount5EUR，真book派彩2.00、卡片必顯示真實成本500.00，沒有wallet呼叫；base與social replay另驗repeat按鈕pointer→not-allowed→pointer實際再次播放。工具重播等候依完成狀態，不再固定6.5s。

- 第19個job invalid-rgs：保留域名unreachable.invalid + 假session（無真SID）測無法連線時出現可理解error/重新載入畫面，預期DNS失敗留報告、額外未處理例外阻擋。真實RGS/實體手機仍不冒稱已測。

## 已完成的 QA 更新

- 桌機九局全部完成：h5=.6、h4=9.2、h3=12.3、h1=53.8、h2=85.8、lockdown=27.4、riot=130.5、breakout=6153.9、max=12000，全0遊戲例外。max133.095秒640張screen frames。
- 390×844完整三檔FG也全部完成，0例外，breakout131.174秒739frames。
- 真Pixi/Spine人物before/after已全部擷取：prisoner214格、warden226格（每.12秒加60fps骨頭極值與transition），各before/after共880PNG，cast-render/report.json problems=[]，job exit0。還沒跑make-artifacts.py與逐張看contact。這是下一階段必做，不可假裝已視覺驗收。
- runtime frame coverage已量得1823個有動作的畫面樣本，48/48個新素材實際出現、缺0；frame-runtime-coverage.json。
- smoke-de已過，正在其餘語系/音效/重播/社交；看runner-results與各log。
- QA cast harness改open(startUrl)直接開cast.html、不先導workspace目錄；favicon data:避免工具404；重新bundle已在cast-job啟動前完成。隨機種子在assets loaded後、constructor前重置，避免before/after閃眼相位不同。
- replay腳本現在會存400×225 intro/end真截圖；base/EUR與social/SC會驗repeat按鈕pointer→not-allowed→pointer、再結算；bonus/EUR不重播第二次（另有base重播證據），驗500.00實際成本與2.00win。等狀態完成而非固定秒數，最長192s。

- 第8個smoke-social抓到真FAIL：app/src/components/ui/BetStepper.svelte aria-label Increase/Decrease bet。已改成所有模式都適用的 Increase/Decrease amount，並加強app design/check_social_words.mjs掃 literal aria-label/title/alt/placeholder/text屬性。先跑舊標籤確認會FAIL（social-attribute-canary.txt），再改字準備build。不是shared package，不需改姊妹作。當前runner已在social失敗後停止（exec39957可以poll結束）；下一步利用Chrome已停的空檔：生成/檢視Scatter badge可選、跑make-artifacts.py與13張人物contact，然後完整最終build→preflight→stage，runner --resume會補social及後續，別用舊build重跑social。

- 最終ARIA改用既有16語系 i18nDerived.bet() + 數學符號：`− ${i18nDerived.bet()}`、`+ ${i18nDerived.bet()}`；普通模式是各語系BET，social是PLAY，避免新增只翻英文的標籤。先前中間的Increase/Decrease amount不是最終版。
- 已生出第9張原生image_gen美術：8角舊鐵星盤＋紅空白緞帶。raw/scatter-star-raw.png、scatter-badge-prompt.txt；apply_scatter_badge.py把原鐵門/6動作按同一座標縮放.64、疊同一星盤與真正Saira700字SCATTER，rest fs.png和6fs_f*.webp一致。舊gate/6圖完整保存在scatter-originals；art-generation.json的fs reference已改指舊gate，保持SIFT原始參照。新版66px已看，特殊外形與標字清楚；scatter-eight-poses.jpg的middle看起來小是含padding，遊戲canvas1.5會還原同尺寸，contact應裁frame(64,64,320,320)再比，不能把原圖和有padding的全frame直接比大小。
- 新48幀總2544102bytes（原2520466），新的S rest＋6幀總743955bytes，guard已過。fs.png已改，新stage要刷新；原preview plan已失效，預期變53actions（多一個fs.png更新），仍無math變更。
- 字型fontTools舊版instancer遇NoVariationIndex KeyError，不要改套件；已改WOFF2轉variable TTF，再用Pillow FreeType set_variation_by_axes([700])，字體正確無需安裝。
- 後續新最終完整build一次（clock clamps/灰dim/ARIA/新S一併），再resume。再加final回歸job（QA_REVISION=final的showcase1440 h5,max）確保更新後S、灰dim與cap真實播放；原showcase.mjs已支援QA_REVISION prefix避免覆蓋早期錄影，tints.json有實際container tint樣本。

- 原生人物已視覺看完prisoner sheets1–6、warden1–4；還要warden5–7及selected native極值。paired440PNG每張SHA完全相同（cast-frame-exact.json），正本silhouette_diff兩人0區、正向canary1LOST（visual-artifact-summary.json/artifacts.log）；不只是背景色閾值碰巧全0。13張contact生成完成。
- 來源guard同類問題僅Capo Nostra被rg找到；get_game顯示已有核准front52/math7，按H1沒有改。canonical tooling-pitfalls已記ARIA漏掃，sync5skills current。
- 完整最終build已啟動exec86199（tools/build-final.mjs，log full-build-final.log），從arm64-only Node驅動、完整package build chain。不可同時再起另一個build。artifacts exec25137應已完成；log0區canary1，有summary，poll確認。

- 重播Eur失敗的原因已實圖證明：400×225 ReplayIntro整張card可捲動但Start在下方，工具只查width便點出viewport。改進產品短視窗：max-height360下card兩欄metadata＋固定可見Start；資料區必要時自身捲，保留所有金額與footer。工具Start也改真正onscreen+elementFromPoint，避免盲點。失敗原始資料已移attempt-replay-clipped-action（零wallet/零例外，但沒有真正開始，絕不可當PASS）。需重新typecheck＋Vite／stage，再resume（已成功social/load可保留，CSS只有ReplayIntro短高布局；重播需全重測）。第20 final desktop h5,max已在jobs，無額外mode要加。其餘未完成請看runner-results。

- 同類時間邊界補到新逐格tick：Symbol.svelte現在rAF只作排程，step內讀performance.now()，與beginFrameRun起點一致，避免busy frame的rAF timestamp較早導致runAt負值、錯把剛起跑動作當結束。不是改幅度／縮短動作。這一行需要跟Replay CSS一起再次type+Vite，最終log build-replay-clock-final.log；不要用先前CSS-only build當最後stage。
- 原生人物13張contact全部已看完＋原生極值prisoner celebrate36、warden point43/celebrate36，無可見縫隙、殘影、碎片、裁斷或反折；完成character-visual-review.md仍待寫。Star gate normalized8posecontact亦已看，尺寸對齊，不是縮放跳格。

- 2026-12-04（另一個 Claude 工作階段，相撲猴審核移植）：`wp/packages/utils-shared/amount.ts` 換成官方幣別表（EGP 不再是 ج.م、補 AUD…XCD／加密幣／XRC／WRW；和 wp-banandit 同一份，12-04 對過官方文件 85 列）。這是本輪 source 之外的唯一改動；下次 build 會帶進 bundle（預期 bundle 差異多出幣別表）。upload/HardTime 沒動、沒上傳。preflight 新閘門 A18／B14 會擋舊表。見 house-rules H1c、`/Users/stone/stake-engine/docs/review-port-1204/README.md`。
