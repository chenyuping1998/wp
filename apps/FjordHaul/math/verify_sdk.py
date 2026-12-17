"""Run the workspace Math SDK checks on the Fjord Haul package."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace

math_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(math_dir.parents[3] / "math-sdk"))
from utils.rgs_verification import execute_all_tests

if __name__ == "__main__":
    library = math_dir / "library"
    publish = library / "publish_files"
    index = json.loads((publish / "index.json").read_text(encoding="utf-8"))
    modes = [
        SimpleNamespace(
            get_name=lambda mode=mode: mode["name"],
            get_cost=lambda mode=mode: mode["cost"],
        )
        for mode in index["modes"]
    ]
    execute_all_tests(SimpleNamespace(bet_modes=modes, publish_path=publish, library_path=library))
