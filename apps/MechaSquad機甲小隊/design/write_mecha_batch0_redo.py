"""Batch 0 redo: the three 1x1 mechs drawn at their real pixel count, and the titan with its horn clear of the beak.
Writes the sheet and the pixel-size references (the first drawings reduced to one cell, every art pixel a 20 px block).

    python design/write_mecha_batch0_redo.py
"""
import importlib.util
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "cels")]
spec = importlib.util.spec_from_file_location("sheet", HERE / "write_mecha_batch0_sheet.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
from mecha_batch0 import SRC, keyed, shrink  # noqa: E402

KEY = {"M1": ((0, 255, 0), "#00ff00 green"), "M2": ((255, 0, 255), "#ff00ff magenta"), "M3": ((0, 255, 0), "#00ff00 green")}


def background(key):
    hexa, word = key.split()
    return (f"Background: one flat pure {word} {hexa} everywhere, edge to edge, no gradient and no noise. Do not use that "
            f"{word} anywhere in the subject.")


SMALL = """{style}

Two drawings are attached. `{d}` is the character: keep its colours, materials and key features. `ref_{c}-pixelsize.png` shows only how BIG the pixels must be: every art pixel is one 20x20 square block. Do not copy how messy its face is; that is the problem this redraw solves.

Redraw this robot as a tiny sprite for one reel cell. It is exactly 50 art pixels wide and 38 art pixels tall, wider than it is tall, and every art pixel is a 20x20 screen pixel block on one grid. No detail may be smaller than 2x2 art pixels, except one-pixel outlines and eye highlights.

Simplify hard, like a wind-up toy made of five shapes: one huge head, a short body, two fists, two feet.
- The head takes the top 60% of the height and is about 30 art pixels wide. There is no neck.
- Two round white eyes, each 6 art pixels wide with a 3-pixel dark pupil and a one-pixel outline, looking slightly RIGHT. The eyes are the brightest thing in the drawing.
- The chest window is small, 8 art pixels wide, low on the belly, a plain empty glass disc with a steel ring. It must be clearly smaller than the face.
- At most three bolts on the whole robot. No panel lines on the head.
- Background is visible between each arm and the body and between the feet.

{face}

Pose: three-quarter front view facing slightly RIGHT, standing still on both feet. No pilot visible. No markings on one side only, because the drawing will be mirrored.

Canvas 1254x1254, exactly one robot and nothing else, centred, nothing cropped, about 1000 screen pixels wide and 760 screen pixels tall.

{bg}"""

DIR = {"M1": "M1-direction.png", "M2": "M2-direction.png", "M3": "M3-direction-v2.png"}
FACE = {
    "M1": ("犀牛機甲 1×1", "一隻大角、兩隻眼睛，一眼看得出犀牛",
           "Rhino features: one thick ivory horn on the snout, 9 art pixels wide and 12 tall, pointing up and to the right, fully "
           "clear of both eyes and standing out past the head outline. Two small round ears. Red head, a lighter ivory muzzle."),
    "M2": ("隼機甲 1×1", "喙伸出臉外；翅片和臉之間看得到底色",
           "Falcon features: a solid teal helmet head, an ivory face patch only around the eyes, and one AMBER hooked beak "
           "(#d8941e), 9 art pixels wide, sticking out past the head outline on the right. Two short teal wing panels with an "
           "ivory edge stand up behind the shoulders, lower than the top of the head, with background visible between the wings "
           "and the head. Feet are two simple three-toed shapes."),
    "M3": ("陸龜機甲 1×1", "頭和殼用不同顏色分開",
           "Tortoise features: the big dome shell rises behind the head in dark amber (#a8661a) with only three large plates and an "
           "ivory hatch ring on top, 12 art pixels wide. The blunt head is IVORY, not amber, so the face stands out from the shell, "
           "with a simple closed smile. The head is centred over the body and sits firmly in a complete ivory collar ring on top of the body, never floating on the "
           "shell. The shell shows clearly above and on both sides of it."),
}

TITAN = """The attached drawing is the robot to edit. Keep everything exactly the same: pixel size, outline, colours, pose, head, wings, shell, arms, legs, chest window, framing and background.

Change only the ivory horn on the chest. Now its tip touches the beak and looks like a beard. Make it about half as long and a little thicker, mounted on the red chest plate to the right of the chest window, pointing up and out to the RIGHT. Its tip stops below the ivory collar, so a clear band of red metal at least 8 art pixels high shows between the horn and the beak. Give it a round steel base with its own outline, because the horn moves on its own in the animation. Paint the red chest plate in full where the old horn used to be.

Keep the canvas at 1254x1254, one robot only, nothing cropped. No text, no glow, no particles, no ground shadow.

""" + background("#ff00ff magenta")


TORTOISE = """The attached drawing is the robot to edit. Keep everything exactly the same: pixel size, outline, colours, arms, fists, legs, chest window, shell hatch, framing and background.

Change only the head and how it joins the body. Now the head has no neck, sits too far to the right and looks pasted onto the shell.
- Move the head to the centre line of the body, directly above the chest window, still turned slightly to the RIGHT.
- Draw a short thick neck of two steel-grey rings (#8d98a3) that comes out of the body, with its own outline. The head sits on this neck and overlaps its top ring.
- Draw one complete ivory collar around the base of the neck, left and right halves equal, resting on top of the body. The neck comes out of the middle of the collar.
- The head stays small and blunt with the same friendly face, but the whole face and forehead are IVORY with only an amber brow plate on top, so it stands out from the amber shell.
- The shell plates directly behind the head and neck are one step darker amber (#a8661a), so the head clearly reads as being in front of the shell.
- Paint the shell in full where the old head used to be.

The neck, head, collar and shell are separate parts, because the head will pull into the collar and turn in the animation.

Keep the canvas at 1254x1254, one robot only, nothing cropped. No text, no glow, no particles, no ground shadow.

""" + background("#00ff00 green")


def main():
    for c, (rgb, _) in KEY.items():
        im = shrink(keyed(SRC / f"{c}-direction.png"), (54, 38))
        im = im.resize((im.width * 20, im.height * 20), 0)
        ref = Image.new("RGB", (1254, 1254), rgb)
        ref.paste(im, ((1254 - im.width) // 2, (1254 - im.height) // 2), im)
        ref.save(SRC / f"ref_{c}-pixelsize.png")
    L = ["# Mecha Squad 機甲小隊 — 第 0 批補畫單（5 張）", "",
         "2027-01-01 開單，交 Codex。由 `wp/apps/MechaSquad機甲小隊/design/write_mecha_batch0_redo.py` 產生，**不要手改**。",
         "**使用者 2027-01-01 已確認造型，可以開工。**", "", "## 1. 為什麼補畫", "",
         "- **M1–M3**：原圖好看，但細節比一格能放的多 2–3 倍，縮到 46×38 點後眼睛、喙和龜頭都糊在一起。"
         "原圖**留著當 2×2 中型機甲的造型**，這裡只補畫 1×1 小型版。",
         "- **M4**：胸前的角頂到喙，看起來像鬍子，而且角和頭之後要各自動。只改這支角。",
         "- **M3 的頭沒接好**（使用者指出）：沒有脖子、偏到右邊、領口只有左半截，又和殼同色，像貼上去的。2×2 造型要先改好。",
         "- P1–P3 不用重畫。", "", "## 2. ⭐ 要做成方便製作動態的形式", "",
         "- 頭、拳頭、腳、角、喙、翅片、殼蓋都是獨立的一塊，有自己的外框線。",
         "- 手臂和身體、兩腳之間看得到底色。", "- 光從正上方來，左右明暗對稱，之後直接鏡射。",
         "- 不畫影子、光暈、火花和煙。", "", "## 3. 交件方式", "", f"- 存到 `{S.DROP}\\`。**不要覆蓋原來的檔案**，用下面的新檔名。",
         "- 交原始輸出：不去背、不裁切、不縮放、不修圖。每項 1 張，不合格就整張重生。", "- **順序**：`M3-direction-v2` 先做，再做 `M3-small`。其他三張互不相依，可以同時做。", "",
         "## 4. 清單", "", "| 新檔名 | 內容 | 附圖（都在同一個資料夾） | 收圖時特別看 |", "|---|---|---|---|"]
    L.append("| `M3-direction-v2.png` | 陸龜機甲 2×2 | `M3-direction.png` | 頭在身體正中、坐在脖子上；領口是完整一圈 |")
    for c, (name, look, _f) in FACE.items():
        L.append(f"| `{c}-small.png` | {name} | `{DIR[c]}`、`ref_{c}-pixelsize.png` | {look} |")
    L.append("| `M4-direction-v2.png` | 泰坦 3×3 | `M4-direction.png` | 角和喙之間有一段紅色；其他地方沒變 |")
    L += ["", "## 5. 提示詞（整段貼上，不要改寫）", ""]
    for i, (c, (name, _l, face)) in enumerate(FACE.items(), 1):
        L += [f"### 5-{i} {name}", "", f"**`{c}-small.png`**　附圖：`{DIR[c]}`、`ref_{c}-pixelsize.png`", "", "```text",
              SMALL.format(style=S.STYLE, c=c, d=DIR[c], face=face, bg=background(KEY[c][1])), "```", ""]
    L += ["### 5-4 陸龜機甲 2×2（先做）", "", "**`M3-direction-v2.png`**　附圖：`M3-direction.png`（編輯這張圖）", "", "```text",
          TORTOISE, "```", "", "### 5-5 泰坦", "", "**`M4-direction-v2.png`**　附圖：`M4-direction.png`（編輯這張圖）", "", "```text", TITAN, "```", ""]
    out = S.PROP / "MECHASQUAD_第0批補畫單.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
