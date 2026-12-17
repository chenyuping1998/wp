from pathlib import Path
import subprocess,sys
QA=Path(__file__).resolve().parent;ROOT=QA.parents[3];theme=QA.parent.name.removesuffix('_audio')
subprocess.run(['node',str(QA/'export_audio_polish_scenarios.mjs'),str(ROOT),theme],check=True)
subprocess.run([sys.executable,str(QA/'render_audio_polish_scenarios.py'),str(ROOT),theme],check=True)
