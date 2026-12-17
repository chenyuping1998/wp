# 1124F：圖騰逐格招牌動作接進遊戲（2026-11-24）

Stone 11-24 看過預覽影片，說「照這樣接進遊戲」。這一輪只把已經做好的逐格圖接上，不改圖。

## 已經有的

- **圖**：`static/assets/sprites/hairpinHeat/symbolFrames/<碼>_f2.webp … _f7.webp`。八個圖騰：H1 皮帽、H2 方向盤、H3 碼錶、H4 油罐、H5 火星塞、S 獎盃、VS 對決徽章、KILL 方格旗，各 6 張。
  - 第 1、8 張就是盤面上現在的圖騰圖，不另外出檔。
  - 處理過程在 `new-games/hairpin-heat/art/2026-11-23-symbol-frames/README.md`，匯出腳本 `export_game_frames.py`，量測在 `work/export_report.json`。
- **畫布**：
  - H1、H2、H3、S、VS、KILL 是 512（符號 384＋四邊各 64）＝`symbolFrameAct.ts` 現有的 `WIDE`。
  - **H4、H5 是 640**（四邊各 128）：油罐的蓋子會飛到符號框上方 117 px，火星塞的火花在下方 63 px。要新增一個畫布規格（例如 `BIG = { sx: 640/384, sy: 640/384, ax: 0.5, ay: 0.5 }`）。
- **會伸出符號框的**（第 2 件必查事項要管）：H4 往上 117 px、H5 往下 63 px、S 往上 43 px、H3 往下 30 px。
- **節奏**：Stone 看的預覽用 `holds: [5, 4, 5, 12, 6, 6]`（60 fps），最大那張是第 5 張（`peak: 3`），`tailMs: 0`。八個都先用這組。
- **引擎是 Bounty Blade 的，原樣都在**：`SymbolArt.svelte`、`SymbolSprite.svelte`（`LAND_FRAME_ACT`、`noteLandAct`）、`actor.ts`（`landActsRemainingMs`）、`winReplayClock.ts`。只是 `FRAME_ACTS` 是空的。
- **1123C 拿掉的部分**：`symbolIdleMotion.ts` 裡八個圖騰的待機招牌動作被換成只用程式動整張圖，沒有 `frames: true`。
  - H1 那行的註解還寫成「chequered-flag wreath」，是錯的，H1 是皮帽。
  - Bounty 的寫法在 `apps/BountyBlade/src/game/symbolIdleMotion.ts`（`drawn(...)`、`frames: true`），只讀不改。

## 要做的

1. **登記素材**：在素材清單登記 48 張，照 Bounty 的寫法（`apps/BountyBlade/src/game/assetsBounty.ts` 107 行起，鍵名像 `bbH1f2`；這款的鍵名首碼照這款現有的慣例）。
2. **`FRAME_ACTS`**：八個都填上：`keys`、上面那組 `holds`／`peak`／`tailMs`，H4、H5 用新的 640 畫布，其他用 `WIDE`。
3. **待機招牌動作改回逐格**：`symbolIdleMotion.ts` 的八個改成 `drawn(...)`、`frames: true`。
   - `actMs` 至少要等於 `frameActMs`。`pop`、`shake` 照 Bounty 同類的量級，不要更大。
   - 每個註解寫這款實際畫的動作：
     - H1：護目鏡彈下、耳蓋甩開。
     - H2：方向盤往左一扯、猛打到右。
     - H3：碼錶按下錶冠、錶殼彈跳、指針掃一圈。
     - H4：蓋子彈開、罐身歪倒、跳出一滴油。
     - H5：下端打出火花、往上彈。
     - S：獎盃被高高舉起、左右晃。
     - VS：紅車藍車輪流往前衝。
     - KILL：方格旗往右猛揮。
   - CAR、W、L1–L4 照舊用程式動作。
4. **落地與中獎**：`LAND_FRAME_ACT`（S、W、VS、KILL）和中獎動作，有圖的就會用到。確認 S、VS、KILL 落地時真的播逐格；W 沒有圖，照舊。
5. **陰影和描邊**：`SymbolArt` 的陰影、描邊是原圖的染色複本，播逐格時要用同一張圖（frame-animation.md：「陰影和描邊要跟著換」）。確認 640 畫布的那兩個也對。
6. **其他文件**：`design/INTERIM.md`、`symbolFrameAct.ts`、`symbolIdleMotion.ts` 裡寫「這款還沒有逐格圖」的註解，改成現況。

## 驗收（照 `wp/.claude/skills/game-reskin/references/frame-animation.md`「接進遊戲後必查的六件事」，每件寫結果）

1. **不被下一件事切掉**：用 `new-games/_symbol-frames-rollout/actlog.mjs`＋`summarize.py`（只記錄、不截圖）量：
   - 整場免費遊戲（`bonus`）；
   - 按住空白鍵連轉（`hold`）；
   - 中獎後靜置（`bonus --book=<小贏牌本>` 加 `--tail=40`）；
   - 沒中獎靜置（`hold --secs=3 --book=<沒中獎牌本>`）。
   - 每個動作第 2→7 張都要到齊。量到被切就照實寫是哪一種情況、幾次。
2. **伸出格子的部分不被盤面遮罩切平**：最上排的 H4（蓋子往上）、最下排的 H5（火花往下）、H3、S，桌機和直式各拍一張動作最大那格。
3. **換圖不閃**：第 1→2 張、第 7→8 張，不動的部位不能跳（匯出時已經用遊戲原圖像素）。放大看一次 H1、VS、KILL。
4. **大小**：逐格和盤面上的靜止圖同大小、同位置。分寬、高量，用兩個不動的部位量。
5. **短動作**：先分清楚是不是截圖造成的，用 `--passive=1` 再量一次。
6. **待機動作什麼時候開始**：只在沒有回合時開始、看得到開頭、趕得及在中獎線輪播下一輪前演完（`winReplay.nextShowAt`）。量法照 frame-animation.md 第 6 條。

另外要量：
- **桌機 1440×900 與直式 390×844**：各拍八個圖騰動作最大那格，在盤面上（`qa/1124f/`）。
- **輕重**：檔案總大小、估 GPU 記憶體。H4、S、VS、KILL 是無損：有損壓縮在不動部位、盤面大小下 p99 差 11–13 階，超過 10。H1、H2、H3、H5 是 webp q92。匯出時估：
  - 檔案約 3 MB；
  - GPU 約 56 MB：512² 的 36 張加 640² 的 12 張；
  - 這比 Pickle 的 36 MB 大，量到的實數照實寫。
- **`run_svelte_check`** 0 錯誤，console／網路 0 錯誤。

## 限制

- 不改圖（要改的話回報給主線，不要自己重出）；不碰 `apps/BountyBlade/`、`packages/`、`math-sdk/`、`upload/`、`design/ship.sh`；不 commit、不 push、不 `pnpm build`。
- 這台 Mac 8 GB：
  - dev server 用 `preview_start` 的 `hairpinheat-dev`，不要用 Bash 開；Browser 窗格不要停在遊戲頁。
  - 一次只開一個 headless Chrome；不同時跑別的吃記憶體的工作。
  - 做完把 dev server 和 headless Chrome 都關掉。
- **邊做邊記**：一開工就在 `HANDOFF.md` 開「1124F」一節，每做完一段就更新。截圖存 `new-games/hairpin-heat/qa/1124f/`。

## 回報

繁體中文、700 字內，要寫：
- 改了哪些檔；
- 六件事各自的結果（數字）；
- 有沒有被切的動作；
- 沒驗的項目。
