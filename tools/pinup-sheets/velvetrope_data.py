from hotlap_data import FACE_EDITS as _FACE
PREFIX, TITLE, DATE, SPEC = "VR", "VELVET ROPE 時尚之夜", "2026-12-24", "VELVET_SPEC.md"
FOLDER, ART_FILE = "VelvetRope時尚之夜", "VELVET_美術生圖需求單.md"
AGES = "Noemi 約 27 歲、Sloane 約 31 歲"
LIMITS = f"""- 明確成年的臉型與比例，{AGES}。
- 高級訂製服的性感，靠露背、開衩、剪裁與姿態。布料一律不透明，不畫內衣造型，不特寫也不誇大胸部與臀部。
- 時尚站姿與自信眼神，不做性暗示動作或表情。
- 被拒生時換成該項附的「保守版」，還是不行就回報，不要自己改設計。"""
BANS = "真人長相；真實品牌的字標、花押字、格紋、紅色鞋底或包款特徵；可讀的文字與招牌。"
LIGHT = "香檳金舞台主光從左前上方，洋紅邊光從右側，陰影是深梅紫，不用純黑。"
PALETTE = [("底色：黑梅紫", "`#140b16`、`#221327`、`#3a2140`"), ("香檳金", "`#e9c98a`"), ("洋紅", "`#d81e6a`"), ("象牙白", "`#f6ecdf`"),
           ("Noemi 專屬", "琥珀舞台光 `#ffd27a`"), ("Sloane 專屬", "閃光燈冷白 `#dfe8ff`"), ("曝光標籤三級", "銀灰／香檳金／洋紅")]
CHAR_STYLE = """High-end mobile game character illustration, semi-realistic painterly style, clean fine line art, soft airbrushed gradients, crisp
specular highlights on satin, patent leather and gold. Warm champagne key light from the upper front-left, magenta rim light from the right
on hair, shoulders and arms, shadows a deep plum, never pure black. High-fashion magazine editorial mood: elegant, confident, glamorous adult
woman with mature facial features and natural adult proportions, about 7.5 heads tall. Fully drawn hands with five fingers, hands never cover
the face. Evening wear with opaque fabric. Original character, not a likeness of any real person. No brand logo, no monogram, no tattoos, no
text, no watermark."""
PROP_STYLE = """High-end mobile slot game art, semi-realistic painterly style matching a glamorous high-fashion character illustration: clean
fine line art, soft airbrushed gradients, rich small material details, crisp specular highlights, patent leather with deep reflections, brushed
champagne gold, black lacquer, liquid satin, dense velvet. Champagne-gold stage light from the upper front-left, magenta rim light from the
right, shadows tinted deep plum, never pure black. Palette: black plum, champagne gold, magenta, ivory. Original design, no brand look, no
monogram, no text, no letters, no numbers, no logo, no watermark, no people."""
SCENE_STYLE = """Scene: a private couture show late at night, inside a tall dark hall. A glossy black mirror runway, heavy magenta velvet
curtains, black-and-gold lighting trusses, slim gold posts joined by velvet ropes, light haze in the air. Luxurious, intimate, inviting. No
audience, no people, no brand signs."""
FACE_EDITS = _FACE
_FULL = """Full body standing pose, the whole figure from the top of the hair to the soles of the shoes fits inside the canvas with a small margin,
centred, nothing else in the picture except the items described.
"""
CHARS = [
    dict(id="noemi", name="Noemi（超模，3/4 正面）", main=_FULL + """
Character: Noemi, a runway model, about 27. Deep warm brown skin, very long straight glossy black hair with a centre part falling behind the
shoulders to the waist, high cheekbones, dark brown eyes, champagne-gold eye shadow, a calm self-assured look with a slight smile.
Outfit: a floor-length couture evening gown in liquid champagne-gold satin: halter neckline, open back, fitted waist, one long side slit that
shows one leg from mid-thigh, and a long flowing train that pools to the right of the picture. Long slim gold drop earrings, one wide gold
cuff, gold high-heeled sandals. A long narrow magenta silk scarf runs behind her back and over both forearms, its ends hanging free.
Pose: three-quarter front view, a runway stop at the end of the catwalk: weight on one leg, the other leg stepping softly forward through the
slit, shoulders relaxed, chin level. One hand rests on the waist, the other arm hangs a little away from the body holding the scarf. Both arms
are clearly separated from the torso with background visible between arm and waist.""",
         safe="Outfit: a floor-length couture evening gown in liquid champagne-gold satin with a high neckline, long fitted bodice, a modest slit below the\nknee and a long flowing train; long slim gold drop earrings, one wide gold cuff, gold high-heeled sandals, a long narrow magenta silk scarf.",
         motion="長髮、裙襬拖尾和絲巾分段飄動，耳環慢半拍；待機換重心。出手動作是抬手往旁一揮，把聚光燈帶到指定的軸。",
         edits=[("no-hair-back", "拿掉垂在背後的長髮", "remove all the long hair that hangs behind the shoulders and beside the arms; paint the neck, shoulders and gown that were hidden. Keep the hair on the head and the strands that frame the face."),
                ("hair-only", "長髮補完整", "remove the body, gown, arms, scarf and face; keep only the complete long hair mass, painted whole including the hidden part."),
                ("no-scarf", "拿掉絲巾", "remove the magenta scarf completely; paint the arms and gown that were hidden. The hand that held it stays in place, relaxed, all five fingers complete."),
                ("scarf-only", "絲巾補完整", "remove everything except the complete magenta scarf, painted whole including the part hidden behind the back."),
                ("no-arms", "拿掉雙臂與絲巾", "remove both arms, the cuff and the scarf completely up to the shoulder joints; paint the full waist, side and gown that were hidden."),
                ("no-train", "拿掉拖尾", "remove the long train so the gown ends at the ankles in a simple hem; paint the floor-length skirt, legs and shoes that were hidden."),
                ("train-only", "拖尾補完整", "remove everything except the complete satin train, painted whole including the part hidden by the legs."),
                ("arm-gesture", "抬手指燈（出手關鍵姿勢）", "the arm that held the scarf is raised to shoulder height and sweeps out to the side, palm open as if presenting; the scarf slides along the arm; the rest of the body is unchanged."),
                ("arms-up", "雙手舉起（大獎關鍵姿勢）", "both arms are raised gracefully above the head, holding the scarf stretched between the hands; the rest of the body is unchanged.")]),
    dict(id="sloane", name="Sloane（攝影師，3/4 正面）", main=_FULL + """
Character: Sloane, a fashion photographer, about 31. Fair skin with light freckles, chin-length wavy copper hair with a deep side part, grey-green
eyes, sharp black eyeliner, dark red lipstick, an amused knowing half smile.
Outfit: a sharply tailored ivory tuxedo jacket worn closed with one button, deep V lapels in black satin over a black satin top, slim black
high-waisted trousers, black pointed high heels. A long fine gold chain necklace with a small round pendant, one black leather glove on the
hand that holds the camera, a slim gold belt.
Prop: an original vintage press camera in black lacquer and champagne gold with a round reflector flash on top, on a thin leather strap that
hangs in a loose loop. No brand name on it.
Pose: three-quarter front view, standing relaxed with the weight on one leg, turned slightly towards the left of the picture. One hand holds the
camera up beside the shoulder, clear of the face; the thumb of the other hand rests on the belt. Both arms are clearly separated from the
torso with background visible between arm and waist.""",
         safe="Outfit: a sharply tailored ivory tuxedo jacket buttoned over a black high-neck top, black satin lapels, slim black high-waisted trousers,\nblack pointed high heels, a long fine gold chain necklace, one black leather glove, a slim gold belt.",
         motion="短髮、外套下襬、相機背帶和項鍊跟隨；待機換重心、轉一下對焦環。出手動作是把相機舉到眼前按快門，閃光燈亮起。",
         edits=[("no-hair-front", "拿掉前側頭髮", "remove the wavy hair in front of the ears and over the cheek; paint the ear, cheek, neck and collar that were hidden. Keep the hair on top and behind the head."),
                ("hair-only", "頭髮補完整", "remove the body, clothes, arms, camera and face; keep only the complete hair, painted whole including the hidden part."),
                ("no-camera", "拿掉相機與背帶", "remove the camera and its strap; the gloved hand stays in the same place as a relaxed open grip, all five fingers complete; paint the shoulder and jacket that were hidden."),
                ("camera-only", "相機與背帶補完整", "remove everything except the camera with its flash and strap, painted whole including the part hidden by the hand."),
                ("no-arms", "拿掉雙臂與相機", "remove both arms, the glove and the camera completely up to the shoulder joints; paint the full jacket, waist and hip that were hidden."),
                ("no-jacket-hem", "拿掉外套下襬", "shorten the jacket so it ends at the waist; paint the belt and trousers that were hidden."),
                ("no-front-leg", "拿掉前腿", "remove the leg nearer to the viewer completely up to the hip; paint the whole other trouser leg and shoe that were partly hidden."),
                ("arm-shoot", "舉相機拍攝（出手關鍵姿勢）", "the camera is raised in front of one eye, held by the gloved hand, the other hand supports the lens; the free eye and the smile stay visible; the rest of the body is unchanged."),
                ("arm-cheer", "高舉相機（大獎關鍵姿勢）", "the gloved hand lifts the camera high above the head, the other hand is open at shoulder height; the rest of the body is unchanged.")]),
]
_SAME = "Same outfit, hair and light as in the reference. Head fully inside the picture with margin above. Background fully transparent."
CHAR_EXTRA = [
    ("B-card-noemi", "選角卡 Noemi", "1024×1280 透明", "The same woman as in the reference, drawn from the waist up, three-quarter front view, the magenta scarf over one arm, a calm self-assured smile. " + _SAME, "A-noemi"),
    ("B-card-sloane", "選角卡 Sloane", "1024×1280 透明", "The same woman as in the reference, drawn from the waist up, three-quarter front view, the camera held beside the shoulder, an amused half smile. " + _SAME, "A-sloane"),
    ("B-poster", "讀取頁雙人海報", "2048×2048 透明", "The two women from the two attached references (attach VR-A-noemi.png and VR-A-sloane.png) standing side by side as colleagues backstage, full body, the gown's train flowing to the outside, the camera on the other outside. Feet on one common ground line. " + _SAME, "A-noemi"),
]
SCENE = [
    ("bg-main", "主遊戲背景：伸展台", "2560×1440 不透明", "Left side: a tall gathered magenta velvet curtain with gold tassels, in front of it a black-and-gold studio light on a tripod, switched on and aimed inwards. Right side: a gold-and-black lighting truss tower, below it two slim gold posts joined by a velvet rope. Floor: glossy black runway with soft vertical reflections. Centre: plain dark plum haze, very low detail."),
    ("bg-fg-noemi", "Noemi 免費遊戲背景：壓軸走秀", "2560×1440 不透明", "The same hall and camera at the finale: warm amber light, rows of round footlights along both edges of the runway, long gold satin drapes at the far left and far right, soft light shafts from above. Centre stays plain."),
    ("bg-fg-sloane", "Sloane 免費遊戲背景：攝影棚暗房", "2560×1440 不透明", "The same camera angle inside a photo studio with a darkroom mood: deep red-magenta safelight, hanging film strips and blank square prints on lines at the far left, a large softbox and a silver umbrella light at the far right. The prints show only abstract light shapes. Centre stays plain."),
    ("obj-lamp-stand", "左側燈架", "768×1440 透明", "One black-and-gold studio spotlight on a tall tripod, barn doors open, lens glowing softly, no beam (the beam is a separate layer)."),
    ("obj-rope-posts", "右側絨繩立柱", "1024×768 透明", "Two slim polished gold posts with round tops joined by a thick magenta velvet rope with gold hooks, the rope hanging in one deep curve."),
    ("obj-curtain-l", "過場絨幕左片", "1280×1440 透明", "The left half of a heavy magenta velvet stage curtain, full height, deep vertical folds, gold fringe along the bottom, straight at the left picture edge, softly rippled along its right edge. Even folds so it can slide sideways."),
    ("obj-curtain-r", "過場絨幕右片", "1280×1440 透明", "The right half of the same curtain, mirrored composition: straight at the right picture edge, softly rippled along its left edge."),
    ("obj-valance", "過場絨幕上緣", "2560×384 透明", "The top valance of the same curtain: a row of swagged magenta velvet with gold fringe and gold rope, spanning the whole width, transparent below."),
    ("obj-film", "垂掛底片", "512×1440 透明", "Two long strips of developed film hanging from a thin line at the top, slight curl, frames hold only abstract light and dark shapes."),
    ("obj-prints", "夾在線上的相片", "1024×512 透明", "Four blank square photo prints clipped to a thin line with small gold clips, each at a slightly different angle, surfaces show only soft light gradients."),
    ("obj-haze", "舞台薄霧帶", "2560×512 透明", "A long low band of soft plum and champagne stage haze with feathered edges, fading out at both ends."),
    ("obj-petals", "飄落花瓣與金箔條", "1024×512 透明", "Eight separate pieces clearly apart from each other: four magenta rose petals in different positions and four short curled champagne-gold foil ribbons."),
]
FRAME = [
    ("corner", "左上角件", "512×512 透明", "The top-left corner piece of a rectangular frame: black lacquer bar with a brushed champagne-gold inner edge, a small gold hinge-like clasp wrapped around the corner, both arms running to the picture edges with an equal width of 64 px. Transparent background."),
    ("edge-h", "水平邊條", "1024×128 透明", "A horizontal black lacquer bar with a brushed champagne-gold inner edge and one thin magenta velvet inlay, both ends tile seamlessly left to right, same thickness as the corner piece. Transparent background."),
    ("edge-v", "垂直邊條", "128×1024 透明", "A vertical black lacquer bar with a brushed champagne-gold inner edge and one thin magenta velvet inlay, both ends tile seamlessly top to bottom, same thickness as the corner piece. Transparent background."),
    ("crest", "上緣頂飾", "1024×384 透明", "A symmetrical top ornament for a frame: an empty oval black lacquer plate with a gold rim, a tied magenta velvet rope with two tassels falling to the left and right. Transparent background."),
    ("cell", "格子底板", "256×256 不透明", "One square tile of dark plum quilted velvet, very low contrast, slightly lighter in the centre, no border, tiles seamlessly."),
    ("divider", "軸分隔條", "64×1024 透明", "A thin vertical brushed-gold line on black lacquer, tiles top to bottom. Transparent background."),
]
SYMBOLS = [
    ("H1", "高跟鞋", "One magenta patent-leather high-heeled pump seen from the side and slightly above, toe pointing left, slim tall black-and-gold heel, black sole, a small sculpted gold clasp on the toe, deep glossy reflections.", "shoe body, heel, sole, toe clasp", "中獎原地走兩步、鞋跟點地、轉半圈亮相；落地鞋跟先到、鞋尖再拍下；待機鞋跟輕點一下。"),
    ("H2", "手拿包", "A small structured evening clutch in hammered champagne gold with a black enamel panel and a round jewelled snap, a thin gold chain draped in front, slightly open so a corner of magenta silk shows.", "front flap, bag body, jewelled snap, chain, silk corner", "中獎扣子彈開、包口張開、絲巾抽出一截再收回；落地包蓋震一下；待機鍊子輕晃。"),
    ("H3", "太陽眼鏡", "Oversized cat-eye sunglasses with a black lacquer frame, gold hinges and dark plum gradient lenses that reflect two soft stage lights, seen from the front at a slight tilt, temples half open.", "front frame, left lens, right lens, left temple, right temple", "中獎鏡腳張開、往下滑再推回、鏡片掃過反光；落地鏡腳抖動；待機反光慢慢移動。"),
    ("H4", "口紅", "An open lipstick standing upright: a fluted champagne-gold case with a black lacquer band and a tall magenta lipstick bullet with a clean slanted tip, its cap standing beside it.", "bullet, inner tube, case, cap", "中獎蓋子彈起、膏體旋出、畫一筆後轉回；落地膏體上下彈一次；待機膏體旋出半圈。"),
    ("W-noemi", "百搭：Noemi 徽章", "A round champagne-gold satin medallion with a black lacquer rim: an amber-gold silhouette profile of a woman with very long straight hair and long drop earrings, a magenta scarf curling around the lower edge. Silhouette only, no realistic face.", "rim, plate, silhouette, scarf", "中獎徽章翻面兩圈、絲巾繞一圈；落地邊框一震；待機絲巾末端輕飄。"),
    ("W-sloane", "百搭：Sloane 徽章", "The same round medallion in silver-white with a black lacquer rim shaped like a camera lens ring: an ivory silhouette profile of a woman with a chin-length wavy bob, aperture blades around the edge. Silhouette only, no realistic face.", "lens ring, aperture blades, plate, silhouette", "中獎光圈葉片收起再全開、閃一下；落地鏡圈轉小格；待機光圈緩慢開合一次。"),
    ("S", "貴賓邀請函", "An ivory envelope with gold edges, half open, a black invitation card with a gold border sliding out of it, a large magenta wax seal pressed with a simple rope-knot shape, warm light glowing from inside the envelope. The card is blank.", "envelope back, card, envelope front, flap, wax seal, inner light", "落地封蠟亮一下；兩張到位後鎖軸等第三張；第三張落地時所有邀請卡一起滑出、封蠟彈開；待機卡片微微上下。"),
    ("L1", "A", "The letter A as a thick brushed champagne-gold sculpted letter with a black lacquer side and a small bevel, mounted on a rounded square backing of deep magenta velvet with a thin gold piping.", "letter face, velvet backing, piping", "中獎字母跳離底牌、左右擺臂走一步；落地歪一下；待機高光掃過一次。"),
    ("L2", "K", "The letter K, same design family, plum velvet backing.", "letter stem, letter arms, velvet backing, piping", "中獎斜臂往外一甩再收回；落地斜臂抖動；待機高光掃過一次。"),
    ("L3", "Q", "The letter Q, same design family, dark teal velvet backing.", "letter ring, Q tail, velvet backing, piping", "中獎圓環轉一圈、尾巴甩動；落地滾正；待機尾巴輕點。"),
    ("L4", "J", "The letter J, same design family, dark bronze velvet backing.", "letter, velvet backing, piping", "中獎像衣架一樣勾住盪兩下；落地擺一次；待機輕晃。"),
    ("L5", "10", "The number 10, same design family, charcoal velvet backing.", "digit one, digit zero, velvet backing, piping", "中獎 1 與 0 先後跳起交換節奏；落地先後落下；待機 0 微轉。"),
]
PROPS = [
    ("lamp", "軸上聚光燈（燈頭）", "512×512 透明", "A compact moving stage light seen from the front, black lacquer housing with gold trim and a large round lens facing down towards the viewer, lens glowing warm champagne, no beam."),
    ("lamp-yoke", "軸上聚光燈（吊架）", "512×512 透明", "Only the U-shaped gold yoke and the small rail clamp that would hold the stage light from the reference, empty in the middle, same scale and angle as VR-F-lamp.png."),
    ("rail", "燈軌", "1024×96 透明", "A slim horizontal black-and-gold lighting rail, both ends tile seamlessly left to right."),
    ("beam", "聚光燈光柱", "512×1440 透明", "A soft vertical shaft of warm champagne light, narrow at the top and as wide as the picture at the bottom, feathered edges, faint haze inside, strongest near the top, fading out before the bottom. Light only, no object."),
    ("mult-plate", "倍率吊牌", "384×320 透明", "A small hanging garment tag shape: black lacquer with a brushed gold rim, a gold eyelet and a short magenta silk cord at the top, large empty centre for a value."),
    ("wild-reel", "整軸百搭", "320×1600 透明", "A tall narrow banner of liquid champagne-gold satin, exactly 1 to 5 proportions, black lacquer bar at the top and bottom, in the middle an amber silhouette of a woman in a long gown with a train, posing on a runway. Silhouette only, no face details."),
    ("vf-corner", "取景框角", "256×256 透明", "The top-left corner bracket of a camera viewfinder frame: a thick rounded L shape in cold white light with a thin champagne-gold inner line, arms running to the right and bottom picture edges. Nothing else."),
    ("vf-focus", "對焦標記", "256×256 透明", "Four small cold-white focus brackets facing the centre with a tiny ring in the middle, everything else transparent."),
    ("photo-border", "相片白框", "1024×1024 透明", "The white border of one square instant photo with slightly curled lower corners and a soft shadow, the whole inside area fully transparent."),
    ("tag-1", "曝光標籤一級", "256×160 透明", "A short piece of film strip with sprocket holes along the top and bottom, silver-grey, empty dark centre for a value."),
    ("tag-2", "曝光標籤二級", "256×160 透明", "The same film-strip tag in champagne gold, empty dark centre for a value."),
    ("tag-3", "曝光標籤三級", "256×160 透明", "The same film-strip tag in glowing magenta with a gold rim, empty dark centre for a value."),
    ("rope-lane", "安可重轉：鎖軸絨繩框", "320×1600 透明", "A tall narrow frame, exactly 1 to 5 proportions: two slim gold posts at the left and right edges with round tops, a magenta velvet rope with gold hooks across the bottom and another across the top, warm light inside, centre fully transparent."),
    ("foil", "大獎金箔條", "1024×512 透明", "Six separate curled ribbons of champagne-gold foil and magenta silk in different shapes, clearly apart from each other."),
]
CELS = [
    ("lamp-on", "聚光燈點亮", "a round stage lens switching on, seen from the front: dark glass, a small warm filament glow, a soft flare that overshoots, then a steady warm lens."),
    ("satin-wild", "緞面掃過變百搭", "a ribbon of liquid champagne satin sweeps across a square from the lower left to the upper right, covers it completely in the middle frames, then slides off and thins out into a few loose threads."),
    ("flash-pop", "閃光燈", "a camera flash: a soft cold-white bloom that fills the centre, stretches slightly sideways, then a warm afterglow fading unevenly. No star shape, no hard rings."),
    ("develop", "相片顯影", "a blank square print slowly developing: pale grey surface, dark tones creep in from the edges, a warm sheen crosses it, the print lifts slightly and dissolves."),
    ("rope-clip", "絨繩扣上", "a gold rope hook swings in from the left and snaps shut on a round post, a small shake runs through the velvet rope, everything comes to rest."),
    ("lip-stroke", "口紅畫一筆", "one bold glossy magenta lipstick stroke painted from left to right with a slightly rough end, the shine travels along it, then it fades from left to right."),
    ("silk-burst", "大獎絲綢爆發", "a burst behind a win plate: long pieces of magenta silk and gold foil unfold to the left and right, billow, then sink slowly. The centre stays empty."),
]
UI = [
    ("logo", "Logo「VELVET ROPE」", "2048×1024 透明", "Game logo with exactly two words in two lines, VELVET above ROPE, in elegant high-contrast fashion-magazine serif capitals of brushed champagne gold with a black lacquer edge; a thick magenta velvet rope with gold hooks loops behind the letters and ends in one tassel. The spelling must be exactly VELVET ROPE. This item may contain these two words and nothing else. Transparent background."),
    ("loading-bg", "讀取頁直式背景", "1080×1920 不透明", "The entrance of the show seen straight on: half-open magenta velvet curtains, warm light between them, gold posts with velvet ropes at both sides, glossy black floor. Large calm empty area in the middle and lower middle for two characters, dark clear area at the top for a logo."),
    ("loading-bg-wide", "讀取頁橫式背景", "2560×1440 不透明", "The same view as the portrait loading background in landscape, calm in the centre, curtains and ropes at the far sides, dark clear area at the top."),
    ("card-1", "三格卡牌 1：安可重轉", "1024×1024 透明", "Two ivory invitations with magenta seals standing behind a velvet rope between gold posts, and an empty glowing place between them waiting for a third."),
    ("card-2", "三格卡牌 2：Noemi 的聚光燈", "1024×1024 透明", "One stage light pouring a warm beam onto a tall banner of champagne-gold satin on a black mirror floor."),
    ("card-3", "三格卡牌 3：Sloane 的快門", "1024×1024 透明", "A vintage press camera in black lacquer and gold with its flash glowing, a fan of three blank square prints sliding out below it."),
    ("fg-plate", "免費遊戲進場牌", "1536×768 透明", "A wide black lacquer plate with a brushed gold rim, magenta velvet curtain folds gathered at both ends, large empty centre."),
    ("win-plate", "大獎牌", "1536×768 透明", "A wide ceremonial plate more lavish than the entry plate: a sculpted gold bow above, magenta silk ribbons flowing below, two small stage lights at the ends, large empty centre."),
    ("buy-noemi", "功能選單插圖：Noemi", "768×768 透明", "A magenta silk scarf thrown over a lit stage light, warm amber glow."),
    ("buy-sloane", "功能選單插圖：Sloane", "768×768 透明", "The vintage press camera from card 3 seen from the front with its flash firing softly, cold white glow."),
    ("buy-boost", "功能選單插圖：加倍機率", "768×768 透明", "Three ivory invitations with magenta seals fanned out and rising, warm glow behind them."),
    ("buy-finale", "功能選單插圖：免費遊戲", "768×768 透明", "Magenta velvet curtains opening onto a brightly lit black runway."),
    ("info-head", "說明頁頁首", "2048×384 不透明", "A wide low strip of the hall: curtains at the far left, gold posts and rope at the far right, plain dark plum in the centre."),
]
