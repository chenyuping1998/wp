"""Builds the reusable FX & motion library (wp/library) from the games and tools that made the pieces.

    python library/build_library.py          (from wp/)

Copies every reusable finished piece into library/<section>/, and writes catalog.json + catalog.js (the same data;
gallery.html reads catalog.js so it works when opened straight from disk). Re-run whenever a source changes.
Each entry: id, kind, name (zh), when (what moment it is for), tags, files, frames (flipbook layout), blend, tint,
make (the script that renders it), runtime (the component that plays it), games, notes.
"""
import json, shutil
from pathlib import Path

WP = Path(__file__).resolve().parents[1]
LIB = WP / 'library'
APPS = WP / 'apps'
MUMMY, VOLT, FANG = APPS / 'MummyMayhem木乃伊', APPS / 'VoltMonster科學怪人', APPS / 'FangFrenzy吸血鬼'
BFX, WFX, RIG = WP / 'tools/blender-fx', WP / 'tools/winline-fx', WP / 'tools/mascot-rig'
entries = []


def put(section, src: Path, name=None):
    dst = LIB / section / (name or src.name); dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst); return str(dst.relative_to(LIB)).replace('\\', '/')


def add(**e): entries.append(e)


# ───────────────────────── characters: motions (mascot-rig, any front-facing mascot drawn to the template)
LABELS = {
    'idle': ('待機', '平常待機（重心轉移、呼吸、尾巴）', 'loop'), 'wave': ('揮手', '進場、選單、閒置太久', 'once'),
    'point': ('指向盤面', '期待（差一個 Scatter）', 'once'), 'throw': ('丟東西', '收集、把東西丟進盤面（事件 release）', 'once'),
    'cheer': ('跳起歡呼', '大獎、觸發免費遊戲（事件 takeoff / land）', 'once'), 'laugh': ('捧腹大笑', '中獎', 'once'),
    'disappoint': ('失望攤手', '期待落空', 'once'), 'dance': ('跳舞', '大獎跑分循環', 'loop'),
    'look': ('東張西望', '待機變化', 'once'), 'scratch': ('抓頭', '待機變化', 'once'), 'jolt': ('一抖', '待機變化、高倍提示', 'once'),
    'stretch': ('伸懶腰', '閒置很久', 'once'), 'footTap': ('踏腳等待', '閒置很久', 'once'), 'bellyScratch': ('抓肚子', '待機變化', 'once'),
    'nod': ('點頭', '小額中獎', 'once'), 'fistPump': ('握拳振臂', '中額中獎', 'once'), 'clap': ('拍手', '中額中獎（事件 clap）', 'once'),
    'flex': ('秀肌肉', '大額中獎', 'once'), 'dance2': ('舉手跳舞', '大獎跑分循環', 'loop'), 'anticipate': ('緊張期待', '差一個 Scatter（循環）', 'loop'),
    'pointLoop': ('指著盤面', '輪盤、特色轉動中（循環）', 'loop'), 'sigh': ('垂頭搖頭', '期待落空', 'once'),
    'shock': ('觸電／嚇一跳', '觸發免費遊戲、特色', 'once'), 'peek': ('瞄一眼盤面', '開始轉動時偶爾', 'once'),
    'hopHop': ('開心彈跳', '中額中獎', 'once'), 'headBob': ('跟著節奏搖頭', '待機變化', 'once'), 'yawn': ('打哈欠伸懶腰', '閒置很久', 'once'),
    'wiggle': ('扠腰扭屁股', '中額中獎、待機變化', 'once'), 'facepalm': ('扶額', '期待落空', 'once'), 'shrug': ('聳肩攤手', '期待落空', 'once'),
    'airGuitar': ('空氣吉他', '大額中獎', 'once'), 'stomp': ('重步踏地', '中額中獎、待機變化（怪物、巨人類主題）', 'once'), 'taDa': ('登登！張手亮相', '大額中獎、特色結果', 'once'),
    'drumroll': ('拍肚擊鼓', '差一個 Scatter（接緊張期待）', 'once'), 'knock': ('敲敲盤面', '開始轉動時偶爾', 'once'), 'salute': ('敬禮', '小額中獎', 'once'),
    'rubHands': ('搓手奸笑', '大獎前、大額中獎', 'once'), 'bow': ('鞠躬謝幕', '大獎跑分結束', 'once'), 'kick': ('踢腿出拳', '中額中獎', 'once'),
    'sneeze': ('打噴嚏', '待機變化（喜感）', 'once'), 'phew': ('擦汗鬆口氣', '小額中獎、期待落空後', 'once'), 'nodOff': ('打瞌睡驚醒', '閒置很久', 'once'),
    'runInPlace': ('原地興奮跑', '大額中獎', 'once'), 'pointUp': ('第一名！指天', '中額中獎', 'once'), 'kneeSlap': ('拍腿大笑', '中額中獎', 'once'),
    'startle': ('嚇一跳', '待機變化（喜感）', 'once'), 'ponder': ('托下巴思考', '待機變化', 'once'), 'muscleKiss': ('親吻二頭肌', '大額中獎', 'once'),
    'waveBoth': ('雙手揮手', '閒置很久、進場', 'once'), 'lassoSpin': ('甩套索', '待機變化（西部、牛仔主題）', 'once'), 'jazzHands': ('爵士手', '中額中獎', 'once'),
    'lookout': ('手遮眼眺望', '開始轉動時偶爾、待機變化', 'once'), 'shimmy': ('抖肩舞', '中額中獎', 'once'), 'fingerWag': ('搖手指不不不', '期待落空', 'once'),
    'robot': ('機器人舞', '中額中獎、待機變化（機械、科學主題）', 'once'), 'bellyLaugh': ('捧腹大笑', '大額中獎', 'once'), 'sideStretch': ('側彎伸展', '閒置很久', 'once'),
    'fanSelf': ('搧風好熱', '小額中獎、大獎結束', 'once'), 'sideStep': ('側步舞', '中額中獎', 'once'), 'cupEar': ('側耳傾聽', '待機變化', 'once'),
}
for anim, (name, when, loop) in LABELS.items():
    prev = LIB / 'characters/motions/previews' / f'{anim}.webp'
    add(id=f'motion.{anim}', kind='motion', name=name, when=when, tags=['正面', 'mascot-rig', loop],
        files={'preview': str(prev.relative_to(LIB)).replace('\\', '/') if prev.exists() else None},
        make='tools/mascot-rig（lib/motions.ts 8 支模板＋lib/acting.ts 演出；inject_acting.mjs 注入已安裝骨架）',
        runtime='Mascot.svelte 狀態機（Volt/Mummy/Fang），mix 0.2 s',
        games=['VoltMonster', 'MummyMayhem', 'FangFrenzy'],
        notes='依骨架量測產生，照模板畫的正面角色都套得上；預覽是 Volt。反應類可再用 tools/blender-fx/amplify_acting.py 放大。')
add(id='motion.egypt', kind='motion', name='埃及舞步', when='中額中獎、待機變化', tags=['正面', 'mascot-rig', 'once', '主題'],
    files={}, make='tools/mascot-rig/lib/acting.ts（egypt）', runtime='Mascot.svelte', games=['MummyMayhem'], notes='主題動作：埃及壁畫手勢。')

# ───────────────────────── characters: overlays (Blender sequences laid over / under the Spine character)
OV = [
    ('overlay.ghost_aura', '貓臉幽靈繞身', '詛咒、觸發特色', MUMMY / 'static/assets/sprites/characterFx/aura.webp', dict(n=24, cols=6, w=256, h=384, fps=24, loop=True), 'add', '0xc8ffe0', 'tools/blender-fx/render_char.py（style wisps）＋ghost.py', 'MummyCharacterFx.svelte', ['MummyMayhem']),
    ('overlay.electric_aura', '全身電流', '觸電、高倍提示', VOLT / 'static/assets/sprites/characterFx/aura.webp', dict(n=24, cols=6, w=256, h=384, fps=24, loop=True), 'add', '0x4ff0c8', 'tools/blender-fx/render_char.py（style bolts）', 'VoltCharacterFx.svelte', ['VoltMonster']),
    ('overlay.head_smoke', '頭頂冒煙', '觸電後、被嚇後', VOLT / 'static/assets/sprites/characterFx/smoke.webp', dict(n=20, cols=5, w=192, h=192, fps=24, loop=False), 'normal', None, 'tools/blender-fx/render_char.py（smoke）', 'VoltCharacterFx.svelte', ['VoltMonster']),
    ('overlay.sand_shake', '抖出沙塵', '動作收尾、甩動', MUMMY / 'static/assets/sprites/characterFx/smoke.webp', dict(n=20, cols=5, w=192, h=192, fps=24, loop=False), 'normal', None, 'tools/blender-fx/render_char.py（smoke 沙色）', 'MummyCharacterFx.svelte', ['MummyMayhem']),
    ('overlay.sand_swirl', '腳邊沙旋（前後兩半）', '期待循環', MUMMY / 'static/assets/sprites/characterFx/swirl.webp', dict(n=32, cols=8, w=240, h=120, fps=12, loop=True, note='0-15 後半、16-31 前半'), 'normal', None, 'tools/blender-fx/render_swirl.py', 'MummySwirl.svelte', ['MummyMayhem']),
    ('overlay.bat_burst', '胸口噴出蝙蝠群', '大獎、驚嚇、歡呼', FANG / 'static/assets/sprites/characterFx/bats.webp', dict(n=32, cols=8, w=256, h=384, fps=24, loop=False), 'normal', None, 'tools/blender-fx/render_bats.py', 'CountBatBurst.svelte', ['FangFrenzy']),
    ('overlay.land_dust', '落地沙塵', '角色落地、停輪、Scatter 落地', MUMMY / 'static/assets/sprites/blenderFx/dust.webp', dict(n=20, cols=5, w=384, h=192, fps=30, loop=False), 'normal', '換場景色', 'tools/blender-fx/render_light.py', 'LandDust.svelte／ImpactDustFlip.svelte', ['MummyMayhem', 'VoltMonster', 'FangFrenzy']),
    ('overlay.contact_shadow', '接觸陰影', '角色站在地上（一直開）', MUMMY / 'static/assets/sprites/characterFx/contact_shadow.webp', None, 'normal', '換場景暗色', 'build 時用 numpy 產生（見 CharacterGround.svelte 說明）', 'CharacterGround.svelte／CountShadow.svelte', ['MummyMayhem', 'VoltMonster', 'FangFrenzy']),
    ('overlay.floor_haze', '腳踝浮塵', '角色融入地面（一直開，緩慢平移）', MUMMY / 'static/assets/sprites/characterFx/floor_haze.webp', None, 'normal', '換場景色', '同上', 'CharacterGround.svelte', ['MummyMayhem', 'VoltMonster', 'FangFrenzy']),
    ('overlay.torch_smoke', '火把煙', '背景火焰上方（循環）', MUMMY / 'static/assets/sprites/blenderFx/smoke.webp', dict(n=32, cols=8, w=96, h=192, fps=16, loop=True), 'normal', '0x9a8a76', 'tools/blender-fx/render_smoke.py＋pack_smoke.py', 'TombAtmosphere.svelte', ['MummyMayhem']),
]
for id_, name, when, src, frames, blend, tint, make, runtime, games in OV:
    if not src.exists(): continue
    add(id=id_, kind='overlay', name=name, when=when, tags=['角色' if 'torch' not in id_ else '背景', 'Blender'],
        files={'atlas': put('characters/overlays', src, id_.split('.')[1] + '.webp')}, frames=frames, blend=blend, tint=tint,
        make=make, runtime=runtime, games=games, notes='')

# ───────────────────────── characters: tools
TOOLS = [
    ('tool.grade_character', '角色融入場景（邊光、輪廓、slot 漸暗、去亮暈）', 'tools/blender-fx/grade_character.py', '各款 design/character_grade.json', '審查「角色跟背景不融合」'),
    ('tool.audit_natural', '動作自然度稽核（滑步/骨盆/左右同步/前臂先動/軀幹僵/瞬移/死停）', 'tools/blender-fx/audit_natural.mjs', '最終骨架 json', '「骨骼要自然」「像木偶」'),
    ('tool.natural_fix', '自然度自動修正（世界角速度限速、右手延後 2 格、軀幹反向傾、骨盆不高於站姿）', 'tools/blender-fx/natural_fix.mjs', '最終骨架 json；跑完 audit_rig 要 0', '動作生硬、瞬移、雙手同步'),
    ('tool.amplify_acting', '反應動作放大（旋轉/位移/squash＋手肘保護）', 'tools/blender-fx/amplify_acting.py', '各款 design/acting_amplify.json', '審查「角色動作生硬、幅度小」'),
    ('tool.overlap_pass', '頭／手跟隨與重疊動作（慢半拍、過衝、晃停，彈簧烘成關鍵格）', 'tools/blender-fx/overlap_pass.mjs <skeleton> <keep> [--fresh]', '直接寫進各動作的 head/handL/handR 旋轉', '審查「轉場生硬、缺次級動作」'),
    ('tool.smooth_check', '動作流暢度檢查＋平滑（找頓挫、循環接縫，輕度高斯平滑）', 'tools/blender-fx/smooth_check.mjs <skeleton> [--fix keep]', '寫回有頓挫的旋轉軌道（觸電/一抖不動）', '審查「動作生硬、不流暢」'),
    ('tool.audit_rig', '角色全面稽核：看得見的破圖（翻面三角形）＋關節範圍（手肘、膝蓋、頭、手腕、腰）', 'tools/blender-fx/audit_rig.mjs <skeleton> [--json out]', '讀最終遊戲骨架與 atlas，逐支逐格', '送審前、每次改動作後'),
    ('tool.guard_fix', '自動修破圖／關節超標：找出原因軌道、逐步收小到乾淨為止', 'tools/blender-fx/guard_fix.mjs <skeleton> [--elbow 115] [--keep backup]', '寫回骨架（雙手 IK 動作兩側對稱收）', '稽核不過時'),
    ('tool.cloth_flow', '布料/繃帶跟著動作甩（Blender 布料烘成 flow_<動作>）', 'tools/blender-fx/cloth/sample_anchors.mjs → bake_flow.py → write_flow.py', 'Mascot track 1 播 flow_<動作>', '次級動作（衣物、繃帶、披風）'),
    ('tool.linen_cloth', '背景布條真布料＋陣風（壓縮頂點位移）', 'tools/blender-fx/cloth/bake_linen.py → write_linen.py', 'TombAtmosphere clothVertices', '背景會動的物體'),
    ('tool.torchlight', '火光重打在背景原畫', 'tools/blender-fx/render_torchlight.py → pack_torchlight.py', 'TombAtmosphere（add 混合）', '背景太靜態'),
    ('tool.bg_relight', '閃電/月光/燭光重打光（Volt、Fang）', 'tools/blender-fx/render_bglight.py → pack_bglight.py', 'VoltAtmosphere／FangScene', '背景光影'),
    ('tool.plate_acts', '底圖浮雕/物件原地動作（網格扭像素，不挖洞）', 'apps/MummyMayhem木乃伊/design/build_tomb_fields.py（act 欄位）', 'TombPlate＋mummyAmbienceMotion.surfaceVertices', '背景會動的物體'),
    ('tool.symbol_acts', '獎圖中獎/待機演出（原畫零件進 Blender）', 'tools/blender-fx/render_acts.py（acts_mummy / acts_fang / acts_idle_vf）＋pack_symbols.py', 'SymbolFlipWin.svelte（win 1.5 格出格、idle 1.25 格）', '審查「獎圖太靜態」'),
]
for id_, name, make, runtime, when in TOOLS:
    add(id=id_, kind='tool', name=name, when=when, tags=['工具'], files={}, make=make, runtime=runtime, games=[], notes='')

# ───────────────────────── wins: line games
LINE = dict(beam=dict(n=16, cols=4, w=512, h=128, fps=24, loop=True, note='x 方向可平鋪'), strike=dict(n=18, cols=6, w=256, h=256, fps=30, loop=False), orb=dict(n=16, cols=4, w=128, h=128, fps=20, loop=True))
for kind, fr in LINE.items():
    files = {'core': put('wins/lines/energy', WFX / f'packed/{kind}_core.webp'), 'glow': put('wins/lines/energy', WFX / f'packed/{kind}_glow.webp')}
    nm = {'beam': '能量光束（沿中獎線平鋪）', 'strike': '接點放電（中獎格一次性）', 'orb': '接點光球（循環）'}[kind]
    add(id=f'line.energy_{kind}', kind='line', name=nm, when='line game 中獎線', tags=['line', '可上色', 'Blender'], files=files, frames=fr, blend='add', tint='主題色（glow），core 不上色',
        make='tools/winline-fx/render_fx.py → pack_fx.py', runtime='tools/winline-fx/WinBeams.svelte（各款 WinLines 決定長到哪）', games=['VoltMonster', 'MummyMayhem', 'FangFrenzy'], notes='')
for style, folder, nm, games in (('bandage', 'packed_mummy', '繃帶光帶', ['MummyMayhem']), ('velvet', 'packed_fang', '絲絨緞帶＋銀帶', ['FangFrenzy'])):
    files = {'core': put(f'wins/lines/{style}', WFX / f'{folder}/beam_core.webp'), 'glow': put(f'wins/lines/{style}', WFX / f'{folder}/beam_glow.webp')}
    add(id=f'line.{style}_beam', kind='line', name=nm, when='line game 中獎線（主題款）', tags=['line', '主題', 'Blender'], files=files, frames=LINE['beam'], blend='add / normal（彩色 core）', tint='core 已帶色',
        make=f'tools/winline-fx/render_bandage.py（{style}）', runtime='WinBeams.svelte（換 beam 圖）', games=games, notes='')
for s in ('preview.png', 'fx.json'): put('wins/lines/energy', WFX / f'packed/{s}')

# ───────────────────────── wins: line STYLES v2 (each with its own motion language)
STY = json.loads((WFX / 'packed_styles_v3/styles.json').read_text(encoding='utf-8'))
FAMILY = {'fire': '元素', 'water': '元素', 'ice': '元素', 'chain': '物件', 'coins': '物件', 'rope': '物件', 'vine': '自然', 'petals': '自然', 'sand': '自然', 'neon': '畫風', 'ink': '畫風', 'chalk': '畫風'}
MOTION = {'fire': '火舌各自頻率舔動＋餘燼上飄；線頭引信火球；接點點燃轟起、過衝、餘燼飄散',
          'water': '水流湧浪＋浪尖反光＋甩出水珠；線頭水頭；接點水滴落下、水柱彈起、水冠拋物線落下',
          'ice': '光澤掃過冰刺；線頭冰鑽；接點冰晶快速長出過衝、顫一下碎裂、碎片旋轉落下',
          'chain': '鎖鏈滑動帶垂度、環節擺動；線頭三環；接點環節落下撞擊兩次小彈跳',
          'coins': '翻面波沿著一排傳過去；線頭旋轉金幣；接點噴泉、翻滾、落地彈跳',
          'rope': '三股麻繩扭轉、緩慢下垂波；線頭繩結；接點套索甩開再收緊',
          'vine': '莖擺動、葉子慢半拍飄；線頭捲鬚展葉；接點冒芽、葉子錯開展開、花苞彈開',
          'petals': '花瓣 3D 翻滾、乘風升降；線頭花瓣尾流；接點漩渦甩開再慢慢飄落',
          'sand': '沙流＋沙霧；線頭沙頭；接點噴起、沙落下、沙堆塌開',
          'neon': '燈管嗡鳴、偶爾一暗；線頭燈管尖端；接點招牌三段依序閃爍點亮',
          'ink': '乾筆飛白＋濕潤反光滑過；線頭筆尖；接點墨滴懸停、落下、濺開觸鬚（適合淺色盤面）',
          'chalk': '粉筆顆粒逐四格抖動；線頭粉筆頭＋落粉；接點快速畫勾、粉塵掉落'}
for style, m in STY.items():
    files, by = {}, {}
    for kind in ('node', 'beam', 'head'):
        if kind not in m: continue
        files[kind] = put(f'wins/lines/styles/{style}', WFX / f'packed_styles_v3/{style}_{kind}.webp')
        g = WFX / f'packed_styles_v3/{style}_{kind}_glow.webp'
        if g.exists(): files[f'{kind}_glow'] = put(f'wins/lines/styles/{style}', g)
        k = m[kind]; by[kind] = dict(n=k['n'], cols=k['cols'], w=k['w'], h=k['h'], fps=k['fps'], loop=k['loop'])
    add(id=f'line.style_{style}', kind='line', name=f'{m["name"]}（{FAMILY[style]}系）', when=MOTION[style], tags=['line', FAMILY[style] + '系', 'Blender', 'v3'],
        files=files, frames=by['node'], framesBy=by, blend='normal（光暈層 add）', tint='霓虹的光暈上主題色；其他自帶顏色' if style == 'neon' else '自帶顏色',
        make='tools/winline-fx/render_line_styles_v3.py（v2 動作＋細線寫實質感）→ pack_line_styles.py --v2', runtime="WinBeams.svelte 的 style={{ beam, head, node, beamGlow?, headGlow?, nodeGlow?, tintGlow? }}",
        games=[], notes='光帶 16 格可平鋪循環、線頭 12 格循環（線延伸時貼在最前端）、接點 24 格一次（0.8 s）。尚未接進任何一款。')
put('wins/lines/styles', WFX / 'packed_styles_v3/preview.png'); put('wins/lines/styles', WFX / 'packed_styles_v3/styles.json')

# ───────────────────────── wins: ways games
WAYS = json.loads((WFX / 'packed_ways/ways.json').read_text())
WN = {'pillar': ('轉輪光柱', '每個中獎轉輪由左往右依序升起'), 'bloom': ('中獎格背光', '畫在獎圖下面，柔光圓角方形'),
      'pulse': ('路徑光點', '從這輪中獎格跑到下一輪中獎格'), 'flare': ('金額光痕', '墊在「N WAYS」或金額後面')}
for kind, fr in WAYS.items():
    files = {'core': put('wins/ways', WFX / f'packed_ways/{kind}_core.webp'), 'glow': put('wins/ways', WFX / f'packed_ways/{kind}_glow.webp')}
    add(id=f'ways.{kind}', kind='ways', name=WN[kind][0], when=WN[kind][1], tags=['ways', '可上色', 'Blender'],
        files=files, frames=dict(n=fr['frames'], cols=fr['cols'], w=fr['width'], h=fr['height'], fps=fr['fps'], loop=fr['loop']), blend='add', tint='主題色（glow）',
        make='tools/winline-fx/render_ways.py → pack_ways.py', runtime='tools/winline-fx/WinWaysFx.svelte（layer under：背光；over：光柱/光點/光痕）', games=[], notes='新做、尚未接進任何一款。')
for s in ('preview.png', 'ways.json'): put('wins/ways', WFX / f'packed_ways/{s}')
for comp in ('WinBeams.svelte', 'WinWaysFx.svelte'): put('wins/runtime', WFX / comp)

# ───────────────────────── symbols: act recipes (reference: game-specific art, reusable moves)
for game, folder in (('MummyMayhem', 'acts_mummy'), ('VoltMonster', 'acts_volt'), ('FangFrenzy', 'acts_fang')):
    for kind in ('win', 'idle'):
        src = BFX / 'packed' / (folder if kind == 'win' else folder.replace('acts_', 'idle_'))
        h1 = src / f'h1_{kind}.webp'
        if not h1.exists(): continue
        files = {n: put(f'symbols/{game}/{kind}', src / f'{n}_{kind}.webp') for n in ('h1', 'h2', 'h3', 'h4', 'w', 's') if (src / f'{n}_{kind}.webp').exists()}
        fr = dict(n=36 if kind == 'win' else 24, cols=6, w=256, h=256, fps=24, loop=False)
        add(id=f'symbol.{game}.{kind}', kind='symbol', name=f'{game} 獎圖{"中獎" if kind == "win" else "待機"}演出', when='參考：同類物件可照抄做法（開蓋、倒液體、拍翅、放電、繃帶甩動…）',
            tags=['獎圖', kind, 'Blender', '參考'], files=files, frames=fr, blend='normal', tint=None,
            make='tools/blender-fx/render_acts.py（ACT_SIZE=256；win 用 ACT_VIEW=1.5 ACT_BREAKOUT=1）', runtime='SymbolFlipWin.svelte', games=[game],
            notes='美術是該款專屬；要換皮時照同一支 act 函式換零件圖重算。')

# ───────────────────────── wheels (reference only: relit from Mummy's own wheel art)
add(id='ref.wheel_fx', kind='reference', name='輪盤重打光/指針模糊/翻牌', when='輪盤、轉輪特色', tags=['輪盤', '參考'], files={}, make='（Mummy 輪盤美術重打光，非通用）',
    runtime='MummyMayhem木乃伊/src/components/RareRoulette.svelte、FgArcWheel.svelte', games=['MummyMayhem', 'VoltMonster', 'FangFrenzy'], notes='要用在新款需拿新輪盤美術重算。')

data = {'version': 1, 'entries': entries}
(LIB / 'catalog.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
(LIB / 'catalog.js').write_text('window.LIBRARY = ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')
# the catalogue is also inlined into gallery.html, so the page lists everything however it is opened
import re
g = (LIB / 'gallery.html').read_text(encoding='utf-8')
g = re.sub(r'<script id="catalog">.*?</script>', lambda m: '<script id="catalog">window.LIBRARY = ' + json.dumps(data, ensure_ascii=False) + ';</script>', g, flags=re.S)
(LIB / 'gallery.html').write_text(g, encoding='utf-8')
print('entries', len(entries), {k: sum(1 for e in entries if e['kind'] == k) for k in sorted({e['kind'] for e in entries})})
