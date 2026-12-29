/* Local play shell — fake RGS over window.fetch. NEVER SHIPPED.
 *
 * design/ship.sh step 5 puts this beside the build in dist/lake-playtest and adds it to index.html, together with
 * stub-data.js: real published books, made by math-sdk/games/lake_thing/design/build_stub.py
 * (window.__STUB_DATA__ and the scenario names in window.__STUB_CATALOGUE__).
 *
 * Always open it with the query string, or rgsUrl is empty and the request goes to a real address:
 *   /?lakedebug=1&rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en
 */
(function () {
  var DATA = window.__STUB_DATA__;
  var MUL = 1000000;
  var balance = 10000 * MUL;         // enough for ten of the dearest buys at 1.00
  // Honour ?currency= from the page URL. The RGS is authoritative about this in
  // real play, so a stub that always says USD makes one whole compliance surface
  // untestable: social currencies (XGC/XSC/XEC) must render as GC/SC with no "$"
  // prefix, and with the stub hardcoded there was no way to see whether they did.
  var currency = 'USD';
  try {
    var requested = new URLSearchParams(location.search).get('currency');
    if (requested) currency = requested;
  } catch (e) {}
  var forced = null;
  var stats = { rounds: 0, byMode: {}, wagered: 0, won: 0 };
  var current = null;                // the round in flight
  var roundSeq = 1;

  // ?forceBook=<id>&resume=<event>&resumeMode=<MODE>: the session opens on that book, left unfinished at that event.
  // Its cost is taken as paid before; end-round pays what it won.
  function unfinished() {
    var q;
    try { q = new URLSearchParams(location.search); } catch (e) { return null; }
    if (q.get('resume') === null || forced === null) return null;
    var mode = (q.get('resumeMode') || 'BASE').toUpperCase();
    var book = DATA[mode] && DATA[mode].books[String(forced)];
    if (!book) { console.warn('[stub] resume: no book', forced, 'in', mode); return null; }
    forced = null;
    var mult = Number(book.payoutMultiplier) / 100;
    current = { payout: Math.round(MUL * mult), mode: mode };
    console.log('[stub] resume', mode, 'x' + mult, 'at event', q.get('resume'));
    return { roundID: roundSeq++, amount: MUL, payout: current.payout, payoutMultiplier: mult, active: true, mode: mode,
             event: String(Number(q.get('resume')) || 0), state: book.events };
  }

  function pick(mode) {
    var m = DATA[mode] || DATA.BASE;
    var id = forced;
    forced = null;
    if (id == null || !m.books[String(id)]) {
      id = m.pool[Math.floor(Math.random() * m.pool.length)];
    }
    return m.books[String(id)];
  }

  function ladder() {
    var levels = [];
    // A plausible ladder in API units: 0.10 up to 100.00.
    [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100].forEach(function (v) {
      levels.push(Math.round(v * MUL));
    });
    return levels;
  }

  function json(body) {
    return Promise.resolve(new Response(JSON.stringify(body), {
      status: 200, headers: { 'Content-Type': 'application/json' }
    }));
  }

  var routes = {
    '/wallet/authenticate': function () {
      return json({
        status: { statusCode: 'SUCCESS', statusMessage: 'ok' },
        balance: { amount: balance, currency: currency },
        round: unfinished(),
        config: {
          minBet: Math.round(0.1 * MUL),
          maxBet: Math.round(100 * MUL),
          stepBet: Math.round(0.1 * MUL),
          defaultBetLevel: Math.round(1 * MUL),
          betLevels: ladder(),
          betModes: {},
          jurisdiction: {
            socialCasino: false, disabledFullscreen: false, disabledTurbo: false,
            disabledSuperTurbo: false, disabledAutoplay: false,
            disabledSlamstop: false, disabledSpacebar: false,
            disabledBuyFeature: false, displayNetPosition: false,
            displayRTP: false, displaySessionTimer: false, minimumRoundDuration: 0
          }
        }
      });
    },

    '/wallet/play': function (body) {
      var mode = body.mode || 'BASE';
      var m = DATA[mode] || DATA.BASE;
      var stake = body.amount;                 // already in API units
      var cost = stake * m.cost;
      if (cost > balance) {
        return json({ error: { code: 'ERR_IPB', message: 'insufficient balance' } });
      }
      balance -= cost;
      var book = pick(mode);
      // payoutMultiplier in books is hundredths (100 = 1x), quoted against the
      // BASE stake, not the cost of a bought mode.
      var mult = Number(book.payoutMultiplier) / 100;
      var payout = Math.round(stake * mult);
      current = { payout: payout, mode: mode };
      stats.rounds += 1;
      stats.wagered += cost;
      stats.byMode[mode] = (stats.byMode[mode] || 0) + 1;
      return json({
        status: { statusCode: 'SUCCESS', statusMessage: 'ok' },
        balance: { amount: balance, currency: currency },
        round: {
          roundID: roundSeq++,
          amount: stake,
          payout: payout,
          payoutMultiplier: mult,
          active: true,
          mode: mode,
          state: book.events
        }
      });
    },

    '/bet/event': function () {
      return json({ status: { statusCode: 'SUCCESS', statusMessage: 'ok' },
                    balance: { amount: balance, currency: currency } });
    },

    '/wallet/end-round': function () {
      if (current) {
        balance += current.payout;
        stats.won += current.payout;
        current = null;
      }
      return json({ status: { statusCode: 'SUCCESS', statusMessage: 'ok' },
                    balance: { amount: balance, currency: currency } });
    }
  };

  // ?forceBook=<id> — force a specific book without touching the console, so a
  // scenario can be handed to someone as a plain link.
  try {
    var fb = new URLSearchParams(location.search).get('forceBook');
    if (fb !== null && fb !== '') { forced = Number(fb); console.log('[stub] forceBook', forced); }
  } catch (e) {}

  var realFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    var url = typeof input === 'string' ? input : (input && input.url) || '';
    var path = url.replace(/^https?:\/\/[^/]+/, '').split('?')[0];

    if (path.indexOf('/bet/replay/') === 0) {
      // /bet/replay/{game}/{version}/{mode}/{event}
      //   parts = ['bet','replay',game,version,mode,event]
      //
      // The round comes back FLAT, not wrapped in `round` like /wallet/play: Authenticate.svelte spreads it into betToResume.
      var parts = path.split('/').filter(Boolean);
      var mode = (parts[4] || 'base').toUpperCase();
      var m = DATA[mode] || DATA.BASE;
      var id = Number(parts[5]);
      var book = m.books[String(id)] || m.books[String(m.pool[0])];
      // books quote payoutMultiplier in hundredths (100 = 1x), same as
      // /wallet/play above; the page's ?amount= is the stake it was recorded at.
      var mult = Number(book.payoutMultiplier) / 100;
      var stake = MUL;
      try { stake = Number(new URLSearchParams(location.search).get('amount')) || MUL; } catch (e) {}
      console.log('[stub] replay', mode, 'book', id, 'x' + mult);
      return json({
        id: id,
        payoutMultiplier: mult,
        payout: Math.round(stake * mult),
        state: book.events
      });
    }

    var route = routes[path];
    if (!route) return realFetch(input, init);
    var body = {};
    try { body = JSON.parse((init && init.body) || '{}'); } catch (e) {}
    console.log('[stub]', path, body.mode || '');
    return route(body);
  };

  window.__stub = {
    force: function (id) { forced = id; return 'next round: book ' + id; },
    stats: function () {
      return { rounds: stats.rounds, byMode: stats.byMode,
               balance: balance / MUL, wagered: stats.wagered / MUL,
               won: stats.won / MUL,
               rtpSoFar: stats.wagered ? stats.won / stats.wagered : 0 };
    },
    catalogue: function () { return window.__STUB_CATALOGUE__; },
    setBalance: function (v) { balance = v * MUL; return balance / MUL; }
  };
  console.log('[stub] fake RGS installed;', Object.keys(DATA).join(', '));
})();
