"""Rebuild Spray Monkey's sampled music and sound effects."""
import argparse
from pathlib import Path
import runpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--music-only', action='store_true', help='Keep the shipped effects and ambience')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
engine = runpy.run_path(str(root / 'design/source/spray_audio/build_engine_v3.py'))
studio = engine['StudioV3'](root, 'spray')
if args.music_only:
    studio.rebuild_music()
else:
    studio.run()
