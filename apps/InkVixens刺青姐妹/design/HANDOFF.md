# INK VIXENS 刺青姐妹｜交接

規格：`proposals/InkVixens刺青姐妹/INKVIXENS_SPEC.md`。數學報告在同一個資料夾。基底是《午夜花開》，舊紀錄在 `HANDOFF_午夜花開舊紀錄.md`。

## 2027-01-02 開案

- 數學重寫並產生正式書庫：14 模式、RTP 96.00%～96.06%、封頂 10,000×，每一本都經獨立重播核對。
- 前端接上新事件，換第五版下注列、本款轉輪光效與針割線得分線。
- 美術、音樂、音效、語音都還是午夜花開舊檔。

## 2027-01-02 需求單

美術 143 張、封面 10 張、音效各一份，在 `proposals/InkVixens刺青姐妹/`。先等 A 段兩張人物由使用者定稿，才做 B 段與封面。語音由 Claude 做，台詞在音效單第 4 節。

## 程式在哪

| 內容 | 檔案 |
|---|---|
| 事件型別、處理 | `src/game/typesBookEvent.ts`、`bookEventHandlerMap.ts` |
| 盤面與背部刺青狀態、節奏常數 | `src/game/bloomBoard.svelte.ts` |
| 針、墨線、墨漬的畫法 | `src/game/inkStroke.ts` |
| Sable 畫線、Ruby 染色、重轉轉印紙 | `src/components/InkBoardLayer.svelte` |
| 背部刺青進度 | `src/components/TattooPanel.svelte` |
| 得分線 | `src/components/WinLines.svelte` |
| 按旋轉時的墨水滲開 | `src/components/InkSweep.svelte` |
| 手上的墨滴 | `src/components/HostessPropFx.svelte` |
| 下注列顏色、買入圖示 | `src/game/glassBar.ts`、`buyIcon.ts` |
| 選角 | `src/components/ui/HostessPick.svelte` |

檔名和圖片鍵仍有 `bloom`、`fang`、`moon` 字樣，是基底留下的，換美術時一起改。

## 數學改了之後

`node design/sync_math_config.mjs` 會從 `config_fe_InkVixens.json` 和 `game_config.py` 讀數字。規則頁、買入卡的數字都從這裡來。「約每 115／220 轉」寫死在 `betModeMeta.ts` 和 `ModalBuyBonus.svelte`，頻率變了要手動改。

## 換素材時要改的替代品

- 獎表名稱已先寫成新主題（Tattoo Machine、Swallow、Heart and Dagger、Rose、Ink Bottle），圖還是舊的。
- 大獎、Scatter 集合與過場仍用 `FxBurst`、`FangTransitionActor`、`FangPrizeActor`、`MoonArrival`、`BloomFeatureEntry`，要換成本款演出。
- 新招式的聲音在 `Sound.svelte` 的 `bloom()`，暫時對到舊的樣本。
- `check_audio.mjs` 驗的是舊音效包，換音效時清單一起更新。
- build 裡拿掉了三個只檢查吸血鬼舊角色素材的腳本（`check_fang_acting`、`check_count_performance`、`check_fang_art`），本款畫面沒有用到那個角色，`assets.ts` 還留著兩筆登記，換美術時刪。

## 已知問題

- 免費遊戲音樂約晚 2 秒進來。
- 重轉出來的第三個 Scatter 會播成第一個的聲音。

## 2027-01-02 第一批收圖

- 收到 89／143 張；86 張可用。人物定稿用 `cels/IV-A-sable.png`、`cels/IV-A-ruby-v2.png`（v2 是使用者放進來的，第一版停用）。
- 剩 57 張（未交 54、重生 3）列在 `proposals/InkVixens刺青姐妹/INKVIXENS_剩餘生圖單.md`。
- Sable 定稿外圍有很淡的殘留透明雜點，切件時要先清。背景實際 1672×941，接入時要放大。逐格表實際每格約 313 px。
- 圖都還沒接進遊戲。
