# 相撲猴 11-19 第五輪：新慶祝／中獎反應的中點中間格

第四輪關鍵格已選（`../sumo_frames/finalize_cheer_keys.py mg_cheer_c1c2=b,mg_cheer_c3c4=b,mg_pump_r1r2=a,fg_cheer_c1c2=a@0.87,fg_cheer_c3c4=b,fg_pump_r1r2=b`；
FG 蓄力那張頭畫得比身體大約 5%，改用身體／腳對齊，強制 0.87）。

本輪（`build_round5.py`）：每段一張中點 m_<a>_<b>：
- 歡呼：r-c1（站姿→蹲下蓄力）、c1-c2（蓄力→雙拳高舉）、r-c3（站姿→拍肚）、c3-c4（左右拍肚）
- 舉拳：r-r1（站姿→拳收腰邊）、r1-r2（→單手往上舉）
收圖：mid_*/<名稱>-a.png → `frame_anim.py cut mid_<…>`（寫進 sumo_frames/<cast>_<move>/m_<a>_<b>.png）。
下一輪（第六輪）：四分點 q_<a>__<m>、q_<m>__<b>，共 24 張。
