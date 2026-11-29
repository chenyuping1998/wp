# Lumina SFX 老虎機用途索引（自動產生，勿手改）

來源：`lumina-sfx/catalog.json`，共 2882 支配方。重產：在 wp/ 跑 `python library/sounds/build_lumina_index.py`。

用法：挑 id → `node --experimental-strip-types scripts/remix.mjs <id> --id <輸出名> --format wav --dest <絕對路徑>`（在 lumina-sfx/ 下、用 E 槽 node）。
關鍵字比對很粗，**一定要渲染出來聽**；更精準的找法是 `node scripts/search.mjs --intent "<英文描述>" --limit 10`。

## bar 按鈕／選單／開關

關鍵字：`click tap toggle tab button menu switch detent press`｜符合 134 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `settings-tab-walnut-detent` | 0.137 | Tactile menus |
| `camera-shutter-button-press` | 0.067 | Launch video · Device clicks |
| `click-jacket-keyboard-key-down` | 0.067 | Launch video · Keyboards |
| `stylus-barrel-press` | 0.067 | Launch video · Device clicks |
| `trackball-press` | 0.072 | Launch video · Device clicks |
| `settings-subtab-porcelain-tip` | 0.098 | Tactile menus |
| `menu-tab-snap` | 0.105 | Interface · Navigation |
| `settings-toggle-off-cork` | 0.12 | Tactile menus |
| `settings-toggle-engage-brass` | 0.123 | Tactile menus |
| `physical-light-switch` | 0.134 | Props · Handheld |
| `mechanical-ui-click` | 0.18 | Studio originals · Footsteps & UI |
| `tab-selects-with-a-hard-detent` | 0.188 | Interface · Tactile decisions |
| `camera-shutter-button-double-click` | 0.29 | Launch video · Device clicks |
| `camera-shutter-button-press-and-hold` | 0.557 | Launch video · Device clicks |
| `radial-menu-detent-short-tick` | 0.064 | Feedback · Menu and interaction |
| `camera-shutter-button-release` | 0.067 | Launch video · Device clicks |
| `chiclet-keyboard-key-down` | 0.067 | Launch video · Keyboards |
| `desktop-mouse-press` | 0.067 | Launch video · Device clicks |
| `glass-trackpad-press` | 0.067 | Launch video · Device clicks |
| `laptop-scissor-keyboard-key-down` | 0.067 | Launch video · Keyboards |

## 押注加減／籌碼／金幣

關鍵字：`coin chip cash payout counter purse`｜符合 17 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `coin-counter-payout-settle` | 0.244 | Tactile feedback · coin counter |
| `coin-counter-slot-touch` | 0.09 | Tactile feedback · coin counter |
| `coin-counter-coin-reject` | 0.11 | Tactile feedback · coin counter |
| `coin-counter-coin-index` | 0.122 | Tactile feedback · coin counter |
| `coin-counter-change-release` | 0.158 | Tactile feedback · coin counter |
| `coin-counter-deposit-accept` | 0.179 | Tactile feedback · coin counter |
| `coin-counter-till-close` | 0.244 | Tactile feedback · coin counter |
| `coin-counter-count-batch` | 0.297 | Tactile feedback · coin counter |
| `coin-pile-drop` | 1.121 | Props · Handheld |
| `counter-ratchet-increments-once` | 0.126 | Interface · Tactile decisions |
| `armor-chip-confirms-contact` | 0.131 | Interface · Tactile decisions |
| `coin-pickup-chime` | 0.208 | Interface · Inventory & Rewards |
| `keys-set-down-on-wood` | 0.47 | Foley · Hands and equipment |
| `empty-coin-pouch-shakes-flat` | 0.59 | Foley · Hands and equipment |
| `ice-chip-fallout` | 0.76 | Game Combat · Blasts & Debris |
| `coins-swept-into-a-purse` | 0.82 | Foley · Hands and equipment |
| `cards-dealt-onto-a-wooden-counter` | 0.92 | Foley · Hands and equipment |

## 轉輪開轉／拉桿

關鍵字：`lever crank ratchet spin wind start`｜符合 53 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `counter-ratchet-increments-once` | 0.126 | Interface · Tactile decisions |
| `greenhouse-timer-cycle-start` | 0.183 | Tactile feedback · greenhouse timer |
| `arcade-kill-confirm-ratchet-double-click` | 0.259 | Feedback · Elimination and combat |
| `car-handbrake-pull` | 0.34 | Vehicles · Cabin |
| `car-manual-gear-shift` | 0.36 | Vehicles · Cabin |
| `quest-accepted-chime` | 0.472 | Interface · Inventory & Rewards |
| `action-lever-cycle` | 0.5 | Game Combat · Reports & Actions |
| `manual-gearbox-lever-through-neutral` | 0.59 | Propulsion · Contacts and transitions |
| `irrigation-valve-shut` | 0.68 | Farm · Watering |
| `open-road-motorcycle-tiny-gear-or-ratchet-adjustment` | 0.76 | Motion · Road and workshop |
| `trail-mountain-bike-tiny-gear-or-ratchet-adjustment` | 0.76 | Motion · Road and workshop |
| `vintage-runabout-tiny-gear-or-ratchet-adjustment` | 0.76 | Motion · Road and workshop |
| `workshop-electric-utility-cart-tiny-gear-or-ratchet-adjustment` | 0.76 | Motion · Road and workshop |
| `ratchet-at-workbench-short-tightening-stroke` | 0.82 | Props · Everyday equipment |
| `film-camera-advance-lever` | 0.84 | Creator · Camera and practicals |
| `workbench-clamp-tightened` | 0.9 | Foley · Hands and equipment |
| `ratchet-at-workbench-loose-return-stroke` | 1.04 | Props · Everyday equipment |
| `irrigation-valve-open` | 1.06 | Farm · Watering |
| `clockwork-prop-wind-and-unlatch` | 1.1 | Combat audio · Mechanisms and gear |
| `small-coffee-grinder-final-burr-wind-down` | 1.57 | Props · Everyday equipment |

## 停輪／卡榫落定

關鍵字：`latch clunk lock seat slam stop settle thud`｜符合 134 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `paper-title-card-seat` | 0.068 | Launch video · Titles |
| `thumb-on-a-privacy-latch` | 0.335 | Foley · Hands and equipment |
| `door-chain-latch-slide` | 0.37 | Props · Doors & Storage |
| `car-central-lock` | 0.44 | Vehicles · Cabin |
| `wooden-chest-latch-release` | 0.635 | Props · Doors & Storage |
| `latch-jammed-by-grit` | 0.68 | Foley · Hands and equipment |
| `apartment-door-close` | 0.709 | Props · Doors & Storage |
| `key-turn-in-lock` | 0.756 | Props · Doors & Storage |
| `seat-rail-release-and-settle` | 1.15 | Auto · Cabin controls |
| `commuter-sedan-rolling-stop-at-curb` | 2.43 | Propulsion · Road and machinery |
| `electric-delivery-van-rolling-stop-at-curb` | 2.46 | Propulsion · Road and machinery |
| `small-door-latch-close` | 0.103 | Props · Doors & Storage |
| `edit-redo-seat` | 0.115 | Tactile menus · Editing |
| `harbor-helm-rudder-stop` | 0.116 | Tactile feedback · harbor helm |
| `settings-toggle-off-cork` | 0.12 | Tactile menus |
| `toggle-disabled-rubber-latch` | 0.127 | Feedback · Menu and interaction |
| `settings-list-edge-felt-bumper` | 0.143 | Tactile menus |
| `rotary-selector-crosses-one-stop` | 0.147 | Interface · Tactile decisions |
| `menu-cancel-felt-stop` | 0.16 | Feedback · Menu and interaction |
| `crafting-bench-part-seat` | 0.178 | Tactile feedback · crafting bench |

## 獎圖落地／壓下

關鍵字：`drop land plate impact set placed thump`｜符合 160 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `two-foot-landing` | 0.269 | Movement · Actions |
| `car-pothole-thump` | 0.49 | Vehicles · Driving |
| `single-casing-lands-on-checker-plate-landing` | 1.14 | Casing and surface foley |
| `two-casings-tumble-apart-on-checker-plate-landing` | 1.418 | Casing and surface foley |
| `spent-brass-spills-from-a-pouch-on-checker-plate-landing` | 1.63 | Casing and surface foley |
| `plate-glass-partition-fragments-land-below` | 2.006 | Destructible scenery |
| `paper-title-card-seat` | 0.068 | Launch video · Titles |
| `aluminum-plate-keyboard-key-down` | 0.114 | Launch video · Keyboards |
| `aluminum-plate-keyboard-key-up` | 0.114 | Launch video · Keyboards |
| `armor-chip-confirms-contact` | 0.131 | Interface · Tactile decisions |
| `timeline-playhead-set` | 0.132 | Interface · Tactile decisions |
| `inventory-item-place` | 0.141 | Interface · Inventory & Rewards |
| `harbor-helm-course-set` | 0.184 | Tactile feedback · harbor helm |
| `aluminum-plate-keyboard-return` | 0.187 | Launch video · Keyboards |
| `inventory-magnet-seat` | 0.189 | Tactile menus |
| `aluminum-plate-keyboard-spacebar` | 0.199 | Launch video · Keyboards |
| `loadout-card-set-complete` | 0.271 | Tactile feedback · loadout card |
| `menu-item-bounces-out-of-a-slot` | 0.274 | Interface · Tactile decisions |
| `ceramic-mug-set-down` | 0.282 | Props · Handheld |
| `raincoat-sleeve-takes-a-body-blow` | 0.283 | Creature · Physical horror |

## 小獎／收集／完成

關鍵字：`chime reward pickup complete collect accepted save`｜符合 48 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `coin-pickup-chime` | 0.208 | Interface · Inventory & Rewards |
| `quest-completed-chime` | 0.64 | Interface · Inventory & Rewards |
| `loadout-card-set-complete` | 0.271 | Tactile feedback · loadout card |
| `quest-accepted-chime` | 0.472 | Interface · Inventory & Rewards |
| `key-ring-jingle` | 0.508 | Props · Handheld |
| `timer-complete-chime` | 1.1 | Alerts & phones |
| `crafting-ingredient-accepted` | 0.201 | Interface · Tactile decisions |
| `menu-item-lifted-for-dragging` | 0.205 | Interface · Tactile decisions |
| `settings-apply-overcentre-latch` | 0.205 | Tactile menus |
| `photo-viewfinder-capture-confirm` | 0.226 | Tactile feedback · photo viewfinder |
| `dispatch-terminal-delivery-confirm` | 0.229 | Tactile feedback · dispatch terminal |
| `reel-deck-cue-marked` | 0.232 | Tactile feedback · reel deck |
| `crafting-bench-assembly-done` | 0.236 | Tactile feedback · crafting bench |
| `mix-desk-bus-assigned` | 0.238 | Tactile feedback · mix desk |
| `radar-console-target-tagged` | 0.241 | Tactile feedback · radar console |
| `coin-counter-payout-settle` | 0.244 | Tactile feedback · coin counter |
| `score-relay-objective-secured` | 0.246 | Tactile feedback · score relay |
| `map-table-route-plotted` | 0.249 | Tactile feedback · map table |
| `workshop-panel-part-seated` | 0.253 | Tactile feedback · workshop panel |
| `greenhouse-timer-watering-done` | 0.261 | Tactile feedback · greenhouse timer |

## 跑分計數 tick

關鍵字：`tick count ticker index step`｜符合 64 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `settings-slider-knurled-index` | 0.049 | Tactile menus |
| `slider-detent-tick` | 0.092 | Interface · Navigation |
| `settings-focus-felt-tick` | 0.059 | Tactile menus |
| `radial-menu-detent-short-tick` | 0.064 | Feedback · Menu and interaction |
| `score-relay-hit-tick` | 0.09 | Tactile feedback · score relay |
| `hitmarker-cloth-and-sharp-tick` | 0.105 | Feedback · Elimination and combat |
| `edit-redo-seat` | 0.115 | Tactile menus · Editing |
| `toggle-enabled-crisp-upward-tick` | 0.119 | Feedback · Menu and interaction |
| `coin-counter-coin-index` | 0.122 | Tactile feedback · coin counter |
| `crafting-bench-jig-step` | 0.122 | Tactile feedback · crafting bench |
| `dispatch-terminal-cursor-step` | 0.122 | Tactile feedback · dispatch terminal |
| `greenhouse-timer-dial-index` | 0.122 | Tactile feedback · greenhouse timer |
| `loadout-card-card-index` | 0.122 | Tactile feedback · loadout card |
| `photo-viewfinder-aperture-step` | 0.122 | Tactile feedback · photo viewfinder |
| `scoreboard-tally-step` | 0.122 | Tactile feedback · scoreboard tally |
| `workshop-panel-clamp-index` | 0.122 | Tactile feedback · workshop panel |
| `counter-ratchet-increments-once` | 0.126 | Interface · Tactile decisions |
| `rotary-selector-crosses-one-stop` | 0.147 | Interface · Tactile decisions |
| `inventory-stack-split` | 0.165 | Interface · Inventory & Rewards |
| `indoor-hardwood-shoe-step` | 0.235 | Household · Floors |

## 期待音／蓄力／升起

關鍵字：`charge rise riser build hum whir spool power`｜符合 79 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `power-core-spool-up` | 0.82 | Sci-Fi · Devices & Energy |
| `brushed-metal-title-rise` | 0.72 | Launch video · Transitions |
| `celluloid-title-rise` | 0.72 | Launch video · Transitions |
| `fine-grain-title-rise` | 0.72 | Launch video · Transitions |
| `glass-edge-title-rise` | 0.72 | Launch video · Transitions |
| `linen-title-rise` | 0.72 | Launch video · Transitions |
| `low-pass-title-rise` | 0.72 | Launch video · Transitions |
| `silk-title-rise` | 0.72 | Launch video · Transitions |
| `soft-air-title-rise` | 0.72 | Launch video · Transitions |
| `tracing-paper-title-rise` | 0.72 | Launch video · Transitions |
| `velvet-title-rise` | 0.72 | Launch video · Transitions |
| `capacitor-charge-up` | 1.3 | Sci-fi |
| `radio-stack-power-down` | 0.256 | Tactile feedback · radio stack |
| `drive-fence-stake` | 0.67 | Farm · Tools |
| `energy-blade-ignite` | 0.86 | Sci-fi |
| `forklift-valve-spool-shuts-off` | 0.9 | Utility · Motorcycles and plant |
| `drone-docked-charge-contact` | 0.92 | Sci-fi · Systems and anomalies |
| `farm-fence-build-tap` | 1.01 | Farm · Tools |
| `single-casing-lands-on-power-floated-concrete` | 1.14 | Casing and surface foley |
| `hardware-mains-relay-power-off` | 1.18 | Tech · Devices and demos |

## 消除／碎裂／破壞

關鍵字：`shatter crack break smash crumble splinter cracked`｜符合 82 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `armor-break-dry-crack-and-scrape` | 0.341 | Feedback · Elimination and combat |
| `wooden-crate-smash` | 0.74 | World Foley · Materials & Contacts |
| `jar-shatter-on-tile` | 1.16 | World Foley · Materials & Contacts |
| `arcade-kill-confirm-tuned-air-break` | 0.269 | Feedback · Elimination and combat |
| `joint-crack-with-tendon-release` | 0.392 | Creature · Physical horror |
| `dry-branch-snap` | 0.47 | World Foley · Materials & Contacts |
| `harvest-egg-crack` | 0.5557 | Farm · Animal care |
| `bone-crunch` | 0.58 | Studio originals · Impacts |
| `icy-crust-footstep` | 0.581 | Movement · Surfaces |
| `ceramic-pot-cracked-under-pressure` | 0.76 | World Foley · Materials at work |
| `door-opened-just-a-crack` | 0.91 | Foley · Hands and equipment |
| `crevasse-ice-break` | 1.03 | Game Combat · Blasts & Debris |
| `bent-air-duct-first-piece-gives-way` | 1.04 | Destructible scenery |
| `car-side-window-first-piece-gives-way` | 1.04 | Destructible scenery |
| `ceramic-roof-tiles-first-piece-gives-way` | 1.04 | Destructible scenery |
| `charred-wood-trestle-first-piece-gives-way` | 1.04 | Destructible scenery |
| `concrete-parking-curb-first-piece-gives-way` | 1.04 | Destructible scenery |
| `frosted-pond-ice-first-piece-gives-way` | 1.04 | Destructible scenery |
| `old-brick-lintel-first-piece-gives-way` | 1.04 | Destructible scenery |
| `plaster-and-lath-partition-first-piece-gives-way` | 1.04 | Destructible scenery |

## 爆炸／大獎重擊

關鍵字：`explosion blast boom burst detonation pressure flare`｜符合 143 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `greenhouse-aisle-two-stage-pressure-burst` | 2.256 | Field explosions and breakage |
| `timber-footbridge-two-stage-pressure-burst` | 2.269 | Field explosions and breakage |
| `empty-market-arcade-two-stage-pressure-burst` | 2.288 | Field explosions and breakage |
| `timber-grain-loft-two-stage-pressure-burst` | 2.299 | Field explosions and breakage |
| `sandy-vehicle-bay-two-stage-pressure-burst` | 2.304 | Field explosions and breakage |
| `concrete-stair-tower-two-stage-pressure-burst` | 2.307 | Field explosions and breakage |
| `burned-out-car-hull-two-stage-pressure-burst` | 2.315 | Field explosions and breakage |
| `factory-loading-shutter-two-stage-pressure-burst` | 2.321 | Field explosions and breakage |
| `collapsed-ice-shelf-two-stage-pressure-burst` | 2.334 | Field explosions and breakage |
| `derelict-boxcar-two-stage-pressure-burst` | 2.334 | Field explosions and breakage |
| `harbor-retaining-wall-two-stage-pressure-burst` | 2.337 | Field explosions and breakage |
| `spaceport-cargo-cage-two-stage-pressure-burst` | 2.345 | Field explosions and breakage |
| `flooded-underpass-two-stage-pressure-burst` | 2.364 | Field explosions and breakage |
| `quarry-spoil-bank-two-stage-pressure-burst` | 2.366 | Field explosions and breakage |
| `flash-charge-explosion-empty-corridor` | 1.62 | Destruction · Pressure and explosions |
| `explosion-behind-a-shut-metal-door` | 2.12 | Destruction · Pressure and explosions |
| `explosion-through-plate-glass-shower` | 2.35 | Destruction · Pressure and explosions |
| `wooden-shed-explosion-splinter-fall` | 2.58 | Destruction · Pressure and explosions |
| `close-alley-explosion-concrete-debris` | 2.79 | Destruction · Pressure and explosions |
| `vehicle-hull-explosion-with-loose-panels` | 2.9 | Destruction · Pressure and explosions |

## 轉場 whoosh／揭幕

關鍵字：`whoosh swipe wipe swish transition cut reveal fold unfold flyby`｜符合 176 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `brushed-metal-page-wipe` | 0.42 | Launch video · Transitions |
| `celluloid-page-wipe` | 0.42 | Launch video · Transitions |
| `fine-grain-page-wipe` | 0.42 | Launch video · Transitions |
| `glass-edge-page-wipe` | 0.42 | Launch video · Transitions |
| `linen-page-wipe` | 0.42 | Launch video · Transitions |
| `low-pass-page-wipe` | 0.42 | Launch video · Transitions |
| `silk-page-wipe` | 0.42 | Launch video · Transitions |
| `soft-air-page-wipe` | 0.42 | Launch video · Transitions |
| `tracing-paper-page-wipe` | 0.42 | Launch video · Transitions |
| `velvet-page-wipe` | 0.42 | Launch video · Transitions |
| `brushed-metal-match-cut` | 0.095 | Launch video · Transitions |
| `celluloid-match-cut` | 0.095 | Launch video · Transitions |
| `fine-grain-match-cut` | 0.095 | Launch video · Transitions |
| `glass-edge-match-cut` | 0.095 | Launch video · Transitions |
| `linen-match-cut` | 0.095 | Launch video · Transitions |
| `low-pass-match-cut` | 0.095 | Launch video · Transitions |
| `silk-match-cut` | 0.095 | Launch video · Transitions |
| `soft-air-match-cut` | 0.095 | Launch video · Transitions |
| `tracing-paper-match-cut` | 0.095 | Launch video · Transitions |
| `velvet-match-cut` | 0.095 | Launch video · Transitions |

## 魔法／能量／電

關鍵字：`magic spell zap laser energy electric arc plasma crystal portal shield`｜符合 92 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `portal-snap-closed` | 0.76 | Fantasy · Spells & Pickups |
| `portal-unfold` | 1.76 | Fantasy · Spells & Pickups |
| `optical-pulse-snap` | 0.23 | Sci-Fi · Devices & Energy |
| `ion-blaster-shot` | 0.51 | Sci-fi |
| `energy-shield-block` | 0.54 | Sci-Fi · Devices & Energy |
| `energy-shield-light-grazing-contact` | 0.57 | Combat audio · Surfaces and energy |
| `shadow-spell-cast` | 0.69 | Fantasy · Spells & Pickups |
| `energy-shield-collapse` | 0.73 | Sci-Fi · Devices & Energy |
| `energy-shield-direct-body-impact` | 0.81 | Combat audio · Surfaces and energy |
| `healing-spell-bloom` | 0.83 | Fantasy · Spells & Pickups |
| `frost-spell-cast` | 1.1 | Fantasy · Spells & Pickups |
| `energy-shield-overload-collapse` | 1.67 | Combat audio · Surfaces and energy |
| `celluloid-whip-cut` | 0.29 | Launch video · Transitions |
| `energy-cell-seating` | 0.3 | Game Combat · Reports & Actions |
| `beam-cutter-strike` | 0.34 | Sci-Fi · Devices & Energy |
| `blink-teleport` | 0.34 | Fantasy · Spells & Pickups |
| `crystal-pickup-tick` | 0.34 | Fantasy · Spells & Pickups |
| `magnetic-rail-ping` | 0.4 | Sci-Fi · Devices & Energy |
| `prism-laser-triple` | 0.43 | Sci-Fi · Devices & Energy |
| `mana-depleted-note` | 0.51 | Fantasy · Spells & Pickups |

## 雷電

關鍵字：`thunder lightning thunderclap`｜符合 34 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `thunder-inside-a-parked-car-sharp-clap-and-return` | 3.81 | Stereo thunderstorms |
| `thunder-in-a-shuttered-loft-sharp-clap-and-return` | 3.91 | Stereo thunderstorms |
| `thunder-under-a-motorway-deck-sharp-clap-and-return` | 4.03 | Stereo thunderstorms |
| `thunder-inside-a-harbor-boathouse-sharp-clap-and-return` | 4.14 | Stereo thunderstorms |
| `thunder-between-tenement-blocks-sharp-clap-and-return` | 4.28 | Stereo thunderstorms |
| `thunder-over-a-flat-salt-pan-sharp-clap-and-return` | 4.42 | Stereo thunderstorms |
| `thunder-on-an-exposed-alpine-spur-sharp-clap-and-return` | 4.66 | Stereo thunderstorms |
| `thunder-at-a-quarry-floor-sharp-clap-and-return` | 4.71 | Stereo thunderstorms |
| `thunder-across-a-reed-lake-sharp-clap-and-return` | 4.87 | Stereo thunderstorms |
| `thunder-isolated-rolling-strike` | 5.7 |  |
| `thunder-inside-a-parked-car-split-peal-crossing-overhead` | 5.74 | Stereo thunderstorms |
| `thunder-in-a-shuttered-loft-split-peal-crossing-overhead` | 5.98 | Stereo thunderstorms |
| `thunder-under-a-motorway-deck-split-peal-crossing-overhead` | 6.29 | Stereo thunderstorms |
| `forked-lightning-with-a-late-hill-return` | 6.4 | Physics · Water, weather and impacts |
| `thunder-inside-a-harbor-boathouse-split-peal-crossing-overhead` | 6.59 | Stereo thunderstorms |
| `thunder-inside-a-parked-car-long-rolling-front` | 6.82 | Stereo thunderstorms |
| `thunder-between-tenement-blocks-split-peal-crossing-overhead` | 6.93 | Stereo thunderstorms |
| `thunder-in-a-shuttered-loft-long-rolling-front` | 7.12 | Stereo thunderstorms |
| `thunder-over-a-flat-salt-pan-split-peal-crossing-overhead` | 7.29 | Stereo thunderstorms |
| `thunder-under-a-motorway-deck-long-rolling-front` | 7.5 | Stereo thunderstorms |

## 背景環境 loop（雨火風水）

關鍵字：`rain fire wind water surf ocean storm crackle`｜符合 140 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `ocean-shore-break-loop` | 8.5 | Physics · Water, weather and impacts |
| `drips-over-an-apartment-fire-escape-individual-drops-loop` | 6.31 | Field ambiences — rain |
| `drips-over-an-apartment-fire-escape-continuous-patter-loop` | 6.43 | Field ambiences — rain |
| `rain-at-a-storm-drain-mouth-individual-drops-loop` | 6.56 | Field ambiences — rain |
| `rain-at-a-storm-drain-mouth-continuous-patter-loop` | 6.68 | Field ambiences — rain |
| `water-hissing-on-stove-coals-low-simmer-loop` | 6.68 | Field ambiences — fire |
| `water-hissing-on-stove-coals-sustained-burn-loop` | 6.8 | Field ambiences — fire |
| `campfire-crackle-loop` | 7 | Studio originals · Weather & Ambience |
| `heavy-storm-rain-loop` | 7 | Studio originals · Weather & Ambience |
| `rain-on-puddles-loop` | 7 | Weather |
| `surf-heard-below-a-reef-ledge-gentle-laps-loop` | 7 | Field ambiences — water |
| `surf-heard-below-a-reef-ledge-constant-movement-loop` | 7.12 | Field ambiences — water |
| `surf-around-a-tidal-cave-mouth-gentle-laps-loop` | 7.33 | Field ambiences — water |
| `surf-around-a-tidal-cave-mouth-constant-movement-loop` | 7.45 | Field ambiences — water |
| `rain-canopy-droplets-clean-loop` | 8.6 |  |
| `rainfall-open-air-clean-loop` | 8.6 |  |
| `roof-runoff-barrel-loop` | 11.8 | Farm · Habitat loops |
| `car-wiper-rain-loop` | 3.4601361 | Vehicles · Cabin |
| `ducks-shelter-in-a-reed-channel-loop` | 4.5 | Wildlife · Location beds |
| `lagoon-ripples-against-a-stone-step-loop` | 6 | Physics · Water, weather and impacts |

## 動物／生物

關鍵字：`animal creature growl bird cat dog cow horse wildlife`｜符合 60 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `house-sparrow-contact-call` | 0.34 | Animals |
| `goose-single-honk` | 0.4351 | Farm · Animal voices |
| `cat-hisses-and-springs-away` | 0.58 | Wildlife · Field performances |
| `hoof-shift-straw` | 0.6 | Farm · Animal care |
| `horse-hoof-on-rubber-stall-mat` | 0.6 | Farm · Stable and livestock |
| `race-gearbox-dog-ring-upshift` | 0.6 | Propulsion · Contacts and transitions |
| `scatter-feed-trough` | 0.69 | Farm · Animal care |
| `tether-unhooks-from-a-gate` | 0.77 | Foley · Hands and equipment |
| `turkey-gobble` | 0.7957 | Farm · Animal voices |
| `harness-strap-pulled-through-ring` | 0.81 | Foley · Hands and equipment |
| `saddle-leather-settles-under-weight` | 0.84 | Foley · Hands and equipment |
| `raven-caw` | 0.87 | Animals |
| `cow-snorting-at-the-feed-rail` | 0.92 | Farm · Stable and livestock |
| `sparrow-chirps` | 0.96 | Animals |
| `dog-double-bark` | 1 | Animals |
| `duck-quacks` | 1 | Animals |
| `horse-snorting-in-a-stall` | 1.02 | Farm · Stable and livestock |
| `chicken-clucks` | 1.04 | Animals |
| `horse-contact-nicker` | 1.125 | Farm · Animal voices |
| `dog-noses-a-pocket` | 1.15 | Wildlife · Field performances |

## 機械／裝置（科幻、工坊）

關鍵字：`machine motor servo hydraulic console hardware generator`｜符合 48 支，列前 20

| id | 秒 | 類別 |
|---|---|---|
| `stylus-tip-on-tablet-glass` | 0.054 | Launch video · Device clicks |
| `fingertip-on-display-glass` | 0.062 | Launch video · Device clicks |
| `radar-console-contact-focus` | 0.09 | Tactile feedback · radar console |
| `linear-mechanical-keyboard-return-down` | 0.1 | Launch video · Keyboards |
| `radar-console-return-lost` | 0.109 | Tactile feedback · radar console |
| `radar-console-range-detent` | 0.122 | Tactile feedback · radar console |
| `radar-console-track-release` | 0.156 | Tactile feedback · radar console |
| `radar-console-track-lock` | 0.179 | Tactile feedback · radar console |
| `radar-console-target-tagged` | 0.241 | Tactile feedback · radar console |
| `radar-console-scope-standby` | 0.242 | Tactile feedback · radar console |
| `harbor-helm-console-latch` | 0.255 | Tactile feedback · harbor helm |
| `radar-console-sweep-contacts` | 0.293 | Tactile feedback · radar console |
| `robot-motor-stall` | 0.52 | Sci-Fi · Devices & Energy |
| `console-error-buzz` | 0.65 | Alerts & phones |
| `panel-advisory-warning-two-hardware-beeps` | 0.68 | Alerts · Warnings from hardware |
| `drone-motor-arms-click` | 0.76 | Flight · Rotors and props |
| `power-core-spool-up` | 0.82 | Sci-Fi · Devices & Energy |
| `small-coffee-grinder-motor-starts-against-beans` | 0.82 | Props · Everyday equipment |
| `amber-guidance-console-connects` | 0.92 | Space · Fictional hardware |
| `soft-servo-work-arm-connects` | 0.92 | Space · Fictional hardware |

## 全部類別

| 大類 | 類別 | 數量 | 範例 id |
|---|---|---|---|
| Aircraft |  | 2 | `helicopter-rotor-steady-emitter`、`light-jet-taxi-thrust-loop` |
| Aircraft | Aviation · Airframes and airfields | 36 | `airport-service-tug-at-low-power-loop`、`airport-service-tug-coming-to-rest`、`airport-service-tug-heard-from-inside-a-shelter` |
| Aircraft | Aviation · Flight and ground detail | 15 | `airframe-compartment-lock-bar-seats`、`cessna-152-grass-taxi-inside-cabin-loop`、`cessna-cabin-intercom-switch-and-seat-shift` |
| Aircraft | Flight · Jet engines | 12 | `distant-runway-departure`、`fast-jet-climbout`、`jet-cabin-cruise-loop` |
| Aircraft | Flight · Rotors and props | 12 | `drone-crossing-behind-a-wall`、`drone-motor-arms-click`、`heavy-helicopter-approach` |
| Aircraft | Flight · Supersonic and airframe | 12 | `close-supersonic-twin-pressure-crack`、`distant-supersonic-boom-across-open-country`、`ground-crew-jet-ignition-interior-wash` |
| Aircraft | Physics · Water, weather and impacts | 2 | `low-jet-downwash-churns-the-inlet`、`sonic-boom-doublet-over-open-water` |
| Aircraft | Propulsion · Aircraft and airfields | 65 | `commuter-turboprop-approach-across-airfield`、`commuter-turboprop-apron-idle-loop`、`commuter-turboprop-cabin-bulkhead-drone-loop` |
| Animals | Animals | 15 | `cat-meow`、`chicken-clucks`、`cow-moo` |
| Animals | Farm · Animal care | 1 | `pig-feeding-at-trough` |
| Animals | Farm · Animal voices | 8 | `chicks-peeping`、`donkey-bray`、`geese-warning-flock` |
| Animals | Farm · Stable and livestock | 25 | `calf-calling-under-a-barn-roof`、`cow-chewing-silage`、`cow-drinking-from-a-trough` |
| Animals | Wildlife · Field performances | 79 | `bee-briefly-checks-a-flower`、`calf-waits-for-its-mother`、`cat-calls-at-a-kitchen-door` |
| Animals | Wildlife · Location beds | 21 | `barn-cat-at-a-warm-windowsill-loop`、`bees-moving-around-hanging-frames-loop`、`busy-hen-house-with-feeding-chicks-loop` |
| Combat Foley | Creature · Physical horror | 14 | `body-dragged-one-length`、`brittle-double-bone-snap`、`close-palm-slap-with-wet-tail` |
| Combat Foley | Scene performances | 3 | `duel-air-whistle`、`gravel-check-step-and-turn`、`knife-pass-by-the-sleeve` |
| Farming | Farm · Animal care | 9 | `barn-timber-creak`、`eggshell-pinch`、`harvest-egg-crack` |
| Farming | Farm · Fieldwork | 25 | `clipping-a-drip-line-connector`、`clipping-a-grapevine-to-a-trellis`、`clipping-a-ripe-tomato-truss` |
| Farming | Farm · Harvest | 17 | `apple-falls-in-orchard`、`berries-into-basket`、`bundle-dry-stalks` |
| Farming | Farm · Sowing & soil | 14 | `backfill-furrow`、`hand-pat-soil`、`plant-large-seeds` |
| Farming | Farm · Tools | 8 | `dibber-hole`、`drive-fence-stake`、`farm-fence-build-tap` |
| Farming | Farm · Watering | 11 | `garden-mist-trigger`、`hand-pump-strokes`、`hose-nozzle-short-spray` |
| Footsteps & UI | Alerts & phones | 5 | `low-battery-double-beep`、`phone-notification-pop`、`phone-ring-bell` |
| Footsteps & UI | Feedback · Elimination and combat | 12 | `arcade-elimination-glass-grit-seal`、`arcade-kill-confirm-dry-ceramic-stamp`、`arcade-kill-confirm-padded-bass-punch` |
| Footsteps & UI | Feedback · Menu and interaction | 12 | `inventory-slot-soft-snap`、`menu-cancel-felt-stop`、`menu-confirm-spring-detent` |
| Footsteps & UI | Household · Floors | 1 | `indoor-hardwood-shoe-step` |
| Footsteps & UI | Interface · Inventory & Rewards | 8 | `checkpoint-save-cue`、`coin-pickup-chime`、`craft-item-complete` |
| Footsteps & UI | Interface · Navigation | 8 | `menu-blocked-double-tap`、`menu-cancel-release`、`menu-confirm-pluck` |
| Footsteps & UI | Launch video · Device clicks | 43 | `camera-shutter-button-double-click`、`camera-shutter-button-press-and-hold`、`camera-shutter-button-press` |
| Footsteps & UI | Launch video · Keyboards | 83 | `aluminum-plate-keyboard-backspace-pair`、`aluminum-plate-keyboard-command-line`、`aluminum-plate-keyboard-key-down` |
| Footsteps & UI | Launch video · Titles | 2 | `logo-felt-signature`、`paper-title-card-seat` |
| Footsteps & UI | Movement · Actions | 7 | `heavy-puddle-stomp`、`jacket-movement-rustle`、`loose-gravel-landing` |
| Footsteps & UI | Movement · Everyday actions | 25 | `bare-foot-on-dry-farm-boards`、`bare-foot-over-wet-clay-tile`、`body-weight-set-on-a-wooden-bench` |
| Footsteps & UI | Movement · Foot contacts | 9 | `stride-concrete`、`stride-grass`、`stride-gravel` |
| Footsteps & UI | Movement · Gear and unusual surfaces | 24 | `powder-snow-careful-edge-step`、`powder-snow-foot-lifts-free`、`powder-snow-quick-landing-brace` |
| Footsteps & UI | Movement · Surface crossings | 36 | `brick-rubble-to-concrete-walking-transition`、`concrete-to-brick-rubble-walking-transition`、`concrete-to-hollow-metal-walking-transition` |
| Footsteps & UI | Movement · Surface performances | 180 | `brick-rubble-braking-skid-to-a-stop`、`brick-rubble-careful-toe-placement`、`brick-rubble-drop-landing-and-recovery` |
| Footsteps & UI | Movement · Surfaces | 10 | `ceramic-tile-footstep`、`dry-leaves-footstep`、`dry-sand-footstep` |
| Footsteps & UI | Studio originals · Footsteps & UI | 6 | `concrete-footstep`、`grass-footstep`、`gravel-footstep` |
| Footsteps & UI | Tactile menus | 10 | `inventory-magnet-seat`、`settings-apply-overcentre-latch`、`settings-back-suede-release` |
| Footsteps & UI | Tactile menus · Editing | 2 | `edit-redo-seat`、`edit-undo-return` |
| Impacts | Blasts & crashes | 4 | `compact-blast`、`deep-industrial-blast`、`distant-blast-roll` |
| Impacts | Destructible scenery | 64 | `bent-air-duct-debris-shifted-under-load`、`bent-air-duct-first-piece-gives-way`、`bent-air-duct-fragments-land-below` |
| Impacts | Destruction · Pressure and explosions | 12 | `close-alley-explosion-concrete-debris`、`deep-quarry-explosion-rock-slap`、`explosion-behind-a-shut-metal-door` |
| Impacts | Field explosions and breakage | 56 | `burned-out-car-hull-blast-followed-by-falling-debris`、`burned-out-car-hull-muffled-blast-through-cover`、`burned-out-car-hull-single-concussive-blast` |
| Impacts | Flight · Isolated cockpit and exterior | 1 | `flight-airburst-open-sky` |
| Impacts | Game Combat · Arcade scenes | 25 | `arcade-cannon-reservoir-discharge`、`arcade-glass-cluster-scattering`、`armor-plate-dropped-on-a-padded-mat` |
| Impacts | Game Combat · Blasts & Debris | 14 | `arcade-cracker-pop`、`close-concussion-wave`、`crevasse-ice-break` |
| Impacts | Physics · Water, weather and impacts | 2 | `blast-through-a-timber-partition`、`cinematic-c4-pressure-front` |
| Impacts | Scene performances | 2 | `blade-checks-on-timber`、`steel-parry-and-release` |
| Impacts | Sport · Contacts and feedback | 26 | `basketball-hardwood-single-dribble`、`basketball-hoop-clean-net-swish`、`basketball-hoop-rim-and-net-settle` |
| Impacts | Studio originals · Impacts | 2 | `bone-crunch`、`flesh-impact` |
| Impacts | World Foley · Materials & Contacts | 7 | `blacksmith-anvil-strike`、`cardboard-box-crush`、`dry-branch-snap` |
| Impacts | World Foley · Materials at work | 25 | `birch-kindling-splitting`、`brick-stacked-into-a-wall`、`ceramic-pot-cracked-under-pressure` |
| Impacts | World Foley · Motion & Actions | 6 | `chain-rattle-short`、`heavy-metal-door-slam`、`light-blade-swish` |
| Missiles | Cinematic flight cues | 21 | `arcade-rocket-camera-pass-and-tail`、`arcade-rocket-flypast-beyond-a-concrete-wall`、`arcade-rocket-open-air-departure` |
| Missiles | Flight · Isolated cockpit and exterior | 1 | `flight-missile-away-from-canopy` |
| Missiles | Flight · Launch and flyby | 12 | `arcade-missile-compact-ignition-snap`、`arcade-missile-long-bright-thrust-departure`、`fast-interceptor-broad-air-pass` |
| Props & Interactions | Alerts & phones | 1 | `desk-telephone-bell-ring` |
| Props & Interactions | Creator · Camera and practicals | 12 | `camera-grip-reposition`、`camera-two-frame-burst`、`film-camera-advance-lever` |
| Props & Interactions | Farm · Homestead production | 25 | `closing-an-iron-stove-damper`、`cracking-dry-bread-crust`、`jar-cooling-seal-pop` |
| Props & Interactions | Foley · Hands and equipment | 58 | `a-page-corner-unfolded`、`basket-loaded-with-root-vegetables`、`belt-buckle-under-tension` |
| Props & Interactions | Household · Floors | 1 | `indoor-floorboard-brief-flex` |
| Props & Interactions | Props · Doors & Storage | 13 | `apartment-door-close`、`cupboard-door-creak`、`door-chain-latch-slide` |
| Props & Interactions | Props · Everyday equipment | 26 | `apartment-recycling-lid-loose-lid-closes`、`apartment-recycling-lid-open-and-hold`、`binder-ring-mechanism-spring-opens` |
| Props & Interactions | Props · Handheld | 10 | `backpack-zip-close`、`book-cover-shut`、`book-page-turn` |
| Props & Interactions | Scene performances | 1 | `hand-steadies-loose-latch` |
| Sci-Fi & UI | Alerts & phones | 7 | `console-error-buzz`、`countdown-beeps`、`device-connect-beep` |
| Sci-Fi & UI | Alerts · Warnings from hardware | 12 | `appliance-timer-warning-single-beep`、`ceiling-detector-alert-isolated-pulse`、`ceiling-detector-warning-three-pulses` |
| Sci-Fi & UI | Creator · Edit punctuation | 28 | `bold-product-card-before-and-after-swap`、`bold-product-card-last-frame-tail`、`bold-product-card-short-entry` |
| Sci-Fi & UI | Creator · Reveals and transitions | 12 | `bright-feature-highlight`、`cinematic-chapter-card-thump`、`clean-title-reveal-with-soft-hit` |
| Sci-Fi & UI | Fantasy · Spells & Pickups | 11 | `blink-teleport`、`crystal-pickup-tick`、`frost-spell-cast` |
| Sci-Fi & UI | Flight · Isolated cockpit and exterior | 2 | `flight-radar-acquiring`、`flight-radar-contact-lost` |
| Sci-Fi & UI | Interface · Tactile decisions | 50 | `accordion-panel-folds-away`、`accordion-panel-unfolds`、`armor-chip-confirms-contact` |
| Sci-Fi & UI | Launch video · Transitions | 80 | `brushed-metal-match-cut`、`brushed-metal-page-wipe`、`brushed-metal-panel-reveal` |
| Sci-Fi & UI | Sci-Fi · Devices & Energy | 15 | `beam-cutter-strike`、`electrical-arc-loop`、`electrical-arc-snap` |
| Sci-Fi & UI | Sci-fi | 7 | `capacitor-charge-up`、`energy-blade-hum-loop`、`energy-blade-ignite` |
| Sci-Fi & UI | Sci-fi · Systems and anomalies | 25 | `airlock-cycle-interrupted`、`atmosphere-status-ready`、`broken-proximity-reader` |
| Sci-Fi & UI | Space · Fictional hardware | 26 | `amber-guidance-console-connects`、`amber-guidance-console-loses-power`、`cabin-docking-magnet-connects` |
| Sci-Fi & UI | Tactile feedback · coin counter | 8 | `coin-counter-change-release`、`coin-counter-coin-index`、`coin-counter-coin-reject` |
| Sci-Fi & UI | Tactile feedback · crafting bench | 8 | `crafting-bench-assembly-done`、`crafting-bench-jig-step`、`crafting-bench-part-seat` |
| Sci-Fi & UI | Tactile feedback · dispatch terminal | 8 | `dispatch-terminal-capacity-full`、`dispatch-terminal-cursor-step`、`dispatch-terminal-delivery-confirm` |
| Sci-Fi & UI | Tactile feedback · equipment wheel | 8 | `equipment-wheel-empty-slot`、`equipment-wheel-holster`、`equipment-wheel-loadout-confirm` |
| Sci-Fi & UI | Tactile feedback · field journal | 8 | `field-journal-binding-snag`、`field-journal-bookmark-seat`、`field-journal-covers-close` |
| Sci-Fi & UI | Tactile feedback · field satchel | 8 | `field-satchel-buckle-release`、`field-satchel-buckle-seat`、`field-satchel-caught-lining` |
| Sci-Fi & UI | Tactile feedback · greenhouse timer | 8 | `greenhouse-timer-bypass-release`、`greenhouse-timer-cover-close`、`greenhouse-timer-cycle-start` |
| Sci-Fi & UI | Tactile feedback · harbor helm | 8 | `harbor-helm-autopilot-release`、`harbor-helm-console-latch`、`harbor-helm-course-set` |
| Sci-Fi & UI | Tactile feedback · loadout card | 8 | `loadout-card-card-index`、`loadout-card-card-lift`、`loadout-card-corner-focus` |
| Sci-Fi & UI | Tactile feedback · map table | 8 | `map-table-board-fold`、`map-table-boundary-bump`、`map-table-grid-snap` |
| Sci-Fi & UI | Tactile feedback · mix desk | 8 | `mix-desk-bank-close`、`mix-desk-bus-assigned`、`mix-desk-channel-focus` |
| Sci-Fi & UI | Tactile feedback · photo viewfinder | 8 | `photo-viewfinder-aperture-step`、`photo-viewfinder-bracket-burst`、`photo-viewfinder-buffer-full` |
| Sci-Fi & UI | Tactile feedback · radar console | 8 | `radar-console-contact-focus`、`radar-console-range-detent`、`radar-console-return-lost` |
| Sci-Fi & UI | Tactile feedback · radio stack | 8 | `radio-stack-band-scan`、`radio-stack-carrier-release`、`radio-stack-channel-busy` |
| Sci-Fi & UI | Tactile feedback · reel deck | 8 | `reel-deck-cue-marked`、`reel-deck-eject-release`、`reel-deck-head-touch` |
| Sci-Fi & UI | Tactile feedback · score relay | 8 | `score-relay-assist-tap`、`score-relay-chain-count`、`score-relay-denied-hit` |
| Sci-Fi & UI | Tactile feedback · scoreboard board | 1 | `scoreboard-board-reset` |
| Sci-Fi & UI | Tactile feedback · scoreboard flag | 1 | `scoreboard-flag-lift` |
| Sci-Fi & UI | Tactile feedback · scoreboard invalid | 1 | `scoreboard-invalid-point` |
| Sci-Fi & UI | Tactile feedback · scoreboard round | 1 | `scoreboard-round-confirm` |
| Sci-Fi & UI | Tactile feedback · scoreboard row | 1 | `scoreboard-row-focus` |
| Sci-Fi & UI | Tactile feedback · scoreboard score | 1 | `scoreboard-score-post` |
| Sci-Fi & UI | Tactile feedback · scoreboard tally | 2 | `scoreboard-tally-run`、`scoreboard-tally-step` |
| Sci-Fi & UI | Tactile feedback · workshop panel | 8 | `workshop-panel-clamp-index`、`workshop-panel-feeder-cycle`、`workshop-panel-fixture-focus` |
| Sci-Fi & UI | Tech · Devices and demos | 12 | `biometric-access-transient`、`camera-face-focus-confirm`、`controller-haptic-tap-pair` |
| Vehicles & Engines |  | 2 | `tractor-diesel-steady-emitter`、`transit-bus-steady-cruise-loop` |
| Vehicles & Engines | Auto · Cabin controls | 12 | `car-cabin-seat-adjustment-switch`、`closing-the-glove-compartment`、`dashboard-ignition-accessory-click` |
| Vehicles & Engines | Auto · Engines and passes | 12 | `car-engine-cold-crank`、`car-exhaust-under-an-overpass`、`damped-muscle-car-cruise-loop` |
| Vehicles & Engines | Blasts & crashes | 3 | `car-bumper-bump`、`car-crash-metal-glass`、`car-sideswipe-scrape` |
| Vehicles & Engines | Motion · Road and workshop | 34 | `bicycle-coasting-freewheel`、`diesel-van-road-loop`、`open-road-motorcycle-approaching-slowly-loop` |
| Vehicles & Engines | Physics · Water, weather and impacts | 2 | `tire-floats-then-finds-wet-asphalt`、`wheel-arch-throws-a-sheet-of-spray` |
| Vehicles & Engines | Powertrain · Road engines | 14 | `compact-petrol-crossover-key-start`、`compact-petrol-crossover-steady-idle-loop`、`delivery-ev-inverter-pullaway` |
| Vehicles & Engines | Propulsion · Contacts and transitions | 28 | `bow-spray-crosses-cabin-windscreen`、`car-door-latch-half-catches-and-releases`、`diesel-truck-shift-and-air-release` |
| Vehicles & Engines | Propulsion · Road and machinery | 190 | `cabover-delivery-diesel-arterial-road-cruise-loop`、`cabover-delivery-diesel-closed-cab-highway-loop`、`cabover-delivery-diesel-departure-past-weigh-station` |
| Vehicles & Engines | Propulsion · Watercraft | 62 | `boat-rub-rail-bumps-dock-then-recoils`、`displacement-cargo-vessel-approach-to-breakwater`、`displacement-cargo-vessel-departure-beyond-harbor-mouth` |
| Vehicles & Engines | Road engines | 1 | `motorcycle-steady-engine-loop` |
| Vehicles & Engines | Scene performances | 1 | `wet-tire-contact-patch-loop` |
| Vehicles & Engines | Tracked · Movement and hull | 12 | `armored-crawler-brakes-and-hull-settles`、`armored-crawler-gravel-creep-loop`、`armored-crawler-metal-deck-loop` |
| Vehicles & Engines | Transit · Rail and platforms | 12 | `commuter-train-passing-at-platform`、`empty-platform-between-services-loop`、`rail-cabin-rolling-loop` |
| Vehicles & Engines | Transit · Stations and rail motion | 34 | `electric-metro-arriving-under-a-roof`、`electric-metro-door-shuts-into-seal`、`electric-metro-door-slides-open` |
| Vehicles & Engines | Utility · Motorcycles and plant | 14 | `dirt-bike-chain-guide-chatter-loop`、`ducati-twin-cold-starter-catch`、`forklift-lift-under-a-pallet` |
| Vehicles & Engines | Vehicles · Cabin | 15 | `car-cabin-fan-loop`、`car-central-lock`、`car-door-handle-pull` |
| Vehicles & Engines | Vehicles · Driving | 19 | `car-bridge-expansion-joint`、`car-dirt-road-pass`、`car-highway-pass` |
| Vehicles & Engines | Vehicles · Engines | 16 | `car-cabin-idle-loop`、`car-engine-cooling-ticks`、`car-engine-idle-loop` |
| Vehicles & Engines | Vehicles · Load and close mechanisms | 12 | `compact-crossover-seat-vibration-under-load-loop`、`heavy-diesel-work-truck-outside-power-hold-loop`、`heavy-truck-pneumatic-brake-seat` |
| Vehicles & Engines | Vehicles · Traction and work | 25 | `car-creeping-through-a-deep-puddle`、`farm-trailer-coupling`、`farm-trailer-on-dirt-loop` |
| Water & Fire | Farm · Habitat loops | 3 | `irrigation-mister-loop`、`roof-runoff-barrel-loop`、`trickle-into-irrigation-loop` |
| Water & Fire | Field ambiences — fire | 36 | `burning-pallet-stack-in-a-loading-yard-fire-settling`、`burning-pallet-stack-in-a-loading-yard-flames-catching`、`burning-pallet-stack-in-a-loading-yard-low-simmer-loop` |
| Water & Fire | Field ambiences — water | 48 | `bilge-water-sloshing-beneath-floorboards-constant-movement-loop`、`bilge-water-sloshing-beneath-floorboards-gentle-laps-loop`、`bilge-water-sloshing-beneath-floorboards-water-receding` |
| Water & Fire | Maritime · Motors and deck | 17 | `anchor-links-jump-over-bow-roller`、`anchored-sailboat-stern-cabin-swell-loop`、`boat-deck-locker-latch-drops` |
| Water & Fire | Physics · Water, weather and impacts | 6 | `cinematic-petrol-flare-and-falling-cinders`、`geyser-lifts-then-rains-back`、`lagoon-ripples-against-a-stone-step-loop` |
| Water & Fire | Scene performances | 2 | `dive-breaks-the-surface`、`swimmer-breaks-into-air` |
| Water & Fire | Water · Boats and shore | 36 | `canvas-kayak-in-a-cove-arrival-splash`、`canvas-kayak-in-a-cove-moving-away`、`canvas-kayak-in-a-cove-paddle-stroke` |
| Weapons | Casing and surface foley | 24 | `single-casing-lands-on-cabin-rubber-mat`、`single-casing-lands-on-ceramic-subway-tile`、`single-casing-lands-on-checker-plate-landing` |
| Weapons | Combat audio · Action and reloads | 12 | `arcade-revolver-prop-cylinder-latches-shut`、`arcade-revolver-prop-cylinder-swings-open`、`carbine-prop-reload-heavy-alloy-slot` |
| Weapons | Combat audio · Arcade reports | 12 | `arcade-carbine-dry-courtyard-trio`、`arcade-carbine-two-shot-corridor-cue`、`arcade-hand-cannon-street-corner-reflection` |
| Weapons | Combat audio · Mechanisms and gear | 12 | `air-pulse-prop-seal-vents-and-cools`、`clockwork-prop-wind-and-unlatch`、`hard-shell-energy-cell-cracks-loose` |
| Weapons | Combat audio · Reports by perspective | 12 | `antique-powder-report`、`arcade-heavy-revolver-close-steel-report`、`arcade-mounted-report-through-a-stairwell` |
| Weapons | Combat audio · Surfaces and energy | 12 | `arcade-ricochet-on-hanging-steel-panel`、`arcade-round-snaps-through-old-plywood`、`arcade-round-zip-into-soft-riverbank` |
| Weapons | Field reports and reflections | 64 | `antique-long-rifle-close-dry-report`、`antique-long-rifle-heard-through-a-booth-window`、`antique-long-rifle-pair-across-a-loading-court` |
| Weapons | Flight · Isolated cockpit and exterior | 2 | `flight-cannon-burst-canopy`、`flight-cannon-burst-exterior` |
| Weapons | Game Combat · Reports & Actions | 14 | `action-lever-cycle`、`alley-double-report`、`arcade-scatter-blast` |
| Weapons | Projectile surface responses | 27 | `clay-brick-corner-fragments-skipping-across`、`clay-brick-corner-glancing-projectile-hit`、`clay-brick-corner-hard-impact-and-scatter` |
| Weapons | Studio originals · Weapons | 9 | `assault-rifle`、`bullet-whiz`、`grenade-explosion` |
| Weapons | Weapon variants | 6 | `compact-carbine-shot`、`double-barrel-shot`、`heavy-revolver-shot` |
| Weather & Ambience |  | 3 | `rain-canopy-droplets-clean-loop`、`rainfall-open-air-clean-loop`、`thunder-isolated-rolling-strike` |
| Weather & Ambience | Atmosphere · Heights and places | 12 | `coastal-walkway-breeze-loop`、`glass-elevator-interior-air-loop`、`gust-under-a-balcony` |
| Weather & Ambience | Environment · Biome perspectives | 30 | `alpine-treeline-after-dusk-loop`、`alpine-treeline-by-day-loop`、`alpine-treeline-gust-peaks-over-camera` |
| Weather & Ambience | Farm · Habitat loops | 6 | `chicken-coop-morning-loop`、`greenhouse-drips-loop`、`inside-beehive-loop` |
| Weather & Ambience | Farm · Rural places | 25 | `airing-a-grain-shed-loop`、`autumn-berry-hedge-loop`、`dawn-at-a-cow-pasture-loop` |
| Weather & Ambience | Field ambiences — hail | 16 | `hail-on-a-plastic-skylight-first-scattered-strikes-loop`、`hail-on-a-plastic-skylight-last-stones-falling`、`hail-on-a-plastic-skylight-squall-arriving` |
| Weather & Ambience | Field ambiences — rain | 48 | `canopy-rain-on-broad-banana-leaves-continuous-patter-loop`、`canopy-rain-on-broad-banana-leaves-downpour-recedes`、`canopy-rain-on-broad-banana-leaves-individual-drops-loop` |
| Weather & Ambience | Field ambiences — wind | 36 | `crosswind-at-a-bridge-flagstaff-gust-front-arriving`、`crosswind-at-a-bridge-flagstaff-intermittent-lulls-loop`、`crosswind-at-a-bridge-flagstaff-sustained-current-loop` |
| Weather & Ambience | Motion · Freefall and canopy | 12 | `canopy-cloth-gathered-on-ground`、`freefall-through-a-crosswind-loop`、`freefall-wind-burst-past-camera` |
| Weather & Ambience | Physics · Water, weather and impacts | 2 | `forked-lightning-with-a-late-hill-return`、`poplar-canopy-rustle-loop` |
| Weather & Ambience | Stereo thunderstorms | 27 | `thunder-across-a-reed-lake-long-rolling-front`、`thunder-across-a-reed-lake-sharp-clap-and-return`、`thunder-across-a-reed-lake-split-peal-crossing-overhead` |
| Weather & Ambience | Studio originals · Weather & Ambience | 5 | `campfire-crackle-loop`、`close-lightning-thunder`、`heavy-storm-rain-loop` |
| Weather & Ambience | Weather | 14 | `coastal-gale-loop`、`corrugated-metal-roof-rain-loop`、`distant-rolling-thunder` |
| Weather & Ambience | Weather · Surfaces and events | 25 | `a-sudden-burst-of-rain`、`distant-thunder-across-a-lake`、`drizzle-through-orchard-canopy-loop` |
