# Loot Knight 語音錄製單

> 這份由 `design/build_voice_sheet.py` 從 `design/voice_lines.json` 產生。要改台詞請改 JSON 再重跑，不要直接改這裡。

給 Codex：用 Sound 外掛（VoiceCaster 語音庫）錄兩個角色，共 81 句英文。遊戲端已經接好，檔案放對位置就能安裝。

## 交件

- 每句一個檔：`design/source/loot_knight_audio/voice/out/<編號>.wav`（48 kHz 或 44.1 kHz、單聲道、乾聲）。編號照下表，一個字都不要改。
- 原始整段錄音和同名 `.dat` 放 `design/source/loot_knight_audio/voice/masters/`。
- `design/source/loot_knight_audio/voice/voice_manifest.json` 記每句的來源：`source`、聲音編號、第幾段、起訖秒數。
- 前後留 50 毫秒以上的空白就好。修邊、音量、EQ、轉檔、嘴型由遊戲端的 `install_cast_voices.py` 處理，不要先壓縮或加殘響。

## 怎麼錄

- 一個角色全程用**同一個聲音**。先從 VoiceCaster 各試聽兩個候選，挑一個。不要用名人或現成角色的聲音。
- 同一段裡的句子情緒相近，所以照下面的分段錄。大喊的段落要真的喊，不是大聲念。
- 括號外的字要一字不差，不要加字、不要加背景聲、音樂或笑聲（台詞本身是笑聲的除外）。
- 每句不超過 2.8 秒；揮劍短喊 0.3～0.8 秒。

## 騎士（The Knight，47 句）

聲音：Male, 45 to 55, warm baritone, light British accent. A cheerful, slightly pompous old knight with a big moustache who loves his job. Brave, never cruel; the joke is usually on him.

### K1　大喊、情緒高（13.7 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.3 | `k_cut_1` | Hyah! | short sword shout | 小連線，揮劍／敲杖那一下 |
| 2.0 | 2.9 | `k_cut_2` | Hah! | short sword shout, higher | 小連線，揮劍／敲杖那一下 |
| 3.6 | 4.5 | `k_cut_3` | Take that! | quick, on a swing | 小連線，揮劍／敲杖那一下 |
| 5.2 | 6.1 | `k_cut_4` | And hup! | effort, playful | 小連線，揮劍／敲杖那一下 |
| 6.8 | 8.4 | `k_leap_1` | Ha ha! Treasure! | delighted | 3～10 倍 |
| 9.1 | 10.4 | `k_leap_2` | Ooh, shiny! | like a child | 3～10 倍 |
| 11.1 | 13.3 | `k_leap_3` | That is going in the sack! | greedy, cheerful | 3～10 倍 |

### K2　大喊、情緒高（14.9 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.6 | `k_leap_4` | Splendid! | proud, rolling the word | 3～10 倍 |
| 2.3 | 4.6 | `k_haul_1` | Now that is a proper chest! | impressed | 10～25 倍 |
| 5.3 | 7.4 | `k_haul_2` | Heavy! Very, very heavy! | straining, laughing | 10～25 倍 |
| 8.1 | 10.4 | `k_haul_3` | I shall need a bigger sack! | astonished | 10～25 倍 |
| 11.1 | 12.3 | `k_dash_1` | Charge! | full war cry, long vowel | DASH STRIKE 起跑 |
| 13.0 | 14.5 | `k_dash_2` | Coming through! | running, shouted | DASH STRIKE 起跑 |

### K3　大喊、情緒高（14.7 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.9 | `k_dash_3` | Clear the way! | commanding | DASH STRIKE 起跑 |
| 2.6 | 4.2 | `k_duel_1` | En garde, horns! | challenge, smiling | BOSS BATTLE 開打 |
| 4.9 | 6.8 | `k_duel_2` | You again? Shield up! | surprise, then ready | BOSS BATTLE 開打 |
| 7.5 | 9.6 | `k_duel_3` | Come on then, big fellow! | taunting, friendly | BOSS BATTLE 開打 |
| 10.3 | 11.8 | `k_won_1` | And stay down! | triumphant | 騎士打贏 |
| 12.5 | 14.3 | `k_won_2` | Too slow, old goat! | laughing | 騎士打贏 |

### K4　大喊、情緒高（14.1 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.6 | `k_won_3` | Victory! | big, arms up | 騎士打贏 |
| 2.3 | 4.6 | `k_gate_1` | The gate is open! Follow me! | thrilled | 進 DEEP DUNGEON |
| 5.3 | 6.6 | `k_gate_2` | Down we go! | jumping in | 進 DEEP DUNGEON |
| 7.3 | 8.9 | `k_big_1` | By my moustache! | amazed | BIG WIN |
| 9.6 | 11.2 | `k_super_1` | It keeps coming! | laughing out loud | SUPER WIN |
| 11.9 | 13.7 | `k_mega_1` | A mountain of gold! | roaring with joy | MEGA WIN |

### K5　大喊、情緒高（3.5 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 3.1 | `k_max_1` | We have emptied the whole dungeon! | overwhelmed, shouting | MAX WIN |

### K6　說話、自言自語（14.4 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.8 | `k_enter_1` | Right then. Into the dungeon! | bright, rubbing his hands | 進遊戲 |
| 3.5 | 5.6 | `k_enter_2` | Torches lit, sword sharp. | ticking off a list, pleased | 進遊戲 |
| 6.3 | 8.6 | `k_enter_3` | Mind the stairs. They bite. | aside, dry | 進遊戲 |
| 9.3 | 11.0 | `k_back_1` | Phew! Made it out. | out of breath, laughing | 免費遊戲結束，回到主遊戲 |
| 11.7 | 14.0 | `k_back_2` | Fresh air! Well... fresher. | deep breath, then doubt | 免費遊戲結束，回到主遊戲 |

### K7　說話、自言自語（12.8 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.7 | `k_tease_1` | Shh... something is moving. | whispered, tense | 兩個 Scatter 後等第三個 |
| 3.4 | 5.4 | `k_tease_2` | Hold the torch still... | low, nervous | 兩個 Scatter 後等第三個 |
| 6.1 | 7.8 | `k_tease_3` | Do you hear that? | low, curious | 兩個 Scatter 後等第三個 |
| 8.5 | 10.0 | `k_tlost_1` | Ah. Only a rat. | relief, a little embarrassed | 沒等到 |
| 10.7 | 12.4 | `k_tlost_2` | Hm. Just the wind. | clearing his throat | 沒等到 |

### K8　說話、自言自語（13.5 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.0 | `k_dust_1` | Cobwebs. Lovely. | flat, dry | 連續三把沒中 |
| 2.7 | 3.9 | `k_dust_2` | Hm. Dusty. | muttered | 連續三把沒中 |
| 4.6 | 6.7 | `k_dust_3` | Who left that bone there? | puzzled mutter | 連續三把沒中 |
| 7.4 | 10.2 | `k_lair_1` | The boss's own lair... deep breath. | awe, then steadying himself | 進 BOSS LAIR |
| 10.9 | 13.1 | `k_lair_2` | He left the door open. Ha! | can not believe it | 進 BOSS LAIR |

### K9　說話、自言自語（13.4 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.2 | `k_door_1` | Ah. The secret door. | conspiratorial | 按下購買 |
| 2.9 | 4.6 | `k_door_2` | I know a shortcut. | smug | 按下購買 |
| 5.3 | 7.6 | `k_idle_1` | Did that skeleton just wink? | suspicious | 玩家 24 秒沒動作 |
| 8.3 | 10.4 | `k_idle_2` | Polish, polish... there. | to himself, content | 玩家 24 秒沒動作 |
| 11.1 | 13.0 | `k_idle_3` | Bit drafty down here. | mild complaint | 玩家 24 秒沒動作 |

### K10　說話、自言自語（2.8 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.4 | `k_idle_4` | I do like a good torch. | sincere, daft | 玩家 24 秒沒動作 |

## 魔王（The Dungeon Boss，34 句）

聲音：Male, 50 to 60, deep gravelly bass, rolling and theatrical. A horned warlock who guards a hoard and is offended that anyone walks in. Pantomime villain: big, funny, never truly frightening.

### B1　大喊、情緒高（13.7 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.3 | `b_cut_1` | Bah! | short, disgusted | 小連線，揮劍／敲杖那一下 |
| 2.0 | 2.9 | `b_cut_2` | Hmph! | short, through the nose | 小連線，揮劍／敲杖那一下 |
| 3.6 | 4.5 | `b_cut_3` | Hey! | short, caught off guard | 小連線，揮劍／敲杖那一下 |
| 5.2 | 6.7 | `b_leap_1` | Put that back! | outraged | 3～10 倍 |
| 7.4 | 8.7 | `b_leap_2` | My treasure! | wounded howl | 3～10 倍 |
| 9.4 | 10.8 | `b_leap_3` | Thief! Thief! | shrill for a big man | 3～10 倍 |
| 11.5 | 13.3 | `b_haul_1` | Not the good chest! | pleading | 10～25 倍 |

### B2　大喊、情緒高（14.0 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 3.0 | `b_haul_2` | That took me three hundred years! | near tears | 10～25 倍 |
| 3.7 | 5.4 | `b_dash_1` | Stop that knight! | ordering guards | DASH STRIKE 起跑 |
| 6.1 | 8.3 | `b_dash_2` | Guards! Guards? ...Anyone? | fading out, alone | DASH STRIKE 起跑 |
| 9.0 | 10.7 | `b_duel_1` | Face me, tin man! | roared | BOSS BATTLE 開打 |
| 11.4 | 13.6 | `b_duel_2` | I will handle this myself. | weary, cracking knuckles | BOSS BATTLE 開打 |

### B3　大喊、情緒高（15.0 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 1.6 | `b_lost_1` | Kneel! | huge, final | 魔王打贏 |
| 2.3 | 4.1 | `b_lost_2` | Ha ha ha! Too easy! | belly laugh | 魔王打贏 |
| 4.8 | 6.7 | `b_lost_3` | My dungeon. My rules. | calm, smug | 魔王打贏 |
| 7.4 | 9.7 | `b_angry_1` | Now you have made me angry! | rising to a roar | CHEST SPIN 解鎖 |
| 10.4 | 12.2 | `b_angry_2` | No! Not the blades! | panic | CHEST SPIN 解鎖 |
| 12.9 | 14.6 | `b_big_1` | My beautiful gold! | heartbroken | BIG WIN |

### B4　大喊、情緒高（12.1 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.3 | `b_super_1` | Stop! Stop taking it! | panicking | SUPER WIN |
| 3.0 | 4.3 | `b_mega_1` | I am ruined! | operatic | MEGA WIN |
| 5.0 | 6.9 | `b_max_1` | My vault... is empty. | tiny, stunned | MAX WIN |
| 7.6 | 9.1 | `b_leave_1` | Take it and go! | slamming a door | 免費遊戲結算牌 |
| 9.8 | 11.7 | `b_leave_2` | And do not come back! | shouting after them | 免費遊戲結算牌 |

### B5　說話、自言自語（14.9 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.7 | `b_deep_1` | Who dares enter my dungeon? | booming | DEEP DUNGEON 次數牌 |
| 3.4 | 5.7 | `b_deep_2` | Visitors. How... delightful. | silky, menacing, hammy | DEEP DUNGEON 次數牌 |
| 6.4 | 9.1 | `b_lair_1` | Welcome to my lair, little knight. | slow, relishing it | BOSS LAIR 次數牌 |
| 9.8 | 12.0 | `b_lair_2` | You walked in? On purpose? | honestly baffled | BOSS LAIR 次數牌 |
| 12.7 | 14.5 | `b_tease_1` | What is that light? | suspicious, low | 兩個 Scatter 後等第三個 |

### B6　說話、自言自語（12.4 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.2 | `b_tease_2` | Who touched my gate? | slow, dangerous | 兩個 Scatter 後等第三個 |
| 2.9 | 4.2 | `b_tlost_1` | Heh heh heh. | quiet snicker | 沒等到 |
| 4.9 | 6.7 | `b_dust_1` | Nothing to see here. | too innocent | 連續三把沒中 |
| 7.4 | 9.4 | `b_dust_2` | Yes, yes. Keep walking. | shooing | 連續三把沒中 |
| 10.1 | 12.0 | `b_more_1` | You are staying? Ugh. | deflated | 免費遊戲加局 |

### B7　說話、自言自語（3.1 秒）

| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |
|---|---|---|---|---|---|
| 0.4 | 2.7 | `b_more_2` | Who keeps opening that gate? | exasperated | 免費遊戲加局 |

## 驗收

- [ ] 81 句都在 `out/`，檔名和表相同。
- [ ] 每句實際聽過：字對、沒有被切頭切尾、沒有金屬聲或抖音。
- [ ] 同一角色從頭到尾是同一個人，兩個角色閉眼也分得出來。
- [ ] 沒有背景聲、殘響、音樂。

交件後由 Claude 執行 `python -X utf8 design/install_cast_voices.py`、`node design/check_cast_voice.mjs`，再重新建置。
