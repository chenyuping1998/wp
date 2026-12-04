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

## 工作樹與 git

| 樹 | 分支 | 裡面的遊戲 |
|---|---|---|
| `wp/` | `capo-turf-hardtime` | Capo Nostra、Turf War、Hard Time、Deadwood Express（Capo 系） |
| `wp-banandit/` | `go-banandit` | Go Banandit、Sushi Monkey、Pickle Panic、Static Shift、Sumo Monkey（Banandit 系） |
| `wp-hypno/` | `hypno-monkey` | Hypno Monkey（Medusa Gaze 系） |
| `wp-dragon/` | `dragon-tide` | Dragon Tide（Hypno 系） |
| `wp-alchemy/` | `alchemy` | Wild Alchemy（Hard Time 系） |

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
- 打包好的 bundle 沒有 dev 掛鉤（`window.__ef` 之類），`replay_cdp.mjs`／`shot_ui_cdp.mjs` 開不了選單。要看 build 出來的東西是不是真的能玩，用只送鍵盤與滑鼠的腳本對 playtest（`new-games/wild-alchemy/qa/built_play_cdp.mjs`：點掉開場卡、按空白鍵轉幾局、記錄例外、HTTP 錯誤與連到的主機）。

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
- **不要每次從頭寫。** 兩支現成、無 npm 相依的 CDP 腳本，複製來改遊戲名與就緒條件就能用：
  - `new-games/sea-dragon/qa-1110/timeline_cdp.mjs`（184 行）：開 headless Chrome → 等遊戲就緒 → 點掉 loading → 播一本 dev book → 印出事件匯流排每一拍的秒數，可在指定事件後 N 秒用 pixi 取圖（`--snap-on`／`--snap-at`）。拿來對時間軸。
  - `new-games/wild-alchemy/qa/replay_cdp.mjs`（362 行）＋ `make_sheet.py`、`trace_to_timeline.py`：重播一本 book，`--every N` 每 N 秒取圖、`--probe` 記錄轉輪狀態，排成縮圖總表。拿來看整局表演。說明在同資料夾 `README.md`。
  - 重播進行中不要改該 app 的 `src/`（Vite 重載會清掉頁面狀態）。
- 它吃約 85% CPU：兩次取圖之間 `app.ticker.stop()`；**build 前一定要先 kill**（沒關的話 35 秒的 build 會變 10 分鐘以上）；做完就 kill。
- `javascript_tool` 單次 45 秒逾時：長流程用 `window.__job = (async()=>{…})()` 丟出去再輪詢。
- 自動點「continue」要等提示出現 2–3 秒後，不然 FG 開場卡還沒發完就被跳過。
- pixi v8 沒有 `worldAlpha`，要自己沿 parent 鏈乘；找元件用 `visible` 過濾。

## 記憶體：這台是 8 GB

- **吃記憶體的工作先講再做，而且一次只跑一個**（Stone 10-03：三個 stub 產生器＋平行 build 把 swap 推到 19.7/20 GB，卡了一小時）。吃重的有：`build_playtest_stub_data.py`（整包 books 讀進記憶體，單次到 13 GB）、數學模擬與最佳化、同時 build 多個 app、headless Chrome 批次、角色網格工具（tri_scan、多程序渲染）。
- 開始前 `sysctl vm.swapusage`；swap 已高就先回報，不要硬疊。
- 省記憶體的路：數學沒變就 `SKIP_STUB=1 ./design/ship.sh`；stub 用串流寫法（只留抽樣到的 book id），不要整包載入；渲染工具單程序、貼圖先縮到輸出大小、只保留極值。
- **數學模擬每個 worker 會把整批 books 留在記憶體到最後**（Dragon Tide 11-10：FG 購買 3 worker × 16,666 局，swap 18/18.4 GB，寫完檔後卡在 `write_library_events` 40 分鐘；那次實際 97 分鐘裡 CPU 只算了 14 分鐘，其餘都在換頁）。一局免費遊戲的 book 在 Python 裡約 **270 KB**（11-12 量 Dragon Tide、Wild Alchemy），所以 **worker 數 × batching_size × 270 KB ≤ 約 1.5 GB**：4 個 worker 配 `batching_size = 1250`，並選能整除「局數 ÷ worker」的批次（除不盡時 SDK 會少跑幾局，例如 99,999、49,998；11-12 起 `run_sims.py` 會警告）。worker 不要超過 8（這台 8 核）。11-12 已改：dragon_tide、wild_alchemy、hypno_monkey、StaticShift、SumoMonkey、hard_time、turf_war；已上線的（capo_nostra、deadwood_express、GoBanandit、SushiMonkey、PicklePanic）和其他舊遊戲的 `run.py` 還是 10 worker × 5,000／50,000，真的要重跑前照這條改。批次大小不影響 books 內容（每局種子只看局號）。卡住時先確認 `library/temp_multi_threaded_files/` 每個 worker 的 books／payouts／LUT 行數一致再停，可以接著合併（`output_lookup_and_force_files`），不用重跑；範例 `math-sdk/games/dragon_tide/resume_v2.py`。只重跑最佳化器前要先 `generate_configs`，不然 `math_config.json` 是空的、Rust 會 panic `betmode index not found`。

## 等待長時間工作

- 長腳本用 `run_in_background` 跑，等它自己的完成通知。
- **不要用 `pgrep -f "<腳本名>"` 當等待條件**：迴圈自己的命令列也含那個字串，永遠比對得到。2026-10-03 一個這樣的迴圈在 ship.sh 跑完後又空轉了 12 小時。要輪詢就看結果標記（`grep -q done log`）或啟動時記下的 PID（`kill -0 $PID`）。

## 排程與無人值守

排程或背景 session 一遇到權限詢問就停在那裡，沒有人按就永遠不動（三部曲體檢 10-14、相撲猴 11-09 的排程都死在這）。所以：

- 需要寫檔到新位置、跑未允許的指令、上傳、publish 的工作，不要排成無人值守；在有人的 session 裡做。
- 真的要排程，內容只放已經允許過的唯讀檢查，並在結果裡寫清楚「卡在哪個權限」。
- 上傳、publish、更新審核版本永遠要 Stone 當下明確說好，不能由排程或別的 session 的訊息代答。

## stakecli

- 位置 `~/.local/bin/stakecli`；`STAKE_NO_UPDATE_CHECK=1`。登入只能 Stone 自己做（執行 `stakecli` 貼 sid，存進 keychain）。**不要索取、讀取或傳遞 SID。**
- 離線、免登入：`stakecli compliance upload/<Game>/math`（每模式 RTP、波動、命中率、最大獎機率、2★／3★ 判定，不到 0.1 秒）。`scripts/preflight.py --upload` 會順便檢查 96.00–96.10 與「主遊戲最低、購買遞增」。
- `stakecli mcp` 是**換行分隔的 JSON-RPC**（Content-Length 分幀會被拒）。現成客戶端：`stake-engine-slot/scripts/stakecli_call.py`；整套流程 `new-games/wild-alchemy/qa/upload_publish.py`（validate → compliance → plan → execute → scratch → publish）。
- `execute_upload`／`start_upload` 要同時給 `plan_id` **和** `team`、`game`、`type`、`path`，只給 plan_id 會被拒。
- **遊戲要先在 engine.io dashboard 建好**，stakecli 沒有建立遊戲的功能；slug 不存在就停下來請 Stone 建。
- 和上一版位元組相同的 PNG 平台會在伺服器端沿用，不會重傳，檔案數少是正常的。
- 「上線」＝平台核准。已 publish 但沒核准的版本不算上線。

## Python 與 Node

- 閘門與美術腳本用 `/Applications/anaconda3/bin/python3`（有 Pillow、numpy、OpenCV）；數學用 `/Applications/anaconda3/envs/math-sdk/bin/python`。系統 python 少套件，`No module named PIL` 就是跑錯直譯器。
- 讀不可信的下載檔時 python 加 `-I`；抄錄工具照 `xinstar-spec` 寫的 `python -I -X utf8`。
- Node 24、`pnpm` 在 PATH。spine-motion-kit 要 Node 22.18 以上。

- **pixi-svelte 條件掛載的子物件會加在最上層。** `{#if}` 裡的閃光／掃光晚掛上去，會蓋在本來要在它上面的字與圖上（酸黃瓜 11-18 中獎卡閃白蓋掉字母、大獎掃光蓋掉金額）。要在下層的效果一律常駐，用 `visible`／`alpha` 開關。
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
- **`film.mjs` 把語言寫死成 `lang=en`**；在 `params` 後面再加一個 `lang=de` 沒有用，因為讀網址參數時取的是第一個。要拍德文、俄文等長語言，用相撲猴 `design/qa/review_1126/tools/film_lang.mjs`（加了 `--lang=xx`）。字放在框裡的元件，至少要拍 en、de、ru。
- **指定局號**：試玩版的 `stub-data.js` 最後有 `window.__STUB_CATALOGUE__`，依模式列出有名字的書（例：`BASE.level3` 是會打到 FG 滿級的那局，`BASE.scatter3` 是 3 個 Scatter）。要找有預中的局，在 `stub-data.js` 搜尋 `"anticipation":[0,0,1,2,3]`，往前找它所在的 `"books":{"<id>":` 就是局號，用 `window.__stub.force(<id>)` 指定。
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
