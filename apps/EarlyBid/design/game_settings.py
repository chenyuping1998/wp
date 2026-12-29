"""Where this game's things are, and the config the frontend renders (no copied caps or RTPs)."""
import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parents[2]
NAME = 'SoldToTheSwan'
UPLOAD = WORKSPACE / 'upload' / NAME
DEFAULT_BUNDLE = UPLOAD / 'math'


def frontend_config():
    source = (APP / 'src/game/config.ts').read_text(encoding='utf-8')
    match = re.search(r'export default\s*(\{.*\})\s*(?:as const)?\s*;', source, re.S)
    if not match:
        raise ValueError('cannot parse src/game/config.ts')
    return json.loads(match.group(1))
