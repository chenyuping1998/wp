# 前端簡報 1123E：文案全部改寫成 Hairpin Heat（規則、賠率表、買入卡、開場卡、計數牌、16 語）

畫面已經是 Hairpin Heat，但所有文字還是 Bounty Blade 的（VOLLEY、DUEL、SLASH、BOUNTY HUNT、浪人、懸賞令、Oni Mask、Straw Hat…），而且有幾處描述的是**已經不存在的規則**（連擲射飛鏢）。這一輪把玩家看得到的每一個字改對。**排在 1123D 之後做**（先讀 `HANDOFF.md` 的 1123D 一節，對決與衝線的演出以那節為準）。

## 名稱（2026-11-23 Stone 定案，英文在所有語言裡都不翻譯、全大寫）

| 東西 | 名稱 | 來源遊戲叫什麼 |
|---|---|---|
| 遊戲 | Hairpin Heat | Bounty Blade |
| 賽車符號落地往下開、鋪成帶倍數的 WILD 路面 | **STRAIGHT DASH** | VOLLEY（規則不同，見下） |
| 對決整輪（紅車藍車並排對飆） | **WHEEL TO WHEEL** | DUEL |
| 超級免費遊戲裡集滿里程條送的額外一轉 | **EXTRA LAP** | SLASH SPIN |
| 免費遊戲（3 個 Scatter） | **GREEN FLAG** | BOUNTY HUNT |
| 超級免費遊戲（4 個 Scatter） | **TITLE CHASE** | SUPER BOUNTY HUNT |
| 符號 | H1 Leather Helmet、H2 Steering Wheel、H3 Stopwatch、H4 Fuel Can、H5 Spark Plug；A K Q J；WILD；Racing Car（賽車符號）；Trophy（Scatter） | Oni Mask、Straw Hat、Sake、Rice Balls、Gold Koban… |
| 人物 | 不取名字：the driver（男車手，一般遊戲）、the rival（女車手，免費遊戲）。文案裡能不提就不提 | ronin、kunoichi、boss |

不要用的字：Race／Racing 當機制名、Grand Prix、Formula、F1、Le Mans、Monaco 等賽事名；Final Lap、Flat Out、Victory Lap、Pit Stop、Checkered Flag、Burnout、Nitro、Duel、Rivals 當機制名（撞別家，紀錄在 SPEC 第 3 節）。

## 規則的事實來源（文案寫的每一件事都要對得上）

- 規格：`/Users/stone/stake-engine/new-games/hairpin-heat/SPEC.md` 第 1 節（規則與「和來源不同的地方」表）。重點：
  - **STRAIGHT DASH**：賽車符號落在哪一格，就從那一格往下開到該輪最底，開過的格子（含落地格）全部變成 WILD，**同一台車鋪的格子倍數相同**；倍數 2×–200×；落地就一定開。一條線上經過多個帶倍數的格子時倍數怎麼合，照 SPEC 與現有結算（`reelMultipliers` 相加）寫，並用 `src/dev/devBooks.json` 的 `baseCarTwo` 實際算一次對過。**沒有**「整輪展開」「射出 WILD」。
  - **WHEEL TO WHEEL**、Scatter 觸發、GREEN FLAG、TITLE CHASE、**EXTRA LAP**（里程條數的是賽車開過的格數，每滿 **10 格**送一轉）、最高獎 20,000×：照 SPEC。
- 數字一律從程式取，不要手寫：`src/game/config.ts`（買入價：STRAIGHT DASH 30×、WHEEL TO WHEEL 60×、GREEN FLAG 100×、TITLE CHASE 200×；各模式 RTP；賠率表）與 `featureRules.ts`。買賽車那張卡的保證內容＝「兩台賽車、各至少開 3 格」。各模式 RTP 現在應為 base 96.03／買賽車 96.04／買對決 96.05／GREEN FLAG 96.06／TITLE CHASE 96.08（以 `config.ts` 為準；不符就回報，不要自己改 config）。

## 要改的地方

1. `src/game/rulesText.ts`、`rulesCommon.ts`、`featureRules.ts`、`betModeMeta.ts`、`i18nText.ts`、`src/i18n/`（`i18nDerived.ts`、`messagesMap/`）：規則彈窗、賠率表（符號名稱與每個特殊符號的說明）、買入選單四張卡（標題、一句說明、確認框）、開場卡（`LoadingScreen`、`IntroFeatures`）、免費遊戲開場／結算卡（`FreeSpinIntro`／`Outro`）、計數牌（`FreeSpinCounter`）、里程條標籤、額外一轉的提示、續局（`ResumeBet`）、重播列、無障礙朗讀字串。
2. **16 種語言全部改**（清單照現有檔案）。機制名、遊戲名不翻；其餘照各語言自然的說法寫，不要逐字硬翻。金額、倍數、百分比的格式沿用現有函式。
3. **社交模式**（`stateConfig`／social 開關）：照 `/Users/stone/stake-engine/wp/.claude/skills/game-reskin/references/house-rules.md` E 節與 `stake-engine-slot` skill 的社交文字規則：禁用字（bet、win、buy、pay、cash、money、gamble、wager… 與各語言對應字）在社交模式一個都不能出現，包含連字號組合與賠率表、買入卡、規則內文；跑 `social_text_audit`，並做反向測試（故意放一個禁用字確認腳本抓得到）。
4. 程式裡的識別字（`volley`、`slash`、`duel`、`bounty` 的變數名、事件名、檔名）**不用改**；只改玩家看得到的字、`aria-label`、網頁標題與 meta。改完用瀏覽器實際文字搜尋確認，不是只 grep 原始碼。
5. 字級與版面：新名字長度不同（TITLE CHASE、WHEEL TO WHEEL、STRAIGHT DASH）。計數牌、買入卡標題、開場卡、規則標題在桌機與直式都要放得下、不壓圖、不被截斷；最長的語言（德、俄、葡）要看。

## 禁區

和 1123D 相同：不動 `apps/BountyBlade/`、`packages/`（共用的介面字串如果寫死在 packages 裡，回報，不要改）、`math-sdk/`、`upload/`、素材圖檔；不 commit、不 push、不跑 `pnpm build`；一次只開一個 dev server、一個瀏覽器。

## 驗

- 英文、繁中、德文、日文、俄文各走一遍：開場卡、規則全文、賠率表全頁、買入選單四張卡與確認框、GREEN FLAG 與 TITLE CHASE 的開場與結算卡、計數牌、EXTRA LAP 提示（`superSlash1/2`）。桌機 1440×900 與直式 390×844。社交模式英文再走一遍。
- 每個畫面用頁面文字抓取（DOM 文字＋pixi 文字物件的內容）搜尋：`bounty|blade|volley|slash|duel|ronin|kunoichi|kunai|sake|koban|oni|samurai|ninja|shuriken|懸賞|浪人|忍`，命中要是 0；16 語的訊息檔也 grep 一次。
- 規則裡的每個數字（買入價、RTP、最高獎、里程條格數、免費轉數、倍數範圍）列一張表，對 `config.ts`／`featureRules.ts`／SPEC，一格一格打勾。
- `run_svelte_check`、現有的文字相關檢查腳本（`check_rules_text`、`social_text_audit` 等，名字以 `design/` 裡實際有的為準）、console 0 錯誤。
- 截圖放 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123e/`。

## 回報（繁體中文，700 字內）＋更新 `HANDOFF.md`「1123E」一節、`design/INHERITED.md`

改了哪些檔、哪幾種語言是你有把握的與沒把握的（請母語者看的清單）、數字對照表的結果、規則描述和實際結算不一致的地方（如果有）、放不下或被截斷的地方、寫死在 `packages/` 的字串、沒驗的項目。
