# Dock interface recordings

The following WAVs are rebuilt by `node design/export_ui_audio.mjs` from Lumina SFX recordings released under CC0 1.0.

| WAV | Recording sources |
| --- | --- |
| ui-press.wav | [Light Switch ON / OFF by FillSoko](https://freesound.org/people/FillSoko/sounds/257958/), [Furniture Drawers by Vrymaa](https://freesound.org/people/Vrymaa/sounds/802695/) |
| dock-enter.wav | [Jump Landing Wood by IPaddeh](https://freesound.org/people/IPaddeh/sounds/422857/), [Wooden Chest Lid Close by The_Frisbee_of_Peace](https://freesound.org/people/The_Frisbee_of_Peace/sounds/573648/) |
| ui-credit.wav | [Coins Drop on Table by DBS_Sounds](https://freesound.org/people/DBS_Sounds/sounds/613164/), [Light Switch ON / OFF by FillSoko](https://freesound.org/people/FillSoko/sounds/257958/) |
| award-launch.wav | [Furniture Drawers by Vrymaa](https://freesound.org/people/Vrymaa/sounds/802695/), [Coins Drop on Table by DBS_Sounds](https://freesound.org/people/DBS_Sounds/sounds/613164/) |
| award-post.wav | [Wooden Chest Lid Close by The_Frisbee_of_Peace](https://freesound.org/people/The_Frisbee_of_Peace/sounds/573648/), [Steel Drawer Open & Close by The_Isot_is_Back](https://freesound.org/people/The_Isot_is_Back/sounds/643502/), [Coins Drop on Table by DBS_Sounds](https://freesound.org/people/DBS_Sounds/sounds/613164/) |
| bobber-plop-a.wav, bobber-plop-b.wav | [Waterdrop falling on water surface by damarlo](https://freesound.org/people/damarlo/sounds/736528/), two trimmed takes with different low-pass settings |
| water-slap.wav | [water splash by audiosmedia](https://freesound.org/people/audiosmedia/sounds/243519/) and [Water Splash by felix.blume](https://freesound.org/people/felix.blume/sounds/434978/), layered for the fin's surface strike |
| tail-return.wav | [Waterdrop falling on water surface by damarlo](https://freesound.org/people/damarlo/sounds/736528/) and [water splash by audiosmedia](https://freesound.org/people/audiosmedia/sounds/243519/), layered for the weight of the returning tail-spray droplets |
| reel-catch-a.wav, reel-catch-b.wav | [Ratchet Wrench Fast Multiple by Rudmer_Rotteveel](https://freesound.org/people/Rudmer_Rotteveel/sounds/591529/), two isolated catches trimmed and filtered |
| ice-settle.wav | [Break Ice by davilca](https://freesound.org/people/davilca/sounds/677230/) and [Egg shell crunching by greenlinker](https://freesound.org/people/greenlinker/sounds/757512/), raw layers from Lumina's `frosted-pond-ice-fragments-land-below` recipe |
| catch-post.wav | [KSHarp_D4_mf1 concert harp by VCSL](../../../library/sounds/cc0-raw/VCSL/KSHarp_D4_mf1.wav), layered over the wooden drawer and coin recordings above |
| harbor-laps.wav | [Waves Lapping a Pebbled Beach by apintofmild](https://freesound.org/people/apintofmild/sounds/819474/), two filtered takes with overlapping fades at both joins |

The heavy tail plume uses the upper-left shape from Effekseer contributor Pierre's CC0 sample `01_Pierre01/Texture/Splash.png`. `design/export_art.py` crops it and applies Fjord Haul's three-tone water palette. The game mirrors and scales that shape at the fin's contact and draws the individual droplets and return ripples in Canvas.

Return foam uses `01_NextSoft01/Texture/Foam002.png` and `Foam003.png` from Effekseer's NextSoft CC0 samples. The second tail ripple stretches and mirrors the upper-right flecks in Pierre's `Splash.png` along the surface. The exporter applies the same water palette to all three textures. The bobber uses the shorter filtered drop recordings and the heavy return uses its own two-recording mix.

The falling ice uses a recolored NextSoft `01_NextSoft01/Texture/Crystal001.png` from the Effekseer CC0 samples. The fish-value trail uses the in-house `wins/lines/styles/water/water_head.webp` atlas. The background reflection uses Fjord Haul's painted harbor artwork and follows the water-only displacement approach in Ink Studio's Tide Reflection recipe.
