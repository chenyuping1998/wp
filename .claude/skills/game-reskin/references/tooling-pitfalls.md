# 工具與環境：踩過的坑（Stone 的 Mac）

這些都不是遊戲本身的問題，但每一條都實際吃掉過半小時到半天。動工前掃一遍，遇到症狀回來查。
路徑以 Stone 的 Mac（`/Users/stone/stake-engine`）為準；yuping 的 Windows 環境見 `stake-engine-slot` 的 Build 段。

## 目錄

- [工作樹與 git](#工作樹與-git)
- [建置、預覽、試玩網址](#建置預覽試玩網址)
- [隱藏窗格會降速：量測與截圖一律用獨立 headless Chrome](#隱藏窗格會降速量測與截圖一律用獨立-headless-chrome)
- [記憶體：這台是 8 GB](#記憶體這台是-8-gb)
- [等待長時間工作](#等待長時間工作)
- [排程與無人值守](#排程與無人值守)
- [stakecli](#stakecli)
- [Python 與 Node](#python-與-node)
- [直接叫 Codex 生圖](#直接叫-codex-生圖2026-11-25)
- [量開場下載量](#量開場下載量2026-11-26)
- [拍片與找局的小陷阱](#拍片與找局的小陷阱2026-11-26)
- [角色複查閘門把檔名含 cast 的介面檔也算進去](#角色複查閘門把檔名含-cast-的介面檔也算進去static-shift2026-12-07)
- [複查 run 不可手動刪](#複查-run-不可手動刪static-shift2026-12-15)
- [共用實機錄影工具 play_matrix.mjs 的坑](#共用實機錄影工具-play_matrixmjs-的坑2026-12-15)
- [角色驗收一條龍 cast_gate.py 的坑](#角色驗收一條龍-cast_gatepy-的坑2026-12-15)
- [會換格數的網格一定要設 batchMode](#會換格數的網格一定要設-batchmodetan-lines2026-12-29)

## 工作樹與 git

| 樹 | 分支 | 裡面的遊戲 |
|---|---|---|
| `wp/` | `capo-turf-hardtime` | Capo Nostra、Turf War、Hard Time、Deadwood Express（Capo 系） |
| `wp-banandit/` | `go-banandit` | Go Banandit、Sushi Monkey、Pickle Panic、Static Shift、Sumo Monkey（Banandit 系） |
| `wp-hypno/` | `hypno-monkey` | Hypno Monkey（Medusa Gaze 系） |
| `wp-pearl/` | `dragon-tide` | Dragon Tide（Hypno 系） |
| `wp-aurum/` | `alchemy` | Wild Alchemy（Hard Time 系） |

動工前先 `git -C wp worktree list` 確認，表會過期。

- **主 `wp/` 不可 `git checkout`／`git restore`／`git stash`。** 那裡長期有 100 個以上未提交的檔（平行工作的成果）。2026-09-30 一個 `git checkout .claude/launch.json` 把整個檔的未提交修改洗掉，救不回來。要撤銷自己的修改就用精準的編輯改回去。任何 git 寫入前先 `git status --short | wc -l` 看清楚有多髒。
- **stash 是所有 worktree 共用的。** 不用裸的 `git stash`／`pop`；真的要暫存就 `git stash push -u -m "<唯一標籤>"`，用 SHA apply，不要 pop。
- **共用套件的修正不會自己跑到別棵樹。** Deadwood 10-04 的審核修正只在 `wp/packages`，Go Banandit 在 `wp-banandit` 一條都沒有，10-05 才手動移植。送審前：
  ```bash
  diff -rq wp/packages <worktree>/packages -x node_modules -x dist
  ```
  每個不同的檔，先看兩邊 HEAD 是否相同（`git show HEAD:path`）：相同就是 wp 這邊多了新修正，可以整檔帶過去；不同就逐段移植。對照 `stake-engine-slot` `references/review-log.md` 最新一輪逐條確認。**不要整包複製 packages**（各樹有自己的修正）。`scripts/preflight.py` 會報差異數。
- **`wp/` 是公開 repo**（`chenyuping1998/wp`）。只在 Stone 要求時 commit／push。push 任何分支前先列 `git log origin/<分支>..HEAD --stat`，檢查有沒有參考遊戲抄錄衍生的圖檔、截圖或註解（`xinstar-spec` 硬規則 2）；`wp-hypno` 的 `hypno-monkey` 分支就因為這樣一直沒推。`math-sdk/` 的 origin 是官方 repo，永遠不推。
- commit 訊息結尾只放 `Co-Authored-By`，不要自己發明其他 trailer 或網址。
- PSD、`design/_incoming`、`design/_legacy_assets`、zip／tgz 都在 `.gitignore`，只留本機。
- **skill 的正本只有一份**：`wp/.claude/skills/`（game-reskin、stake-engine-slot、mesh-cast-rig）。其他 worktree 裡的 `.claude/skills/` 是各分支當時的舊副本，可能落後幾週（`wp-banandit` 的 game-reskin 曾停在 10-25、少一半內容）。在任何 worktree 工作都讀正本；`python3 wp/.claude/skills/game-reskin/scripts/skills_doctor.py` 會列出哪些副本過期。

## 建置、預覽、試玩網址

- 建置：`pnpm --dir <樹>/apps/<Game> run build`（會先跑該遊戲 `package.json` 裡的整串閘門）。整包打包：`<app>/design/ship.sh`（不加 `--zip` 就不壓 zip）。
- dev server、playtest server 一律登記在**根目錄** `/Users/stone/stake-engine/.claude/launch.json`，用 preview 工具啟動，不要用 Bash 跑 server。`wp/.claude/launch.json` 不是預覽實際讀的那份。
- **playtest（dist/<game>-playtest，stub RGS）一定要帶參數**：
  `http://localhost:<port>/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`
  少了 `rgs_url`，第一下就跳「Sorry, something went wrong — TypeError: Failed to fetch」，看起來像壞掉的 build，其實不是。stub 另支援 `?resume=<mode>&ramt=<stake>`、`?bal=<amount>`、`?forceBook=<id>`、`window.__stub.setBalance(v)`。
- **Hypno 系（Hypno Monkey、Dragon Tide）用內建 mock RGS**：dev 模式開 `?mock=1&sessionID=dev&rgs_url=mock.local`（`import.meta.env.DEV` 才有，不會出貨）。
- 規則彈窗不要用瀏覽器工具的 `scroll_to`：Popup 有一個隱藏的分身，會被捲進畫面，看起來像文字重疊（重新整理就好）。
- stub 的押注階梯只到 100。要看大金額（K／M 縮寫、版面溢出）時，把 dist 的 `stub.js` 階梯暫時換成到 1,000,000 的版本，看完還原。
- 做完就關掉自己開的 server 和背景程序，不要留著「以備不時之需」。

- **`design/stage_frontend.py` 只會新增與更新，不會刪**：build 已經沒有的檔會一直留在 `upload/<Game>/frontend/assets/`。Wild Alchemy 換皮後第一次重新 stage，還帶著 `castLayers/` 和十個 `hardTime*` 資料夾（ship.sh 的舊資料夾檢查擋下）。Wild Alchemy 那份已加「build 沒有就刪」；從別款複製這支腳本時把這段一起帶走，stage 完看 `ls upload/<Game>/frontend/assets`。
- 打包好的 bundle 沒有 dev 掛鉤（`window.__ef` 之類），`replay_cdp.mjs`／`shot_ui_cdp.mjs` 開不了選單。要看 build 出來的東西是不是真的能玩，用只送鍵盤與滑鼠的腳本對 playtest（`new-games/aurum-tower/qa/built_play_cdp.mjs`：點掉開場卡、按空白鍵轉幾局、記錄例外、HTTP 錯誤與連到的主機）。

## 隱藏窗格會降速：量測與截圖一律用獨立 headless Chrome

Browser 窗格被隱藏時：`requestAnimationFrame` 約 1 fps；約 5 分鐘後連鎖的 `setTimeout` 降到大約一分鐘一次、CSS 動畫停住（遊戲卡在 loading）、截圖與點擊失敗。`document.visibilityState` 仍然回報 `visible`，所以程式自己不知道。**在隱藏窗格量到的任何時間都不能用**，也不能據此判斷載入或效能有問題。

可靠的作法（Static Shift 11-09 起的標準配備）：

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless \
  --remote-debugging-port=9333 --user-data-dir=<scratch>/chrome-qa \
  --window-size=<W>,<H+87> --force-device-scale-factor=2 \
  --disable-background-timer-throttling --disable-renderer-backgrounding \
  --mute-audio "<playtest url>"
```

- 用純 `--headless`：新版 Chrome 的 `--headless=new` 不開除錯埠（Wild Alchemy 11-10）。
- `+87`：視窗外框吃掉的高度；改用 `Emulation.setDeviceMetricsOverride` 指定尺寸就不用加。
- 用約 40 行的 Node CDP 腳本驅動（Node 內建 WebSocket；加一個 keep-alive 的 `setInterval`，不然 Node 會在 await 途中結束）：`Runtime.evaluate`（`awaitPromise`）、`Input.dispatchMouseEvent`、`Emulation.setDeviceMetricsOverride`。
- **`Page.captureScreenshot` 在 WebGL 頁面會卡死。** 改在頁面內用 pixi 取圖再丟給本機小 sink：
  `app.renderer.extract.canvas({target: app.stage, resolution, frame: app.screen}).toDataURL()` → `POST http://127.0.0.1:8799`（python http.server＋CORS）→ 讀 PNG。DOM 疊層（開場卡、彈窗、規則）另外用 innerText 或窗格截圖。
- **打包版（上傳包）的錄影、截圖一律用共用的 `scripts/play_matrix.mjs`**（2026-12-15，packaging.md §7c）：深層路徑、真 book、驗收矩陣尺寸 × 狀態、慢動作逐格或即時錄影，不要再複製各款的 `film.mjs`／`film_shots.mjs`／`film_round.mjs`。下面兩支是**開發伺服器**用的（要 dev 掛鉤看事件匯流排的時間軸）：
- **不要每次從頭寫。** 兩支現成、無 npm 相依的 CDP 腳本，複製來改遊戲名與就緒條件就能用：
  - `new-games/pearl-storm/qa-1110/timeline_cdp.mjs`（184 行）：開 headless Chrome → 等遊戲就緒 → 點掉 loading → 播一本 dev book → 印出事件匯流排每一拍的秒數，可在指定事件後 N 秒用 pixi 取圖（`--snap-on`／`--snap-at`）。拿來對時間軸。
  - `new-games/aurum-tower/qa/replay_cdp.mjs`（362 行）＋ `make_sheet.py`、`trace_to_timeline.py`：重播一本 book，`--every N` 每 N 秒取圖、`--probe` 記錄轉輪狀態，排成縮圖總表。拿來看整局表演。說明在同資料夾 `README.md`。
  - 重播進行中不要改該 app 的 `src/`（Vite 重載會清掉頁面狀態）。
- 它吃約 85% CPU：兩次取圖之間 `app.ticker.stop()`；**build 前一定要先 kill**（沒關的話 35 秒的 build 會變 10 分鐘以上）；做完就 kill。
- `javascript_tool` 單次 45 秒逾時：長流程用 `window.__job = (async()=>{…})()` 丟出去再輪詢。
- 自動點「continue」要等提示出現 2–3 秒後，不然 FG 開場卡還沒發完就被跳過。
- pixi v8 沒有 `worldAlpha`，要自己沿 parent 鏈乘；找元件用 `visible` 過濾。

## 記憶體：這台是 8 GB

- **吃記憶體的工作先講再做，而且一次只跑一個**（Stone 10-03：三個 stub 產生器＋平行 build 把 swap 推到 19.7/20 GB，卡了一小時）。吃重的有：`build_playtest_stub_data.py`（整包 books 讀進記憶體，單次到 13 GB）、數學模擬與最佳化、同時 build 多個 app、headless Chrome 批次、角色網格工具（tri_scan、多程序渲染）。
- 開始前 `sysctl vm.swapusage`；swap 已高就先回報，不要硬疊。
- 省記憶體的路：數學沒變就 `SKIP_STUB=1 ./design/ship.sh`；stub 用串流寫法（只留抽樣到的 book id），不要整包載入；渲染工具單程序、貼圖先縮到輸出大小、只保留極值。
- **數學模擬每個 worker 會把整批 books 留在記憶體到最後**（Dragon Tide 11-10：FG 購買 3 worker × 16,666 局，swap 18/18.4 GB，寫完檔後卡在 `write_library_events` 40 分鐘；那次實際 97 分鐘裡 CPU 只算了 14 分鐘，其餘都在換頁）。一局免費遊戲的 book 在 Python 裡約 **270 KB**（11-12 量 Dragon Tide、Wild Alchemy），所以 **worker 數 × batching_size × 270 KB ≤ 約 1.5 GB**：4 個 worker 配 `batching_size = 1250`，並選能整除「局數 ÷ worker」的批次（除不盡時 SDK 會少跑幾局，例如 99,999、49,998；11-12 起 `run_sims.py` 會警告）。worker 不要超過 8（這台 8 核）。11-12 已改：dragon_tide、wild_alchemy、hypno_monkey、StaticShift、SumoMonkey、hard_time、turf_war；已上線的（capo_nostra、deadwood_express、GoBanandit、SushiMonkey、PicklePanic）和其他舊遊戲的 `run.py` 還是 10 worker × 5,000／50,000，真的要重跑前照這條改。批次大小不影響 books 內容（每局種子只看局號）。卡住時先確認 `library/temp_multi_threaded_files/` 每個 worker 的 books／payouts／LUT 行數一致再停，可以接著合併（`output_lookup_and_force_files`），不用重跑；範例 `math-sdk/games/pearl_storm/resume_v2.py`。只重跑最佳化器前要先 `generate_configs`，不然 `math_config.json` 是空的、Rust 會 panic `betmode index not found`。

## 等待長時間工作

- 長腳本用 `run_in_background` 跑，等它自己的完成通知。
- **前景不輪詢**（2026-12-14 盤點：過去 16 天前景 `until`／`sleep`／`while` 乾等 19 小時，206 個 `until` 迴圈中位數 151 秒，很多卡在 600 秒上限）。自己開的工作：背景跑、等完成通知。等的是別人的東西（Codex 生圖、別的 session、排程）：把等待迴圈本身用 `run_in_background` 丟出去（它結束就是通知），不要在前景迴圈。等的時候做不吃記憶體的事：看上一步的截圖、寫紀錄、準備下一步的參數；吃記憶體的照下一節一次一個。
- **測試伺服器要支援 Range（206）**（2026-12-29 Static）：`python -m http.server` 和自寫的簡單 server 只回 200，Chrome 的 `<audio loop>` 播完一輪不能跳回 0，之後量到的音樂輸出是 0，看起來像「免費遊戲後音樂不見」。量音樂超過一首的長度（約 27～40 秒）時先確認 server 會回 206；範本 `wp-banandit/apps/StaticShift/design/qa/selfcheck-1229/runtime/pkg_audit.mjs`。剪短的免費遊戲測不到這類問題，音樂要用完整一輪測。
- **阿拉伯文、印地文的畫布文字**（2026-12-29 Static）：pixi 文字只要有 `letterSpacing` 就逐字畫，阿拉伯文會拆開又左右顛倒；文字框高度照拉丁字量，字下方的點會被切掉。這兩種語言字距設 0、`CanvasTextMetrics.METRICS_STRING` 補上該語言最高最低的字、阿拉伯文用 rtl 方向畫；三段都在 `wp-banandit/apps/StaticShift/src/game/fonts.ts`（方向那段來自 Tunnel Teller）。字型在載入時決定，測語言要用網址重新載入，不能在頁面內切。用無頭瀏覽器截到空白的彈窗，是它畫得慢，到真的瀏覽器看一次再下結論。
- **臨時的無頭 Chrome 腳本卡住不會自己結束**（2026-12-20）：`pkg_audit.mjs` 之類的一次性截圖腳本等不到頁面就永遠掛著，Chrome 繼續畫遊戲（25% CPU），別的工作階段的一鍵驗包每一步都為它等 20 分鐘。寫這種腳本要有整體逾時（`setTimeout(() => { chrome.kill(); process.exit(2) }, 上限)`）和 `finally` 關 Chrome；跑完用 `ps -Ao pid,etime,command | grep headless` 確認沒留下。一鍵驗包現在不等開超過 1 小時的（house-rules G6b），但它還是佔資源。
- 打包後的機械閘門用 `scripts/verify_package.py` 一條指令背景跑完（packaging.md §7b），不要一支一支在前景叫。
- **anaconda 的 `python3` 是 Intel 版（x86_64），在這台 M2 上靠 Rosetta 跑；它叫的東西會跟著變 Intel 版**：`node` 變 x64、node 再開的無頭 Chrome 也被轉譯，Pixi 遊戲 14 秒內畫不出來 → 整頁黑、停在開場卡、下注列讀不到字的**假 FAIL**，打包版截圖掛在 "Not attached to an active page"（12-15 實測：同一包 shell 叫 44 秒 PASS、Python 叫 170–185 秒全 FAIL、Python 叫加 `arch -arm64` 49 秒 PASS 且判定逐項相同）。從 Python 叫 node／Chrome 一律 `["arch", "-arm64", "node", …]`；叫 shell 腳本（ship.sh）也一樣 `["arch", "-arm64", "zsh", …]`，否則整個腳本連裡面的 node 建置都在轉譯下跑（`verify_package.py` 兩者都已內建；`bar_audit.mjs`／`package_ui_shots.mjs` 在 Rosetta 下會印 WARNING）。由它編的 swift 小工具也是 Intel 版（`~/.cache/phone_memory/wkmem`），但它開的 WebKit 網頁程序（WebContent／GPU／Networking）是系統的、照樣原生 ARM64，B16 量到的就是原生數字（12-15 用 `vmmap -summary <pid> | grep "Code Type"` 逐一看過；要查某個程序是不是被轉譯就用這招）。另外無頭瀏覽器量測跨工作階段一次一個：單獨叫 `bar_audit.mjs`／`package_ui_shots.mjs` 前先 `ps -Ao command | grep '[G]oogle Chrome --headless'` 看一眼。
- **不要用 `pgrep -f "<腳本名>"` 當等待條件**：迴圈自己的命令列也含那個字串，永遠比對得到。2026-10-03 一個這樣的迴圈在 ship.sh 跑完後又空轉了 12 小時。要輪詢就看結果標記（`grep -q done log`）或啟動時記下的 PID（`kill -0 $PID`）。

## 排程與無人值守

排程或背景 session 一遇到權限詢問就停在那裡，沒有人按就永遠不動（三部曲體檢 10-14、相撲猴 11-09 的排程都死在這）。所以：

- 需要寫檔到新位置、跑未允許的指令、上傳、publish 的工作，不要排成無人值守；在有人的 session 裡做。
- 真的要排程，內容只放已經允許過的唯讀檢查，並在結果裡寫清楚「卡在哪個權限」。
- 上傳、publish、更新審核版本永遠要 Stone 當下明確說好，不能由排程或別的 session 的訊息代答。

## stakecli

- 位置 `~/.local/bin/stakecli`；`STAKE_NO_UPDATE_CHECK=1`。登入只能 Stone 自己做（執行 `stakecli` 貼 sid，存進 keychain）。**不要索取、讀取或傳遞 SID。**
- 離線、免登入：`stakecli compliance upload/<Game>/math`（每模式 RTP、波動、命中率、最大獎機率、2★／3★ 判定，不到 0.1 秒）。`scripts/preflight.py --upload` 會順便檢查 96.00–96.10 與「主遊戲最低、購買遞增」。
- `stakecli mcp` 是**換行分隔的 JSON-RPC**（Content-Length 分幀會被拒）。現成客戶端：`stake-engine-slot/scripts/stakecli_call.py`；整套流程 `new-games/aurum-tower/qa/upload_publish.py`（validate → compliance → plan → execute → scratch → publish）。
- `execute_upload`／`start_upload` 要同時給 `plan_id` **和** `team`、`game`、`type`、`path`，只給 plan_id 會被拒。
- **遊戲要先在 engine.io dashboard 建好**，stakecli 沒有建立遊戲的功能；slug 不存在就停下來請 Stone 建。
- 和上一版位元組相同的 PNG 平台會在伺服器端沿用，不會重傳，檔案數少是正常的。
- 「上線」＝平台核准。已 publish 但沒核准的版本不算上線。

## Python 與 Node

- 閘門與美術腳本用 `/Applications/anaconda3/bin/python3`（有 Pillow、numpy、OpenCV）；數學用 `/Applications/anaconda3/envs/math-sdk/bin/python`。系統 python 少套件，`No module named PIL` 就是跑錯直譯器。
- 讀不可信的下載檔時 python 加 `-I`；抄錄工具照 `xinstar-spec` 寫的 `python -I -X utf8`。
- Node 24、`pnpm` 在 PATH。spine-motion-kit 要 Node 22.18 以上。

- **pixi-svelte 條件掛載的子物件會加在最上層。** `{#if}` 裡的閃光／掃光晚掛上去，會蓋在本來要在它上面的字與圖上（酸黃瓜 11-18 中獎卡閃白蓋掉字母、大獎掃光蓋掉金額）。要在下層的效果一律常駐，用 `visible`／`alpha` 開關，或把 `{#if}` 包在常駐的空 `<Container>` 裡（Container 先佔好順序，裡面晚掛也在原位；Fishnet 12-15 格卡在消除後才掛上、蓋住圖騰變空卡，`SymbolSprite.svelte`）。探針看「卡在圖之上」要看包裝層的兄弟順序。
  - **`{#each}` 也一樣，而且開場截圖看不出來**（Tunnel Teller v41，12-25）：纜車吊桶一個一個上場，開場時就在的那幾個排在掛牌後面，十幾秒後才上場的每一個都蓋在掛牌前面，把遊戲名字遮掉；出包截圖和動態檢查都過了，是官方自查看別的項目時才看到。會增減的背景物件整組包進一個 `<Container>`；有東西會經過標誌、下注列或盤面時，出包前要連拍 75 秒（隔 7–8 秒一張）看那一塊，不能只看開場。
- **音效能不能播，用分析器量，不要用耳朵猜。** headless Chrome 拿掉 `--mute-audio`，攔 `AudioNode.connect` 到 destination 的節點接一個 AnalyserNode，每 50 ms 記 RMS（`wp-banandit/apps/PicklePanic/design/qa/review_1118/tools/audio_probe.mjs`，含靜音滑桿拉到底＝0 的檢查）。

## 審核分數讀得到（2026-11-24）

stakecli MCP `get_conversation`（team、game）回傳的 `thread.conversation.ratingProgress.averageRating` 是 3 位審核員的平均分（我們過審的多在 2.0–2.2，退件 1.44–1.89）；`get_game` 的 `rating` 只有 30／60 粗分級。標籤與評語 API 讀不到，要 Stone 從 Studio 貼。

## 直接叫 Codex 生圖（2026-11-25）

Stone 11-25 定：生圖單不再請他貼，Claude 用 `scripts/codex_imagegen.py` 直接叫（house-rules F1）。走法與坑：

- **沒有 MCP 這條路**：Claude 這邊沒接 MCP 伺服器；ChatGPT 附的 Codex（`/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`，PATH 上沒有 `codex`）也沒有 MCP 伺服器模式。直接呼叫 OpenAI 生圖服務要另外計費的金鑰，只能 Stone 自己建、自己填。所以用 `codex exec` 非互動執行，走 Stone 的 ChatGPT 登入，內建生圖工具不用金鑰。
- **`-i` 會吃掉後面所有參數**：`codex exec -i ref.png "提示詞"` 會把提示詞也當成圖檔，接著等 stdin、結束碼 1。提示詞前面一定要加 `--`。
- **不要在專案資料夾裡跑**：`stake-engine/AGENTS.md` 會叫 Codex 先同步 skills。腳本用暫存資料夾當工作目錄、`-s read-only`、`approval_policy=never`。**不要加 `--ephemeral`**：沒有對話紀錄就沒辦法核對（下一條）。
- **每張圖都對 Codex 自己的生圖紀錄核對**（Stone 11-25：正確比較重要）。`--json` 的輸出看不到生圖那一步，要看對話紀錄 `~/.codex/sessions/<日期>/rollout-*-<對話編號>.jsonl`：每張圖一筆 `kind: image_gen.generation`，寫著生圖模型實際收到的提示詞（`revisedPrompt`）、實際收到的參考圖（`inputImages`，路徑＋sha256）、透明底、狀態與存檔位置（`savedPath` = `~/.codex/generated_images/<對話編號>/exec-*.png`）。腳本只收「提示詞與檔案一字不差、參考圖路徑與指紋與順序都對、狀態完成、檔案在本次對話資料夾」的圖；其他放 `_rejected/` 附原因，該項標未完成。找不到紀錄＝一張都不收（Codex 改版換格式時會直接擋下，不會默默收圖）。
- **參考圖要用 `referenced_image_paths` 交給生圖工具才算數**：只用 `-i` 附在對話裡，Codex 看得到，生圖模型不一定看得到。手動貼的 FG 候選單（11-25）8 次生圖只有 4 次交了參考圖。腳本在指示裡逐字給路徑，並用上一條核對。實測：提示詞只寫「照參考圖畫」，參考圖是紫三角橘邊綠點，畫出來形狀與顏色都對。
- **生圖工具只收四個參數**：提示詞、參考圖路徑、帶入幾張對話圖、要不要透明底。**沒有尺寸參數**，尺寸由模型自己看提示詞決定（見下面「尺寸不聽單子」）。本機內建工具在 2026-11-30 相撲猴實測 `referenced_image_paths` **最多 5 張**；六張會在生成前直接被拒。共通畫風可寫進提示詞，或由 Claude 先準備合適的參考組合，不要把第六張偷偷漏掉卻沿用聲稱有六張的提示詞／manifest。
- **一項叫一次，不要把好幾項併成一次叫**（Stone 11-25：正確比較重要）。併起來省額度，但 Codex 比較容易把提示詞或檔名對錯。
- **費用與速度**：每叫一次都先讀約 12 萬 token 的技能檔（算在 Stone 的 ChatGPT 方案），同一項的候選放在同一次叫（同一張提示詞，不會對錯）；單張約 1.5 分鐘，同一次叫兩張實測 54 秒全部回來。一次只跑一批，不要平行。
- **尺寸不聽單子**（對台夫特第 1 批 91 張）：只有 1024×1536、1536×1024 照給；正方形一律回 1254×1254；長條最多到約 3:1（1920×300、2048×370、652×146 都回 2172×724）；1920×1080 回 1672×941；**接近正方形的會轉錯方向**（要 1024×924 橫的，回來多數是 1180×1330 直的）。所以提示詞要把構圖寫成在回來的比例裡也成立，收圖後由 Claude 縮放或裁切；`manifest.json` 的 `requested_size_match` 會標出來。
- **輸入圖跑到一半被改＝畫出過時的圖**（11-25 補畫單：15:36 開跑，15:53 另一邊重做了 3 張輸入圖，8 張照舊版畫，收圖對照表還拿新版去比）。腳本在 `manifest.json` 記每張用的提示詞與輸入圖 sha256，重跑時不符就判過時、移到 `_superseded/` 重畫（`--keep-stale` 只警告）；比對、驗收前先確認比的是 manifest 記的那一版。
- **畫完會跳 Mac 通知**（osascript，標題「Codex 生圖完成／未完成」、張數、退回數；`CODEX_IMAGEGEN_NO_NOTIFY=1` 關掉）。Claude 那邊靠背景工作的完成通知接手，接著做不等提醒（house-rules F1）。
- **透明底會保留**（實測 alpha 邊緣乾淨）；我們的單子仍照慣例用品紅底，由 Claude 去背。

## 量開場下載量（2026-11-26）

- **圖片不會出現在頁面的 resource timing**：pixi 8 在 worker 裡抓圖（`createImageBitmap`），`performance.getEntriesByType('resource')` 只看得到 html、字型、音效。相撲猴 v39 用它量只有 28 MB，用伺服器端記錄量到第一次轉前其實要 103 MB。
- 做法：試玩版用會記下每個 GET 的靜態伺服器開（ThreadingHTTPServer、`request_queue_size` 256，`do_GET` 先寫「時間、檔案大小、路徑」再交給父類別；範例在相撲猴 `design/qa/review_1126/報告.md`），探測腳本在「開場卡出現」「按開始後」各記一個時間點（`design/qa/review_1126/tools/load_probe.mjs`），再用時間點切開伺服器記錄。`stub*.js` 是試玩用的，不算。
- 本機秒數不是載入時間（探測腳本自己會等網路靜下來）；要秒數就用 MB 換算網速，或開 Chrome 網路節流實測。
- 包大小的固定檢查是 preflight B11；遊戲自己的 build 閘門可以用相撲猴的 `design/slim_assets.py --check`（大 PNG、大 WAV 回到 static 就擋）。

## 拍片與找局的小陷阱（2026-11-26）

- **大圖縮很小會鋸齒**：pixi 沒有 mipmap。256 px 的獎牌圈畫成約 33 px、2 倍解析度的繩子在畫面上被縮成一半，邊緣都會閃、會糊成條紋。產圖時先用 Lanczos 縮到畫面大小的 1–2 倍（相撲猴計數圈 64 px、繩框 1.25 倍遊戲單位），再放大一格 1:1 的截圖檢查。
- **`film.mjs` 把語言寫死成 `lang=en`**；在 `params` 後面再加一個 `lang=de` 沒有用，因為讀網址參數時取的是第一個。要拍德文、俄文等長語言，用 `play_matrix.mjs --lang de`（或計畫裡 scene 的 `"query": "lang=ru"`；舊的是相撲猴 `design/qa/review_1126/tools/film_lang.mjs`）。字放在框裡的元件，至少要拍 en、de、ru。
- **指定局號**：試玩版的 `stub-data.js` 最後有 `window.__STUB_CATALOGUE__`，依模式列出有名字的書（例：`BASE.level3` 是會打到 FG 滿級的那局，`BASE.scatter3` 是 3 個 Scatter）。要找有預中的局，在 `stub-data.js` 搜尋 `"anticipation":[0,0,1,2,3]`，往前找它所在的 `"books":{"<id>":` 就是局號，用 `window.__stub.force(<id>)` 指定。`play_matrix.mjs` 的計畫可以直接寫條件（`dead`、`pay>=25`、`max`、`event:freeSpinTrigger`、`cat:scatter3`、`winlevel:each`），它從試玩資料挑局並把局號記在 report.json。
- **蓋掉舊元件做示意圖**：從它出現之前那一格裁一塊乾淨的背景貼上（相撲猴 FS 計數牌約 14.4 s 才淡入），再把新版疊上去，背景就不會透出舊的東西。


## 直式切回橫式的遮罩生命週期（2026-11-27）

酸黃瓜逐尺寸驗收發現：父 Container 還在，`{#if portrait}` 的 `<Graphics isMask>` 卸載時，pixi-svelte 的 Graphics 清理只 destroy 圖形，沒有把父層的 mask 清空。下個橫式 frame 會讀到 destroyed Graphics，報 null uid／renderPipeId／containsPoint，連選單都失效。遊戲內修法是遮罩常駐：`isMask={portrait}`、`visible={portrait}`，橫式時明確解除遮罩；不要靠重新整理繞過。例：`wp-banandit/apps/PicklePanic/src/components/Mascot.svelte`。驗：同一頁直→橫→直來回、再下注、開選單與購買；單獨冷開各尺寸抓不到這個問題。

## QA 工具不要把自己的限制當成遊戲錯誤（2026-11-27）

- **開場提示會翻譯**：只搜尋 PRESS／TAP 的 boot 工具會卡在已載好的德文／俄文畫面。辨識 PressToContinue 的固定元件特徵或實際載入狀態，再等盤面；不要無限重點中心或靠固定睡眠。
- **Popup 有隱藏量測副本**：`querySelector('button.buy')` 可能選到它；按鈕內還有價格 span，完整文字也不是只有 BUY。用 viewport 內有尺寸、且 `button.contains(document.elementFromPoint(cx, cy))` 的實際頂層按鈕，原生點擊後才驗確認卡與零 play。不要用 DOM 重複文字推斷畫面真的有兩個面板。
- **Chrome 158 的 worker 節流指令**：酸黃瓜的 image worker session 對額外的 `Network.emulateNetworkConditions` 回 Not supported。先用支援的 page profile，報告實際套用範圍；不要宣稱每個 worker 都已單獨節流，也不要把工具錯誤算成產品錯誤。冷載入時間包含本機解碼／GPU、QA fixture 開銷，應和實際傳輸 bytes 分開記，不能只因檔案變小就宣稱載入變快。

## Python 子程序的 CPU 架構與 rAF 起始時間（Hard Time，2026-11-27）

- 這台 Mac 的 `/usr/local/bin/node` 是 universal binary；由 Rosetta Python 啟動時可能選 x64，接著 Vite 找不到只安裝 arm64 的 `@rollup/rollup-darwin-arm64`，產生整批假的 Svelte config errors。不要重裝整個 workspace 或刪 node_modules。先印 `process.arch`；直接從原生 shell 執行，或在 QA runner 指定 Codex runtime 的 arm64-only Node。`pnpm` 的 fallback 另可能觸發自動 install／NO_TTY，不應為了跑既有檢查而接受清空 modules。
- rAF 回呼帶的是該幀時間；在繁忙的同一幀中，效果稍晚才用 `performance.now()` 記起點時，第一個 `(now-started)` 可能是負的。淡入淡出進度要夾在 `0..1`，不能只 `Math.min(1, ...)`。Hard Time 的淡出曾因此超過 1，RGB 內插變負值，Pixi 丟 `Unable to convert color`。修時間邊界，不能只吞例外或把壞色彩轉白。
- Hard Time 的購買確認頁按關閉會回到購買清單；跨尺寸 QA 要循環退出兩層，直到真正沒有可見 popup。`Popup` 有隱藏量測副本，原生點擊前要驗 `elementFromPoint`，不能只看 bounds。

## 社交用語也包含 aria-label（Hard Time，2026-11-27）

`BetStepper` 的畫面只有 CSS 加減號，卻在 `aria-label` 留了 `Increase bet` / `Decrease bet`。舊 static guard 先刪掉全部 HTML tag，因而漏掉屬性；runtime `social_text_audit.js` 正確抓到。模板字串閘門在去掉平衡的 `{…}` 後，也要逐一掃 literal `aria-label`、`title`、`alt`、`placeholder` 與 pixi `text` 屬性。先用原本的錯誤標籤確認 FAIL，修後才當 PASS。加減號的語意標籤可重用既有 i18nDerived 的各語系 BET／social PLAY，不要另留只翻英文的賭博詞。Hard Time 的修正與 canary 在 `design/qa/review_1127/`；同類 Capo Nostra 已有核准版，因此按 H1 不改它。

## 2026-12-04 Tunnel Teller 大廠水準優化學到的
- **打包版節奏 A/B**：同一個 stub、同一個書號，量 stub 印出的 `/wallet/play` 到 `/wallet/end-round` 的時間＝那一局整段演出長度。舊版用 `_upload_backups/<Game>-stage-*.tgz` 解出 frontend、複製 stub.js／stub-data.js、在 index.html 插兩行 script，開在另一個埠就能並排量。工具 `new-games/tunnel-teller/polish-1204/tools/timing.mjs`（沒中獎的局不打 end-round，會等到逾時，別放進去）。
- **背景物件依底圖座標擺**：物件寫成底圖 px（cover 縮放），執行時算每樣的最大範圍（擺動、光暈、行程），碰到盤框、人物「實測伸手範圍」（CAST_ART，不是整條 inner–outer 帶）、下注列就不畫；窄螢幕少一樣，不會躲到盤面或人物後面。範例 `wp-banandit/apps/TunnelTeller/src/game/backgroundScene.ts`＋`components/Background.svelte`（DEV 有 `window.__ttScenery` 可印每個尺寸畫了哪些）。preflight A6 只認檔名（`backgroundScene`／`*Life.svelte` 等），換名字會被當成沒有背景動態。
- **大獎可點掉時，角色的慶祝收尾要跟著重排**：handler 把 act.end 提前，Cast 若只在開始時排一次 win_big_end，角色會多舉 3 秒以上。Tunnel Teller `Cast.svelte` scheduleClose 監看 act.end。
- Codex 生的物件在洋紅底上，鏈環、圈內的封閉洋紅孔洞也要去掉（面積 >12 px 就算背景），否則吊燈鏈子裡會留粉紅。

## 手機記憶體量測與 pixi-svelte dist（相撲猴，2026-12-06）

- **`ResizeObserver` 的回呼裡不可以改被觀察元素自己的大小**（One Part Missing 12-28）：Safari 核心會在 window 丟一筆 `Script error. @:0:0`（沒有檔名、`ev.error` 是 null），Chrome 的主控台不顯示，所以只有手機記憶體探針（`lastErrs`）看得到。改成回呼裡 `requestAnimationFrame(measure)`，拆掉時一起 `cancelAnimationFrame`。查法：在暫存複本的 `CAPTURE_TAG` 包一層 `ResizeObserver` 記時刻，看錯誤前最後一筆是誰。鎖屏量法（probe_occ.py）本身不會產生這筆（Sold to the Swan 同法 0 筆），看到就是遊戲的。**反過來不成立**：同一包用一般量法（螢幕沒鎖）讀到 0 筆，所以舊的 `phone-memory.json` 寫 `errs: 0` 不能證明沒有；要用鎖屏量法加記錄（`new-games/lake-thing/qa/tools/webkit_errors.py`）重量一次才算。只用 `transform: scale` 縮放、不改版面大小的寫法不會觸發。
- **遊戲吃的是 `packages/pixi-svelte/dist/`，不是 `src/lib/`。** 改了 src 要同步 dist；這台的 `svelte-package` 在 TypeScript 7 下壞掉（`fileExists` 錯誤，`--types false` 也一樣），12-06 是用 esbuild 編 `.ts`、手寫 `.d.ts`、`.svelte` 直接複製。`dist/` 在 `.gitignore` 裡，只有部分檔案被強制追蹤：**新檔（例：`dist/textureMemory.js`）commit 要 `git add -f`**，不然別的 worktree 拉下來會缺檔。
- **手機記憶體只能用 WebKit 量，桌機 Chrome 不準**：Chrome 用 WebGPU、程序分法不同。`scripts/phone_memory_probe.py` 用 WKWebView＋私有 `_setOverrideDeviceScaleFactor:` 開成 3 倍，量 `footprint`。每筆樣本附前幾大類：`IOSurface (graphics)`＝已解碼的圖（ImageBitmap）、`IOAccelerator (graphics)`＝GL 貼圖、`JS VM Gigacage`＝typed array（`getImageData`、音效）、`WebKit malloc`＝canvas 等。
- **同一包每次差 ±100 MB 以上**：stub 隨機抽局，轉到大獎或特色的那次會短暫多幾百 MB（幾秒後回落）。比較兩版要固定亂數、同一套局；預算不要訂在修好那版的平均值上。
- 視窗要在螢幕上（隱藏會被節流），一次只跑一個；量測期間把內建瀏覽器裡開著的遊戲關掉。
- **螢幕鎖定（或關螢幕）時量不到**（Tunnel Teller 12-06 10:30）：WKWebView 被當成被遮住，遊戲停在工作室 logo——數字低得不合理（閒置 ~680 MB）、`tex` 只有 1 張、`nodes` 30、三個面板都「沒打開」。先查 `ioreg -n Root -d1 | grep CGSSessionScreenIsLocked`。不要叫醒或解鎖螢幕；可用一份關掉 WebKit 遮擋偵測的 wkmem 暫存版（`_setWindowOcclusionDetectionEnabled:` 傳 NO），`phone_memory_probe.py` 本身不改、只換 `BIN`，**而且先拿一款已量過的遊戲校準**（Pickle Panic：差 ≤40 MB；Tunnel Teller 12-25：鎖屏低 23–49 MB，所以離上限不到 50 MB 時要等解鎖重量），在 phone-memory.json 的 note 寫明量法。

- **「規則面板沒打開」可能是開場卡還在載入**（Sold to the Swan 12-25）：探針第 25.5／28 秒點開場卡，那時還在 LOADING 就點不掉，後面全部量到開場畫面。先看 `phone-memory_shots/2_rules.png` 是不是開場卡；是的話量載入時間，不要只當成機器忙重跑。這款的原因是開場卡的雲用 `left` 做動畫：WebKit 每一格重新排版、連 `filter: drop-shadow` 一起重畫，載入 36 秒；改 `transform`、說明牌改 `box-shadow` 後 9 秒內可點（圖約 3.5 秒處理完）。**網頁元素的無限動畫只動 `transform`／`opacity`；裡面有東西在動的框不要用 `filter`。** 同一台機器上 Tan Lines 約 12 秒內可開始，可當對照。
- **試玩 stub 太大會把手機記憶體灌高**（Tan Lines 12-17）：探針把 `--stub-from` 的 `stub-data.js` 整份載進同一頁，JSON 解析後算在 `WebKit malloc`。Tan Lines 的 stub 69 MB（6×6 大格的 FG 書很大；別款 10–15 MB），回收後閒置 1168／規則 1291 MB → B16 FAIL；主遊戲書全留、其他模式只留目錄局＋12 局的 11.9 MB 版（探針只玩主遊戲）量到 981／1091 MB。stub 超過約 20 MB 先看 `ls -la dist/*-playtest/stub-data.js`，照這個縮法另做一份給探針，兩組數字都記在報告；探針本身、預算不改。

## 可變字型在 WebKit（iPhone）畫錯粗細（Starboard Sweetheart，2026-12-06）

- **@font-face 的 `font-weight` 範圍不可超出字型檔的 wght 軸。** Josefin Sans 可變檔的軸是 100–700、預設 100 Thin，宣告寫 `100 900` 時，WebKit（Safari、所有 iPhone）把要求的 800 畫成 100 Thin：手機上每個標題、標籤、canvas 字都變細線；Chrome 正常，所以桌機截圖看不出來。用 `phone_memory_probe.py` 的五張截圖（WebKit）才看到。
- **同一個 family 的替代字面（例如 `unicode-range: U+00D7` 拿別的字型補 ×）要和本體用一模一樣的粗細範圍。** 範圍不同時，要求 800 只挑到替代字面那組，Chrome 會把整行標題改用下一個 family（Starboard 修第一次時標題變成 Nunito、破折號變長、行距變大）。
- 最穩的做法：可變字型轉成幾個靜態檔（fontTools `instancer`，Starboard `design/make_static_fonts.py`），每檔一段粗細範圍、替代字面同範圍；可變檔留在 `design/fonts_src/` 不上傳。驗證：同一頁在 WebKit（`~/.cache/phone_memory/wkmem`）和 headless Chrome 各截一次，新舊字形、寬度要一致。
- 宣告範圍**比**軸窄（例如 Saira 宣告 300–700、軸 100–900）沒有這個問題。換字型時用 fontTools 讀 `fvar` 核對每個 @font-face。

## 角色複查閘門把檔名含 cast 的介面檔也算進去（Static Shift，2026-12-07）

- `ship.sh` 開頭的 Claude 角色複查閘門（house-rules B18b，`qc-hub/claude-review/check_pipeline.py`）指紋包含 `src/game`、`src/components` 底下**檔名含** cast／motion／timeline／animation／figure／mascot／character／sumo／hypno／dragon／bookeventhandler 的檔。`BroadcastHeading.svelte`（廣播標題，broad**cast**）只改 CSS 也會讓指紋變掉，打包停在「動畫／貼圖／播放程式已變更，缺少這版的 Claude 報告」。
- 只是介面樣式時，不要為此跑 API 複查；把樣式寫在呼叫它的元件裡（Static Shift：`ModalBuyBonus.svelte` 用 `.menu :global(.broadcast-heading.broadcast-heading)`，雙寫 class 壓過子元件的 scoped 規則），被點名的檔還原。先用 `pipeline.py` 的 `content_hashes` 把那個檔換回備份算一次，確認指紋回到紀錄值、只差它一個。
- 不要改閘門的關鍵字規則來繞：指紋輸入一改，每款的紀錄都會失效。

## 複查 run 不可手動刪（Static Shift，2026-12-15）

- `qc-hub/claude-review/reports/<game>/<stamp>/` 每份 0.5–0.7 GB，但後面的 run 對「證據逐格相同」的動作是**沿用**：`report.json` 只記 `reused_from` 那份 run 的路徑和原始回覆檔名，不複製。手動 `rm -rf` 一份被沿用的舊 run，閘門（check_pipeline）照樣過，但原始 API 回覆就沒了、證據鏈斷掉，之後每次自動 prune 都回 0 份（它發現沿用的回覆找不到就整個不刪，避免再斷一次），報告越積越多。
- 清理只用 `pipeline.py prune [--dry-run]`，或讓 `after-render` 查完自動清（它會先把被沿用的回覆複製到最新那份再刪舊的）。這兩條都只刪「比驗收引用那份更舊」的 run（H7）。
- 已經斷了：**`--force` 不夠**——它只略過「內容沒變」的捷徑，每段仍拿上一份 run 當基準、證據逐格相同就照樣沿用（Static Shift 12-15 16:24 實測：24 段全沿用、鏈還是斷的）。要讓它沒有基準：把 `~/.config/stake-animation-review/last-reviews.json` 裡這款的路徑先備份、改成不存在的路徑，再跑 `pipeline.py after-render <game> --force`，全部段落重新送審（Static Shift 兩隻 24 段約 1 USD），查完它會把新 run 寫回這個檔、自動清掉 5 份舊 run。

## Spine 4.x IK 時間軸的鍵沒寫 softness＝0（Ahoy Sweetheart，2026-12-15）

- `SkeletonJson` 讀 IK 時間軸的每一個鍵：`softness` 沒寫就是 **0**（`bendPositive` 預設 true、`compress`／`stretch` 預設 false），**不是**沿用約束本身的設定值。腳本只寫 `{"mix": 1}`／`{"mix": 0}` 的鍵，播到那段時會把軟 IK（腳站直、目標放在搆不到的地方、softness 60 上下）變成硬 IK。
- 甜心的蹲低（`new-games/yacht-party/art/cast/tools/add_ready.py`）：從待機混進來的 2–3 格腿一下子打直，0.16 s 交棒給解好的角度時膝蓋一格跳 10–14 骨架單位；站起來混回待機時也反向跳一次。是 Claude 複查的量測候選抓到的（第二輪判非缺陷，自己量才確認），關節逐格表與縫隙量測都看不出來。
- 寫 IK 鍵一律帶上約束自己的 `softness`（還有用到的 `bendPositive`／`compress`／`stretch`）。改完用每 1/120 s 的骨頭末端位移掃整段「待機 → 蹲 → 站 → 待機」：只有混接本身的量（甜心修後 ≤0.9，待機 0.5），沒有單格跳動（工具 `new-games/yacht-party/qa/2026-12-15-spin-charge/tools/cycle.mjs`）。
- 反過來的情況：**硬 IK（softness 0）的目標從搆不到回到搆得到時，打直的手肘會一格彎下去**（Static Shift DJ 指盤面 gaze，12-15，複查確認後上臂單格 24 px）。量法同上，每 1/120 s 掃手肘位移找單格尖峰；修法是只在回收那 0.1 s 把該 IK 的 softness 從 0 拉到 20–30 並維持到段尾（搆得到時不改姿勢；指出去那段保持 0，手臂照樣打直）。工具 `wp-banandit/apps/StaticShift/design/cast_v2/ready/soften_gaze_ik.mjs`。

## 共用實機錄影工具 play_matrix.mjs 的坑（2026-12-15）

工具說明在 packaging.md §7c；這裡是做它的時候踩到、會在別的拍法上重演的事。

- **第 1 秒的載入畫面可能還是全黑**：Hairpin 橫式 1 秒已經畫出載入器，直式 390×844 同一秒整張黑。固定在 1 秒拍會得到單色圖，被當成「空白截圖」判 FAIL。改成 1 秒後每 300 ms 重拍、PNG 大於 寬×高／100 位元組才收；到載好都沒有就留最後一張，總覽只記註記不判 FAIL。
- **死局不會打 end-round**：0 倍的局只有 `/wallet/play`，沒有 `/wallet/end-round`。用「等 end-round 後 3 秒」收片的寫法，死局要靠 `secs` 上限收（`film_round` 原本就這樣）；不要把「沒 end-round」當成卡住。
- **強制的 book 要和遊戲實際送出的模式同一個**：`__stub.force(id)` 只在遊戲送來的模式的 `DATA[mode]` 裡找，找不到就**默默**換成隨機局。購買模式的局要先走購買流程讓遊戲送 BONUS，再按；play_matrix 會比對實際模式，不一樣判 FAIL。
- **不要加 `--hide-scrollbars`**：規則、賠率表、購買面板的捲軸是遊戲自己畫的樣式，藏掉不只少一條捲軸，文字欄變寬、換行也跟著變（Ahoy 390×844 規則頁和存檔整頁不同）。`package_ui_shots.mjs` 與 `film_shots2.mjs` 都沒藏；`bounty-blade/.../cdp_lib.mjs`（`film_round` 借用的）有藏，拿它的截圖和閘門截圖比會對不上。
- **screencast 要先拿焦點**：照 `cdp_lib.mjs`（film_round／cap 家族）先送 `Target.activateTarget`＋`Page.bringToFront`＋`Emulation.setFocusEmulationEnabled`，screencast 才維持全速；新寫的錄影腳本漏了這三個，格數會和舊片對不上。
- **`verify_package.py --ship` 換了包就停在 ship.sh**（12-21 Tunnel Teller v38，第一次真跑）：ship.sh 結尾自己跑 preflight，剛換的包 B16／B17／B23 還是舊包的量測 → 「手機記憶體／下注列／按鈕反應量的不是這一包」FAIL → ship.sh exit 1 → verify_package 不往下量。照做：先 `--ship` 建置打包（看 ship.log 只有這三項 FAIL；B23 是 12-26 加的），再**不帶 `--ship`** 重跑一次，它會量 B16／B17／B23、截圖、preflight。ship.sh 寫完 `src/dev/devBooks.json`（開發用假伺服器資料，內容通常不變）會讓 preflight 多一條 B3「src 比 build 新」WARN，同輪 B3「暫存包＝目前 build」PASS 就沒事。
- **`verify_package.py` 的每一步是在 `<app>` 資料夾裡跑的**：命令列給的相對路徑要先轉成絕對路徑。`--ui-steps` 原本沒轉，play_matrix 找不到檔、兩段 `@ui` 失敗，整步不記指紋，下一輪又整個重拍（12-15 修好；package_ui_shots 那步同一個 bug 一起修了）。play_matrix 現在遇到不存在的 `--ui-steps` 一開始就停。
- **60 fps × 150 s 約 1 GB**：大獎、FG 整段用 `gap: 110`（每 110 ms 留一格）；`nth` 只能整數倍降，`gap` 才控得住長片的大小。拍完 H7 照樣當輪刪逐格，只留總覽。

## 角色驗收一條龍 cast_gate.py 的坑（2026-12-15）

工具說明在 house-rules G6b 與 `scripts/cast_gate.py` 開頭；這裡是做它、證明它和一支一支跑一樣時踩到的事。證明與數字在 `docs/verification-speedup-2026-12-14.md` §8。

- **`seam_check.py` 平手時記哪一層，每次跑都可能不同**：它用 `max(set(who_), key=who_.count)` 決定「被哪一層切到」，兩層票數一樣時看 Python 的雜湊種子（每次啟動都不同）。Obsidian 11-13 晚版同一條路連跑兩次，FG 只跑 cast＋idle 兩段就有 8 行層名不同；群數、位置、像素數、長度不變。比對兩次結果時看數字欄、不看最後的層名；要逐字相同就兩邊都設 `PYTHONHASHSEED=0`（這樣舊方法和 cast_gate 逐字相同，只差印出的總覽路徑）。工具是 Delft／Obsidian 那份，沒改。
- **`silhouette_diff.py` 只比兩邊都有的格**：新版多出的動作段（Hairpin 12-15 的 ready／ready_loop／ready_end 93 格）沒有上一版可比、不會出區塊；0 區不代表新動作沒問題。cast_gate 在細節列出這幾段，算「要看」，只靠每 0.12 秒逐格表看。
- **`limb_pose_dump.mjs` 的 JSON 記了骨架的絕對路徑**：從不同地方解壓同一份備份，dump 檔雜湊就不同（Hairpin 等價比對唯一的 2 個不同檔）；比對內容時把 `skeleton` 欄拿掉。
- **check_limb_pose 是照 spine-motion-kit 的手量的**：Delft 舊 rig 的叉腰手、握杖手比前臂窄，1280 個手×格全旗標（手腕寬比 0.44、0.65 < 0.72）。那是工具在這種畫法上的判定；不為它改門檻，這種 rig 的手照 B8 人工逐格看過，在驗收紀錄寫清楚是哪種手、為什麼不適用。
- **第一次全跑不比一支一支叫快，省在第二次**：兩隻角色、手部＋A17＋輪廓＋0.12 秒表第一次全跑 Static Shift 17 分、Hairpin 13 分、Tunnel 18 分（shell 一支一支叫是 16／15／19 分），時間大多在 60 fps 輪廓比對；省的是沒變就沿用（Tunnel 第二輪 0.2 分）和基準同一份檔不算圖（Tunnel 0.7 分）。輪廓比對新舊兩版每格一張（約 700 KB），一隻角色約 1 GB 暫存，`_work` 跑完就刪（H7）。
- **0.12 秒表在 0.5× 一張總覽只放得下兩、三格**：Static Shift 一隻 103 格→52 張、Hairpin 107 格→36 張、Tunnel 90 格→45 張。0.5 是量過的：Static Shift 打包版 1920×1080 人物每骨架單位 0.48 CSS px（2560×1440 是 0.64、1366×768 是 0.34；用 bar_audit 同一套 headless 讀 `ss-cast-*` 節點的 worldTransform）。別款人物在畫面上比例不同就先量再在 `cast_gate.json` 設 `sheet_scale`（遊戲裡多大就用多大，1:1 才看得到缺陷）；不要為了少看幾張調小，也不要叫 contact_sheet 縮圖。

## 第一次用到才卡的 GPU 停頓怎麼量（Ahoy Sweetheart，2026-12-15）

- **無頭 Chrome 在這台也拿到真 GPU**：`--headless=new` 的 WebGPU 拿到的是 apple metal-3，不是 SwiftShader 軟體繪圖。「無頭版卡、真機不會」不能當結論，要在真 GPU 上量（`new-games/yacht-party/qa/2026-12-15-first-spin/tools/gpu_probe.mjs`：有畫面的 Chrome、全新設定檔、`--pref webgl|webgpu`）。
- **卡多久看快取冷熱**：著色器與管線第一次編譯的成本，看 `DARWIN_USER_CACHE_DIR/com.google.Chrome.helper/com.apple.metal` 與 Chrome 自己的 GPU 快取。同一處停頓量到 18–186 ms 不等，要多跑幾次（冷熱都要有），看最長那格。移開快取資料夾做冷測，量完放回去。
- **錄影會拖慢計時**：DPR 2 開 screencast，一格會被拉到 1.4 秒。計時用不錄影的那幾次；畫面證據另外用慢速時鐘錄（`film_dev.mjs`）。
- **剖析器開始的那一格本身會卡**：`Profiler.start` 要在停頓前一秒以上就開，否則量到的是剖析器自己。
- **點很多的 Graphics 遮罩自己有一支著色器**：15 個圓角矩形畫成一個 `isMask` Graphics，點數超過合批上限，第一次畫時要另外編譯一支程式（WebGL 看得到 `getProgramParameter` 在主執行緒）。預熱時要畫**同一個**遮罩形狀、同一組濾鏡、同一個縮放，只畫一格或一張貼圖不夠。
- **預熱要放在畫面完全被蓋住的時候**：Ahoy 第一次把預熱放在 BONUS 盤掛上的那一刻（轉場第 3.25 秒），冷快取時那一格卡 352 ms，超出了白牆不透明的時段。改成在白牆全不透明的 3.05–3.25 秒之間，以 1% 透明度畫一次，代價（22–55 ms）就整個藏在牆後面。

## 角色檢查與裁圖的兩個坑（Hard Time，2026-12-23）

- **裝了換圖之後，舊的網格檢查可能一跑就中斷**：Hard Time 老大加了三張換圖（網格）後，`check_spine_motion_cast.mjs` 因為「裝上的圖不是網格」直接丟例外，沒有人發現那一關從此沒過。加圖、加槽之後，把這款自己的檢查全部重跑一次，看最後一行真的是 PASS；修好後在老大身上抓到 16 個摺過去的三角形。
- **裁角色圖不要用 `getbbox()` 直接裁**：alpha 1–2 的點看不到，但會被算進範圍，人物變小、離地。先用 alpha 門檻（40）再取範圍。
- **`check_limb_pose.py` 把半透明的接觸陰影當成手**：手骨上最濃不到 200/255 的層現在當陰影跳過，輸出會列出跳過哪幾層；列出來的如果是真的手，就是圖太淡，要查。判定沒變的證明：掃過各工作樹 20 個角色圖集（18 個別款＋拳手一張都沒有；只有技師的 `shadow_l`／`shadow_r`／`shadow_push`），反向測試把技師的手轉 35°，照樣 FAIL（241 個手×格）。

## 檢查和上傳不可以串在同一個指令（Tunnel Teller，2026-12-25）

長按測試有三項沒跑到（工具在下注列上找不到 `bar:menu`、`bar:auto`，回報 FAIL），但背景指令最後接了 `echo`／`tail`，結束碼是 0，我又把「看結果」和「上傳發布」寫在同一條指令，等於沒看就發布了。補跑都過，是運氣。

- 檢查的結果讀完、判斷過，才下上傳指令；兩件事分兩次。
- 背景跑檢查時保留它自己的結束碼：先 `code=$?` 再 `tail`，最後 `exit $code`。
- `held_space.mjs` 說 `no bar:menu label` 是工具要你給按鈕位置，那一項等於沒測。Tunnel Teller 1000×452 用 `--menu 0.2906,0.896 --auto 0.7917,0.857`，跑完打開截圖確認面板真的有開。

## 驗包卡死會占住瀏覽器鎖（Here Be Snails，2026-12-25）

`bar_audit.mjs` 和它開的無頭 Chrome 之間的 WebSocket 斷了（`lsof -p <node>` 只剩 LISTEN、沒有已連線的 TCP），送出去的指令永遠等不到回應，程式也沒有逾時。結果卡了 6 小時，占著 `~/.cache/stake-verify/browser.lock`，Tan Lines 的驗包排不進來。

- `verify_package.py` 現在每一步 40 分鐘沒有任何輸出就停掉那一步和它開的瀏覽器，記 exit 124、不記指紋、不沿用（`VERIFY_STALL_SECS` 可改；目前最慢的正常步驟是 1,193 秒）。
- **為什麼斷**：Node 24.16 內建的 WebSocket 收到解壓後超過 4 MB 的單一訊息就直接斷線（寫死在 undici，不能調），1920×1080 的細紋理 PNG 轉 base64 會超過（Here Be Snails；Tunnel Teller 3.06 MB 的圖只差一點）。每次都停在 `Page.captureScreenshot`，看起來像偶發當機，其實每次都會。`bar_audit.mjs` 改成大圖走 JPEG 95 再用 `sips` 存 PNG，連線一斷就 exit 4。`package_ui_shots.mjs`、`play_matrix.mjs`、`record_clip.mjs` 的 `shot:` 還是直接拿 PNG：用到 1920×1080 或 2 倍像素時照同一個做法改。
- 直接叫工具（不經過總控）時沒有這層保護：背景跑的時候自己看輸出檔的時間，正常兩三分鐘的步驟超過 10 分鐘沒有新檔就是卡住了。
- 只等「完成通知」不夠：估一個時間上限，過了就去看。

## 上傳腳本加 `--help` 會真的上傳發布（Sold to the Swan，2026-12-28）

`new-games/*/qa/upload_publish.py` 不認得的參數直接略過，所以 `--help`、打錯的旗標都會跑完整套上傳＋發布。12-28 誤跑一次，剛好沒有檔案變動，版本沒變。

- 想看用法就讀檔案，不要執行；想看計畫用 `--dry-run --only front`。
- `early-bid` 那支已加防呆（不認得的參數就印說明並停）。`aurum-tower`、`fishnet-fatale`、`hypno-monkey`、`lake-thing`、`marginalia`、`tan-lines`、`yacht-party` 七支還是舊寫法；複製新的一支時從 `early-bid` 複製。

## 會換格數的網格一定要設 batchMode（Tan Lines，2026-12-29）

pixi 8.8.1 預設把 100 點以內的 `MeshGeometry` 併批、超過的單獨畫。同一個 `Mesh` 換了大小不同的網格，而那一格剛好重建繪圖清單時，引擎用舊的方式加進去、用新的方式更新，丟出 `Cannot read properties of undefined (reading 'setTexture')`。這個例外會停掉整個繪圖迴圈：**畫面全黑、不會恢復，但按鍵和下注照常送出**。

- 寫法：每張 `MeshGeometry` 都設 `geometry.batchMode = 'batch'`，換網格時再設 `mesh.parentRenderGroup.structureDidChange = true`（照 `WarpSprite.svelte`）。12-29 查過各款，只有 Tan Lines 的 `drawnMesh.ts` 漏設（12-24 起，v16 也有），v17 修好。
- 平常很少發生（154 頁自查才 1 頁），正常速度玩幾十手看不到。重現工具 `new-games/tan-lines/qa/1229-smooth/crash.mjs`：`SWAP=1 HICCUP=1` 時 v16 是 20 次黑 6 次。
- **自查比對工具原本漏掉**：整頁變黑只被列成「多一個主控台錯誤」，頁面判定還是沒問題。`new-games/tan-lines/qa/1228-selfcheck/compare.py` 已加「截圖全黑」和「丟過例外」兩項；下一款複製比對工具時從這份複製。
