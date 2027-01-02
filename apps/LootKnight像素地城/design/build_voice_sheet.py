"""design/voice_lines.json -> design/LOOTKNIGHT_語音錄製單.md, the recording sheet.   python -X utf8 design/build_voice_sheet.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUE = {
    'enter': '進遊戲', 'back': '免費遊戲結束，回到主遊戲', 'cut': '小連線，揮劍／敲杖那一下', 'leap': '3～10 倍', 'haul': '10～25 倍',
    'dash': 'DASH STRIKE 起跑', 'duel': 'BOSS BATTLE 開打', 'duelWon': '騎士打贏', 'duelLost': '魔王打贏', 'tease': '兩個 Scatter 後等第三個',
    'teaseLost': '沒等到', 'nothing': '連續三把沒中', 'gate': '進 DEEP DUNGEON', 'gateLair': '進 BOSS LAIR', 'door': '按下購買',
    'big': 'BIG WIN', 'super': 'SUPER WIN', 'mega': 'MEGA WIN', 'max': 'MAX WIN', 'idle': '玩家 24 秒沒動作',
    'greetDeep': 'DEEP DUNGEON 次數牌', 'greetLair': 'BOSS LAIR 次數牌', 'more': '免費遊戲加局', 'slash': 'CHEST SPIN 解鎖', 'leave': '免費遊戲結算牌',
}
LOUD = {'cut', 'leap', 'haul', 'dash', 'duel', 'duelWon', 'duelLost', 'gate', 'big', 'super', 'mega', 'max', 'slash', 'leave'}
SHORT = {'cut'}


def takes(lines):
    """one voice, one temper, at most 15 s with room between the lines"""
    out = []
    for loud in (True, False):
        row, clock = [], 0.4
        for name, _, cue, text, how in (line for line in lines if (line[2] in LOUD) == loud):
            long = 0.9 if cue in SHORT else round(max(1.2, 0.6 + len(text) * 0.062), 1)
            if clock + long > 14.6:
                out.append((loud, row))
                row, clock = [], 0.4
            row.append((round(clock, 1), round(clock + long, 1), name, text, how))
            clock += long + 0.7
        out.append((loud, row))
    return out


def main():
    data = json.loads((HERE / 'voice_lines.json').read_text('utf-8'))
    lines = data['lines']
    md = ['# Loot Knight 語音錄製單', '',
          '> 這份由 `design/build_voice_sheet.py` 從 `design/voice_lines.json` 產生。要改台詞請改 JSON 再重跑，不要直接改這裡。', '',
          '給 Codex：用 Sound 外掛（VoiceCaster 語音庫）錄兩個角色，共 %d 句英文。遊戲端已經接好，檔案放對位置就能安裝。' % len(lines), '',
          '## 交件', '',
          '- 每句一個檔：`design/source/loot_knight_audio/voice/out/<編號>.wav`（48 kHz 或 44.1 kHz、單聲道、乾聲）。編號照下表，一個字都不要改。',
          '- 原始整段錄音和同名 `.dat` 放 `design/source/loot_knight_audio/voice/masters/`。',
          '- `design/source/loot_knight_audio/voice/voice_manifest.json` 記每句的來源：`source`、聲音編號、第幾段、起訖秒數。',
          '- 前後留 50 毫秒以上的空白就好。修邊、音量、EQ、轉檔、嘴型由遊戲端的 `install_cast_voices.py` 處理，不要先壓縮或加殘響。', '',
          '## 怎麼錄', '',
          '- 一個角色全程用**同一個聲音**。先從 VoiceCaster 各試聽兩個候選，挑一個。不要用名人或現成角色的聲音。',
          '- 同一段裡的句子情緒相近，所以照下面的分段錄。大喊的段落要真的喊，不是大聲念。',
          '- 括號外的字要一字不差，不要加字、不要加背景聲、音樂或笑聲（台詞本身是笑聲的除外）。',
          '- 每句不超過 2.8 秒；揮劍短喊 0.3～0.8 秒。', '']
    for who, person in data['who'].items():
        mine = [line for line in lines if line[1] == who]
        md += [f"## {'騎士' if who == 'driver' else '魔王'}（{person['name']}，{len(mine)} 句）", '', f"聲音：{person['voice']}", '']
        for n, (loud, row) in enumerate(takes(mine), 1):
            md += [f"### {'K' if who == 'driver' else 'B'}{n}　{'大喊、情緒高' if loud else '說話、自言自語'}（{row[-1][1] + 0.4:.1f} 秒）", '',
                   '| 起 | 迄 | 編號 | 台詞 | 演法 | 用在 |', '|---|---|---|---|---|---|']
            cue = {line[0]: line[2] for line in mine}
            md += [f'| {a} | {b} | `{name}` | {text} | {how} | {CUE[cue[name]]} |' for a, b, name, text, how in row]
            md.append('')
    md += ['## 驗收', '', '- [ ] %d 句都在 `out/`，檔名和表相同。' % len(lines), '- [ ] 每句實際聽過：字對、沒有被切頭切尾、沒有金屬聲或抖音。',
           '- [ ] 同一角色從頭到尾是同一個人，兩個角色閉眼也分得出來。', '- [ ] 沒有背景聲、殘響、音樂。', '',
           '交件後由 Claude 執行 `python -X utf8 design/install_cast_voices.py`、`node design/check_cast_voice.mjs`，再重新建置。', '']
    (HERE / 'LOOTKNIGHT_語音錄製單.md').write_text('\n'.join(md), 'utf-8')
    print(len(lines), 'lines;', {w: len(takes([l for l in lines if l[1] == w])) for w in data['who']}, 'takes')


if __name__ == '__main__':
    main()
