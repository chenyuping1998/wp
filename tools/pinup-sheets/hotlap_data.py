PREFIX, TITLE, DATE, SPEC = "HL", "HOT LAP 地下賽車", "2026-12-22", "HOTLAP_SPEC.md"
FOLDER, ART_FILE = "HotLap地下賽車", "HOTLAP_美術生圖需求單.md"
AGES = "Roxy 約 28 歲、Jade 約 30 歲"
BANS = "真實車廠的車款、車標、贊助商字樣；粉紫霓虹；閃電圖案。"
LIGHT = "鈉燈橘光從左前上方，冷藍補光從右後方，陰影是帶藍的深灰。"
PALETTE = [("主色：鈉燈橘", "`#ff8a26`"), ("尾燈紅", "`#ff2a1f`"), ("瀝青深灰（底）", "`#101215`、`#1b1e22`、`#2a2e35`"),
           ("鋁／鉻", "`#aab2ba`"), ("Roxy 專屬", "火橘紅 `#ff8a4a`"), ("Jade 專屬", "氮氣藍 `#7fd4f5`"), ("氮氣瓶 2×／3×／5×", "銀白帶／亮橘帶／紅帶加結霜")]
CHAR_STYLE = """High-end mobile game character illustration, semi-realistic anime style, clean fine line art, soft cel shading with smooth
airbrushed gradients, crisp specular highlights on leather and chrome. Warm sodium-orange key light from the upper front-left, thin cool
blue rim light from the back-right on hair, shoulders and arms, shadows a deep blue-grey, never pure black. Confident fashion poster mood,
adult woman with mature facial features and adult proportions, about 7.5 heads tall. Fully drawn hands with five fingers, hands never cover
the face. Swimwear-level coverage with opaque materials, no nudity, no see-through fabric, no suggestive act. Original character design, no
tattoos, no text, no logo, no brand marks, no watermark."""
PROP_STYLE = """High-end mobile slot game art, semi-realistic painterly style matching a glamorous street-racing character illustration: clean
fine line art, soft airbrushed gradients, crisp specular highlights, polished chrome, brushed aluminium, worn rubber, wet asphalt. Warm
sodium-orange light from the upper front-left, thin cool blue rim from the back-right, shadows a deep blue-grey, never pure black. Palette:
asphalt grey, chrome, sodium orange, tail-light red, a little cold blue. No pink or purple neon. Original design, no text, no letters, no
numbers, no logo, no brand marks, no watermark, no people."""
SCENE_STYLE = """Scene: a street-racing crew's garage under an elevated highway, late at night just after rain. Concrete pillars with hazard
stripes, wet asphalt with long orange reflections, a chain-link fence with a blurred city far behind it, steel tool walls, sodium lamps on
the underside of the flyover. Grounded and cinematic, inviting, not grim."""
FACE_EDITS = [
    ("eyes-half", "半閉眼（眨眼中間格）", "the eyelids are half closed; same eye position and make-up."),
    ("eyes-closed", "閉眼", "both eyes are gently closed, lashes resting; same eye position and make-up."),
    ("mouth-smile", "笑（露齒）", "a warm open smile showing the upper teeth; eyes and head unchanged."),
    ("face-joy", "大笑（中獎）", "a big delighted laugh, open mouth with teeth, cheeks raised, eyes bright and slightly narrowed."),
    ("face-wow", "驚喜（大獎）", "eyebrows raised, eyes wide, lips parted in happy surprise."),
    ("face-focus", "專注（出手前）", "a focused look, brows slightly lowered, lips closed with a small confident corner smile."),
    ("face-wink", "眨單眼", "one eye winks, a small closed-mouth smile."),
]
CHARS = [
    dict(id="roxy", name="Roxy（街頭車手，3/4 背面回頭）", main="""Full body standing pose, the whole figure from the top of the hair to the soles of the boots fits inside the canvas with a small margin,
centred, nothing else in the picture.

Character: Roxy, a street racer, about 28. Long copper-auburn hair in loose windblown waves to the middle of the back, a side-swept fringe,
one thin strand clipped back with a small steel clip. Oval mature face, amber eyes, sharp eyeliner, a cocky half smile, a tiny scar through
the right eyebrow.
Figure: athletic, narrow waist, strong curvy hips and thighs.
Outfit: a fitted black and burnt-orange leather racing jumpsuit with an open back down to the waist, crossed by two slim straps; an opaque
orange bikini top is visible at the side; the legs of the suit are cut short like racing shorts with full rear coverage; glossy black
over-the-knee racing boots with orange piping; one long fingerless driving glove, one short; a slim chrome belt with a carabiner; a small
steel ear cuff.
Pose: three-quarter back view, standing upright, weight on the right leg, left knee softly bent, looking back over the left shoulder at the
viewer. The left hand rests on the hip. The right arm hangs out to the side holding a full-face racing helmet by its chin bar, black with one
wide orange stripe. Both arms are clearly separated from the torso with background visible between arm and waist.""",
         safe="Outfit: a full-length fitted black and burnt-orange leather racing suit with a small keyhole opening at the upper back, glossy black\nover-the-knee racing boots with orange piping, driving gloves, a slim chrome belt with a carabiner, a small steel ear cuff.",
         motion="長髮隨風飄、換重心、安全帽在手上小幅甩動、扣帶與腰鏈跟隨。出手動作是把安全帽往下一劃，火花沿地面竄出。",
         edits=[("no-hair-back", "拿掉垂在背後的長髮", "remove all the long hair that hangs behind the shoulders and over the back; paint the bare back, straps, shoulder and jumpsuit that were hidden. Keep the hair on the head, the fringe and the face-side strands."),
                ("hair-only-full", "背後長髮補完整", "remove the body, the outfit, the arms, the helmet and the face; keep only the complete long hair mass, painted whole including the part that was hidden behind the shoulder and arm."),
                ("no-helmet", "拿掉安全帽", "remove the helmet; the right hand stays in the same place, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂", "remove both arms and the helmet completely up to the shoulder joints; paint the full waist, side and shoulder that were hidden behind them."),
                ("no-front-leg", "拿掉前腿", "remove the leg nearer to the viewer completely up to the hip; paint the whole other leg and boot that were partly hidden."),
                ("arm-raise", "舉起安全帽（慶祝關鍵姿勢）", "the arm that holds the helmet is raised straight up in triumph with the helmet above head height; the rest of the body is unchanged."),
                ("arm-throw", "向下劃出（出手關鍵姿勢）", "the arm that holds the helmet is swung low across the front of the hip, elbow slightly bent, as at the end of a fast downward sweep; the rest of the body is unchanged.")]),
    dict(id="jade", name="Jade（改裝技師，3/4 正面）", main="""Full body standing pose, the whole figure from the top of the hair to the soles of the boots fits inside the canvas with a small margin,
centred, nothing else in the picture.

Character: Jade, a car tuner, about 30. Straight black hair with a cool blue sheen in a high ponytail that falls to the ribs, blunt side
fringe, welding goggles with pale blue lenses pushed up on the forehead. Long mature face, calm grey-green eyes, a small smear of grease on
one cheek, a lazy confident smile.
Figure: tall, full bust, narrow waist, toned shoulders and arms.
Outfit: a fitted opaque white cropped tank top with a modest scoop neckline under an open cropped charcoal work vest; low-waisted black leather
shorts with full coverage; a wide tool belt hanging at an angle with sockets, a tyre gauge and an orange rag; long black work gloves to the
elbow with pale blue cuffs; glossy black over-the-knee boots with steel toe caps; a steel dog-tag necklace without writing.
Pose: three-quarter front view, standing relaxed, weight on one leg. The hand on the right of the picture rests a long chrome wrench on the
shoulder; the other arm hangs out to the side holding one small steel-blue pressure bottle with a brass valve by its neck. Both arms are
clearly separated from the torso; wrench, bottle and hands never cover the face or chest.""",
         safe="Outfit: a fitted opaque white tank top under a charcoal work vest, black leather trousers, a wide tool belt with sockets, a tyre gauge\nand an orange rag, long black work gloves with pale blue cuffs, black boots with steel toe caps, a steel dog-tag necklace without writing.",
         motion="馬尾擺盪、換重心、工具腰帶與狗牌擺動、肩上扳手輕敲。出手動作是把氮氣瓶往側面平拋。",
         edits=[("no-ponytail", "拿掉馬尾", "remove the ponytail completely; paint the shoulder, neck, vest and background-side outline that were hidden. Keep the hair on the head, the fringe and the goggles."),
                ("ponytail-only", "馬尾補完整", "remove everything except the complete ponytail, painted whole including the part hidden behind the head and shoulder."),
                ("no-props", "拿掉扳手與氮氣瓶", "remove the wrench and the bottle; both hands stay in the same place, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂與道具", "remove both arms, the wrench and the bottle completely up to the shoulder joints; paint the full torso, waist and hip that were hidden behind them."),
                ("no-belt", "拿掉工具腰帶", "remove the tool belt and everything hanging from it; paint the shorts, waist and thigh underneath."),
                ("no-front-leg", "拿掉前腿", "remove the leg nearer to the viewer completely up to the hip; paint the whole other leg and boot that were partly hidden."),
                ("arm-raise", "高舉扳手（慶祝關鍵姿勢）", "the arm with the wrench is raised straight up, wrench held high above the head; the rest of the body is unchanged."),
                ("arm-throw", "側拋（出手關鍵姿勢）", "the arm with the bottle is stretched out sideways at chest height, hand open, the bottle has just left the hand and is not in the picture; the rest of the body is unchanged.")]),
]
CHAR_EXTRA = [
    ("B-card-roxy", "選角卡 Roxy", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter back view looking back at the viewer, the helmet held against her hip, a confident smile. Head fully inside the picture with margin above. " + "Background fully transparent.", "A-roxy"),
    ("B-card-jade", "選角卡 Jade", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter front view, wrench over the shoulder, a confident smile. Head fully inside the picture with margin above. Background fully transparent.", "A-jade"),
    ("B-poster", "讀取頁雙人海報", "2048×2048 透明", "The two women from the two attached references (attach HL-A-roxy.png and HL-A-jade.png) standing back to back, full body, same outfits, hair and light, a calm confident poster pose, arms crossed or resting, no contact except the shoulders. Feet on one common ground line. Background fully transparent.", "A-roxy"),
]
SCENE = [
    ("bg-main", "主遊戲背景", "2560×1440 不透明", "Left side: a low red street coupe, unbranded, half in shadow, one door mirror and headlamp catching the orange light. Right side: a steel tool wall with a workbench, hanging hoses and three unlabelled pressure bottles. Centre: plain wet asphalt and the dark fence, very low detail."),
    ("bg-fg-roxy", "Roxy 免費遊戲背景", "2560×1440 不透明", "Same place and camera, now a burnout session: fresh black tyre tracks and drifting pale smoke on both sides, oil-drum fires far left and far right, warmer and hotter orange light. Centre stays plain and dark."),
    ("bg-fg-jade", "Jade 免費遊戲背景", "2560×1440 不透明", "Same place and camera, lit by cold blue work lights: tall racks of frosted steel-blue pressure bottles on both sides, frost creeping on the concrete, low white vapour near the ground. Centre stays plain and dark."),
    ("obj-lamp", "吊燈", "512×1024 透明", "One industrial sodium pendant lamp hanging from a steel cable, wire cage around a glowing orange bulb, cable running up to the top edge."),
    ("obj-hose", "垂掛氣管", "512×1024 透明", "A coiled orange air hose with a chrome nozzle hanging from the top edge."),
    ("obj-flag", "方格旗", "768×768 透明", "A black and white chequered flag on a short steel pole, cloth hanging with soft folds, front view so the cloth can be animated."),
    ("obj-drum", "油桶火", "512×768 透明", "An old steel oil drum with punched holes glowing orange, no flame above it (the flame is a separate animation)."),
    ("obj-fan", "散熱風扇", "768×768 透明", "A large round workshop fan seen from the front, five metal blades and a wire guard, blades in sharp focus and fully visible."),
    ("obj-steam", "地面蒸氣", "2560×512 透明", "A long low band of soft pale steam with feathered edges, fading out at both ends."),
    ("obj-reflection", "水面反光", "2560×512 透明", "Broken horizontal orange and red light reflections on wet asphalt only, soft edges, gaps between the streaks, nothing else."),
]
FRAME = [
    ("corner", "左上角件", "512×512 透明", "The top-left corner piece of a rectangular frame: machined aluminium bracket with two countersunk bolts, a short orange inset line, both arms running to the picture edges with an equal width of 64 px. Transparent background."),
    ("edge-h", "水平邊條", "1024×128 透明", "A horizontal chrome roll-cage tube segment on a thin dark rail, both ends tile seamlessly left to right, same thickness as the corner piece. Transparent background."),
    ("edge-v", "垂直邊條", "128×1024 透明", "A vertical chrome roll-cage tube segment on a thin dark rail, both ends tile seamlessly top to bottom, same thickness as the corner piece. Transparent background."),
    ("crest", "上緣頂飾", "1024×384 透明", "A symmetrical top ornament for a frame: a start-light gantry with five round lamps, all unlit dark glass, brushed aluminium housing, an empty centre plate below it. Transparent background."),
    ("cell", "格子底板", "256×256 不透明", "One square tile of dark asphalt-grey brushed metal, slightly lighter in the centre, no border, tiles seamlessly."),
    ("divider", "軸分隔條", "64×1024 透明", "A thin vertical brushed-aluminium divider with small rivets, tiles top to bottom. Transparent background."),
]
SYMBOLS = [
    ("H1", "紅色跑車", "A low, wide red street coupe in a three-quarter front view, unbranded, aggressive headlamps lit warm, glossy paint, chrome wheels.", "car body without wheels, front wheel, rear wheel, open bonnet, two lit headlamp glows", "中獎原地燒胎，車尾下沉再彈起，大燈閃兩下；落地懸吊下壓一次；待機大燈緩亮。"),
    ("H2", "渦輪增壓器", "A polished turbocharger with a big snail-shaped aluminium housing, a visible compressor wheel and a glowing orange hot side.", "snail housing, compressor wheel, hot-side housing, wastegate arm", "中獎葉輪由慢到快旋轉，熱側燒紅後排氣；落地震一下；待機葉輪慢轉。"),
    ("H3", "安全帽", "A black full-face racing helmet with one wide orange stripe, an amber mirrored visor and a chin vent.", "helmet shell, visor, chin bar, inner lining", "中獎面罩彈開再扣上，反光掃過面罩邊緣；落地轉正；待機面罩微抬。"),
    ("H4", "輪圈", "A five-spoke forged alloy wheel with a low-profile tyre and a red brake caliper behind the spokes.", "tyre, five-spoke rim, brake disc, brake caliper", "中獎空轉後急煞，煞車碟燒紅；落地滾半圈停住；待機輪圈慢轉一格。"),
    ("W-roxy", "百搭：Roxy 徽章", "A round enamel race badge with a chrome rim: an orange silhouette profile of a woman with windblown long hair, tyre tread pattern around the edge. Silhouette only, no realistic face.", "chrome rim, badge plate, silhouette, tread ring", "中獎胎紋外圈轉一圈，邊緣燒起火痕；落地外圈反向回彈；待機頭髮剪影微飄。"),
    ("W-jade", "百搭：Jade 徽章", "The same round enamel race badge with a chrome rim: an ice-blue silhouette profile of a woman with a high ponytail and goggles, a pressure-gauge scale without numbers around the edge. Silhouette only, no realistic face.", "chrome rim, badge plate, silhouette, gauge ring, gauge needle", "中獎指針甩到底、外圈結霜後炸開；落地指針回擺；待機指針輕抖。"),
    ("S", "起跑紅燈", "A starting-light unit with three round red lamps in a row in a brushed aluminium housing with small visors, lamps lit deep red.", "housing, three separate lamps lit, three separate lamps unlit, visors", "落地三燈逐顆點亮；觸發時全滅再一起亮；待機中間燈緩亮。"),
    ("L1", "A", "The letter A as a chunky chrome car emblem, slanted, with a black rubber edge and an orange inset line.", "chrome letter, rubber backing, orange inset line", "中獎字牌向前傾再彈正，橘線由左跑到右；落地下壓；待機橘線緩亮。"),
    ("L2", "K", "The letter K as a chunky chrome car emblem, same design family, slanted, black rubber edge, red inset line.", "chrome letter, rubber backing, red inset line", "中獎斜臂先踢出再收回；落地左右小晃；待機紅線緩亮。"),
    ("L3", "Q", "The letter Q as a chunky chrome car emblem, same design family, slanted, black rubber edge, amber inset line.", "chrome ring, Q tail, rubber backing, amber inset line", "中獎圓環轉一圈、尾巴甩回；落地滾一下停正；待機尾巴微擺。"),
    ("L4", "J", "The letter J as a chunky chrome car emblem, same design family, slanted, black rubber edge, cold blue inset line.", "chrome letter, rubber backing, blue inset line", "中獎鉤子盪起再落下；落地擺盪一次；待機輕晃。"),
    ("L5", "10", "The number 10 as a chunky chrome car emblem, same design family, slanted, black rubber edge, grey-white inset line.", "digit one, digit zero, rubber backing, white inset line", "中獎 1 敲 0、0 轉一圈；落地兩字先後落下；待機 0 微轉。"),
]
PROPS = [
    ("tracks", "胎痕直條", "512×512 透明", "A vertical pair of black tyre tracks with clear tread texture, seen from above, tiles seamlessly top to bottom, dusty broken edges."),
    ("scorch", "黏住百搭的焦痕框", "512×512 透明", "Four charred corner marks around an empty square centre, glowing ember edges, the centre fully transparent."),
    ("bottle-2", "氮氣瓶 2×", "384×384 透明", "A small steel-blue pressure bottle standing upright with a brass valve, two white bands, an empty round label area on the front."),
    ("bottle-3", "氮氣瓶 3×", "384×384 透明", "The same bottle, slightly brighter blue, two orange bands, an empty round label area on the front."),
    ("bottle-5", "氮氣瓶 5×", "384×384 透明", "The same bottle, larger, deep blue with two red bands and frost on the shoulder, an empty round label area on the front."),
    ("burn-plate", "Full Burn 倍率牌", "512×256 透明", "A slanted dark metal plate with a burning lower edge and an empty centre for a value."),
    ("redlight-lane", "紅燈重轉的鎖軸框", "256×1280 透明", "A tall narrow light frame: brushed-aluminium rails with a soft red glow inside and a small red lamp at the top, centre transparent."),
]
CELS = [
    ("burnout", "燒胎火舌往上竄", "a fire trail racing straight up from the bottom edge to the top edge along two tyre tracks: ignition, thin fast tongues, full flame, breaking up into embers and smoke."),
    ("flame-loop", "油桶與整軸火焰循環", "a steady gas-like flame seamlessly looping, last frame flows into the first."),
    ("nitro-jet", "氮氣雙向噴射", "a pressurised blue-white jet bursting out horizontally to both sides from the centre: pin-prick, sharp cone, full jet, frosty vapour drifting apart."),
    ("overheat", "過熱爆閥", "a valve burst: white-hot flash, a jagged ring of blue vapour, orange core cooling down, vapour dissolving."),
    ("tyre-smoke", "輪胎煙", "thick pale tyre smoke rolling in from the left, billowing, thinning and leaving to the right."),
    ("sparks", "拖地火花", "a flat fan of grinding sparks thrown from the lower left to the right, short curved streaks, dying out. No star shapes."),
    ("bigwin", "大獎衝線爆發", "a burst behind a win plate: two exhaust flames shoot out left and right, smoke rolls up, embers fall. The centre stays empty."),
]
UI = [
    ("logo", "Logo「HOT LAP」", "2048×1024 透明", "Game logo with exactly two words, HOT above LAP, tall tight slanted capitals like a race car's door lettering. HOT in glowing orange-red heat-treated metal, LAP in brushed chrome, one tyre track sweeping under the words. The spelling must be exactly HOT LAP. This item may contain these two words and nothing else. Transparent background."),
    ("loading-bg", "讀取頁直式背景", "1080×1920 不透明", "The garage under the flyover seen straight on, wet asphalt leading to a half-open roller door with warm light behind it, a car on each side in shadow. Large calm empty area in the middle and lower middle for two characters, dark clear area at the top for a logo."),
    ("loading-bg-wide", "讀取頁橫式背景", "2560×1440 不透明", "The same view as the portrait loading background in landscape, calm and dark in the centre, cars and tool walls at the far sides, dark clear area at the top."),
    ("card-1", "三格卡牌 1：紅燈重轉", "1024×1024 透明", "Three starting lamps on one gantry: the left and right lamps glow red, the middle one is still dark, light spilling onto wet asphalt."),
    ("card-2", "三格卡牌 2：Roxy", "1024×1024 透明", "Two burning tyre tracks running away from the viewer up a dark road, a black helmet with one orange stripe standing beside them."),
    ("card-3", "三格卡牌 3：Jade", "1024×1024 透明", "Three steel-blue pressure bottles of different sizes in a row, valves hissing frosty vapour, a chrome wrench leaning on them."),
    ("fg-plate", "免費遊戲進場牌", "1536×768 透明", "A wide race pit board: dark plate with cut corners in a brushed-aluminium frame, exhaust pipe on the left end, frosted bottle on the right end, large empty centre."),
    ("win-plate", "大獎牌", "1536×768 透明", "A wide trophy plate more lavish than the pit board: chrome wing on top, chequered band below, laurel made of tyre tread at both sides, large empty centre."),
    ("info-head", "說明頁頁首", "2048×384 不透明", "A wide low strip of the garage wall: tools, hoses and a lit work lamp at the far left and right, plain dark metal in the centre."),
]
