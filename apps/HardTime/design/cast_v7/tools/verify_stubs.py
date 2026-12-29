"""Playtest shells for the packaged-build checks, made from dist/hardtime-playtest (ship.sh step 5 calls this).

The pick screen stands between the intro card and the board, so the shared tools would click into it:
  dist/hardtime-verify/ui      the boss is remembered: bar_audit, package_ui_shots, held_space (design/verify.json "stub")
  dist/hardtime-verify/phone   every inmate is shown once and it plays on as the bruiser: phone_memory_probe (B16)
"""
import shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[6]; SRC = ROOT / 'dist/hardtime-playtest'; HERE = Path(__file__).resolve().parent
PRE = {'ui': "// packaged-build checks: skip the pick screen\ntry { localStorage.setItem('hardTime.inmate', 'prisoner'); } catch {}\n",
       'phone': (HERE / 'phone_memory_three_prefix.js').read_text()}
for name, pre in PRE.items():
    d = ROOT / 'dist/hardtime-verify' / name; d.mkdir(parents=True, exist_ok=True)
    (d / 'stub.js').write_text(pre.rstrip('\n') + '\n' + (SRC / 'stub.js').read_text())
    data = d / 'stub-data.js'; data.unlink(missing_ok=True); data.symlink_to(SRC / 'stub-data.js')
    # motion_life.py (B22) serves the folder itself: the rest of the playtest build, linked. Without it the check was pointed at
    # the playtest build, stood on the pick screen and reported a backdrop that does not move (2026-12-28).
    for part in SRC.iterdir():
        if part.name in ('stub.js', 'stub-data.js'): continue
        link = d / part.name
        if link.is_symlink() or link.is_file(): link.unlink()
        elif link.is_dir(): shutil.rmtree(link)
        if part.name == '_app': shutil.copytree(part, link)      # a real folder: the check looks for the bundle's name without following links
        else: link.symlink_to(part)
print('   verify shells:', ', '.join(PRE))
