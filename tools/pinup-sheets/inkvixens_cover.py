"""Writes the INK VIXENS cover request sheet. usage: python inkvixens_cover.py"""
from pathlib import Path
import inkvixens_data as D
DEST = Path(__file__).resolve().parents[3] / "proposals" / D.FOLDER / "INKVIXENS_封面需求單.md"
STYLE = """High-end mobile game key art, semi-realistic anime style, clean fine line art, soft cel shading with smooth airbrushed gradients. Warm white lamp key light from the upper front-left, thin teal rim light from the back-right. Very attractive adult women with mature faces and adult proportions, about 7.5 heads tall, glamorous confident pin-up poster mood, hands with five fingers never cover the face. Bold swimwear-level outfits with coverage at least as full as the attached sheets, opaque materials, no nudity, no see-through fabric, no suggestive act. Tattoos are flat ink on skin, the same motifs in the same places as on the attached sheets, no letters, no numbers, no religious or gang symbols, no skulls. No pink or purple neon. No text, no logo, no watermark."""
POSE = "Both stand side by side in front view, facing the viewer. Sable at the left, her serpent torso tattoo clearly visible, the tattoo machine held up at the outer side; Ruby at the right, chest up, the small glass ink pot held out on her palm at the outer side. Shoulders close but a clear gap between them, no overlapping limbs, legs apart. Both complete from hair to boots. Transparent background."
KEEP = "Use the attached characters and the attached background; keep faces, hair, tattoos and outfits exactly. Recompose for this format: "
END = " Bright overall exposure, both faces large enough to read at 150 pixels, hair fully inside the picture."
FORMATS = [("square", "方形封面底圖", "1254×1254", "both women from the thighs up, shoulder to shoulder, Sable's serpent torso tattoo and Ruby's colored sleeve both clearly visible, two broad ribbons of teal and coral ink curling behind them. Leave the upper fifth calm for a logo."),
           ("portrait", "直式封面底圖", "1024×1536", "Sable large in the foreground from the knees up facing the viewer with her serpent torso tattoo as the main attraction, Ruby behind her shoulder holding up the ink pot, teal and coral ink flowing in the air past them. Leave the upper quarter calm for a logo."),
           ("landscape", "16:9 橫式封面底圖", "1920×1080", "both women from the hips up in the right two thirds, the glowing aquarium and light-table opening to the left. Leave the left third calm for a logo.")]
items, out = [], []
def item(name, title, size, prompt, refs=()):
    style = STYLE.replace("Bold swimwear-level outfits with coverage at least as full as the attached sheets", "Stylish fitted outfits that cover more than the attached sheets") if "_safe" in name else STYLE
    items.append(name)
    out.append(f"#### `{name}.png` — {title}\n\n{size}" + (f"　附圖：{'、'.join(refs)}" if refs else "") + f"\n\n```\n{style}\n\n{prompt}\n```\n")
A = ["`IV-A-sable.png`", "`IV-A-ruby-v2.png`"]
out.append(f"""# INK VIXENS：封面需求單（交 Codex）

{D.DATE} 開單，共 **10 張**，一次交齊，每項一張，不做 a/b/c 候選。**等美術單 A 段兩張人物經使用者定稿後才開始**，只有獨立背景可以先做。由 `wp/tools/pinup-sheets/inkvixens_cover.py` 產生。

## 0. 規則

- 封面以吸引力和縮圖辨識度為先：**性感、刺青、兩個人的對比**，三件事在 150 px 寬也要看得出來。長相、髮型、刺青要跟定稿一致。
- **背景不能太暗**。刺青店很容易畫成一片黑，要留足夠中間調，用青綠水光和珊瑚暖光跟 Stake 深藍色大廳分開。
- 標準版是定稿服裝，布料不能比定稿更少。保守版換成包覆較多的服裝，給不收性感素材的營運商，也當退件備案。
- 封面底圖都不含文字，Logo 由 Claude 疊上。
- 主色：轉印青綠 `#6fe0cf`、珊瑚紅 `#ff8c7a`、舊黃銅 `#d0952f`、米白 `#f4e6d2`。
- 不要出現：{D.BANS}也不要小星星粒子、硬邊光環、賭場籌碼。
- 中間檔放 `D:\\AI-work\\temp\\inkvixens\\cover\\`。成品放 `wp/apps/InkVixens刺青姐妹/封面圖/`，生成提示一起存成 `InkVixens_封面生成提示_v1.md`。

---

## A. 共用拆件（2 張）
""")
BG = "InkVixens_cover_background_v1"
item(BG, "獨立背景（可先做）", "1920×1080", "A glamorous old tattoo studio as a poster stage: a large luminous teal aquarium with two koi carp at the far left, cabinets of glowing coral, amber and teal ink bottles at the far right, warm golden lamp light between them, broad soft ribbons of teal and coral ink drifting like smoke in the air near the edges. Bright mid-tones everywhere, no large black areas. Empty stage, no people. The centre is calm and low in detail so characters and a title can sit on it. Must stay readable and bright at thumbnail size.")
item("InkVixens_character_ruby_v1", "Ruby 封面單人", "1024×1536 透明", "Keep the face, hair, body, tattoos and outfit of the attached character sheet exactly. One woman only, Ruby, a new upright poster pose with the curls and apron ties lifted by a breeze, full body inside the canvas, the ink pot fully visible. Transparent background.", A[1:])
out.append("Sable 的單人去背圖直接用定稿 `IV-A-sable.png`。Logo 用美術單的 `IV-G-logo.png`。這兩項不另生。\n")
SAFE = "Keep the faces and hair of the attached character sheets. Change only the outfits. Sable: " + D.CHARS[0]["safe"].removeprefix("Outfit: ").replace("\n", " ") + " Ruby: " + D.CHARS[1]["safe"].removeprefix("Outfit: ").replace("\n", " ") + " "
for head, suffix, prompt in (("## B. 標準版（4 張）\n", "", "Keep the face, hair, body, tattoos and outfit of the attached character sheets exactly. " + POSE), ("## C. 保守版（4 張）\n", "_safe", SAFE + POSE.replace("her serpent torso tattoo clearly visible", "her floral half sleeve clearly visible"))):
    out.append(head)
    duo = f"InkVixens_character_duo{suffix}_v1"
    item(duo, "雙人去背", "1536×1024 透明", prompt, A)
    for key, title, size, text in FORMATS:
        if suffix: text = text.replace("serpent torso tattoo", "floral half sleeve")
        item(f"InkVixens_tile_{key}{suffix}_base_v1", title, size, KEEP + text + END, [f"本單 `{duo}.png`", f"`{BG}.png`"])
out.append("""## D. 主要獎圖（不另生）

H1–H4、兩款 Wild、Scatter 用美術單 E 段交件，由 Claude 複製到 `封面圖/主要獎圖/`。

## 驗收

Claude 收圖後會核對尺寸、檔名與透明度，疊上 Logo 輸出三種比例（保守版檔名加 `_safe`），再縮到 150 px 寬檢查 Logo、兩張臉、刺青和亮度，並看手指、刺青位置與兩版是否同一個人。

16:9 尺寸 1920×1080 沿用先前款式，官方規格頁需登入，尚未確認。上傳時 Logo 標 `brand`，其餘標 `asset`。
""")
assert len(items) == len(set(items)) == 10
DEST.write_text("\n".join(out), encoding="utf-8", newline="\n"); print(DEST, len(items))
