---
name: load-speed
description: 遊戲讀取速度體檢與瘦身。檢查讀取期要下載多少（preload／讀取條／執行期）、換皮留下的未引用檔、大 PNG／WAV／超大圖／大 spine json、build 殘留。使用者說讀取慢、載入慢、加速載入、瘦身、檔案太大、清換皮殘留、送審前檢查大小時使用。
---

# 讀取速度體檢（load-speed）

## 為什麼雷射蝦／磁脈衝讀得快（2026-12-11 實測）

| 款 | A. preload | B. 讀取條 | 讀取期合計 | static 總量 |
|---|---|---|---|---|
| 雷射蝦 | 3.4MB | 1.5MB | **4.9MB** | 15MB |
| 磁脈衝 | 0.3MB | 2.0MB | **2.2MB** | 9MB |
| 夜博物館 | 21.2MB | 4.7MB | **25.9MB** | 68MB |
| 迷你高爾夫 | 28.9MB | 5.3MB | **34.2MB** | 86MB |

原因依影響大小排：

1. **讀取期下載量差 5～15 倍。** `pixi-svelte` 的 `AssetsLoader` 要等 `src/game/assets.ts` 註冊表**每一項**都載完，`stateApp.loaded` 才會變成 true。雷射蝦的註冊表只有 38 項，幾乎全是 webp；博物館有 124 項，高爾夫有 227 項，大多是 PNG。
2. **PNG 對 webp。** 高爾夫的背景 `bg_base.png` 是 3.7MB、FG 牌 2.6MB；博物館的獎圖每張約 370KB、過場圖每張 1.3MB。換成 webp 通常剩 1/4～1/8。
3. **preload:true 用得太多，而且讀取頁畫在 pixi 裡。** `AssetsLoader` 先載完 preload 這批，才開始渲染任何 pixi 畫面。博物館、高爾夫的 LoadingScreen 放在 `<App>` 裡面，所以玩家要先看 21～29MB 的黑屏，才看得到讀取頁。雷射蝦的 LoadingScreen 是 DOM，放在 `<App>` 外面（`Game.svelte` 第 98 行），一打開就顯示。磁脈衝的 preload 只有 1 項（0.3MB）。
4. **音效不在讀取路徑上。** 雷射蝦的 4 支 wav（8.7MB）由 `laserSound.js` 在執行期才抓，不擋讀取條。高爾夫的 wav 有 12MB，也是執行期才載，但會在讀取中搶頻寬。
5. **換皮殘留只影響上傳大小，不擋讀取。** 博物館留了 cast-motion v4～v8 共 7.5MB，只是從沒被讀取。不過殘留檔多時，很容易誤把舊檔加進註冊表。

## 流程

### 1. 跑體檢（只做靜態分析，不開瀏覽器）

```powershell
cd E:\stake\wp
E:\stake\tools\node-v22.23.1-win-x64\node.exe .claude/skills/load-speed/scripts/check_load_weight.mjs apps/<款> [apps/<款2> ...]
```

- `--list`：列出全部未引用檔和警告
- `--json D:\stake-tmp\load.json`：輸出機器可讀結果
- 可以一次放好幾款，開頭會印比較總表。拿雷射蝦當基準：讀取期合計 **≤ 8MB** 算合格，**≤ 5MB** 算好。

腳本會用 esbuild 實際執行 `assets.ts`（`$app/paths` 和 `import.meta.url` 已經墊好），所以 preload 旗標和路徑都是真值。它也會展開 spritesheet、spine atlas、sounds.json 連帶的檔案。

### 2. 鐵則：畫面和動畫完全不能變

使用者的要求（2026-12-11）：**加速讀取不能影響任何畫面或動畫。** 每個手法依風險分成三級。預設只做第一級；第二級要逐項檢查；第三級要先問使用者，沒同意就不做。

#### 第一級：零變化，可以直接做

| 手法 | 為什麼畫面不會變 | 工具 |
|---|---|---|
| PNG 轉**無損** webp | 用 lossless 加 exact 編碼，解回來的 RGBA 和 PNG 逐 byte 相同，連全透明像素的 RGB 都保留，所以 premultiply 以後也一樣。帶 ICC 的會照寫；只有 gAMA 而沒有 sRGB 的跳過（換格式會偏色）；16-bit 的跳過 | `scripts/lossless_webp.py`（先試算，確認後加 `--apply`） |
| Spine json 去空白 | `JSON.parse` 讀出來完全相同，數值一個都沒改 | `wp/tools/minify_spine_json.mjs`，只改 build 產物 |
| 刪真正未引用的檔 | 沒有任何地方讀它。「可能動態引用」的不算 | 照第 3 節的刪檔規矩 |
| 清掉 build 殘留 | 不是現在這版 static 的東西 | 刪掉 `build/` 再重 build |

**不要用**有損 webp（`-q 90`）、縮圖、降色、轉 jpg，也不要拿 `--min-save` 換壓縮品質。這些都會改到像素。

#### 第二級：畫面不變，但要逐項確認時序

- **只讓讀取頁自己的圖 `preload: true`。** 讀取頁（還是原本那個 pixi 版）會更早出現，其他東西照樣在讀取條期間載完，進遊戲時一切都已經到齊。
  - 要確認的是：LoadingScreen 期間就已經掛載的元件，有沒有在 mount 當下讀 `loadedAssets.<key>`。拿掉 preload 以後，那一刻 key 可能還沒到，畫面會缺圖，而且不一定會補上。
  - 確認方式：`grep -rn "loadedAssets" src`，看每個使用的元件是不是在讀取頁關掉以後才掛載，或者是用 `$derived` 讀取、能自動補上。
  - 只要有一處不能確定，那個 key 就保留 preload。
- **不要把讀取頁改寫成 DOM**，那等於換了一個讀取頁的樣子。只有使用者要求時才做。
- **不要把資產移出註冊表改成用到才載。** 玩家一進遊戲就按 Buy，FG 過場的圖可能還沒到，畫面會晚出現或缺圖，演出時序就變了。

#### 第三級：會改動輸出，一定要先問

- 有損 webp 或縮圖（特別是超過 2048、實際顯示又比較小的圖）：把縮前、縮後的截圖並排給使用者決定。
- WAV 轉 m4a：畫面不變，但會改到音質（做法見 `wp/library/sounds/README.md`）。
- 刪「可能動態引用」或只有 dev 頁用到的檔。

### 2b. 處理順序（零變化版）

1. 跑 `check_load_weight.mjs`，記下 A、B 兩段的數字。
2. 跑 `lossless_webp.py apps/<款>` 試算，看每張能省多少、哪些被跳過以及原因。確認後加 `--apply`。這個腳本只改字面上寫出檔名的引用，動態拼出來的路徑一律不碰。
3. 刪未引用檔，照第 3 節的規矩。
4. 做第二級的 preload 縮減，每個拿掉 preload 的 key 都要寫下確認依據。
5. 重 build，對 build 產物跑 `minify_spine_json.mjs`，再跑一次體檢，把前後數字列給使用者看。

### 3. 刪檔規矩

- 「未引用」用的是啟發式判斷：src 全文都找不到檔名、相對路徑或去副檔名的路徑。「可能動態引用」的意思是有 `${}` 拼出來的路徑或同名字串可能指到它，**不要直接刪**。
- 刪之前做兩件事：
  - `grep -rn "<檔名不含副檔名>" apps/<款>/src apps/<款>/design` 再查一次
  - 確認它不是 design 腳本拿來烘焙的來源。例如高爾夫的 `sushiMaster` 骨架是逐格畫格的來源。
- 來源檔要留，就搬到 `design/source/`，不要留在 `static/`。static 裡的東西都會被上傳。
- 舊版本動作（`*-v4.json`、`*-v5.json` 這類）只留目前在用的那版。
- `build/` 裡有、static 卻沒有的檔是舊 build 留下的：先刪掉 `build/` 再重 build。
- app 根目錄的 `build-playtest`、`build-replaytest` 不會被上傳，只佔硬碟空間，要不要刪由使用者決定。

### 4. 收尾

- 改完一定要重 build（換素材也算），使用者上傳的是 `build/`。
- 再跑一次體檢，把前後數字列給使用者看。
- 依使用者偏好不做實機或瀏覽器驗證：交付到 build 通過為止，並明講還沒有在實機上確認。

## 踩過的坑

- **影響讀取的是 `assets.ts` 註冊表，不是 static 的總量。** static 很大但沒進註冊表，不會變慢；static 很小但全標 preload，一樣會黑屏。
- 換皮案常見的狀況：舊款的 key 改了名字但檔還在，或「已不載入」的骨架仍留在 static（高爾夫第 559 行的註解就是例子）。
- 雷射蝦用 `$app/paths` 的 `assets + '/assets/...'`，WildAlchemy 家族用 `new URL('../../assets/...', import.meta.url)`，兩種腳本都支援。
- 腳本把 `src/dev/` 和審圖路由的引用另外列為「只有 dev 用到」。那些檔不會被正式頁載入，但會被上傳。
- 依使用者偏好，暫存輸出（`--json`）放在 `D:\stake-tmp`。
