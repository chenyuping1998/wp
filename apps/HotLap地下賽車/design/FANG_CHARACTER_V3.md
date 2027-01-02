# Fang Frenzy 人物演出精修 v3

2026-11-11 驗證。沿用已定案的正面伯爵與原有分件，不更換人物造型。本輪加強的是表演意圖、重心、關節先後、表情拍點與收勢。

## 動作編排

| 演出 | 長度 | 處理 |
|---|---:|---|
| 待機 | 4.80s 循環 | 細微重心轉移、肩胸呼吸、頭部反向跟隨；眨眼時間有變化。 |
| 打招呼 | 2.15s | 頭部先反應，肩臂接上，手腕最後揮動，再分段回位。 |
| 指向 | 1.75s | 先看向目標，再帶動軀幹與手勢；0.62s 到達指向拍點。 |
| 指向等待 | 2.60s 循環 | 保持指向，同時呼吸、微調頭部和手腕；取代凍結整個骨架。 |
| 拋出 | 1.65s | 預備、蓄勢、放手、手腕跟隨、身體收勢；保留 0.42s 的 release 事件。 |
| 歡呼 | 1.65s | 蹲低預備、起跳、空中伸展、落地與回穩；身體不靠大幅伸縮表現重量。 |
| 大笑 | 2.05s | 胸腹、頭部以不同拍點回應，手維持在腹部，避免整個人同步搖晃。 |
| 驚嚇反應 | 2.10s | 表情先出現，肩手稍後反應，再低頭收勢。 |
| 慶祝 | 2.40s 循環 | 重心左右交替，頭、胸與手腕有不同相位。 |

正式 Spine 4.2 檔以 60fps 烘焙；原始模板及權重保留。動作來源在 `design/source/fang_delivery/character_v3/animations.json`，編排與事件時間在 `direction.json`。執行檔為 `static/assets/spines/fangCount/fangCount.json`。

## 接入修正

- 11/11 服裝修正：骨盆分件改在兩條長褲管後方，移除壓在大腿上的平直「短褲口」。原本的褲管、鞋子、骨架及貼圖均保留；安裝腳本同步保存這個遮擋順序。
- 11/11 披風加強：待機以慢波浪疊加細波，波紋往下擺傳遞；拋出、歡呼、揮手等動作各有定時的甩動與回擺。提高身體帶動的慣性、降低阻尼，領口維持固定。減少動態模式保留靜止披風。
- `CountActor` 共用於遊戲及離線預覽；人物不再由固定 340ms 計時器凍住。
- 表情讀取 Spine 實際播放時間，配合預備、主動作與收勢；不在整段開始時立即切成最強表情。
- 披風接到肩胸座標，保留根部位移、下擺慣性及延遲；校正 Spine 的 yDown 與 scaleY 轉換，避免披風偏離背部。
- 拋出回呼從 0.42s 的釋放影格求出手部座標，並預先快取供隱藏畫面備援使用；不受當次畫面跨過幾格影響。靜態定格預覽不發送遊戲事件。
- 新增隨離地高度變化的柔和地面陰影。
- 獎圖改用連續速度的曲線；經過姿勢保留動量，只有反向或停留姿勢才減速。蝙蝠下拍較快、回翼較慢。

## 驗證與界線

- 9 段動作共 1,278 幀，沒有可見繪圖支撐區的三角形翻面。站立時腳底最大位移 0.282px，循環接縫最大差 0.000112px。
- 逐格檢查包含目前實際使用的 Spine runtime、IK、網格、表情附件與循環。完整結果在 `character_v3/verification.json`。
- 加強披風的待機、拋出與歡呼已做瀏覽器目視檢查，畫面與紀錄在 `E:/stake/tmp/fang-trousers-cape-qa/`。另檢查 3,834 個姿勢（九段動作、三組風相位），全部網格無翻面、領口無程序位移；下擺邊點待機水平行程 35.17px，動作最大水平偏移 67.86px，數字為縮放前的角色座標。結果在 `character_v3/cape-verification.json`；最新完整建置紀錄為 `E:/stake/tmp/fang-trousers-cape-build.log`。
- 另以真正播放的 AnimationState 檢查 point、release、takeoff、land 各只送出一次。
- 以 144／60／30fps 及單次跨過 0.7s 的更新驗證，release 起點完全一致；Spine 的 Float32 事件時間與原始 0.42s 座標差小於 0.001px。
- 原有 19 分件獎圖的 241 個姿勢、靜態圖對應、關節及回位檢查繼續通過；新增曲線經過姿勢的速度連續性檢查。
- 完整建置紀錄：`E:/stake/tmp/fang-character-v3-build-verified.log`。保留 22 筆既有型別基線，沒有提高容許數字。192 個正式素材路徑均通過輸出檢查。最後的 release 修正另通過 `fang-character-v3-release-types.log`、`fang-character-v3-motion-check.log` 與 `fang-character-v3-release-build.log`。
- 實際演出預覽已檢查人物披風接點、歡呼手部邊界、手機大笑姿勢、單次手部 release 及進入持續指向等待。兩次實際拋出的手部座標完全相同，且事件各送一次。截圖與 `browser-verification.json` 在 `E:/stake/tmp/fang-character-v3-qa/`；手機已目視檢查，保存的截圖為桌機版本。
- 本輪未連接 RGS 執行整局下注及結算；上述瀏覽器驗證代表演出元件與事件接入。

## 重建與預覽

```powershell
node --experimental-strip-types design/build_count_performance.mjs
node --experimental-strip-types design/check_count_performance.mjs
node design/serve_presentation_preview.mjs
```

預覽：<http://127.0.0.1:4355/design/qa_presentation/index.html>。選「人物演出」後可播放九段動作，或以「定格」檢查姿勢；「獎圖演繹」仍可檢查目前獎圖。
