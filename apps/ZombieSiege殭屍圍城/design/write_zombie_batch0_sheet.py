"""Zombie Siege 第 0 批生圖單：三位倖存者＋三種殭屍的全身方向稿，共 6 張。

產生 proposals/ZombieSiege殭屍圍城/ZOMBIESIEGE_第0批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §1（畫風、色票）、§2-1（人物）、§3（殭屍）。

規則：
- 每項只生 1 張。
- 倖存者側面朝右（站盤面左側開槍）；殭屍側面朝左（面對倖存者）。光向相同，所以不能拿鏡射代替。
- 底色：倖存者用純綠（啦啦隊長是粉色），殭屍用純洋紅（綠皮膚）。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'proposals' / 'ZombieSiege殭屍圍城' / 'ZOMBIESIEGE_第0批生圖單.md'
SRC = HERE / 'source' / 'zombie-siege' / 'batch0'

STYLE = (
    '1980s B-movie zombie comedy in 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the '
    'same size, limited palette of about 32 colours, a dark purple-black outline, 3-4 shading steps per material, no '
    'anti-aliasing, no blur, no glow, no gradients. Big chunky readable shapes. Original character design, an adult, not based '
    'on any existing film, game or brand. Funny and harmless. No blood, no gore, no wounds, no text, no letters, no '
    'numbers, no logos, no sparkles, no particles, no ground shadow.')
LIGHT = ('Light: the key light comes from the top-left. A thin dawn-orange (#ffb060) rim light runs only along the RIGHT-hand '
         'edges of the figure, drawn INSIDE the dark outline.')
FRAME = ('Canvas 1254x1254, exactly one full-body figure and nothing else, centred, nothing cropped. The figure including hat, '
         'helmet or hair is 84% of the canvas height, feet on a line at 92% of the canvas height. It is drawn 150 art '
         'pixels tall, so each art pixel is a square of about 7 screen pixels.')
BUILD = ('Proportions: stylised and sturdy, the head with its hat, helmet or hair is about one third of the total height, '
         'thick arms and legs, big hands and big shoes, so it still reads at 70 pixels tall.')
RIGHT = 'Clean side view facing RIGHT, feet apart, weight balanced, a ready stance.'
LEFT = ('Clean side view facing LEFT, slouched forward, both arms reaching out loosely towards the LEFT edge, one foot '
        'dragging behind.')
GREEN = ('Background: one flat pure green #00ff00 everywhere, edge to edge, no gradient and no noise. Do not use green '
         'anywhere in the figure.')
MAGENTA = ('Background: one flat pure magenta #ff00ff everywhere, edge to edge, no gradient and no noise. Do not use '
           'magenta, pink or purple anywhere in the figure except the dark outline.')
SAME = ('Match the attached character exactly in pixel size, head-to-body proportion, outline thickness, shading and light '
        'direction, so they clearly belong to the same game. Do not copy the attached face or clothes.')
GOOFY = ('Zombie look: moss-green skin (#2e4a1e, #5e8a2e, #a6d24a), big round mismatched eyes with tiny pupils looking in '
         'different directions, a slack open mouth with two blunt square teeth. Clothes are torn and dusty but clean of '
         'any stains. Dopey and likeable, not frightening.')

# (代號, 名稱, 附圖, 看什麼, 提示詞各段)
ITEMS = [
    ('SH-direction', '退休警長', '無（第一張先生）', '帽沿、八字鬍和槍的剪影；棕金色夠亮，在紫色夜景裡不會糊掉',
     [STYLE,
      'Character: a retired small-town sheriff, a stocky man in his sixties with a dry, unimpressed look. A wide-brimmed '
      'tan cowboy hat, a huge white walrus moustache, a brown leather vest (#5a3a1e, #a8743a) over a cream shirt with '
      'rolled sleeves, a plain gold star-shaped badge, blue-grey jeans, a big gold belt buckle and brown boots.',
      'Pose: ' + RIGHT + ' The hand nearer to the right edge holds one oversized, cartoonish, toy-like revolver at waist '
      'height, barrel pointing RIGHT and slightly up, finger off the trigger. The other hand rests on the belt. The '
      'revolver is a simple chunky shape with no realistic detail and stands clear of the body.',
      BUILD, FRAME, LIGHT, GREEN]),
    ('CH-direction', '啦啦隊長', '`SH-direction.png`', '一眼看得出是成年人；彩球砲和馬尾分得開；粉紅色乾淨',
     [STYLE, SAME,
      'Character: a professional sports-team cheer captain, clearly an adult woman of about thirty, athletic, confident, '
      'fearless grin. A long high ponytail of dark brown hair tied with a pink band, a long-sleeved pink and white team '
      'jacket zipped up to the collar (#8a2a5a, #f05aa0), full-length dark grey sports leggings, white '
      'high-top trainers with pink soles, pink wrist bands. A modest, sporty outfit. Nothing is written on the jacket.',
      'Pose: ' + RIGHT + ' She braces a fat, short, toy-like confetti cannon against her hip with both hands, its wide '
      'round mouth pointing RIGHT. The cannon is white with one pink stripe. One big fluffy pink pom-pom hangs from her '
      'belt behind her. The ponytail swings out to the left. No confetti in the air.',
      BUILD, FRAME, LIGHT, GREEN]),
    ('CR-direction', '外送員', '`SH-direction.png`', '安全帽和方形保溫箱的剪影；黃色和警長的棕金分得開',
     [STYLE, SAME,
      'Character: a nervous but quick food courier, a lanky adult man in his late twenties, wide worried eyes, a crooked '
      'brave smile, light stubble. A round bright yellow open-face scooter helmet with the visor pushed up, a bright yellow '
      'jacket (#9a7010, #ffd23a) with one white stripe on the sleeve, dark blue-grey trousers, knee pads, white and grey '
      'running shoes, fingerless gloves. On his back a big square insulated delivery box, yellow with dark grey edges, held '
      'by two thick clearly visible shoulder straps. The box has no writing.',
      'Pose: ' + RIGHT + ' Knees slightly bent. The hand nearer to the right edge holds one flat, plain, square cardboard '
      'pizza box out to the RIGHT at chest height like a frisbee ready to throw. The other hand grips a shoulder strap.',
      BUILD, FRAME, LIGHT, GREEN]),
    ('ZO-direction', '殭屍：上班族', '`SH-direction.png`', '呆萌不嚇人；縮小後靠領帶和公事包認得出來',
     [STYLE, SAME, GOOFY,
      'Character: an office worker zombie, a middle-aged man. Messy side-parted dark hair with one tuft standing straight '
      'up, crooked square glasses, a rumpled light grey suit jacket with one sleeve torn at the elbow, a white shirt, a '
      'long bright red tie blown over his shoulder, one shoe missing and a striped sock showing. A battered brown '
      'briefcase hangs open and empty from one wrist.',
      'Pose: ' + LEFT, BUILD, FRAME, LIGHT, MAGENTA]),
    ('ZC-direction', '殭屍：超市店員', '`SH-direction.png`、`ZO-direction.png`', '靠圍裙、遮陽帽和購物籃認得出來',
     [STYLE, SAME, GOOFY,
      'Character: a supermarket clerk zombie, a short round adult woman of about fifty. Curly grey hair under a flat '
      'orange sun visor cap, a big orange apron with one torn pocket over a cream shirt, a blank white name tag, brown trousers, '
      'flat shoes. A blue plastic shopping basket is stuck on one forearm.',
      'Pose: ' + LEFT, BUILD, FRAME, LIGHT, MAGENTA]),
    ('ZJ-direction', '殭屍：慢跑者', '`SH-direction.png`、`ZO-direction.png`', '最瘦高的一隻；靠頭帶和耳機認得出來',
     [STYLE, SAME, GOOFY,
      'Character: a jogger zombie, a tall skinny adult man of about forty. A bright blue sweatband, a bouncy mop of '
      'ginger hair above it, big retro orange foam headphones around his neck with a dangling wire, a white '
      'and blue 1980s track jacket, long blue track trousers with one leg rolled up, a grey water bottle at the belt, one '
      'untied running shoe.',
      'Pose: ' + LEFT + ' It looks like a jog in slow motion that he has forgotten how to do.',
      BUILD, FRAME, LIGHT, MAGENTA]),
]


def main():
    SRC.mkdir(parents=True, exist_ok=True)
    out = []
    w = out.append
    w('# Zombie Siege 殭屍圍城 — 第 0 批生圖單（人物方向稿）\n')
    w('2026-12-27 開單，交 Codex。由 `wp/apps/ZombieSiege殭屍圍城/design/write_zombie_batch0_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](ZOMBIESIEGE_美術需求單.md) §1–§3、[規格書](SPEC.md)。\n')
    w('## 1. 這批做什麼\n')
    w(f'- 共 **{len(ITEMS)} 張**全身方向稿：三位倖存者、三種殭屍。每項只生 1 張，不出候選。')
    w('- 用來定臉、服裝、比例和剪影。使用者點頭後才開第 1 批風格樣張。')
    w('- **倖存者一律側面朝右，殭屍一律側面朝左**，在盤面上互相面對。光都從左上來，所以不能用鏡射代替重畫。')
    w('- 殭屍這裡畫全身。盤面格子裡會改畫腰部以上，不然縮到一格太小。\n')
    w('## 2. 交件方式\n')
    w(f'- 存到 `{SRC}\\`，檔名照代號，例如 `SH-direction.png`。')
    w('- 交原始輸出：不去背、不裁切、不縮放、不修圖。不合格的單張重生，覆蓋同一個檔名。')
    w('- **底色**：倖存者用純綠 `#00ff00`，殭屍用純洋紅 `#ff00ff`（綠皮膚用綠底會被去背吃掉）。')
    w('- **順序**：先生 `SH-direction`，其他五張都附它當比例參考。殭屍先生 `ZO-direction`，再生另外兩隻。\n')
    w('## 3. 清單\n')
    w('| 代號 | 人物 | 附圖 | 收圖時特別看 |\n|---|---|---|---|')
    for code, title, refs, look, _ in ITEMS:
        w(f'| `{code}` | {title} | {refs} | {look} |')
    w('\n## 4. 提示詞（整段貼上，不要改寫）\n')
    for n, (code, title, refs, _, parts) in enumerate(ITEMS, 1):
        w(f'### 4-{n} {title}\n')
        w(f'**`{code}.png`**　附圖：{refs}\n')
        w('```text\n' + '\n\n'.join(parts) + '\n```\n')
    w('## 5. 收圖驗收（Claude 用，不必交給 Codex）\n')
    w('1. 六個人並排縮到 150 點高：頭身比一致，看起來是同一款遊戲。')
    w('2. 縮到 70 px 還認得出是誰；只看剪影，三位倖存者分得開，三隻殭屍也分得開。')
    w('3. 方向正確；橙色邊光只在右邊；像素格大小一致。')
    w('4. 倖存者的專屬色（棕金、粉、黃）清楚；粉色和黃色沒有被去背吃掉。')
    w('5. 全部是成年人；服裝不暴露；槍是玩具比例。')
    w('6. 沒有血、傷口、文字、數字、品牌、光暈和星星粒子；不像任何知名角色。')
    w('7. 記下像素格的實際大小，縮放時逐張換算。')
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(OUT, len(ITEMS), 'images')


if __name__ == '__main__':
    main()
