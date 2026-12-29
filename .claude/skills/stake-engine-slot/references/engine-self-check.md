# Engine game review: self-check (official)

Engine's own pre-submission self-check, given to Stone by Engine and added on
2026-10-15 (「以後送審前檢查加入這份標準 這官方給的」). Run it on every game before
submission, in addition to `approval-guidelines.md` and the checklist at the top
of `review-log.md`. Everything between the two rules below is Engine's text,
verbatim; the house notes after it are ours.

---

You are checking a game built for the Engine platform against Engine's approval guidelines before the studio submits it for review. You have this game's source code in front of you. Your job is to find everything a reviewer would raise, show the evidence, and say how to fix it.

Work through the whole checklist below. Do not stop at the first problem, and do not skip a guideline because it looks fine at a glance.

## Ground rules

- **Read-only until asked.** Don't edit, commit or push anything. Report first, then offer to fix the failures one at a time.
- **Ask before installing anything** (Playwright, browsers, packages) or starting a long-running process. Put any helper scripts you write in a temporary folder outside the repo, or a folder the user approves, and tell them where.
- **Evidence for every verdict.** Cite `file:line` for code findings, and quote the exact player-facing text for wording findings. If you ran the game, say which URL and what you saw or what the network showed.
- **Don't guess.** If code reading can't decide a guideline and you couldn't run the game, mark it AT RISK or NEEDS A HUMAN and say exactly what to check. A wrong PASS costs the studio a review round.
- **Check every path.** Many games have more than one place a thing happens: base game and bonus, desktop and mobile layouts, normal play and replay, the main UI and a settings menu. A guideline fails if any path fails.

## Verdicts

| Verdict | Meaning |
| --- | --- |
| **PASS** | You found positive evidence the guideline is met. |
| **FAIL** | You found evidence it is not met. A reviewer would raise it. |
| **AT RISK** | Code suggests a problem, or you couldn't confirm it either way. Say what would settle it. |
| **NEEDS A HUMAN** | Only a person can judge it (artwork, layout looking right, sound fully off). Give a short checklist. |
| **N/A** | The feature isn't in the game (no free spins, no Mystery Mode). Say how you know. |

---

## Part 1: Platform facts you need

### Launch URL

The game is served as static files and opened with query parameters:

```
https://{team}.live.engine.io/{game}/v{version}/?sessionID=…&rgs_url=…&lang=en&currency=USD&device=desktop&social=false&demo=false
```

| Param | Meaning |
| --- | --- |
| `sessionID` | Player session. Sent in the body of every wallet request. |
| `rgs_url` | The RGS to call. **Must be used for every RGS request; never hardcode a host.** It may arrive as a bare host (`rgs.example.com`) with no `https://`; the game must add the scheme itself when missing. |
| `lang` | ISO 639-1 language code. Unknown codes must fall back to English. |
| `currency` | Currency code (see the table below). |
| `device` | `mobile`, `desktop` or `tablet`. |
| `social` | `true` for social-casino (Stake.US) mode. |
| `demo` | Demo session flag. |

### Wallet API (all `POST`, JSON body, relative to `rgs_url`)

| Endpoint | Body | Response (relevant fields) |
| --- | --- | --- |
| `/wallet/authenticate` | `{ sessionID }` | `balance.{amount,currency}`, `config.{minBet,maxBet,stepBet,defaultBetLevel,betLevels[],jurisdiction.{socialCasino,…}}`, `round` (only present while a round is unfinished) |
| `/wallet/balance` | `{ sessionID }` | `balance.{amount,currency}` |
| `/wallet/play` | `{ sessionID, amount, mode }` | `balance`, `round` (contains `amount`, `payoutMultiplier`, `active`, and the book's events in `state`) |
| `/wallet/end-round` | `{ sessionID }` | `balance` |
| `/bet/event` | `{ sessionID, event }` | Saves progress within a round, for resuming. |

Errors return `{ error, message }` with one of: `ERR_VAL` (400, invalid request, including an unknown or unauthenticated session), `ERR_IPB` (400, insufficient balance), `ERR_GLE` (400, gambling limits exceeded), `ERR_ACT` (429, retry shortly) and `ERR_GEN` (500).

**Money is in micro-units:** `1000000` = 1.00. A $1 bet sends `amount: 1000000`.

### Replay URL

```
…/index.html?replay=true&game={gameId}&version={mathVersion}&mode={mode}&event={eventId}&rgs_url=…&currency=…&amount=…&lang=…&device=…&social=…
```

The game fetches `GET {rgs_url}/bet/replay/{game}/{version}/{mode}/{event}`, which returns `{ payoutMultiplier, costMultiplier, state }`. A replay has **no session**: it must make no wallet calls and offer no way into real play. `amount` is the base bet in micro-units; the real cost is `amount × costMultiplier`.

### Currency display

Test with **USD, EUR, CAD, MXN, JPY**, and **XSC / XGC** for social mode. (GBP is not supported on the platform; don't test it.)

| Code | Shows as | Decimals | Code | Shows as | Decimals |
| --- | --- | --- | --- | --- | --- |
| USD | $10.00 | 2 | JPY | ¥10 | 0 |
| EUR | €10.00 | 2 | XSC | 10.00 SC | 2 |
| CAD | CA$10.00 | 2 | XGC | 10.00 GC | 2 |
| MXN | MX$10.00 | 2 | XEC | 10.00 SC | 2 |

The full list of supported currencies and their formats is in Engine's RGS docs. A game that formats with a fixed `$` or always 2 decimals will fail.

### Math files

If the math publish files are in the repo (or the user can point you to them), use them as the source of truth for the rules checks:

- `index.json` lists every mode: `name`, `cost` (multiplier of the base bet), `events` (books file), `weights` (lookup table).
- A game can have at most **20 modes**. More needs an exception from Engine Support, so flag a game over the limit as AT RISK.
- `lookUpTable_*.csv` rows are `id, weight, payoutMultiplier`, where **payoutMultiplier is ×100** (`1150` = 11.5x).
- Per mode: **RTP = Σ(weight × payout/100) ÷ Σ(weight) ÷ cost**; **max win = max(payout)/100** (×bet).
- `books_*.jsonl.zst` (zstd-compressed JSON lines) hold each round's `events`. These are also what you'd serve from a mock RGS.

---

## Part 2: How to work

### Step 1: Map the game

Before checking anything, find and note:

1. Framework and build (Vite/Svelte/Pixi/Phaser/etc.), how to run it locally, and the dev server port.
2. Where URL params are read (`sessionID`, `rgs_url`, `lang`, `currency`, `social`, `replay`…).
3. The RGS client: every place a URL is built and a wallet call is made. Search for `authenticate`, `wallet/play`, `end-round`, `bet/replay`, `fetch(`, `axios`, and any hardcoded `http`/`https` hosts.
4. Bet state: where the bet amount, bet levels and default bet come from.
5. Every player-facing string: i18n/translation files, rules/info/paytable/help screens, buttons, modals, error messages. Note how text is chosen for `social=true`.
6. Input handling: keyboard (space bar), autoplay, bonus buy / feature modes, sound.
7. HTML entry (`index.html`): viewport meta, global CSS for `html`/`body`.
8. Loading screen and replay screens.
9. Math files, if present.

### Step 2: Static audit

Go through every guideline in Part 3 and decide what you can from the code and text. Most guidelines can be decided, or at least narrowed down, this way.

### Step 3: Run it (optional, ask first)

Running the game catches what code reading misses. Offer it to the user, and do it if they agree. Two ways, best first:

**A. A real session plus request interception (preferred).** Ask the user to launch the game from their Studio dashboard and give you the game frame's URL, which carries a working `sessionID` and `rgs_url`. Serve the local build and open it with those params in headless Chromium (Playwright). Use `page.route()` to observe, block or rewrite RGS traffic. This needs no fake round data. If the RGS refuses calls from `localhost` (CORS), use the deployed build URL instead, or fall back to B.

**B. A mock RGS.** A small local HTTP server (with CORS headers) that answers the wallet and replay endpoints. Round data must be real books from the game's math files (`books_*.jsonl.zst`) or the front end's own fixtures (Storybook stories, test data). Without real books, only launch and bet-config checks are meaningful.

Interceptions that reproduce what reviewers test:

| To test | Do |
| --- | --- |
| Bet config is dynamic (#242) | Rewrite the authenticate response: `betLevels` cut to a short range (e.g. 1.00–2.00 in 4 steps), `minBet`/`maxBet` to match, `defaultBetLevel` in the middle. The game must open on that default and step only within those levels. |
| Active round (#187) | Bet at a non-default stake until a round wins (`payoutMultiplier > 0`). Abort its `/wallet/end-round` so the round stays open, then reload. The relaunched game must show and bet the open round's `amount`, not `defaultBetLevel`. |
| Zero-win end-round (#221) | Bet until a round pays 0x, then bet once more. No `/wallet/end-round` may be sent between the two. |
| Insufficient balance (#222) | Launch with zero balance (or rewrite `balance.amount` to `0` in authenticate and balance responses). Try to bet. No `/wallet/play` may leave the browser, and the game should say why. |
| Invalid rgs_url (#274) | Launch with `rgs_url=example.com`. The game must show a connection/auth error, and no RGS call may succeed anywhere else. |
| Autoplay / bonus confirmation (#104, #31) | Abort `/wallet/play` at the network, press autoplay once, then a bonus buy once. Neither press alone may send a play request. |

Viewports to use: **laptop 1024×576, popout S 400×225, popout L 800×450, mobile 425×812 (touch, `device=mobile`)**. Take a screenshot at each after one bet and look at it.

Never place more bets than a check needs, and never leave autoplay running.

### Step 4: Report

Use the format in Part 4.

---

## Part 3: The checklist

Numbers in brackets are Engine's guideline IDs; use them in the report so the studio can match review feedback.

### Pre-checks

**[181] Authenticates with the RGS on launch.**
`/wallet/authenticate` is called on load against `rgs_url` with the URL's `sessionID`, returns 200, and the game carries on loading.
Code: confirm the host comes only from `rgs_url` (with `https://` added when missing) and that no dev/staging host is left in. Any hardcoded RGS host is a FAIL here and in #274.

**[274] Fails correctly with an invalid rgs_url.**
With `rgs_url=example.com` the game must show a clear connection or authentication error and must not continue as if connected.
FAIL: the game loads normally, sits on an endless spinner with no message, or reaches an RGS some other way (a fallback or hardcoded host).

**[183] Pressing bet sends a successful play request.**
The bet button sends `/wallet/play` to `rgs_url` with `{ sessionID, amount, mode }` and the game plays out the returned round.

**[275] No Stake Engine loader.**
The old "Powered By Stake engine" loader (an animated logo from earlier templates) must not appear at any point: launch, reload, replay, reconnect. The studio's own loader is fine.
Code: search case-insensitively for `stake engine`, `stake-engine`, `stakeengine`, `powered by stake`, `engine-loader`, `engineLoader`, and for loader images, GIFs or Lottie files carrying that branding. Check replay mode too. Any hit that can show to a player is a FAIL.

### Compliance

**[213] Title is unique and avoids restricted terms.**
The game's title must not contain: Megaways, XWays (or any variation), Enhanced, Boosted (or synonyms), RTP or an RTP percentage, "Gates of…", "…Bonanza", Olympus, Rush, Kraken, Waylanders, or anything implying a tie to another publisher or series. Check the title in the code, the HTML `<title>`, the logo text and the loading screen.

**[217] No offensive or inappropriate content.** NEEDS A HUMAN unless you can view the images.
No hateful, discriminatory, sexual, gory, extremist or illegal content, and **no imagery of minors** (babies, children, teenagers). If you can view image assets, look through the symbols, backgrounds and characters and list anything doubtful.

**[253] Distinct from existing titles.** NEEDS A HUMAN.
Fails if two or more of these closely resemble an existing game or series: title, logo/tile, main character or symbols, theme and art style, core mechanic, overall presentation. Flag anything that resembles a well-known slot.

### Bet levels (RGS)

**[242] Uses every bet parameter from authenticate.**
`minBet`, `maxBet`, `stepBet`, `defaultBetLevel` and `betLevels` must all come from the authenticate response. The game opens on `defaultBetLevel`, steps through `betLevels` only, stops at both ends, and never shows or sends a value outside them.
FAIL: a hardcoded bet list or default, a free-entry field allowing other values, a default that ignores `defaultBetLevel`, or levels that don't change when the response changes. Check every currency path; JPY levels differ from USD.

**[187] An active round restores its bet amount.**
If authenticate returns `round` with `active: true`, the game resumes that round and the selected bet becomes `round.amount`, not `defaultBetLevel`. The stake shown after the resumed round finishes, and the next bet, must still be that amount. With no active round, use `defaultBetLevel`.
Code: find the authenticate handler and follow what happens when `round.active` is true. A game that resumes the round but then resets the bet to the default FAILS.

### Currency

**[219] Supports and displays currencies correctly.**
USD, EUR, CAD, MXN and JPY each load, bet and display with the right symbol or code, decimals and position (see the table). Balance, bet, win and any modal amounts all follow the currency. No clipping or overlap from longer symbols like `CA$` or `MX$`.
Code: find the money formatter. FAIL if it hardcodes `$`, always uses 2 decimals (JPY has 0), or ignores `balance.currency` / the `currency` param.

**[273] Sub-cent payouts display correctly.**
A payout under 0.01 (e.g. 0.1x on a 0.05 bet) must show with enough decimals and not round to 0.00 or up to 0.01. The displayed value must match the RGS amount.
Code: check how the formatter handles values below the currency's normal decimals.

### RGS requests

**[221] Zero-win rounds send no end-round.**
Send `/wallet/end-round` only for a round that is still open, which is any round paying more than 0x. A 0x round is closed by the RGS; sending end-round for it FAILS. A winning round that never sends end-round also FAILS.
Code: find where end-round is called and confirm it is conditional on `payoutMultiplier > 0` (or `round.active`).

**[222] Insufficient balance sends no play request.**
When balance < bet, the game must not send `/wallet/play` and must tell the player (message, disabled button with explanation, etc.). Relying on the RGS's `ERR_IPB` reply is a FAIL: the request must not go out.
Code: find the pre-bet check. Make sure it covers the space bar, autoplay and bonus buys too, and uses the mode's real cost (bet × cost multiplier).

### Front end

**[228] Space bar places a bet.**
Space does exactly what the bet button does when betting is available, and does nothing harmful in menus, modals or mid-animation. Call `preventDefault()` so the page doesn't scroll.
Code: find the keydown handler. FAIL if space isn't bound, or only works after clicking into a canvas first. Check the listener is on `window`/`document`, not a focused element.

**[227] Main frame doesn't scroll.**
No scrollbars and no scrolling at any size: `html, body { margin: 0; overflow: hidden; height: 100%; }` or equivalent, with the canvas and UI sized to the viewport. Check at 1024×576, 400×225, 800×450 and 425×812.

**[104] Autoplay needs a confirmation step.**
Pressing autoplay must open a panel or menu where the player chooses or confirms settings. It must not start auto-betting from one press.

**[31] High-cost modes need confirmation.**
Any mode costing more than 2x the base bet (bonus buys, feature buys, boosted modes) must not place a bet from a single press. Either of these passes:
- a confirmation dialog that states the cost, or
- a press that only switches the mode on for the next bet, with the new cost clearly shown (e.g. "BONUS BOOST $10.00 per spin, Turn off").

FAIL: one press of a buy/activate button places the bet straight away, or the confirmation doesn't show the cost.
Code: go through every mode in `index.json` with `cost > 2` and trace its button to the play call.

**[107] Sound can be turned off.**
A visible sound/music control mutes **all** audio: effects, music and ambient sounds, everywhere, including bonus rounds and big-win screens. Code: confirm every audio source goes through the setting (no sound played directly, bypassing the mute).

### Game rules (info / help screens)

Read the full rules text for these, as the player sees it with `lang=en`.

**[25] RTP and max win are stated.**
The rules state the RTP and the maximum win, **per mode** wherever they differ (e.g. "Base: RTP 96.50%, max win 5,000x · Bonus: RTP 96.48%, max win 5,000x"). If you have the math files, compute both per mode and compare. A mismatch FAILS.

**[24] Every symbol's payout is shown.**
Every paying symbol is listed with its payouts (per count, cluster size, etc.), matching the math. Explain any mode or multiplier differences.

**[26] Win combinations are explained.**
How wins form: paylines and which lines pay, ways, cluster sizes, scatter counts, tumbles/cascades, multipliers, and any special conditions. It must match how the game actually pays.

**[27] Every mode has a description and cost.**
Every mode in `index.json` (other than the base game) appears in the rules with what it does and what it costs (e.g. "Bonus Buy: 100x bet"). A missing mode, or a cost that differs from `index.json`, FAILS.

**[29] Free games and re-triggers are explained.**
If there are free spins or bonus rounds: what triggers them, how many are awarded for each trigger, how re-triggers work, and any difference by symbol count. N/A only if the game has no free games.

**[235] Every control is explained.**
An interaction guide in the rules covers every button the player can press: bet, bet +/−, autoplay, turbo/quick spin, bonus buy, sound, settings, info, fullscreen, menu, and anything game-specific. Compare the list of buttons in the UI code with the guide. Any button left out FAILS.

**[185] General disclaimer is present.**
The rules contain a disclaimer along these lines (wording may differ):

> Malfunction voids all wins and plays. A consistent internet connection is required. In the event of a disconnection, reload the game to finish any uncompleted rounds. The expected return is calculated over many plays. The game display is not representative of any physical device and is for illustrative purposes only. Winnings are settled according to the amount received from the Remote Game Server and not from events within the web browser. TM and © 2026 Engine.

No disclaimer at all FAILS. A disclaimer missing some points is AT RISK: list the missing points and recommend adding them.

**[266] Mystery Mode chances are accurate.**
If the game has a Mystery Mode (or any feature showing chances or odds), every displayed probability must match the math. Compute it from the lookup tables where possible. N/A if there's no such feature in the math, the bets or the rules.

### Responsive

**[193] Laptop 1024×576, [195] Popout S 400×225 / L 800×450, [194] Mobile 425×812.**
At each size the game loads, every control is visible, reachable and not overlapping, text is readable, and a bet can be placed. Mobile works by touch. Screenshot each size if you can run the game; otherwise look for layouts that assume a minimum size or a single aspect ratio. Usually NEEDS A HUMAN for the final look.

**[223] Double-tap zoom is disabled on mobile.**
The viewport meta must stop zooming, e.g.
`<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">`,
and/or the game surface sets `touch-action: none` (or `manipulation`).
**`width=device-width` alone FAILS**: iOS Safari still zooms on double-tap.

### Language

**[239] English is supported.**
With `lang=en`, all player-facing text is English. No translation keys (`ui.bet_button`), `undefined`, `NaN`, `{placeholder}` or missing glyphs. Check the rules and every modal.

**[240] Invalid languages don't break the display.**
With `lang=zz` (or any unsupported code) the game loads and falls back to English, with no keys, blanks or broken layout. Code: find the i18n loader and confirm a fallback to `en` for unknown codes and for keys missing in a partial translation.

### Social mode (Stake.US: `social=true`)

When `social=true` (or `config.jurisdiction.socialCasino` is true), all player-facing text must use social wording. Restricted words are matched as whole words, case-insensitive, anywhere a player can see them: buttons, labels, rules, paytable, modals, confirmations, errors, autoplay menus, mode names, loading screens and the replay.

| Restricted | Use instead | Restricted | Use instead |
| --- | --- | --- | --- |
| at the cost of | for | gamble | play |
| be awarded to player's accounts | appear in player's accounts | money | coins |
| bet / bets / bet/s | play / plays | paid | won |
| betting | play / playing | paid out | win |
| bonus buy | bonus / feature | pay | win |
| bought | instantly triggered | pay out | win / won |
| buy | play | payer | winner |
| buy bonus | get bonus | pays | wins |
| cash | coins | pays out | won |
| cost of | can be played for | place your bets | come and play / join in the game |
| credit | balance | purchase | play |
| currency | token | rebet | respin |
| deposit | get coins | stake | play amount |
| fund | balance | total bet | total play |
| withdraw | redeem | wager | play |
| win feature | play feature | | |

Common misses: "Bet" on the main button, "Bet Amount", "Auto Bet", "Number of Bets", "Total Bet", "Buy" on bonus buttons and confirmations, insufficient-funds errors, and **"Pay table" / "Paytable"** (not allowed: "pay" is restricted; use e.g. "Win table" or "Symbol wins").

**[77] All text uses social wording.** List every restricted word you find in one finding, as the word only (e.g. "BET", "BUY", "PAYTABLE"). Code: diff the social string set against the table; check for strings that skip the social switch (hardcoded labels, text baked into images, mode names shown as-is).

**[78] SC and GC currencies, no "$".** With `currency=XSC` and `currency=XGC` the game loads and bets, amounts read "10.00 SC" / "10.00 GC", and no `$` appears anywhere.

**[225] Mode names use social wording.** Mode names shown in the game, the rules and the replay must avoid restricted words ("BONUS BUY", "BUY FEATURE", "SUPER BET" all fail) and be consistent everywhere. Mode names in `index.json` that the game displays as-is count too.

**[188] The replay has no restricted words.** Open a replay with `social=true&currency=XSC` and check all its text.

### Replay

Check replay handling end to end. Reviewers open replays for several modes, including wins, big wins, max wins, losses and bonus triggers.

**[171] Replay URLs load and play the event.**
With `replay=true` the game calls `GET {rgs_url}/bet/replay/{game}/{version}/{mode}/{event}`, makes **no** wallet calls, loads automatically, shows a Play/Start button, plays the round exactly as it happened, and leaves the result on screen. All betting controls are hidden or disabled, and there's no way into normal play. A fetch failure shows an error message.

**[172] Optional parameters are applied.**
`currency`, `lang` and `amount` are used: e.g. `currency=EUR&lang=fr&amount=5000000` shows €5.00 as the bet. Missing or invalid values don't break it. **A replay showing no bet amount anywhere FAILS.**

**[173] The replay can be watched again.**
After it ends, a Replay / Play Again control restarts the same event.

**[174] Bet cost and multiplier are shown.**
The replay shows the bet and, for a mode costing more than 1x, the multiplier and the real cost (`amount × costMultiplier`), e.g. "BONUS: 1.00 SC · REAL COST: 100.00 SC". **No amount anywhere FAILS.**

**[243] Replays work at popout S (400×225).**
The replay loads, plays and fits at 400×225 with its controls usable.

### Also worth checking

Not numbered guidelines, but causes of failed reviews:

- **Static files only.** The build must not load anything from external hosts (Google Fonts, CDNs, analytics); a strict content policy blocks them and the console fills with errors. Search the build for `http://` and `https://` URLs that aren't the RGS.
- **Wins match the rules.** If you can run the game, play a few wins in each mode and check the displayed win equals `bet × payoutMultiplier` and agrees with the paytable.
- **Console errors** during launch, play and replay.

---

## Part 4: Report format

Reply with:

1. **Summary.** One line per verdict count, e.g. "31 PASS · 4 FAIL · 3 AT RISK · 5 NEEDS A HUMAN · 2 N/A", and whether you ran the game or only read code.
2. **Failures first.** For each FAIL, then each AT RISK:
   - `[id] Guideline title`: verdict
   - **Found:** the evidence (`file:line`, quoted text, network observation)
   - **Fix:** the concrete change, with the file to change
3. **Full table** in checklist order:

   | ID | Guideline | Verdict | Evidence |
   | --- | --- | --- | --- |

4. **For a person to check:** a short, practical list for each NEEDS A HUMAN item (which screen, which size, what to look for).
5. **Next step:** offer to fix the FAIL items, one guideline at a time, re-checking each after the change.

Keep it plain and specific. One finding per distinct problem (e.g. a currency failing in two currencies is two findings), except social wording: list all restricted words for one guideline in a single finding.

Full guideline text and examples: https://studio.engine.io/docs/approval-guidelines

---

## House notes (ours, not Engine's)

How this repo maps onto the self-check, so a run doesn't rediscover it:

- **Run it before the FIRST publish of a game**, not when a review is due. Sumo
  Monkey was published eleven times before its first full run, which found seven
  items the same day the review scored it 5.3.
- **[219] decided: every currency shows two decimals, JPY and KRW included**
  (Stake's Capo Nostra review 2026-10-14: "Balance and Bet always two decimal
  places"; Stone 2026-10-23: 「日圓也用兩位小數」). `¥1,000.00` is PASS here, not
  AT RISK, whatever the currency table above says about 0 decimals, and
  three-decimal currencies show two as well. Shared
  `packages/utils-shared/amount.ts` already does this; check the worktree you
  are in has that version, and do not "fix" it back.
- **Capo Nostra 2026-10-14, the other two**: the intro card must be passable at
  pop-out S (400×225), and when several frames or plates overlap on the board
  their labels are drawn above all of them.
- **"Live" means approved.** A published version with no approval is not live;
  a live game is not changed unless Stone names it.

- **Playtest = route B.** Each game's `design/playtest_stub.js` is the mock RGS
  (fetch override, real books via `build_playtest_stub_data.py`). Open with
  `?rgs_url=stub.local&sessionID=playtest`; it already supports `?resume=<mode>&ramt=<stake>`
  (#187) and `?bal=<amount>`, and `window.__stub.setBalance(v)` / `__stub.stats()`
  for counting play requests. The real-session route A needs Stone to paste a frame URL.
- **#222 has more than one path.** Go Banandit's 2026-10-15 review failed it
  through the *space-bar hold* (continuous play), not the bet button. Test: set
  balance just above one stake (e.g. 2.5 at 1.00), hold space ≥20 s, count
  `/wallet/play` — must stop at the last affordable round with the notice and
  never send an `ERR_IPB` request. Fix lives in shared `utils-xstate`
  (`createPrimaryMachines` newGame guard + `createIntermediateMachineBet`
  checkSpaceHold), commit c6b33ad on go-banandit.
- **Bonus-buy options must grey out** when `betAmount × cost > balance` (same
  review) — check every buy card, and re-check after changing the amount inside
  the menu.
- **Rules RTP vs math.** Compare the info table against `stakecli compliance
  upload/<Game>/math | grep 'RTP: '` AND against what is *published* (`get_game`
  versions) — the 10-15 finding was a stale published front against newer math.
- **Social wording**: use the restricted-word table in `certification.md`; static
  guard `design/check_social_words.mjs`, then the **runtime audit**: open
  `?social=true&currency=GC`, paste `scripts/social_text_audit.js`, run
  `__textAudit.scan()` on every screen (splash, base, bet menu, buy menu +
  confirm, autoplay ADVANCED, settings, rules scrolled, pay table, FS intro/outro,
  big win, replay card, low-balance notice); `__textAudit.all()` for the report.
  It reads pixi `Text` too — the static guard missed a splash card's "your bet"
  (Sushi Monkey 2026-10-20). `EMPTY` means the screen had not rendered; rescan.
- **No K / M amounts** (same review): the same audit reports `abbreviated` hits in
  any mode. The playtest ladder stops at 100 — swap the dist `stub.js` ladder for
  `[1, 5, 10, 50, 100, 500, 1000, 2000, 10000, 50000, 120000, 500000, 750000, 1000000]`
  before opening the bet menu, then restore the copy of record.
- **Value-carrying symbols** (same review, "the Sushi Plate mechanic is unclear"):
  force a book with them on the board (`?forceBook=`), grab the canvas at native
  resolution (rAF `drawImage` → sink, see `verification.md`) and read every value
  tier — a digit set the same colour as its badge is invisible. The info must name
  the symbol's look, say where the value shows, list every value per mode from
  the maths prize table, and its icon must match the reel (badge included).
- **Presentation checks the official list does not have, run with it every time**
  (Stone, 2026-10-16: 「這種以後也要檢查」). Reviewers score "poor UI" and "poor
  animations" from exactly these, and the user catches them by eye:
  1. *Text centring* — load the game, paste `scripts/ui_center_audit.js` into
     the page, then: `__centerAudit.glyphs()` once; open every modal (autoplay
     with ADVANCED expanded, bet menu, buy menu, buy confirm, settings, message,
     replay card) and run `__centerAudit.html()` in each; scan each plate with
     `__centerAudit.plate(x0,x1,y0,y1)` (bar readouts, portrait Balance/Win/Bet,
     FS counter). Do it at desktop and at 425×812. Anything ≥1px goes in the
     report as AT RISK with the measured offset.
  2. *Cast ghosts* — `python3 .claude/skills/game-reskin/scripts/check_cast_underlay.py
     apps/<Game>/design/source/{mg,fg}` (only where the cast came from the #7
     own-rig cut; first confirm those layers are what the atlas holds). FAIL
     blocks; WARN means render the arm-swing motions and look (method in
     `verification.md`, "Measuring instead of eyeballing").
  3. *Still characters at feature beats* — list every overlay/card that shows the
     cast (grep in game-reskin §5 step 6) and play each beat once: a character
     that does not move inside the beat is AT RISK ("poor animations"), with the
     fix being the layered cut-in recipe there (Stone, 2026-10-16).
  4. *Character visual acceptance — blocking* (Stone, 2026-10-25): inspect
     every source limb layer on light/dark backgrounds, all delivered clips
     (including intermediate/extreme/transition frames), and actual desktop/
     portrait gameplay plus cut-ins. Any visible ghost, stray fragment,
     fringe, detached limb, joint gap or broken silhouette is FAIL and blocks
     delivery/packaging. A score of100 or a clean rest pose is not evidence
     of visual correctness. The #7 underlay script above only supports its
     own rig format: unsupported Spine4.3/other rigs require appropriate
     layer/rendered inspection, never an assumed PASS. Verify that source,
     crops, actual runtime motion, previews and staged files are one final
     revision; repair the source/rig and rerun affected motions, not merely
     shrink motion or hide the defect.
- **[171]/[187]: compare the board, not only "it played to the end"** (Tan Lines, 2026-12-22). A replay or resumed round
  plays `[createBonusSnapshot, ...events]`, so list position is not `event.index`; handlers that index the list by
  `bookEvent.index` showed the PREVIOUS spin's board after every conversion, in every replay, for nine published
  versions. Take one free-game replay with conversions and merged blocks, stop on a paying spin, and check the cells
  against that reveal in the book. `preflight.py` A29 catches the known pattern in the source.
- **[228] a plate that hides under the mouse stays lit** (Here Be Snails, 2026-12-28; the same `ui/MummyBar.svelte` is in every
  bar v3 game). `eventMode={showBuy ? 'static' : 'none'}`: when a feature starts while the mouse rests on BUY BONUS (Space
  spins, the trigger comes by itself), pixi drops the `pointerout` of a target that is not interactive, `hover` stays `'buy'`,
  and the plate comes back in its lit colour until the mouse has crossed it again. Fix: clear `hover` in an `$effect` that
  reads `showBuy` and `stateModal.modal`. A driver that clicks panels with `el.click()` leaves the mouse on the bar and
  shows this on every purchase; a player with a mouse sees it only in the case above, so do not report it as "every purchase".
