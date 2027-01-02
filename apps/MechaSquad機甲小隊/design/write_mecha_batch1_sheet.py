"""Writes proposals/MechaSquad機甲小隊/MECHASQUAD_第1批生圖單.md (batch 1: eight style samples, still drawings).

    python design/write_mecha_batch1_sheet.py

Every small sprite uses 20 px blocks, the same size as batch0/ref_M1-pixelsize.png, so one reference fits all of them.
"""
import importlib.util
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sheet", HERE / "write_mecha_batch0_sheet.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

STYLE_REF, PIXEL_REF = "batch0/M1-direction.png", "batch0/ref_M1-pixelsize.png"
GREEN, MAGENTA = "green #00ff00", "magenta #ff00ff"
MATCH = ("Two drawings are attached. `M1-direction.png` shows the material, outline and light to match. "
         "`ref_M1-pixelsize.png` shows only how BIG the pixels must be: every art pixel is one 20x20 square block. Do not "
         "draw that robot.")
SMALL = ("Canvas 1254x1254. The object is a small sprite, at most {w} art pixels wide and {h} tall, and every art pixel is a "
         "20x20 screen pixel block on one grid. One object only, centred, with empty background of at least 16% of the "
         "canvas on every side. No detail smaller than 2x2 art pixels, except the outline and highlights. At most four bolts. "
         "No card, no plate and no frame behind it.")
TILE = ("Canvas 1792x1024. The object is a sprite that fills one reel cell, {w} art pixels wide and {h} tall, and every art "
        "pixel is a 20x20 screen pixel block on one grid. One object only, centred, straight-on, background visible all "
        "around it. No detail smaller than 2x2 art pixels, except the outline and highlights.")


def key(k):
    word, hexa = k.split()
    return (f"Background: one flat pure {word} {hexa} everywhere, edge to edge, no gradient and no noise. Do not use that "
            f"{word} anywhere in the subject.")


def sprite(body, size, k):
    return "\n\n".join([S.STYLE, MATCH, body, size, key(k)])


SCENE_STYLE = ("1970s die-cast toy robot charm in 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every "
               "pixel the same size, limited palette of about 32 colours, dark ink outline, 3-4 flat shading steps per "
               "material, enamel paint and chunky bolts, big rounded readable shapes, no anti-aliasing, no blur, no glow, no "
               "smooth gradients. Original scene, not based on any existing film, game, toy or brand. No text, no letters, no "
               "numbers, no logos, no sparkles, no particles.")

ITEMS = [
    ("S1-H1", "H1 王牌頭盔", "42×42", "面罩和盔體是兩件，轉軸看得到", sprite(
        "Object: a pilot ace's flight helmet, three-quarter view facing slightly RIGHT. A big round ivory enamel shell "
        "(#e6dcc0, #fff8e4) with one thick amber stripe (#d8941e) over the top, a wide smoky teal visor (#1f8ea0) pulled "
        "down, one large round steel hinge on the side that the visor swings on, and a short brown chin strap hanging free "
        "below. The visor, hinge, shell and strap are separate shapes, because the visor will snap open.",
        SMALL.format(w=42, h=42), GREEN)),
    ("S1-L2", "L2 彈簧", "42×42", "圈數少、圈和圈之間看得到底色；明顯比 H1 低調", sprite(
        "Object: one fat steel coil spring standing upright and leaning slightly to the RIGHT, in steel grey only (#474c58, "
        "#7d8594, #bcc4cc), with a flat round end cap at the top and at the bottom. Exactly four thick coils, each wire 4 art "
        "pixels thick, with the background visible through the gaps between coils, because it will squash and stretch. Plain "
        "and quiet: this is a low-value symbol.", SMALL.format(w=34, h=42), GREEN)),
    ("S1-S", "S 出擊按鈕", "42×42", "透明蓋、按鈕、底座是三件；紅按鈕一眼看得到", sprite(
        "Object: a big launch button under a flip-up safety cover, three-quarter view from slightly above. A chunky square "
        "base with wide warning stripes in orange (#ff8426) and dark ink, one huge round domed red button (#c23a2e, #f4704a) "
        "about 20 art pixels wide, and a clear box cover hinged at the back, open about 45 degrees, drawn as a steel "
        "edge frame with one flat pale blue corner highlight so the button stays fully visible. Base, button, cover and hinge "
        "are separate shapes, because the cover flips and the button is pressed.", SMALL.format(w=42, h=42), GREEN)),
    ("S1-CORE", "CORE 能量核心", "64×42", "洋紅只用在這裡；環是完整的一圈；上下座各自獨立", sprite(
        "Object: an energy core capsule lying on its side. In the middle a round ball of solid energy drawn as three flat "
        "rings of magenta-pink (#6a1a5c outside, #d0389c, #ff94d4 in the centre) with a small white highlight. Around it a "
        "clear glass capsule shown only by its outline and one pale highlight strip, one thick tilted steel ring that circles "
        "the capsule, and a chunky steel cap at the left end and at the right end. Ball, glass, ring and caps are separate "
        "shapes: the ring will spin and the ball will be pulled out. The light is solid colour, with no halo around the object.",
        TILE.format(w=60, h=38), GREEN)),
    ("S1-W", "W 機甲腳印（Wild）", "64×42", "整格鋼板；腳印夠大，是單純的色塊", sprite(
        "Object: a heavy steel floor plate that a robot has just stepped on, seen straight from above, a rectangle with "
        "slightly rounded corners and one bolt in each corner. The plate is mid steel grey with a thick lighter rim. In the "
        "middle one big robot footprint, 34 art pixels wide and 28 tall, pressed into the metal: a wide rounded sole with "
        "three simple tread bars, toes to the RIGHT, filled with flat enamel red (#c23a2e) and a bright edge (#f4704a). Four "
        "short thick dent lines around it. The footprint fill is one clean shape on its own, because the program recolours it.",
        TILE.format(w=64, h=42), GREEN)),
    ("S1-frame", "盤框左上角", "96×96", "邊條粗細一致、花紋可以重複接", "\n\n".join([
        S.STYLE, "The attached drawing shows the material, outline and light to match. Do not draw that robot.",
        "Object: the TOP-LEFT corner of a rectangular game board frame built as a robot maintenance rig, straight-on front "
        "view. A square corner block 24x24 art pixels with one huge hexagonal steel bolt sits in the top-left corner of the "
        "canvas. From it one straight horizontal bar runs along the top to the RIGHT edge of the canvas, and one straight "
        "vertical bar runs down the left side to the BOTTOM edge. Both bars are exactly 14 art pixels thick: grey-green "
        "painted steel (#3d5654, #67827a) with a thin ivory line along the inner edge. The horizontal bar has one plain round "
        "rivet every 16 art pixels. The vertical bar is a lift rail with one dark square notch every 16 art pixels. Both "
        "patterns repeat exactly so a short piece can be tiled.",
        "Canvas 1254x1254, drawn on a 96x96 pixel grid, every art pixel one crisp square block of the same size (13 screen "
        "pixels). Everything below and to the right of the two bars is empty background.", key(MAGENTA)])),
    ("S1-bg-main", "主遊戲背景底圖：清晨的海邊機庫", "512×300", "中央低細節；兩側有特徵；會動的物件要留空", "\n\n".join([
        SCENE_STYLE,
        "Scene: the inside of a giant robot hangar by the sea at dawn, looking straight at the back wall. Nobody in it and no "
        "robots.\n"
        "- The game board will cover the middle 56% of the width, so draw nothing important there: only a calm, flat grey-green "
        "hangar wall (#26383a, #3d5654) with a few large panel lines, low contrast.\n"
        "- LEFT side, outside the board: a tall tool wall with five or six oversized simple tools on hooks and a workbench "
        "below, and a steel support column with an empty bracket near the top where a crane will be added later.\n"
        "- RIGHT side, outside the board: a huge open hangar door showing a calm sea, a low sun near the horizon and a peach to "
        "pale blue dawn sky in flat bands. Above the door, one empty round hole in the wall with a dark inside, where a fan "
        "will be added later, and one empty lamp bracket.\n"
        "- Floor: plain concrete with a wide amber and dark hazard stripe along the front edge, only at the far left and far "
        "right.\n"
        "The side areas are warmer and brighter than the middle. Nothing in the scene is magenta or pink.",
        "Do not draw any crane, fan, warning lamp, bird or boat. They move, so they are delivered separately. Paint the wall "
        "and sky completely where they will go.",
        "Canvas 1792x1024, drawn on a 512x300 pixel grid, every art pixel one crisp square block of the same size (3.5 screen "
        "pixels). The scene fills the whole canvas, no key colour. Dithering is allowed in the sky only."])),
    ("S1-bg-parts", "主遊戲背景的可動物件", "各自標在提示詞裡", "4 件分開不相碰；每件完整、沒有被裁", "\n\n".join([
        SCENE_STYLE,
        "The attached drawing is the hangar these objects belong to. Match its pixel size, outline, colours and light exactly.",
        "Draw four separate objects with wide empty gaps between them, none touching another or the canvas edge:\n"
        "1. Left half, top: a crane arm seen from the side, a thick amber beam about 90 art pixels long with a steel pivot "
        "disc at its left end.\n"
        "2. Left half, below the arm and not connected to it: a hanging steel chain about 60 art pixels long with a big round "
        "hook at the bottom, straight down.\n"
        "3. Right half, top: one round ventilation fan rotor seen straight from the front, about 44 art pixels wide, four "
        "identical fat blades around a centre hub, no housing.\n"
        "4. Right half, below the fan: one warning lamp, a round orange glass dome on a steel base, about 20 art pixels wide, "
        "switched off.\n"
        "Every object is drawn complete, because each one rotates or swings by itself.",
        "Canvas 1792x1024 on the same 512x300 pixel grid (3.5 screen pixels per art pixel).", key(GREEN)])),
]
REFS = {c: [STYLE_REF, PIXEL_REF] for c in ("S1-H1", "S1-L2", "S1-S", "S1-CORE", "S1-W")}
REFS.update({"S1-frame": [STYLE_REF], "S1-bg-main": [], "S1-bg-parts": ["batch1/S1-bg-main.png"]})


def main():
    drop = S.DROP.replace("batch0", "batch1")
    refs = lambda c: "、".join(f"`{r}`" for r in REFS[c]) or "無"  # noqa: E731
    L = ["# Mecha Squad 機甲小隊 — 第 1 批生圖單（風格樣張）", "",
         "2027-01-01 開單，交 Codex。由 `wp/apps/MechaSquad機甲小隊/design/write_mecha_batch1_sheet.py` 產生，**不要手改**。",
         "依據：[美術需求單](MECHASQUAD_美術需求單.md) §0、§1、§4、§5。造型已由使用者確認。", "",
         "## 1. 這批做什麼", "",
         f"- 共 **{len(ITEMS)} 張**，每項 1 張，全部是靜止圖。",
         "- 可以和[第 0 批補畫單](MECHASQUAD_第0批補畫單.md)同時做，互不相依。",
         "- 2×2 犀牛樣張不用另畫，直接用第 0 批的 `M1-direction`。",
         "- 收圖後 Claude 拼成 1920×1080 的真盤面給使用者看，點頭後鎖色票，再把其餘的圖和中間格一次開齊。", "",
         "## 2. ⭐ 要做成方便製作動態的形式", "",
         "- 會動的部件是獨立的一件，有自己的外框線：面罩、彈簧圈、按鈕蓋、能量環、吊臂、風扇。",
         "- 主體輪廓外留動作空間，不碰畫布邊。底卡由程式畫，圖裡不要有卡片。",
         "- 背景拿掉會動的物件，那個位置的牆面和天空要畫完整；物件另外一張交。",
         "- 光從正上方來。不畫影子、光暈、火花和煙。",
         "- **像素要夠大**：第 0 批的小機甲畫得太細，縮到一格就糊掉。這次小圖一律每點 20×20 px。", "",
         "## 3. 交件方式", "", f"- 存到 `{drop}\\`，檔名照代號。",
         "- 附圖路徑從 `E:\\stake\\wp\\apps\\MechaSquad機甲小隊\\design\\source\\mecha-squad\\` 算起。",
         "- 交原始輸出：不去背、不裁切、不縮放、不修圖。不合格就整張重生，覆蓋同一個檔名。",
         "- **順序**：`S1-bg-main` 先做，再做 `S1-bg-parts`。其他可以同時做。", "",
         "## 4. 清單", "", "| 代號 | 項目 | 縮到（點） | 附圖 | 收圖時特別看 |", "|---|---|---|---|---|"]
    for c, name, size, look, _ in ITEMS:
        L.append(f"| `{c}` | {name} | {size} | {refs(c)} | {look} |")
    L += ["", "## 5. 提示詞（整段貼上，不要改寫）", ""]
    for i, (c, name, _s, _l, prompt) in enumerate(ITEMS, 1):
        L += [f"### 5-{i} {name}", "", f"**`{c}.png`**　附圖：{refs(c)}", "", "```text", prompt, "```", ""]
    root = HERE / "source" / "mecha-squad"
    for c in REFS:
        for r in REFS[c]:
            assert r.startswith("batch1/") or (root / r).exists(), r
    out = S.PROP / "MECHASQUAD_第1批生圖單.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("wrote", out, len(ITEMS))


if __name__ == "__main__":
    main()
