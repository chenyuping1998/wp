# Static Shift 側邊人物手繪動作：中獎舉拳／觸發／收集（12-09 下單，12-15 接進遊戲）

起因：v29 審核 12-14 退「Poor animations ×2」（沒評語）。v30（12-15 01:00）回應了轉輪動態和轉輪蹲；
這三段是 12-09 Stone 問答「角色照相撲猴全補」裡 Static 還沒接的部分（`qa-1209-sumo-ref/PLAN.md` 第 1 項）。

## 三段動作

| 動作 | DJ（主遊戲） | 主持人（免費遊戲） | 遊戲裡的時機 |
|---|---|---|---|
| pump 舉拳 | 單手「Yes」舉拳，耳機不拿下 | 對麥克風「whoo」＋空手小舉拳 | 主遊戲中獎 ≥1 倍（原本指盤面；<1 倍從點頭改成指盤面，照相撲猴）；免費遊戲 ≥3 倍且距上次 5 秒以上 |
| trigger 觸發 | 壓住一邊耳罩、另一手攤掌甩向盤面 | 指盤面 → 同一隻手舉高喊 ON AIR | 免費遊戲觸發（新事件 `mascotTrigger`） |
| collect 收集 | 搓手 → 雙手推看不見的推桿 | 彈指、招手把數值叫過來、對麥克風飛吻 | Relay 收 Pack（`mascotChestBeat`） |

大獎仍是 11-19 那套（`../人物逐格_20261119/`）。

## 檔案與步驟

1. 生圖單：`prompts/`、`items_*.md`、`ref-*.png`（12-09），交件 `delivery/`（收圖紀錄 `收圖紀錄.md`；主持人觸發 1–4 用 v2）。
2. 切關鍵格：`cut/<who>_<move>/`（原尺寸），比例 `cut/fit.json`＝各張生圖靜止格疊骨架靜止圖的剪影重疊最佳值（腳對齊、不左右移）。
3. `build_keys.py`：f2–f7 依比例切進 `frames/<who>_<move>/`，第 1／8 張用骨架自己的靜止圖 `rest.png`（同 11-19 那張），褲子／膚色拉回靜止圖；`review/keys8*`。
4. 中間格：`frame_anim.py pairs` → `inb/<who>_<move>/`（輸入圖、提示詞 `inb_template.txt`＝11-19 那份、`items.md`），
   `run_inb.sh` 一張一張叫 Codex（`codex_imagegen.py`），`build_mids.py <who>_<move>` 切回、校色、`review/seq14_*.jpg`。
5. `build_atlas.py` → `static/assets/castSpine43/<who>/ss_<who>_<move>.{json,webp}`（atlas 0.75，同大獎，所以 `BIG_UNITS_PER_PX`／`BIG_ANCHOR` 共用）。
   中間格沒到時 `--placeholder` 用前一張關鍵格代替（只給程式測試用，不可打包）。

## 程式（v30 原檔備份 `_src_v30/` 在 v31 發布後刪除，v30 版在 Engine front v30）

- `src/game/castBigWin.ts`：`DRAWN_MOVES`、`MOVE_STEPS`（60 fps 每張停幾格）、`MOVE_SETTLE_S`（舉拳 0.3 s 先混回待機，照相撲猴 11-24）。
- `src/game/castSpine43.ts`：大獎的逐格機制改成多張圖集共用一個精靈；`play('pump'|'trigger'|'collect')`；
  兩段手繪在靜止格相接（`again`）；播的途中又開轉 → 落地後直接蹲（`setTail('ready')`），停輪 1 秒後還沒落地就改回待機。
- `src/components/CastFigure43.svelte`、`src/game/assets.ts`：載入六張圖集。
- `src/components/Mascot.svelte`：事件對應（上表）；沒有圖集時退回原本的骨架動作。
- `src/game/bookEventHandlerMap.ts`：觸發改發 `mascotTrigger`。

## 12-15 收中間格時的修正

- **頭髮裡的洋紅**：生圖的洋紅底卡在髮絲縫，costume 去背留下粉紅鎖尖（主持人金髮最明顯）和紫紅髮尾（DJ）。
  `depink.py`：頭部／腰帶以上（DJ y<290、主持人 y<425，主持人每張另找紫褲上緣）凡 b>g+10 且 r>g+45 的點，
  顏色改成周圍乾淨點的中位數，碰到透明的外緣再依洋紅比例降透明度；內部只換色。`build_mids.py` 切完自動跑（關鍵格＋中間格，骨架靜止圖不動）。
  11-19 的大獎逐格也有同樣的點（主持人每張最多 251 px），一併處理後 `build_atlas.py --no-review dj_win_big host_win_big` 重建，格子幾何與原圖集完全相同。
- **主持人觸發的 ON AIR 拳超出畫面**：f4 手臂打直，拳頂比所有骨架動作的最高點（`jump`）高 16 單位；
  1920×1080 上主持人身高由 `jump` 決定，拳頂會超出畫面頂 3 px（規定留 6 px），算進身高又會縮人物 1%（B13 不行）。
  改法（`redo_peak.py`）：f4 換成「f4 與 m_f4_f5 的中間格」，原 f4 留在 `frames/host_trigger/_f4_straight.png`。生出來比預期低：
  手臂彎、往外舉，拳頂第 69 列（打直 22、規定 ≥32），比 m_f4_f5（63）還低一點，所以動作是「斜舉 → 彎臂舉拳停住 → 再往上推一點 → 收」；
  m_f3_f4 以 f3＋新 f4 重生（舊的那張髮尾有粉紅毛球）；m_f4_f5 沿用（正好在新 f4 與 f5 之間）。工作目錄 `inb/host_trigger_peak/`（新 f4 的原圖，保留）；`inb/host_trigger_redo/` 在 v31 發布後刪除。
- **主持人第 4→5 張的中間格**（API 複查建議「收集 f007→f008 重心移 15 px，可再順一點」）：`regen_mid.py` 重生 m_f4_f5（收集、觸發各一次），
  收集那張再加一段「空手停在半路」的提示詞生第三次（`inb/host_collect_regen2_f4_f5/`）。觸發的新格落在兩張之間（拳頂 68），採用；
  收集三次 Codex 都照抄第 4 張的手（招手伸在外面），腿也只走了 0–1 px，所以那一步維持「招手 → 拉回胸前」的快切（複查判定不是缺陷）。
  舊格與重生工作目錄（`*-old-*`、`*-regen1-*`、`inb/*_regen*`）在 v31 發布後刪除（H7）。
- 複查（B18b）12-15 16:11：三段手繪＋大獎重切 0 缺陷；建議兩條如上。

### DJ 指盤面（gaze）後手收回一格彎下去（12-15 16:35 修）

- Claude 複查（全部重查那次）確認：#81→#82 後上臂單格移 24 px，前後只有 2.6 px。v31 每次 <1 倍中獎都會播 gaze，所以要修。
- 原因：`arm-back` 是硬 IK（沒有 softness）。指出去時目標遠超手長（手臂打直）；收回到 1.35 s 目標回到手搆得到的範圍，打直的手肘一次彎下去（1/120 s 轉 5°，手肘一步 15.8，前後 4–8）。
- 修法：`design/cast_v2/ready/soften_gaze_ik.mjs` 只在 gaze 的 1.25→1.35 s 把 softness 從 0 拉到 30，之後維持（手搆得到時不影響姿勢）；`build_game_cast.py` 重打包時會接著跑。指出去那一下（0.575 s，17.35）不變。
- 驗：骨架其他部分和 v30 JSON 完全相同、只有 gaze 變；每 1/120 s 掃描手肘減速 14→0.4、再起步 ≤2.9；輪廓差分只有 #76–#82 的手臂換位置，肩、肘、腕輪廓完整；API 複查 0 項。
