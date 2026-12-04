# X 宣傳片工具（house-rules G9）

每款新機核准前要有 `docs/x-posts/<Game>/`，內容是 `post.md`＋`clip.mp4`＋`sheet.jpg`。這三支工具讓片子**錄自發布版**：

- 前端用 `upload/<Game>/frontend`。
- 數學用 `upload/<Game>/math` 裡的真 book。
- 不碰任何 app 的原始碼。

開發樹常常已經和發布版不一樣，所以不要從開發版錄。

## 流程

```bash
P=wp/.claude/skills/game-reskin/scripts/promo
PY=/Applications/anaconda3/bin/python3
RUN=<scratchpad>/promo/<game>        # 暫存，剪完就刪 $RUN/f

# 1. 找一局：期待點那一拍、權重不為 0；記下多常見
$PY $P/pick_book.py upload/<Game> --mode base --find '"duelReel"' --min 20 --max 150
$PY $P/pick_book.py upload/<Game> --mode base --id 526 --out $RUN/book.json

# 2. 錄：無頭 Chrome 開發布版，頁面內假裝 RGS 送這一局（下注先扣、回合結束才派彩，跟正式 RGS 一樣）
node $P/record_clip.mjs --front upload/<Game>/frontend --book $RUN/book.json --out $RUN/run --secs 30

# 3. 找時間點，再剪
$PY $P/cut_clip.py $RUN/run --overview --step 0.75          # → $RUN/run/overview.jpg
$PY $P/cut_clip.py $RUN/run --t0 1.6 --t1 16.4 --hold 0.8 \
    --out docs/x-posts/<Game>/clip.mp4 --sheet docs/x-posts/<Game>/sheet.jpg
# 同一局跳過中段（例如連線計分）直接接結算畫面：
$PY $P/cut_clip.py $RUN/run --seg 3.0-15.5 --seg 24.8-25.4 --hold 0.8 --out ... --sheet ...
cp $RUN/run/run.json docs/x-posts/<Game>/run.json
```

## 注意

- **磁碟**：1280×720、每兩格錄一格（約 30 fps）時，30 秒約 180 MB。剪完就刪 `$RUN/run/f`。12-03 這台 Mac 一度只剩 206 MB 可用，錄影直接失敗（ENOSPC）。
- **開場**：預設步驟是 `wait:10000,click,wait:3500,click,wait:3000,rec,wait:1500,space`。先等載入，點兩下關掉載入頁和開場卡，再開始錄，然後按空白鍵轉。有的遊戲開場不同，就用 `--steps` 改；`shot:NAME` 可以存一張截圖來確認。
- **用哪一局**：
  - book 的模式要和錄影時玩的一樣。按空白鍵是主遊戲，就用 base 的 book；要拍免費遊戲，就挑主遊戲自然觸發的局（`--find '"freeSpinTrigger"'`）。
  - 要用買 bonus 的 book，就得用 `--steps` 點購買選單真的買。錄影工具會照 `index.json` 的 cost 扣款；模式對不上時，`run.json` 的 problems 會出現 MODE MISMATCH，那支片不能用。
  - 開發版 `devBooks.json` 的 id 不一定和發布版一樣（Bounty Blade 差 1）。一律用 `pick_book.py` 從發布版取，它會核對查表權重和倍數。
- **驗收**：看 `sheet.jpg`。
  - 畫面上是 Stake 上的名字，沒有舊名或被退的名字。
  - 沒有破圖、卡住或錯誤（`run.json` 的 `problems` 要是空的）。
  - 結尾停在這一局真正的結果。
  - 硬切只能接同一局的畫面。
- **文案**：
  - 每則 ≤280 字元（網址算 23、emoji 算 2），結尾「18+ | Play responsibly」；畫面有中獎再加「Selected gameplay highlight. Results not typical.」。
  - 機制句照規則頁或 FeatureIntro 改寫，在 `post.md` 寫出處。
  - 不寫 hand-drawn、hand-animated。
- **範例**：`docs/x-posts/` 的四款（12-03）。
