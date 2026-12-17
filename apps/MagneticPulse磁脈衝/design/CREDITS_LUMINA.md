# Lumina SFX

Magnetic Pulse uses edited PCM renders from Lumina SFX 1.5.0, commit `9ee6301`, in `wp/library/sounds/lumina-sfx`. The sound assets use the Lumina Open Game Audio License 1.0. Source-recording credits and CC0 terms are in the library's `sources/recordings.json`. The game ships the cues listed below.

| Game cue | Lumina recipe | Edit |
| --- | --- | --- |
| `coilCharge` | `capacitor-charge-up` and dry air-brake recording | Retimed to 530 ms, with a quieter tonal layer and recorded pressure underneath |
| `clearWind` | `truck-air-brake-release` recording | Short pressure hiss trimmed to the lead-in before the break |
| `clearFoley` | `ceramic-pot-cracked-under-pressure` | Isolated the ceramic snap and aligned it with the existing metal impact |
| `clearFoleyHeavy` | `ceramic-pot-cracked-under-pressure` | Offset two filtered attacks over a metal plate impact for the fourth clear |
| `clearCrackEcho` | `ceramic-pot-cracked-under-pressure` | Shorter, higher contact layered with light plate foley for the second award group |
| `clearFoleyTail` | `window-glass-shatter` | Isolated the scatter after the initial hit and layered it with chip foley |
| `clearSeat` | `response-rocker` recording, take 1 | Trimmed switch contact with Kenney latch and light plate foley for the shared magnetic close |
| `clearSeatHeavy` | `armored-target-defeated-panel-latch` and `response-rocker` | Cropped panel impact and dry switch contact, with a short plate body and a delayed metal glint for the fourth magnetic lock |
| `refill` | `steel-drawer-open` recording | Rail movement excerpt without the drawer stop |
| `refillFoley` | `equipment-wheel-next-detent` | Short ratchet detail layered under the existing light plate impact |
| `refillFoleyAlt`, `refillFoleySeat` | `response-rocker` recording | Separate short contact and heavier final stop, blended with plate foley |
| `reelStop`, `reelStopEnd` | `response-rocker`, `equipment-wheel-next-detent`, `armored-target-defeated-panel-latch` | Filtered plate, detent and cabinet contact shortened for ordinary reel stops |
| `irisLock` | `armored-target-defeated-panel-latch` | Cropped the first metal contact and layered a short plate resonance |
| `startupDoorOpen` | `steel-drawer-open`, `truck-air-brake-release`, `response-rocker` recordings | Filtered and retimed dry rail, pressure release and switch contact for the startup doors |
| `uiTap`, `stakeTick` | `response-rocker`, `equipment-wheel-next-detent` | Compact control and stake detents with different metal transients |
| `spinEngage` | `steel-drawer-open`, `armored-target-defeated-panel-latch` | Rail take pitched up under a cabinet detent and close plate attack |
| `beamWarm`, `beamCold` | `truck-air-brake-release` | Separate filtered and retimed pressure takes, layered with plate contact |
| `hit`, `double` | `ceramic-pot-cracked-under-pressure`, `window-glass-shatter`, `response-rocker` | Ceramic attack on the first contact, glass and switch layers over a heavier plate on the second |

Run `python design/build_sampled_foley.py` from the app folder to regenerate the runtime cues using the local Lumina checkout and the project's foley sources. The script expects the original `charge.wav` from `design/generate_pulse_audio.py`.
