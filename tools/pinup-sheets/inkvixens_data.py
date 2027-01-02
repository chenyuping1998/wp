PREFIX, TITLE, DATE, SPEC = "IV", "INK VIXENS 刺青姐妹", "2027-01-02", "INKVIXENS_SPEC.md"
FOLDER, ART_FILE = "InkVixens刺青姐妹", "INKVIXENS_美術生圖需求單.md"
CHAR_SHEET = ""
AGES = "Sable 約 30 歲、Ruby 約 28 歲"
LIMITS = f"""- 明確成年的臉型、體型與比例，{AGES}。
- **人物要很性感，這是本款的賣點**：布料少、剪裁貼身，大方露出肩、腰腹、髖側與大腿，用沙漏曲線、挺拔的正面站姿和自信眼神把魅力做足。
- 覆蓋度以泳裝為下限。胸前與下身一律由不透明布料或皮革遮住，不透視、不走光、不用丁字褲剪裁。定稿之後，後續每張圖都不能比定稿更少。
- 不彎腰撅臀、不張腿、不做性暗示動作或表情。
- 被拒生時換成該項附的「保守版」，還是不行就回報，不要自己改設計。"""
BANS = ("競品《Wet Ink》的粉紫霓虹與卡通線條；自家其他款的人物（紅銅色大波浪、牛仔帽、高馬尾、白金長髮）；刺青裡的文字、數字、宗教圖像、幫派或仇恨符號、"
        "骷髏、真人肖像、真實刺青師的作品；真實器材品牌；流血、傷口、針刺進皮膚的特寫；香菸、酒、藥物；粉紫霓虹燈管。")
LIGHT = "工作燈暖白光從左前上方，一道青綠色轉印燈光從右後方勾邊，陰影是帶藍的深墨綠，不用純黑。"
PALETTE = [("主色：轉印青綠", "`#6fe0cf`、深一階 `#1f9a8c`"), ("珊瑚紅", "`#ff8c7a`、深一階 `#b4233c`"), ("舊黃銅", "`#d0952f`"), ("墨藍", "`#46579f`"),
           ("深墨底", "`#0c1417`、`#16262b`、`#27414a`"), ("紙與膚色感米白", "`#f4e6d2`"), ("Sable 專屬", "黑＋青綠"), ("Ruby 專屬", "珊瑚紅＋黃銅"),
           ("高獎固定色（染色特效會用同一色）", "H1 `#b4233c`、H2 `#d0952f`、H3 `#1f9a8c`、H4 `#46579f`")]
COVER_NOTE = "遊戲封面見 [INKVIXENS_封面需求單.md](INKVIXENS_封面需求單.md)，人物定稿後開始。音效見 [INKVIXENS_音效需求單.md](INKVIXENS_音效需求單.md)，現在就能開工。"
APPROVED = "2027-01-02 定稿：Sable 用 `IV-A-sable.png`，Ruby 用 `IV-A-ruby-v2.png`（身形較修長的版本，第一版 `IV-A-ruby.png` 停用）。A 段不用再生，B 段和封面一律附這兩張當參考圖。編輯時人物位置、大小、比例要跟參考圖完全一樣。"

MOTION = """## 0-1. 動態製作規格（每張都適用，不合就重生）

本案每張圖進遊戲後都會動，所以**先想怎麼動，再決定怎麼畫**。人物是一張張圖層綁加權網格，獎圖與背景物件拆件掛骨，特效用逐格。

**1. 人物站姿（做 Spine 用，兩位都一樣）**
- **身體正面朝前**，頭、肩、骨盆都朝鏡頭，肩線和骨盆線接近水平。不要 3/4 側身、不要回頭、不要扭腰。
- **雙臂離開身體**：上臂從肩膀往外張約 30–40 度，手肘微彎，手臂跟腰之間留一大塊看得見的空隙。手不叉腰、不貼大腿、不擋身體。
- **雙腿分開**：腳距約與肩同寬，兩腿從大腿到靴子之間都看得到空隙，不交叉、不前後重疊。膝蓋與腳尖朝前，兩腳站在同一條地面線。
- 四肢不要朝鏡頭伸（不做透視縮短），上臂、前臂、大腿、小腿的長度都看得完整。
- 肩、肘、腕、頸、腰、髖、膝、踝看得清楚，不被頭髮、飾品、流蘇或道具蓋住。
- 長髮放在身後，從頸側與腰側露出來，不壓在肩膀或手臂上。瀏海與臉旁髮絲另成一束。
- 道具只碰到手，不跟身體、頭髮重疊。
- 性感靠身材比例、剪裁、刺青和表情，不靠扭轉或遮疊的姿勢。

**2. 造型要能拆**
- 會動的部件（頭髮、綁帶、工具鏈、電線、燈臂、紙張、珠簾）輪廓清楚，跟後面的東西有色差，不互相沾黏或融在一起。
- 長條狀會飄的部件根部固定、末端自由，中間不打結、不纏繞別的部件。
- 每個轉軸位置看得見：燈臂關節、吊鉤、風扇中心、刺青機的擊錘與針管。

**3. 被擋住的地方要補完**
- 分件圖裡每一件都是完整的，被別件蓋住的部分也要畫。
- 關節處（肩、肘、腕、頸、膝、腰）往相鄰部件裡多畫 30–50 px，轉動時才不會露縫。
- 背景底圖**不要畫**會動的物件，該處留完整的牆面或櫃子；物件在 C 段各自單獨出圖。

**4. 留動作空間**
- 物件離畫布邊緣至少 6%。會甩、會彈開的方向再多留一些。
- 伸手、甩墨這類最大姿勢用加大畫布，手、道具和頭髮不能碰邊。

**5. 光影不要鎖死動作**
- 部件自己的明暗畫在部件上；**不要把 A 部件的影子畫到 B 部件上**，影子由程式加。
- 發光（燈泡、燈箱、魚缸）跟本體分開，本體只畫沒亮的樣子，光由程式或逐格特效加。
- 不畫動態模糊、殘影或速度線。

**6. 刺青要跟著身體動**（本款特有）
- 刺青是畫在皮膚上的平面圖案，順著肌肉弧度走，**不凸起、不發光、不飄離皮膚**。
- 肩、肘、腕、頸、腰、大腿根、膝各留一圈約兩指寬的乾淨皮膚，主要圖案不跨關節。關節轉動時圖案才不會扯開。
- 同一位人物的刺青位置、圖案、線條粗細，在定稿與所有編輯圖裡必須一模一樣。這是 B 段最容易走樣的地方。

**7. 同一張定稿到底**
- 同一件東西的定稿、分件、姿勢圖，大小、角度、光向、線條粗細要一致，才能無縫切換。
- 左右一律指**畫面的左右**。

**8. 這些圖之後會怎麼動**（畫的時候照這張表留料）

| 部位 | 做法 | 畫圖要配合 |
|---|---|---|
| Sable 長直髮 | 髮根固定的骨鏈 4–6 節，像重布料一樣整片晃，髮尾慢半拍 | 身後分成 5–6 片，片跟片之間看得到間隙，髮尾齊平 |
| Ruby 捲髮 | 每大團一根彈簧骨，上下彈 | 分成 6–8 團，團跟團之間有縫，不跟頭巾黏住 |
| 綁帶、頭巾尾、圍裙帶、工具鏈 | 每排一組網格，根部跟著衣服，末端甩 | 根部排成清楚的線，末端散開 |
| 呼吸、換重心 | 胸腔起伏、骨盆左右移、膝蓋輪流微彎，4 秒循環 | 兩腿分開、腰側與大腿根線條連續，不被道具切斷 |
| 眨眼、笑、專注 | 五官局部變形加中段交疊 | 7 張表情的臉型、頭部角度、髮絲完全一致 |
| 出手、大獎 | 換成姿勢圖的手臂，身體跟著反作用力 | 肩膀位置和手套袖口寬度跟定稿一致 |
| 刺青 | 大獎時顏色沿線條流過一遍 | 靠「拿掉刺青」那張跟定稿相減取得圖案，兩張除刺青外要一致 |
| 獎圖 | 各自專屬的中獎小戲、落地、待機 | 照每張圖附的「動作」留轉軸與空間 |
| 背景物件 | 魚游、燈擺、紙飄、風扇轉、珠簾晃 | 單獨出圖，轉軸位置照提示詞 |

人物的動態重點是頭髮、綁帶、表情、刺青和全身重心，不做胸臀單獨晃動，所以**不用**另交胸部或臀部圖層。

## 0-2. 尺寸

標示的尺寸是目標。生圖工具給不了那個像素時，**長寬比對了就照原始輸出交**，不要自己放大、縮小或補邊，Claude 會處理。逐格特效一定要是 4×4 正方形。
"""

CHAR_STYLE = """High-end mobile game character illustration, semi-realistic anime style, clean fine line art, soft cel shading with smooth
airbrushed gradients, crisp specular highlights on leather, brass and steel. Warm white work-lamp key light from the upper front-left, a
thin teal rim light from the back-right on hair, shoulders and arms, shadows a deep blue-green ink tone, never pure black. Glamorous, very
attractive pin-up poster mood, adult woman with mature facial features and adult proportions, about 7.5 heads tall. Fully drawn hands with
five fingers, hands never cover the face or body. Rig-ready front view for 2D skeletal animation: body, head, shoulders
and hips face the viewer squarely, shoulder line and hip line level, both arms held away from the torso, both legs apart, no limb overlapping
the torso or another limb, no foreshortening, all joints clearly visible. Bold, revealing studio outfit with swimwear-level coverage in opaque materials, no nudity, no
see-through fabric, no suggestive act. Her tattoos are flat ink on the skin that follows the body's curves, original motifs only (serpent,
swallow, peony, leaves, waves), no letters, no numbers, no religious or gang symbols, no skulls, no portraits; a clean band of bare skin is
left at each shoulder, elbow, wrist, waist, hip and knee joint. Built for animation: hair in separate readable locks, straps and ties each with a
clean silhouette and not tangled together, no cast shadow of one part painted onto another, no motion blur. Original character design, no
text, no logo, no brand marks, no watermark."""
PROP_STYLE = """High-end mobile slot game art, semi-realistic painterly style matching a glamorous tattoo-studio character illustration:
clean fine line art, soft airbrushed gradients, crisp specular highlights, black lacquer, blackened steel, aged brass, glass ink bottles,
cream flash paper, teal transfer paper. Warm white lamp light from the upper front-left, thin teal rim from the back-right, shadows a deep
blue-green ink tone, never pure black. Palette: teal, coral red, aged brass, ink blue, cream, deep petrol. Built for animation: clear
silhouette, moving parts readable and separable, no motion blur, no speed lines, no glow baked in. Original design, no text, no letters, no
numbers, no logo, no brand marks, no watermark, no people, no skulls, no pink or purple neon."""
SCENE_STYLE = """Scene: a stylish old tattoo studio after closing time. Deep petrol walls with dark wood panelling, aged brass fittings, a
black-and-cream tiled floor, tall cabinets, calm teal light from a transfer light-table mixing with warm lamp light. Glamorous and
atmospheric, clean and well kept, not grimy. Keep plenty of readable mid-tones: this is a moody room, not a black one. This is a background
plate for animation: leave out every movable object (no hanging lamps, no fans, no paper sheets, no bead curtain, no fish, no loose cables)
and paint complete wall, cabinet or floor where they would be."""

FACE_EDITS = [
    ("eyes-half", "半閉眼（眨眼中間格）", "the eyelids are half closed; same eye position and make-up."),
    ("eyes-closed", "閉眼", "both eyes are gently closed, lashes resting; same eye position and make-up."),
    ("mouth-smile", "笑（露齒）", "a warm open smile showing the upper teeth; eyes and head unchanged."),
    ("face-joy", "大笑（中獎）", "a big delighted laugh, open mouth with teeth, cheeks raised, eyes bright and slightly narrowed."),
    ("face-wow", "驚喜（大獎）", "eyebrows raised, eyes wide, lips parted in happy surprise."),
    ("face-focus", "專注（下筆前）", "a focused look, brows slightly lowered, lips closed with a small confident corner smile."),
    ("face-wink", "眨單眼", "one eye winks, a small closed-mouth smile."),
]
_FRAME = """Full body standing pose, the whole figure from the top of the hair to the soles of the boots fits inside the canvas with a small
margin, centred, nothing else in the picture."""
_TWO = " Head, torso, hair, tattoos and legs are unchanged. Exactly two arms in total; no leftover copy of the old arm."
CHARS = [
    dict(id="sable", name="Sable（割線師，正面站姿）", main=_FRAME + """

Character: Sable, a line-work tattoo artist, about 30. Very long, perfectly straight, glossy jet-black hair to the waist with a blunt
micro-fringe high above the brows and ONE narrow silver-white streak beside the face; the long hair hangs BEHIND her body in five or six
separate flat panels with even blunt ends, seen at both sides of the neck and waist, never lying over the shoulders or arms. Sharp mature face
with high cheekbones, light olive skin, cool grey-green eyes, winged eyeliner, deep wine lips, one raised eyebrow, a slow challenging half smile.
Figure: a striking hourglass, full bust, very narrow toned waist, full round hips, long strong thighs.
Tattoo: the showpiece, fine black line-work with a few teal accents. A long elegant serpent between peonies climbing one side of the torso over
the ribs to just below the collarbone at the right of the picture; a matching peony and serpent-tail piece on the outer thigh at the right of the
picture; a black floral half sleeve on the upper arm at the left of the picture. Plenty of bare skin between the lines.
Outfit: an opaque black halter bikini top with full coverage of the chest, two slim straps crossing over the bare midriff; low-waisted, very short
black leather hot shorts with full coverage, laced at both hips over an opaque lining, the lace ends hanging free; a slim aged-brass tool chain
low around the hips with loose ends; one leather thigh strap; black thigh-high leather boots with a stiletto heel and front lacing; fitted
short black gloves.
Pose: exact front view, standing upright and symmetrical like a rigging reference but with confident glamorous presence. Head upright, facing the
viewer, eyes on the viewer. Shoulders and hips level and square to the viewer. Feet shoulder-width apart, legs straight and relaxed, a clear
gap of background between the legs from upper thigh to boots, toes forward, both feet on one ground line. Both upper arms open outwards about
35 degrees from the body with softly bent elbows, a wide gap of background between each arm and the waist. The hand at the left of the picture holds a slim
pen-style black and brass tattoo machine like a pencil out to the side, its needle tip pointing down and to the left, touching nothing but the
hand. The other hand is open and relaxed, all five fingers readable.""",
         safe="Outfit: a fitted opaque black sleeveless halter top that ends at the waist, high-waisted black leather trousers laced\nat the sides over an opaque lining, a slim brass tool chain around the hips, black heeled ankle boots, fitted short black gloves. The torso\nand thigh tattoos are covered by clothes; the black floral half sleeve stays.",
         motion="身後長直髮整片像絲緞晃，髖側綁帶、工具鏈慢半拍跟隨，胸腔與腰腹隨呼吸起伏，骨盆左右換重心。出手動作是筆轉半圈握正、手臂伸向盤面，一筆拉過去再挑起收針。",
         edits=[("no-hair-back", "拿掉身後的長髮", "remove all the long hair that hangs behind the neck, shoulders, arms and waist, leaving empty transparent background there; paint the complete neck and shoulder edges. Keep the hair on top of the head, the micro-fringe and the strands next to the face."),
                ("hair-only-full", "身後長髮補完整", "remove the body, outfit, arms, face, fringe and face-side strands; keep only the complete long back hair at its original position, painted whole including the part hidden behind head, neck and torso, still in separate flat panels with small gaps near the ends."),
                ("no-tattoo", "拿掉全部刺青", "remove every tattoo from the skin and paint clean natural skin with exactly the same shading, muscles and light. The outfit, hair, face and pose stay exactly as they are."),
                ("no-chain", "拿掉工具鏈與腿環", "remove the brass hip chain with its loose ends and the thigh strap; paint the shorts, hips and thigh underneath. The shorts keep exactly the same cut and coverage."),
                ("no-machine", "拿掉手上的刺青機", "remove the tattoo machine; the gloved hand stays in the same place, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂", "remove both arms, both hands and the machine completely up to the shoulder joints; paint the complete shoulder edges, sides, waist and hair that were hidden behind them, continuing the torso tattoo. The outfit stays exactly as it is."),
                ("arm-hip", "空手叉腰（待機小動作）", "the free hand, the one WITHOUT the machine, now rests on the hip with the elbow pointing out to the side, a clear triangle of background between arm and waist, not covering the tattoo." + _TWO),
                ("arm-draw", "伸手下針（出手關鍵姿勢）", "the arm that holds the machine is stretched out to the LEFT of the picture at chest height, elbow slightly soft, holding the machine like a pencil with the needle tip pointing left and slightly down, as if setting it on a wall." + _TWO),
                ("arm-flick", "挑起收針（出手第二拍）", "the same arm after finishing a long stroke: stretched to the LEFT and lifted to just above shoulder height, wrist turned up, the needle tip pointing up and to the left. No ink in the air." + _TWO),
                ("arm-raise", "舉起刺青機慶祝", "the arm that holds the machine is raised straight up above the head, needle pointing to the ceiling." + _TWO),
                ("arm-hair", "撥頭髮（待機小動作）", "the free hand, the one without the machine, is raised to brush the hair beside the head with two fingers, elbow out to the side, not covering the face." + _TWO)]),
    dict(id="ruby", ref="A-ruby-v2", name="Ruby（上色師，正面站姿）", main=_FRAME + """

Character: Ruby, a color tattoo artist, about 28. Big bouncy shoulder-length curls, dark chocolate brown at the roots turning vivid coral red at
the ends, in six to eight separate round masses beside and behind the head and neck, resting behind the shoulders and never over the arms, held up by a knotted cream-and-coral patterned headscarf with two short free ends on top of
the head. Round mature face with dimples, warm golden-brown skin, bright hazel eyes, coral lipstick, a generous open smile. Gold hoop earrings.
Figure: a curvy hourglass, full bust, narrow waist, soft toned midriff, full hips and thighs.
Tattoo: rich saturated color work. A full sleeve on the arm at the right of the picture with swallows, orange peonies and teal waves; a
flowering branch climbing one side of the waist over the ribs; a large peony with leaves on the front of the thigh at the left of the picture. Plenty
of bare skin between the pieces.
Outfit: an opaque coral-red bikini-style top with a sweetheart neckline, knotted in front, wide straps, full coverage of the chest; very short
high-waisted dark denim hot shorts with brass buttons and full coverage; a cropped black leather half apron ending at the upper thigh, tied low on the hips and split high
at both sides so the thighs show, its long ties hanging free, two small color bottles in its pocket loops; coral platform ankle boots with brass
buckles; one fitted black glove on the hand at the left of the picture.
Pose: exact front view, standing upright and symmetrical like a rigging reference but with confident glamorous presence. Head upright, facing the
viewer, eyes on the viewer. Shoulders and hips level and square to the viewer. Feet shoulder-width apart, legs straight and relaxed, a clear
gap of background between the legs from upper thigh to boots, toes forward, both feet on one ground line. Both upper arms open outwards about
35 degrees from the body with softly bent elbows, a wide gap of background between each arm and the waist. The gloved hand at the left of the
picture is held out to the side, palm up, with a small open round glass pot of coral ink standing on it, touching nothing but the hand. The tattooed
arm at the right of the picture hangs open to the side with a relaxed hand, all five fingers readable.""",
         safe="Outfit: a fitted opaque coral-red cropped blouse with short sleeves knotted at the waist, high-waisted dark denim trousers rolled at the\nankle, a cropped black leather half apron with long ties, coral platform ankle boots, one fitted black glove. The arm sleeve tattoo stays;\nthe waist and thigh tattoos are covered by clothes.",
         motion="捲髮一團團上下彈、頭巾尾與胸前結的布尾輕甩、圍裙帶和耳環慢半拍、骨盆左右換重心。出手動作是手腕一轉，把墨盅往盤面潑出去，再收手笑。",
         edits=[("no-hair", "拿掉頭巾以下的捲髮", "remove all the loose curls beside the face, on the neck and on the shoulders; paint the neck, ears with the hoop earrings, shoulders and the back edge that were hidden. Keep the headscarf and the hair on top of the head."),
                ("hair-only-full", "捲髮補完整", "remove the body, outfit, arms, face and headscarf; keep only the complete curly hair at its original position, painted whole including the part hidden behind the head, neck and scarf, still in separate round masses with small gaps."),
                ("no-scarf", "拿掉頭巾", "remove the headscarf and its free ends; paint the complete crown of the head with the curls the scarf used to cover."),
                ("no-tattoo", "拿掉全部刺青", "remove every tattoo from the skin and paint clean natural skin with exactly the same shading, muscles and light. The outfit, hair, face and pose stay exactly as they are."),
                ("no-apron", "拿掉半截圍裙", "remove the leather half apron, its ties and the two bottles; paint the denim shorts, hips and thighs underneath, continuing the thigh tattoo. The shorts keep exactly the same cut and coverage."),
                ("no-pot", "拿掉手上的墨盅", "remove the glass ink pot; the gloved hand stays in the same place, palm up, relaxed, all five fingers complete."),
                ("no-arms", "拿掉雙臂", "remove both arms, both hands and the ink pot completely up to the shoulder joints; paint the full torso, waist, hips and apron that were hidden behind them, continuing the waist tattoo. The top and shorts stay exactly as they are."),
                ("arm-hip", "空手叉腰（待機小動作）", "the free hand, the one WITHOUT the ink pot, now rests on the hip with the elbow pointing out to the side, a clear triangle of background between arm and waist, not covering the tattoo." + _TWO),
                ("arm-fling", "潑墨（出手關鍵姿勢）", "the gloved arm is swung out to the LEFT of the picture at shoulder height, almost straight, the small glass pot tipped over towards the left in the hand. The pot is empty, no ink in the air." + _TWO),
                ("arm-windup", "蓄力（潑墨前一拍）", "the gloved arm is drawn back across the waist with the elbow bent, the pot held level close to the hip at the right, the hand not covering the chest." + _TWO),
                ("arm-raise", "高舉墨盅慶祝", "the gloved arm holds the pot straight up above the head." + _TWO),
                ("arm-blow", "飛吻（選角與大獎）", "the tattooed free hand is held palm up just below the chin with fingers together, blowing a kiss, not covering the mouth." + _TWO)]),
]
_UP = "Extend the canvas to 1024x2048 by adding 512 empty transparent pixels at the TOP only; the figure stays at exactly the same distance from the bottom and side edges. The raised arm and prop fit completely inside the picture; if this canvas size is not available, make the figure slightly smaller instead, but never crop the arm or the prop. Keep the same figure proportions, "
_SIDE = "Extend the canvas to 1536x1536 by adding 512 empty transparent pixels at the LEFT only; the figure stays at exactly the same distance from the top, bottom and right edges. The stretched arm and prop fit completely inside the picture; if this canvas size is not available, make the figure slightly smaller instead, but never crop them. Keep the same figure proportions, "
WIDE_EDITS = {
    ("sable", "arm-draw"): ("1536×1536", _SIDE), ("sable", "arm-flick"): ("1536×1536", _SIDE), ("sable", "arm-raise"): ("1024×2048", _UP),
    ("ruby", "arm-fling"): ("1536×1536", _SIDE), ("ruby", "arm-raise"): ("1024×2048", _UP),
}
CHAR_EXTRA = [
    ("B-card-sable", "選角卡 Sable", "1024×1280 透明", "The same woman as in the reference, same outfit, hair, tattoos and light, drawn from the hips up, front view, shoulders square to the viewer, the torso tattoo clearly visible, the tattoo machine held upright out beside her shoulder, arms clear of the body, a slow challenging smile. Head and hair fully inside the picture with margin above. Background fully transparent.", "A-sable"),
    ("B-card-ruby", "選角卡 Ruby", "1024×1280 透明", "The same woman as in the reference, same outfit, hair, tattoos and light, drawn from the hips up, front view, shoulders square to the viewer, one hand on the hip, the small ink pot held out on the other palm, arms clear of the body, a big warm smile. Head, curls and scarf fully inside the picture with margin above. Background fully transparent.", "A-ruby-v2"),
    ("B-poster", "讀取頁雙人海報", "2048×2048 透明", "The two women from the two attached references (attach IV-A-sable.png and IV-A-ruby-v2.png), full body, same outfits, hair, tattoos and light. Both in front view standing side by side facing the viewer, Sable at the left, Ruby at the right, a clear gap between them so each can be cut out alone, machine held out at the far left, ink pot held out on the palm at the far right, legs apart, a confident glamorous poster pose. Feet on one common ground line. Background fully transparent.", "A-sable"),
]
SCENE_NOTE = "**人物站位**：盤面偏左，女主角站在畫面右側、盤框外緣，身高約占畫面八成。右側背景在人物身後那一塊保持中低明度、細節少；亮點和會動的物件放在她頭頂上方與最外側，左側則放魚缸與燈箱。**背景不能太暗**，縮圖也要看得出是哪裡。"
SCENE = [
    ("bg-main", "主遊戲背景", "2560×1440 不透明", "Left side: a tall built-in aquarium alcove framed in aged brass, drawn EMPTY of fish and plants with only calm teal water, and below it a wooden counter. Right side: a tall cabinet with glass doors and rows of small ink bottles in the far outer part, plain petrol wall beside it. Centre: plain wall and tiled floor fading into soft teal haze, very low detail."),
    ("bg-fg-sable", "Sable 免費遊戲背景", "2560×1440 不透明", "The private line-work room of the same studio, same camera height: a wide glowing teal transfer light-table wall at the far left, black lacquer screens painted with a fine cream line-work serpent at the far right, cool teal mood with small warm accents. Centre stays plain and calm. Bright enough to read every shape."),
    ("bg-fg-ruby", "Ruby 免費遊戲背景", "2560×1440 不透明", "The color room of the same studio, same camera height, in warm coral and brass light: shelves of glass pigment jars in coral, amber, teal and blue at the far left, a tall arched window with golden late light and a painted peony mural at the far right. Centre stays plain and calm."),
    ("obj-koi-1", "錦鯉・珊瑚與白", "1024×512 透明", "One elegant koi carp, cream and coral red, seen exactly from the side, swimming to the right, body straight, fins and long tail spread and clearly separate from the body."),
    ("obj-koi-2", "錦鯉・墨藍與金", "1024×512 透明", "One elegant koi carp, ink blue and brass gold, seen exactly from the side, swimming to the right, body straight, fins and long tail spread and clearly separate from the body."),
    ("obj-plants", "水草（三株分開）", "1024×1024 透明", "Three separate tall ribbon-like water plants side by side with clear gaps, each rooted at the bottom edge with free upper ends, teal to deep green, upright so they can sway."),
    ("obj-lamp-arm", "伸縮工作燈・燈臂", "1024×1024 透明", "The two-part swing arm of a brass studio lamp, both straight arm sections laid out separately with a clear gap, round joints at every end, no lamp head, no cable."),
    ("obj-lamp-head", "伸縮工作燈・燈頭", "512×512 透明", "The bell-shaped brass head of a studio lamp seen from the side, tilted down to the left, its round joint at the upper right, the bulb visible and NOT lit, no glow."),
    ("obj-pendant", "吊燈", "512×1024 透明", "One pendant lamp with an opal glass globe and brass cap on a straight cord, the cord's fixing point at the top centre of the picture as the swing point, NOT lit, no glow."),
    ("obj-flash-1", "掛圖紙・蛇", "512×768 透明", "One sheet of cream flash paper hanging from a small brass clip at the top centre, an original black and teal line drawing of a coiled serpent on it, lower corners slightly curled, front view. No writing."),
    ("obj-flash-2", "掛圖紙・燕子", "512×768 透明", "One sheet of cream flash paper hanging from a small brass clip at the top centre, an original drawing of two swallows in coral and ink blue on it, lower corners slightly curled, front view. No writing."),
    ("obj-flash-3", "掛圖紙・牡丹", "512×768 透明", "One sheet of cream flash paper hanging from a small brass clip at the top centre, an original drawing of a peony in coral and brass yellow on it, lower corners slightly curled, front view. No writing."),
    ("obj-fan-cage", "壁扇・外罩與底座", "768×768 透明", "The round brass wire cage and wall bracket of an old fan seen exactly from the front, perfectly round, the blades missing so the picture shows through between the wires."),
    ("obj-fan-blades", "壁扇・葉片", "768×768 透明", "Four aged-brass fan blades on a round hub seen exactly from the front, perfectly symmetrical, the hub in the exact centre of the picture."),
    ("obj-beads", "珠簾（一小段）", "512×1280 透明", "Six separate straight strings of small glass and brass beads hanging side by side from a short brass rod at the top, clear gaps between the strings, lower ends free, front view."),
    ("obj-bottles", "墨水瓶組（前景）", "1024×768 透明", "Five small glass ink bottles of different heights standing on one ground line with clear gaps, filled with coral, amber, teal, ink blue and black ink, brass caps, no labels."),
    ("obj-pedal", "踏板與電線（前景）", "1024×512 透明", "A round brass foot pedal on the floor with one thick black cable leaving it in a single loose curve to the right, the cable's far end free."),
    ("obj-haze", "地面薄霧帶", "2560×512 透明", "A long low band of soft teal-grey haze with feathered edges, uneven density, fading out completely at both ends and at the top."),
]
FRAME = [
    ("corner", "左上角件", "512×512 透明", "The top-left corner piece of a rectangular frame: black lacquer with a blackened steel edge, one fine inlaid brass serpent curling around the corner, one brass screw, both arms running to the picture edges with an equal width of 64 px. Transparent background."),
    ("edge-h", "水平邊條", "1024×128 透明", "A horizontal frame strip of black lacquer with a blackened steel edge and one thin inlaid brass and teal line, both ends tile seamlessly left to right, same thickness as the corner piece. Transparent background."),
    ("edge-v", "垂直邊條", "128×1024 透明", "A vertical frame strip of black lacquer with a blackened steel edge and one thin inlaid brass and teal line, both ends tile seamlessly top to bottom, same thickness as the corner piece. Transparent background."),
    ("crest", "上緣頂飾", "1024×384 透明", "A symmetrical top ornament for a frame: a pair of spread brass and teal-enamel swallow wings with a completely empty round recess of 220 px diameter in the exact centre where a spinning machine rotor will be mounted. No bird body, no head. Transparent background."),
    ("crest-rotor", "頂飾轉子", "512×512 透明", "A small round brass machine flywheel seen exactly from the front, perfectly round, five curved spokes, a teal enamel hub in the exact centre."),
    ("cell", "格子底板", "256×256 不透明", "One square tile of deep petrol stained leather, extremely fine grain, slightly lighter in the centre, no border, tiles seamlessly."),
    ("divider", "軸分隔條", "64×1024 透明", "A thin vertical blackened-steel rod with a small brass collar every quarter, tiles top to bottom. Transparent background."),
]
_L = " as one thick, slightly curvy hand-lettered cut-out in the style of classic sign painting: a polished aged-brass rim around a recessed enamel face, black lacquer sides, no serifs thinner than a finger. This item may contain only this one letter or number."
SYMBOLS = [
    ("H1", "刺青機", "An ornate coil tattoo machine standing at a slight angle: crimson enamel and brass frame, two round coils, a spring hammer, a grip tube with the needle tip at the lower left. Main colour crimson #b4233c.", "frame, two coils, hammer with spring, thumb screw, grip tube, needle bar", "中獎擊錘連打、線圈發顫、整機往上竄一下再用針尖在空中劃一道弧落回；落地擊錘彈一下；待機擊錘輕敲一次。"),
    ("H2", "燕子", "A swallow in full flight seen from the side and slightly below, both wings spread, long forked tail, in polished golden amber enamel with cream breast and fine black line-work. Main colour amber gold #d0952f.", "body with head, near wing, far wing, left tail feather, right tail feather, small ribbon in the beak", "中獎振翅飛起、繞格子一圈、收翅俯衝落回；落地翅膀往下壓再張開；待機尾羽開合。"),
    ("H3", "心與匕首", "A plump glossy heart in teal enamel pierced from the upper right to the lower left by an ornate brass dagger, a narrow blank cream ribbon wrapped once around it. Clean and ornamental, no blood. Main colour teal #1f9a8c.", "heart left half, heart right half, whole heart, dagger handle with guard, dagger blade, ribbon front band, two ribbon tails", "中獎匕首抽出、翻一圈、插回時心臟脹大彈兩下；落地心跳一下；待機緞帶尾輕飄。"),
    ("H4", "藍玫瑰", "One full rose seen from the front at a slight angle, ink-blue petals with fine pale edges, three brass-green leaves. Main colour ink blue #46579f.", "inner bud, middle petal ring, outer petal ring, three separate leaves, short stem", "中獎花瓣收成花苞再一圈一圈轉開；落地外圈花瓣震一下；待機葉子輕動。"),
    ("W-sable", "百搭：Sable 徽章", "A thick round black-lacquer and brass medallion with a teal enamel centre: the cream silhouette profile of a woman with very long straight hair and a short blunt fringe, a pen-style tattoo machine upright beside her. Silhouette only, no realistic face.", "brass rim, enamel plate, head silhouette, three separate hair panels, tattoo machine", "出場是針線割過後蓋上來：外圈轉一圈扣住、髮片甩一下；中獎刺青機畫一圈；待機髮片輕晃。"),
    ("W-ruby", "百搭：Ruby 徽章", "The same thick round medallion in black lacquer and brass with a coral enamel centre: the cream silhouette profile of a woman with big round curls and a knotted headscarf, a small ink pot beside her. Silhouette only, no realistic face.", "brass rim, enamel plate, head silhouette with scarf, four separate curl masses, ink pot", "落地外圈扣住、捲髮彈兩下；中獎墨盅翻一圈；待機頭巾尾輕動。"),
    ("S", "墨水瓶（Scatter）", "A grand faceted crystal ink bottle with a tall brass serpent-shaped stopper, filled with luminous clear teal ink, a blank brass plate on the front, standing upright. The biggest and brightest of all symbols.", "glass bottle empty, ink volume, brass stopper, blank plate, two flying ink drops", "落地瓶身一頓、裡面的墨晃起來；期待時墨水翻騰；觸發瓶塞彈開、墨往上噴；待機墨面緩緩搖。"),
    ("L1", "A", "The letter A" + _L + " Enamel colour coral.", "brass rim, enamel face, lacquer side, crossbar", "中獎橫桿像針一樣往左抽出再彈回；落地下壓；待機琺瑯反光。"),
    ("L2", "K", "The letter K" + _L + " Same design family as the other letters. Enamel colour olive green.", "brass rim of the stem, upper arm, lower leg, enamel faces", "中獎下斜腳踢出再收回；落地左右小晃；待機微晃。"),
    ("L3", "Q", "The letter Q" + _L + " Same design family as the other letters, its tail a small curling ink stroke. Enamel colour plum brown.", "brass rim ring, enamel ring, ink-stroke tail", "中獎圓環滾一圈、尾巴像筆觸甩出去再勾回；落地滾一下停正；待機尾巴輕擺。"),
    ("L4", "J", "The letter J" + _L + " Same design family as the other letters, hanging from a small brass ring at the top. Enamel colour slate blue.", "letter, hanging ring, enamel face", "中獎像掛飾盪一大圈；落地擺盪一次；待機輕晃。"),
    ("L5", "10", "The number 10 as two separate thick cut-outs, each" + _L[3:] + " Same design family as the letters. Enamel colour cream grey.", "digit one, digit zero, two enamel faces", "中獎 1 倒下敲 0、0 轉一圈；落地兩字先後落下；待機 0 微轉。"),
]
PROPS = [
    ("machine", "飛行的刺青機（割線用）", "1024×1024 透明", "A slim pen-style tattoo machine in black lacquer and brass seen exactly from the side, lying diagonally from the upper right to the lower left at exactly 45 degrees, the needle tip at the lower left. Whole machine visible."),
    ("machine-parts", "飛行的刺青機・分件", "1024×1024 透明", "The attached machine taken apart, laid out on one sheet with clear gaps: body, grip with two rings, needle cone, needle. Each part whole, same scale, same 45 degree angle."),
    ("pot", "Ruby 的墨盅（空）", "512×512 透明", "One small round clear glass ink pot with a brass rim, empty, seen from the side."),
    ("ink-stroke", "墨線（可拉長）", "2048×128 透明", "One perfectly straight horizontal stroke of fresh black ink, even thickness, slightly wet with one thin soft highlight along the upper edge, both ends tile seamlessly left to right. Nothing else."),
    ("ink-stroke-ends", "墨線起筆與收筆", "1024×256 透明", "Two short ends of the attached ink stroke with a clear gap between them: at the left a rounded start with a tiny pool, at the right a tapered lifted finish. Same thickness as the attached stroke."),
    ("stencil-lane", "轉印紙（鎖軸）", "256×1280 透明", "A tall strip of semi-translucent teal transfer paper covering one reel, small cream corner registration marks in the four corners, the middle 80% very light and see-through (about 25% opacity) so symbols behind it stay readable. No writing."),
    ("stencil-curl", "轉印紙捲角", "512×512 透明", "The lower end of a strip of teal transfer paper peeling up in one smooth curl towards the viewer, pale paper back visible, the same width as the attached strip."),
    ("back-plate", "背部刺青・空白背", "1024×1536 透明", "The bare back of an adult woman seen exactly from behind, standing upright, cropped from the base of the neck to just below the waist, dark hair pinned up out of the way, arms relaxed and cropped at the picture edges, a high opaque black leather waistband across the bottom of the picture. Elegant, glamorous, clean natural skin with soft light and a clear spine line. No tattoo, no face. This plate may contain this one figure."),
    ("back-lines", "背部刺青・線稿", "1024×1536 透明", "ONLY the tattoo, no skin and no body: one large original back piece drawn in fine black line-work that fits exactly on the attached back. It reads from top to bottom in FIVE stacked horizontal sections of equal height, one main motif in each: 1 a swallow with spread wings, 2 a rose, 3 a heart with a dagger, 4 a peony with leaves, 5 waves. One long serpent winds down through all five sections and joins them. Clear gaps at the four section borders, crossed only by the serpent. Everything between the lines fully transparent."),
    ("back-color", "背部刺青・上色完成", "1024×1536 透明", "Exactly the attached tattoo drawing, every line in exactly the same place, now fully colored with rich flat tattoo color: amber swallow, ink-blue rose, teal heart with brass dagger, coral peony, teal and blue waves, black and coral serpent. ONLY the tattoo, no skin, no body."),
    ("back-frame", "背部刺青・面板外框", "1024×1536 透明", "An upright rectangular panel frame in black lacquer and aged brass, slim sides, a blank brass plate at the top and another at the bottom for program text, the inside completely transparent."),
    ("coin", "黃銅代幣", "512×512 透明", "One thick aged-brass token seen exactly from the front, a fine rope-like ink-line rim, a plain swallow relief, no writing."),
]
PROP_REF = {"machine-parts": "F-machine", "ink-stroke-ends": "F-ink-stroke", "stencil-curl": "F-stencil-lane", "back-lines": "F-back-plate", "back-color": "F-back-lines"}
CEL_CHECKS = """**背部刺青三張要疊得準**：`back-plate`、`back-lines`、`back-color` 依序生，後一張附前一張。程式會沿線條逐格露出線稿，滿一段再露出那一段的顏色，所以線稿與上色稿的線必須完全重合。`back-plate` 被拒生時，換成「a cream practice skin stretched on a wooden frame, cut in the outline of a back」，線稿照樣疊上去。

**逐格特效交件前逐格檢查**（不合就重生）：

1. 正面平視，沒有透視、地面或場景。
2. 格線上完全透明（alpha 0），墨滴和霧在碰到格邊前就淡完，輪廓不會被切成方形。
3. 命中類落在格寬 75% 的圓內；大獎最大那格撐到格寬約 90%，中間 30% 留空給獎牌。
4. 16 格都不同，錨點一致；標明循環的，第 16 格要接得回第 1 格。
5. 標「白色」的特效只用白到淺灰，由程式染成四種墨色，不要畫成彩色或黑色。"""
_F = " Flat front view, no perspective, no ground, no scenery. Ink, mist and light fade out completely before the cell border; nothing is cut off square."
_W = " Draw it only in white to light grey values (the program tints it), with visible thick and thin areas like real pigment."
CELS = [
    ("drop-bleed", "墨滴落下滲開（轉輪起轉）・白色", "one ink drop hits the top centre of the cell, flattens, and the ink bleeds downwards and to both sides in soft feathery fingers, thins out and dries away. At its widest the bleed fills about 85% of the cell width and 75% of its height, soft and wet like watercolor, and the last frames are completely empty, no leftover dot." + _W + _F),
    ("flood-cover", "染色漫開蓋滿（Ruby 出手）・白色", "liquid pigment wells up from the exact centre of the cell and floods outwards with a wet rounded irregular edge until it fills a circle of 85% of the cell width in frame 16; the last frames are completely opaque in the middle." + _W + _F),
    ("flood-dry", "染色乾掉退去（接上一支）・白色", "starts exactly where a full round pigment pool covers 85% of the cell, then dries: a clear hole opens in the centre and grows, the edge breaks into thin irregular rings and small flecks, gone." + _W + _F),
    ("needle-prick", "落針濺墨", "a tattoo needle touch: a tiny sharp black contact dot in the exact centre, a small crown of black ink droplets jumping up and falling back, a thin ring, gone. The needle is not drawn." + _F),
    ("wild-stamp", "割線格變 Wild", "a ring of wet black ink with a thin teal edge snaps closed around the cell centre, presses in, then splits into short curved strokes and dries away. The middle 55% stays empty." + _F),
    ("line-settle", "中獎線收墨", "small wet beads of black ink on an invisible horizontal line across the cell centre swell, sink into the skin and leave a faint soft stain that fades." + _F),
    ("stencil-peel", "轉印紙撕下", "a square sheet of teal transfer paper peels off from the lower right corner to the upper left, curling, showing its pale back, flies off up and to the left and shrinks away." + _F),
    ("panel-done", "背部一段完成", "a horizontal burst of coral, amber and teal ink sweeping from left to right across the cell centre like a wiped brush, with droplets, then thinning away." + _F),
    ("masterpiece", "五段全滿 Masterpiece", "a serpent made of flowing black and brass ink uncoils from the centre, circles once around the cell, opens its loop wide and dissolves into fine ink threads. The middle 35% stays empty in the last eight frames." + _F),
    ("bottle-burst", "墨水瓶觸發噴墨", "a fountain of bright teal ink shooting up from the bottom centre, opening into two curling plumes, droplets arcing out, falling and thinning away. The bottle is not drawn." + _F),
    ("bigwin", "大獎爆發", "a burst behind a win plate: two thick ink plumes, teal at the left and coral at the right, shoot outwards and curl, brass tokens and swallow feathers tumble, threads of ink fall. The middle 30% of the width stays empty. At the peak frames the two plumes are BIG and fill about 85% of the cell width and 75% of its height, each plume tall and billowing with many layered curls, translucent edges and painted light and shade, not flat two-tone icons." + _F),
    ("coin-spin", "代幣翻轉循環", "the attached brass token turning once around its vertical axis, seamlessly looping, front face in frame 1, exactly edge-on in frames 5 and 13, back face with the same plain relief in frame 9. The token never leaves the cell centre and keeps its height." + _F),
    ("ink-wall", "過場墨幕", "a wall of deep petrol ink in water billowing in from the left, covering about 90% of the cell and opaque at the peak, then tearing open to the right in curling threads." + _F),
    ("drip-loop", "墨滴懸垂循環（讀取計、瓶口）", "one drop of teal ink gathers at a fixed point at the top centre, stretches, falls, and a new drop starts, seamlessly looping, the last frame flows into the first." + _F),
]
CEL_REF = {"coin-spin": "F-coin", "flood-dry": "F-cel-flood-cover"}
_MID = " The middle of the picture stays plain and mid-toned: animated symbols play in front of it. No people."
UI = [
    ("logo", "Logo「INK VIXENS」", "2048×1024 透明", "Game logo with exactly two words, INK above VIXENS, bold curvy hand-lettered tattoo lettering with clean thick strokes that stay readable when small. Cream letter faces with a thick black outline, a teal shade on INK and a coral shade on VIXENS, one brass and black serpent winding behind the words and ending in a small needle tip, not covering any letter. The spelling must be exactly INK VIXENS. This item may contain these two words and nothing else. Transparent background."),
    ("logo-parts", "Logo 分件", "2048×2048 透明", "The attached logo taken apart on one sheet with clear gaps, same scale and light, each piece whole: the word INK, the word VIXENS, the serpent. Transparent background."),
    ("loading-bg", "讀取頁直式背景", "1080×1920 不透明", "The tattoo studio seen straight on from the entrance, an empty teal aquarium alcove at the left, a cabinet of ink bottles at the right, soft warm light in the middle distance. Large calm empty area in the middle and lower middle for two characters, a dark clear area at the top for a logo. No hanging lamps, no paper sheets, no fish."),
    ("loading-bg-wide", "讀取頁橫式背景", "2560×1440 不透明", "The same view as the portrait loading background in landscape, calm in the centre, aquarium and cabinet at the far sides, a dark clear area at the top. No hanging lamps, no paper sheets, no fish."),
    ("card-1", "三格卡牌 1 背景：Second Pass Respin", "1024×1024 不透明", "A close view of a glowing teal transfer light-table with a roll of transfer paper at the left edge and two brass clamps at the right edge." + _MID),
    ("card-2", "三格卡牌 2 背景：Sable 一筆畫", "1024×1024 不透明", "A black lacquer wall panel with one faint cream line-work serpent near the outer edges, a slim black tattoo machine resting on a brass stand in the lower left corner, cool teal light." + _MID),
    ("card-3", "三格卡牌 3 背景：Ruby 染色", "1024×1024 不透明", "A warm coral wall with glass pigment jars on a small shelf at the lower right corner and a patterned headscarf on a brass hook in the upper left corner." + _MID),
    ("intro-panel", "三格說明底板", "1024×1024 透明", "A large sheet of cream flash paper held in a slim black lacquer and brass frame, four brass clips at the corners clearly separate from the sheet, the middle completely empty."),
    ("card-frame", "選角卡外框", "1024×1536 透明", "An upright frame for a character card: black lacquer and aged brass with one fine inlaid serpent line, a shallow arch at the top, a blank brass name plate at the bottom, the inside completely transparent."),
    ("buy-bonus", "Buy 插圖：Free Spins 100×", "768×768 透明", "One crystal ink bottle with its brass serpent stopper flying off and teal ink splashing up, a cream flash sheet with a black serpent line drawing behind it. Bottle, stopper, splash and sheet clearly separable."),
    ("buy-half", "Buy 插圖：Half Sleeve 300×", "768×768 透明", "An artist's wooden display arm, a smooth carved mannequin forearm standing upright, its lower half covered with a rich colored flower and wave tattoo design and its upper half only black line-work, two ink bottles at its foot. Arm and bottles clearly separable."),
    ("buy-full", "Buy 插圖：Full Sleeve 500×", "768×768 透明", "The same carved wooden display arm completely covered from wrist to shoulder with a rich colored serpent, peony and swallow design in coral, amber, teal and ink blue, a brass tattoo machine crossed in front of it and golden tokens at its foot. It is ONE single slender forearm and hand on a stand, the same shape as a glove display hand, no second limb, no extra bulge or lump beside the thumb. The richest of the three free spins pictures. Every item clearly separable."),
    ("buy-fresh", "Buy 插圖：Fresh Ink Spin", "768×768 透明", "A hand in a fitted black glove, drawn from the fingertips to the forearm only, holding a slim black and brass tattoo machine that has just drawn one short curling wet ink line. This item may contain this one gloved hand. Hand, machine and line clearly separable."),
    ("buy-deep", "Buy 插圖：Deep Ink Spin", "768×768 透明", "A crimson and brass coil tattoo machine crossed with a brass ink pen over a pool of deep teal and coral ink, a golden swallow landing on top. Each item clearly separable."),
    ("buy-boost", "Buy 插圖：Stencil Boost", "768×768 透明", "Three sheets of teal transfer paper overlapping in a fan, each with a simple cream ink-bottle outline, one small crystal ink bottle in front. Each sheet clearly separable."),
    ("fg-plate", "免費遊戲進場牌", "1536×768 透明", "A wide black lacquer studio sign in a brass frame, hanging from two short chains at the top, a tattoo machine at the left end and an ink bottle at the right end, a large empty centre."),
    ("win-plate", "大獎牌", "1536×768 透明", "A wide trophy plate more lavish than the studio sign: a black lacquer and brass oval plate with two spread swallow wings in teal enamel on top, blank cream ribbon tails at both sides, a large empty centre."),
    ("win-plate-parts", "大獎牌分件", "2048×2048 透明", "The attached trophy plate taken apart on one sheet with clear gaps, same scale and light, each piece whole: oval plate, left wing, right wing, left ribbon tail, right ribbon tail. Transparent background."),
    ("win-plate-super", "大獎牌・第二級", "1536×768 透明", "The attached trophy plate one tier richer: same plate, same outline of the empty centre, same position and scale; add one ink-blue rose with leaves at each end. Transparent background."),
    ("win-plate-mega", "大獎牌・第三級", "1536×768 透明", "The attached trophy plate two tiers richer: same outline of the empty centre, same position and scale; roses, two crossed brass daggers behind the wings and longer double ribbon tails. Transparent background."),
    ("win-plate-epic", "大獎牌・第四級", "1536×768 透明", "The attached trophy plate three tiers richer: same outline of the empty centre, same position and scale; coral peonies, crossed daggers, a teal heart as the crown and a rim of brass tokens along the bottom. Transparent background."),
    ("win-plate-max", "大獎牌・最高級", "1536×768 透明", "The attached trophy plate in its final tier: same outline of the empty centre, same position and scale; solid polished gold with teal and coral enamel, wide golden wings, one golden serpent coiling around the whole plate with its head as the crown. Clearly the most precious of the set. Transparent background."),
    ("fs-counter", "免費遊戲次數牌", "824×622 透明", "A hanging black lacquer and brass plate with two short straight chains at the top edge, a large completely empty dark centre for a word and two numbers. Plate and chains clearly separate."),
    ("tally-plate", "特色總分牌", "1024×320 透明", "A wide low strip of black lacquer with brass end caps shaped like machine grips, a completely empty dark centre for a running amount, thinner and quieter than the trophy plate."),
    ("gauge-empty", "讀取計・空針管", "2048×256 透明", "A straight horizontal clear glass tube with brass end caps seen exactly from the front, a fine needle tip at the right end, the tube completely empty and see-through."),
    ("gauge-fill", "讀取計・管內墨水", "2048×256 透明", "ONLY the column of teal ink that fills the attached glass tube from end to end, same position and height, a soft highlight along its top, both ends cut straight. No tube, no caps."),
]
UI_REF = {"logo-parts": "G-logo", "win-plate-parts": "G-win-plate", "win-plate-super": "G-win-plate", "win-plate-mega": "G-win-plate",
          "win-plate-epic": "G-win-plate", "win-plate-max": "G-win-plate", "gauge-fill": "G-gauge-empty", "buy-full": "G-buy-half"}
