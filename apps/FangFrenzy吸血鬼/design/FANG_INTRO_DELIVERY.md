# Fang Frenzy 三格讀取頁

2026-11-08。沿用 Mummy Mayhem 的三格教學形式與依序展開、輪流示範的節奏，改為吸血鬼的銀色掛軸、酒紅旗幟與月夜古堡。

## 動畫

- FREE SPINS：滿月護身符的左右翅膀是獨立透明圖，以接點拍動；本體只輕微跟隨升降。
- BAT WHEEL：格帶轉動、固定指針、停格回饋、倍率依 2 → 6 → 16 → 32 累升；新一輪展示會標示 NEW FEATURE，再從 1X 開始。
- MOON WHEEL：轉針依序停在 UP，銀藍新月 → 紫色上弦 → 酒紅盈凸 → 金色滿月，最高級停在 3,000X 格。升級前先保留原盤面，避免新盤面蓋掉落點。
- 三格依序進場、展開；完成後顯示繼續提示。可點擊或按空白鍵略過進場；離開時以酒紅披風掃過畫面。
- 直式／方形畫面改為三列，圖在左、說明在右。
- 支援系統 prefers-reduced-motion；元件卸載時移除計時器與網格。

## 背景的 8 個獨立動態點

1. 左窗簾：固定頂端銀桿，用網格讓布料下方變形。
2. 右窗簾：鏡射同一素材，使用不同相位。
3. 左窗三處燭火：蠟燭留在底圖，三個火焰各自變形、搖曳。
4. 右窗三處燭火：各用不同速度與相位。

`castle_loading_far_v1.png` 已補完窗簾後面的牆面，並移除原有火焰，避免殘影。直式讓兩側窗戶保留在畫面內。燭光由程式畫柔和光暈，沒有星星、硬邊光環或飛散光點。

## 素材

原始 PNG 與逐張完整提示詞：`design/source/fang_delivery/intro/`、`prompts_v1.json`。使用內建 image_gen，未使用 API CLI。

執行素材：`static/assets/sprites/fangIntro/`。保留原圖版本，不覆蓋木乃伊原有素材。月亮本體、翅膀、窗簾均具有實際 alpha。

## 驗證

已通過完整建置（包含素材、音效、型別基線、網格與既有動態檢查）及 12 輪讀取頁示範測試。瀏覽器已驗證 1280×720 橫式、390×844 直式、空白鍵繼續與元件清理；獨立預覽無新增執行錯誤。

不需 RGS 的預覽：`http://127.0.0.1:4353/design/qa_intro/index.html`。啟動方式：在本遊戲目錄執行 `node design/serve_intro_preview.mjs`。預覽直接載入正式 LoadingScreen、FeatureIntro 與背景元件；只替換外部登入、版面容器和輸入事件來源，不建立下注連線。預覽使用獨立的 Vite 快取目錄，避免與遊戲 dev server 的預打包快取互相覆寫。

已存檔的完整畫面：`E:/stake/tmp/fang-intro-qa/04-wide-final.jpg`、`05-portrait-final.jpg`。

在本遊戲目錄執行：

```powershell
& E:/stake/tools/node-v22.23.1-win-x64/node.exe --experimental-strip-types design/check_intro_motion.mjs
& E:/stake/tools/node-v22.23.1-win-x64/corepack.cmd pnpm build
```

前者驗證 12 輪循環的落點／數字一致、轉動方向、月相升級、有限數值、窗簾固定點與減少動態。實際渲染截圖與瀏覽器報告存於 `E:/stake/tmp/fang-intro-qa/`。

本文件只記錄讀取頁當時的交付。後續主遊戲、FG、Hold & Spin 素材與演出已接入，最新完成範圍及待驗收項目見 FANG_PRESENTATION_DELIVERY.md；本文件的瀏覽器截圖不代表主遊戲已驗收。
