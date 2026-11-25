# Static Shift 側邊人物大獎反應改逐格（2026-11-19）

Stone：「Static的右邊人物也改成逐格影片」，途中補一句「原本舉手有點不合理角度 你要注意 用你自己的動作」。

## 分工（照 Bounty Blade 側邊角色）

- 骨架（Spine 4.3，`static/assets/castSpine43/`）留著做：待機、待機小動作、小獎點頭、指盤面、聳肩。
- 逐格取代大獎三段 `win_big → win_big_loop → win_big_end`（`src/components/Mascot.svelte` 的 `bigWinStart`／結束）。
- 不照抄骨架的手勢（骨架是摘耳機／麥克風舉過頭，前臂轉到頭上角度不自然）。新動作：
  - DJ：雙拳「Yes!」——蓄力（雙拳收在肚子前）→ 雙拳舉起成 V → 大獎計數時 5、6 張輪流（拳頭往下一頓）→ 放下。耳機一直戴著。
  - 主持人：麥克風在嘴前大喊，空著的手（畫面左、原本叉腰那隻）舉拳歡呼 → 5、6 張輪流 → 手回到腰。
- 兩位在遊戲裡都**不鏡像**（盤面在左，臉朝左，和靜止圖一樣）。

## 生圖單（第一輪：8 張關鍵格）

`build_order.py` 產生 `ref-*.png`、`k1`–`k8` 提示詞、`MESSAGE_to_codex.txt`。一張圖兩格，每項 a／b 兩張候選。
參考圖是遊戲現用的靜止圖（`cast_v3_加粗_20261110/拆層/<who>/assembled.png` 疊品紅）。

## 收圖後

1. 先看：同一張臉、成年、關節角度自然（手腕不後折、手接在前臂末端、手肘不反折、不成球）、排線有沒有每張亂跳、主持人衣服沒有被拉高。
2. 切格對位：`frame_anim.py split ... --anchor base_mid`，畫布要放大（`--canvas 1700x1000 --ground 960 --ax 850` 之類，坑 10）。
3. 第 1、8 張用骨架自己的靜止圖（坑 11）；比例用頭寬比，不用身高（舉手會變高）。
4. 補 7 張中間格（`pairs` → 生圖 → `cut`），湊 15 張。
5. 並排影片（骨架現況｜逐格），遊戲實際大小、牆色底，給 Stone 看。
6. 點頭後才移植程式：`wp-bounty/apps/BountyBlade/src/game/castBigTimeline.ts`＋`CastSpine.svelte` 的逐格疊層 → 這裡的 `CastFigure43.svelte`／`Mascot.svelte`；循環段用 5↔中間格↔6；直式的遮罩（`clipY`）也要套到逐格圖；量範圍時把逐格的高度算進去（house-rules B13 不可讓角色變小）。

## 11-19 晚 收第一輪

- 16 張全收，選 a 組（兩位）。比例一致（腳寬差 1–2%）；骨架靜止圖縮放 DJ 0.636、主持人 0.622 當第 1／8 張。
- 修了共用 `frame_anim.py` 去背會吃掉紫紅褲子的問題；`color_match.py` 把各張褲色、膚色拉回靜止圖。
- `build_keys.py` → `frames/<who>/`、`review/keys8.mp4`（8 張粗剪，遊戲大小、牆色底）、`review/keys8_<who>.jpg`。
- 第二輪中間格單：`inb/`（14 張，`MESSAGE_to_codex.txt`）。收圖後：`cp inb/pairs_dj.json inb/pairs.json && frame_anim.py cut inb`（主持人同樣），注意 cut 寫進 `frames/<who>/m_*.png`，再跑 color_match 同一套。

## 11-19 深夜 收第二輪（中間格）

- 14 張全收（22:24–22:31）。`build_15.py`：cut（每張中間格兩邊鄰格算出的比例一致，差 <0.2%）→ 校色 → `review/big15.mp4`、`strip15_<who>.jpg`。
- 髮絲縫裡的亮洋紅沒碰到純洋紅底、被留下（最多 218 px／張）→ `frame_anim.py` 的 `key()` 把亮洋紅（min(r,b)−g>110、r>180、b>160）也當背景，重跑 split＋build_keys＋build_15 後每張 ≤8 px。紫紅褲子不受影響。
- 節奏（60 fps）：進場 rest4 m4 f2 9 m3 f3 3 m2 f4 10 m4 f5 16；mega+ 循環 m56 4 f6 8 m56 4 f5 12；收 m56 3 f6 4 m67 4 f7 7 m7r 5 → 一般大獎 1.8 s。
- 等 Stone 看影片點頭才移植程式。

## 11-19 深夜 接進遊戲（Stone「接進遊戲 上傳發布」）

- 圖集：`frame_anim.py atlas frames/<who> --action ss_<who>_win_big --scale 0.75` → `static/assets/castSpine43/<who>/ss_<who>_win_big.{json,webp}`（DJ 759 KB／GPU 16 MB、主持人 715 KB／10.7 MB）。格名帶角色名：第一版兩張都叫 `win_big_00…`，Pixi 快取互蓋（主控台 `[Cache] already has key`）。
- 程式：`src/game/castBigWin.ts`（節奏、單位、錨點）、`castSpine43.ts`（`useBigWin`；`play('win_big'…)`／`win_big_loop`／`win_big_end` 換成逐格，名字不變所以 `Mascot.svelte` 的呼叫不用改；先用骨架 0.2 s 混回 idle 再換第 0 張；循環在前半段被叫停就直接接收尾）、`CastFigure43.svelte`（圖集到了就交給角色；`castBigReach`）、`Mascot.svelte`（範圍合併逐格圖，實測都在骨架範圍內，大小不變）。開發版 `window.__ssCast` 掛鉤給無頭錄影用。
- 對位：`qa/fit_check.*`（停 ticker，同一刻骨架 idle t=0 對第 0 張）→ DJ 單位 ×0.993、錨點 (11.3, 5)；主持人錨點 (−0.7, 3)。最佳位移都是 (0,0)，剪影重疊 97–98%（剩下是畫本身的線）。
- 錄影 `qa/film_cast.mjs`（證據 `qa/out/`）：1920×1080 mega（15855：進場→循環→收）、big（20916：一次）、390×844 直式 mega（盤面上緣遮罩正常）、免費遊戲主持人（book 1：一般一次＋mega 循環、從循環前半段接收尾）。每張停的時間符合設定。

- 重切本款的圖一律加 `FRAME_ANIM_KEY=costume`（frame_anim.py 的新去背改成要開這個才啟用，預設維持舊行為）。
