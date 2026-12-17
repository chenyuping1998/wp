"""Rebuild gallery audio (v3: Kenney CC0 object layer + v2 theme recordings/music)."""
from pathlib import Path
import runpy
ROOT=Path(__file__).resolve().parents[1]
engine=runpy.run_path(str(ROOT/'design/source/gallery_audio/build_engine_v3.py'))
engine['StudioV3'](ROOT,'gallery').run()
