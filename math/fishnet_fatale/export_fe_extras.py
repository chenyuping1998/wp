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
            # Fishnet Fatale: each buy tier's length (MATINEE 10, LATE SHOW / HEADLINER 15, MIDNIGHT GALA 20)
            "buySpins": {m.get_name(): c.fs_spins_by_mode.get(m.get_name(), c.freespin_triggers[c.basegame_type][4])
                         for m in c.bet_modes if m.get_buybonus()},
            "galaValues": c.gala_values,
        }
    )
)
