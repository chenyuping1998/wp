from pathlib import Path
import json,hashlib,shutil
ROOT=Path('/Users/stone/stake-engine');APP=ROOT/'wp-hypno/apps/HypnoMonkey';D=Path(__file__).resolve().parent
release=json.loads((D/'release.json').read_text());assert release['front']==25 and release['math']==4
summary='''## 2026-11-30 — Pearl Storm 全面動態改版（front v25 已發布）

Stone 確認示意後完成：逐格圖騰的整段彈跳／搖擺／收勢與真實 alpha 掃光、500ms 快轉標記、連消節奏、背景讓焦點、紫金聽牌、入口深度及大獎 rAF 時鐘。MG 三張手部來源由 Claude 修補並同步到 32 層、母圖、Spine images、atlas；官方 stand34 產生 gaze 換手 cue。骨頭／IK／620ms throw 與數學、FG 來源、音效清單未改。正式 MG GIF 已重出 684 格，不再使用舊預覽當新版證據。

18/18 組 Claude 複查完成（US$2.626538／本份上限 US$3），14 項提醒逐項核對原生影格與連續 pose，理由在 `design/qa/1130-finalize/finding-dispositions.json`。正確序列為大獎進場→循環→收尾；全骨接點差 0。painted-hand 的袖口／張指數值旗標保留並逐項說明，未降低門檻。v24→新版四張輪廓差分表共 39 區全部看過，無意外缺口／碎片／接縫。

完整 build／guards、來源同版檢查、桌機 9 本真 book、直式快轉及 production 三局（無 dev hooks）完成。八個視窗比例、選單／購買卡與 production 購買重觸發回歸另在 `extra-built/`。實體手機未測；既有 closePath warning 保留，無 runtime exception。

根目錄 `upload/HypnoMonkey/` 已 stage 並發布 **front v25 / math v4**；只更新 4 檔、刪 1 個舊 bundle，re-plan 0 actions。preflight 0 FAIL／3 WARN，逐條處置見最終報告。thumbnail／cover 同版副本已在包內，平台商店圖尚未手動更新，未新增／移動 approval。v24 備份路徑在 `staging-before.json`。

最新原音原速影片（105.129s）：`design/qa/1130-finalize/video/催眠猴-PearlStorm動態示意.mp4`。最終報告：`design/qa/1130-finalize/報告.md`；API 報告：`qc-hub/claude-review/reports/hypno-monkey/20261130-224530-a3f8a1/`。舊未完成記錄只代表當時進度。

'''
for file in [APP/'HANDOFF.md',ROOT/'docs/handoff/HypnoMonkey.md']:
 text=file.read_text();start=text.index('## 2026-11-30 — Pearl Storm');end=text.index('\n## ',start+3);file.write_text(text[:start]+summary+text[end+1:])
readme=APP/'design/cast_mg/README.md';text=readme.read_text();start=text.index('## 2026-11-30');end=text.index('## 最新袖子',start)
current='''## 2026-11-30 手勢與來源修補完成（已隨 front v25 發布）

官方 stand34 gaze cue：0.5 攤掌／0.593 指向／1.235 攤掌／1.42 叉腰；由 sync_gesture.mjs 重套，骨頭／IK／620ms event 不變。Claude 修補 hand_l_point 圖軸及 hand_r_pinch/grip 腕部；同版 32 層、Spine images、母圖、atlas、684 格 GIF 與矩陣均通過一致性檢查。MG／FG 的 18 組 API 複查完整，findings 已逐項核對，輪廓 39 區無意外曝露。數值手腕 checker 的硬袖口／張指提醒仍保留，不冒稱數字全 PASS。

當前證據：`../qa/1130-finalize/報告.md`、source-coherence.json、source-alpha-before-after.jpg、silhouette/diff、video、API `20261130-224530-a3f8a1`。正式重出流程：先同步 source/Spine images，batch 呼叫 build_runtime.main()，以 pipeline.py after-render hypno-monkey 複查；來源穩定後用 `design/qa/1130-finalize/finalize_artifacts.py` 重出正確 entry/exit 序列、GIF 與矩陣，重跑 verify_revision.py。不要用失去舊 stand34 的新版工具把骨頭整套重做。

以下 10/28 說明／截圖為歷史；目前圖層與正式 GIF 以本節及 hash manifest 為準。

'''
text=text[:start]+current+text[end:];text=text.replace('`qa/motion-01.jpg` 至 `motion-08.jpg`：官方 runtime 428 格中各動作起終及中間格；另有極限／轉場 close-frame 圖。','`qa/motion-01.jpg` 至 `motion-08.jpg`：10/28 歷史動作圖；當前 684 格矩陣／GIF 與全動作近照在 11/30 最終資料及 API 報告，不拿舊圖當新版證據。');readme.write_text(text)
old=APP/'design/qa/1130-pearl-motion/報告.md';text=old.read_text();notice='當前狀態已於後續完成：front v25 / math v4 已發布。請看 `../1130-finalize/報告.md` 與最新影片；以下保留為當時的未完成進度與第一支示意記錄。\n\n'
if notice not in text:text=text.replace('\n\n','\n\n'+notice,1)
old.write_text(text)
f=D/'報告.md';text=f.read_text().replace('平台狀態：已 stage；front v24 / math v4，尚待本輪發布。','平台狀態：**已發布 front v25 / math v4**；4 檔上傳、1 個舊 bundle 刪除，re-plan 0 actions，平台 get_game 再確認。');f.write_text(text)
readme=APP/'design/UPLOAD_README.md';text=readme.read_text();text=text.replace('**STAGED 2026-11-30 — Pearl Storm motion revision; platform still front v24 / math v4 until upload verification.**','**PUBLISHED 2026-11-30 — front v25 / math v4 unchanged; not submitted.**').replace('Current preflight has 0 FAIL; pre-stage B3 is the expected old staging folder.','Current preflight: 0 FAIL / 3 WARN. Uploaded 4 front files, removed 1 old bundle; re-plan 0 actions; platform verified v25.').replace('Store BG/FG copies will be rebuilt into this package;','Current store BG/FG copies are included in this package;');readme.write_text(text);shutil.copy2(readme,ROOT/'upload/HypnoMonkey/README.md')
repair=APP/'design/qa/1130-pearl-motion/cast-repair/READY.md';text=repair.read_text();text='''# 2026-11-30 後續整合狀態

後續 Claude 已交付 mg_near_wrist_widen.py 與三張實際改圖；hand_r_open 保持像素相同，hatheld 未改。來源修補已整合，母圖／Spine images／圖集／684 格預覽同版，包含在 front v25。初稿 NEEDS_ART 已由後續腕部修稿及原生影格核對處理。數值旗標未消音，逐項處置見 ../../1130-finalize/報告.md。

以下為初稿歷史：

'''+text;repair.write_text(text)
sp=APP/'design/cast_mg/cast_mg_spine/報告.md';text=sp.read_text();sp.write_text('''# 2026-11-30 正式來源與動作更新

本輪正式 GIF 為 684 格／30fps，採官方 Spine 4.3 runtime 與正確大獎進場→循環→收尾序列；qa/preview-source-manifest.json 綁定當前 32 層、骨架、矩陣、GIF。MG 三張手圖及 gaze hand_l cue 更新，骨頭／IK／620ms throw 不變。最終驗收與 18/18 API 報告、14 項逐項核對、39 處輪廓差分、桌機／直式真牌局證據見 design/qa/1130-finalize/報告.md。已隨 front v25 發布。下方舊模板分數與格數屬歷史，不作本次目視驗收。

'''+text)
sealed={str(p.relative_to(APP)):hashlib.sha256(p.read_bytes()).hexdigest() for base in [APP/'src',APP/'static'] for p in sorted(base.rglob('*')) if p.is_file()}
(D/'video/source-revision.json').write_text(json.dumps({'review_revision':'6eefc11d28ed8629dde503c307e3cfbfe534a99ce43f57ed95f7a16b27470cf9','captured_during_unchanged_review_revision':True,'platform_front':25,'files':sealed},indent=2)+'\n')
print('Current reports, handoffs, source preview and upload README updated to verified front v25.')
