"""Serve an app's build/ locally with a stand-in RGS that deals the game's own published books.

python serve.py <app folder name> <port>
open http://localhost:<port>/?sessionID=x&rgs_url=mock.local&lang=en&currency=USD&device=desktop

In the page, window.__want picks the next round: a book id (number), an event type or payload key
("fullBurn", "spills", "moonRespin"), "win:<min x>" or "" for a lookup-weighted draw. build/ is never changed.

Review checks (add to the URL): &bal=0.5 opening balance, &levels=1,1.5,2 bet levels, &def=1.5 default level,
&active=base_jade:740:2 an unfinished round (mode:book:bet). window.__log lists every RGS request the page made.
"""
import csv, io, json, random, sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "math-sdk/env/Lib/site-packages"))
import zstandard

APP, PORT = sys.argv[1], int(sys.argv[2])
BUILD = ROOT / "wp/apps" / APP / "build"
BOOKS = ROOT / "math-sdk/games" / APP / "library/publish_files"
SCAN = 4000
PATCH = """<script>(()=>{const real=window.fetch;window.__want='';window.__log=[];const q=new URLSearchParams(location.search),cfg=Object.fromEntries(['bal','levels','def','active','currency'].filter(k=>q.get(k)).map(k=>[k,q.get(k)]));window.fetch=async(i,o)=>{const r=i instanceof Request?i:null,u=r?r.url:String(i);
if(!u.includes('mock.local'))return real(i,o);const p=new URL(u),b=r?(r.method==='POST'?await r.clone().text():''):(o&&o.body)||'';
window.__log.push([p.pathname,b?JSON.parse(b):{}]);return real('/__rgs'+p.pathname+p.search,{method:'POST',body:JSON.stringify({b:b?JSON.parse(b):{},want:window.__want,cfg})})}})()</script>"""
cache, balance = {}, {"amount": 10_000_000_000, "currency": "USD"}
pending = 0


def books(mode):
    if mode not in cache:
        rows = []
        with (BOOKS / f"books_{mode}.jsonl.zst").open("rb") as raw:
            for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(raw), encoding="utf-8"):
                rows.append(line)
                if len(rows) >= SCAN:
                    break
        with (BOOKS / f"lookUpTable_{mode}_0.csv").open() as f:
            weights = [int(r[1]) for _, r in zip(rows, csv.reader(f))]
        cache[mode] = rows, weights
    return cache[mode]


def deal(mode, want):
    rows, weights = books(mode)
    if isinstance(want, int):
        return json.loads(rows[want - 1])
    if str(want).startswith("win:"):
        low = float(want[4:]) * 100
        return min((json.loads(r) for r in rows), key=lambda b: (b["payoutMultiplier"] < low, b["payoutMultiplier"]))
    if want:
        hits = [r for r in rows if f'"{want}"' in r]
        return json.loads(random.choice(hits or rows))
    return json.loads(random.choices(rows, weights)[0])


class Handler(SimpleHTTPRequestHandler):
    def send_json(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self):
        self.send_header("cache-control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            html = (BUILD / "index.html").read_text(encoding="utf-8").replace("<head>", "<head>" + PATCH, 1).encode()
            self.send_response(200)
            self.send_header("content-type", "text/html; charset=utf-8")
            self.send_header("content-length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        else:
            super().do_GET()

    def do_POST(self):
        global pending
        ask = json.loads(self.rfile.read(int(self.headers["content-length"])) or b"{}")
        body, path = ask.get("b", {}), self.path.split("?")[0].removeprefix("/__rgs")
        ok = {"status": {"statusCode": "SUCCESS", "statusMessage": ""}}
        if path == "/wallet/authenticate":
            index = json.loads((BOOKS / "index.json").read_text())
            levels = [round(x * 1e6) for x in (.1, .2, .5, 1, 2, 5, 10, 20, 50, 100)]
            cfg = ask.get("cfg", {})
            if cfg.get("levels"):
                levels = [round(float(x) * 1e6) for x in cfg["levels"].split(",")]
            balance.update(amount=round(float(cfg.get("bal", 10_000)) * 1e6), currency=cfg.get("currency", "USD"))
            extra = {}
            if cfg.get("active"):
                mode, book, bet = cfg["active"].split(":")
                book, bet = deal(mode, int(book)), round(float(bet) * 1e6)
                pending = round(book["payoutMultiplier"] / 100 * bet)
                extra = {"round": {"roundID": 1, "amount": bet, "payout": pending, "payoutMultiplier": book["payoutMultiplier"] / 100,
                                   "active": True, "mode": mode, "event": "0", "state": book["events"]}}
            flags = dict.fromkeys(("socialCasino", "disabledFullscreen", "disabledTurbo", "disabledSuperTurbo", "disabledAutoplay", "disabledSlamstop",
                                   "disabledSpacebar", "disabledBuyFeature", "displayNetPosition", "displayRTP", "displaySessionTimer"), False)
            return self.send_json({**ok, **extra, "balance": balance, "config": {
                "minBet": levels[0], "maxBet": levels[-1], "stepBet": levels[0], "betLevels": levels, "defaultBetLevel": round(float(cfg.get("def", 1)) * 1e6),
                "betModes": {m["name"].upper(): {"mode": m["name"], "costMultiplier": m["cost"], "feature": False} for m in index["modes"]},
                "jurisdiction": {**flags, "minimumRoundDuration": 0}}})
        if path == "/wallet/play":
            mode, amount = body["mode"].lower(), body["amount"]
            cost = next(m["cost"] for m in json.loads((BOOKS / "index.json").read_text())["modes"] if m["name"] == mode)
            book = deal(mode, ask.get("want"))
            balance["amount"] -= round(amount * cost)
            pending = round(book["payoutMultiplier"] / 100 * amount)
            print(mode, "book", book["id"], book["payoutMultiplier"] / 100, "x", flush=True)
            return self.send_json({**ok, "balance": balance, "round": {
                "roundID": random.randrange(1, 10 ** 9), "amount": amount, "payout": pending, "payoutMultiplier": book["payoutMultiplier"] / 100,
                "active": pending > 0, "mode": mode, "event": "0", "state": book["events"]}})
        if path == "/wallet/end-round":
            balance["amount"] += pending
            pending = 0
        if path.startswith("/bet/replay/"):
            mode, event = path.split("/")[-2:]
            book = deal(mode.lower(), int(event))
            return self.send_json({"id": book["id"], "payoutMultiplier": book["payoutMultiplier"] / 100, "state": book["events"]})
        self.send_json({**ok, "balance": balance})

    def log_message(self, *_):
        pass


print("serving", BUILD, flush=True)
ThreadingHTTPServer.request_queue_size = 256  # a page asks for ~260 files at once; the default of 5 refuses some
ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=str(BUILD))).serve_forever()
