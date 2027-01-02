from hotlap_data import FACE_EDITS as _FACE
PREFIX, TITLE, DATE, SPEC = "VK", "VALKISS 女武神", "2026-12-22", "VALKISS_SPEC.md"
FOLDER, ART_FILE = "Valkiss女武神", "VALKISS_美術生圖需求單.md"
AGES = "Sigrun 約 28 歲、Freya 約 30 歲"
BANS = "牛角或羊角頭盔、盧恩文字、納粹或極端團體用過的符號、木造長屋、冰藍雪地；真實宗教符號。"
LIGHT = "破曉金光從左前上方，緋紅火光從右後下方當邊光，陰影是暖黑褐。"
PALETTE = [("主色：熔金", "`#f2b544`"), ("緋紅", "`#c8322b`"), ("黑曜石（底）", "`#120d0c`、`#1f1714`、`#33251f`"), ("象牙白", "`#f3e7d3`"),
           ("Sigrun 專屬", "熔火橘 `#ff8b3d`"), ("Freya 專屬", "象牙金 `#ffe3a1`"), ("盾牌 2×／3×／5×", "青銅／白銀／熔金")]
CHAR_STYLE = """High-end mobile game character illustration, semi-realistic anime style, clean fine line art, soft cel shading with smooth
airbrushed gradients, crisp specular highlights on polished armour and gold. Warm dawn-gold key light from the upper front-left, deep crimson
firelight rim from the lower back-right on hair, shoulders and arms, shadows a warm brown-black, never pure black. Heroic fantasy fashion
poster mood, confident adult woman with mature facial features and adult proportions, about 7.5 heads tall. Fully drawn hands with five
fingers, hands never cover the face. Swimwear-level coverage with opaque materials and metal plates, no nudity, no see-through fabric, no
suggestive act. Original character design, no horned helmet, no runes, no tattoos, no text, no logo, no watermark."""
PROP_STYLE = """High-end mobile slot game art, semi-realistic painterly style matching a heroic valkyrie character illustration: clean fine
line art, soft airbrushed gradients, crisp specular highlights, polished obsidian with veins of molten gold, hammered gold, ivory enamel,
crimson cloth. Dawn-gold light from the upper front-left, crimson firelight rim from the lower back-right, shadows a warm brown-black, never
pure black. Palette: obsidian, molten gold, crimson, ivory. Original design, no runes, no horns, no text, no letters, no numbers, no logo, no
watermark, no people."""
SCENE_STYLE = """Scene: an obsidian terrace above a sea of clouds at daybreak, before the burning gate of a sky hall. Tall black stone
pillars veined with molten gold, bronze fire bowls, long crimson banners, slow embers in the air. Majestic, warm and inviting. No snow, no
wooden longhouse."""
FACE_EDITS = [(c, t, x + " Only the eyes, eyebrows, eyelids, cheeks and mouth change. The head angle, face outline, nose position, ears, "
               "every hair strand and the neck stay exactly where they are. The iris colour stays the same as in the reference. "
               "Mature adult face, a natural expression, not exaggerated.") for c, t, x in _FACE]
CHARS = [
    dict(id="sigrun", ref="A-sigrun-v3", name="Sigrun（矛手，3/4 背面回頭）", main="""Full body standing pose, the whole figure from the top of the hair to the soles of the boots fits inside the canvas with a small margin,
centred, nothing else in the picture except the spear.

Character: Sigrun, a spear-bearer of the sky hall, about 28. Waist-length copper-red hair in loose waves, one thin braid on the left side with
small gold rings. Strong oval face, golden-brown eyes, warm bronze eye shadow, a pale old scar through the left eyebrow, a fearless half smile.
Figure: athletic, narrow waist, strong curvy hips and powerful thighs.
Outfit: fitted obsidian-black war armour with an open back down to the waist, held by three crossing slim gold chains; opaque armour plates
fully cover the front and sides of the chest; high-cut low-waisted armoured shorts with full rear coverage; one narrow crimson war-skirt panel
in front and one behind; a gold ring around one thigh; black leather over-the-knee war boots with gold edging; one long arm guard on the
spear arm; one pauldron made of layered gold feathers.
Pose: three-quarter back view, standing upright, weight on the right leg, left knee softly bent, looking back over the left shoulder at the
viewer. The left hand rests on the hip. The right arm is held out to the side gripping a tall spear that stands upright beside her, its
leaf-shaped head glowing like molten gold, the whole spear inside the picture. Both arms are clearly separated from the torso with background
visible between arm and waist.""",
         safe="Outfit: fitted obsidian-black war armour with a small keyhole opening at the upper back, a wide crimson war skirt to the knee with one side\nslit, black leather boots with gold edging, one long arm guard, one pauldron made of layered gold feathers.",
         motion="長髮與戰裙片被熱風帶動、背部金鍊輕晃、換重心、長矛柄尾點地。出手動作是把長矛舉平往前擲出。",
         edits=[("no-hair-back", "拿掉垂在背後的長髮", "remove all the long loose hair that hangs behind the shoulders and over the back; paint the bare back, gold chains, collar, armour and the bare shoulder at the right of the picture that were hidden. Keep the hair on the head, the fringe, the whole thin braid with its gold rings and the strands beside the face."),
                ("hair-only-full", "背後長髮補完整", "remove the body, the armour, the arms, the spear, the face and the thin braid; keep only the complete long loose hair mass at its original position, painted whole including the part that was hidden behind the head, neck and shoulders."),
                ("no-spear", "拿掉長矛", "remove the spear completely; the hand at the left of the picture stays in the same place as a relaxed open grip, all five fingers complete."),
                ("no-arms", "拿掉雙臂與長矛", "remove both arms, both hands, both arm guards, the gold feather pauldron and the spear completely up to the shoulder joints; paint the full waist, side, belt, shoulders and the parts of the skirt panels that were hidden. The hand resting on the hip is gone too."),
                ("no-skirt", "拿掉戰裙片", "remove only the two long crimson skirt panels at the left and right sides; paint the outer hips, thighs and boots they covered. The black armoured garment with its gold edging and the small crimson tab under the belt point stay exactly as in the reference, with no less coverage."),
                ("arm-raise", "舉矛（慶祝關鍵姿勢）", "the armoured arm at the left of the picture, with its gold feather pauldron, is raised straight up, the hand gripping the middle of the spear shaft, spear upright, the whole spear from tip to butt visible. The other arm stays on the hip. The rest of the body is unchanged. Exactly two arms and two hands in total; no leftover copy of the old arm."),
                ("arm-throw", "平擲（出手關鍵姿勢）", "the armoured arm at the left of the picture is stretched out to the left at shoulder height, hand open with all five fingers, the spear has just left the hand and is not in the picture. The other arm stays on the hip. The rest of the body is unchanged. Exactly two arms and two hands in total; no leftover copy of the old arm.")]),
    dict(id="freya", ref="A-freya-v2", name="Freya（盾衛，3/4 正面）", main="""Full body standing pose, the whole figure from the top of the hair to the soles of the boots fits inside the canvas with a small margin,
centred, nothing else in the picture except the shield.

Character: Freya, a shield-guard of the sky hall, about 30. Long platinum-gold hair in a high ponytail with a gold clasp, soft strands beside
the face. Long mature face, pale amber eyes, gold eye shadow, a calm teasing smile.
Figure: tall, full bust, narrow waist, strong shoulders.
Outfit: an ivory-white and gold sculpted metal breastplate, opaque and fully covering the chest, with a V-shaped neckline crossed by one fine
gold chain; bare shoulders and midriff; a low metal waist chain; a crimson war skirt open at both sides up to the hip over opaque crimson
high-waisted shorts; ivory over-the-knee war boots with gold edging; a leather thigh strap; a white fur wrap that has slipped down to both
elbows; a gold collar.
Pose: three-quarter front view, standing relaxed, weight on one leg, chin slightly raised. The hand on the right of the picture holds a round
gold and obsidian shield low at her side, turned slightly outwards; the other hand rests on the hip. Both arms are clearly separated from the
torso; the shield and hands never cover the face or chest.""",
         safe="Outfit: an ivory-white and gold sculpted metal breastplate with a high collar, a white fur cloak over both shoulders, a full crimson war\nskirt to the knee with one side slit, ivory war boots with gold edging.",
         motion="馬尾擺盪、毛披肩與裙襬飄動、腰鍊跟隨、換重心。出手動作是舉盾往下一頓，盾牌從空中落到盤面。",
         edits=[("no-ponytail", "拿掉馬尾", "remove the ponytail completely, also the ends beside the arm and the fur; paint the shoulder, arm and fur outline that were hidden. Keep the hair on the head, the gold clasp and the strands beside the face."),
                ("ponytail-only", "馬尾補完整", "remove everything except the complete ponytail with its gold clasp at its original position, painted whole including the part hidden behind the shoulder, arm and fur."),
                ("no-shield", "拿掉盾牌", "remove the shield; the hand at the right of the picture stays in the same place, relaxed, all five fingers complete; paint the fur that was hidden."),
                ("no-arms", "拿掉雙臂、披肩與盾牌", "remove both arms, both hands, both bracers, the white fur wrap and the shield completely up to the shoulder joints; paint the full torso, breastplate side, waist, waist chain, shorts and ponytail that were hidden."),
                ("no-fur", "拿掉毛披肩", "remove the white fur wrap on both sides; paint both complete upper arms and elbows and the ponytail that were hidden. The bracers, hands and shield stay."),
                ("no-skirt", "拿掉戰裙", "remove the front and back crimson skirt panels and the gold waist chain; paint the same opaque crimson shorts complete, keeping their full length and full coverage, plus the thighs, thigh strap and boots that were hidden."),
                ("arm-raise", "高舉盾牌（出手關鍵姿勢）", "the arm at the right of the picture is raised, holding the shield high above the head by its lower rim, the front face of the shield with its two gold wings turned to the viewer, the whole shield visible and not covering the face. That side of the fur wrap hangs from the raised elbow. The other arm stays on the hip. The rest of the body is unchanged. Exactly two arms and two hands in total; no leftover copy of the old arm."),
                ("arm-open", "張開手臂（慶祝關鍵姿勢）", "the arm at the left of the picture is opened wide to the left at shoulder height, palm up, all five fingers visible, its side of the fur wrap hanging from the elbow. The shield arm stays as it is. The rest of the body is unchanged. Exactly two arms and two hands in total; no leftover copy of the old arm.")]),
]
# Raised or opened arms leave the 1024x1536 canvas of the approved portraits (2026-12-27), so these three get a larger one.
_UP = ("Extend the canvas to 1024x2048 by adding 512 empty transparent pixels at the TOP only; the figure stays at exactly the same distance from "
       "the bottom and side edges. The raised arm and prop fit completely inside the picture. If this canvas size is not available, make the figure slightly smaller on the available canvas instead, but never crop the arm or the prop. Keep the same figure proportions, ")
_LEFT = ("Extend the canvas to 1536x1536 by adding 512 empty transparent pixels at the LEFT only; the figure stays at exactly the same distance "
         "from the right, top and bottom edges. The opened arm fits completely inside the picture. If this canvas size is not available, make the figure slightly smaller on the available canvas instead, but never crop the arm or the prop. Keep the same figure proportions, ")
WIDE_EDITS = {
    ("sigrun", "arm-raise"): ("1024×2048", _UP),
    ("freya", "arm-raise"): ("1024×2048", _UP),
    ("freya", "arm-open"): ("1536×1536", _LEFT),
}
CHAR_EXTRA = [
    ("B-card-sigrun", "選角卡 Sigrun", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter back view looking back at the viewer, spear upright beside her with its glowing head visible, a confident smile. Framed so that the picture ends at the belt. Head fully inside the picture with margin above. Background fully transparent.", "A-sigrun-v3"),
    ("B-card-freya", "選角卡 Freya", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter front view, the round shield with its two gold wings raised beside her chest without covering it, a calm smile. Framed so that the picture ends at the waist chain. Head fully inside the picture with margin above. Background fully transparent.", "A-freya-v2"),
    ("B-poster", "讀取頁雙人海報", "2048×2048 透明", "The two women from the two attached references (attach VK-A-sigrun-v3.png and VK-A-freya-v2.png) standing side by side as allies, full body, same outfits, hair and light, spear upright between them, shield low at the outside. Feet on one common ground line. Background fully transparent.", "A-sigrun-v3"),
]
SCENE = [
    ("bg-main", "主遊戲背景", "2560×1440 不透明", "Left side: one tall obsidian gate pillar with molten-gold veins and a bronze fire bowl. Right side: the matching pillar with a long crimson banner. Centre: calm low clouds in soft gold and brown, very low detail."),
    ("bg-fg-sigrun", "Sigrun 免費遊戲背景", "2560×1440 不透明", "Same place and camera, stormier and hotter: rows of glowing spears planted in the terrace on both sides, molten gold running through the stone, crimson sky. Centre stays plain."),
    ("bg-fg-freya", "Freya 免費遊戲背景", "2560×1440 不透明", "Same place and camera in brighter dawn: tall racks of round gold and ivory shields on both sides, white banners, soft light through the clouds. Centre stays plain."),
    ("obj-brazier", "青銅火盆", "768×768 透明", "One bronze fire bowl on three legs filled with glowing coals, no flame (the flame is a separate animation)."),
    ("obj-banner", "緋紅長旗", "512×1440 透明", "A long narrow crimson banner with gold hem hanging from a short gold bar, a simple wing emblem, no text, cloth hanging straight with soft folds so it can be animated."),
    ("obj-banner-ivory", "象牙白長旗", "512×1440 透明", "The same banner in ivory with gold hem."),
    ("obj-bell", "金鐘", "512×768 透明", "A hammered gold sky bell hanging from a chain that runs to the top edge, the clapper visible below."),
    ("obj-cloud-far", "遠雲帶", "2560×512 透明", "A long low band of soft gold-brown clouds with feathered edges, fading out at both ends."),
    ("obj-cloud-near", "近雲帶", "2560×512 透明", "A long band of slightly larger, softer clouds with a crimson underside, fading out at both ends."),
    ("obj-feathers", "飄落羽毛", "1024×512 透明", "Six separate ivory feathers with gold tips in different positions, clearly apart from each other."),
]
FRAME = [
    ("corner", "左上角件", "512×512 透明", "The top-left corner piece of a rectangular frame: polished obsidian with a folded gold wing wrapped around the corner, both arms running to the picture edges with an equal width of 64 px. Transparent background."),
    ("edge-h", "水平邊條", "1024×128 透明", "A horizontal polished obsidian bar with one thin vein of molten gold and a hammered gold edge, both ends tile seamlessly left to right, same thickness as the corner piece. Transparent background."),
    ("edge-v", "垂直邊條", "128×1024 透明", "A vertical polished obsidian bar with one thin vein of molten gold and a hammered gold edge, both ends tile seamlessly top to bottom, same thickness as the corner piece. Transparent background."),
    ("crest", "上緣頂飾", "1024×384 透明", "A symmetrical top ornament for a frame: two spread gold wings around an empty oval obsidian plate, a small flame above the centre. Transparent background."),
    ("cell", "格子底板", "256×256 不透明", "One square tile of dark polished obsidian, slightly lighter in the centre, a faint warm grain, no border, tiles seamlessly."),
    ("divider", "軸分隔條", "64×1024 透明", "A thin vertical hammered-gold line on obsidian, tiles top to bottom. Transparent background."),
]
SYMBOLS = [
    ("H1", "羽翼頭盔", "An ornate gold and ivory open-faced helmet with two large spread feathered wings at the sides (wings only, never horns).", "helmet bowl, left wing, right wing, face guard", "中獎雙翼張開拍一下、頭盔浮起再落下；落地雙翼收攏；待機翼尖輕顫。"),
    ("H2", "熔金戰斧", "A double-bladed war axe, obsidian head with cracks of glowing molten gold, wrapped crimson grip.", "axe head, molten crack glow, handle, crimson wrap end", "中獎斧頭往下劈、裂紋亮起；落地斧刃嵌住一震；待機裂紋緩亮。"),
    ("H3", "號角", "A curved ivory war horn with hammered gold bands and a crimson cord, no animal head.", "horn body, gold mouth ring, gold bands, crimson cord with tassel", "中獎號角揚起吹出金色氣流；落地流蘇甩一下；待機流蘇輕擺。"),
    ("H4", "蜜酒杯", "A heavy gold goblet with ivory inlay, filled with glowing golden mead and a little foam.", "goblet, mead surface, foam, inlay ring", "中獎杯身傾斜、金液湧起再落回；落地液面晃一次；待機液面微動。"),
    ("W-sigrun", "百搭：Sigrun 徽章", "A round obsidian medallion with a hammered gold rim: a molten-orange silhouette profile of a woman with long waves and one thin braid, a ring of small spearheads around the edge. Silhouette only, no realistic face.", "gold rim, plate, silhouette, spearhead ring", "中獎矛尖外圈依序點亮後齊射；落地外圈一緊；待機髮絲微飄。"),
    ("W-freya", "百搭：Freya 徽章", "The same round obsidian medallion with a hammered gold rim: an ivory-gold silhouette profile of a woman with a high ponytail, a ring of small round shields around the edge. Silhouette only, no realistic face.", "gold rim, plate, silhouette, shield ring", "中獎小盾牌外圈合攏成牆再彈開；落地外圈微震；待機馬尾微擺。"),
    ("S", "燃燒天門", "A miniature double gate of obsidian and gold, slightly open, bright fire light pouring out between the doors.", "left door, right door, arch, inner fire light", "落地門縫透光；第三扇落地時全部門板同時推開；待機門縫火光緩亮。"),
    ("L1", "A", "The letter A carved from polished obsidian with a glowing molten-gold crack and a crimson enamel backing plate.", "stone letter, gold crack, backing plate", "中獎裂紋由下往上流過金液、字牌抬起；落地碎屑一點；待機裂紋緩亮。"),
    ("L2", "K", "The letter K, same design family, bronze backing plate.", "stone letter, gold crack, backing plate", "中獎斜臂先裂開再合攏；落地左右小晃；待機裂紋緩亮。"),
    ("L3", "Q", "The letter Q, same design family, deep amber backing plate.", "stone ring, Q tail, gold crack, backing plate", "中獎金液沿圓環流一圈；落地滾正；待機尾巴裂紋閃一次。"),
    ("L4", "J", "The letter J, same design family, dark olive-bronze backing plate.", "stone letter, gold crack, backing plate", "中獎鉤子盪起；落地擺一次；待機輕晃。"),
    ("L5", "10", "The number 10, same design family, ash-grey backing plate.", "digit one, digit zero, gold cracks, backing plate", "中獎 1 與 0 先後抬起；落地先後落下；待機 0 微轉。"),
]
PROPS = [
    ("spear", "飛行長矛", "1536×256 透明", "One long spear lying exactly horizontal, tip pointing right, molten-gold leaf-shaped head, dark shaft, small crimson ribbon at the back end."),
    ("spear-mark", "黏住百搭的矛刃框", "512×512 透明", "Two thin glowing gold cut lines, one along the top and one along the bottom of an empty square, small spearhead at the right end of each, the centre fully transparent."),
    ("shield-2", "盾牌 2×", "384×384 透明", "A round bronze shield seen from the front, obsidian ring, an empty round boss plate in the centre for a value."),
    ("shield-3", "盾牌 3×", "384×384 透明", "The same shield in polished silver with an ivory ring, an empty round boss plate in the centre."),
    ("shield-5", "盾牌 5×", "384×384 透明", "The same shield, larger, molten gold with small wings at both sides, an empty round boss plate in the centre."),
    ("wall-link", "盾牆連接件", "256×384 透明", "A short horizontal gold clasp that joins two round shields side by side, glowing seam in the middle, both ends open for overlap."),
    ("gate-lane", "天門重轉的鎖軸框", "256×1280 透明", "A tall narrow gate frame: obsidian posts with molten-gold veins and a small flame at the top, warm light inside, centre transparent."),
]
# Lessons from the HOT LAP delivery (2026-12-26): perspective ground, square-cut vapour, haze on the grid lines, undersized big-win burst.
CEL_FLAT = (" Flat front view as an overlay on an upright game board: NO perspective, NO ground, NO floor, NO scenery. Everything that is not "
            "part of the effect is fully transparent.")
CEL_FADE = (" Irregular soft outline, never square and never cut off by the cell. Smoke, dust and glow fade to fully transparent well before "
            "the cell border; no haze between the cells, alpha 0 on every grid line.")
CEL_ROUND = " The whole effect stays inside a circle of at most 75% of the cell width in every frame."
CEL_CHECKS = """**逐格特效交件前逐格檢查**（HOT LAP 收圖後補的條件，不合就重生）：

1. 正面平視，沒有透視、地面或場景。
2. 格線上完全透明（alpha 0），煙霧和光暈在碰到格邊前就淡完，輪廓不會被切成方形。
3. 命中和盾牌落地在格寬 75% 的圓內；大獎展翼最大那格撐到格寬約 90%，中間 30% 留空。
4. 16 格都不同，錨點一致。"""
CELS = [
    ("spear-trail", "長矛橫掠光痕", "a horizontal molten-gold slash racing from the left side to the right side at mid-height of the cell: thin line, bright full slash, splitting into falling embers, fading. At its longest the slash spans about 90% of the cell width with both ends tapering to a point. One smooth straight streak, never zigzag, branching or lightning-like." + CEL_FLAT + CEL_FADE),
    ("spear-impact", "矛尖命中", "a spear strike seen from the side, the contact point in the exact centre of the cell: sharp contact flash, obsidian chips and gold droplets thrown to the right, settling dust. The spear itself is not drawn." + CEL_ROUND + CEL_FLAT + CEL_FADE),
    ("shield-land", "盾牌落地震波", "an uneven burst of dust and warm light pushed outwards in all directions from behind a round shield that slams face-on onto the board, then dissolving. The shield itself is not drawn; the centre stays empty for it. Seen straight from the front, not as a flattened ellipse on the ground. No hard circles." + CEL_ROUND + CEL_FLAT + CEL_FADE),
    ("wall-lock", "盾牆合攏", "a horizontal seam of light closing from both ends to the centre, a pulse, then gold dust drifting down. The seam spans about 90% of the cell width, ends tapering." + CEL_FLAT + CEL_FADE),
    ("flame-loop", "火盆火焰循環", "a broad ceremonial flame in gold and crimson seamlessly looping, last frame flows into the first. The base of the flame stays at the same point near the bottom centre in every frame, soft rounded tongues, no brazier drawn." + CEL_FLAT + CEL_FADE),
    ("cloud-burst", "過場雲浪", "a wave of golden clouds rolling up from the bottom, covering about 90% of the cell at the peak, then parting to the left and right. The cloud mass is opaque at the peak, with a billowing ragged edge." + CEL_FLAT + CEL_FADE),
    ("bigwin", "大獎展翼爆發", "a burst behind a win plate: two wings of golden fire unfold left and right, embers and feathers fall. Fill the cell: at the peak frame the two wings reach from the centre gap out to about 90% of the cell width, spread mostly sideways with the tips slightly rising, at least 60% of the cell height. Only the middle 30% of the width stays empty." + CEL_FLAT + CEL_FADE),
]
UI = [
    ("logo", "Logo「VALKISS」", "2048×1024 透明", "Game logo with exactly one word, VALKISS, in tall elegant roman capitals of polished gold with an obsidian core and a thin molten crack; the first V is drawn as two folded wings. The spelling must be exactly VALKISS. This item may contain this one word and nothing else. Transparent background."),
    ("loading-bg", "讀取頁直式背景", "1080×1920 不透明", "The burning gate seen straight on from the terrace, a pillar at each side, clouds below, warm light between the doors. Large calm empty area in the middle and lower middle for two characters, dark clear area at the top for a logo."),
    ("loading-bg-wide", "讀取頁橫式背景", "2560×1440 不透明", "The same view as the portrait loading background in landscape, calm in the centre, pillars and banners at the far sides, dark clear area at the top."),
    ("card-1", "三格卡牌 1：天門重轉", "1024×1024 透明", "Three small gates in a row, the left and right ones burning bright, the middle one still closed and dark."),
    ("card-2", "三格卡牌 2：Sigrun", "1024×1024 透明", "One molten-gold spear flying horizontally from left to right, piercing three stone tiles that light up behind it."),
    ("card-3", "三格卡牌 3：Freya", "1024×1024 透明", "Three round shields, bronze, silver and gold, locked side by side into a wall, warm seams of light between them."),
    ("fg-plate", "免費遊戲進場牌", "1536×768 透明", "A wide obsidian plate with molten-gold veins, spear tip at the left end, round shield at the right end, large empty centre."),
    ("win-plate", "大獎牌", "1536×768 透明", "A wide ceremonial plate more lavish than the entry plate: two large gold wings above, crimson ribbon below, large empty centre."),
    ("info-head", "說明頁頁首", "2048×384 不透明", "A wide low strip of the terrace: fire bowls and banners at the far left and right, plain dark obsidian in the centre."),
]

APPROVED = "2026-12-27 定稿：Sigrun 用 `VK-A-sigrun-v3.png`，Freya 用 `VK-A-freya-v2.png`。A 段不用再生，`VK-A-sigrun.png`、`VK-A-sigrun-v2.png`、`VK-A-freya.png` 都不要拿來當參考圖。"
CHAR_SHEET = "VALKISS_人物分層需求單.md"
LIMITS = """- 明確成年的臉型與比例，Sigrun 約 28 歲、Freya 約 30 歲。
- 覆蓋度以兩張定稿為下限，任何一張都不能比定稿更少。重點部位一律由不透明布料或甲片遮住，不透視、不走光。
- Sigrun 的下身剪裁照定稿 v3（使用者 2026-12-27 決定），其他角色與圖不沿用這個剪裁。
- 時尚站姿與自信眼神。不彎腰撅臀、不張腿、不做性暗示動作或表情。
- 被拒生時換成該項附的「保守版」，還是不行就回報，不要自己改設計。"""
