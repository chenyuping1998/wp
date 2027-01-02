"""Writes proposals/MechaSquad機甲小隊/MECHASQUAD_第0批生圖單.md (batch 0: the seven direction drawings).

    python design/write_mecha_batch0_sheet.py

The style paragraph is read from the art brief (§1-3) so there is one copy of it.
"""
import pathlib
import re

APP = pathlib.Path(__file__).resolve().parents[1]
PROP = APP.parents[2] / "proposals" / "MechaSquad機甲小隊"
DROP = r"E:\stake\wp\apps\MechaSquad機甲小隊\design\source\mecha-squad\batch0"
ART = (PROP / "MECHASQUAD_美術需求單.md").read_text(encoding="utf-8")
STYLE = re.search(r"### 1-3.*?```text\n(.*?)\n```", ART, re.S).group(1)

PILOT_POSE = (
    "Pose: three-quarter side view facing LEFT, feet apart, weight balanced, alert and ready. Elbows and knees are "
    "slightly bent. Both hands are empty or hold only the item named above, and both arms stand clear of the torso with "
    "background visible between arm and body and between the two legs.\n\n"
    "Proportions: stylised and sturdy, the head is about one third of the total height, big hands and big boots, so it "
    "reads at 70 pixels tall.\n\n"
    "Canvas 1254x1254, exactly one full-body figure and nothing else, centred, nothing cropped. The figure is 76% of the "
    "canvas height, feet on a line at 90% of the canvas height, with empty space above the head. It is drawn 150 art "
    "pixels tall, so each art pixel is a square of about 6 screen pixels.")
MECH_POSE = (
    "Pose: three-quarter front view facing slightly RIGHT, standing still on both feet, arms hanging clear of the body, "
    "joints slightly bent. No pilot visible. No markings on one side only, because the drawing will be mirrored.\n\n"
    "{size}\n\n"
    "Canvas 1254x1254, exactly one robot and nothing else, centred, nothing cropped, empty space of at least 15% of the "
    "canvas on every side.")
SMALL = ("This is the SMALL form for one reel cell: squat and round like a wind-up toy, the head and body are almost one "
         "shape, very short legs. It is drawn 46 art pixels wide and 38 art pixels tall, so each art pixel is a large "
         "square of about 18 screen pixels. Use few, big details.")
TITAN = ("This is the GIANT combined form: broad and heroic with a small head and huge fists and feet. It is drawn 168 "
         "art pixels wide and 118 art pixels tall, so each art pixel is a square of about 5 screen pixels. It must "
         "clearly be wider than it is tall.")

ITEMS = [
    ("P1-direction", "突擊手", [], "大手套和寬肩的剪影；紅外套不要偏粉紅",
     "Character: an assault pilot, a powerfully built woman in her forties with short dark hair, brown skin and a "
     "confident half smile. A thick enamel-red flight jacket (#c23a2e, #f4704a) with a flared hem, ivory trousers, steel "
     "knee pads, heavy boots and one pair of oversized ivory work gloves.", PILOT_POSE, "#00ff00 green"),
    ("P2-direction", "偵察手", ["P1-direction.png"], "圍巾是獨立的一件，和身體分得開",
     "Character: a scout pilot, a tall lean adult man in his late twenties with tousled black hair and a sly look. Big "
     "round goggles pushed up on the forehead, a long teal scarf (#1f8ea0, #66d6d2) whose two tails hang free behind the "
     "back, a short ivory jacket, slim steel-grey trousers and light boots.", PILOT_POSE, "#ff00ff magenta"),
    ("P3-direction", "老技師", ["P1-direction.png"], "鬍子和圍裙分得開；工具筒在背後看得到",
     "Character: a veteran mechanic pilot, a short stocky man in his sixties with a huge square white beard, bushy "
     "eyebrows and a bald head. An amber work apron (#d8941e, #ffd052) over a grey-green shirt with rolled sleeves, a tube "
     "of tools strapped on the back, heavy boots, and one oversized simple wrench held low in the hand nearer the left "
     "edge.", PILOT_POSE, "#00ff00 green"),
    ("M1-direction", "犀牛機甲 1×1", ["P1-direction.png"], "大角在小尺寸也清楚；像玩具，不像動物",
     "Subject: a friendly rhinoceros-themed walking robot in enamel red (#c23a2e, #f4704a) with ivory belly plates and "
     "steel-grey joints. One big blunt ivory horn on the front, broad shoulders, round oversized fists, two simple round "
     "eyes, a round empty glass window in the middle of the chest.", MECH_POSE.format(size=SMALL), "#00ff00 green"),
    ("M2-direction", "隼機甲 1×1", ["M1-direction.png"], "和犀牛一樣大；折翼是獨立部件",
     "Subject: a friendly falcon-themed walking robot in teal enamel (#1f8ea0, #66d6d2) with ivory trim and steel-grey "
     "joints. A helmet head with a short hooked beak, two folded wing panels standing up clear behind the back, thin legs "
     "with big three-toed feet, two simple round eyes, a round empty glass window in the middle of the chest.",
     MECH_POSE.format(size=SMALL), "#ff00ff magenta"),
    ("M3-direction", "陸龜機甲 1×1", ["M1-direction.png"], "圓殼剪影；殼頂艙蓋看得出能打開",
     "Subject: a friendly tortoise-themed walking robot in amber enamel (#d8941e, #ffd052) with ivory trim and steel-grey "
     "joints. A high round dome shell with a clearly outlined hatch on top, a small blunt head, four fingers on stubby "
     "hands, very thick short legs, two simple round eyes, a round empty glass window in the middle of the chest.",
     MECH_POSE.format(size=SMALL), "#00ff00 green"),
    ("M4-direction", "泰坦（三台合體）3×3", ["M1-direction.png", "M2-direction.png", "M3-direction.png"],
     "看得出三台各自變成哪一部分；比例是橫的",
     "Subject: one giant robot made by joining the three attached robots. The red rhino robot forms the chest and both "
     "huge fists, with the ivory horn on the chest. The teal falcon robot forms the small beaked head and two wing panels "
     "behind the shoulders. The amber tortoise robot forms both heavy legs and a round dome shield on the back. Ivory trim "
     "and steel-grey joints hold them together, with a round empty glass window in the middle of the chest.",
     MECH_POSE.format(size=TITAN), "#ff00ff magenta"),
]


def main():
    L = ["# Mecha Squad 機甲小隊 — 第 0 批生圖單（造型定稿）", "",
         "2027-01-01 開單，交 Codex。由 `wp/apps/MechaSquad機甲小隊/design/write_mecha_batch0_sheet.py` 產生，"
         "**不要手改**（改腳本再重跑）。", "依據：[美術需求單](MECHASQUAD_美術需求單.md) §0–§3。", "",
         "## 1. 這批做什麼", "",
         f"- 共 **{len(ITEMS)} 張**：三位駕駛員、三台小機甲、一台合體泰坦。每項只生 1 張。",
         "- 用來定臉、服裝、比例和剪影。使用者點頭後才開第 1 批。", "",
         "## 2. ⭐ 要做成方便製作動態的形式", "",
         "之後每個動作都從這幾張往下畫逐格，所以造型圖本身就要能動：", "",
         "- 手臂和身體、兩腿之間要看得到底色；手肘、膝蓋微彎。",
         "- 圍巾、鬍子、圍裙、工具筒、角、折翼、艙蓋各自是清楚的一件，有自己的外框線。",
         "- 光從正上方來，機甲左右明暗對稱，之後可以直接鏡射。",
         "- 主體四周留空；不畫影子、光暈、火花和煙。",
         "- 機甲胸口的圓窗留空，能量光由程式加。", "",
         "## 3. 交件方式", "", f"- 存到 `{DROP}\\`，檔名照代號。",
         "- 交原始輸出：不去背、不裁切、不縮放、不修圖。不合格就整張重生，覆蓋同一個檔名。",
         "- **順序**：P1 → P2、P3；P1 → M1 → M2、M3 → M4。後面的圖要附前面的當參考。", "",
         "## 4. 清單", "", "| 代號 | 內容 | 附圖 | 收圖時特別看 |", "|---|---|---|---|"]
    for code, name, refs, look, *_ in ITEMS:
        L.append(f"| `{code}` | {name} | {'、'.join(f'`{r}`' for r in refs) or '無，第一張先生'} | {look} |")
    L += ["", "## 5. 提示詞（整段貼上，不要改寫）", ""]
    for i, (code, name, refs, _look, subject, pose, key) in enumerate(ITEMS, 1):
        hexa, word = key.split()
        match = ("Match the attached drawing exactly in outline thickness, shading, material and light direction, so they "
                 "clearly belong to the same game. Do not copy its face, clothes or shape.\n\n") if refs else ""
        if code == "M4-direction":
            match = ("The attached drawings are the three robots to combine. Keep their colours, materials, outline "
                     "thickness and key features recognisable.\n\n")
        L += [f"### 5-{i} {name}", "", f"**`{code}.png`**　附圖：{'、'.join(f'`{r}`' for r in refs) or '無'}", "",
              "```text", f"{STYLE}\n\n{match}{subject}\n\n{pose}\n\nBackground: one flat pure {word} {hexa} everywhere, edge "
              f"to edge, no gradient and no noise. Do not use that {word} anywhere in the subject.", "```", ""]
    out = PROP / "MECHASQUAD_第0批生圖單.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("wrote", out, len(ITEMS))


if __name__ == "__main__":
    main()
