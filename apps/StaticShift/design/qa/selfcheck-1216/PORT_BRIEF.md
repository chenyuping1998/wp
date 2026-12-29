# 快捷鍵／餘額修正移植未上線款（Hairpin 先）— 工作階段任務單

Stone 2026-12-17 選「全部移植，Hairpin 先」。遠端控制下無法從這裡開另一個資料夾的工作階段，請在桌面 app 用 `/Users/stone/stake-engine` 開新工作階段，貼上這份。

## 背景
Static Shift 12-17 官方 self-check 兩項 FAIL，都是快捷鍵沒擋：
- [222] 購買確認框開著時按 Shift+↑ 把下注加倍，CONFIRM 送出餘額不夠的購買（bal 120 送 BONUS 2,000,000 → ERR_IPB → 關不掉的錯誤框）；Shift+↓ 則卡上寫 $100 實扣 $50。
- [171] 重播播完後 Shift+B／A 還能打開購買選單和自動轉。

Static Shift 已修好並發布 front v32（未送審），實機重跑通過。報告：`wp-banandit/apps/StaticShift/design/qa/selfcheck-1216/REPORT.md`（開頭「修正狀態」）、`upload/StaticShift/README.md` 頂端 v32 條目。

## 參考修法（wp-banandit，`git diff` 看得到）
1. `packages/components-ui-pixi/src/components/EnableShortcuts.svelte`：`const betKeysLive = isIdle && stateModal.modal == null && !stateReplay.enabled;`
   - Shift+↑／↓（stepBet）、Shift+A 開自動轉、Shift+B／F 開購買，都改看 `betKeysLive`。
   - 購買選單開著時 Shift+B 仍可關。
   - 停止自動轉、規則、賠率表、turbo、靜音照常。
2. `packages/utils-xstate/src/createPrimaryMachines.ts` newGame 守門：
   - 除了 `isBetCostAvailable()`，再比 `betAmount × (activeBetMode()?.costMultiplier ?? 1) > balanceAmount`。
   - **不要**改 `betCostMultiplier`／`betCost()`：那是下注列的顯示金額，改了買完會變 100×。
3. （A14 加分，選做）Static 自己的 `apps/StaticShift/src/components/ui/ModalBuyBonusConfirm.svelte`：確認框寫金額，CONFIRM 時再檢查一次。各款要做的話，照該款確認框的實際長相做並看截圖。
4. `apps/StaticShift/src/components/ui/StaticUI.svelte`：重播時不掛 `EnableSpaceHold`。

必做的是 1 和 2。

## 唯讀盤點（還沒實機確認）
- **Hairpin Heat（`wp-bounty`）、Tan Lines（`wp-tanlines`）：**
  - 方向鍵已擋視窗，全價守門也已有。
  - 缺 [171] 重播時的 Shift+B／A：共用 `UIDefault.svelte` 在重播時也掛著 EnableShortcuts。
- **Hypno（`wp-hypno`）、Fishnet（`wp-fishnet`）：**
  - 有 requireAffordablePlay，錢包安全。
  - 方向鍵沒擋視窗，確認框裡能改價；重播也沒擋。
- **Hard Time（`wp/apps/HardTime`，主 wp）：**
  - 方向鍵沒擋，也沒有全價守門，很可能和 Static v31 一樣是 [222] FAIL。
  - 主 wp 的 `packages` 也要修，新遊戲才會帶到。
- **Pickle、Tunnel Teller、Ahoy（`wp-banandit/apps/{PicklePanic,TunnelTeller,YachtParty}`）：** 共用檔已修，只要重建、實機驗、上傳發布。

## 驗證（每款修前修後都要實機跑）
**重現：**
- bal 120、下注 1，選 100× 卡，在確認框按 Shift+↑ 再按 CONFIRM，看 `/wallet/play` 的 amount 和 mode。
- 重播播完後按 Shift+B／F／A、按住 Space。

**迴歸：**
- 空盤面 Shift+↑／↓／B／A／I 照常。
- **買完 FG 回主遊戲，點 Space 和按住 Space 都照常送 BASE。**
- bal 0 按 Space 只跳提示。

**範本：** `wp-banandit/apps/StaticShift/design/qa/selfcheck-1216/runtime/`
- `make_plan.py` 的 `fix1217`、`fix_reg`、`fix_small` 三組頁面。
- `pkg_audit.mjs`、`run_all.sh`：用深層路徑跑上傳包，會等別的無頭 Chrome。

## 閘門（H1c）
`wp/.claude/skills/game-reskin/scripts/preflight.py` 加一條 FAIL，以下兩種情況都要擋：
- EnableShortcuts 的改價／開購買／開自動轉沒有看「視窗開著」和「重播中」。
- createPrimaryMachines 沒有全價守門。

做法：新舊同一包比對，加反向測試。

## 每款收尾（G4a：上傳發布，不送審）
1. 打包（不 zip）。
2. 背景跑 `verify_package.py`。
3. preflight 0 FAIL。
4. 先看 stakecli 的計畫，確認只動程式檔。
5. 上傳並發布。
6. 重新規劃要是 0 個動作。
7. 在套件 README 頂端寫條目。

發布前用 get_game 看審核單 `open`：開著的話會被自動移到新版，要 Stone 另外點頭。

**Hairpin：** 15:18:19 前發布，並把新的前端版本號告訴 Stone。

## 限制
- 已上線的不動。
- 不碰 `wp-banandit/apps/StaticShift`。
- 主 wp 不 `git checkout`／`git stash`。
- wp 是公開 repo，不 commit。
- 吃記憶體的工作一個一個跑。
- 做完關掉自己開的伺服器，當輪刪暫存（H7）。
- 決定用 AskUserQuestion 一題一題問，附推薦。
