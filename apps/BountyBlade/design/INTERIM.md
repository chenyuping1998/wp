# 過渡素材清單（送審前要清空）

規則：新圖未到 → 灰階過渡版，不可用來源遊戲的圖。每一列寫：畫面上哪裡、現在畫的是什麼、等哪一張圖、接圖時改哪個檔。

2026-11-14 round B（frontend-presentation）：`art/2026-11-14-full-order` 的整批圖已全部接上（盤框、Logo、三個場景與物件層、下注列、購買選單、面板、計數牌、SLASH SPIN 進度條與卷軸、轉場懸賞令、三級大獎畫面、火框、VOLLEY／SLASH 整輪）。剩下的只有下面三類。

| 位置 | 現在 | 等的東西 | 接的時候改哪裡 | 狀態 |
|---|---|---|---|---|
| 側邊角色（浪人 MG／女忍者 FG、SFG） | 定稿靜態全身圖 `people/ronin.png`、`people/kunoichi.png`（兩人都照原圖、不翻），只有 2 秒週期 0.6 % 呼吸；直式不畫 | 拆層＋綁骨架的動作（待機、得獎反應等） | `src/components/Cast.svelte` | 等 rig |
| 音效與 BGM | **已換成本款 `static/assets/audio/bounty_blade/`**（58 檔，照 `design/AUDIO_MAP_1114.md` 接：28 個新 cue、逐輪拍子木、SLASH SPIN 配樂），`check_bounty_blade_audio.py` OK | Stone 試聽 | `Sound.svelte` | 待試聽；`static/assets/audio/wild_alchemy/` 已不引用，但檔案還在磁碟上，打包前要刪或排除 |
| 符號待機／落地／得分動作表 | 協調者 11-14 已為 14 個符號重寫（`symbolIdleMotion.ts` 等，gate 通過），**還沒在瀏覽器裡看過** | 目視驗收 | 同檔 | 待目視 |
