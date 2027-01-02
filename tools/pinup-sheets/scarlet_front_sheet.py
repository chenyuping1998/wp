import glob, re, sys
sys.path.insert(0,'E:/stake/wp/tools/pinup-sheets'); import scarlet_data as D
ROOT=glob.glob('E:/stake/proposals/ScarletDraw*')[0]
C=D.CHAR_STYLE
WHO="""Character: Scarlett, a fast-draw gunslinger, clearly an adult woman of about 28. EXACTLY the same woman as in the attached reference
SD-A-scarlett-v2.png (same face, green eyes, eyeliner, red lips, long wavy deep-auburn hair, black flat-crowned hat with the scarlet band, same
leather, same belt, same boots, same colours and rendering), now seen from the FRONT instead of from behind."""
MASTER=WHO+"""
Outfit from the front: an opaque scarlet halter bikini top tied at the neck; a very short open dark-brown leather bolero worn off both shoulders,
the sleeves on the forearms, fringe along its lower edge; a low-rise dark denim bikini-style bottom, opaque, full front coverage, same cut as in
the reference; the wide scarlet leather gun belt with brass buckle and cartridges lying at an angle across the hips just above it; open dark leather
chaps held by two buckled straps on each thigh, the front of the thighs bare, long fringe down the outer sides; heeled boots with brass spurs; short
fingerless gloves. One holster with the second revolver at the hip on the RIGHT of the picture, one empty holster at the hip on the LEFT.
Pose: full body, three-quarter front view, chest and hips turned slightly toward the left of the picture, head level, face toward the viewer, a cocky
closed-mouth half smile. Upright, weight on the leg at the right of the picture, the other knee softly bent.
The arm at the LEFT of the picture is the gun arm: it hangs relaxed beside the body, elbow close to the waist and barely bent, the hand holding a
long-barrelled brass and blued-steel revolver. The THUMB side of the hand faces the viewer, the wrist is straight and the barrel continues the line of
the forearm, pointing down at the ground. All fingers wrap the grip, the index finger rests along the trigger guard.
The hand at the RIGHT of the picture rests on the hip with a natural wrist, four fingers forward and thumb behind, elbow out to the side.
Background is visible between each arm and the waist. The long hair falls BEHIND the shoulders, with one separate lock lying in front of the shoulder at
the right of the picture.
Framing on a 1024x1536 canvas: the figure stands to the RIGHT of centre, the middle of the body at x = 600. Hat top at y = 60, boot soles at y = 1500.
Nothing of her, hair and hat brim included, is left of x = 290 or right of x = 815. Nothing else in the picture, background fully transparent."""
KEEP="Edit the attached picture SD-R-A-scarlett.png. Same canvas size, same position, same scale, same lines, colours and light; change ONLY this: "
out=[]; n=0
def item(code,title,size,ref,prompt,note=''):
    global n; n+=1
    out.append(f"#### `SD-R-{code}.png` — {title}\n\n尺寸 {size}；**附上參考圖** {ref}\n"+(f"\n{note}\n" if note else '')+f"\n```\n{prompt.strip()}\n```\n")
def head(t): out.append(t+'\n')
M='`SD-R-A-scarlett.png`'
head("## A. 定稿（1 張，最先做）")
item('A-scarlett','Scarlett 正面定稿立繪','1024×1536 透明','`SD-A-scarlett-v2.png`',C+"\n\n"+MASTER,"這張是後面全部的底圖。先對照第 0 段的尺寸圖與第 2 段的收圖條件，不合就重生這一張，合格了再往下做。")
out.append("**保守版**（只有被拒生時才用）：把服裝那段換成 `Outfit from the front: an opaque scarlet halter top covering the whole bust, the same leather bolero, high-waisted dark denim swim shorts with full coverage, the same gun belt, chaps, boots and gloves.`\n")
head("## B. 身體分層（10 張）\n\n全部以 A 定稿做整張編輯。Claude 會拿它跟定稿相減取出圖層，所以**除了指定部位，其他地方一個像素都不要動**。")
for code,title,p in [
 ('no-hair-back','拿掉背後長髮','remove all the long hair that hangs behind the shoulders and beside the arms; paint the neck, shoulders, bolero and arms it was touching. Keep the hair on the head, the fringe, the face-side strands and the lock in front of the shoulder.'),
 ('hair-back-full','背後長髮補完整','remove everything except the complete long hair mass behind her, at its original position, painted whole including the part hidden by head, neck, shoulders and arms, in five or six separate thick locks with small gaps between the tips.'),
 ('no-front-lock','拿掉肩前那束髮與臉旁髮絲','remove the lock lying in front of the shoulder and the loose strands beside the face; paint the skin, top and bolero underneath. The bikini top keeps exactly the same coverage.'),
 ('no-hat','拿掉帽子','remove the hat; paint the complete crown of the head and the hair the hat used to cover.'),
 ('no-arms','拿掉雙臂、槍與袖子','remove both arms, both hands, both bolero sleeves and the revolver in the hand completely up to the shoulder joints; paint the complete shoulders, sides, waist, hips, belt and bikini top that were hidden. Top and bottoms keep exactly the same cut and coverage.'),
 ('no-bolero','拿掉短外套本體','remove the leather bolero and its fringe (also the sleeves); paint the bare shoulders, upper arms, sides and the edges of the bikini top underneath. The bikini top stays exactly as it is.'),
 ('no-gunbelt','拿掉槍帶與兩側槍套','remove the gun belt, both holsters and the holstered revolver; paint the waist, hips and denim bottoms underneath, the bottoms keeping exactly the same cut and coverage.'),
 ('no-chaps','拿掉皮套褲','remove the leather chaps, their straps and fringe from both legs; paint the thighs, knees and boots underneath. The denim bottoms stay exactly as they are.'),
 ('no-front-leg','拿掉左側那條腿','remove the leg at the LEFT of the picture completely up to the hip, with its chap and boot; paint the whole other leg, chap and boot that were partly hidden. The denim bottoms stay exactly as they are.'),
 ('hip-arm-only','插腰那隻手臂單獨','remove everything except the arm at the RIGHT of the picture that rests on the hip, with its sleeve, fringe, glove and hand, at its original position, painted whole including the shoulder end and the parts of hand and wrist that touched the body.')]:
    item(code,title,'1024×1536 透明',M,KEEP+p)
head("""## C. 持槍手臂（4 張）

遊戲裡這隻手臂**只有一份圖**，從垂下到舉起都是同一份在肩、肘、腕三個關節上轉，不換圖。所以要拿到一份攤直、關節有餘料的分件，以及兩張姿勢參考。

- 動作範圍：上臂貼著身體，最多離開身側 35 度。**舉槍靠前臂往上折**，手肘留在腰到胸之間。這樣整隻手臂舉起來也只佔身體旁邊一條窄帶。
- 槍管永遠跟前臂同一直線，手腕打直，大拇指側朝觀看者。垂下、平舉、朝上三個姿勢都成立，就不需要第二張手。""")
item('gun-arm-parts','持槍手臂分件表','1536×1024 透明',M,C+"""

A part sheet for cut-out animation: the gun arm of the woman in the attached picture, taken apart, same scale x1.5, same light, same leather, skin and
glove. EXACTLY six separate parts, laid out in one row with wide empty space between them, each one complete and standing vertically:
1) the bare upper arm from the full round shoulder ball down to 40 px past the elbow;
2) the forearm in its bolero sleeve, straight, from 40 px above the elbow down to 30 px past the wrist, without the fringe;
3) the gloved hand closed around the revolver grip, thumb side toward the viewer, wrist straight and 30 px of wrist included, WITH the revolver, its
barrel continuing the line of the forearm straight down;
4) the same hand in the same pose without the revolver, fingers complete;
5) the revolver alone, complete, including the grip that the hand covered, its cylinder and hammer clearly readable;
6) the sleeve's fringe alone, hanging from one straight upper edge, in eight to ten separate strips.
The ends at shoulder, elbow and wrist are rounded so the parts can turn against each other without a gap. No body, no face, background transparent.""")
item('pose-aim','姿勢參考：平舉出手','1024×1536 透明',M,KEEP+"the gun arm (left of the picture) now aims at the reels: the upper arm stays close to the ribs, the elbow is drawn back beside the waist (elbow at about x = 520), the forearm is level and points to the LEFT across the side of her waist, wrist straight, the barrel continuing the forearm, level. The muzzle does not go further left than x = 150. The thumb side of the hand faces the viewer. The other arm stays on the hip. Exactly two arms in total, no muzzle flash, no smoke.","腰際射擊：手肘往後收，整隻手臂不伸直。槍口停在 x ≥ 150，在遊戲裡最多壓到最右一軸不到半格，開完就收回。")
item('pose-up','姿勢參考：舉槍朝天','1024×1536 透明',M,KEEP+"the gun arm (left of the picture) is raised in salute: the upper arm stays close to the ribs, the elbow is bent low beside the waist, the forearm goes straight UP, wrist straight, the barrel continuing the forearm and pointing at the sky beside the hat. Hand and gun stay between x = 300 and x = 440 and never cover the face or the hat. The thumb side of the hand faces the viewer. The other arm stays on the hip. Exactly two arms in total.","整隻手臂與槍都在 x ≥ 300，完全不進盤面。")
item('holster-empty','左側空槍套（有前後兩片）','1024×1024 透明',M,C+"\n\nThe empty scarlet leather holster that hangs at the hip on the left of the attached picture, alone, large, same angle and light, drawn twice side by side with wide space between: first the complete empty holster with its dark opening visible; second only its FRONT leather panel, exactly the same size and shape, so that a revolver can slide in behind it. Background transparent.")
head("""## D. 臉部分件（兩位共 16 張）

表情不再換臉：底臉只有一張，眉、眼皮、眼珠、嘴唇各自移動。程式需要每個部件單獨、後面補滿。

- 先把定稿的臉裁成正方形放大到 1280×1280，當作底圖：Scarlett 由 Codex 從 A 定稿裁「以臉為中心、邊長 240 px 的正方形」，存成 `SD-R-scarlett-head.png`；Delilah 的已經裁好放在 `cels/SD-R-delilah-head.png`。
- 下面每張都以這張頭部圖做整張編輯，**頭的角度、大小、位置、髮絲、臉型完全不動**。歪 2 px 以上就重生。""")
FACE=[('face-blank','乾淨底臉','remove the eyebrows, both eyes with lashes and make-up, and the mouth completely; paint smooth continuous skin there, keeping the nose, cheeks, jaw, freckles or mole, and every strand of hair.','眉眼嘴移動時底下不會露出原本的那一份。'),
 ('eyes-white','睜眼、沒有眼珠','remove only the iris and pupil of both eyes; paint plain eye white with its soft upper shadow there. Lids, lashes and make-up unchanged.','眼珠會單獨移動，看盤面、看玩家。'),
 ('eyes-closed','閉眼','both eyes are gently and fully closed: the same upper lids with the same make-up come down over the eyes, lashes resting on the lower lid. Brows and mouth unchanged.','上眼皮從這張取出，程式讓它真的蓋下來。'),
 ('mouth-open','張口（嘴唇與口內的來源）','the mouth is open in a relaxed "ah": upper and lower lip clearly separated by about one and a half lip heights, the upper teeth visible as one clean band, the tongue low, the inside of the mouth dark and clean. Same lip colour and gloss as before. Eyes and brows unchanged.','上唇、下唇、牙齒、舌頭從這張切開。'),
 ('mouth-smile','笑的嘴形','a warm smile with the lips slightly parted and the corners raised, upper teeth visible. Eyes and brows unchanged.','只用來量嘴角和唇線要移到哪裡。'),
 ('mouth-joy','大笑的嘴形與臉頰','a big delighted laugh: mouth wide open, upper teeth visible, cheeks raised, lower lids slightly pushed up. Head unchanged.','同上，另外量臉頰與下眼皮。'),
 ('mouth-oo','圓嘴形','the lips are rounded and slightly forward as in "oo", a small dark opening. Eyes and brows unchanged.','說話對嘴用。'),
 ('brows-focus','壓眉專注','the eyebrows are lowered and drawn a little together, the eyes slightly narrowed, lips closed as before.','瞄準時用，量眉毛的落點。')]
for who,nm in (('scarlett','Scarlett'),('delilah','Delilah')):
    out.append(f"### {nm}\n")
    for code,t,p,note in FACE:
        item(f'{who}-{code}',t,'1280×1280 透明',f'`SD-R-{who}-head.png`',f"Edit the attached close-up SD-R-{who}-head.png. Same picture size, the head, face shape, hair, hat, skin and light stay exactly where and as they are; change ONLY this: "+p,note)
head("## E. 同步要換的圖（2 張）\n\n目前這兩張畫的是背面的 Scarlett，換成正面後要一致。")
item('card-scarlett','選角卡 Scarlett','1024×1280 透明',M,C+"\n\nThe same woman as in the attached picture, same outfit, hair and light, drawn from the waist up in three-quarter front view, the revolver held upright beside her shoulder at the left of the picture with the barrel to the sky, a confident closed-mouth smile. Hat and head fully inside the picture with margin above. Background fully transparent.")
item('poster','讀取頁雙人海報','2048×2048 透明',M+' 與 `SD-A-delilah-v2.png`',C+"\n\nThe two women from the two attached references standing side by side, back to back at the shoulders, BOTH seen from the front in three-quarter view, full body, same outfits, hair and light, the revolver at the outer left and the rifle at the outer right both pointing to the sky, a calm confident poster pose, no contact except the shoulders. Feet on one common ground line. Background fully transparent.")
body='\n'.join(out)
top=f"""# SCARLET DRAW 西部女槍手 — Scarlett 正面重生圖需求單（交 Codex，一次開齊）

2027-01-02 開單，共 **{n} 張**。取代《SCARLET_美術生圖需求單》裡 B 段的 Scarlett。Delilah 的身體不重畫，只補臉部分件。

為什麼重畫：目前的 Scarlett 是背面。持槍手、表情和衣服都看不清楚，手臂抬起來又會擋到盤面。新版改成正面，人往右站，靠盤面的手持槍，舉起來貼著身體。

## 0. 方便製作動態的規格（最重要，不合就重生）

**站位與活動範圍**（1024×1536 畫布，遊戲裡盤面在她左邊）

| 畫布 x | 遊戲裡是 | 規定 |
|---|---|---|
| 0–150 | 獎圖 | 任何姿勢都不能進來 |
| 150–214 | 最右一軸的外側 | 只有開槍那一下（約 0.5 秒）的槍管前段可以碰到，不到半格 |
| 214–284 | 盤框 | 同上，只有開槍時 |
| 284–815 | 她的位置 | 身體中線 x＝600；垂手、舉槍朝天都在這範圍內 |
| 815 以右 | 畫面外 | 插腰的手肘、頭髮、帽簷都不能超出 |

**會動的部位要能拆**
1. 長髮在背後，分成 5–6 束，束跟束之間有空隙；肩前那一束獨立。髮絲不蓋眼睛和眉毛。
2. 兩隻手臂跟腰之間看得到背景，手臂不壓在胸前或臉上。
3. 流蘇、綁帶、帽帶根部排成一條清楚的線，末端散開。流蘇不跟手臂或腿黏在一起。
4. 被擋住的地方都補完整。關節（肩、肘、腕、髖、膝）往相鄰部件多畫 30–50 px。
5. 部件的明暗畫在自己身上，不要把影子畫到別的部件上；影子由程式加。
6. 臉部正面偏 3/4，五官完整不被帽簷、髮絲遮住，嘴唇輪廓清楚，眉毛跟瀏海分開。
7. 插腰的手（畫面右側）在遊戲裡**完全不動**，只要自然好看。

**這些圖之後怎麼動**

| 部位 | 動作 |
|---|---|
| 持槍手臂 | 同一份圖在肩、肘、腕轉動：垂下 → 平舉出手 → 後座 → 舉槍朝天 → 收槍入套 |
| 眉、眼皮、眼珠、嘴唇 | 各自移動；底臉不換圖 |
| 長髮、肩前髮束、流蘇、槍套 | 跟著身體慣性，末端慢半拍 |
| 身體 | 呼吸、換重心、點頭、開槍時的反作用力 |

**尺度底線**
- {D.LIMITS.split(chr(10))[0][2:].replace('Scarlett 約 28 歲、Delilah 約 31 歲','Scarlett 約 28 歲')}
- 維持定稿 v2 的清涼程度：猩紅繞頸比基尼上衣、低腰丹寧比基尼褲、敞開皮套褲。上衣與褲子都是**不透明**布料，正面完整覆蓋，不透視、不走光，覆蓋度不能比定稿 v2 少。
- 性感靠剪裁、身形、站姿和眼神。不張腿、不彎腰、不做性暗示動作。遊戲裡不做胸臀單獨晃動，不用另交那類圖層。

**禁止**：真實槍廠與品牌；骷髏、流血；原住民圖騰與羽冠；閃電圖案；粉紫霓虹；刺青；任何文字。槍口不對觀看者。不要小星星、硬邊光環、動態模糊。

**交件**：每項只交 1 張，不要 a／b／c。Codex 交原始輸出，不修圖。存到 `E:\\stake\\proposals\\ScarletDraw西部女槍手\\cels\\`。透明做不到就用純綠 `#00ff00`。左右一律指**畫面**的左右。

**順序**：A → 其餘同時做。

---

"""
end=f"""
---

## 收圖檢查（Claude 做）

1. 定稿：中線 x＝600 ±15，左右沒有超出 290–815；五根手指、兩隻手臂、一把手上的槍加一把槍套裡的槍。
2. 兩張姿勢疊到遊戲盤面上：朝天那張完全不進盤框，平舉那張最多壓到最右一軸不到半格。
3. B 段、D 段跟底圖相減，只有指定部位不同；其他地方有位移就重生那一張。
4. 手臂分件放上定稿，垂下、平舉、朝天三個姿勢的關節都沒有縫，手指握法三個姿勢都合理。
5. 臉部分件套上底臉，眨眼、笑、大笑、說話逐格看過。

百搭徽章（`SD-E-W-scarlett`）只有剪影，不用重畫。遊戲封面可以不照遊戲內姿勢，這次也不列入。
"""
open(ROOT+'/SCARLET_正面人物重生圖需求單.md','w',encoding='utf-8',newline='\n').write(top+body+end); print(n)
from PIL import Image
im=Image.open(ROOT+'/cels/SD-A-delilah-v2.png').convert('RGBA'); box=(380,170,620,410)
h=im.crop(box).resize((1280,1280),Image.LANCZOS); h.save(ROOT+'/cels/SD-R-delilah-head.png'); b=Image.new('RGB',h.size,(90,90,90)); b.paste(h,(0,0),h); b.resize((640,640)).save('D:/AI-work/temp/sd-play/v/dh.jpg')
