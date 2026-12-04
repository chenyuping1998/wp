from pathlib import Path
import sys,json
ROOT=Path('/Users/stone/stake-engine');sys.path.insert(0,str(ROOT/'qc-hub/claude-review'))
from pipeline import Pipeline
q=ROOT/'wp-banandit/apps/StaticShift/design/qa/overhaul-20261128'
p=Pipeline();record=p.state()['games']['static-shift']
notes={
'host-gaze-6f4b96:1':'已看全身換圖格及 host-gaze-all.jpg、host-gaze-diff-overview.jpg。這是叉腰掌→放鬆掌的手型切換；肩肘腕的軌跡連續，出手已延至 0.32–0.74s，沒有手腕脫離或來源圖重新定位。60fps 手腕量測 0/1198 旗標；輪廓差分全部為預期手勢時序差異。保留逐格手型語言，不把手型差異判作斷肢。',
'host-gaze-6f4b96:2':'近照拼圖每格刻意裁到單一關節，右側直線是裁圖邊界，並非完整人物輪廓。已逐張對照報告 f0028-arms/f0036/f0037 全身與原始 hand_l_open、arm_l_lower_open；來源手圖及手臂各只有一個連通部件，完整人物沒有該直線切口、游離碎片或白點。兩位 atlas 與平台 v21 逐 byte 相同，見 cast-revision-comparison.json。',
'host-gaze-6f4b96:3':'已檢視 f0083–f0087 全身與全部收手格；手掌回腰是同一骨架上的有意手型交換，不是手腕座標跳回。收回軌跡 1.05–1.52s，手腕/前臂接點完整。host-gaze-all.jpg 及逐格 silhouette/host/gaze/after 保留完整回程；手腕檢查零旗標。',
'dj-idle_fidget-ec0b54:1':'點頭時由中性臉切到笑臉，是既定的漫畫表情替換。逐張核對 f0020–f0022 的眼、下巴、頸部與遊戲 DJ runtime motion，未見頭部位移、頸部破口或不合理旋轉。此動作與 v21 的動畫內容完全相同，idle_fidget 輪廓差分 0 區域；保留表情變化。',
'dj-idle_fidget-ec0b54:2':'收勢回中性表情，為上一項的對稱換臉。已看 f0098–f0100，頭頸輪廓銜接完整；不是骨架或來源定位突然移動。cast-revision-comparison.json 與 idle_fidget 差分 0 區域作對照，保留一次性表情替換。',
'dj-gaze-68d14c:1':'指盤面時張嘴喊出、收回時閉嘴，是此漫畫演出的情緒拍點。已對照 f0024/25 與 f0077/78，全身頭頸連接完整，沒有換圖後的比例/中心跳動。這項是對表情替換的風格意見，並非可見破圖；已用遊戲真實 renderer 錄下 dj-runtime-motion.webm。',
'dj-gaze-68d14c:2':'手腕近照裁到個別圖層邊界，不能當作全身的殘缺碎片。已對照完整合成圖、原始手層和 DJ runtime motion；所有手圖 alpha 均為一個連通部件，atlas 與 v21 逐 byte 相同，完整人物沒有游離塊。60fps 接點檢查 0/1198，完整差分見 dj-gaze-diff-overview.jpg。',
'dj-gaze-68d14c:3':'伸出的食指只在對準盤面時存在，收回途中改成放鬆掌，避免食指繼續指地板。這是 intentional pointing→transit hand，不是整段前臂消失；骨架前臂方向與腕座標連續。已看 f0073–75 及遊戲回程，沒有反折、斷腕或縫，保留此換手。',
'dj-gaze_dud-a7092f:1':'攤手是沒觸發時的 shrug，握拳→張掌是有意表情動作，不是掛點錯誤。已看 f0005–6、全動作與 dj-gaze_dud-diff-overview.jpg；腕連在前臂末端，沒有斷裂或額外手掌。遊戲錄影 dj-runtime-motion.webm 留證。',
'dj-gaze_dud-a7092f:2':'聳肩收勢的張掌→握拳為上一項對稱過程；已將換回時間延至 1.10s、與腕收回同步。完整收勢中沒有關節位置跳躍或未被遮住的腕末端，60fps 手腕量測 PASS，保留手勢交換。',
'dj-gaze_dud-a7092f:3':'已看 f0013/f0016/f0061 全身：這是肩放鬆、掌心打開的 shrug，沒有手腕反折或手肘穿過伸直；不是指向盤面的手勢。全部實際動作手腕量測零旗標，遊戲實際 renderer 與逐格表已確認。',
'dj-drawn-win_big-once-5dcfe6:1':'f006→f007→f008 是雙拳打到高峰後回彈，並非高度應持續上升的區段。逐格原圖與實際 BIG_IN 表均保留高點→中間格→回彈，關節連續，腳與錨點不漂移，屬刻意的 anticipation/contact/recoil 節奏。',
'dj-drawn-win_big-loop-482298:1':'此角色採雙腳踩穩的上半身歡呼；腳固定為動作設計，並非缺少圖層或角色被鎖死。已看所有 14 張繪格及 runtime motion：上肢動作幅度完整，無骨頭反折、腳滑或輪廓破口；沒有靠縮小人物或縮小動作掩蓋。',
'dj-drawn-win_big-loop-482298:2':'這是循環表演的風格意見。確認遊戲實際每輪 0.9s（舊版 0.467s），由 5/16/5/28 個 60fps 格組成，兩個拳勢之間都有中間畫；現已保留清楚的停頓與回彈，並非漏格/時鐘抖動。dj-runtime-motion.webm 及 castBigWin.ts 為實際播放證據；後續美術評價仍可能有主觀差異。',
'dj-drawn-win_big-loop-482298:3':'不是直接從舉臂切到叉腰。實際 BIG_OUT 完整順序是 M_56→F6→M_67→F7→M_7R→REST，包含半收手與回腰中間格；報告 f0019 已是半收手，並非消失。已看全部序列與遊戲錄影，手部連續、錨點固定；保留漫畫分格收勢。',
}
lines=['# Static Shift 角色逐項人工複核','', '2026-11-29；所有說明對應本次報告及遊戲實際播放。保留 API 原文，不把風格意見當成骨架破圖，也不以數字代替畫面。','']
for f in record['findings']:
 note=notes[f['id']];p.resolve('static-shift/'+f['character'],f['id'],note+' 證據根目錄：'+str(q))
 lines += ['## '+f['id']+' — '+f['title'],'',note,'']
(q/'manual-character-review.md').write_text('\n'.join(lines))
print(p.gate('static-shift'))
