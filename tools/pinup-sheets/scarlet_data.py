PREFIX, TITLE, DATE, SPEC = "SD", "SCARLET DRAW 西部女槍手", "2027-01-01", "SCARLET_SPEC.md"
FOLDER, ART_FILE = "ScarletDraw西部女槍手", "SCARLET_美術生圖需求單.md"
CHAR_SHEET = ""
AGES = "Scarlett 約 28 歲、Delilah 約 31 歲"
LIMITS = f"""- 明確成年的臉型與比例，{AGES}。
- 衣著清涼：露肩、腰、背和腿，覆蓋度以泳裝為下限。胸前與下身一律由不透明布料或皮革遮住，不透視、不走光；兩位的覆蓋度以定稿 v2 為準，後續每張圖都不能比定稿更少。
- 性感靠剪裁、身形、站姿和眼神。不彎腰撅臀、不張腿、不做性暗示動作或表情。
- 被拒生時換成該項附的「保守版」，還是不行就回報，不要自己改設計。"""
BANS = "午夜花開競品《Goth Twerk Auto》的人物、構圖元素與字樣（自拍手機、紅酒杯、玫瑰刺青、圓形月亮窗）；真實槍廠與酒類品牌；骷髏、流血、屍體、絞刑；真人通緝照；原住民圖騰與羽冠；閃電圖案；粉紫霓虹。槍口一律不對著觀看者或另一位人物。"
LIGHT = "夕陽暖光從左前上方，薄薄一道梅紫補光從右後方，陰影是帶紫的深棕，不用純黑。"
PALETTE = [("主色：猩紅", "`#d8323a`"), ("夕陽橘", "`#ff9440`"), ("黃銅", "`#c99a4b`"), ("深皮革（底）", "`#24140f`、`#3a2118`、`#573325`"),
           ("舊羊皮紙", "`#e9d3a4`"), ("Scarlett 專屬", "猩紅＋黃銅"), ("Delilah 專屬", "午夜藍 `#3d5a8c`＋月光銀 `#cfd8e6`"),
           ("懸賞單三階", "素色羊皮紙／銀邊／金邊加紅蠟封")]
COVER_NOTE = "遊戲封面（方形、直式、橫式、去背角色、獨立背景）見 [SCARLET_封面需求單.md](SCARLET_封面需求單.md)，同時開工。"

MOTION = """## 0-1. 動態製作規格（每張都適用，不合就重生）

本案每張圖進遊戲後都會動，所以**先想怎麼動，再決定怎麼畫**。做法跟午夜花開相同：人物是一張張圖層綁加權網格，獎圖與背景物件拆件掛骨，特效用逐格。

**1. 造型要能拆**
- 會動的部件（頭髮、流蘇、帽繩、槍套、皮帶尾、燈、門、布、輪子）輪廓清楚，跟後面的東西有色差，不互相沾黏或融在一起。
- 長條狀會飄的部件（髮束、流蘇、布幔、繩子）根部固定、末端自由，中間不打結、不纏繞別的部件。
- 每個轉軸位置看得見：門軸、槍機、彈巢中心、馬刺輪心、燈鉤。

**2. 被擋住的地方要補完**
- 分件圖裡每一件都是完整的，被別件蓋住的部分也要畫。
- 關節處（肩、肘、腕、頸、膝、腰）往相鄰部件裡多畫 30–50 px，轉動時才不會露縫。
- 背景底圖**不要畫**會動的物件，該處留完整的牆面或天空；物件在 C 段各自單獨出圖。

**3. 留動作空間**
- 物件離畫布邊緣至少 6%。會甩、會彈開的方向再多留一些。
- 舉手、甩槍這類最大姿勢用加大畫布，手、槍和帽子不能碰邊。

**4. 光影不要鎖死動作**
- 部件自己的明暗畫在部件上；**不要把 A 部件的影子畫到 B 部件上**，影子由程式加。
- 發光（燈火、槍口、蠟封反光）跟本體分開，本體只畫不發光的樣子，光由程式或逐格特效加。
- 不畫動態模糊、殘影或速度線。

**5. 同一張定稿到底**
- 同一件東西的定稿、分件、姿勢圖，大小、角度、光向、線條粗細要一致，才能無縫切換。
- 左右一律指**畫面的左右**。

**6. 這些圖之後會怎麼動**（照午夜花開的做法，畫的時候照這張表留料）

| 部位 | 做法 | 畫圖要配合 |
|---|---|---|
| 長髮、側辮 | 髮根固定的骨鏈 4–6 節，微風加身體慣性，髮尾慢半拍 | 分成 5–6 束，束跟束之間看得到間隙，髮尾收尖 |
| 瀏海、臉旁髮絲 | 各自短鏈 | 不蓋住眼睛，不跟帽簷黏住 |
| 流蘇、綁帶尾、帽繩、腰鏈 | 每排一組網格，根部跟著衣服，末端甩 | 根部排成一條清楚的線，末端散開 |
| 呼吸、換重心 | 胸腔到骨盆整塊起伏、左右換腳，4 秒循環 | 腰側、大腿根、靴口線條連續，不被道具切斷 |
| 眨眼、笑、專注 | 五官局部變形加中段交疊 | 7 張表情的臉型、頭部角度、髮絲完全一致 |
| 出手、大獎 | 換成姿勢圖的手臂，身體跟著反作用力 | 肩膀位置和袖口寬度跟定稿一致 |
| 獎圖 | 各自專屬的中獎小戲、落地、待機 | 照每張圖附的「動作」留轉軸與空間 |
| 背景物件 | 門開合、燈擺、風車轉、布飄、沙塵流動 | 單獨出圖，轉軸位置照提示詞 |

人物的動態重點是頭髮、衣飾、表情和全身重心，不做胸臀單獨晃動，所以**不用**另交胸部或臀部圖層。
"""

CHAR_STYLE = """High-end mobile game character illustration, semi-realistic anime style, clean fine line art, soft cel shading with smooth
airbrushed gradients, crisp specular highlights on leather, brass and steel. Warm sunset key light from the upper front-left, thin dusty-plum
rim light from the back-right on hair, shoulders and arms, shadows a deep plum-brown, never pure black. Confident fashion poster mood, adult
woman with mature facial features and adult proportions, about 7.5 heads tall. Fully drawn hands with five fingers, hands never cover the
face. Glamorous warm-weather western outfit with swimwear-level coverage in opaque materials, no nudity, no see-through fabric, no suggestive
act. Built for animation: hair in separate readable locks, fringe, straps and hat each with a clean silhouette and not tangled together, no
cast shadow of one part painted onto another, no motion blur. Guns never point at the viewer. Original character design, no tattoos, no text,
no logo, no brand marks, no watermark."""
PROP_STYLE = """High-end mobile slot game art, semi-realistic painterly style matching a glamorous western character illustration: clean fine
line art, soft airbrushed gradients, crisp specular highlights, tooled saddle leather, polished brass, blued steel, sun-bleached wood, old
parchment. Warm sunset light from the upper front-left, thin dusty-plum rim from the back-right, shadows a deep plum-brown, never pure black.
Palette: scarlet, sunset orange, brass, dark leather brown, parchment, a little midnight blue. Built for animation: clear silhouette, moving
parts readable and separable, no motion blur, no speed lines, no glow baked in. Original design, no text, no letters, no numbers, no logo, no
brand marks, no watermark, no people."""
SCENE_STYLE = """Scene: the main street of a small frontier town at the last minutes of a scarlet sunset. Weathered wooden fronts with verandas,
a dusty street, red mesas far behind, a huge low sun hidden behind thin cloud. Cinematic, warm and glamorous, not grim. This is a background
plate for animation: leave out every movable object (no swinging doors, no lanterns, no signs, no flags, no windmill wheel, no tumbleweed, no
loose cloth) and paint complete wall, timber or sky where they would be."""

FACE_EDITS = [
    ("eyes-half", "半閉眼（眨眼中間格）", "the eyelids are half closed; same eye position and make-up."),
    ("eyes-closed", "閉眼", "both eyes are gently closed, lashes resting; same eye position and make-up."),
    ("mouth-smile", "笑（露齒）", "a warm open smile showing the upper teeth; eyes and head unchanged."),
    ("face-joy", "大笑（中獎）", "a big delighted laugh, open mouth with teeth, cheeks raised, eyes bright and slightly narrowed."),
    ("face-wow", "驚喜（大獎）", "eyebrows raised, eyes wide, lips parted in happy surprise."),
    ("face-focus", "專注（出手前）", "a focused look, brows slightly lowered, lips closed with a small confident corner smile."),
    ("face-wink", "眨單眼", "one eye winks, a small closed-mouth smile."),
]
_FRAME = """Full body standing pose, the whole figure from the top of the hat to the soles of the boots fits inside the canvas with a small margin,
centred, nothing else in the picture."""
APPROVED = "2027-01-01 使用者已定稿：用 `SD-A-scarlett-v2.png` 與 `SD-A-delilah-v2.png`。A 段不用再生，B 段以後一律附這兩張當參考圖。沒有 v2 的那兩張是舊版，不要用。"
CHARS = [
    dict(id="scarlett", ref="A-scarlett-v2", name="Scarlett（快槍手，3/4 背面回頭）", main=_FRAME + """

Character: Scarlett, a fast-draw gunslinger, about 28. Long wavy deep-auburn hair in five or six separate thick locks down to the waist, a
side-swept fringe. Oval mature face, hazel eyes, sharp eyeliner, red lips, a cocky half smile. A black flat-crowned cowboy hat with a scarlet
band, pushed back so the whole face is visible, with a thin braided chin cord hanging loose.
Figure: athletic, narrow waist, strong curvy hips and thighs, toned back.
Outfit: an opaque scarlet halter bikini top tied at the neck and across the bare back, the tie ends hanging free; a very short open black
leather bolero vest that ends above the ribs, with a row of long fringe along its lower edge; high-cut dark denim swim-style bottoms,
opaque; open black leather chaps strapped to the outside of each thigh with long fringe down the outer side; a wide scarlet
leather gun belt hanging at an angle with brass buckles, cartridge loops and a holster on each hip; black heeled cowboy boots with brass
spurs; short fingerless leather gloves.
Pose: three-quarter back view, standing upright, weight on the right leg, left knee softly bent, looking back over the left shoulder at the
viewer. The left hand rests on the belt at the hip. The right arm hangs out to the side holding a long-barrelled brass and blued-steel
revolver, muzzle pointing down to the ground. The other revolver sits in its holster. Both arms are clearly separated from the torso with
background visible between arm and waist.""",
         safe="Outfit: a scarlet sleeveless western shirt tied at the waist, a short black leather vest with fringe, dark fitted denim trousers under\nblack leather chaps with long fringe, a wide scarlet leather gun belt with two holsters, black cowboy boots with brass spurs, short leather gloves.",
         motion="長髮五六束各自飄、背心流蘇與皮褲流蘇慢半拍跟隨、頸後綁帶與帽繩擺動、槍帶隨換重心傾斜、馬刺小轉。出手動作是拔槍平舉、連開幾槍、槍身後座彈起，再把槍轉一圈插回槍套。",
         edits=[("no-hair-back", "拿掉垂在背後的長髮", "remove all the long hair that hangs behind the shoulders and over the back; paint the bare back, the bikini ties, the vest and the shoulder that were hidden. Keep the hair on the head, the fringe and the face-side strands."),
                ("hair-only-full", "背後長髮補完整", "remove the body, the outfit, the arms, the hat and the face; keep only the complete long hair mass at its original position, painted whole including the part hidden behind head and shoulder, still in separate locks with small gaps near the tips."),
                ("no-hat", "拿掉帽子", "remove the hat and its chin cord; paint the complete crown of the head and the hair the hat used to cover."),
                ("no-vest", "拿掉短背心", "remove the short leather vest and its fringe; paint the shoulder, the bare back and the bikini top's ties underneath. The bikini top stays exactly as it is."),
                ("no-chaps", "拿掉皮套褲", "remove the leather chaps and their fringe from both legs; paint the thighs and boots underneath. The dark denim bottoms stay exactly as they are, with no less coverage."),
                ("no-gunbelt", "拿掉槍帶與槍套", "remove the gun belt, both holsters and the holstered revolver; paint the dark denim bottoms, waist and hips underneath, the bottoms keeping exactly the same cut and coverage."),
                ("no-revolver", "拿掉手上的槍", "remove the revolver that is held in the hand (not the one in the holster); the hand stays in the same place, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂", "remove both arms, both hands and the revolver in the hand completely up to the shoulder joints; paint the full waist, side, belt and shoulder that were hidden behind them."),
                ("no-front-leg", "拿掉前腿", "remove the leg nearer to the viewer completely up to the hip, with its chap and boot; paint the whole other leg, chap and boot that were partly hidden."),
                ("arm-aim", "平舉瞄準（出手關鍵姿勢）", "the arm that holds the revolver is raised sideways to shoulder height, pointing the revolver horizontally out of the picture to the side, elbow slightly soft. The rest of the body is unchanged. Exactly two arms in total; no leftover copy of the old arm."),
                ("arm-recoil", "後座彈起（出手第二拍）", "the same aiming arm after the shot: elbow bent more, wrist kicked up, the barrel tilted about 50 degrees upward. No muzzle flash, no smoke. The rest of the body is unchanged. Exactly two arms in total."),
                ("arm-raise", "舉槍慶祝", "the arm that holds the revolver is raised straight up, barrel pointing to the sky. The rest of the body is unchanged. Exactly two arms in total."),
                ("arm-hat", "壓帽簷（待機小動作）", "the hand that rested on the hip now pinches the brim of the hat with two fingers, elbow out to the side, not covering the face. The rest of the body is unchanged. Exactly two arms in total.")]),
    dict(id="delilah", ref="A-delilah-v2", name="Delilah（步槍手，3/4 正面）", main=_FRAME + """

Character: Delilah, a rifle sharpshooter, about 31. Platinum-blonde hair in one long loose side braid over the front of the shoulder at the
left of the picture, ending at the waist with a midnight-blue ribbon, and a few separate face-framing strands. Long mature face, cool grey-blue
eyes, a small beauty mark under one eye, a lazy confident smile. An ivory cowboy hat with a midnight-blue band and a silver pin, tilted to one side.
Figure: tall, hourglass figure, narrow waist, toned shoulders and long legs.
Outfit: an opaque midnight-blue triangle bikini top with thin straps and a small silver concho in the middle; an open cropped ivory suede jacket sliding off
both shoulders to the elbows, with long fringe along the sleeves; low-waisted ivory suede shorts with full coverage, laced at the sides over
an opaque lining; a slim silver concho chain around the bare waist with loose ends; a dark blue bandana tied loosely around the neck; one
leather thigh strap with rifle cartridges; midnight-blue knee-high cowboy boots with silver stitching and silver spurs; one long leather
shooting glove.
Pose: three-quarter front view, standing relaxed, weight on one leg, one knee softly bent. The gloved hand at the right of the picture rests a
long lever-action rifle on the shoulder, barrel pointing up and back. The other hand hangs out to the side with the thumb hooked in the waist
chain. Both arms are clearly separated from the torso; rifle and hands never cover the face or chest.""",
         safe="Outfit: a fitted opaque midnight-blue sleeveless western blouse, an open cropped ivory suede jacket with fringe worn on the shoulders, ivory\nsuede trousers laced at the sides over a lining, a silver concho belt, a dark blue bandana, knee-high blue boots with silver spurs, one long glove.",
         motion="側辮前後擺、臉旁髮絲飄、袖子流蘇與滑落外套慢半拍、腰鏈與領巾晃動、步槍在肩上輕敲。出手動作是步槍下肩瞄準、擊發、拉一次槓桿再開第二槍。",
         edits=[("no-braid", "拿掉側辮", "remove the long braid and its ribbon completely; paint the neck, shoulder, chest, jacket and bikini top that were hidden. The top keeps exactly the same coverage. Keep the hair on the head and the face-framing strands."),
                ("braid-only", "側辮補完整", "remove everything except the complete braid with its ribbon at its original position, painted whole including the part hidden behind the neck and hat."),
                ("no-hat", "拿掉帽子", "remove the hat; paint the complete crown of the head and the hair the hat used to cover."),
                ("no-jacket", "拿掉滑落的外套", "remove the suede jacket and its fringe; paint the complete bare shoulders, arms, back edge and waist underneath. The bikini top stays exactly as it is."),
                ("no-rifle", "拿掉步槍", "remove the rifle; the gloved hand stays in the same place, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂、外套與步槍", "remove both arms, both hands, the jacket and the rifle completely up to the shoulder joints; paint the full torso, waist and hips that were hidden behind them. The bikini top and shorts stay exactly as they are."),
                ("no-waist-chain", "拿掉腰鏈與領巾", "remove the silver waist chain and the bandana; paint the neck, collarbones, waist and shorts underneath."),
                ("no-front-leg", "拿掉前腿", "remove the leg nearer to the viewer completely up to the hip, with its boot and thigh strap; paint the whole other leg and boot that were partly hidden."),
                ("arm-aim", "舉槍瞄準（出手關鍵姿勢）", "both arms now hold the rifle at shoulder height, aiming horizontally out of the picture to the left, cheek near the stock, face still fully visible. The jacket sleeves follow the arms. Head, torso and legs are unchanged. Exactly two arms in total."),
                ("arm-lever", "拉槓桿（第二槍前）", "the same aiming pose, but the hand at the trigger has swung the rifle's lever fully down and forward, the breech open. Head, torso and legs are unchanged. Exactly two arms in total."),
                ("arm-raise", "單手高舉步槍（慶祝）", "the gloved arm holds the rifle by its middle straight up above the head, the rifle horizontal. The other arm is unchanged. Exactly two arms in total."),
                ("arm-blow", "飛吻（選角與大獎）", "the bare hand at the left of the picture is held palm up just below the chin with fingers together, blowing a kiss, not covering the mouth. The rest of the body is unchanged. Exactly two arms in total.")]),
]
_UP = "Extend the canvas to 1024x2048 by adding 512 empty transparent pixels at the TOP only; the figure stays at exactly the same distance from the bottom and side edges. The raised arm and prop fit completely inside the picture; if this canvas size is not available, make the figure slightly smaller instead, but never crop the arm or the prop. Keep the same figure proportions, "
_SIDE = "Extend the canvas to 1536x1536 by adding 512 empty transparent pixels at the LEFT only; the figure stays at exactly the same distance from the top, bottom and right edges. The stretched arm and gun fit completely inside the picture; if this canvas size is not available, make the figure slightly smaller instead, but never crop them. Keep the same figure proportions, "
_BOTH = "Extend the canvas to 2048x1536 by adding 512 empty transparent pixels at the LEFT and 512 at the RIGHT; the figure stays at exactly the same height and in the centre. The stretched arm and gun fit completely inside the picture; if this canvas size is not available, make the figure slightly smaller instead, but never crop them. Keep the same figure proportions, "
WIDE_EDITS = {
    ("scarlett", "arm-aim"): ("2048×1536", _BOTH), ("scarlett", "arm-recoil"): ("2048×1536", _BOTH), ("scarlett", "arm-raise"): ("1024×2048", _UP),
    ("delilah", "arm-aim"): ("1536×1536", _SIDE), ("delilah", "arm-lever"): ("1536×1536", _SIDE), ("delilah", "arm-raise"): ("1024×2048", _UP),
}
CHAR_EXTRA = [
    ("B-card-scarlett", "選角卡 Scarlett", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter back view looking back at the viewer, the revolver held upright beside her shoulder with the barrel to the sky, a confident smile. Hat and head fully inside the picture with margin above. Background fully transparent.", "A-scarlett-v2"),
    ("B-card-delilah", "選角卡 Delilah", "1024×1280 透明", "The same woman as in the reference, same outfit, hair and light, drawn from the waist up, three-quarter front view, rifle over the shoulder, a confident smile. Hat and head fully inside the picture with margin above. Background fully transparent.", "A-delilah-v2"),
    ("B-poster", "讀取頁雙人海報", "2048×2048 透明", "The two women from the two attached references (attach SD-A-scarlett-v2.png and SD-A-delilah-v2.png) standing back to back, full body, same outfits, hair and light, revolver and rifle both pointing to the sky at the outer sides, a calm confident poster pose, no contact except the shoulders. Feet on one common ground line. Background fully transparent.", "A-scarlett-v2"),
]
SCENE_NOTE = "**人物站位**：盤面偏左，女主角站在畫面右側、盤框外緣，身高約占畫面八成。右側背景在人物身後那一塊保持中低明度、細節少；亮點和會動的物件放在她頭頂上方與最外側，左側則放主要建築。"
SCENE = [
    ("bg-main", "主遊戲背景", "2560×1440 不透明", "Left side: the front of a grand two-storey saloon with a veranda, carved posts and an open dark doorway without doors. Right side: a sheriff's office porch, and behind it the bare timber tower of a windmill without its wheel. Centre: plain dusty street fading into soft red haze, very low detail."),
    ("bg-fg-scarlett", "Scarlett 免費遊戲背景", "2560×1440 不透明", "Same town seen from the same height, now the showdown: a deep scarlet sky, the big sun disc half set far left behind the roofs, long shadows running across the street, tall red canyon walls at the far left and far right. Centre stays plain."),
    ("bg-fg-delilah", "Delilah 免費遊戲背景", "2560×1440 不透明", "Same place and camera at night: midnight-blue sky, a large pale moon high on the right, silver light on the roofs, warm light only inside the windows at the far left and far right. Centre stays plain and dark."),
    ("obj-ridge", "遠景山脊（視差層）", "2560×512 透明", "A long low strip of red mesas and rock towers, flat hazy distance colours, the lower edge fading out to transparency, both ends at the same height."),
    ("obj-door-l", "酒館彈簧門・左扇", "512×1024 透明", "One single left leaf of a pair of saloon batwing doors, seen exactly from the front, louvred wood with a scalloped top, the brass hinge side on the LEFT edge of the leaf. Nothing else, no door frame."),
    ("obj-door-r", "酒館彈簧門・右扇", "512×1024 透明", "One single right leaf of a pair of saloon batwing doors, seen exactly from the front, mirrored partner of a left leaf: louvred wood with a scalloped top, the brass hinge side on the RIGHT edge of the leaf. Nothing else, no door frame."),
    ("obj-lantern", "吊油燈", "512×1024 透明", "One brass oil lantern with clear glass hanging from a short iron hook, the hook at the top centre of the picture as the swing point, the wick visible, NOT lit, no flame, no glow."),
    ("obj-sign", "吊掛木招牌", "1024×768 透明", "A blank carved wooden sign shaped like a wide shield, hanging from two short chains at the top edge, the chains straight and clearly separate from the board. The board is empty."),
    ("obj-windmill", "風車葉輪", "1024×1024 透明", "A farm windmill wheel seen exactly from the front, perfectly round, twelve sheet-metal blades with gaps between them, the hub in the exact centre of the picture. No tower, no tail."),
    ("obj-windmill-tail", "風車尾舵", "768×384 透明", "The flat metal tail vane of a farm windmill with its rod, pointing to the right, the pivot end at the left edge, painted scarlet and weathered, blank."),
    ("obj-banner", "猩紅布幔", "1024×768 透明", "A long scarlet cloth swag hung between two points at the top left and top right corners, soft vertical folds, brass fringe along the free lower edge, front view so the cloth can be animated."),
    ("obj-tumbleweed", "風滾草", "512×512 透明", "One round dry tumbleweed, airy tangle of thin twigs, perfectly round outline so it can roll, centred."),
    ("obj-dust", "地面沙塵帶", "2560×512 透明", "A long low band of soft warm dust with feathered edges, uneven density, fading out completely at both ends and at the top."),
    ("obj-sunbeam", "斜射夕陽光束", "1024×1440 透明", "One broad slanted beam of soft warm sunset light coming from the upper left, edges fading out completely, a little fine dust inside, nothing else."),
    ("obj-hitch", "拴馬欄與木桶（前景）", "1024×768 透明", "A wooden hitching rail with a coiled rope over it and one barrel beside it, sitting on one ground line, the rope's loose end hanging free."),
]
FRAME = [
    ("corner", "左上角件", "512×512 透明", "The top-left corner piece of a rectangular frame: dark tooled leather with a brass corner cap, two dome rivets and scarlet stitching, both arms running to the picture edges with an equal width of 64 px. Transparent background."),
    ("edge-h", "水平邊條", "1024×128 透明", "A horizontal frame strip of dark tooled leather with a thin brass rail and scarlet stitching, both ends tile seamlessly left to right, same thickness as the corner piece. Transparent background."),
    ("edge-v", "垂直邊條", "128×1024 透明", "A vertical frame strip of dark tooled leather with a thin brass rail and scarlet stitching, both ends tile seamlessly top to bottom, same thickness as the corner piece. Transparent background."),
    ("crest", "上緣頂飾", "1024×384 透明", "A symmetrical top ornament for a frame: a pair of spread brass steer horns over a carved leather plate, an empty round recess of 260 px diameter in the exact centre where a turning revolver cylinder will be mounted, two small empty hooks at the left and right ends where lanterns will hang. Transparent background."),
    ("cell", "格子底板", "256×256 不透明", "One square tile of dark saddle leather, very fine grain, slightly lighter in the centre, no border, no stitching, tiles seamlessly."),
    ("divider", "軸分隔條", "64×1024 透明", "A thin vertical braided leather cord with a small brass bead every quarter, tiles top to bottom. Transparent background."),
]
SYMBOLS = [
    ("H1", "雙槍", "Two ornate long-barrelled revolvers crossed, brass frames, blued-steel barrels, carved ivory-coloured grips, a scarlet ribbon tied around the crossing point.", "left revolver without its cylinder, right revolver without its cylinder, two separate cylinders, two hammers, ribbon knot, two ribbon tails", "中獎兩槍先內縮蓄力、向外彈開各轉一圈再交叉回位，彈巢跟著轉、擊鎚扳下；落地槍身互敲一下；待機緞帶尾輕飄。"),
    ("H2", "警長徽章", "A large six-pointed brass sheriff's badge with ball tips and an engraved blank centre disc, pinned on a small scarlet leather patch.", "badge star, centre disc, leather patch, pin, a separate thin highlight band shaped to the star", "中獎徽章從皮片上掀起、繞垂直軸翻一圈、啪地釘回；落地皮片邊角彈動；待機一道光澤慢慢掃過。"),
    ("H3", "牛仔帽", "A scarlet felt cowboy hat in three-quarter view, curled brim, black leather band with a brass buckle, a thin braided chin cord hanging below.", "hat crown with brim, inner brim seen from below, leather band with buckle, chin cord", "中獎帽子往上拋、翻半圈看到帽內、落回時帽簷壓低再彈起；落地帽簷上下拍一次；待機帽繩輕晃。"),
    ("H4", "馬刺靴", "One tall black cowboy boot with scarlet flame stitching in side view, stacked heel, a big brass spur with a round star-shaped rowel.", "boot foot, boot shaft, spur bracket, spur rowel, two pull straps", "中獎鞋跟蹬地兩下、靴筒往後仰、馬刺輪高速轉；落地踩一腳、靴筒皺一下；待機馬刺輪慢轉一格。"),
    ("W-scarlett", "百搭：Scarlett 徽章", "A round brass medallion with a raised rope-pattern rim and scarlet enamel centre: the ivory silhouette profile of a woman with long wavy hair and a cowboy hat, one revolver upright beside her. Silhouette only, no realistic face.", "brass rim, enamel plate, head silhouette with hat, three separate hair locks, revolver", "落地就是收集者：徽章壓低、剪影抬帽、槍管甩向懸賞單；中獎外圈轉一圈、髮束飄起；待機髮束輕飄。"),
    ("W-delilah", "百搭：Delilah 徽章", "The same round brass medallion in silver with a raised rope-pattern rim and midnight-blue enamel centre: the ivory silhouette profile of a woman with a long braid and a cowboy hat, one rifle upright beside her. Silhouette only, no realistic face.", "silver rim, enamel plate, head silhouette with hat, braid, rifle, rifle lever", "落地就是收集者：剪影側身、步槍放平、槓桿拉一下；留場時外圈鎖緊發出銀光；待機辮子輕晃。"),
    ("S", "正午懷錶", "A big open brass pocket watch, the engraved lid raised at the back, cream dial with plain tick marks only and no numerals, two scarlet hands both pointing straight up, a short chain.", "watch case, lid, dial, hour hand, minute hand, crown button, chain", "落地錶蓋彈開、兩針飛轉到正午停住；觸發時錶身跳動敲鐘；待機分針一格一格跳。"),
    ("B-1", "懸賞單・素", "A small portrait sheet of old parchment pinned by one iron nail at the top centre, curled lower corners, a faded brown printed border, a blank oval portrait area with only a hat silhouette, a large empty band across the lower third for a value.", "paper sheet flat without curls, lower left curled corner, lower right curled corner, nail", "落地紙張啪地貼上、下緣捲起再垂下；被收集時中一槍、釘子彈開、整張撕離飛向女主角；待機紙角輕掀。"),
    ("B-2", "懸賞單・銀邊", "The same pinned parchment sheet, a little larger and brighter, with an embossed silver border and a silver star-shaped pin, blank oval with a hat silhouette, a large empty band across the lower third.", "paper sheet flat without curls, lower left curled corner, lower right curled corner, silver pin", "同素單，落地多一次紙面彎折。"),
    ("B-3", "懸賞單・金邊", "The same pinned parchment sheet, the largest, with a thick embossed gold border, a scarlet wax seal with two ribbon tails at the lower right, a gold pin, blank oval with a hat silhouette, a large empty band across the lower third that the seal does not cover.", "paper sheet flat without curls, lower left curled corner, lower right curled corner, gold pin, wax seal, two ribbon tails", "落地先懸停再重重釘上，蠟封緞帶甩動；被收集時蠟封碎開；待機緞帶輕飄。"),
    ("L1", "A", "The letter A as a thick cut-out of tooled dark saddle leather with a brass edge, scarlet stitching and two brass studs.", "leather letter, brass edging, crossbar, two studs", "中獎橫桿像槍機往後拉再彈回；落地下壓；待機鉚釘反光。"),
    ("L2", "K", "The letter K as a thick cut-out of tooled dark saddle leather, same design family, brass edge, orange stitching and two brass studs.", "leather stem, upper arm, lower leg, two studs", "中獎下斜腳踢出再收回；落地左右小晃；待機微晃。"),
    ("L3", "Q", "The letter Q as a thick cut-out of tooled dark saddle leather, same design family, brass edge, blue stitching, its tail a short rope end.", "leather ring, rope tail, brass edging", "中獎圓環滾一圈、繩尾甩成套索再落下；落地滾一下停正；待機繩尾輕擺。"),
    ("L4", "J", "The letter J as a thick cut-out of tooled dark saddle leather, same design family, brass edge, parchment-coloured stitching, hanging from a small hook at the top.", "leather letter, hook, brass edging", "中獎像掛鉤盪起一大圈；落地擺盪一次；待機輕晃。"),
    ("L5", "10", "The number 10 as two thick cut-outs of tooled dark saddle leather, same design family, brass edge, grey stitching.", "digit one, digit zero, two studs", "中獎 1 倒下敲 0、0 轉一圈；落地兩字先後落下；待機 0 微轉。"),
]
PROPS = [
    ("cylinder", "左輪彈巢（空）", "1024×1024 透明", "A revolver cylinder seen exactly from the back, perfectly round and centred so it can rotate around the picture centre, six EMPTY round chambers evenly spaced at the clock positions 12, 2, 4, 6, 8 and 10, brass with blued-steel edges, a plain round hub."),
    ("bullet", "子彈底座（填入彈巢）", "256×256 透明", "The round brass base of one cartridge seen exactly from the back, perfectly round and centred, with a small central primer, no writing. It fits exactly into one chamber of a revolver cylinder."),
    ("bullet-side", "飛行子彈", "512×256 透明", "One brass cartridge lying horizontally, pointing left, seen exactly from the side."),
    ("casing", "彈殼", "256×256 透明", "One empty brass cartridge case standing upright, seen from the side, open at the top."),
    ("level-plate", "收集倍率牌", "768×384 透明", "A small leather and brass name plate with two rivets and a completely empty centre."),
    ("revolver-fp", "Scarlett 特寫槍", "1024×1024 透明", "Scarlett's long-barrelled brass and blued-steel revolver alone, exact side view, barrel pointing left, whole gun visible, the cylinder, the hammer and the trigger clearly readable as separate parts."),
    ("revolver-fp-parts", "Scarlett 特寫槍・分件", "1024×1024 透明", "The same long-barrelled brass and blued-steel revolver taken apart, laid out on one sheet with clear gaps: frame with barrel and an empty window where the cylinder sits, cylinder in side view, hammer, trigger. Each part whole, same scale, same angle."),
    ("rifle-fp", "Delilah 特寫步槍", "1536×768 透明", "Delilah's lever-action rifle alone, exact side view, barrel pointing left, whole gun visible, silver fittings and dark walnut, the lever closed."),
    ("rifle-fp-parts", "Delilah 特寫步槍・分件", "1536×1024 透明", "The same lever-action rifle taken apart, laid out on one sheet with clear gaps: body with barrel and stock, lever, hammer, breech bolt. Each part whole, same scale, same angle."),
    ("hold-ring", "Delilah 留場鎖框", "512×512 透明", "A square rope frame with a silver concho at each corner around an empty square centre, the centre fully transparent."),
    ("noon-lane", "正午重轉的鎖軸框", "256×1280 透明", "A tall narrow frame: two straight leather straps with brass buckles at the top and bottom, the centre completely transparent."),
    ("hole", "彈孔", "256×256 透明", "One small bullet hole punched through parchment, torn curled paper edges around a fully transparent hole, seen exactly from the front."),
    ("poster-torn", "懸賞單撕走後的殘角", "512×512 透明", "What stays on the wall after a parchment sheet was ripped off: one iron nail at the top centre holding a small ragged strip of parchment, the rest of the picture empty. Same scale and nail position as the attached sheet."),
    ("lasso", "正午套索圈", "1024×1024 透明", "One lasso loop seen from the front: a round open loop of pale braided rope with its knot at the bottom centre and a short straight tail hanging down, perfectly round so it can turn, the inside fully transparent."),
    ("coin", "懸賞金幣", "512×512 透明", "One thick gold coin seen exactly from the front, rope-pattern rim, a plain horseshoe relief, no writing."),
]
CEL_CHECKS = """**逐格特效交件前逐格檢查**（不合就重生）：

1. 正面平視，沒有透視、地面或場景。
2. 格線上完全透明（alpha 0），煙霧和光暈在碰到格邊前就淡完，輪廓不會被切成方形。
3. 命中類落在格寬 75% 的圓內；大獎最大那格撐到格寬約 90%，中間 30% 留空給獎牌。
4. 16 格都不同，錨點一致；標明循環的，第 16 格要接得回第 1 格。"""
_F = " Flat front view, no perspective, no ground, no scenery. Smoke, dust and light fade out completely before the cell border; nothing is cut off square."
CELS = [
    ("muzzle", "槍口火光（朝左）", "a revolver muzzle flash shooting to the left from a fixed point at the right side of the cell: pin-prick, hard bright cone, ragged orange petals, curling grey smoke, gone. The gun is not drawn." + _F),
    ("hit-paper", "子彈打中懸賞單", "a bullet striking parchment in the exact centre of the cell: contact flash, paper scraps and dust thrown outwards, scraps fluttering down and fading. The sheet itself is not drawn. Stay inside a circle of 75% of the cell width." + _F),
    ("paper-fly", "懸賞單撕離飛走", "one small parchment sheet torn off its nail, folding, twisting in the air and crumpling as it flies, always centred in its cell; sixteen clearly different folded shapes, no printing on it." + _F),
    ("gunsmoke", "槍煙", "a soft ring of grey-white gun smoke uncurling upwards, widening, thinning, gone." + _F),
    ("dust-land", "落地揚塵", "a low puff of warm dust pushed out to both sides from the bottom centre of the cell, rolling, thinning, gone. The middle stays clear." + _F),
    ("lantern-flame", "油燈火焰循環", "a small teardrop oil-lamp flame swaying gently, seamlessly looping, the last frame flows into the first, the base at the same point near the bottom centre in every frame. No lantern drawn." + _F),
    ("level-up", "彈巢裝滿升級", "a ring of brass sparks and hot orange embers thrown off a fast spinning wheel, tangent streaks turning clockwise, then falling away. The wheel is not drawn; the middle 40% stays empty. Curved streaks only, no star shapes." + _F),
    ("bigwin", "大獎爆發", "a burst behind a win plate: two dust-and-fire plumes shoot out left and right, scarlet cloth shreds and gold coins tumble, embers fall. The middle 30% of the width stays empty." + _F),
    ("coin-spin", "金幣翻轉循環", "the attached gold coin turning once around its vertical axis, seamlessly looping, front face in frame 1, exactly edge-on in frames 5 and 13, back face with the same plain horseshoe relief in frame 9. The coin never leaves the cell centre and keeps its height." + _F),
    ("dust-wall", "過場沙塵牆", "a wall of warm dust rolling in from the left, covering about 90% of the cell and opaque at the peak, then tearing open to the right, with a billowing ragged edge." + _F),
]
UI = [
    ("logo", "Logo「SCARLET DRAW」", "2048×1024 透明", "Game logo with exactly two words, SCARLET above DRAW, bold western slab capitals with long sharp serifs, slightly arched. SCARLET in enamelled scarlet with a brass edge, DRAW in polished brass with fine engraving, one revolver lying horizontally between the two words without covering any letter. The spelling must be exactly SCARLET DRAW. This item may contain these two words and nothing else. Transparent background."),
    ("logo-parts", "Logo 分件", "2048×2048 透明", "The attached logo taken apart on one sheet with clear gaps, same scale and light, each piece whole: the word SCARLET, the word DRAW, the revolver. Transparent background."),
    ("loading-bg", "讀取頁直式背景", "1080×1920 不透明", "The frontier street at sunset seen straight on, a saloon at the left and a windmill tower without a wheel at the right, a huge low sun in the middle distance. Large calm empty area in the middle and lower middle for two characters, a dark clear area at the top for a logo. No swinging doors, no lanterns, no cloth, no windmill wheel."),
    ("loading-bg-wide", "讀取頁橫式背景", "2560×1440 不透明", "The same view as the portrait loading background in landscape, calm in the centre, buildings at the far sides, a dark clear area at the top. No swinging doors, no lanterns, no cloth, no windmill wheel."),
    ("card-1", "三格卡牌 1 背景：High Noon Respin", "1024×1024 不透明", "A close view of a small frontier clock tower against a scarlet sky, a blank round dial plate without hands or numerals high up, rope and rooftops at the outer edges. The middle of the picture stays plain and mid-toned: animated symbols play in front of it. No people."),
    ("card-2", "三格卡牌 2 背景：Scarlett 收集", "1024×1024 不透明", "A weathered plank notice wall in warm sunset light with torn empty paper corners under old nails at the outer edges, a scarlet hat hanging on a peg in the upper left corner and a holstered brass revolver in the lower right corner. The middle of the picture stays plain and mid-toned: animated symbols play in front of it. No people."),
    ("card-3", "三格卡牌 3 背景：Delilah 第二槍", "1024×1024 不透明", "The same plank notice wall at night in cool silver moonlight, an ivory hat hanging on a peg in the upper right corner and a lever-action rifle leaning in the lower left corner. The middle of the picture stays plain and mid-toned: animated symbols play in front of it. No people."),
    ("intro-panel", "三格說明底板", "1024×1024 透明", "A large unrolled sheet of old parchment nailed to a dark wooden board with brass corners, leather rollers at the top and bottom edges clearly separate from the sheet so it can unroll, the middle completely empty."),
    ("card-frame", "選角卡外框", "1024×1536 透明", "An upright frame for a character card: dark carved timber and tooled leather with brass corners, a shallow arch at the top with a pair of small steer horns, a blank brass name plate at the bottom, the inside completely transparent."),
    ("buy-bonus", "Buy 插圖：免費遊戲 100×", "768×768 透明", "A pair of saloon batwing doors swung half open with warm golden light spilling out between them and two parchment bounty sheets blowing through the gap. The two door leaves are clearly separate from each other."),
    ("buy-outlaw", "Buy 插圖：Outlaw Free Spins 300×", "768×768 透明", "A steel strongbox burst open with silver-bordered parchment bounty sheets and gold coins pouring out of it, a scarlet bandana draped over one corner. Box body, lid, sheets and bandana clearly separable."),
    ("buy-legend", "Buy 插圖：Legend Free Spins 500×", "768×768 透明", "A large golden revolver cylinder seen from the back, all six chambers loaded, standing upright in front of two crossed golden revolvers, gold-bordered parchment bounty sheets with scarlet wax seals fanned out behind. Cylinder, revolvers and sheets clearly separable. The richest of the three free spins pictures."),
    ("buy-duel", "Buy 插圖：Duel Spin", "768×768 透明", "A gloved hand in short black leather, drawn from the fingertips to the forearm only, lifting a brass revolver out of a scarlet leather holster, muzzle down. Hand, revolver and holster clearly separable."),
    ("buy-showdown", "Buy 插圖：Showdown Spin", "768×768 透明", "A brass revolver and a lever-action rifle crossed over a thick stack of gold-bordered parchment bounty sheets with a scarlet wax seal. Each item clearly separable."),
    ("buy-boost", "Buy 插圖：High Noon Boost", "768×768 透明", "Three open brass pocket watches with plain tick marks and no numerals, all hands pointing straight up, overlapping in a fan, warm light behind them. Each watch clearly separable."),
    ("fg-plate", "免費遊戲進場牌", "1536×768 透明", "A wide carved wooden saloon sign in a brass and leather frame, hanging from two short chains at the top, a revolver at the left end and a rifle stock at the right end, a large empty centre."),
    ("win-plate", "大獎牌", "1536×768 透明", "A wide trophy plate more lavish than the saloon sign: a giant engraved brass belt buckle with spread steer horns on top, scarlet ribbon tails at both sides, a large empty centre."),
    ("win-plate-parts", "大獎牌分件", "2048×2048 透明", "The attached trophy plate taken apart on one sheet with clear gaps, same scale and light, each piece whole: belt buckle plate, left horn, right horn, left ribbon tail, right ribbon tail. Transparent background."),
    ("win-plate-super", "大獎牌・第二級", "1536×768 透明", "The attached trophy plate one tier richer: same buckle, same outline of the empty centre, same position and scale; add one rearing brass horse relief at each end. Transparent background."),
    ("win-plate-mega", "大獎牌・第三級", "1536×768 透明", "The attached trophy plate two tiers richer: same outline of the empty centre, same position and scale; two crossed revolvers behind the horns and longer double scarlet ribbon tails. Transparent background."),
    ("win-plate-epic", "大獎牌・第四級", "1536×768 透明", "The attached trophy plate three tiers richer: same outline of the empty centre, same position and scale; crossed revolvers, a fan of gold-bordered blank bounty sheets behind the horns and a rim of gold coins along the bottom. Transparent background."),
    ("win-plate-max", "大獎牌・最高級", "1536×768 透明", "The attached trophy plate in its final tier: same outline of the empty centre, same position and scale; solid polished gold with scarlet enamel, wide golden horns, crossed golden revolvers, a large loaded revolver cylinder as the crown, heavy scarlet drapery at both ends. Clearly the most precious of the set. Transparent background."),
    ("fs-counter", "免費遊戲次數牌", "824×622 透明", "A hanging leather and carved wood plate with brass corners and two short straight chains at the top edge, a large completely empty dark centre for a word and two numbers. Plate and chains clearly separate."),
    ("tally-plate", "收集計分牌", "1024×320 透明", "A wide low strip of dark tooled leather with brass end caps shaped like cartridge bases, a completely empty dark centre for a running amount, thinner and quieter than the trophy plate."),
    ("gauge-empty", "讀取計・空彈帶", "2048×256 透明", "A straight horizontal scarlet leather cartridge belt seen exactly from the front with a brass buckle at the left end and EXACTLY twelve equal empty cartridge loops evenly spaced along it. No cartridges."),
    ("gauge-round", "讀取計・單顆子彈", "128×256 透明", "One brass cartridge standing upright, tip up, seen exactly from the side, sized to sit in one loop of a leather cartridge belt. Only one cartridge, nothing else."),
]
UI_REF = {"logo-parts": "G-logo", "win-plate-parts": "G-win-plate", "win-plate-super": "G-win-plate", "win-plate-mega": "G-win-plate",
          "win-plate-epic": "G-win-plate", "win-plate-max": "G-win-plate", "gauge-round": "G-gauge-empty"}
PROP_REF = {"poster-torn": "E-B-1", "revolver-fp-parts": "F-revolver-fp", "rifle-fp-parts": "F-rifle-fp", "revolver-fp": "A-scarlett-v2", "rifle-fp": "A-delilah-v2"}
CEL_REF = {"coin-spin": "F-coin"}
