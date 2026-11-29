"""把各款 design/source 裡「有 CC0 授權紀錄的原始錄音」收進 wp/library/sounds/cc0-raw/。

- 只收原始錄音（manifest 的 source_file / raw_file / file 指到的檔），不收各款渲染好的成品，
  避免兩款遊戲用到同一支成品音效。
- 依實際檔案 sha256 去重；跟 kenney/ 重複的跳過（sha256 前 16 碼比對）。
- 依來源分資料夾：github repo 名、opengameart 頁面、freesound、bigsoundbank。
- 產生 cc0-raw/catalog.json（作者、來源網址、授權、原始檔名、哪幾款用過）。

在 wp/ 跑：python library/sounds/build_raw_pool.py
重跑安全：已複製的檔案會覆寫成同內容。
"""
import hashlib, json, re, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPS = HERE.parents[1] / "apps"
OUT = HERE / "cc0-raw"
AUDIO = {".wav", ".ogg", ".flac", ".mp3", ".aif", ".aiff"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pack_of(url):
    u = (url or "").lower()
    if "github.com" in u:
        m = re.search(r"github\.com/([^/]+)/([^/#?]+)", url)
        return m.group(2) if m else "github"
    if "opengameart.org" in u:
        return "oga-" + url.rstrip("/").split("/")[-1][:40]
    for k in ("freesound", "bigsoundbank", "kenney"):
        if k in u:
            return k
    return "misc"


def rows_of(f):
    d = json.loads(f.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("sources") or d.get("items") or list(d.values())
    return [r for r in d if isinstance(r, dict)]


def resolve(folder, row):
    names = [row.get(k) for k in ("source_file", "raw_file", "file")]
    for n in filter(None, names):
        for cand in (folder / n, folder / "raw" / n, folder / "raw" / Path(n).name):
            if cand.is_file() and cand.suffix.lower() in AUDIO:
                return cand
    # 有些 manifest 只記原始檔名：在來源資料夾裡（不含成品／預覽／QA）找同名檔
    from urllib.parse import unquote
    wanted = {Path(str(row.get("original_filename") or "")).name.lower(),
              Path(unquote(str(row.get("download_url") or "")).split("?")[0]).name.lower()} - {""}
    if not wanted:
        return None
    if folder not in _index:
        idx = {}
        for p in folder.rglob("*"):
            if p.suffix.lower() in AUDIO and not (set(p.relative_to(folder).parts[:-1]) & SKIP_DIRS):
                idx.setdefault(p.name.lower(), p)
        _index[folder] = idx
    for w in wanted:
        if w in _index[folder]:
            return _index[folder][w]
    return None


_index = {}
SKIP_DIRS = {"approved", "preview", "qa", "archive", "masters", "before", "after", "renders", "out", "export"}


def main():
    kenney = set()
    for pack in json.loads((HERE / "catalog.json").read_text(encoding="utf-8")):
        if pack.get("group", "kenney") == "kenney":
            kenney |= {f["sha256"] for f in pack["files"]}
    pool, skipped_kenney, unlicensed = {}, 0, 0
    for man in sorted(APPS.glob("*/design/source/*/*.json")):
        if man.name not in ("SOURCES.json", "LICENSES.json"):
            continue
        app = man.parts[-5]
        for row in rows_of(man):
            lic = row.get("license") or row.get("licence")
            src = resolve(man.parent, row)
            if not src:
                continue
            if lic != "CC0-1.0":
                unlicensed += 1
                continue
            h = sha(src)
            if h[:16] in kenney:
                skipped_kenney += 1
                continue
            e = pool.setdefault(h, {
                "sha256": h, "source_url": row.get("source_url"), "download_url": row.get("download_url"),
                "author": row.get("author"), "license": lic,
                "original_filename": row.get("original_filename"), "src": src, "used_by": set(), "ids": set()})
            e["used_by"].add(app)
            if row.get("id"):
                e["ids"].add(row["id"])
    if OUT.exists():
        shutil.rmtree(OUT)
    catalog, names = {}, set()
    for h, e in sorted(pool.items(), key=lambda kv: (pack_of(kv[1]["source_url"]), str(kv[1]["original_filename"]))):
        pack = pack_of(e["source_url"])
        orig = Path(str(e["original_filename"] or e["src"].name)).stem
        base = re.sub(r"[^A-Za-z0-9_.-]+", "_", orig)[:60] or e["src"].stem
        name, i = base, 2
        while (pack, name) in names:
            name, i = f"{base}_{i}", i + 1
        names.add((pack, name))
        rel = Path("cc0-raw") / pack / (name + e["src"].suffix.lower())
        (HERE / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(e["src"], HERE / rel)
        p = catalog.setdefault(pack, {"pack": pack, "group": "cc0-raw", "source_url": e["source_url"],
                                      "license": "CC0-1.0", "files": []})
        p["files"].append({"path": rel.as_posix(), "name": name, "bytes": (HERE / rel).stat().st_size,
                           "sha256": h[:16], "author": e["author"], "original_filename": e["original_filename"],
                           "download_url": e["download_url"], "used_by": sorted(e["used_by"]),
                           "ids": sorted(e["ids"])})
    packs = sorted(catalog.values(), key=lambda p: p["pack"])
    for p in packs:
        p["count"] = len(p["files"])
    OUT.mkdir(exist_ok=True)
    (OUT / "catalog.json").write_text(json.dumps(packs, ensure_ascii=False, indent=1), encoding="utf-8")
    # 給 listen.html 試聽：cc0-raw 各來源＋lumina-renders
    extra = [dict(p, pack="cc0-raw/" + p["pack"]) for p in packs]
    renders = sorted((HERE / "lumina-renders").glob("*.wav"))
    if renders:
        extra.append({"pack": "lumina-renders", "group": "lumina", "license": "Lumina Open Game Audio License 1.0",
                      "count": len(renders),
                      "files": [{"path": f"lumina-renders/{r.name}", "name": r.stem, "bytes": r.stat().st_size}
                                for r in renders]})
    (HERE / "catalog_extra.js").write_text("window.EXTRA_SOUNDS = " + json.dumps(extra, ensure_ascii=False) + ";\n",
                                           encoding="utf-8")
    total = sum(p["count"] for p in packs)
    mb = sum(f["bytes"] for p in packs for f in p["files"]) / 1024 ** 2
    print(f"cc0-raw：{len(packs)} 個來源、{total} 個原始錄音、{mb:.1f} MB；跳過與 Kenney 重複 {skipped_kenney}、非 CC0 {unlicensed}")
    for p in packs:
        print(f"  {p['pack']}: {p['count']}")


if __name__ == "__main__":
    main()
