# 轉輪效果第一版（Reel FX v1）— Silver Ricochet 節奏

2026-12-11 建立。來源：Pupool Play《Silver Ricochet》（Stake 試玩）。
完整規格、量測方法與逐格數據：`E:\stake\archive\research\silver-ricochet\轉輪與按鈕節奏.md`

跟 UI bar 一樣，**開新遊戲時讓使用者選用第幾版轉輪效果**。目前只有第一版；之後抄別款就照這個資料夾的格式開 `reel-fx-v2/`。

## 一句話

按鈕很硬（spin 只下沉 3px）。力度來自三件事：按下那一刻盤面呼吸、盤框閃光、光柱從中間往兩邊亮起；轉輪先往上回拉 0.23 格再衝下去；落地時整條轉輪往下砸過頭 1.26 格再彈回來。

## 檔案

| 檔案 | 內容 |
|---|---|
| `preview.html` | 獨立預覽，直接用瀏覽器開。可以按 spin、±、Turbo 0/1/2，有慢動作 ×0.25、網路延遲和期待軸選項 |
| `reelFxV1.ts` | 複製到該款 `src/game/`。`reelFxV1SpinOptions()` 算轉輪參數；`pressMotion()`、`spinIconMorph()`、`breathScale()`、`frameFlashAlpha()`、`columnSweepAlpha()` 是按鈕跟 spinBreath 的曲線 |

## 數值

| 階段 | 一般 | Turbo 1 | Turbo 2 |
|---|---|---|---|
| 啟動錯開 | 70ms | 0 | 0 |
| 加速（back.in 1.25） | 442ms | 221ms | 141ms |
| 全速 | 每格 34ms | 每格 20ms | 每格 20ms |
| 停輪（拿到結果後） | 260＋235·i | 130＋118·i | 83＋75·i |
| 落地衝出／回位 | 170ms／300ms（backOut） | 同 | 同 |

小方鈕（±、Turbo、自動、選單、買入）：按下縮到 0.9（55ms），放開回到 1（155ms，過衝 5%），同時往下沉。
spin 鈕：按住時底座跟圖示一起往下 3px，沒有縮放。spin↔stop 圖示用 340ms 旋轉縮放交換。
spinBreath（按下 spin 時同時開始）：整個畫面 ×1.006、Logo ×1.0346（300ms）；盤框白光 alpha 0.7（400ms）；每欄光柱從中間往兩邊亮（0～720ms）。

## 套到某款遊戲

**轉輪**（共用 `utils-slots` 已支援，不用改套件）
1. 複製 `reelFxV1.ts` 到該款 `src/game/`
2. `constants.ts`：
   ```ts
   import { reelFxV1SpinOptions } from './reelFxV1';
   export const SPIN_OPTIONS_DEFAULT = { ...SPIN_OPTIONS_SHARED, ...reelFxV1SpinOptions(SYMBOL_SIZE, 0) };
   export const SPIN_OPTIONS_FAST = { ...SPIN_OPTIONS_SHARED, ...reelFxV1SpinOptions(SYMBOL_SIZE, 1) };
   ```
   `SYMBOL_SIZE` 要跟傳給 `createReelForSpinning` 的 `symbolHeight` 一樣。有兩段 Turbo（turboTiers）的款，第二段用 `level 2`。
   免費遊戲或 Hold&Spin 有自己的 SPIN_OPTIONS_*，可以照常保留，或也合併 v1。
3. 確認盤面上下有**緩衝符號和遮罩**：落地過衝時會露出上方那顆符號約 6 格畫面
4. 落地音效：`onSpinFinishing` 在衝擊那一刻觸發，不用改。想讓符號在衝擊當下就壓扁，另設 `landOnImpact: true`；沒設的話，會在衝出結束、開始回位時切到 land

三個選用參數（`reelStartRamp`、`reelStopSchedule`、`reelLandOvershoot`）的說明在 `packages/utils-slots/src/types.ts`。沒設的款完全不受影響。

**按鈕**（各款自己的 bar 元件，不進共用套件）
- spin 鈕：按住時底座與圖示 `y += SPIN_BUTTON_PRESS_Y`（依按鈕大小換算，對方 158px 寬時是 3px）；按下 spin 後用 `spinIconMorph(經過毫秒)` 交換 spin／stop 圖示
- 小方鈕：在 pointerdown／pointerup 呼叫 `pressMotion(按鈕容器, true/false, 按鈕高×0.47)`
- 第三／四版 bar 原本是「只變色不縮放」。套 v1 時只換按壓手感，顏色回饋保留

**spinBreath**（在該款 `Game.svelte` 或盤面元件）
- 按下 spin 時記下時間，每格用 `breathScale(ms)` 縮放整個遊戲容器，`breathScale(ms, BREATH_AMPLITUDE.logo)` 縮放 Logo
- 盤框圖複製一份，`blendMode: 'add'`、tint 白色，alpha 用 `frameFlashAlpha(ms)`
- 每欄一條光柱（漸層條、`add`），alpha 用 `columnSweepAlpha(欄, ms, 軸數)`；顏色依主題換，**不要每款都用金色**（見「不同款不要用同一種特效」）
- 光柱跟盤框閃光要用該款原有的素材做（例如盤框圖本身、該款的光條圖），不要另外畫硬邊光

## 驗收

- 打開 `preview.html` 對照手感
- 桌機固定盤：一般速度連轉看停輪間隔約 235ms、落地有往下砸再彈回；切 Turbo 間隔減半、仍一軸一軸停
- 落地那幾格看最上排：要看到上方緩衝符號短暫露出，不能露出空白
