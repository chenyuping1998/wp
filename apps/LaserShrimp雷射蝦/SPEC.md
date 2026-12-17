# Laser Shrimp

角色、場景與獎圖採深海回收題材。2026-11-29 起前端改為 wp 標準架構（見文末「2026-11-29 改成 wp 標準架構」）；下面各節描述的玩法與數學不變，但提到的舊檔案（`src/game/laser-shrimp.js`、`sound.js`、`round.js` 等）已移到 `design/legacy-dom/` 或 math-sdk。

## 盤面與得分

- 六軸四列從左到右停輪。遊戲說明可展開查看 36 條固定線。每條線每軸取一格。
- 從最左軸起，同款獎圖或可替代它的 Wild 沿線連續至少三軸才得分。三至六軸分別採基礎點數的 1、2、4、8 倍。
- 每條線只加總參與得分的格子倍率。沒有倍率格時用 ×1。取套用倍率後得分最高的組合，再加總各條得分線。

## 雙槍與免費轉

- 一枚能源芯啟動雙槍，各打一發。兩枚以上再追加一發回波，打回首發的目標。首兩次目標可以同格。能源芯和訊標用來觸發功能，射擊目標為普通獎圖、已充能獎圖與 Wild。
- 首擊保留獎圖並加 ×2，同格第二擊轉為 ×4 Wild，再擊可升到 ×8、×16，上限 ×16。普通局的格子倍率在下一轉重置。
- 四枚訊標開啟唯一一種免費遊戲，共七轉。每轉至少兩發，兩枚以上能源芯時追加回波。第二擊形成的 Wild 鎖至該模式結束，最多三格。鎖格保留座標與倍率，其他格照常轉動，鎖格仍可受擊升級。
- 免費轉內跨轉累計訊標，每滿三枚消耗三枚並加兩轉，保留餘數。最後一轉先處理加轉，再決定是否顯示整輪結算。

本機點數試玩的首轉固定展示同一個貝殼先受擊變 ×2，第二擊轉成 ×4 Wild，補齊一條能量晶簇連線。六格基礎分為 30 × 8，加上 ×4 後得 960 點。這一轉也會進入免費遊戲。後續每局依數學模型產生。

## 數學

- 每 100 點換算為 1×。晶簇、線圈、貝殼、膠囊、珊瑚的三連底分依序為 30、20、20、10、10。單局含所有免費轉最高 2,000,000 點（20,000×），達上限即結算。
- 一般盤局能源芯每格 6.8%。訊標在主局每格 3.165%，未鎖格的免費轉每格 2.2%。其餘機率均分給五種普通獎圖，Wild 由雷射產生。
- 標準 1×、Signal Boost 5× 與 Signal Surge 10× 都由四枚訊標開啟七次免費轉。兩種激活提高主局訊標率。Deep Salvage 200× 與 Overdrive 300× 保證開出免費遊戲，分別從 12、16 轉開始。買入後前三次免費轉會優先找一個未鎖普通獎圖，兩發瞄準同一格。
- 五種付費模式的免費轉和續局都歸入同一局回放與派彩。最高獎以獨立回放組定權，派彩按連線、雷射、鎖格和續局規則逐轉加總。首轉展示獨立於模擬樣本。數值、重建回放權重和驗證方式見 [數學規格](math/README.md)。

輪盤結果、命中清單、鎖格、倍率與結算由 `src/game/round.js` 產生。前端先播停輪，再播抬臂、蓄能、後座與受擊彈跳。彈跳頂點換上倍率或 Wild，所有光束播放完才亮得分線。

## 美術風格

以定案的螳螂蝦機師為角色參考。風格圖在 `design/美術風格圖/laser-shrimp-style-v1.png`，由內建 ImageGen 製作。提詞重點為海底回收站、橘紅角色、青銅雙槍、冷青光束、琥珀電弧、粗深色輪廓、色塊陰影與局部半色調，構圖聚焦在晶體受擊離座的瞬間。

遊戲使用英文標誌、八款獎圖、黃銅角扣盤框、青綠回收站、紫藍深海艙、分件雙槍蝦、控制台與按鈕面板。Salvage、Free Spins 和 Total Salvage 各有徽章。Field Guide 內可看獎圖及固定線。原圖與 ImageGen 提詞存於 `design/source/game-art/`。以 `python design/export_game_art.py` 輸出遊戲用 WebP 和獎圖編輯器貼圖。

### 動畫原始檔

- Claude Spine 編輯器開啟 `design/source/motion/spine/` 裡一份獎圖 JSON 和 `images/` 內同名 PNG，即可編輯 `settle` 停輪動作和 `hit` 受擊動作。停輪的接觸光由 `reel_contact` 標記，受擊的倍率揭曉及落地分別由 `multiplier_reveal` 與 `surface_contact` 標記。存回同名 JSON 後，執行 `node design/bake_symbol_spine.mjs` 把改動轉成遊戲會讀的動作取樣。
- Blender 的壓力環、碎光與接觸星芒可在 `design/source/motion/pressure-burst.blend` 調整。開啟已修改的場景，在 Blender 執行 `design/build_pressure_burst.py` 並帶 `-- --render-existing` 重出 12 格透明圖集，再執行遊戲美術匯出。遊戲按 24 fps 由命中幀開始播放。
- `wild-overload.blend` 是同格第二擊轉 Wild 時的 18 格金色爆發，按 30 fps 播放。用同一支 Blender 腳本帶 `-- --render-existing --wild-burst` 重出圖集。獎圖的換形使用 Wild 骨架的 `convert` 動作，與金光及放大的 ×4 同時起播。
- Field Guide 的 Symbols 可逐款試播 `hit` 與材質特效。能源芯和訊標可從這裡檢查各自的受擊動畫。

各軸停下時，四格由上至下錯開 12 ms 播放各獎圖的停輪動作。晶簇向上彈起再煞停，線圈旋擺後逐次減幅，貝殼先壓扁再張開，膠囊翻起後單側觸底，珊瑚從根部來回甩動，能源芯雙脈衝，訊標連點兩下。鎖定的 Wild 在原處收放。停輪接觸光貼著格底消散。無雷射局播完整長度，零分盤在最後一格收穩後短停再顯示結果。射擊局加快同一組動作，等獎圖落穩才亮起瞄準框。首擊和第二擊在受擊頂點依序揭曉 ×2 和 ×4 Wild。

晶簇、貝殼、膠囊和訊標有 `reel_seat` 事件，二次觸底時補一圈短波紋。倍率飛字從受擊獎圖的彈跳頂點飛出，短停後循弧線收回同格角標。轉成 ×4 Wild 時，兩圈金色壓力波從換形瞬間的頂點先後推出，碎光向外散開。

接觸光退下後，受擊獎圖各自帶出跟隨彈跳位置的碎片、電弧、氣泡或枝狀拖尾。同格第二擊時，自彈跳頂點前約兩百毫秒開始壓縮獎圖。換形瞬間原圖沿四個切面散開，Wild 在同一位置現身，×4 隨後放大。吸壓、爆開、餘震與落格各有短音，落格時暖金色邊框朝外回彈。

### 人物呼吸

待機呼吸每 4.9 秒一輪。胸口先撐開，肩膀帶動雙手與雙槍上提，頭部稍後跟上。吸滿短停後慢慢吐氣，重心隨著屈膝和兩腳交替提跟移動。抬槍時從當下呼吸姿勢過渡到雙腳踩穩的姿勢，開火時膝蓋承接後座，收槍後平順回到原呼吸相位。瞄準換算同時包含呼吸和後座的變換。

左右手各自從肩、肘、腕擺動。吸氣時前手提起，另一手稍晚跟上。吐氣時手肘回落，兩膝沿各自腳踝的支點微彎。胸口以腰帶上緣為支點張合，腰腹、腰帶和腰側氣瓶共用一層原圖。上下接縫落在衣料範圍。呼吸相位在抬槍時暫停，等雙手收穩再回到原相位。背包由完整的深青色氣瓶外殼、原角色的黃銅接頭與呼吸管組成，放在肩甲和手臂的後方並隨上身移動。

蓄能前半先偏頭看向目標並瞇眼，抬槍由上臂帶動，前臂稍後跟上。光束收短後，持槍手從實際射擊姿勢依序放低肩、肘、腕，角色視線留在目標。轉成 Wild 時加上較重的後座、明顯抬頭和一次眨眼，副手等獎圖落地才鬆開。

## 讀取頁與音效

讀取頁用深色全幕、置中 Laser Shrimp 字標與淡出進場。進度依首局和免費轉素材解碼更新，最低顯示 1.6 秒。縮短動態模式直接切換，載入異常時設有退場期限。

遊戲由 `src/game/sound.js` 按畫面事件播放取樣。六軸各有獨立的金屬停輪聲，雙槍與 Wild 分別用推進聲、木金屬敲擊及玻璃裂響編排。跳分大獎從起算到定格有獨立循環音軌。主局與免費轉採不同編曲，切場交叉淡化。音效與音樂是分開的控制項。

### 前案評審回饋對照

- Bananeon 的「Bad sound design」紀錄另外指出停輪變速、大獎缺少跑分床、載入多餘範本音檔。《雷射蝦》以 20 個 CC0 原始取樣重新編排，將 91 段短音收在同一音檔。主局先載入常用音效及配樂，再預載免費轉及跑分循環。採樣來源與雜湊記錄在 [LICENSES.json](design/source/laser_audio/LICENSES.json)，從本案執行 `python design/build_sampled_audio.py` 可重建。 [Bananeon 評審紀錄](../GoBananeon霓虹/design/BANANEON_AUDIO_V3_REQUIREMENTS.md)
- TurfWar 的退件紀錄包含動作、素材和下注列。本案讓得分獎圖隨線頭逐格提亮並回彈，讓 ×4 Wild 換形與得分線分拍。窄螢幕模式鈕高度採 44 px。Stake 入口按伺服器注額、幣別和遊戲事件播放，並顯示錢包餘額。本機試玩以點數顯示。 [TurfWar 交接紀錄](../TurfWar/HANDOFF.md)

### 第四版操作列與前端格式（已被 2026-11-29 改版取代）

- 採用《磁脈衝》的 SvelteKit 靜態入口和 Vite 共用設定。`routes/+layout.svelte` 設定遊戲 context 並安裝 `components/Game.svelte`。Stake 牌局仍由原有事件播放器處理，`EnableGameActor.svelte` 把 Stake 的注額、餘額、派彩和動作同步到共用 UI。
- 操作列掛載工作區第四版 `SplitBar`。左下選單提供玩法說明、賠表與聲音設定，買入鈕使用本案的潛水訊標圖案。盤框改為雙側鎖扣、金屬外框和內嵌聲納燈。
- 以 1408 × 632、1760 × 790、960 × 500、390 × 844、320 × 667 的遊戲視窗驗收邊界。桌機透過第四版按鈕開選單、調整注額和送出模擬 Stake 下注，直式版透過第四版回放按鈕完整播放同格 ×4 Wild。

逐欄停輪由拉伸、壓縮、回彈三拍落位。射擊局第 4 軸約 2.67 秒落定，第 6 軸落定後才蓄能，首發約 3.78 秒，後續發射起點至少間隔 2.20 秒。光束從當前炮口起飛，前鋒抵達目標格才出星芒、順勢散開的碎光及水波圈。獎圖受擊後順著射向傾斜彈起，抵達頂點時揭曉倍率。若轉為 Wild，原獎圖擴散淡出，Wild 從同一位置亮相。獎圖回到格內時在底部蕩開短波紋。倍率採 Titan One 粗描邊字，首發為青綠色、Wild 為琥珀金，在空中定拍，再沿弧線縮入右上角並亮一下。

開火時，槍管反光和鏡口亮芯先出現。橢圓光環與短火花沿實際槍管方向飛出，光束由細亮芯、漸層外暈和向前流動的光紋組成，前鋒接觸目標格才出命中特效。轉成 Wild 的第二發加一圈琥珀色槍口壓力環。

### 結算與免費遊戲入場

- 最後一發與倍率飛字播完後先亮得分線，掃到每條代表線終點時播短音。普通獎卡逐拍跳分，最後的數字飛入操作台，抵達時同步更新本局與累計點數、發聲並帶動角色點頭。
- 大獎按 600、1,500、3,000 點的既有門檻顯示 Big、Super、Mega。大獎入場先壓暗盤面，走數到下一門檻才換標題、抬高槍位並換重音。剛好等於門檻也保留定拍，之後再把最終分數送進操作台。
- 免費遊戲在本局點數入表後開始。四枚訊標依序亮起並向盤心送光，紫色掃光過盤時切換到 Deep Salvage、亮出七次免費轉並播開場音。角色用單槍上舉回應入場提示，收卡後開放下一轉。已鎖定的 Wild 保持在原格。縮短動態模式直接顯示最後的獎級與免費轉數。

<details>
<summary>ImageGen 原始提詞</summary>

```text
Create one polished widescreen 16:9 art-direction keyframe for the original deep-sea arcade game Laser Shrimp. The supplied PNG is the approved CHARACTER IDENTITY reference. Preserve the exact recognizable coral-orange mantis shrimp captain, tall short-stalk amber eyes, curved antenna, asymmetrical yellow cap, navy scarf, teal pressure suit with yellow armor and oversized yellow flippers. Show him on the left in a new grounded recoil pose, gripping a pair of compact turquoise-and-brass retro ray pistols with clearly articulated elbows, wrists and claw grips. One pistol fires a razor-thin white-cyan beam with a cold aqua halo across to the right. Show the instant it strikes an angular tidal crystal mounted on one industrial salvage socket. At the impact, the crystal briefly lifts from its socket, surrounded by a white starburst, a turquoise shock ring, and a few sharp amber electricity sparks. In the lower right, include two small, separate matching salvage artifacts, a glossy gold shell and a vibrant pink branch of coral for palette and shape reference. Set it in a readable deep-ocean trench station, shipyard pipes, scalloped rock silhouettes and lilac coral behind. Teal and midnight ink background, bright orange and lemon character, sea-glass aqua and gold highlights. Punchy vintage nautical adventure comic, clean thick navy contours, bold angular cel-shading, restrained halftone on shadows, readable silhouettes, traditional illustrator's finish. Maintain a clear hero silhouette, luminous midtones and strong focal hierarchy. Viewable full-bleed key art for art direction. No lettering, no logo, no mock browser UI, no settings, no complete game board, no borders, no photorealism.
```

</details>

## 2026-11-24 音效、演出與人物優化

- **競品實玩（Raygun Riot）。** 設定裡音樂、音效分兩條；大獎時盤面壓暗、數字累加，依序看到 Big、Super、Mega。原作音色沒有核對過，下列聲音全是本案原創合成。
- **配樂。** `sound.js` 用即時合成跑四小節循環，主遊戲 104 BPM、免費遊戲 118 BPM，後者換和弦，琶音也更密。底鼓、貝斯、方波琶音和隔拍 hi-hat 之外，加一聲聲納 ping。蓄能和發射時音樂降到 42%，大獎降到 38%，結束後回升。音樂另有獨立開關，音效開關仍是總開關。
- **音效。** 發射改成復古光槍音：方波從 2.6 kHz 掃到 175 Hz 並快速顫動，底下保留原本的低頻擊點。倍率依 ×2、×4、×8、×16 沿大三和弦往上爬，Wild 也照階升調。訊標每落一枚，鐘聲就升一階，第四枚加高頻閃音。大獎每升一級播一記和弦重音，走數時的滴答聲跟著進度升調。
- **畫面與音效對點。** 每欄停輪先有機械扣聲，代表格的接觸波紋出現時再切入獎圖材質聲。有訊標時以訊標為代表格，金光和鐘聲從實際觸底開始。瞄準吸光收束時播鎖定音，受擊回落與倍率落入角標有各自的短音。×4 Wild 的低頻餘震與第二圈壓力波同拍。零分且沒有轉場時，盤底燈短暫回落，搭配一聲低沉的收尾。
- **大獎分級。** 600、1500、3000 點分別對應 Big、Super、Mega，是本案設定。盤面壓暗後，卡片邊走數邊升級，每次換級都重新跳出卡片並換字色。走數時間依級數為 1.5、2.65、3.8 秒，跑完才更新底欄。
- **訊標落地。** 停輪時訊標格亮一圈琥珀色光。
- **人物。** 開轉時先下蹲並朝盤面點一下頭。待機每 9 到 15 秒低頭看一次盤面。小獎點頭。大獎和免費遊戲觸發時雙槍往斜上方舉起，先躍起，接著在走數時隨拍輕彈，結束後回到呼吸。舉槍沿用射擊的骨架換算，近側瞄準角 −36°，遠側 −46°。
- **未驗收。** 只確認 build 和 `round.test.js` 通過，沒有開實機看。舉槍姿勢的肩肘接縫、直式裁切和配樂音量都要上機確認。


## 2026-11-24 讀取頁、三格說明與背景動態

- **競品實玩（Raygun Riot）。** 黑底轉圈之後，進入完整的場景啟動畫面：字標在上方中央、周圍有軌道環，右側是大圓鈕。按下後字標縮進左上角。競品沒有三格玩法卡。詳見 [研究筆記](../../../archive/research/raygun-riot/實玩拆解與雷射蝦規格草案.md)。
- **讀取頁。** 結構寫在 `src/app.html`，樣式在 `static/assets/boot.css`。背景用完整的回收站場景；遊戲背景掛載後直接疊在下面，所以讀取時場景也在動。字標配兩圈聲納軌道和一顆 ping，船長海報站在左側甲板。讀取進度用能源芯造型的轉盤，標示 CHARGING BLASTERS。
- **三格說明。** 讀取完成後，三張卡依序跳出：TWIN BLASTERS、OVERCHARGE、FREE SPINS。卡框沿用遊戲內的三種面板，每張卡各有一段 6 秒循環的示範動畫。免費轉數和倍率上限從 `round.js` 讀取。右側是大圓鈕，底部提示 PRESS ANYWHERE TO CONTINUE，文字全用英文。
- **進場。** 點任何地方、按 Space 或 Enter 都會進場：讀取頁的字標沿弧線飛進左上角的遊戲字標，遊戲淡入，同時解鎖音效並播一聲光槍音。
- **背景動態。** 圖層位置照原畫實測的光源換算成百分比，放進和背景 cover 裁切相同的框裡。
  - 主遊戲：四道會擺動的海面光束、七盞燈和三扇船窗閃爍、兩群魚游過、四條氣泡柱，甲板上有水光紋。
  - 免費遊戲：舷窗呼吸、青色燈條依序流動、穹頂光束、三條氣泡柱、地板水光紋。
  - 系統減少動態時全部關閉。
- **左上字標。** 平常靜止，每 8 秒掃過一道光並輕微上抬。保留一圈慢慢轉的軌道環；大獎期間跟著拍子彈跳。
- **驗收。** build 和 `round.test.js` 通過，沒有開實機看。

## 2026-11-29 改成 wp 標準架構

- **底款**：外殼（SvelteKit 入口、context、actor、mock RGS、i18n、購買／啟用選單、Game Info、贏分牌、免費遊戲開場／結算）從《磁脈衝》複製；旋轉盤面、雙層繪製（得分圖在暗幕上方）與 SplitBar 從 Volt Monster 移植。下注列是第四版 SplitBar，買入方塊圖示是光槍剪影（`src/game/buyIcon.ts`）。
- **RGS**：改走共用 `Authenticate`／`rgs-requests`／`utils-xstate` 流程，Stake Engine 實際下注、餘額、續玩與重播都由共用套件處理。舊版沒有接 RGS，這是之前上傳後讀不起來的主因。
- **數學**：搬到 `math-sdk/games/LaserShrimp雷射蝦`，純數學模組在其 `game/`。books 改成標準事件：`reveal`（含上下各一列 padding，鎖定 Wild 以 `{name:"W",multiplier,locked}` 出現）、`laserShots`、`winInfo`、`setWin`、`setTotalWin`、`wincap`、`freeSpinTrigger`、`updateFreeSpin`、`beaconCollect`、`freeSpinRetrigger`、`freeSpinEnd`、`finalWin`。位置採 padded 盤（可見列 1..4）。`verify.mjs` 從 reveal 與射擊目標重算每轉，再要求整串事件與重算結果完全相同。
- **同步**：`pnpm math:build` → `pnpm math:verify` → `pnpm math:sync`（寫 `src/game/config.ts` 與 `src/dev/mathBooks.json`）。
- **前端元件**：`Board`（旋轉盤、WinScrim 暗幕、CellBadges 倍率牌與鎖格框、WinLines 細線＋柔光）、`Shrimp`＋`game/shrimpRig.svelte.ts`（人物與兩把槍的瞄準、後座）、`Lasers`（鎖定→蓄能→光束→命中、壓力爆圖集、轉 Wild 金色爆發）、`FreeSpinCounter`（轉數＋三格訊標槽）、`Background`（回收場／深海艙淡入）、`TransitionAnimation`（潛入／浮出水牆）、`LoadingScreen`（舊版 Raygun 式讀取頁原樣搬入，樣式在 `static/assets/boot.css`）。音效引擎沿用舊版取樣（`game/laserSound.js`＋`audio-cues.generated.json`）。
- **人物是暫定組法**：整張 brine-captain 加兩把握槍手（`pistol-assembly`）蓋在拳頭與腰間螯上，槍管會轉向目標。舊版用 clip-path 拆身體＋獨立手臂，尚未移植成 pixi 分件；接縫與手部要上機檢查後再決定拆件。
- **守門**：`pnpm build` 先跑 `design/check_assets.mjs`（認得 `art()` 寫法）、`check_undefined_refs.mjs`、`check_social_words.mjs`。
- 舊版完整程式留在 `design/legacy-dom/` 供參考，不參與建置。

## 2026-11-30 動畫移植

- `design/bake_symbol_spine.mjs` 從八款骨架輸出 Pixi 使用的 `symbol-hit.generated.json`。停輪、受擊、換形和得分回應都用同一套取樣。零分盤的卡榫與二次觸底由獎圖動畫事件決定。
- 雙槍蝦重新接入分件手臂、氣瓶、腰帶、膝蓋和腳掌。角色渲染與光束共用同一組肩、肘、手腕和炮口座標。瞄準凍結呼吸相位，等收槍後繼續該相位。
- 射擊先確認命中，再推進獎圖彈跳。原圖與 ×2 保留到聚能結束。換形和 Blender 爆發同時觸發，×4 依序亮相、落地和收回牌面上方。實際格子結果來自 `laserShots` 的資料。
- 得分線依序亮起，掃過格子時播放該獎圖的回應。得分和免費轉總分飛往第四版操作列。載入頁標誌沿弧線飛到遊戲位置。免費轉入場由訊標聚光接水牆，退出時水牆遮住換場並切回原配樂。
