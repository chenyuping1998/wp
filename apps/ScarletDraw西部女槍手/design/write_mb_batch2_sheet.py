"""Writes proposals/ScarletDraw西部女槍手/MIDNIGHT_第2批分層生圖單.md.

Batch 2 = the motion layers of the two approved illustrations (batch 1, 2026-12-20).
Layer names follow wp/tools/mascot-rig/template.json (leg_l, leg_r, pelvis, neck, torso,
arm_l, arm_r, head; L/R = the SCREEN's left/right) plus this game's extras (hair, bust,
props, face patches). Edit this script and re-run; do not hand-edit the sheet.
"""
from pathlib import Path

OUT = Path(r"E:/stake/proposals/ScarletDraw西部女槍手/MIDNIGHT_第2批分層生圖單.md")
DIR = r"E:\stake\proposals\ScarletDraw西部女槍手\cels\batch2"

COMMON = (
    "Use the attached approved illustration as the exact reference. Output one 1024x1536 PNG with a "
    "transparent background. The part stays at exactly the same position, size, angle, colours and lighting "
    "as in the reference, so that stacking all the layers rebuilds the illustration. Draw ONLY the part "
    "described above; everything else is fully transparent (no background, no shadow, no glow halo outside "
    "the part). Wherever other parts covered this part in the reference, paint the hidden area completely "
    "and naturally so the part is whole on its own. Same rendering style, no new details, no text."
)

# (code, title, what to draw, hidden-area note shown in Chinese, prompt body)
SCARLETT = [
    ("hair_back", "後髮整片", "背後整片長捲髮（不含頭頂髮帽、側編髮、臉旁髮束）",
     "被背、手臂、頭擋住的頭髮要接著畫完；髮根往上多畫進頭的後面",
     "Part: only the big mass of long wavy plum-black hair that hangs down her back, from behind the head to the "
     "hair ends. Do not include the hair on top of the head, the thin gold-ringed braid or the locks beside the "
     "face. Continue the hair behind her back, shoulders and arm so it is one unbroken mass, and extend the roots "
     "up behind where the head is."),
    ("leg_l", "畫面左・整條腿", "畫面左邊那條腿：大腿到高跟鞋一整條（含大腿襪、蕾絲襪口、吊襪帶下段）",
     "大腿上端多畫約 40px 藏進泳褲；膝蓋不要畫圓頭",
     "Part: only the leg on the LEFT side of the picture, one continuous piece from the top of the thigh to the "
     "high-heeled shoe, with the sheer stocking, the lace stocking top and the lower part of the garter strap. "
     "Extend the top of the thigh about 40 pixels further up, under where the bikini bottoms are."),
    ("leg_r", "畫面右・整條腿", "畫面右邊那條腿（同上）",
     "被左腿擋住的部分要畫完；大腿上端多畫約 40px",
     "Part: only the leg on the RIGHT side of the picture, one continuous piece from the top of the thigh to the "
     "high-heeled shoe, with the sheer stocking, the lace stocking top and the lower part of the garter strap. "
     "Paint the parts hidden behind the other leg. Extend the top of the thigh about 40 pixels further up, under "
     "where the bikini bottoms are."),
    ("pelvis", "臀部（骨盆）", "臀部＋漆皮泳褲＋吊襪帶上段（之後做臀部晃動）",
     "上緣多畫約 40px 藏進馬甲下面；兩個腿根要畫滿；整個臀部圓弧完整",
     "Part: only the hips and the full round rear with the patent-leather bikini bottoms and the top part of the "
     "garter straps. Paint the complete round shape of both buttocks and fill both leg openings. Extend the top "
     "edge about 40 pixels up under where the corset is. This part will be animated on its own, so its outline "
     "must be whole and smooth."),
    ("torso", "軀幹", "背、腰、馬甲上衣與背後綁帶、看得到的胸側（不含手臂、臀部、脖子）",
     "被頭髮、手臂擋住的背和肩全部畫完；下緣多畫約 40px 蓋過臀部上緣",
     "Part: only the torso: bare upper back, shoulders, waist and the plum patent-leather corset top with the "
     "criss-cross back lacing and gold eyelets, including the visible side of the chest. No arms, no hips, no "
     "neck, no hair. Paint the back and shoulders that the hair and arms covered. Let the bottom edge of the "
     "corset continue about 40 pixels down over the top of the hips."),
    ("neck", "脖子＋蕾絲頸圈", "脖子和高領蕾絲頸圈",
     "上端伸進頭裡，下端藏進肩膀後面",
     "Part: only the neck with the high black lace collar. Extend the top of the neck up into where the head "
     "is, and the bottom down behind the shoulders."),
    ("arm_r", "畫面右・整條手臂（扶腰）", "畫面右邊扶在腰上的手臂：肩到手一整條，含蕾絲長手套",
     "原圖大半被頭髮蓋住的那隻手要完整畫出五指；肩膀頂端畫成圓弧",
     "Part: only the arm on the RIGHT side of the picture, the one resting on her hip, one continuous piece from "
     "the shoulder to the fingertips in the black lace opera glove. In the reference the hand is mostly hidden "
     "by hair: paint the whole gloved hand with five fingers resting on the hip. Make the top of the shoulder a "
     "smooth round cap. Keep the elbow bent exactly as in the reference."),
    ("head", "頭（含頭頂頭髮）", "回頭的臉、耳朵、耳環、頭頂貼頭皮的頭髮（不含長髮、編髮、臉旁髮束）",
     "下巴下面多畫一點蓋住脖子上端",
     "Part: only the head turned back over the shoulder: the face, ear, earring and the hair lying close on top "
     "of the skull. Not the long hair mass, not the braid, not the loose locks beside the face. Paint a little "
     "extra below the jaw so it covers the top of the neck."),
    ("hair_side", "側編髮", "細編髮＋小金環一整條",
     "髮根多畫進頭髮裡；被擋住的段落畫完",
     "Part: only the thin braid threaded with small antique-gold rings, as one continuous piece from its root to "
     "its end. Extend the root a little into the hair, and paint any section that was hidden."),
    ("hair_front", "臉旁髮束", "臉旁和額前垂下的捲髮束",
     "髮根多畫進頭頂；不要畫到臉",
     "Part: only the loose wavy locks that fall beside the face and over the forehead, nothing else. Extend the "
     "roots a little up into the top of the head."),
    ("arm_l", "畫面左・整條手臂（拿花）", "畫面左邊舉著花的手臂：肩到手一整條，含蕾絲手套、金手環（不含花）",
     "握花的手指完整畫出；肩膀頂端畫成圓弧",
     "Part: only the arm on the LEFT side of the picture, the raised one, one continuous piece from the shoulder "
     "to the fingertips in the black lace opera glove, with the antique-gold vine bracelet. Do not draw the "
     "flower: paint the gloved fingers in the same grip, complete where the stem used to cover them. Make the top "
     "of the shoulder a smooth round cap."),
    ("flower", "夜花", "花本體＋花莖＋葉（不要光暈）",
     "被手指擋住的花莖畫完；光暈由遊戲加",
     "Part: only the night-blooming flower: the long slender white petals, the violet centre, the stem and the "
     "leaf. Paint the part of the stem hidden by the fingers. No glow halo and no sparkles around it (the game "
     "adds the glow)."),
    ("hipchain", "腰鏈＋小剪刀", "腰間金鏈和掛著的小園藝剪",
     "被手臂擋住的鏈段畫完",
     "Part: only the thin gold hip chain and the tiny gardening shears hanging from it, complete where the arm "
     "covered it."),
    ("eyes_closed", "閉眼貼片", "只有閉上的眼睛（上眼皮、睫毛、眼影）",
     "跟原圖眼睛同位置同大小；用來眨眼",
     "Part: only her eyes CLOSED, drawn at exactly the position and size of the open eyes in the reference: "
     "closed lids with the lashes and eyeshadow, plus the skin around them so it covers the open eyes. Nothing "
     "else of the face."),
    ("mouth_smile", "笑嘴貼片", "只有開心張嘴露一點上排牙的嘴",
     "跟原圖嘴同位置；用來中獎表情",
     "Part: only her mouth in a delighted open smile showing a little of the upper teeth, deep plum lips, drawn "
     "at exactly the position of the mouth in the reference, with the skin around it so it covers the closed "
     "mouth. Nothing else of the face."),
]

DELILAH = [
    ("hair_back", "後髮整片", "身體後面的直長髮（不含瀏海、胸前垂下的髮束）",
     "被肩膀、身體擋住的頭髮畫完；髮根往上多畫進頭和帽子後面",
     "Part: only the long straight sage-grey-green hair hanging BEHIND her shoulders and back, from behind the "
     "head down to the hair ends. Not the fringe, not the long locks falling in front of the shoulders. Paint "
     "the hair that the body covered so it is one unbroken sheet, and extend the roots up behind the head."),
    ("pillar", "鐵柱", "鑄鐵柱整段（柱頭到柱座）",
     "被手臂、手、頭髮擋住的柱身與藤蔓浮雕畫完",
     "Part: only the black wrought-iron pillar segment with the leaf-scroll capital and the vine relief, from "
     "capital to base. Paint the parts hidden by her arm, hand and hair."),
    ("leg_l", "畫面左・整條腿", "畫面左邊那條腿：大腿到長靴一整條",
     "交叉時被另一條腿擋住的部分畫完；大腿上端多畫約 40px 藏進短褲",
     "Part: only the leg on the LEFT side of the picture, one continuous piece from the top of the thigh to the "
     "glossy over-the-knee boot and heel. The legs cross: paint every part of this leg that the other leg "
     "covers. Extend the top of the thigh about 40 pixels up, under where the shorts are."),
    ("leg_r", "畫面右・整條腿", "畫面右邊那條腿（同上）",
     "被另一條腿擋住的部分畫完；大腿上端多畫約 40px",
     "Part: only the leg on the RIGHT side of the picture, one continuous piece from the top of the thigh to the "
     "glossy over-the-knee boot and heel. The legs cross: paint every part of this leg that the other leg "
     "covers. Extend the top of the thigh about 40 pixels up, under where the shorts are."),
    ("pelvis", "骨盆＋短褲", "臀部、皮短褲、兩條皮帶與扣環（不含藥瓶）",
     "上緣多畫約 40px 藏進腰腹下面；腿根畫滿",
     "Part: only the hips with the dark leather shorts and the two belts with buckles. No potion vials. Fill "
     "both leg openings and extend the top edge about 40 pixels up under the bare midriff."),
    ("torso", "軀幹（不含胸部）", "肩膀、鎖骨、肋骨、腰腹、肚臍、馬甲短上衣下緣綁帶段；**胸部那塊不畫**",
     "胸部底下的身體（肋骨、上衣下段）畫完整，胸部晃動時才不會露洞；下緣多畫約 40px 蓋過短褲上緣",
     "Part: only the torso WITHOUT the bust: shoulders, collarbones, ribcage, the bare waist and midriff with the "
     "navel, and the lower laced band of the corset crop top. Leave out both breasts and the cups, and instead "
     "paint the chest and ribcage that lie underneath them, with the lower band of the top continuing across, so "
     "nothing is missing when the bust layer moves. Let the bottom edge continue about 40 pixels down over the "
     "top of the shorts."),
    ("bust", "胸部", "兩邊胸部＋馬甲罩杯＋蕾絲邊＋乳溝（之後做胸部晃動）",
     "邊緣比原圖外擴約 40px 疊在軀幹上；罩杯維持不透明",
     "Part: only the bust: both breasts in the opaque black satin half-cup corset cups with the black lace trim "
     "and the cleavage, the same size and shape as in the reference. Let the skin and fabric continue about 40 "
     "pixels beyond the outline where it meets the torso, so the edge can overlap. This part will be animated on "
     "its own, so its outline must be whole and smooth."),
    ("neck", "脖子", "脖子",
     "上端伸進頭裡，下端藏進肩膀後面；項鍊另外一層",
     "Part: only the neck, no necklaces. Extend the top up into where the head is and the bottom down behind the "
     "collarbones."),
    ("arm_r", "畫面右・整條手臂（垂下）", "畫面右邊垂下的手臂：肩到指尖一整條，含透膚長袖、蕾絲袖口、戒指",
     "被頭髮、柱子擋住的地方畫完；肩膀頂端畫成圓弧",
     "Part: only the arm on the RIGHT side of the picture, the one hanging down, one continuous piece from the "
     "shoulder to the fingertips with the sheer black sleeve, lace cuff and rings. Paint what the hair and pillar "
     "covered. Make the top of the shoulder a smooth round cap."),
    ("head", "頭（含頭頂頭髮）", "臉、頭頂貼頭皮的頭髮、鼻環（不含帽子、瀏海、長髮）",
     "被帽子擋住的頭頂畫完；下巴下面多畫一點",
     "Part: only the head: the face with the silver nose ring and the hair lying close on the skull. Not the hat, "
     "not the fringe, not the long hair. Paint the top of the head that the hat covered. Paint a little extra "
     "below the jaw so it covers the top of the neck."),
    ("hair_front", "瀏海＋胸前髮束", "齊瀏海和垂在肩前、胸前的兩條長髮束",
     "髮根多畫進頭頂",
     "Part: only the blunt hime-cut fringe and the two long locks that fall in front of the shoulders and chest, "
     "nothing else. Extend the roots a little up into the top of the head."),
    ("hat", "禮帽", "小禮帽＋黑羽毛＋綠玻璃花",
     "帽子底部畫完整（不要被頭髮切掉）",
     "Part: only the small tilted black top hat with the black feather and the green glass flower, complete, "
     "including the underside of the brim."),
    ("chains", "項鍊", "多層銀細鏈",
     "被頭髮擋住的鏈段畫完",
     "Part: only the layered thin silver chain necklaces, complete where the hair covered them."),
    ("arm_l", "畫面左・整條手臂（舉試管）", "畫面左邊舉起的手臂：肩到指尖一整條，含透膚長袖、戒指、指甲（不含試管）",
     "握試管的手指完整畫出；肩膀頂端畫成圓弧",
     "Part: only the arm on the LEFT side of the picture, the raised one, one continuous piece from the shoulder "
     "to the fingertips with the sheer black sleeve, lace cuff, rings and dark nails. Do not draw the test tube: "
     "keep the same grip and paint the fingers complete where the tube covered them. Make the top of the shoulder "
     "a smooth round cap."),
    ("tube", "試管", "試管與綠色藥水（不含煙）",
     "被手指擋住的管身畫完",
     "Part: only the slender glass test tube with the glowing green liquid, complete where the fingers covered "
     "it. No smoke."),
    ("smoke", "綠煙", "試管口冒出的綠煙",
     "只有煙",
     "Part: only the curling wisps of glowing green smoke rising from the mouth of the test tube."),
    ("vials", "腰間藥瓶", "掛在腰側的一串小藥瓶（綠、紫）＋掛環",
     "被手、皮帶擋住的地方畫完",
     "Part: only the cluster of small glass potion vials (green and violet) with their hanging ring at the hip, "
     "complete where the hand or belt covered them."),
    ("eyes_closed", "閉眼貼片", "只有閉上的眼睛",
     "跟原圖眼睛同位置同大小",
     "Part: only her eyes CLOSED, at exactly the position and size of the eyes in the reference: closed lids "
     "with lashes and eyeliner, plus the skin around them so it covers the open eyes. Nothing else."),
    ("mouth_smile", "壞笑貼片", "只有挑一邊嘴角的壞笑嘴",
     "跟原圖嘴同位置",
     "Part: only her mouth in a sly grin with one corner raised, dark violet-black lips, at exactly the position "
     "of the mouth in the reference, with the skin around it so it covers the original mouth. Nothing else."),
]


def section(who, cn, ref, rows, order_note):
    out = [f"## {cn}（參考圖 `{ref}`，共 {len(rows)} 張）\n", order_note, "",
           "| # | 檔名 | 只畫 | 被擋住的地方 |", "|---|---|---|---|"]
    for i, (code, title, what, hidden, _) in enumerate(rows, 1):
        out.append(f"| {i} | `M2-{who}-{code}.png` | {title}：{what} | {hidden} |")
    out.append("")
    for i, (code, title, _w, _h, body) in enumerate(rows, 1):
        out += [f"### {cn} {i}. {title} → `M2-{who}-{code}.png`", "",
                f"附上參考圖 `{ref}`，貼上：", "", "```", body, "", COMMON, "```", ""]
    return out


lines = [
    "# Scarlet Draw 午夜花開 — 第 2 批分層生圖單（交 Codex）", "",
    "由 `wp/apps/ScarletDraw西部女槍手/design/write_mb_batch2_sheet.py` 產生，**不要手改**（改腳本再重跑）。",
    "依據：[人物生圖需求單](MIDNIGHT_人物生圖需求單.md) §4–§5；第 1 批 12-20 使用者定稿。", "",
    "## 0. 這批做什麼", "",
    "- 把兩張定稿立繪拆成**做動作用的圖層**：頭髮分層（飄動）、胸部／臀部獨立（次級晃動）、手臂整條（彎曲）、道具和表情貼片。",
    "- 圖層名稱照正面綁骨模板（`wp/tools/mascot-rig`）：`leg_l`、`leg_r`、`pelvis`、`neck`、`torso`、`arm_l`、`arm_r`、`head`，再加本案的頭髮、胸部、道具、表情。",
    "- **L／R 是畫面的左右**，不是角色自己的左右。",
    "- 每張都要附上定稿立繪當參考圖（Codex 的圖片編輯），**每項 1 張**，交原始輸出、不修圖。",
    f"- 存放：`{DIR}\\`，檔名照下面每段標題。",
    "- 共用規則：1024×1536、透明背景、部件留在原位（疊起來就是原圖）、被擋住的地方要補畫完整、不加光暈和影子。",
    "- 位置有幾 px 偏差沒關係，Claude 收圖時會用特徵對位；**形狀、大小、光向不能變**。", "",
    "## 1. 收圖後 Claude 做的事", "",
    "1. 對位：每層跟定稿立繪比對，平移／微縮放對齊；疊回去跟原圖差異過大的單張重生。",
    "2. 接縫：關節兩邊、胸部／臀部跟軀幹的重疊區，用最大動作檢查會不會露縫。",
    "3. 標關節 `joints.json`、排疊圖順序 `layers.json`，跑 mascot-rig 建骨架。",
    "4. 動態試做：頭髮骨鏈＋物理、胸部／臀部彈簧跟隨、呼吸、換重心、眨眼、笑；通過才做全部動作。", "",
]
lines += section("scarlett", "薇絲珀", "M1-scarlett-main.png", SCARLETT,
                 "疊圖順序（後 → 前）：後髮 → 兩腿 → 臀部 → 軀幹 → 脖子 → 右臂（扶腰）→ 頭 → 側編髮 → 臉旁髮束 → 左臂（拿花）→ 花 → 腰鏈；閉眼、笑嘴是貼片，蓋在頭上。")
lines += section("delilah", "伊索德", "M1-delilah-main.png", DELILAH,
                 "疊圖順序（後 → 前）：後髮 → 鐵柱 → 兩腿 → 骨盆 → 軀幹 → 胸部 → 脖子 → 右臂（垂下）→ 頭 → 瀏海與胸前髮束 → 禮帽 → 項鍊 → 左臂（舉試管）→ 試管 → 綠煙 → 藥瓶；閉眼、壞笑是貼片。")
OUT.write_text("\n".join(lines), encoding="utf-8")
print(OUT, len(SCARLETT) + len(DELILAH), "layers")
