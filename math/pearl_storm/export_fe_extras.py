"""Print the rules the SDK's config_fe file does not carry, as JSON for the front end."""

import json

from game_config import GameConfig

c = GameConfig()
print(
    json.dumps(
        {
            "scatterPays": {str(k): v for k, v in c.scatter_pays.items()},
            "freeSpins": {
                "trigger": min(c.freespin_triggers[c.basegame_type]),
                "spins": c.freespin_triggers[c.basegame_type][4],
                "retrigger": min(c.freespin_triggers[c.freegame_type]),
                "retriggerSpins": c.freespin_triggers[c.freegame_type][3],
            },
            "pearls": {"values": c.pearl_values, "tierMax": [8, 25, 50, 500]},
        }
    )
)
