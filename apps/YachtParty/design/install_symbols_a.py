"""Install Starboard Sweetheart symbols batch A into the game (2026-12-06).

    /Applications/anaconda3/bin/python3 -I design/install_symbols_a.py

Source: new-games/yacht-party/art/2026-12-04-symbols-a/out/ (built by art/build_symbols.py from the Codex
deliveries, Claude's first picks). Copies every yp*.png into static/assets/yacht/, keeping the greybox placeholders
it replaces in design/_greybox_symbols_1204/ (once), and writes design/symbols_a_installed.json (sha256 of each file,
so a later rebuild of the art can be told apart from what the game ships).
"""
import hashlib, json, shutil
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SRC = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-04-symbols-a/out')
DST = APP / 'static/assets/yacht'
KEEP = APP / 'design/_greybox_symbols_1204'
rec = {}
for p in sorted(SRC.glob('yp*.png')):
    d = DST / p.name
    if d.exists() and not (KEEP / p.name).exists():
        KEEP.mkdir(exist_ok=True)
        shutil.copy2(d, KEEP / p.name)
    shutil.copy2(p, d)
    rec[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
(APP / 'design/symbols_a_installed.json').write_text(json.dumps({'source': str(SRC), 'files': rec}, indent=1))
print(f'installed {len(rec)} files into {DST}; placeholders kept in {KEEP}')
