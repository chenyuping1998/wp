"""Writes proposals/MineRail礦車矮人/MINERAIL_中間格生圖單.md and one full prompt per pair in cels/inbetween/<pair>.txt.

Every pair of key drawings gets an image edit: LEFT key, empty middle column(s), RIGHT key. The pairs and their counts
follow 動畫需求單 §3-0 (pair_plan in write_minerail_art_sheets.py). The input images are made by
build_minerail_inbetween_inputs.py once the chosen key sheet exists; this sheet marks which ones are ready.

    python design/write_minerail_inbetween_sheet.py
"""
from pathlib import Path

from write_minerail_art_sheets import (CART, CART_MOVES, CELS, DWARF, MOVES, MOVE_PLAN, ORE_ACT, OSTYLE, OUT, POS, SMELTER_KEYS,
                                       SMELTER_OBJ, STYLE, SYMBOLS, fill, pair_plan)

IB = OUT / 'cels/inbetween'


def items():
    """(code, zh, keys, plan, subject, style, character_text)"""
    for key, (name, canvas, kind, poses) in MOVES:
        yield f'D-{key.replace("_", "-")}', f'矮人：{name}', [fill(p) for p in poses], MOVE_PLAN[key], 'character', STYLE, DWARF
    for code, zh, keys, total, _ in CART_MOVES:
        plan = {12: 'loop12', 16: 'cut16'}.get(total)
        if plan:
            yield f'CART-{code}', f'礦車：{zh}', keys, plan, 'mine cart', OSTYLE, 'Object: ' + CART + '.'
    for code, zh, obj, act in SYMBOLS:
        yield f'{code}-act', f'獎圖 {code} {zh} 小戲', act or ORE_ACT, 'act15', 'game symbol', OSTYLE, 'Object: ' + obj + '.'
    yield 'SMELTER', '熔爐開爐倒金', SMELTER_KEYS, 'cut16', 'furnace', OSTYLE, 'Object: ' + SMELTER_OBJ + '.'


def prompt(style, who, subject, la, lb, n, closes):
    mids = ('ONE in-between frame exactly halfway' if n == 1
            else 'TWO in-between frames: middle column 1 one third of the way, middle column 2 two thirds of the way')
    if closes:
        lb += ' (the loop starts again here)'
    return f"""IMAGE EDIT of the attached input sheet.

{style}

The sheet has {n + 2} equal columns on a flat pure magenta #ff00ff background. The LEFT column and the RIGHT column are finished animation frames of the same {subject}: keep both exactly as they are, pixel for pixel, and keep the same pixel grid and palette.
In the empty middle column{'s' if n == 2 else ''} draw {mids} from LEFT to RIGHT.
LEFT = {la}
RIGHT = {lb}
Every part travels only part of the way (head, hands, tools, beard braids, cloth, wheels, ore, light): never past RIGHT, never behind LEFT, spacing even. Same face, outfit, colours, size and pixel grid; the feet, wheels or the bottom stay on the same ground line as LEFT and RIGHT. No new details, no motion lines, speed lines, trails, effects, text, numbers, borders, divider lines or shadows. The background stays one flat colour everywhere.

{who}
"""


# Chosen in-between file when it is not -a (12-14: the -a of these had white bands top and bottom)
IB_PICK = {'D-launch_K6_K7': 'b', 'D-launch_K7_K8': 'b', 'D-win-big_K7_K8': 'b'}


def main():
    IB.mkdir(parents=True, exist_ok=True)
    rows, total_pairs, total_mid, ready = [], 0, 0, 0
    for code, zh, keys, plan, subject, style, who in items():
        pairs = [(a, b, n) for a, b, n in pair_plan(plan, len(keys)) if n]
        lines = []
        for a, b, n in pairs:
            name = f'{code}_K{a}_K{b}'
            (IB / f'{name}.txt').write_text(f'Input image (edit this image): {name}-input.png\n'
                                            + prompt(style, who, subject, keys[a - 1], keys[b - 1], n, b == 1 and a > 1), encoding='utf-8')
            has = (IB / f'{name}-input.png').exists()
            got = any((IB / f'{name}-{x}.png').exists() for x in 'abc')
            ready += has
            lines.append(f'| `{name}` | K{a} → K{b} | {n} | {("✅ 已交（用 -" + IB_PICK[name] + "）") if got and name in IB_PICK else "✅ 已交" if got else "可做（輸入圖已備）" if has else "等關鍵格"} |')
            total_pairs += 1
            total_mid += n
        rows.append((code, zh, plan, len(keys), sum(n for *_, n in pairs), lines))
    L = ['# Mine Rail 礦車矮人 — 中間格生圖單（全部一次開）', '',
         '由 `wp/apps/MineRail礦車矮人/design/write_minerail_inbetween_sheet.py` 產生，**不要手改**。依據：[動畫需求單 §3-0](MINERAIL_動畫需求單.md) 的關鍵格位置與 12-11「逐格一律用最多張數」。', '',
         f'- 共 **{total_pairs} 張編輯**、補出 **{total_mid} 張中間格**；輸入圖已做好 {ready} 張，其餘等該動作的關鍵格選定後由 Claude 當場做（`build_minerail_inbetween_inputs.py`）。',
         '- **跟關鍵格同一輪**：關鍵格挑好 → Claude 做輸入圖 → 中間格全部補完 → 一起交。',
         '- 獎圖待機不在這裡，是 `cels/idle-motion/` 的 12 格編輯（見獎圖場景介面生圖單 §3）。',
         '- 不補中間格的：礦車角度轉換、礦車出框、軌道鋪下、倍數牌、收集斗、炸藥單根、背景物件、介面（生圖單的欄直接用）。', '',
         '## 1. 怎麼做（每一張都一樣）', '',
         f'1. 輸入圖：`{CELS}\\inbetween\\<名稱>-input.png`；提示詞：同資料夾同名 `.txt`（完整全文，整段貼上）。',
         '2. 用**圖片編輯**，不是重新生圖：把 input 圖當要編輯的圖。',
         '3. 左右兩欄是已選定的關鍵格，**一個點都不能動**；只畫中間空欄（1 張＝正中間的位置；2 張＝1/3、2/3）。',
         f'4. 存成 `{CELS}\\inbetween\\<名稱>-a.png`（同尺寸、同底色）；不滿意多交 `-b`、`-c`，Claude 挑。',
         '5. 自己先看一遍：中間格的手、工具、頭、車輪在兩邊中間（不能超前）；臉、衣服、礦石一樣；腳底或車輪沒有浮起；沒有多出線條或字。',
         '6. Claude 收圖：`frame_anim.py cut` 切回、對位、像素化鎖 32 色、看洋蔥皮（`strip --onion`）、出圖集，停格照動畫需求單 §3。', '',
         '## 2. 共用提示詞範本（各 .txt 已把 LEFT／RIGHT 填好）', '', '```',
         prompt('<畫風段>', '<人物段或物件段>', '<subject>', '<左關鍵格姿勢>', '<右關鍵格姿勢>', 1, False).strip(), '```', '',
         '## 3. 各動作的編輯清單', '']
    for i, (code, zh, plan, k, m, lines) in enumerate(rows, 1):
        L += [f'### 3-{i} {zh}（`{code}`）', '', f'關鍵 {k}＋中間格 {m}＝{k + m} 張。{POS[plan]}', '',
              '| 名稱 | 兩邊 | 補幾張 | 狀態 |', '|---|---|---|---|'] + lines + ['']
    (OUT / 'MINERAIL_中間格生圖單.md').write_text('\n'.join(L), encoding='utf-8')
    print(f'{total_pairs} edits, {total_mid} in-betweens, {ready} inputs ready')


if __name__ == '__main__':
    main()
