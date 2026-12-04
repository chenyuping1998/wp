# 角色來源續作：NEEDS_ART，禁止據此視為角色驗收通過

2026-11-30。所有新增／修改均在 cast-repair/continuation；正式 app、工具 repo、原層、upload 均未寫入。保留上層既有交件，未覆蓋其他 agent 的檔案。

## 關鍵結論

本次開始時，正式 MG source、Spine images 及 atlas 已含上輪 `hand_l_point` +30° 與近手腕修圖。正式來源與上層 staged 四張 PNG 的 SHA256 相同；所以本次鏡像的 **changed PNG = 0**，FG 同樣 0。不能把舊修圖再套一次，也不能把本次 before/after 相同說成新改善。先前嘗試重複套用令 finger 惡化至 +20…+34°，已排除：`result/REJECTED.md`，不可使用該資料夾。

歷史改善：MG 指手由原報告 −41…−28° 改為目前 −10.4…+3.0°；現用指手 wrist 比 0.82…0.85、bare 最高 0.038，39 個指手格均無旗標。近手 pinch 在 gaze wrist 最低 0.75，相較歷史 0.55…0.58 已改善。**這不代表攤手、持帽手或整隻角色通過。**

## 可重跑交件與 changed files

- `repair.py`：預設 `--app` 正式 app（唯讀）、`--dest continuation/verified`；完整 mirror MG/FG layers、joints、目前正式 rig，60fps dump + canonical painted-hand checker。認得已套用的 frozen patch，不會第二次旋轉／warp。來源不明則拒絕，避免覆蓋新來源。輸出目的地強制限在 ownership 內。
- `patches/*.png`、`patches/sha256.json`：上輪四張修圖的凍結副本，沒有新增生成圖片。程序來源在 `tools/mg_point_axis_fix.py`、`tools/mg_near_wrist_widen.py`（保留既有生成算法；只可對原始稿套一次）。原始 point preimage SHA1 = `1dafca0fae272c8c68019827ef55b7ba133386e9`；原始 near preimage 不齊，故安全入口遇不明 near 版本會停，不盲目變形。
- `tools/limb_pose_dump.mjs`：canonical 唯讀副本，局部新增 `--sequence`，用真正前段播完後評估 loop/end；沒有改 rig JSON。
- `tools/check_limb_pose.py`：canonical 副本；只快取渲染用 alpha crop 及 premultiplied texture，量測演算法／門檻／旗標保持原樣。
- `native_wrists.py`：每 7/60 秒（≤0.12 秒）及換圖鄰格，MG/FG 全動作雙手原生 1:1、亮暗底；loop/end 用接續 dump。
- `summarize.py` → `PAINTED_HAND.md`：保留 checker 原始 FAIL，另彙整有效大獎接續數據。
- `stage_integration.py`：從 verified 產生 `integration-candidate/` 的 app 形狀 mirror（design layers + Spine images + 原 rig、src/game Data/Atlas、static atlas）。參數 `--candidate` / `--dest`；拒絕寫 ownership 外，供協調者審閱後挑檔整合。**不會直接安裝正式 app**。
- `audit_runtime.py` → `current-atlas-audit.json`：正式 32+32 部件 source/atlas 的可見像素核對；premultiplied RGB 與 alpha 容許 1/255 量化，忽略 alpha=0 的 RGB。MG/FG 可見差異皆 0，保存 atlas/source hashes。
- `run.sh`：使用一致預設路徑依序重跑上述程序；`CAST_REPAIR_PYTHON` 可換 Python（需 Pillow、numpy、scipy、cv2）。此機預設 `/Applications/anaconda3/bin/python3`。個別 Python 指令支援目的地參數。

```sh
cd /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/1130-pearl-motion/cast-repair/continuation
sh run.sh
# 或單獨產生另一份 ownership 內的鏡像：
/Applications/anaconda3/bin/python3 repair.py --dest "$PWD/replay"
/Applications/anaconda3/bin/python3 native_wrists.py --candidate "$PWD/replay"
/Applications/anaconda3/bin/python3 stage_integration.py --candidate "$PWD/replay" --dest "$PWD/replay-app"
```

純圖修，沿用既有掛點、同畫布 1024×1536、同附件。無新 attachment、無 bones／IK／曲線／事件修改；620ms event 由逐位元相同的 rig 保留。鏡像 rig 為當前正式 runtime，而非可能缺 cue 的較舊 source variant；勿用 generator 舊 JSON 蓋回正式 runtime。

## 真實未解旗標／最小補畫單

1. **MG far `hand_l_open` + `arm_l_lower`：真實銜接問題，NEEDS_ART。** gaze 過渡 f31–35、f75–85：wrist 最低 0.47，bare 最高 0.119；native f35 可見掌根與白袖口接合不連續、細紅／白輪廓外露。win_big / 實際 loop / end 同張手 wrist 約 0.57。補畫同 wristL(279,772)、同畫布的完整掌根／腕部，接回掌背而不碰手指；或提供只搭配 open 的完整袖口前臂 variant，連同袖扣與兩側自然收邊重畫。保留 idle 扠腰用原前臂。不要靠 polygon 削袖口，也不要全局旋轉 open 去湊另一段姿勢。
2. **MG near `hand_r_pinch/grip/hatheld/open` 與 `arm_r_lower`：部分改善，仍 NEEDS_ART。** react_small 目前兩手所有格無旗標；gaze pinch 雖不再細至0.55，bare 仍達0.055；win_big grip/hatheld 切換 wrist 可至0.49…0.55，接續 loop 的持帽手 bare 可達0.073。需統一袖口開口與各手腕的插入深度，掌根維持自然輪廓，檢查帽沿／手指不受影響。持帽手不能當作數字假陽性一筆帶過；原生圖可見白袖口角突出，仍待補畫驗證。
3. **FG gaze +63.3°：手勢分類不適用，不修轉角。** `hand_l_point` 實圖為五指張開的施法掌，並非單指指向；PCA 量遠端手指，不是「前臂延伸的食指」。保留原始 34 個 finger FAIL；此項標記「指手分類不適用」，不是把手腕缺陷消旗標。該手 wrist 0.77、bare 0，沒有以63°認定反折。
4. **FG `hand_r_open` 大獎 wrist 0.69…0.74：保留未解，需美術確認／補畫掌根。** 實際 loop 68 格、end 起始7格仍旗標，無袖口、bare≤0.012。最小補畫是手掌與裸臂銜接的根部自然漸寬、同原 wristR／膚色；保留張掌角度與手指，不能旋轉63°處理。此項不因接近0.72就判定 false positive。

## 驗證範圍與證據

- 60fps：MG 8 個動作、FG 10 個，沒有跳過動作；採正式 scene 的 mix=0.12（canonical 預設0.16不是本機正式值）。`verified/checks/*/before|after` 的 before 已是上輪修後正式稿，因此兩份數據應相同。
- 大獎另評估 idle → win_big → loop → end 的真實接續；主報告直接 idle→loop/end 是保留的離線診斷，不拿其過渡異常定罪。`PAINTED_HAND.md` 已替換為接續數據。接續 dump 的 elbow 沒有 idle baseline，不能單靠其沒有 elbow 旗標判定手肘全過；本次 rig 未改，仍需遊戲驗。
- 原生雙手、每≤0.12秒＋換圖鄰格：`verified/evidence/{mg,fg}/native-wrists/`。檔名 f 是該段60fps frame。`*-full.jpg` 為全身0.35倍組合，非原生驗收；先前 `*-arms.jpg` 是近身裁圖，可能沒含遠手，**不可代替 native-wrists**。
- 各 source arm/hand 單層亮暗底及 alpha lost/gained：`verified/evidence/{mg,fg}/layers/`。本次保留已修正式稿，所以相對本次來源 alpha diff 為零。歷史修前／修後局部及組合圖沿用上層 `before_after_mg_point.png`、`before_after_mg_near_wrist.png`、`before_after_gaze_frames.png`；不冒充本次新修圖。
- 未跑整款 build，未試玩桌機／直式，未與上一發布版完整逐格 alpha silhouette_diff；正式遊戲最終 acceptance 仍缺這些。
- 未執行 skill sync（會寫 ownership 外）、未呼叫 after-render API pipeline（會寫 qc-hub 外部路徑）。現有 `20261130-132956-df7daa` 明寫未完成複查，不能替此鏡像背書。協調者整合／補畫後須重跑最新 review，逐項處置 findings。

**整合意見：目前正式 app 已含同一批修圖；不要再套 +30° 或 near warp。此交件供可重跑、稽核與補畫依據，不是要求重複覆蓋正式資產。NEEDS_ART 未解除前，不宣稱角色全部通過、不打包或上傳。**

## 收尾驗證

`validation.json`：MG8個動作／194張原生 wrist 格、FG10個動作／254張；所有來源 hashes 保持不變，before/after checker JSON 逐位元相同。隔離整合 atlas 也完成32+32部件可見像素核對，差異0。`validate.py` 與整合後 audit 已加入 run.sh。這是版本一致性證明，不是缺陷清零。
