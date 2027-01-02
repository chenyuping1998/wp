"""Writes proposals/MechaSquad機甲小隊/MECHASQUAD_第1批修改單.md (three fixes found on the 1920x1080 board).

    python design/write_mecha_batch1_redo.py
"""
import importlib.util
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("b1", HERE / "write_mecha_batch1_sheet.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

ITEMS = [
    ("S1-bg-main-v2", "主遊戲背景：右側加碼頭", "`batch1/S1-bg-main.png`（編輯這張圖）",
     "駕駛員站在右側，現在腳踩在海面上", "海的下緣換成平的碼頭；其他地方沒變", "\n\n".join([
         "The attached drawing is the background to edit. Keep everything exactly the same: pixel size, outline, colours, "
         "tools, workbench, columns, wall, door frame, fan hole, bracket, sky, sun and framing. Change only the lower right, "
         "inside the big open door.",
         "Now the sea reaches down to the floor line. A person will stand there, so add a solid concrete quay across the whole "
         "door opening. Its flat top edge is a straight horizontal line at exactly 74% of the canvas height, and the quay fills "
         "everything from that line down to the floor, which it joins without a gap. The sea, sun and sky stay above that line, "
         "unchanged.",
         "The quay: plain grey concrete matching the floor, one lighter stone edge along its top, two short steel mooring posts "
         "close to the right edge of the canvas, and a few large panel lines. Keep it calm and low contrast, because buttons "
         "will sit on top of it.",
         "No new light, no glow, no people, no boats, no text. Canvas size and aspect ratio stay the same."])),
    ("S1-frame-v2", "盤框左上角：加粗", "`batch1/S1-frame.png`、`batch0/M1-direction.png`",
     "邊條只有 8 點厚，鉚釘太密，在盤面上變成一條細碎的線", "邊條 14 點厚；每 32 點才一顆鉚釘；角塊比邊條大一圈", "\n\n".join([
         B.S.STYLE,
         "Two drawings are attached. `S1-frame.png` is the first version: keep its idea and colours, but it is far too thin and "
         "its rivets are too small. `M1-direction.png` shows the chunky toy material to match. Do not draw that robot.",
         "Object: the TOP-LEFT corner of a rectangular game board frame built as a robot maintenance rig, straight-on front "
         "view, very chunky.\n"
         "- A square corner block, 325 screen pixels wide and 325 tall, touches the top-left corner of the canvas. It is ivory "
         "enamel (#e6dcc0, #fff8e4) with one huge hexagonal steel bolt, 210 screen pixels wide.\n"
         "- One horizontal bar runs from the block to the RIGHT edge of the canvas, and one vertical bar runs from the block to "
         "the BOTTOM edge. Both bars are exactly 182 screen pixels thick and centred on the corner block.\n"
         "- Each bar has three flat bands: a light grey-green top band (#67827a), a wide grey-green middle (#3d5654) and a thick "
         "ivory line along the inner edge.\n"
         "- Each bar carries one big round steel rivet, 78 screen pixels wide, every 416 screen pixels, and nothing else. No "
         "small dots, no notches.",
         "Canvas 1254x1254. Every art pixel is one crisp 13x13 screen pixel block on one grid. Everything below and to the right "
         "of the two bars is empty background.", B.key(B.MAGENTA)])),
    ("S1-W-v2", "W 機甲腳印：換形狀", "`batch1/S1-W.png`、`batch0/M2-small.png`",
     "一整塊紅色加三條橫紋，縮小後像煎牛排", "一眼看得出是機器人的腳印：後跟一塊、前面三根腳趾，彼此分開", "\n\n".join([
         B.S.STYLE,
         "Two drawings are attached. `S1-W.png` is the first version: keep its steel plate, pale rim, four corner bolts, size "
         "and framing exactly. `M2-small.png` only shows how chunky this game's robot feet are. Do not draw that robot.",
         "Change only the footprint in the middle. The old one is a single red blob with stripes and looks like a piece of meat. "
         "Draw a clear ROBOT footprint made of four separate flat shapes with steel visible between them: one big square heel "
         "pad with rounded corners on the left, and three thick straight toe pads side by side on the right, like a mechanical "
         "three-toed foot pointing to the RIGHT. The gaps between the four shapes are at least 2 art pixels wide. The whole "
         "footprint is 34 art pixels wide and 28 tall.",
         "Each of the four shapes is flat enamel red (#c23a2e) with a bright one-pixel top edge (#f4704a) and a dark outline, with "
         "no stripes and no texture inside. They look stamped into the metal. Four short thick dent lines around the footprint. "
         "The red is a clean separate area, because the program recolours it teal and amber.",
         B.TILE.format(w=64, h=42), B.key(B.GREEN)])),
]


def main():
    L = ["# Mecha Squad 機甲小隊 — 第 1 批修改單（3 張）", "",
         "2027-01-01 開單，交 Codex。由 `wp/apps/MechaSquad機甲小隊/design/write_mecha_batch1_redo.py` 產生，**不要手改**。",
         "第 1 批拼上 1920×1080 真盤面後發現的問題。另外 5 張（H1、L2、S、CORE、背景物件）不用重畫。", "",
         "## 1. 交件方式", "", "- 存到 `E:\\stake\\wp\\apps\\MechaSquad機甲小隊\\design\\source\\mecha-squad\\batch1\\`，用下面的新檔名，"
         "**不要覆蓋原圖**。", "- 附圖路徑從 `E:\\stake\\wp\\apps\\MechaSquad機甲小隊\\design\\source\\mecha-squad\\` 算起。",
         "- 交原始輸出：不去背、不裁切、不縮放、不修圖。三張互不相依，可以同時做。",
         "- ⭐ 一樣要做成方便製作動態的形式：部件分開、有外框線，不畫影子、光暈和火花。", "",
         "## 2. 清單", "", "| 新檔名 | 項目 | 附圖 | 為什麼改 | 收圖時特別看 |", "|---|---|---|---|---|"]
    L += [f"| `{c}.png` | {n} | {a} | {why} | {look} |" for c, n, a, why, look, _ in ITEMS]
    L += ["", "## 3. 提示詞（整段貼上，不要改寫）", ""]
    for i, (c, n, a, _w, _l, prompt) in enumerate(ITEMS, 1):
        L += [f"### 3-{i} {n}", "", f"**`{c}.png`**　附圖：{a}", "", "```text", prompt, "```", ""]
    out = B.S.PROP / "MECHASQUAD_第1批修改單.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
