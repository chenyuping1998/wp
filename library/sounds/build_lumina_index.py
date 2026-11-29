"""產生 lumina-sfx 的老虎機用途索引：wp/library/sounds/LUMINA_INDEX.md。

依老虎機事件用關鍵字從 lumina-sfx/catalog.json 挑候選配方 id，另列 139 個類別。
這只是「先從哪幾支聽起」的清單；最後一定要渲染出來用耳朵聽、量頻譜。
在 wp/ 跑：python library/sounds/build_lumina_index.py
"""
import json, re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAT = HERE / "lumina-sfx" / "catalog.json"

# (事件, 關鍵字, 只要 loop / 只要 one-shot / 都可)
EVENTS = [
    ("bar 按鈕／選單／開關", "click tap toggle tab button menu switch detent press", "shot"),
    ("押注加減／籌碼／金幣", "coin chip cash payout counter purse", "shot"),
    ("轉輪開轉／拉桿", "lever crank ratchet spin wind start", "shot"),
    ("停輪／卡榫落定", "latch clunk lock seat slam stop settle thud", "shot"),
    ("獎圖落地／壓下", "drop land plate impact set placed thump", "shot"),
    ("小獎／收集／完成", "chime reward pickup complete collect accepted save", "shot"),
    ("跑分計數 tick", "tick count ticker index step", "shot"),
    ("期待音／蓄力／升起", "charge rise riser build hum whir spool power", "any"),
    ("消除／碎裂／破壞", "shatter crack break smash crumble splinter cracked", "shot"),
    ("爆炸／大獎重擊", "explosion blast boom burst detonation pressure flare", "shot"),
    ("轉場 whoosh／揭幕", "whoosh swipe wipe swish transition cut reveal fold unfold flyby", "shot"),
    ("魔法／能量／電", "magic spell zap laser energy electric arc plasma crystal portal shield", "any"),
    ("雷電", "thunder lightning thunderclap", "any"),
    ("背景環境 loop（雨火風水）", "rain fire wind water surf ocean storm crackle", "loop"),
    ("動物／生物", "animal creature growl bird cat dog cow horse wildlife", "any"),
    ("機械／裝置（科幻、工坊）", "machine motor servo hydraulic console hardware generator", "any"),
]


def words(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def main():
    sounds = json.loads(CAT.read_text(encoding="utf-8"))["sounds"]
    out = ["# Lumina SFX 老虎機用途索引（自動產生，勿手改）", "",
           f"來源：`lumina-sfx/catalog.json`，共 {len(sounds)} 支配方。重產：在 wp/ 跑 `python library/sounds/build_lumina_index.py`。",
           "", "用法：挑 id → `node --experimental-strip-types scripts/remix.mjs <id> --id <輸出名> --format wav --dest <絕對路徑>`（在 lumina-sfx/ 下、用 E 槽 node）。",
           "關鍵字比對很粗，**一定要渲染出來聽**；更精準的找法是 `node scripts/search.mjs --intent \"<英文描述>\" --limit 10`。", ""]
    for title, kw, kind in EVENTS:
        keys = set(kw.split())
        scored = []
        for s in sounds:
            if kind == "loop" and not s.get("loopable"):
                continue
            if kind == "shot" and s.get("loopable"):
                continue
            w = words(s["id"]) | words(" ".join(s.get("tags", []))) | words(s.get("name", ""))
            hit = len(keys & w)
            if hit:
                scored.append((-hit, s.get("durationSec", 9), s))
        scored.sort(key=lambda t: (t[0], t[1]))
        out += [f"## {title}", "", f"關鍵字：`{kw}`｜符合 {len(scored)} 支，列前 20", "",
                "| id | 秒 | 類別 |", "|---|---|---|"]
        for _, d, s in scored[:20]:
            out.append(f"| `{s['id']}` | {d} | {s.get('collection', '')} |")
        out.append("")
    cols = defaultdict(list)
    for s in sounds:
        cols[(s.get("category", ""), s.get("collection", ""))].append(s)
    out += ["## 全部類別", "", "| 大類 | 類別 | 數量 | 範例 id |", "|---|---|---|---|"]
    for (cat, col), lst in sorted(cols.items()):
        out.append(f"| {cat} | {col} | {len(lst)} | " + "、".join(f"`{s['id']}`" for s in lst[:3]) + " |")
    (HERE / "LUMINA_INDEX.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote LUMINA_INDEX.md", len(cols), "collections")


if __name__ == "__main__":
    main()
