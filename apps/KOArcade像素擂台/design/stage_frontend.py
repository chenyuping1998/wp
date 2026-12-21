#!/usr/bin/env python3
"""Refresh code exactly; preserve compressed staged art until its source changes."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from game_settings import APP, WORKSPACE

parser = argparse.ArgumentParser()
parser.add_argument('--build', type=Path, default=APP / 'build')
parser.add_argument('--root', type=Path, default=WORKSPACE / 'upload/HairpinHeat')
parser.add_argument('--refresh-assets', action='append', default=[], help='Explicit asset folder/file to refresh, including first migration')
args = parser.parse_args()
for item in args.refresh_assets:
    if Path(item).is_absolute() or '..' in Path(item).parts or not item.startswith('assets/'):
        parser.error('--refresh-assets must be a relative assets/ path')
source = args.build
root = args.root
stage = root / 'frontend'
record = root / 'SOURCE-ASSETS-SHA256.json'
previous = json.loads(record.read_text()) if record.exists() else {}
current = {}
if not (source / 'index.html').exists():
    raise SystemExit('Build HairpinHeat before staging')
stage.mkdir(parents=True, exist_ok=True)
shutil.copy2(source / 'index.html', stage / 'index.html')
# The build manifest and entry points must change together. Retain no old code.
shutil.copytree(source / '_app', stage / '_app', dirs_exist_ok=True)
immutable = stage / '_app/immutable'
expected = {p.relative_to(source / '_app/immutable') for p in (source / '_app/immutable').rglob('*') if p.is_file()}
for p in immutable.rglob('*'):
    if p.is_file() and p.relative_to(immutable) not in expected:
        p.unlink()
# Hairpin Heat 2026-11-25: the source games' leftovers that used to be filtered here (audio/wild_alchemy,
# castSpine43, sprites/wildAlchemy*, sprites/coin, cast43/{ronin,kunoichi,bigwin}) were moved out of static/
# to new-games/hairpin-heat/_removed_from_app_1125/, so the build no longer has them. They are NOT filtered
# here: a filter would also hide an old folder from ship.sh's folder check, which reads the staged tree.
# The one exclusion is the art export's own manifest (written into static/ by
# new-games/hairpin-heat/art/tools/build_checks.py, which still reads it there): src never loads it (it is
# only cited in comments), and its notes name the source game's art ("replaces icon_kunai.png"), which
# ship.sh's contamination grep fails. Bounty Blade excluded its manifest_1114.json the same way.
EXCLUDE = ('assets/sprites/hairpinHeat/manifest_1123.json',)
updated = 0
skipped = 0
for p in source.rglob('*'):
    if not p.is_file():
        continue
    rel = p.relative_to(source)
    if rel.parts[0] == '_app' or str(rel) == 'index.html':
        continue
    if str(rel).startswith(EXCLUDE):
        skipped += 1
        continue
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    current[str(rel)] = digest
    target = stage / rel
    force = any(str(rel) == prefix.rstrip('/') or str(rel).startswith(prefix.rstrip('/') + '/') for prefix in args.refresh_assets)
    if force or not target.exists() or (str(rel) in previous and previous[str(rel)] != digest):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        updated += 1
# Staged files the build no longer has are leftovers of an earlier skin (2026-11-11: the first restage after
# the Hard Time interim art still shipped assets/castLayers and ten hardTime* sprite folders). Remove them.
removed = 0
for p in sorted(stage.rglob('*'), reverse=True):
    rel = p.relative_to(stage)
    if rel.parts[0] == '_app' or str(rel) == 'index.html':
        continue
    if p.is_file() and str(rel) not in current:
        p.unlink()
        removed += 1
    elif p.is_dir() and not any(p.iterdir()):
        p.rmdir()
record.write_text(json.dumps(current, indent=2) + '\n')
print(f'OK: refreshed frontend code, {updated} new/changed assets, {removed} stale files removed, {skipped} source-game files left out; existing compressed art retained')
