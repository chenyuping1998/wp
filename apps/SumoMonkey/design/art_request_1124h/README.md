# 相撲猴 11-24 第八輪：主遊戲角色舉拳的起手中間格

v35 量測（design/qa/review_1124b）：舉拳第一張中間格 `q_r__m_r_r1` 幾乎畫到 `m_r_r1`，所以 r → q 這一步是後面每步的兩倍（後手手套約 50 px，其他 10–25 px），
起手和收手時仍然跳一下。本輪補一張 `e_r__q`：r（待機姿勢）和 q 的正中間，2 張候選。FG 的步距平均，不用補。
收圖：`python3 finalize_round8.py <a|b>`（costume 去背、clean_match、不做頭部縮放、depink，印出 r→e→q 的步距）→ 選步距最接近一半的那張 →
`sumo_frames/export_frames.py`（path() 會自己把 e_r__q 放在 r 和 q 之間）→ pnpm build → 用 review_1124b/tools 的 probe/castfilm 量起手與收手 →
stage、preflight、上傳發布。
