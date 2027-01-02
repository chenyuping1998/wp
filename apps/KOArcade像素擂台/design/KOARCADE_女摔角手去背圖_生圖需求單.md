# KO Arcade 像素擂台｜女摔角手去背圖 生圖需求單

2026-12-22。共 **1 張**，不用出多個候選；不合格就重生這張。取代老師父版。

## 動作：踩扁巨型拳套，下一個換你

擂台女王剛把招牌上那顆巨大紅拳套打飛扯下來，拳套彈簧斷了、癱在地上。她一腳踩著戰利品，一手把披風甩成大弧，另一手直直指著鏡頭：「下一個換你。」冠軍腰帶掛在肩上，嘴角壞笑，眨一隻眼。

- 吸引人的是巨星氣場：自信眼神、大動作、飛揚的披風和雙馬尾。
- 有故事也好笑：拳套比她的腿還大，卻被踩得扁扁的。
- 指向鏡頭的手有前後景深，縮圖也有「在叫你」的感覺。
- 紅拳套和遊戲字標上的是同一顆，跟封面接得起來。

## 規格

| 項目 | 要求 |
| --- | --- |
| 檔名 | `KOArcade_Wrestler_Character_v1.png`，放 `封面圖/`，舊圖全部保留 |
| 尺寸 | 正方形 1254×1254 或更大 |
| 底 | 真正透明的 PNG。不要棋盤格、純色底、地面影子、外圈光暈 |
| 留邊 | 馬尾、披風、手指、靴子、拳套都完整，四邊各留至少 5% |
| 畫風 | 和封面人物相同：硬邊像素塊、深紫外框、左邊桃紅輪廓光、右邊青色輪廓光 |

## 參考圖

1. [wrestler.png](source/batch0/wrestler.png)：女摔角手定稿，臉、面具、髮型、服裝和體格**以這張為準**。圖只有 160 px，請放大後附上（最近鄰放大，不要模糊）。
2. [KOArcade_Master_Character_v1.png](../封面圖/KOArcade_Master_Character_v1.png)：只看畫風、像素大小和光，不要畫老師父。
3. [KOArcade_Logo_v1.png](../封面圖/KOArcade_Logo_v1.png)：只看紅拳套和金屬護腕的樣子，不要字和招牌。
4. [KOArcade_H1_Championship_Belt_v1.png](../封面圖/KOArcade_H1_Championship_Belt_v1.png)：冠軍腰帶。

## 提示詞

```text
Use case: isolated game character cutout, new hero pose. Reference 1 is the approved low-resolution sprite of the character: redraw exactly this woman at high detail. Reference 2 is only for pixel-art style, cluster size and lighting; do not draw the old man. Reference 3 is only for the red boxing glove and its steel cuff; ignore the sign and letters. Reference 4 is the championship belt.

CHARACTER: an adult professional wrestling champion in her thirties, tall, strong and muscular, with broad shoulders and powerful arms and legs. Voluminous dark burgundy twin ponytails with pink ties; silver and pink wrestling half mask around the eyes; pink hoop earrings; magenta and plum one-piece wrestling suit with silver chevrons, in a practical sporty cut with a high secure neckline; hot-pink wrist wraps; short pink cape with silver lining; knee-high plum wrestling boots with silver V marks and pink fluffy cuffs.

POSE: the ring superstar claims her trophy. At the bottom lies ONE GIANT RED BOXING GLOVE, as big as her leg, knocked out flat on its side: squashed and dented, with a steel wrist cuff and a broken coiled spring sticking out of the cuff. She plants one boot firmly on top of it, knee raised high, the glove visibly squishing under the boot. Her other leg stands straight and strong on the same invisible ground line. One arm points straight at the viewer, index finger large and strongly foreshortened, saying "you are next". The other arm whips the cape outward in one big sweeping matador arc behind her. The gold championship belt is slung over the shoulder of the cape arm. Shoulders back, chin slightly up, body turned three-quarter, one clear diagonal from the planted boot up to the flying cape.

FACE: turned to the viewer and fully visible. One eye winking through the mask, the other bright and looking straight at us, a confident lopsided smirk with clean white teeth. Magnetic, playful, fearless: a show-stopping entertainer who owns the arena.

MOTION: the ponytails and cape stream to the same side in big S-shaped curves, silver lining flashing. Keep open gaps between arms, hair, cape and body so the outline reads instantly.

STYLE: match reference 2. Premium 1990s arcade-fighter 16-bit pixel-art illustration, crisp chunky square pixel clusters, bold deep plum outline, warm key light from the upper left, neon magenta rim on left edges and cyan rim on right edges, drawn as hard pixel bands inside the outline. Bright and saturated. Must still read when shrunk to 150 px tall. Eye-level or slightly low heroic camera, attention on the face, the pointing hand and the crushed glove.

OUTPUT: one character, full body, square canvas, centered, everything inside the canvas with clear margin on every side. Exactly two arms, two legs, five fingers on each hand, one glove, one belt. Genuinely transparent background, also in the gaps between limbs, hair and cape, with clean hard outer edges.

DO NOT ADD: revealing or torn clothing, body-focused framing, scenery, ring ropes, ground, cast shadow, impact star, speed lines, sparks, glow, other people, blood, frame, text, letters or logo.
```

## 收圖檢查

- 縮到 150 px 高，一眼看得出「女摔角手踩著大拳套、指著你」。
- 面具、雙馬尾、服裝配色和定稿是同一個人，看起來是成年、強壯的選手。
- 指向鏡頭的手是五根手指，沒有遮到臉。
- 拳套真的被踩扁，彈簧看得清楚；整張圖只有一顆拳套、一條腰帶。
- 放在亮底和暗底各看一次，馬尾、披風與手臂之間的空隙真的透明，四個角的透明度是 0。
