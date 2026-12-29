"""design/natural_ref.json: natural statistics of the C++ prototype for every mode (new mode keys).

    python design/make_natural_ref.py            # compiles design/natural_ref.cpp in a temp folder, about 3 minutes
    python design/make_natural_ref.py --from DIR # only collects DIR/ref_<prototype key>.json
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
from game_config import PROTO_KEY, SPIN  # noqa: E402

SALT = 11


def main():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        folder = sys.argv[2] if sys.argv[1:2] == ["--from"] else tmp
        if folder == tmp:
            subprocess.run(["clang++", "-O3", "-std=c++17", "-DNTH=4", os.path.join(HERE, "natural_ref.cpp"), "-o", f"{tmp}/ref"], check=True)
        for mode, key in PROTO_KEY.items():
            if folder == tmp:
                n = 120_000_000 if mode in SPIN else 12_000_000
                with open(f"{tmp}/ref_{key}.json", "w", encoding="utf-8") as handle:
                    subprocess.run([f"{tmp}/ref", key, str(n), str(SALT)], stdout=handle, check=True)
            out[mode] = json.load(open(f"{folder}/ref_{key}.json", encoding="utf-8"))
            print(mode, f"{out[mode]['n']:,}", "rounds, mean", out[mode]["round"]["mean"])
    with open(os.path.join(HERE, "natural_ref.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)


if __name__ == "__main__":
    main()
