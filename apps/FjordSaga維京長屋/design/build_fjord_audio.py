"""Rebuild fjord audio (v3: Kenney CC0 object layer + v2 theme recordings/music)."""
from pathlib import Path
import runpy
ROOT=Path(__file__).resolve().parents[1]
engine=runpy.run_path(str(ROOT/'design/source/fjord_audio/build_engine_v3.py'))
engine['StudioV3'](ROOT,'fjord').run()
