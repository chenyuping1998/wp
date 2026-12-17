---
name: frame-animation
description: >-
  逐格動畫／逐格影片手法 — the frame-by-frame (cel) method behind Bounty Blade, Hairpin Heat, Sumo Monkey, Pickle Panic,
  Static Shift, Tunnel Teller, Hypno Monkey, Delft Tulips and Loot Knight: generated key drawings on a magenta sheet, cut
  and aligned with frame_anim.py, in-betweens drawn by image edit, played in the game as a spritesheet atlas on a hold
  table (frames at 60 fps per drawing) with white flash / shake / hit-stop added by code. Use it whenever the user says
  逐格、逐格影片、逐格動畫、手繪逐格、frame-by-frame、cel animation、停格表、中間格、補間、關鍵格、key poses、in-between、
  圖騰逐格／獎圖逐格、角色大反應逐格、對決逐格、symbol frame act, or asks to make a character, symbol, car or feature
  move "像相撲猴／Bounty／Hairpin 那樣", to fix a stiff or jumping drawn animation, to write an animation brief for
  drawn frames, or to replace a Spine / mesh move with drawings. Covers deciding frames vs rig, ordering the drawings,
  the cut / in-between / atlas pipeline, hold tables that were approved, the game-side playback code to copy, the
  29 pitfalls that already happened, and the pixel-art variant. Pairs with character-pipeline (rig route) and
  slot-motion-recipes (what a move should do).
---

# 逐格動畫（逐格影片手法）

遊戲裡**不播影片**。「逐格影片」指的是：一張張手繪（生圖）畫格做成 pixi spritesheet 圖集，照**停格表**（每張畫停幾個 60 fps 格）播放；白閃、震動、定格、殘影、位移都由程式加。影片（mp4）只拿來給 Stone 驗收。

完整方法與 29 條踩過的坑在 [references/frame-animation.md](references/frame-animation.md)。動手前一定要讀，尤其是「已知的坑」那一節。遊戲端怎麼接、各款的範本程式在 [references/game-side.md](references/game-side.md)。像素風的改法在 [references/pixel-art.md](references/pixel-art.md)。

## 1. 先決定：逐格還是骨架

| 東西 | 用逐格 | 張數 | 不用逐格 |
|---|---|---|---|
| 人物整輪大動作（對決出刀、倒下、連擲） | ✅ Stone：「我要很順」 | **15 張**（8 關鍵＋7 中間） | — |
| 側邊角色大反應（大獎、驚嚇、歡呼） | ✅ 骨架照跑、畫面換手繪（Tunnel Teller 接法） | 8–16 張，頭尾＝骨架靜止圖 | 待機呼吸留骨架 |
| 獎圖／圖騰招牌動作（落地、中獎） | ✅ house-rules C1b：每款大圖騰＋feature 圖騰各一個 | **8 張**（第 1、8 張＝現有圖，只畫 2–7） | 待機循環（慢循環線會抖）、小圖騰 |
| 小物件（盤面 130–180 px 的車） | ✅ 但要畫**誇張**擠壓拉伸 | 8 張起步、可用 `sequence` 重播 | 整體位移（交給程式） |
| 剛體擺動零件（穗子、吊繩、緞帶） | ✗ | — | 切零件、程式繞支點擺 |

不要拿生成影片代替（人會變臉、時長難控），也不要拿光流／程式補間做中間格（會雙重曝光）。

## 2. 流程（細節照 references/frame-animation.md 第 1–9 步）

1. **動作設計**：一個主動作。蓄力（反方向）→ 最大（高點，程式在這張加 pop／白閃）→ 過衝 → 落定。人像只動頭和表情。
2. **關鍵格生圖**：一張 1792×1024、#ff00ff 底、4 格；同一人物、同比例、同一條地面線。寫清楚每格的寬度預算（四欄每格約 418 px）。寬的物件改 2×2。
3. **切格對位**：`scripts/frame_anim.py split`；錨點用不動的部位（原地 `base_mid`、往右衝 `back_left`）。用同一部位比例，不用身高。
4. **補中間格**：`pairs` 做「左右原圖、中間留空」的編輯輸入，七張一次發；收回用 `cut`（比例用重畫後的兩鄰格算）。
5. **看洋蔥皮**：`strip --onion`，腳有沒有跳、間距是否平均、中間格有沒有「超前」。
6. **停格表**：一拍二為底、不平均：起勢慢、出手快、落定停住。常數寫進 timeline 檔，依圖集**實際張數**選表，不要寫死。
7. **程式效果**：出手前白閃 2 格（同時遮切換）、刀光／殘影 16 格淡出、落定過衝 3 格、命中定格 0.14 s（turbo 0.10）、鏡頭跟 75%。
8. **出圖集**：`atlas`，一個動作一張 2048 寬 webp＋pixi JSON，每格帶錨點。印出下載與 GPU 量。
9. **驗收**：遊戲內用手動時鐘每 1/60 秒抓一格，量頭頂高度、換圖時不動部位、每張實際停的格數；actlog 量動作有沒有被下一手切掉。

獎圖逐格（第 1、8 張＝原圖、不動部位用原圖像素）用 `scripts/symbol_frames.py`，每款寫一個小 `process.py` 呼叫它（見 references 「圖騰也可以用」）。

## 3. 一定要守的規則（每條都出過事）

- **頭尾接回靜止姿勢**：骨架↔手繪切換那張要對到骨架的靜止圖，**連頭頂高度**都要對（每格跳 ≤ 4 px，1920）。道具要先收好再回站姿。
- **動作不能被下一件事切掉**：落地／中獎動作約 0.5 s，免費遊戲下一手、按住空白鍵、收集演出都會在 0.2–0.3 s 切掉它。`actsRemainingMs()` 等待；待機招牌動作只在 `isIdle()`、看得到開頭、趕得及在中獎線輪播（`winReplay.nextShowAt`）之前才開始。
- **動作伸出格子**：播放時搬到不遮罩層（`frameActLive`），陰影另外截在盤框內（`ActShadowClip`）。
- **疊回原圖的殘影**：只有「這張＝靜止張」的像素用遊戲圖；顏色漂移先對色票（`match_main_colours`／Lab 直方圖）。
- **洋紅去背**：角色穿紫紅／紫時從第一次切格就開 `FRAME_ANIM_KEY=costume`；每張數洋紅殘留，深淺底各看一次。
- **小物件要誇張**：不要寫「每張一小步」，縮到遊戲大小相鄰兩張要一眼看得出不同。
- **不要寫死張數**：中間格晚到時先用 8 張版，圖到了重出圖集自動變 15 張。

## 4. 範本在哪（遠端分支，2026-12-04 盤點）

| 要做的 | 看這款 | 分支 |
|---|---|---|
| 人物對決 15 張＋白閃＋鏡頭跟隨 | BountyBlade `duelTimeline.ts`、`volleyTimeline.ts` | `origin/bounty-blade` |
| 側邊角色大反應（`sequence`、低動作版、`peakS`） | HairpinHeat／BountyBlade `castBigTimeline.ts` | `origin/bounty-blade` |
| 小物件起步＋行駛循環 | HairpinHeat `carTimeline.ts` | `origin/bounty-blade` |
| 圖騰招牌動作＋等待保護 | HairpinHeat／PicklePanic `symbolFrameAct.ts`、`frameActLive.svelte.ts` | `origin/bounty-blade`、`origin/go-banandit` |
| 停格表依張數選、中間格切分、長停呼吸、分段歡呼 | SumoMonkey `sumoFrameTimeline.ts` | `origin/go-banandit` |
| 骨架照跑、畫面換手繪 | TunnelTeller `castDrawn.ts`＋`castDrawnData.ts` | `origin/go-banandit` |
| 有框卡片只換主體層 | StaticShift `design/圖騰逐格_20261119/` | `origin/go-banandit` |
| 像素風全逐格（新款） | LootKnight 需求單 | 主 wp `apps/LootKnight像素地城`、`E:\stake\proposals\LootKnight像素地城` |

讀遠端分支的檔：`git show origin/<branch>:apps/<App>/src/game/<file>`（Git Bash 先 `export MSYS_NO_PATHCONV=1`）。新的逐格做法出現時，把坑補進 references/frame-animation.md 的「已知的坑」，範本補進上表。

## 5. 這台電腦上的跑法

- Python：系統的 `python`（Python 3.12，有 numpy、scipy、Pillow、opencv）。文件裡的 `/Applications/anaconda3/bin/python3` 是 Stone 的 Mac。
- `python E:/stake/wp/.claude/skills/frame-animation/scripts/frame_anim.py split …`
- 生圖本身由使用者／Codex 端做；我負責寫生圖單（提示詞照 references 第 2、4 步）、切格、對位、停格表、接進遊戲與驗收。
- 暫存（洋蔥皮、預覽影片）放 `D:\stake-tmp`；交付的圖集放遊戲專案內，不另存預覽檔。
