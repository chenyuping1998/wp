# HardTime v23 基準與本輪角色逐格驗收

本輪沒有改人物來源、rig、動作表或播放類別。比對不以「未改」代替驗收：以正式 Pixi 8.8.1 / Spine 4.3.13 的 SpineCastFigure 與 CastDirector，實際渲染上一發布版和本輪素材，包含所有交付 clips、每 0.12 秒、60fps 骨頭極值及排隊轉場。

- 囚犯 214 格、典獄長 226 格；before/after 合計 880 PNG。逐對 PNG 440/440 位元組相同，見 cast-frame-exact.json。
- silhouette_diff.py 正本：兩人均 0 LOST / GAINED 區。工具正向缺口 canary 有 1 LOST，見 visual-artifact-summary.json、silhouette-prisoner/、silhouette-warden/。
- 來源 14 張 PNG 與 design/cast_v6/out 相同；16 個 runtime 素材與發布基準／本輪來源／stage 相同，播放類別亦與開工快照相同，見 cast-published-hashes.json、cast-code-unchanged.json。
- 已逐張檢視 prisoner-layers-light-dark.jpg、warden-layers-light-dark.jpg：亮底／暗底沒有身體殘影、碎片、毛邊、裸露切口或關節缺角。
- 已看完 prisoner-motions-1..6.jpg、warden-motions-1..7.jpg 全 13 張 contact（共 440 姿勢），以及原生極值 prisoner celebrate36、warden point43 / celebrate36 和 idle0。肩、肘、頸、髖、膝、腕及道具覆蓋，未見分離、破洞、反折或硬切輪廓。沒有以縮小人物或動作掩蓋問題。
- 真實書本桌機九局、手機三檔免費遊戲含進場／結算也有錄影與截圖，見 showcase/；人物朝向、盤面與卡片的遮擋依實際遊戲畫面驗收。

通用 limb_pose_dump / check_limb_pose 只支援 region attachment，這款是 mesh，不能把零支援手部當 PASS。本輪以本款 full cast guard 加上上述完整實際渲染驗收補足，完整數字報告見 cast-motion-guard.json（必須由本輪 QA queue 真正跑完才成立）。檢查器分數不能取代上面的視覺判讀。
