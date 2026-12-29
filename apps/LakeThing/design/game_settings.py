"""Where this game's things are, and the config the frontend renders (no copied caps or RTPs). Every other script asks here."""
import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parents[2]
#: the upload folder's name; the player-facing one is GAME_NAME in src/game/gameName.ts
NAME = 'LakeThing'
#: the maths' folder and the key in its file names
GAME_ID = 'lake_thing'
UPLOAD = WORKSPACE / 'upload' / NAME
DEFAULT_BUNDLE = UPLOAD / 'math'
MATH = WORKSPACE / 'math-sdk' / 'games' / GAME_ID
#: the built game with real books behind a fake server (design/ship.sh step 5); never shipped
PLAYTEST = WORKSPACE / 'dist' / 'lake-playtest'
#: briefs, translations and delivered art and sound, outside the public repository
SOURCES = WORKSPACE / 'new-games' / 'lake-thing'


def frontend_config():
    source = (APP / 'src/game/config.ts').read_text(encoding='utf-8')
    match = re.search(r'export default\s*(\{.*\})\s*(?:as const)?\s*;', source, re.S)
    if not match:
        raise ValueError('cannot parse src/game/config.ts')
    return json.loads(match.group(1))
