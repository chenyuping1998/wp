"""抓 Kenney.nl 全部音效包（CC0）到 wp/library/sounds/kenney/<包名>/，並產生 catalog。

用法（在 wp/ 下）：
    python library/sounds/fetch_kenney.py            # 已存在的包會跳過
    python library/sounds/fetch_kenney.py --force    # 全部重抓

走官方頁面的「Continue without donating」流程（/download-link/<id> 拿簽名網址）。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "kenney"
UA = {"User-Agent": "Mozilla/5.0 (asset-fetch)"}
CATEGORY = "https://kenney.nl/assets/category:Audio"
AUDIO_EXT = {".ogg", ".wav", ".mp3"}


def get(url: str, referer: str | None = None) -> bytes:
    headers = dict(UA)
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def list_packs() -> list[str]:
    html = get(CATEGORY).decode("utf-8", "replace")
    slugs = sorted(set(re.findall(r"kenney\.nl/assets/([a-z0-9-]+)", html)))
    return [s for s in slugs if s not in {"category", "series", "tag"}]


def fetch_pack(slug: str, force: bool) -> dict:
    dest = OUT / slug
    if dest.exists() and not force:
        print(f"  skip {slug}（已存在）")
    else:
        page = get(f"https://kenney.nl/assets/{slug}").decode("utf-8", "replace")
        if "CC0" not in page:
            raise SystemExit(f"{slug}: 頁面沒看到 CC0，停下來人工確認")
        m = re.search(r"data-download-id='([0-9a-f]+)'", page)
        if not m:
            raise SystemExit(f"{slug}: 找不到 download id")
        page_url = f"https://kenney.nl/assets/{slug}"
        link = json.loads(get(f"https://kenney.nl/download-link/{m.group(1)}", page_url))["url"]
        data = get(link, page_url)
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                name = Path(info.filename)
                if name.is_absolute() or ".." in name.parts:
                    continue  # 防路徑穿越
                if name.suffix.lower() not in AUDIO_EXT and name.name.lower() not in {"license.txt"}:
                    continue  # 只留音檔與授權（不要預覽圖、網址捷徑）
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(info))
        print(f"  ok   {slug}（{len(data)/1e6:.1f} MB zip）")

    files = []
    for p in sorted(dest.rglob("*")):
        if p.suffix.lower() in AUDIO_EXT:
            files.append({
                "path": p.relative_to(HERE).as_posix(),
                "name": p.stem,
                "bytes": p.stat().st_size,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16],
            })
    return {
        "pack": slug,
        "source_url": f"https://kenney.nl/assets/{slug}",
        "author": "Kenney (www.kenney.nl)",
        "license": "CC0-1.0",
        "count": len(files),
        "files": files,
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    packs = list_packs()
    print(f"找到 {len(packs)} 個音效包：{', '.join(packs)}")
    catalog = [fetch_pack(s, args.force) for s in packs]
    (HERE / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "catalog.js").write_text(
        "window.KENNEY_SOUNDS = " + json.dumps(catalog, ensure_ascii=False) + ";\n", encoding="utf-8")
    total = sum(c["count"] for c in catalog)
    print(f"完成：{len(catalog)} 包、{total} 個音檔 → library/sounds/catalog.json")


if __name__ == "__main__":
    sys.exit(main())
