"""Writes the one-shot art request sheet of a "pick a heroine" reskin (HOT LAP, VALKISS, VELVET ROPE, SCARLET DRAW, INK VIXENS).

usage: python art_sheet.py hotlap|valkiss|velvetrope|scarlet|inkvixens     data lives in <game>_data.py, the prompts are assembled here
"""
import importlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D = importlib.import_module(sys.argv[1] + "_data")
P = D.PREFIX
COVER = D.ART_FILE.replace("美術生圖", "封面")
out, items = [], []
w = out.append

CLEAR = "Background: fully transparent. If transparency is not possible, one flat pure green #00ff00 everywhere."
EDIT = ("Edit the attached approved illustration. Keep the canvas at 1024x1536 and keep the figure at exactly the same position, size, "
        "angle, colours and lighting. Change ONLY what is described below; every other pixel stays as it is. No new details, no text.")
CELS = ("One 2048x2048 sheet, a regular grid of 4 columns x 4 rows = 16 frames read left to right, top to bottom, every frame in its own "
        "512x512 cell with the same anchor point, scale and light, at least 24 px of empty margin inside each cell, nothing crossing a cell "
        "border, no grid lines, no numbers. Hand-drawn animation timing: every frame is a different drawing, no repeated frames.")


LIMITS = getattr(D, "LIMITS", f"""- 明確成年的臉型與比例，{D.AGES}。
- 最多到泳裝覆蓋度。重點部位一律由不透明布料或甲片遮住，不透視、不走光、不用丁字褲剪裁。
- 時尚站姿與自信眼神。不彎腰撅臀、不張腿、不做性暗示動作或表情。
- 被拒生時換成該項附的「保守版」，還是不行就回報，不要自己改設計。""")


def item(code, title, size, prompt, *, ref=None, style=None):
    items.append(code)
    w(f"#### `{P}-{code}.png` — {title}\n")
    w(f"尺寸 {size}" + (f"；**附上參考圖** `{P}-{ref}.png`" if ref else "") + "\n")
    w("```\n" + "\n\n".join(x for x in (style, prompt.strip()) if x) + "\n```\n")


w(f"# {D.TITLE} — 美術生圖需求單（交 Codex，一次開齊）\n")
w(f"{D.DATE} 開單。玩法與設定以 [{D.SPEC}]({D.SPEC}) 為準。由 `wp/tools/pinup-sheets/art_sheet.py` 產生，要改請改資料檔再重跑。\n")
w(f"""## 0. 規則

**分工**：Codex 只生圖，交原始輸出，不修圖、不裁切、不縮放。去背、切件、綁骨、組盤框、接進遊戲由 Claude 做。

- **每項只交 1 張**，不要 a／b／c 候選。不合規格的才單張重生。
- 存放 `E:\\stake\\proposals\\{D.FOLDER}\\cels\\`，檔名照每項標題。
- 透明底交透明 PNG，做不到就用純綠 `#00ff00`，不要洋紅。背景類交不透明全圖。
- **順序**：先交 A 段兩張定稿。B 段的圖都要附定稿當參考圖，所以排在 A 之後；C–G 段不必等，可以同時做。
- 除了 Logo 和字母低獎，所有圖都**不能有字**。數字、金額、按鈕字由程式畫。

**尺度底線**（每張都守）
{LIMITS}

**禁止**：{D.BANS} 也不要小星星粒子、硬邊光環或方框光。

**光向**：{D.LIGHT}

**色票**

| 用途 | 色 |
|---|---|""")
for a, b in D.PALETTE:
    w(f"| {a} | {b} |")
if getattr(D, "MOTION", ""):
    w("\n---\n\n" + D.MOTION)
w("\n---\n\n## A. 人物定稿（2 張）\n")
if getattr(D, "APPROVED", ""):
    w(f"**{D.APPROVED}**\n")
for c in D.CHARS:
    item(f"A-{c['id']}", f"{c['name']} 定稿立繪", "1024×1536 透明", c["main"] + "\n\n" + CLEAR, style=D.CHAR_STYLE)
    w("**保守版**（被拒時換掉 Outfit 段）：\n\n```\n" + c["safe"].strip() + "\n```\n")
    w(f"動態需求：{c['motion']}\n")
w("### A 段收圖條件\n\n1. 手臂和身體之間看得到背景空隙；手與道具不擋臉，也不擋胸口。\n2. 頭髮分得出後髮、側髮、前髮，不跟道具黏在一起。\n3. 頭頂到鞋底完整，手指五根。\n4. 兩人剪影一眼分得開。\n")
b0 = len(out)
w("---\n\n## B. 人物分層用編輯圖\n\n做法：身體部件由 Claude 從定稿切；**被擋住的地方和表情，用整張編輯圖跟定稿相減取得**。所以每張都要交**完整的人物整張圖**，不要只交部件。\n")
w("共用前綴（每張提示詞都要貼在最前面）：\n\n```\n" + EDIT + "\n```\n")
for c in D.CHARS:
    w(f"### {c['name']}\n")
    for code, title, text in c["edits"] + D.FACE_EDITS:
        size, canvas = getattr(D, "WIDE_EDITS", {}).get((c["id"], code), ("1024×1536", ""))
        edit = EDIT.replace("Keep the canvas at 1024x1536 and keep the figure at exactly the same position, size, ", canvas) if canvas else EDIT
        assert not canvas or edit != EDIT
        item(f"B-{c['id']}-{code}", title, size + " 透明", edit + "\n\nChange: " + text, ref=c.get("ref", f"A-{c['id']}"))
w("### 選角與海報\n")
for code, title, size, text, ref in D.CHAR_EXTRA:
    item(code, title, size, text, ref=ref, style=D.CHAR_STYLE)
b1 = len(out)
w("---\n\n## C. 背景與可動物件\n")
w("**構圖**：桌機 16:9。畫面中央約 55% 寬會被 5×5 盤面蓋住，只畫低細節色面與結構。主要物件、亮點、會動的東西都放在左右各 22% 寬。上緣 8% 和下緣 18% 也不放重點。\n")
if getattr(D, "SCENE_NOTE", ""):
    w(D.SCENE_NOTE + "\n")
for code, title, size, text in D.SCENE:
    item("C-" + code, title, size, D.SCENE_STYLE + "\n\n" + text if code.startswith("bg") else text + "\n\n" + CLEAR, style=D.PROP_STYLE)
w("---\n\n## D. 盤框零件\n\n只畫零件，比例與接合由程式決定。\n")
for code, title, size, text in D.FRAME:
    item("D-" + code, title, size, text, style=D.PROP_STYLE)
w("---\n\n## E. 獎圖\n\n512×512 透明、物件置中、四周留 6%。高獎大而立體、有自己的光；低獎小一號、亮度低一階，縮到實際格子大小時一眼分得出高低。每張另附一張**分件圖**，供中獎小戲、落地與待機動作使用。\n")
for code, title, text, parts, act in D.SYMBOLS:
    item(f"E-{code}", title, "512×512 透明", text + "\n\nCentred slot symbol, readable at 96 px, 6% margin.\n\n" + CLEAR, style=D.PROP_STYLE)
    item(f"E-{code}-parts", f"{title}・分件", "1024×1024 透明",
         f"Take the attached symbol apart into its separate moving pieces and lay them out on one sheet with clear gaps between them, "
         f"each piece whole (paint what other pieces used to cover), same scale, same angle, same lighting, no shadows between pieces. Pieces: {parts}.\n\n" + CLEAR, ref=f"E-{code}")
    w(f"動作：{act}\n")
w("---\n\n## F. 玩法道具與逐格特效\n\n逐格特效一次交完 16 格（關鍵格與中間格同一輪），每格都是不同的畫，不能來回重播。\n")
if getattr(D, "CEL_CHECKS", ""):
    w(D.CEL_CHECKS + "\n")
for code, title, size, text in D.PROPS:
    item("F-" + code, title, size, text + "\n\n" + CLEAR, style=D.PROP_STYLE, ref=getattr(D, "PROP_REF", {}).get(code))
for code, title, text in D.CELS:
    item("F-cel-" + code, title + "（16 格）", "2048×2048 透明", CELS + "\n\nAnimation: " + text + "\n\n" + CLEAR, style=D.PROP_STYLE, ref=getattr(D, "CEL_REF", {}).get(code))
w("---\n\n## G. 介面\n")
for code, title, size, text in D.UI:
    item("G-" + code, title, size, text, style=D.PROP_STYLE, ref=getattr(D, "UI_REF", {}).get(code))
counts = {k: sum(i.startswith(k + "-") for i in items) for k in "ABCDEFG"}
extra = len(items) - sum(counts.values())
w(f"""---

## 交件

總數 **{len(items)} 張**：A 定稿 {counts['A']}、B 人物 {counts['B'] + extra}、C 場景 {counts['C']}、D 盤框 {counts['D']}、E 獎圖 {counts['E']}、F 道具與特效 {counts['F']}、G 介面 {counts['G']}。

Claude 收圖檢查：
1. 尺寸、透明度、檔名；用實際 5×5 盤面疊圖看背景左右可見區。
2. 光向與色票一致；獎圖縮到實際格子大小分得出高低。
3. B 段跟定稿相減，只有指定範圍不同；其他地方有位移就重生。
4. 逐格特效每格錨點一致、沒有跨格、沒有重複格。
5. 可接續零件首尾接得起來；除了 Logo 和字母低獎都沒有字。

{getattr(D, "COVER_NOTE", f"遊戲封面見 [{COVER}]({COVER})，人物定稿後開始。")}
""")
assert len(items) == len(set(items))
dest = ROOT / "proposals" / D.FOLDER / D.ART_FILE
dest.write_text("\n".join(out), encoding="utf-8", newline="\n")
print(dest, len(items), counts)
if getattr(D, "CHAR_SHEET", ""):   # the figure plates alone, for the round after the portraits are approved
    n = counts["B"] + extra
    body = "\n".join(out[b0:b1]).replace("---\n\n## B. 人物分層用編輯圖", "## 1. 圖單", 1)
    head = f"""# {D.TITLE} — 人物分層需求單（交 Codex，一次開齊）

{D.APPROVED}

共 **{n} 張**，內容等於 [{D.ART_FILE}]({D.ART_FILE}) 的 B 段。由 `wp/tools/pinup-sheets/art_sheet.py` 產生，要改請改資料檔再重跑。

## 0. 規則

- Codex 只生圖，交原始輸出，不修圖、不裁切、不縮放。每項 1 張，不要 a／b／c 候選。
- 存放 `E:\\stake\\proposals\\{D.FOLDER}\\cels\\`，檔名照每項標題。透明 PNG，做不到就用純綠 `#00ff00`。
- 每張都從上面指定的定稿直接編輯，**不要拿上一張編輯結果接著改**，否則會越改越偏。
- 服裝覆蓋度照定稿，拿掉裙片時底下的衣服不變。
- 左右一律指**畫面的左右**，不是人物的左右手。

**尺度底線**（每張都守）
{LIMITS}

"""
    tail = """---

## 2. 交件前自我檢查

1. 疊在定稿上看：沒寫到要改的地方不能位移，臉、靴子和盔甲邊線要對齊。
2. 手只有兩隻，每隻五指；舉起的手臂和道具完整在畫面內。
3. 7 張表情的頭部角度、臉型和髮絲完全一致，只有五官動。
4. 被擋住後補畫的地方，花紋和金邊要接得上。
5. 圓盾盾面是羽翼，沒有十字、放射線或輪輻。
6. 沒有文字、浮水印。
"""
    p = dest.parent / D.CHAR_SHEET
    p.write_text(head + body + "\n" + tail, encoding="utf-8", newline="\n")
    print(p, n)
