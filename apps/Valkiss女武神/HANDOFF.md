# Valkiss handoff

2026-12-22 從 MidnightBloom午夜花開 複製。規格見 `proposals/Valkiss女武神/VALKISS_SPEC.md`。

**2026-12-27 美術全部接入，build 通過，沙盒看過桌機主要流程**（下面 12-22 各條裡「還沒換美術」的部分已過時）
- **產生器**（都在 `design/`，讀 `proposals/Valkiss女武神/cels`，不改原圖）：`build_valkiss_background / frame / ui / fx / symbols / cast / door / coins.py`。跑完接 `build_lite_textures.py`，再 `corepack pnpm build`。舊的 `build_bloom_*`、`build_fang_*` 美術腳本別再跑。
- **角色**：`valkiss_cast_layers.py` 切件 → `build_valkiss_cast.py`（可單跑 `freya`／`sigrun`）；臉在 `src/game/castFaces.ts`；守門 `verify_hostess_rig / check_cast_motion / check_cast_faces.mjs`。Sigrun 定稿 v3；長矛拄地用 `plant` 通道。沒有胸臀彈簧。
- **過場**：進免費遊戲＝大理石金框大門（`valkissFx/door.webp`，羽翼冠飾橫跨門縫），離開＝金雲。
- **沙盒看完後修的**：觸發時門內過曝、盾牌倍數放大並避開得獎線、Freya 揮盾幅度縮小、過場牌改左數字右文字、選角頁底加深、規則頁舊門片拿掉。
- **清殘留**：818 個前作檔案移到 `D:\AI-work\temp\valkiss\removed_leftovers\`（可還原），接圖前整份備份在 `D:\AI-work\temp\valkiss\before_art\`。守門 `design/check_leftovers.mjs` 已進 build。
- **看過（沙盒桌機）**：讀取頁、兩位角色主遊戲、得獎線、單／雙長矛、盾與盾牆、Gate Respin、免費遊戲進場到離場（Sigrun 全程；Freya 看到第 5 轉）、BIG WIN、選角、購買選單、規則與獎表。手機直式只看讀取頁、主畫面、得獎線。
- **沒看過**：SUPER 以上大獎的新美術、重播頁、快轉、真手機。
- **還缺**：封面 11 張。補圖、音效、語音 12-28 都已接。
- **角色語音（12-28）**：32 句在 `design/source/valkiss_audio/voice/`（`voice_manifest.json`，來源寫 Sound VoiceCaster，使用者 2026-12-28 確認可商用；條款原文未存檔）；`check_audio.mjs --install` 一起安裝。各句音量由 `Sound.svelte` 的 `VOICE_GAIN` 拉平。出招台詞至少隔 15 秒、不插嘴（`callOut`）；選定角色後先載入該角色全部台詞。語音沒有人試聽過；Windows 辨識 32 句中 9 句認不準。
- **音效（12-28，Codex 做、Claude 接）**：3 首 BGM＋68 支在 `static/assets/audio/valkiss/`。產生 `design/build_valkiss_audio.py` → 檢查 `verify_valkiss_audio.py` → 安裝 `node design/check_audio.mjs --install`（建置會比對產生器成品、manifest 音量、BPM）。D 多利安 6/8，一拍＝附點四分音符（76／88 BPM），**八分音符是 1/3 拍**，落拍一律用 `musicClock.ts` 的 `EIGHTH`，不要用 1/2。音量 `MUSIC_GAIN .77`／`SFX_BUS 1.4`＝manifest 的 .55:1 同乘 1.4，跟 HOT LAP 一樣大聲；`TRIM` 壓低按鈕與小獎。`gate_shut`／`transition` 一支走完整段過場，起點由 `BloomFeatureEntry` 的 plan 倒推。天門重轉前把 scatterCounter 補成 2，第三扇門才會播 `scatter_3`；免費遊戲音樂在 `fg_trigger` 時先載入。沙盒逐支記錄過觸發與落拍，**沒有人實際試聽過遊戲內混音**。舊音檔備份在 `D:\AI-work\temp\valkiss\removed_leftovers\audio`、改前程式在 `before_audio`。

**2026-12-22 現況**：前端介面、玩法演出、文案與數學完成，build 通過；沙盒看過桌機主要流程與手機直式主畫面。
- 玩法：Gate Respin、Sigrun 長矛、Freya 盾與 Shield Wall；14 個模式（Active 1.5×/5×/10×、買入 100×/300×/500×）。
- 本款專屬演出：熔金刻痕得獎線＋矛尖、門柱熔金期待效果、扇形晨光爆發、盾牆鎖合、天門開關過場、各獎圖專屬噴出物。字型改 Cinzel 700。
- 素材與設計資料夾裡的舊角色名 vesper／isolde 已全部改成 sigrun／freya（檔名、atlas、腳本）。
- **音效素材**：挑好的原始檔在 `design/source/valkiss_audio/picks/`（出處見 `PICKS.json`），加工交給 Codex（使用者 12-22 決定），成品交到 `design/source/valkiss_audio/out/`，再由 Claude 接進 `Sound.svelte`。試聽頁在 `proposals/HotLap地下賽車/素材挑選_試聽試看.html`。
- **接圖後**：更新 `assets.ts`、跑 `design/build_lite_textures.py`、再 `corepack pnpm build`。
- **本機看畫面**：launch.json 的 `valkiss-sandbox`（`wp/tools/local-sandbox/serve.py`），`window.__want` 可指定下一局。
- **已看過（沙盒）**：重播頁、BIG／SUPER／MEGA 大獎。**未驗證**：真手機、EPIC／MAX 大獎。
- **2026-12-22 大獎背景**：`BigWinFx` 改用柔邊貼圖（`design/build_bigwin_*.py` 產生），硬邊線條已拿掉。

- **!! 刻意留的限制詞 !!（使用者 12-22 決定，讓這版先不過審）**：社群模式的功能選單說明句含「cost」（`src/game/socialTerms.ts` 的 `featureMenuLede`）。**正式送審前**：把社群側改成跟一般側同一句、清空 `design/check_social_words.mjs` 的 `DECOY`、重新 build。
- **2026-12-22 送審前自檢**：沙盒逐鈕點過（1024×576、手機直式、400×225）。已修：押注清單的午夜花開紫色、社群模式獎表名稱統一為 WIN TABLE、規則頁補 Change 按鈕、1024×576 功能選單一頁排完、400×225 左上角標題不再壓盤面、設定滑桿改本款色、限制詞檢查擴到所有介面檔。本款免費遊戲結算與離場已看過。
- **送審前還要做**：接完美術（Logo、讀取頁仍是 MIDNIGHT BLOOM 原圖）與音效、封面；接圖後重跑一次自檢；真 iPhone 12 跑完整場買入免費遊戲；EPIC／MAX 大獎目視。

以下是繼承的歷史紀錄。

# Fang Frenzy handoff

- **2026-12-19 iPhone 12 當機（Engine 評語：換押注、開 Game Info、遊戲中不定時當掉）**：①`src/game/renderBudget.ts` setMaxResolution(2)，Game.svelte 第一行 import；②背景 BlurFilter antialias 'off'；③assets.ts 拿掉死素材（symWin* 備援序列、WinBeams/MummyAmbience/TombAtmosphere 未掛載元件的圖、gbBgHoldAndSpin），桌機解碼 644→508 MB。注意 pixi-svelte AssetsLoader 會把 preload:false 也在進場前全部載完，改旗標不省記憶體；④手機/平板改載半解析度：`design/build_lite_textures.py` 產 `<name>@0.5x.webp`（背景 0.75）與 `<atlas>.lite.atlas`，對照表 `src/game/liteTextureMap.ts`（生成檔），`liteTextures.ts` 依 device 參數或觸控小螢幕切換；@0.5x 讓 pixi 回報原尺寸，切格/骨架 UV 不用改。手機解碼 147 MB。**換任何美術後要重跑 build_lite_textures.py**（守門會擋過期檔）；⑤Popup 的 backdrop-filter blur(30px) 與整頁 blur 進場在 Modals.svelte 關掉（只限本款），Buy 確認與重播卡也拿掉。`design/check_memory_budget.mjs` 已進 build。QA 殼 425×812 device=mobile 跑過 spin／押注清單／Game Info，無錯誤；未上真 iPhone。限制詞（cost）已拿掉。慢速伺服器（launch.json fang-slow）手機模式進場＋兩場買入 FG：無黑畫面／錯誤，貼圖 108 MB 持平、節點與 heap 回到開局水準，無洩漏。
- **2026-12-12 伯爵動作＋動作音效第三輪**：mascot-rig lib/acting.ts 新增 Fang 專屬 nailBuff（端詳指甲、在衣領擦三下、抬下巴得意）與 sniffAir（嗅三下聞到大蒜、舉手擋臉發抖），inject→natural_fix→smooth→guard_fix（nailBuff 縮到 90%），audit_rig 74 支 0；countPerformance 加臉與披風反應，待機/無聊袋子換進新動作；有 W 的中獎改從 vanity 袋（整領/擦指甲/敬月/指尖）。動作逐拍音效 src/game/countFoley.ts（拍手、敲擊、拍腿、踏腳、重踏、指尖撥弦、碰杯、擦衣、鞠躬鞋跟），跟著動作的對拍位移一起排程；被打斷的動作尚未響的擊點用 soundCountCancel 取消；重複擊點交替兩個 take＋±3% 音高。新音效 count_clap_1/2、knock、slap、step_1/2、stomp、tap、clink、rub 由 build_fang_audio_v3.py count_foley()（`--count-foley` 只重產這批）用 VCSL 拍手、Kenney 腳步/木頭/玻璃/布料做，木頭與腳步原本 1 kHz 以上幾乎沒聲音，已加高頻層＋PHONE_TARGET。CountActor 驚嚇類切換 .08–.12、愛面子/華爾茲 .24–.3。原骨架備份 design/source/fangCount_pre_vampire3_20261212.json。
- **2026-12-12 獎圖中獎三拍**：design/fang_win_beats.mjs 把 11 張中獎骨架的 itemBase 換成 PP 三拍（.15 蹲、.40 彈出最大、.80、1.20 漸小、1.60 回靜止；落在主遊戲八分音），起跳拉長落地壓扁、底部貼地、左右交替傾斜；單調三次曲線 30fps 烘焙（原本每 .1s 直線段）；低獎 65%、W/S 110%；各圖專屬小戲保留。build_fang_spine_wins.mjs 結尾會呼叫它；原骨架備份 design/source/fangWins_before_beats/。build 過，未上機。
- **2026-12-12 中獎不換圖**：中獎骨架（fangWins，分件另一版畫）和盤面靜態圖（fangPolished/h1–h4,w,s）不是同一張畫（大蒜表情、棺材光影、偏 5px），中獎一開始就像換圖。design/dump_rig_rest.mjs＋design/bake_static_from_rigs.py 用骨架靜止姿勢重產靜態圖（2x 超取樣，差距 ~10→~2/255，原圖在 design/source/static_before_rig_bake/）；FangSymbolWin 拿掉交叉淡化（骨架第一格整個接手、最後一格整個交回）。重建中獎骨架後要重跑這兩支。build 過，未上機。
- **2026-12-12 轉輪效果 v1（照噴漆猴）**：constants REEL_FX_V1_ON＋reelFxV1SpinOptions（啟動回拉、停輪時間表、落地過衝；Turbo 走 v1 的快表），一般/H&S 的停輪表再由 onTheBeat 放到 BGM 八分音（第一軸 = 260ms 後第一個八分音）；spinBreath.svelte.ts（盤面呼吸、鏡頭推近 3.5%/Turbo 2%）、BoardFrame 閃光、FangMoonSweep（斜灑月光束，不是噴漆猴的直粉紅光柱）、SplitBar spin 鈕按下下沉。build 過，未上機。
- **2026-12-12 音效對拍＋吸血鬼動作＋得分線＋介面 polish**：停輪改用引擎 reelStopSchedule 對 BGM 八分音（stateGame onTheBeat：間隔＝八分音、一格＝1/6 間隔、reveal 先 toGrid(1/3)）；伯爵動作重音表 countAccents.ts（design/count_accents.py 從骨架算、新動作手設），play() 延後最多一個八分音讓重音落拍，動作音效與語音同拍；新增 5 支吸血鬼動作 steeple/toastMoon/capeSwirl/draculaBow/waltz（mascot-rig lib/acting.ts GAME_ONLY，inject→natural_fix→smooth→guard_fix，audit_rig 72 支 0，順修 wave/cheer/fistPump/shock/waveBoth 右臂破圖），動作清單拿掉空氣吉他/機器人/親肌肉等通用動作，大獎跑分改華爾茲、結束改宮廷鞠躬；得分線改 FangMoonThread（月光銀絲＋流光＋月塵＋格後月光），共用 Blender 光束不再預載；Buy 選單加 ACTIVE 狀態、餘額不足說明、每卡 RTP/最高贏分、卡片依序進場；info 外框加章節高亮、閱讀進度線、底部淡出、焦點框、段落進場。build 通過，未上機（本機無假 RGS）。
