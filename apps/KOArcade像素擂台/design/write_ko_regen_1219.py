"""KO Arcade 第 3 批重生單（12-19）：L3 綠按鈕的中間格／待機、H4 對戰海報整組。

為什麼重生
- L3：中間格與待機輸入圖是綠底，綠按鈕跟底色撞色，交回來的中間格（小戲每隔一格）和待機 2–11 格全被畫成黑按鈕，
  播起來黑綠交替閃。換色救不回來（黑按鈕用的是外框墨色）。→ 改洋紅底、提示詞寫明「按鈕一直是亮綠色」重出輸入圖。
- H4：海報剪影裡塞太多細節，42 點看起來是一團雜點。→ 靜止圖改成三塊大形狀、四色，小戲與待機跟著重做。

做的事
1. 退件搬到 `_rejected_1219/`（不刪），免得切圖腳本又吃到舊圖。
2. 重出 L3 的 7 張中間格輸入與待機輸入（洋紅底）。
3. 寫 proposals/KOArcade像素擂台/KOARCADE_第3批重生單.md。

    python design/write_ko_regen_1219.py
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / 'cels'), str(HERE)]
import build_ko_batch3_inputs as bi  # noqa: E402
import write_ko_batch3_sheet as ws  # noqa: E402

PROP = bi.PROP
SRC, INB = bi.SRC, bi.INB
OUT_MD = PROP / 'KOARCADE_第3批重生單.md'


def reject():
    moved = []
    plan = [(SRC, ['H4-still.png', 'H4-act.png'])]
    inb = [p.name for p in INB.glob('*') if p.name.startswith(('H4-act-', 'H4-idle-motion'))]
    inb += [p.name for p in INB.glob('L3-*-a.png')]
    plan.append((INB, inb))
    for folder, names in plan:
        dest = folder / '_rejected_1219'
        dest.mkdir(exist_ok=True)
        for n in names:
            if (folder / n).exists():
                shutil.move(str(folder / n), str(dest / n))
                moved.append(f'{folder.name}/{n}')
    return moved


def main(argv):
    # 退件只在第一次（--reject）：之後重跑只是重寫單子，別把新交的 H4 也搬走
    moved = []
    if '--reject' in argv:
        bi.main(['L3-act'])        # 重切 L3 關鍵格 → 7 張中間格輸入（洋紅底）；順帶重出全部待機輸入
        moved = reject()           # 之後再搬：上一步會用舊 H4 靜止圖重出 H4 待機輸入，那張也要退
    l3 = sorted(p.stem.replace('-input', '') for p in INB.glob('L3-act-*-input.png'))
    txt = lambda n: (INB / f'{n}.txt').read_text(encoding='utf-8').strip()

    L = []
    w = L.append
    w('# KO Arcade 像素擂台 — 第 3 批重生單（12-19）\n')
    w('> 由 `wp/apps/KOArcade像素擂台/design/write_ko_regen_1219.py` 產生（改腳本重跑，不要手改）。舊圖已搬到各資料夾的 `_rejected_1219/`。\n')
    w('## 為什麼重生\n')
    w('- **L3 綠按鈕**：上次的中間格／待機輸入圖是綠底，綠按鈕跟底色撞色，交回來的小戲中間格（每隔一格）和待機第 2–11 格'
      '全被畫成**黑按鈕**，播起來黑綠交替閃。這次輸入圖改**洋紅底**，提示詞也寫明按鈕一直是亮綠色。關鍵格（`L3-act.png`）沒問題，不用重生。')
    w('- **H4 對戰海報**：剪影裡細節太多，縮到遊戲的 42 點是一團雜點。靜止圖改成三塊大形狀、四個顏色；小戲關鍵格、中間格、待機都要跟著新靜止圖重做。\n')
    w('## 交件順序（共 18 張，分三輪：後一輪要用前一輪切好的圖當輸入）\n')
    w('| 輪 | 項目 | 張數 | 方式 |\n|---|---|---|---|')
    w(f'| 1 | L3 小戲中間格 `L3-act-1`～`{l3[-1]}` | {len(l3)} | 圖片編輯，洋紅底 |')
    w('| 1 | L3 待機 `L3-idle-motion` | 1 | 圖片編輯，洋紅底 |')
    w('| 1 | H4 靜止圖 `H4-still` | 1 | 生圖 |')
    w('| 2 | H4 小戲關鍵格 `H4-act`（7 格） | 1 | 生圖，附新的 `H4-still.png` |')
    w('| 2 | H4 待機 `H4-idle-motion` | 1 | 圖片編輯（交 H4-still 後我出輸入圖） |')
    w('| 3 | H4 小戲中間格 `H4-act-1`～`H4-act-7` | 7 | 圖片編輯（交 H4-act 後我出輸入圖） |')
    w('\n第 1 輪三項可以同時做。交了 `H4-still.png` 跟我說一聲，我切好就出第 2 輪的輸入圖；第 3 輪同理。\n')

    if (SRC / 'H4-act.png').exists():
        w('> **12-19 進度**：第 1 輪與 `H4-act` 已交、已切。L3 黑按鈕其實是切圖去背的錯（洋紅底圖也把亮綠色當底挖掉），'
          '`ko_batch1.keyed` 已改成只去四邊那一種底色，L3 已正常。**還缺 8 張：H4 待機 `H4-idle-motion` ＋ H4 中間格 '
          '`H4-act-1`～`H4-act-7`，輸入圖都已做好（見第 2-2、3 節）。**\n')
    w('---\n\n## 1. 第 1 輪\n')
    w('### 1-1 L3 小戲中間格（圖片編輯）\n')
    w('輸入圖在 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\inbetween3\\<名稱>-input.png`，提示詞是同名 `.txt`（下面也附全文）。'
      '把 input 圖當要編輯的圖、貼上提示詞；左右兩欄是遊戲裡的關鍵格，一個點都不能動，只畫中間空欄。'
      '存成 `cels\\inbetween3\\<名稱>-a.png`（同尺寸、同洋紅底）。\n')
    for n in l3:
        w(f'**`{n}-a.png`**（輸入 `{n}-input.png`）\n')
        w('```\n' + txt(n) + '\n```\n')
    w('### 1-2 L3 待機 12 格（圖片編輯）\n')
    w('**`L3-idle-motion-a.png`**（輸入 `L3-idle-motion-input.png`，存在 `cels\\inbetween3\\`）\n')
    w('```\n' + txt('L3-idle-motion') + '\n```\n')
    w('### 1-3 H4 對戰海報靜止圖（生圖）\n')
    w('參考圖：`cels/batch1/B1-H1-c.png`（只看像素風格與外框粗細）。存成 `cels\\batch3\\H4-still.png`。\n')
    w('**`H4-still.png`**\n')
    w('```\n' + ws.sym_still_prompt('H4') + '\n```\n')

    w('---\n\n## 2. 第 2 輪（交 `H4-still.png` 之後）\n')
    w('### 2-1 H4 小戲關鍵格（生圖）\n')
    w('參考圖：新的 `cels/batch3/H4-still.png`。存成 `cels\\batch3\\H4-act.png`。\n')
    w('| 格 | 狀態 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(ws.ACT['H4'][2])) + '\n')
    w('**`H4-act.png`**\n')
    w('```\n' + ws.sym_act_prompt('H4') + '\n```\n')
    w('### 2-2 H4 待機 12 格（圖片編輯）\n')
    if (INB / 'H4-idle-motion.txt').exists():
        w('**`H4-idle-motion-a.png`**（輸入 `H4-idle-motion-input.png`，存在 `cels\\inbetween3\\`）\n')
        w('```\n' + txt('H4-idle-motion') + '\n```\n')
    else:
        w('輸入圖 `H4-idle-motion-input.png` 和提示詞等 H4-still 切好才會出。\n')

    w('---\n\n## 3. 第 3 輪（交 `H4-act.png` 之後）\n')
    h4 = sorted(p.stem.replace('-input', '') for p in INB.glob('H4-act-*-input.png'))
    if h4:
        w('H4 小戲 7 張中間格，做法同 1-1（這組是綠底）。存成 `cels\\inbetween3\\<名稱>-a.png`。\n')
        for n in h4:
            w(f'**`{n}-a.png`**（輸入 `{n}-input.png`）\n')
            w('```\n' + txt(n) + '\n```\n')
    else:
        w('H4 小戲 7 張中間格 `H4-act-1`～`H4-act-7`，做法同 1-1（綠底）。輸入圖等 H4-act 切好才會出。\n')
    OUT_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(OUT_MD)
    print('搬走', len(moved), '個舊檔：', ', '.join(moved))


if __name__ == '__main__':
    main(sys.argv[1:])
