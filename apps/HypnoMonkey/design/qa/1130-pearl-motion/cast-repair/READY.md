# 2026-11-30 後續整合狀態

後續 Claude 已交付 mg_near_wrist_widen.py 與三張實際改圖；hand_r_open 保持像素相同，hatheld 未改。來源修補已整合，母圖／Spine images／圖集／684 格預覽同版，包含在 front v25。初稿 NEEDS_ART 已由後續腕部修稿及原生影格核對處理。數值旗標未消音，逐項處置見 ../../1130-finalize/報告.md。

以下為初稿歷史：

# Hypno Monkey cast-repair — READY（部分）

狀態：**MG far point 手圖軸已修（純圖）；near 手腕寬比未修 = NEEDS_ART；FG 目視正常未改。**
沒改正式檔、沒跑 build_runtime、沒呼叫 API / after-render。原稿 `design/cast_mg/layers/` 完整保留（腳本只讀它）。

## Changed files（全在本資料夾）
- `mg_point_axis_fix.py`：可重跑。`python3 mg_point_axis_fix.py [--src ../../../cast_mg] [--out staged/mg] [--turn -30]`，只寫 `--out`。
- `staged/mg/layers/hand_l_point.png`（1024x1536 同畫布，繞 wristL(279,772) 轉 -30°，PIL 負＝順時針）＋ `staged/mg/written.json`（參數與來源 sha1）。
- 證據圖：`before_after_mg_point.png`（左前／右後；上 violet 底、下亮底）、`evidence_mg_parts_before.png`、`evidence_mg_near_pinch_grip.png`、`evidence_fg_hands.png`。

## 方法與判斷
- 純圖修（沿用 StaticShift slim_far_wrist.py 的 POINT_TURN 一步，烘進圖，handTilt 維持 0）。**沒有掛點變動、沒新附件、沒動 bones/IK/620ms event**。
- **沒採用該腳本的前臂 taper/wrist-curve 段**：Static Shift 的前臂是裸臂；這裡 far 前臂是紅袖＋硬白袖口（剛性方塊含袖扣），warp 會扭曲袖口。實測前臂座標系：原圖手偏 +V 約 25px（袖口外露的原因），轉 -30° 後手在袖口內置中（原 V -25..77 → 約 -37..37，與袖口 -37..37 對齊），所以不需 `arm_l_lower_open`。後圖袖口只剩右下一小條白邊＋原有的細紅線（沿袖口既有線稿，非新增），屬於「手從袖口伸出」的正常外觀。
- 手指軸：量得 -178°，肘→腕反向 -143.6°，差 34.7°（與報告 28..41° 吻合）。轉 -30° 後預估殘差 -11..+2°（報告範圍 -41..-28 + 30），在 ≤12°內。**這是由圖軸與骨頭固定角度推算，不是用 check_limb_pose 重測**——它要的 atlas/dump 需要重建 runtime，依指示未做。
- `hand_l_point` 在 cast_mg.json 僅 `gaze` 的 0.593s 切換使用，所以 react_small / win_big 不受此圖影響（它們用 open/hip，未動）。

## 風險（請協調者驗）
1. 手圖轉 30° 但骨頭不動 → 指向仰角由 +15..+24° 升到約 +45..+54°（檢查門檻 -40..+60，餘裕小）。要確認視覺上仍是「指向盤面」而不是指天。若太高，退路是調 `--turn -26`（殘差約 -15..-2，會略超 12°）或請動畫端微降 pointWithin 臂角（我不能動）。
2. 整合：把 `staged/mg/layers/hand_l_point.png` 覆蓋到 `design/cast_mg/layers/` 後跑 build_runtime 重打 mg-atlas.png/hypnoCastAtlas.json（同名附件，同畫布，Spine JSON 不必改）；再跑 `check_limb_pose.py --no-images` 與 gaze 前後格。這步我未做。

## 未解旗標的真實原因
- `hand_r` 0.55–0.58×（pinch/grip）：**真實 defect，未修**。近手是窄手腕直插 75px 寬的剛性白袖口（見 evidence_mg_near_pinch_grip.png）。純程式放寬手腕要重畫手背輪廓，會比現在差，所以不硬修。
  **NEEDS_ART 最小補畫單**：hand_r_pinch / hand_r_grip（建議 hand_r_open、hand_r_hatheld 同步）在 1024x1536 同畫布、同位置，把腕部在袖口處的寬度加到袖口開口的 ≥0.72×（約 ≥54px，現約 40px），其餘手形與筆重不變；或把 arm_r_lower 袖口開口收窄同比例（袖口方塊整張重畫）。
- `hand_l` 前臂外露 0.085–0.119：原因是手偏離前臂軸（見上），轉正後應顯著下降；殘餘為袖口右下角那條白邊，需 runtime 重測確認是否 ≤0.05。
- far `hand_l_open`（攤手）未改；它本來就不在 -28..-41° 的指手旗標內。

## FG
目視（evidence_fg_hands.png）：FG 是裸臂，腕部與手皮膚連續、無袖口；開掌手食指朝上屬張開手勢，63° 很可能是量張開手指的軸，**沒有旋轉任何 FG 圖**。另觀察到 FG 右手（grip/point 圖）膚色比前臂淡，是否為既有設計請美術確認；非本次範圍，未動。

## 驗到哪裡 / 還缺
驗到：原生亮／暗底前後局部圖目視、手軸幾何量測。沒驗：runtime 圖集重建、check_limb_pose 重跑、遊戲內動態、before/after-render（依指示留給協調者）。**不可宣稱角色全通過**：near 手腕比仍 FAIL。

---

## 2026-11-30 續作更新（保留以上既有紀錄）

**最新狀態：NEEDS_ART。** 詳見 [continuation/READY.md](continuation/READY.md)，重跑入口 `sh continuation/run.sh`。本次只在 cast-repair 內寫檔，未改正式 app、原層、工具或 upload。

- 本次讀到的正式 source／atlas 已含上輪四張 MG 修圖；已加防重複套用，不能再次轉 +30°／加寬。本次 MG/FG 鏡像新增改圖為0，保留其他人的修正。
- 正式 mix=0.12、60fps 重測 MG8／FG10動作，另驗 win_big→loop→end。MG 指手 −10.4…+3.0°，39個指手格無旗標；near gaze wrist最低0.75。上方「未重測」與旋轉方向推估為早期紀錄，以本次實測為準。
- 真實未解：MG 攤手 f35 掌根／袖口接合不連續（bare最高0.119），大獎攤手 wrist約0.57，near持帽手／換圖仍有袖口外露。FG張掌63.3°屬單指分類不適用，未旋轉；FG大獎右掌 wrist0.69…0.74仍保留待補畫確認。具體最小補畫單見續作 READY。
- 原生亮／暗底逐格：`continuation/verified/evidence/{mg,fg}/native-wrists/`；結果 `continuation/PAINTED_HAND.md`；隔離整合鏡像 `continuation/integration-candidate/`。正式與候選 atlas各32+32部件可見像素差異0，來源 hashes未變。
- 尚缺補畫、桌機／直式遊戲驗收、發布版 silhouette_diff、最新完整 after-render review。未宣稱角色全過，未打包／上傳。
