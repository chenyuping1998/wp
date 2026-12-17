export const FIGHT_RELEASE = 1390;
export const FIGHT_DIPS = [128, 437, 721];
export const FIGHT_TENSION = [205, 515, 801];
export const FIGHT_REBOUND = [309, 596, 914];
export const CAST_CONTACT = 642;
const CAST_RELEASE = 215;
const FIGHT_LIFT_CHECK = 1000;
const FIGHT_SLAP_LOAD = 1208;
export const FIGHT_SLAP_FRAME = 1230;
export const FIGHT_REGRIP = 1310;

export function createHarborWater(canvas,shore) {
  const ctx=canvas.getContext('2d');
  const {width,height}=canvas;
  const scene=canvas.parentElement;
  let reflection;

  function project() {
    if (!shore.naturalWidth) return;
    const view=scene.getBoundingClientRect();
    const mask=canvas.getBoundingClientRect();
    if (!view.width || !mask.height) return;
    const position=parseFloat(getComputedStyle(scene,'::before').backgroundPositionX.split(',').at(-1))/100;
    const cover=Math.max(view.width/shore.naturalWidth,view.height/shore.naturalHeight);
    reflection={
      x:(mask.left-view.left-(view.width-shore.naturalWidth*cover)*position)/cover,
      y:(mask.top-view.top-view.height+shore.naturalHeight*cover)/cover,
      width:mask.width/cover,
      height:mask.height/cover,
    };
  }

  function draw(now) {
    ctx.clearRect(0,0,width,height);
    if (reflection) {
      // Displace only the painted reflection, as in Ink Studio's water-mask recipe.
      const margin=reflection.width*.009;
      const band=4;
      for (let y=0;y<height;y+=band) {
        const depth=y/height;
        const wave=.64*Math.sin(y*.18-now*.0018)+.36*Math.sin(y*.09+now*.0011);
        const shift=wave*margin*(.25+depth*.75);
        ctx.globalAlpha=.52*Math.min(1,depth*4.2);
        ctx.drawImage(shore,reflection.x+margin+shift,reflection.y+depth*reflection.height,
          reflection.width-2*margin,band*reflection.height/height,0,y,width,band);
      }
    }
    for (let row=0; row<4; row++) {
      const length=48+row*26;
      const gap=90+row*24;
      const depth=15+row*17;
      for (let i=-1; i<Math.ceil(width/gap)+1; i++) {
        const phase=now*(.00058+row*.00019)+i*2.37+row*1.76;
        const x=i*gap+row*23+13*Math.sin(phase);
        const y=depth+1.8*Math.cos(phase)+2*Math.sin(i*1.4);
        ctx.globalAlpha=(.14+row*.05)*(.62+.38*Math.sin(phase)**2);
        ctx.beginPath(); ctx.moveTo(x,y);
        ctx.bezierCurveTo(x+length*.28,y-3,x+length*.65,y+3,x+length,y);
        ctx.lineWidth=1+row*.37; ctx.strokeStyle='#9dd2de'; ctx.stroke();
        ctx.globalAlpha*=.65;
        ctx.beginPath(); ctx.moveTo(x+length*.17,y+3);
        ctx.quadraticCurveTo(x+length*.5,y+1,x+length*.82,y+4);
        ctx.strokeStyle='#315d72'; ctx.stroke();
      }
    }
    ctx.globalAlpha=1;
  }

  const layout=new ResizeObserver(()=>{project();draw(lastTime);});
  let lastTime=0;
  const loaded=()=>{project();draw(lastTime);};
  layout.observe(scene);
  if (shore.complete && shore.naturalWidth) project();
  else shore.addEventListener('load',loaded,{once:true});
  return {
    draw(now) { lastTime=now; draw(now); },
    close() { layout.disconnect(); shore.removeEventListener('load',loaded); },
  };
}

export function createRod(canvas, {tailWater,crestWater,foam}, onTailSplash, onFloatSplash, onMotionSound) {
  const ctx=canvas.getContext('2d');
  const W = 1672;
  const tau = Math.PI * 2;
  const clamp = (x, lo = 0, hi = 1) => Math.min(Math.max(x, lo), hi);
  const mix = (a, b, p) => a + (b - a) * p;
  const ease = p => p * p * (3 - 2 * p);
  const ramp = (t, a, b) => clamp((t - a) / (b - a));
  const pulse = (t, a, b) => Math.sin(Math.PI * ramp(t, a, b));
  const water = [1594, 652];
  const deckEdge=700;
  const surfaceAt=(x,now)=>water[1]+1.65*Math.sin((x-water[0])*.046+now*.0016);
  const surfaceDrift=(x,now)=>3+6*Math.sin((x-water[0])*.026+now*.0011);
  const rebound = (t, at, duration, cycles) => {
    const u = ramp(t, at, at + duration);
    return Math.sin(u * tau * cycles) * (1 - u) ** 2;
  };
  const clips = {
    cast: {duration:1200,pose:[
      [0,0,0,0],[137,-.19,-.27,0],[211,-.098,-.14,.03],[293,.088,.63,-.39],
      [401,.071,.26,-.76],[542,.037,.15,-1.07],[642,-.036,-.14,-1.10],[785,.022,.09,-.97],
      [980,0,.04,-.91],[1200,0,0,-.91],
    ]},
    nibble: { duration: 920, pose: [[0,0,0,0],[115,.029,.19,0],[190,.048,.32,.02],[255,-.043,-.19,.21],[410,.024,.14,.31],[530,-.022,-.08,.40],[920,0,0,.46]] },
    skim: { duration: 1330, pose: [[0,0,0,0],[245,.035,.26,.07],[390,.061,.42,.19],[520,-.088,-.35,.91],[710,-.026,.13,1.56],[945,.026,.16,1.93],[1100,-.017,-.075,2.03],[1330,0,0,2.08]] },
    quiet: { duration: 2240, result: 0, done: '無獎 · 撈起一隻手套，轉身又滑回水裡', pose: [[0,0,0,0],[210,.03,.16,0],[460,.065,.35,.15],[620,.054,.42,.38],[850,-.12,-.21,1.5],[1130,-.039,.13,2.08],[1460,.045,.25,2.22],[1650,-.051,-.36,2.56],[1930,.01,.04,2.67],[2240,0,0,2.67]] },
    escape: { duration: 1990, result: 0, done: '脫鉤 · 浮標突然彈起，只帶回幾滴水', pose: [[0,0,0,0],[275,.034,.24,.05],[490,.069,.44,.16],[743,.07,.52,.22],[865,-.162,-.49,.36],[967,.041,.21,.99],[1090,-.068,-.20,1.39],[1330,.031,.089,1.8],[1540,-.018,-.04,2.05],[1990,0,0,2.07]] },
    line: { duration: 1500, result: 1.2, done: '線獎 · 竿尖先點一下，再俏皮補一下', pose: [[0,0,0,0],[155,-.012,-.06,0],[255,.026,.26,0],[320,-.045,-.29,.25],[476,.01,.10,.47],[590,.019,.15,.51],[680,-.027,-.16,.63],[1010,0,.01,.71],[1500,0,0,.71]] },
    loot: { duration: 2050, result: 24, done: 'LootLine · 三格各亮一拍，浮標跟著點頭', pose: [[0,0,0,0],[440,.028,.17,0],[640,-.059,-.24,.26],[740,.024,.13,.51],[825,-.046,-.17,.7],[932,.02,.11,.93],[1010,-.06,-.24,1.29],[1320,.015,.06,1.61],[2050,0,0,1.61]] },
    collect: { duration: 2860, result: 186, done: '收魚 · 50 + 12，乘 ×3 後入帳 186.00', pose: [[0,0,0,0],[275,.044,.25,.08],[565,.083,.48,.17],[705,.05,.34,.39],[900,-.14,-.34,1.41],[1100,-.045,.18,2.16],[1390,.027,.24,2.86],[1630,-.113,-.18,3.68],[1910,.02,.12,4.58],[2280,-.03,-.03,5.03],[2860,0,0,5.03]] },
    fight: { duration: 1990, pose: [
      [0,.013,.07,0],[128,.046,.27,-.05],[205,.073,.42,-.15],[309,-.076,-.28,.51],
      [437,.051,.30,.45],[515,.078,.47,.29],[596,-.097,-.31,1.09],
      [721,.055,.30,1.01],[801,.085,.54,.78],[914,-.151,-.50,2.11],
      [1015,-.091,-.13,2.52],[1080,.030,.38,2.43],[1140,.076,.64,2.31],[FIGHT_SLAP_LOAD,.081,.69,2.20],
      [1268,-.10,-.44,2.39],[1336,-.129,-.34,2.91],[1430,-.051,.14,3.29],[1580,.023,.078,3.74],[1990,0,0,3.83],
    ] },
    ice: { duration: 2220, result: null, done: '破冰 · 50 解封，200 仍凍著，盤旁釣竿跟著回彈', pose: [[0,0,0,0],[330,-.026,-.12,0],[560,.038,.22,.11],[805,.057,.31,.27],[980,.068,.42,.45],[1100,-.105,-.38,.75],[1330,.03,.13,1.42],[1700,-.013,-.07,1.83],[2220,0,0,1.83]] },
    iceDouble: { duration: 2570, result: null, done: '連續破冰 · 50、20 依序解封，200 保留冰殼', pose: [[0,0,0,0],[330,-.026,-.12,0],[800,.051,.27,.1],[980,.062,.38,.27],[1100,-.075,-.24,.67],[1290,.022,.10,.83],[1530,.076,.51,1.08],[1680,-.126,-.44,1.49],[1940,.025,.14,2.31],[2190,-.022,-.06,2.55],[2570,0,0,2.55]] },
    big: { duration: 3990, result: 120, done: '大獎升級 · 走數到 120.00 後入帳', pose: [[0,0,0,0],[270,.042,.21,0],[520,.085,.50,.22],[745,-.15,-.47,1.24],[1060,.037,.26,2.49],[1440,-.02,.10,3.14],[1920,.075,.41,3.35],[2150,.084,.54,3.49],[2440,-.167,-.52,5.03],[2700,.05,.25,6.52],[3020,-.065,-.13,7.21],[3450,.007,.035,7.64],[3990,0,0,7.64]] },
    free: { duration: 2600, result: null, done: '免費轉入場 · 15 轉', pose: [[0,0,0,0],[200,.016,.08,0],[410,.053,.29,.25],[720,-.125,-.49,1.38],[955,.033,.13,2.15],[1310,-.045,-.08,2.44],[1740,.01,.02,2.5],[2600,0,0,2.5]] },
    extra: { duration: 1880, result: null, done: '加轉 · +5 已寫入剩餘轉數', pose: [[0,0,0,0],[235,.024,.16,.05],[430,.04,.23,.19],[590,-.084,-.31,.85],[790,.027,.09,1.25],[1050,-.047,-.19,1.69],[1310,.01,.05,1.9],[1880,0,0,1.9]] },
    exit: { duration: 2470, result: 405.2, done: '免費轉退場 · 405.20 已入帳', pose: [[0,0,0,0],[220,.035,.25,.41],[480,.055,.28,1.05],[830,-.081,-.23,2.61],[1230,-.028,-.12,4.01],[1590,.018,.06,4.75],[1890,-.009,-.03,4.81],[2470,0,0,4.81]] }
  };
  // Time, load at the tip, and change in length of the upper sections.
  const loads = {
    cast:[[0,0,0],[145,.24,-.018],[293,.77,.075],[421,.32,.04],[642,.32,-.035],[755,.10,.02],[1000,0,0]],
    nibble: [[0,0,0],[190,.43,.041],[255,.17,-.042],[400,.21,.027],[720,0,0]],
    skim: [[0,0,0],[390,.49,.075],[515,.25,-.07],[710,.24,.031],[1040,.08,-.027],[1330,0,0]],
    quiet: [[0,0,0],[638,.41,.046],[860,.23,-.05],[1620,.23,.035],[1890,0,0]],
    escape: [[0,0,0],[490,.34,.055],[830,.83,.09],[920,.04,-.11],[1090,.14,.04],[1500,0,0]],
    line: [[0,0,0],[255,.29,.028],[322,.1,-.034],[586,.22,.02],[690,.08,-.025],[1010,0,0]],
    loot: [[0,0,0],[625,.34,.047],[715,.20,-.03],[825,.44,.046],[931,.20,-.04],[1010,.59,.065],[1130,.17,-.065],[1500,0,0]],
    collect: [[0,0,0],[565,.64,.08],[719,.80,.095],[925,.4,-.075],[1190,.48,.058],[1630,.31,-.055],[1920,.28,.028],[2400,0,0]],
    fight: [
      [0,0,0],[128,.58,.064],[205,.79,.096],[309,.16,-.073],[387,.12,.023],
      [437,.59,.067],[515,.90,.106],[596,.18,-.092],[659,.10,.03],
      [721,.67,.078],[801,1,.119],[914,.35,-.108],[1020,.30,.031],[1090,.74,.067],[1150,.94,.095],
      [FIGHT_SLAP_LOAD,1,.115],[1268,.29,-.106],[1340,.20,.046],[1430,.14,-.024],[1780,0,0],
    ],
    ice: [[0,0,0],[790,.25,.04],[980,.88,.092],[1110,.22,-.096],[1300,.21,.045],[1640,0,0]],
    iceDouble: [[0,0,0],[980,.69,.075],[1120,.25,-.074],[1320,.37,.047],[1530,.98,.112],[1690,.24,-.105],[1920,.18,.038],[2380,0,0]],
    big: [[0,0,0],[520,.79,.098],[753,.43,-.083],[1070,.29,.04],[1630,.17,-.033],[2145,1,.118],[2450,.38,-.105],[2710,.27,.051],[3460,0,0]],
    free: [[0,0,0],[520,.59,.07],[745,.23,-.083],[1000,.23,.035],[1450,0,0]],
    extra: [[0,0,0],[435,.43,.051],[600,.18,-.055],[850,.14,.03],[1320,0,0]],
    exit: [[0,0,0],[510,.41,.057],[850,.18,-.043],[1060,.12,.02],[1590,0,0]],
  };
  // Screen offset of the cork grip, vertical foreshortening, and glove grip.
  const handPoses = {
    cast:[[0,0,0,0,0],[88,12,18,.07,.82],[154,28,42,.16,1],[215,13,19,.08,1],
      [306,-7,-58,.23,1],[425,-3,-42,.18,.93],[642,3,-21,.09,.64],[807,5,-3,.018,.39],[984,0,0,0,0]],
    line:[[0,0,0,0,0],[128,0,0,0,.16],[255,5,-7,.025,.54],[348,8,5,.033,.61],[600,4,0,.01,.38],[825,0,0,0,0]],
    loot:[[0,0,0,0,0],[460,0,0,0,.28],[640,7,2,.034,.61],[825,10,6,.047,.80],
      [1020,16,12,.07,.92],[1320,8,4,.03,.56],[1560,0,0,0,0]],
    quiet:[[0,0,0,0,0],[620,3,-2,.01,.33],[855,17,12,.05,.90],[1010,12,8,.034,.77],
      [1450,11,0,.04,.69],[1640,20,18,.073,.94],[1740,9,-10,.032,.58],[1940,0,0,0,0]],
    skim:[[0,0,0,0,0],[270,6,-3,.02,.43],[490,21,18,.09,.91],[730,12,11,.04,.69],[1110,0,0,0,0]],
    collect:[[0,0,0,0,0],[490,4,-13,.052,.55],[700,9,-8,.033,.73],[928,24,20,.10,1],
      [1320,9,-10,.047,.74],[1640,20,20,.08,.9],[2250,0,0,0,0]],
    fight:[[0,0,0,0,0],[107,5,-16,.07,.55],[206,1,-21,.071,.86],[311,17,9,.032,.88],
      [514,0,-23,.065,.88],[600,19,13,.054,1],[802,2,-31,.087,1],[946,26,22,.14,1],
      [1015,24,20,.125,1],[1090,14,-4,.089,1],[1150,7,-16,.062,1],[FIGHT_SLAP_LOAD,4,-23,.055,1],
      [1268,33,31,.152,1],[1335,21,17,.106,.98],[1455,11,8,.042,.71],[1650,0,0,0,0]],
    escape:[[0,0,0,0,0],[527,2,-8,.042,.33],[879,20,17,.097,.93],[1280,7,11,.05,.55],[1660,0,0,0,0]],
  };
  const crankPoses = {
    skim:[[0,0],[350,0],[500,.92],[835,.86],[1080,0]],
    collect:[[0,0],[640,0],[840,1],[1290,.85],[1560,1],[2040,.77],[2330,0]],
    fight:[[0,0],[211,0],[297,.86],[382,.75],[443,0],[530,0],[592,.96],[684,.73],
      [745,0],[811,0],[908,1],[1000,.97],[1068,.28],[1130,.22],[1210,.21],
      [1260,.38],[FIGHT_REGRIP,.74],[1350,1],[1510,.92],[1660,0]],
  };
  function poseAt(frames, t, linear=-1) {
    const end = frames.find(frame => frame[0] >= t) || frames.at(-1);
    const start = frames[Math.max(0, frames.indexOf(end) - 1)];
    const p = start === end ? 0 : ramp(t, start[0], end[0]);
    return start.slice(1).map((value, i) => mix(value, end[i + 1], i===linear?p:ease(p)));
  }

  function stroke(points, color, width) {
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (const point of points.slice(1)) ctx.lineTo(...point);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.stroke();
  }

  function ellipse(x, y, rx, ry, fill, border, width = 1, angle = 0) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, angle, 0, tau);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (border) { ctx.strokeStyle = border; ctx.lineWidth = width; ctx.stroke(); }
  }

  function panel(x, y, w, h, fill, border, radius = 18, width = 3) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, radius);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (border) { ctx.strokeStyle = border; ctx.lineWidth = width; ctx.stroke(); }
  }

  function makeRod(lean, flex, load=0, reach=0, gripX=0, gripY=0, foreshorten=0) {
    const nodes = [];
    let x=1459+gripX, y=708+gripY;
    const bend = flex > 0 ? flex * .32 : flex;
    for (let i = 0; i <= 80; i++) {
      const u = i / 80;
      const a = .095 + .53 * u * u + lean * (.27 + .63 * u * u)
        + bend * u * (.05 + .95 * u * u) + load * (.48 * u ** 5 - .104 * (.32 + .68 * u));
      const segment = 7.07 * (1 + reach * ease(ramp(u, .24, .83)));
      nodes.push({ x, y, a });
      x += Math.sin(a) * segment * (1-.45*foreshorten);
      y -= Math.cos(a) * segment * (1-foreshorten);
    }
    return nodes;
  }

  const near = (rod, u) => rod[Math.round(u * 80)];
  const offset = (p, across) => [p.x + Math.cos(p.a) * across, p.y + Math.sin(p.a) * across];

  function strip(rod, start, end, left, right, color) {
    const first = Math.round(start * 80), last = Math.round(end * 80);
    ctx.beginPath();
    ctx.moveTo(...offset(rod[first],left(first/80)));
    for (let i = first+1; i <= last; i++) ctx.lineTo(...offset(rod[i],left(i/80)));
    for (let i = last; i >= first; i--) ctx.lineTo(...offset(rod[i],right(i/80)));
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
  }

  function drawShaft(rod) {
    const width = u => 2 + 14 * (1 - u) ** .8;
    const lacquer = ctx.createLinearGradient(1414,695,1610,147);
    lacquer.addColorStop(0,'#15384a'); lacquer.addColorStop(.48,'#246479'); lacquer.addColorStop(1,'#2b5368');
    const sheen = ctx.createLinearGradient(1435,685,1613,149);
    sheen.addColorStop(0,'#315c6c'); sheen.addColorStop(.33,'#6795a4'); sheen.addColorStop(.74,'#acccd1'); sheen.addColorStop(1,'#74adba');
    strip(rod, 0, 1, u => -width(u), width, '#0a2a3c');
    strip(rod, 0, 1, u => -.84 * width(u), u => .72 * width(u), lacquer);
    strip(rod, .19, 1, u => -.65 * width(u), u => -.19 * width(u), '#4f8794');
    strip(rod, .22, .96, u => -.51 * width(u), u => -.31 * width(u), sheen);
    strip(rod, .014, .215, () => -18, () => 18, '#402f20');
    strip(rod, .02, .207, () => -16, () => 15, '#b57c45');
    strip(rod, .02, .207, () => -15, () => 7, '#e2ab67');
    strip(rod, .021, .205, () => -13, () => -7, '#f9cb88');
    for (let i = 0; i < 28; i++) {
      const p = near(rod, .025 + (i * 17 % 29) / 167);
      const point = offset(p, (i * 13 % 24) - 11);
      ellipse(...point, 1 + i % 3 * .4, .85, i % 4 ? '#a86c38' : '#fce1a4', null, 0, p.a);
    }
    for (const [center, span] of [[.018,.014],[.217,.018],[.257,.012],[.46,.010],[.666,.009],[.81,.008],[.989,.009]]) {
      const r = center < .23 ? 19 : width(center) + 2;
      strip(rod, center - span, Math.min(1, center + span), () => -r, () => r, '#582c1d');
      strip(rod, center - span, center + span * .49, () => -r, () => r - 1, '#c66b2f');
      strip(rod, center - span, center + span * .49, () => -.72 * r, () => -.37 * r, '#ffe3a1');
    }
  }

  function drawReel(rod, turns) {
    const seat = near(rod, .247);
    const [x, y] = offset(seat, 44);
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(seat.a);
    stroke([[-35,0],[-8,3]], '#1c3542', 16);
    stroke([[-32,-3],[-8,0]], '#bd7a39', 5);
    const gold = ctx.createLinearGradient(-26, -30, 25, 35);
    gold.addColorStop(0, '#ffdb8c'); gold.addColorStop(.42, '#bc762e'); gold.addColorStop(.72, '#72402a'); gold.addColorStop(1, '#d39346');
    ellipse(3, 2, 33, 43, '#192d38', '#071b27', 5);
    ellipse(4, 0, 29, 39, gold, '#3e2822', 3);
    ellipse(9, 0, 21, 31, '#18384d', '#f4bd68', 3);
    const spool = ctx.createRadialGradient(-1,-7,2,9,0,29);
    spool.addColorStop(0,'#dbe2ba'); spool.addColorStop(.25,'#d1995e'); spool.addColorStop(1,'#64442c');
    ellipse(9, 0, 14, 23, spool, '#5a402f', 1.7);
    for (const y0 of [-10,-5,0,5,10]) stroke([[2,y0],[15,y0+1]], '#f6e4ad75', 1);
    ctx.translate(9, 0);
    ctx.rotate(turns * tau);
    ellipse(0, 0, 18, 18, '#bf7938', '#ffe2a0', 2);
    for (let i = 0; i < 5; i++) {
      const a = i * tau / 5;
      ellipse(Math.cos(a) * 12, Math.sin(a) * 12, 2.6, 2.6, '#233d4b');
    }
    stroke([[0,0],[22,5],[31,13]], '#392823', 10);
    stroke([[0,-2],[22,3],[31,11]], '#f9bc62', 4);
    ellipse(34, 14, 9, 7, '#b85c2d', '#69331e', 3);
    ellipse(31, 12, 4, 2, '#edac69');
    ctx.restore();
    const angle=seat.a+turns*tau;
    return {
      guide:[x-7,y-29],
      knob:[x+9*Math.cos(seat.a)+34*Math.cos(angle)-14*Math.sin(angle),
        y+9*Math.sin(seat.a)+34*Math.sin(angle)+14*Math.cos(angle)],
      angle,
    };
  }

  const floatPaths = {
    nibble: [[125,1599,620,.38],[197,1594,649,.77],[286,1587,604,.50],[410,1591,630,.43],[680,null,null,.12]],
    skim: [[250,1607,606,.37],[390,1594,654,.88],[465,1582,619,.94],[645,1548,449,.86],[795,1559,430,.50],[1080,1593,485,.27],[1330,null,null,.12]],
    quiet: [[230,1615,489,.26],[448,1594,632,.91],[635,1594,646,.96],[875,1559,435,.86],[1110,1580,421,.52],[1450,1560,442,.81],[1640,1588,508,.34],[2160,null,null,.12]],
    escape: [[270,1615,493,.36],[490,1594,637,.91],[740,1606,651,.97],[840,1604,680,1],[934,1540,358,.23],[1065,1575,313,.12],[1260,1630,480,.49],[1450,1608,429,.27],[1870,null,null,.12]],
    collect: [[265,1612,487,.31],[565,1594,638,.83],[675,1585,665,1],[740,1579,626,.98],[970,1546,411,.96],[1090,1566,397,.77],[1380,1588,493,.89],[1620,1539,365,1],[1920,1576,396,.55],[2220,1592,478,.41],[2770,null,null,.12]],
    fight: [
      [0,1608,622,.36],[62,1598,599,.52],[128,1591,633,.65],[205,1599,670,1],[309,1575,591,.33],[377,1582,613,.26],
      [437,1602,637,.68],[515,1608,682,1],[596,1588,576,.28],[657,1591,611,.22],
      [721,1608,640,.76],[801,1616,690,1],[914,1559,503,.85],[1025,1537,390,.61],
      [1080,1545,410,.80],[1140,1564,479,.95],[1174,1587,500,1],[FIGHT_SLAP_LOAD,1603,520,1],
      [FIGHT_SLAP_FRAME,1610,541,1],
      [1262,1613,522,.94],[1310,1583,419,.67],[1405,1556,377,.38],[1510,1581,430,.35],[1910,null,null,.12],
    ],
    ice: [[500,1620,487,.28],[860,1608,570,.66],[980,1594,666,1],[1130,1534,394,.85],[1310,1572,371,.47],[1520,1606,445,.46],[2120,null,null,.12]],
    iceDouble: [[565,1620,500,.38],[980,1594,656,.98],[1120,1548,462,.83],[1280,1580,469,.57],[1530,1594,678,1],[1690,1534,358,.88],[1900,1566,376,.47],[2440,null,null,.12]],
    big: [[230,1620,452,.29],[518,1594,668,1],[735,1554,452,.99],[1040,1584,377,.56],[1440,1556,436,.65],[1870,1591,559,.75],[2130,1594,684,1],[2420,1519,337,1],[2660,1572,314,.47],[2920,1564,446,.62],[3530,null,null,.12]],
    free: [[338,1606,539,.49],[520,1594,652,.98],[755,1535,319,.86],[1000,1578,317,.38],[1260,1607,422,.51],[1880,null,null,.12]],
    extra: [[365,1608,501,.47],[590,1548,363,.9],[770,1592,421,.5],[1070,1556,368,.77],[1530,null,null,.12]],
    exit: [[254,1602,482,.65],[530,1588,518,.98],[830,1554,322,.93],[1050,1549,302,.66],[1300,1574,317,.38],[1840,null,null,.12]]
  };

  function castFloat(t, ambient) {
    const nearX=1525, farX=1632;
    const landing=surfaceAt(farX,ambient)-23;
    if (t<CAST_RELEASE) {
      const p=ease(ramp(t,0,CAST_RELEASE));
      return [mix(1598,nearX,p),mix(surfaceAt(1598,ambient)-29,447,p),mix(.24,.83,p),mix(1,1.22,p)];
    }
    if (t<CAST_CONTACT) {
      const p=ramp(t,CAST_RELEASE,CAST_CONTACT);
      return [mix(nearX,farX,p),mix(447,landing,p)-760*p*(1-p),
        .83-.56*Math.sin(Math.PI*p)+.02*p,mix(1.22,.86,p)];
    }
    const settle=ease(ramp(t,CAST_CONTACT,CAST_CONTACT+300));
    const slide=pulse(t,CAST_CONTACT+86,CAST_CONTACT+295);
    const x=mix(farX,1614,settle)-7*slide;
    const y=surfaceAt(x,ambient)-mix(23,28,settle)+rebound(t,CAST_CONTACT,360,1.5)*11+3*slide;
    return [x,y,mix(.85,.26,settle)+.10*slide,mix(.86,.92,settle)];
  }

  function bobberPosition(key, t, tip, ambient) {
    if (key==='cast') return castFloat(t,ambient);
    if (key==='idle') {
      const x=1598+6*Math.sin(ambient*.0016);
      return [x,surfaceAt(x,ambient)-29+2*Math.sin(ambient*.0025),.24,1];
    }
    const rest = [Math.min(1644, tip.x + 16 + 7 * Math.sin(ambient * .0026)), tip.y + 236 + 7 * Math.sin(ambient * .004), .12,1];
    if (key === 'line' || key === 'loot') {
      const taps = key === 'line' ? [[250,48],[586,26]] : [[640,33],[825,25],[1010,38]];
      const dip = taps.reduce((offset, [at, depth]) => offset + depth * (pulse(t, at - 95, at + 76) - .29 * rebound(t, at + 75, 280, 1.65)), 0);
      return [rest[0] - .16 * dip, rest[1] + dip, clamp(.16 + Math.abs(dip) / 55),1];
    }
    let from = [0,rest[0],rest[1],rest[2]];
    for (const to of floatPaths[key] || []) {
      if (t <= to[0]) {
        const p = ease(ramp(t, from[0], to[0]));
        return [mix(from[1], to[1] ?? rest[0], p), mix(from[2], to[2] ?? rest[1], p), mix(from[3], to[3], p),1];
      }
      from = to;
    }
    return rest;
  }

  function drawRod(pose, key, t, drift, transition, speed, settle) {
    const [lean,bend,turns,load,reach,gripX,gripY,foreshorten,hand,crank]=pose;
    const rod=makeRod(lean,bend,load,reach,gripX,gripY,foreshorten);
    const tip = rod.at(-1);
    const position = bobberPosition(key, t, tip, drift);
    const target = settle>0
      ? bobberPosition('idle',t,tip,drift).map((value,index)=>mix(position[index],value,settle))
      : position;
    const bobber = transition.from?.bobber.map((value,index)=>mix(value,target[index],transition.progress)) ?? target;
    const [bobX,bobY,tension,floatScale]=bobber;
    const surface=surfaceAt(bobX,drift);
    const [previousX] = bobberPosition(key, Math.max(0,t-26), tip, drift);
    drawShaft(rod);
    const reel=drawReel(rod,turns);
    const eyes = [.43,.63,.80,.965,1].map((u, i) => {
      const p = near(rod, u);
      const center = offset(p, [16,12,9,5,2][i]);
      const edge = offset(p, [9,7,5,3,0][i]);
      const radius = [5.8,4,3.1,2,2.4][i];
      stroke([edge,center], '#8f542b', 3);
      ellipse(...center, radius, radius + 1, '#174151', '#f5c782', 2.2, p.a);
      return center;
    });
    stroke([reel.guide, ...eyes], '#f6e4bdbd', 1.9);
    const [tx, ty] = eyes.at(-1);
    const dx = bobX - tx, dy = bobY - ty;
    const tautness = clamp(tension + load * .19);
    const slack = 1 - tautness;
    const lineRecoil=key==='fight'
      ? FIGHT_REBOUND.reduce((sum,at)=>sum+.52*rebound(t,at,280,1.8),0)+.69*rebound(t,1244,390,1.75)
      : .30*rebound(t,key==='ice'?1100:720,650,2);
    const swing=.14*Math.sin(drift*.004)+lineRecoil+clamp((target[0]-previousX)*.014,-.32,.32);
    const castLoop=key==='cast'?pulse(t,CAST_RELEASE,CAST_CONTACT):0;
    const coast=key==='cast'?rebound(t,CAST_CONTACT,420,1.65):0;
    if (castLoop>.025) drawLinePayout(reel.knob,castLoop);
    ctx.beginPath();
    ctx.moveTo(tx,ty);
    ctx.bezierCurveTo(tx+dx*.31-28*slack-22*castLoop+18*coast,ty+dy*.33+19*slack-39*castLoop,
      bobX-dx*.24+(24+swing*36)*slack+29*castLoop-26*coast,bobY-dy*.24+26*slack-28*castLoop,bobX,bobY);
    ctx.save();
    if (bobY > surface) {
      const submerged = new Path2D();
      submerged.rect(1415,surface,W-1415,deckEdge-surface);
      ctx.save();
      ctx.clip(submerged);
      ctx.strokeStyle = '#96c4c9a6'; ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.restore();
      const air = new Path2D();
      air.rect(1415,119,W-1415,surface-119);
      ctx.clip(air);
    }
    ctx.lineWidth = 2.2 + tautness * 2.3;
    ctx.strokeStyle = '#173e5573';
    ctx.stroke();
    ctx.lineWidth = 1.38 + tautness * 1.25;
    ctx.strokeStyle = '#fff4d9';
    ctx.stroke();
    ctx.restore();
    if (transition.progress >= .72) {
      const tail=drawCatch(key,t,bobX,bobY,tautness,drift);
      if (key==='fight') trackFightTail(tail,t,drift,speed,tip);
    }
    const depth=bobY+36*floatScale-surface;
    trackFloat(bobX,depth,drift,speed,key);
    const wet=depth>0;
    if (wet) drawSubmergedFloat(bobX,bobY,surface,drift,load,floatScale);
    ctx.save();
    if (wet) {
      ctx.beginPath(); ctx.rect(1415,119,W-1415,surface-119); ctx.clip();
    }
    ctx.translate(bobX, bobY);
    ctx.rotate(clamp(-dx / 240, -.38, .38) * tautness + swing * (1 - tautness * .6));
    ctx.scale(floatScale*(wet?1+load*.17:1),floatScale*(wet?1-load*.13:1));
    ellipse(0, 2, 4.5, 5.8, null, '#f2ba5e', 2.9);
    const coat = ctx.createLinearGradient(-13, 9, 15, 30);
    coat.addColorStop(0, '#fff1a8'); coat.addColorStop(.22, '#ffad54'); coat.addColorStop(.66, '#df5225'); coat.addColorStop(1, '#853018');
    ellipse(0, 20, 14, 15.8, coat, '#8b4a26', 1.5);
    ctx.save();
    ctx.clip();
    panel(-16, 15, 34, 9, '#ffe9bb', null, 2);
    ctx.restore();
    ellipse(-4.5, 10.8, 4, 2.5, '#fff4c4');
    if (key === 'escape' && t >= 865 && t < 1840) {
      const show = ramp(t,865,930) * (1-ramp(t,1660,1840));
      ctx.globalAlpha = show;
      stroke([[0,36],[-1,45]], '#fff1c9', 1.8);
      ctx.beginPath(); ctx.moveTo(-1,44); ctx.quadraticCurveTo(-8,55,1,59); ctx.quadraticCurveTo(10,61,10,51);
      ctx.strokeStyle = '#3f5264'; ctx.lineWidth = 3.5; ctx.stroke();
      stroke([[8,54],[10,51],[13,53]], '#e6e3d6', 1.5);
      const drip = ramp(t,910,1240);
      ctx.globalAlpha *= Math.sin(drip*Math.PI);
      ellipse(-13,53+drip*42,2.1,4.3,'#ceeff7',null,0,-.22);
      ellipse(13,64+drip*48,2.5,5,'#dbf4fb',null,0,.24);
    }
    ctx.restore();
    if (hand>.025) drawGrip(near(rod,.12),hand,gripY,tautness);
    if (crank>.025) drawCrankGrip(reel.knob,crank,reel.angle,tautness);
    if (!crankHeld && crank>=.73) {
      crankHeld=true;
      onMotionSound?.('crank',key==='fight'? .79:.58);
    } else if (crank<.38) crankHeld=false;
    return bobber;
  }

  function drawSubmergedFloat(x, y, surface, drift, load, scale) {
    const depth = clamp((y + 36*scale - surface) / 56);
    ctx.save();
    ctx.beginPath(); ctx.rect(1415,surface,W-1415,deckEdge-surface); ctx.clip();
    ctx.globalAlpha = .38 * (1 - depth * .67);
    ellipse(x+2*Math.sin(drift*.012),y+20*scale,14*scale,15*scale,'#db704d','#6aa2ad',1.5);
    ctx.globalAlpha = depth * load * .6;
    for (let i = 0; i < 3; i++) {
      const rise = (drift / 470 + i / 3) % 1;
      ellipse(x + (i - 1) * 9 + rise * 3, surface + 3 + 31 * (1 - rise),
        1.8 + i * .35, 1.35 + i * .25, null, '#b9eaf0', 1.4);
    }
    ctx.restore();
    ctx.save();
    ctx.globalAlpha=(.29+.17*load)*(1-clamp((depth-.5)*1.9));
    ellipse(x,surface,13+12*depth,1.8+2*depth,null,'#a8e7ed',1.6);
    ctx.restore();
  }

  let lastFloat, floatWet=false;
  let waterContacts=[], floatWake=[], lastSkim=-Infinity, castSent=false, crankHeld=false;
  function trackFloat(x,depth,now,speed,key) {
    if (lastFloat && now-lastFloat.now>0 && now-lastFloat.now<180) {
      const entering=!floatWet && depth>=1.2;
      const lifting=floatWet && depth<=-1.2;
      const dt=(now-lastFloat.now)*speed;
      const dx=x-lastFloat.x;
      if (floatWet && lastFloat.depth>1 && depth>1 && depth<47 && Math.abs(dx)/dt>.036 &&
          (!floatWake.length || now-floatWake.at(-1).now>=24)) {
        const force=clamp(Math.abs(dx)/dt*4,.24,.9);
        floatWake.push({x:x-4*Math.sign(dx),direction:Math.sign(dx),now,force});
        if (force>.36 && now-lastSkim>285 && now-lastFloatImpact>90) {
          lastSkim=now;
          onMotionSound?.('skim',force);
        }
      }
      if (entering || lifting) {
        const p=clamp(lastFloat.depth/(lastFloat.depth-depth));
        const center=mix(lastFloat.x,x,p);
        const force=clamp(Math.abs(depth-lastFloat.depth)/dt*1.8,.24,1);
        const direction=clamp(dx/dt*110,-30,30);
        waterContacts.push({x:center,now,duration:(lifting?540:610)/Math.min(speed,2.4),force,direction,lifting});
        releaseDrops(lifting?'lift':'entry',center,surfaceAt(center,now)-2,now,speed,force,direction);
        floatWet=entering;
        lastFloatImpact=now;
        if (entering && key!=='idle') {
          lastFloatEntry=now;
          onFloatSplash?.(force);
        }
      }
    } else {
      floatWet=depth>0;
    }
    lastFloat={x,depth,now};
  }

  let lastFloatImpact=-Infinity, lastFloatEntry=-Infinity, lastTailImpact=-Infinity, lastReturnSound=-Infinity;
  const drops=[], returnRipples=[];
  const sprayProfiles={
    entry:{count:3,life:350,gravity:112,lift:22,spread:7},
    lift:{count:4,life:435,gravity:114,lift:36,spread:8},
    tail:{count:12,life:465,gravity:165,lift:84,spread:7},
    slap:{count:9,life:420,gravity:148,lift:57,spread:8},
  };

  function releaseDrops(kind,x,y,now,speed,force,direction) {
    const {count:limit,life,gravity,lift,spread}=sprayProfiles[kind];
    const tail=kind==='tail' || kind==='slap';
    const count=tail?Math.round(limit*(.60+.40*force)):limit;
    const sign=direction<0?-1:1;
    const duration=life/Math.min(speed,2.35);
    for (let i=0; i<count; i++) {
      const push=tail?direction*1.42+sign*10+(i%2?-1:1)*(spread+i*2.7):direction+(i-(count-1)/2)*spread;
      const vx=clamp(push,(1419-x)/1.2,(W-4-x)/1.2);
      const vy=(lift+(i%4)*(tail?15:8))*(.40+.60*force);
      // Find the return on the moving waterline and keep the ring alive after the parent spray fades.
      let airborne=0, submerged=1.5;
      for (let step=0; step<9; step++) {
        const t=(airborne+submerged)/2;
        if (y-vy*t+gravity*t*t>=surfaceAt(x+vx*t,now+t*duration)) submerged=t;
        else airborne=t;
      }
      const land=(airborne+submerged)/2;
      const weight=clamp((.23+(2*gravity*land-vy)*.0034)*(tail?1:.70),.19,.74);
      const accent=(kind==='lift' && i===2) || (tail && i===3);
      drops.push({x,y,now,vx,vy,gravity,duration,land,weight,tail,accent,i,
        ripple:(tail?655:425)/Math.min(speed,1.72)});
    }
  }

  function drawDropletReturns(now) {
    let lightReturn=0, tailReturn=0;
    ctx.save();
    for (let i=drops.length-1; i>=0; i--) {
      const drop=drops[i];
      const t=(now-drop.now)/drop.duration;
      if (t<drop.land) {
        const {x,y,vx,vy,gravity,weight,tail}=drop;
        ctx.globalAlpha=(tail?.82:.67)*(1-.42*t/drop.land);
        ellipse(x+vx*t,y-vy*t+gravity*t*t,1+weight*1.8,2+weight*3.4,
          tail?'#e7faf8':'#c9edf4',null,0,Math.atan2(-vx,2*gravity*t-vy));
        continue;
      }
      drops.splice(i,1);
      if (t-drop.land>.40) continue;
      const x=drop.x+drop.vx*drop.land;
      returnRipples.push({x,now,drift:surfaceDrift(x,now)+drop.vx*.18,force:drop.weight,
        duration:drop.ripple,tail:drop.tail,foam:drop.i%2,accent:drop.accent,prominent:drop.accent || drop.i%3===0});
      if (drop.accent && drop.tail) tailReturn=Math.max(tailReturn,drop.weight);
      else if (drop.accent) lightReturn=Math.max(lightReturn,drop.weight);
    }
    const afterMain=now-Math.max(lastFloatEntry,lastTailImpact);
    const afterReturn=now-lastReturnSound;
    const tailSoon=lightReturn && drops.some(drop=>drop.accent && drop.tail && drop.now+drop.land*drop.duration-now<76);
    const heavyBeat=tailReturn && afterMain>42 && afterReturn>45;
    const lightBeat=lightReturn && !tailSoon && afterMain>62 && afterReturn>65;
    if (heavyBeat || lightBeat) {
      lastReturnSound=now;
      onMotionSound?.(heavyBeat?'tail-drop':'droplet',heavyBeat?tailReturn:lightReturn);
    }

    ctx.beginPath(); ctx.rect(1415,614,W-1415,deckEdge-614); ctx.clip();
    for (let i=returnRipples.length-1; i>=0; i--) {
      const impact=returnRipples[i];
      const t=(now-impact.now)/impact.duration;
      if (t>=1) { returnRipples.splice(i,1); continue; }
      const {force,tail,drift,prominent}=impact;
      const x=impact.x+drift*t;
      const travel=1-(1-t)**1.58;
      const strength=((tail?.45:.19)+force*(tail?.65:.52))*(prominent?1:.56);
      ctx.globalAlpha=(tail?.75:.59)*(1-t)**1.42*(prominent?1:.56);
      const radius=drawSurfaceRing(x,now,travel,strength,tail?'#e3fbf7':'#c2ecee',t*.64);
      if (prominent) {
        const echo=tail && force>.52?ramp(t,.15,1):0;
        let echoRadius=0;
        if (echo>0) {
          const echoTravel=1-(1-echo)**1.72;
          ctx.globalAlpha*=.57*ease(ramp(echo,0,.22));
          echoRadius=drawSurfaceRing(x,now,echoTravel,strength*.84,'#b8e6ed',echo*.64);
        }
        drawReturnFoam(impact,x,now,t,travel,radius,echoRadius);
      }
    }
    ctx.restore();
  }

  function drawReturnFoam(impact,x,now,t,travel,radius,echoRadius) {
    const {tail,force,drift}=impact;
    const direction=drift<0?-1:1;
    const peel=ease(ramp(t,0,.78));
    const leading=tail?radius*.71*peel:(5+force*9)*travel;
    const trailing=echoRadius*.56*peel;
    const spread=t*surfaceDrift(x,now)*.42;
    const fade=(tail?.66:.49)*(1-t)**1.64;
    const echoFade=ease(ramp(t,.15,.42));
    if (impact.accent && echoRadius>0 && crestWater.complete && crestWater.naturalWidth) {
      const center=x+direction*trailing+spread*.48;
      const width=12+echoRadius*.84;
      const height=width*(.35-.14*travel);
      ctx.save();
      ctx.globalAlpha=fade*echoFade*.90;
      ctx.translate(center,surfaceAt(center,now));
      ctx.scale(direction,1);
      ctx.drawImage(crestWater,-width*.40,-height*.61,width,height);
      ctx.restore();
    }
    for (let i=0; i<(echoRadius>0?2:1); i++) {
      const texture=foam[(impact.foam+i)%foam.length];
      if (!texture?.complete || !texture.naturalWidth) continue;
      // Carry the two pieces on their own crests, then let the local current pull them apart.
      const center=x+direction*(i===0?leading:trailing)+spread*(i===0?1:.48);
      const width=((tail?8:5)+force*10)*(1+travel*.42)*(i===0?1:.67);
      const height=width*(.40-.18*travel);
      ctx.globalAlpha=fade*(i===0?1-.25*echoFade:echoFade*.83);
      ctx.drawImage(texture,center-width/2,surfaceAt(center,now)-height*.69,width,height);
    }
  }

  function drawLinePayout([x,y],amount) {
    ctx.save();
    ctx.globalAlpha=amount*.65;
    ctx.strokeStyle='#efd69c';
    ctx.lineWidth=1.9;
    for (let i=0;i<2;i++) {
      ctx.beginPath();
      ctx.ellipse(x-18,y-5,19+i*6,12+i*5,-.58,-1.7,.11);
      ctx.stroke();
    }
    ctx.restore();
  }
  const catches = {
    skim: [[465, 905, 1185, 'char']],
    quiet: [[635, 1640, 1920, 'mitten']],
    collect: [[690, 1970, 2230, 'char']],
    fight: [[721, 1510, 1780, 'pike']],
    big: [[530, 1540, 1800, 'char'], [2140, 2910, 3240, 'char']]
  };

  const pikeTwist=[
    [0,0,0],[1012,0,0],[1092,1,-.24],[1142,.91,-.88],[1176,.55,-.92],
    [FIGHT_SLAP_LOAD,-.34,.94],[1248,-.44,.76],[1310,.13,-.30],[1365,0,.15],[1430,0,0],
  ];

  function catchPose(t,start,kind,tension,fall,bigFish) {
    const snap=rebound(t,start,900,1.8)+.5*rebound(t,start+420,780,1.4);
    const pike=kind==='pike';
    const [twist,kick]=pike && fall===0?poseAt(pikeTwist,t):[0,0];
    const tilt=snap*.7+.13*tension+.52*twist-.24*kick;
    return {
      size:(kind==='mitten'?.91:bigFish?1.33:pike?1.02:.95)*(.9+.1*ramp(t,start,start+160)),
      width:1-.20*Math.abs(twist),
      tilt:mix(tilt,-.30+fall*2.3,ease(ramp(fall,0,.24))),
      sweep:snap*7+Math.sin((t-start)*.021)*(pike?5:3)-13*twist+18*kick,
      tailTurn:snap*.45+.18*Math.sin((t-start)*.019)+.86*kick,
    };
  }

  function tailTip(x,y,{size,width,tilt,sweep,tailTurn}) {
    const tailX=(sweep-21*Math.sin(tailTurn))*.77*size*width;
    const tailY=(62+21*Math.cos(tailTurn))*1.12*size;
    return [x+tailX*Math.cos(tilt)-tailY*Math.sin(tilt),y+43+tailX*Math.sin(tilt)+tailY*Math.cos(tilt)];
  }

  function drawCatch(key,t,x,y,tension,now) {
    const caught = catches[key]?.find(([start, , land]) => t >= start && t < land);
    if (!caught) return;
    const [start, release, land, kind] = caught;
    const falling = t > release;
    const fall = ramp(t, release, land);
    const pose=catchPose(t,start,kind,tension,fall,key==='big' && start>2000);
    if (falling) {
      const [lean, bend] = poseAt(clips[key].pose, release);
      const [load, reach] = poseAt(loads[key], release);
      const [firstX, firstY] = bobberPosition(key, release, makeRod(lean, bend, load, reach).at(-1), 0);
      x = mix(firstX, water[0], fall);
      y = mix(firstY, water[1] - 27, fall ** 1.8) - 27 * Math.sin(Math.PI * fall);
    }
    ctx.save();
    ctx.beginPath(); ctx.rect(1420,0,W-1420,surfaceAt(x,now)); ctx.clip();
    ctx.translate(x, y + 43);
    ctx.rotate(pose.tilt);
    ctx.scale(pose.size*pose.width,pose.size);
    if (!falling) stroke([[0,-9],[0,5]], '#fff1cb', 2);
    if (kind === 'mitten') drawMitten();
    if (kind!=='mitten') drawFish(pose.sweep,pose.tailTurn,kind==='pike');
    ctx.restore();
    if (!falling && y < water[1]-139) {
      const drip = ramp(t, start+215, start+800);
      if (drip > 0 && drip < 1) {
        ctx.save(); ctx.globalAlpha = Math.sin(Math.PI*drip)*.85;
        ellipse(x-18,y+90+drip*56,2,4.5,'#c4eff5',null,0,-.15);
        ellipse(x+10,y+105+drip*75,2.8,5,'#dcf6fb',null,0,.13);
        ctx.restore();
      }
    }
    if (key==='fight' && !falling) return tailTip(x,y,pose);
  }

  function drawGrip(grip,amount,gripY,tension) {
    const [handleX,handleY]=offset(grip,13);
    const close=ease(ramp(amount,.10,.72));
    const reach=clamp(.96+gripY*.006,.76,1.23);
    const x=handleX+16*(1-close), y=handleY+43*(1-close);
    const elbow=1547+19*tension+8*(1-close);
    ctx.save();
    ctx.globalAlpha=ease(ramp(amount,.02,.34));
    const sleeve=ctx.createLinearGradient(x,y+18,x,780);
    sleeve.addColorStop(0,'#367071');
    sleeve.addColorStop(.58,'#224d57');
    sleeve.addColorStop(.82,'#173441ad');
    sleeve.addColorStop(1,'#17344100');
    const seam=ctx.createLinearGradient(x,y+25,x,780);
    seam.addColorStop(0,'#122e39');
    seam.addColorStop(.76,'#122e39d0');
    seam.addColorStop(1,'#122e3900');
    ctx.beginPath();
    ctx.moveTo(x+12,y+22);
    ctx.bezierCurveTo(x+39+11*tension,y+28,elbow,754+8*tension,1595,790);
    ctx.lineTo(1516,797);
    ctx.quadraticCurveTo(x+18,y+66,x-4,y+39);
    ctx.closePath();
    ctx.fillStyle=sleeve; ctx.fill(); ctx.strokeStyle=seam; ctx.lineWidth=4; ctx.stroke();
    stroke([[x+22,y+42],[x+47,Math.min(y+58,750)]],'#8caeaa70',2.1);
    ctx.translate(x,y);
    ctx.rotate(grip.a-.16+.19*(1-close)-.12*tension);
    ctx.scale(reach*(1+.06*close),reach*(1-.05*close));
    panel(-3,17,33,24,'#1b3946','#172d35',7,2.8);
    stroke([[2,31],[27,31]],'#669090',2.1);
    const glove=ctx.createLinearGradient(-20,-18,19,25);
    glove.addColorStop(0,'#dcb180');
    glove.addColorStop(.52,'#a97852');
    glove.addColorStop(1,'#704b37');
    ctx.beginPath();
    ctx.moveTo(21,27);
    ctx.bezierCurveTo(29,19,25,8,15,5);
    ctx.quadraticCurveTo(14,-8,5-3*(1-close),-15-3*(1-close));
    ctx.quadraticCurveTo(-1,-21,-7-7*(1-close),-15);
    ctx.quadraticCurveTo(-10-8*(1-close),-11,-5-6*(1-close),-5);
    ctx.bezierCurveTo(-25-5*(1-close),-9,-31-3*(1-close),1,-22,11);
    ctx.quadraticCurveTo(-14,20,-1,17);
    ctx.quadraticCurveTo(3,27,21,27);
    ctx.closePath();
    ctx.fillStyle=glove; ctx.fill(); ctx.strokeStyle='#4d3226'; ctx.lineWidth=2.7; ctx.stroke();
    stroke([[-19,2],[-14,7],[-6,9]],'#ead0a0',1.5);
    stroke([[4,-9],[7,-4],[10,1]],'#efd1a6',1.65);
    stroke([[3,17],[12,21],[19,20]],'#6b4534',1.6);
    ctx.restore();
  }

  function drawCrankGrip([knobX,knobY],amount,orbit,tension) {
    // The fingers converge on the actual rotated crank knob.
    const close=ease(ramp(amount,.12,.73));
    const open=1-close;
    const x=knobX+31*open, y=knobY+54*open;
    const elbow=1596+7*Math.sin(orbit-.78)*close+12*tension;
    ctx.save();
    ctx.globalAlpha=ease(ramp(amount,.02,.41));
    const sleeve=ctx.createLinearGradient(x,y+19,x,780);
    sleeve.addColorStop(0,'#2b555d');
    sleeve.addColorStop(.70,'#1e3c4a');
    sleeve.addColorStop(1,'#172f4100');
    ctx.beginPath();
    ctx.moveTo(x+9,y+11);
    ctx.bezierCurveTo(x+31+12*open,y+32,elbow,722+11*tension,1643,786);
    ctx.lineTo(1598,791);
    ctx.bezierCurveTo(1574,730,x+3,y+55,x-6,y+30);
    ctx.closePath();
    ctx.fillStyle=sleeve; ctx.fill();
    ctx.translate(x,y);
    ctx.rotate(-.61+.19*close+.19*Math.sin(orbit-.78)*close-.09*tension);
    ctx.scale(1+.09*close,1-.07*close);
    panel(-10,12,27,21,'#234551','#172e3a',6,2.1);
    stroke([[-7,24],[11,24]],'#718f91',1.4);
    const glove=ctx.createLinearGradient(-15,-9,18,13);
    glove.addColorStop(0,'#d8aa77');
    glove.addColorStop(.62,'#ad7950');
    glove.addColorStop(1,'#755342');
    ctx.beginPath();
    ctx.moveTo(-10,17);
    ctx.bezierCurveTo(-18-6*open,9,-20-5*open,0,-13-6*open,-5);
    ctx.quadraticCurveTo(-10-7*open,-9,-4-5*open,-4);
    ctx.quadraticCurveTo(-6-3*open,-13,2,-14-4*open);
    ctx.quadraticCurveTo(11,-15,15+4*open,-5);
    ctx.quadraticCurveTo(19,5,11,14);
    ctx.lineTo(9,20);
    ctx.closePath();
    ctx.fillStyle=glove; ctx.fill(); ctx.strokeStyle='#614235'; ctx.lineWidth=2.1; ctx.stroke();
    stroke([[-1,-8],[3,-5],[5,-1]],'#e7c491',1.5);
    stroke([[-11,4],[-7,7],[-3,8]],'#e7c491',1.25);
    if (close>.84) ellipse(-2,1,4.7,3.6,'#bf783d','#633f29',1.2,-.15);
    ctx.restore();
  }

  function drawMitten() {
    const wool = ctx.createLinearGradient(-22, 8, 19, 60);
    wool.addColorStop(0, '#79afb9'); wool.addColorStop(.56, '#3b758a'); wool.addColorStop(1, '#254558');
    ctx.beginPath(); ctx.moveTo(-13, 16); ctx.bezierCurveTo(-21, 27, -28, 33, -24, 40);
    ctx.quadraticCurveTo(-20, 48, -11, 36); ctx.bezierCurveTo(-8, 54, -3, 67, 12, 62);
    ctx.quadraticCurveTo(27, 58, 20, 28); ctx.lineTo(13, 15); ctx.closePath();
    ctx.fillStyle = wool; ctx.fill(); ctx.strokeStyle = '#294853'; ctx.lineWidth = 2; ctx.stroke();
    panel(-14, 4, 29, 15, '#c58951', '#64462d', 4, 2);
    for (let x = -10; x <= 10; x += 5) stroke([[x,7],[x + 1,15]], '#f0c082', 1.7);
    stroke([[-10,21],[-8,31],[-4,42]], '#b4cfcb', 1.5);
    stroke([[5,38],[13,43],[14,50]], '#f2c68a', 1.25);
  }

  function drawFish(sweep, tailTurn, pike) {
    const edge = pike ? '#243d3a' : '#713933';
    const fin = pike ? '#758a40' : '#ca592f';
    ctx.save(); ctx.scale(pike ? .77 : 1, pike ? 1.12 : 1);
    ctx.save(); ctx.translate(sweep, 62); ctx.rotate(tailTurn);
    ctx.beginPath(); ctx.moveTo(0,-11); ctx.quadraticCurveTo(-12,4,-18,25); ctx.lineTo(0,17);
    ctx.lineTo(17,25); ctx.quadraticCurveTo(13,5,0,-11); ctx.closePath();
    ctx.fillStyle = fin; ctx.fill(); ctx.strokeStyle = edge; ctx.lineWidth = 2; ctx.stroke();
    stroke([[-2,2],[-12,18]],pike?'#cfca79':'#f4995b',1);
    stroke([[1,3],[12,18]],pike?'#cfca79':'#f4995b',1);
    ctx.restore();
    const fish = ctx.createLinearGradient(-18, 19, 19, 42);
    fish.addColorStop(0,pike?'#284941':'#98412f'); fish.addColorStop(.40,pike?'#68934c':'#e87543');
    fish.addColorStop(.75,pike?'#bec877':'#fcb56d'); fish.addColorStop(1,'#ffe8aa');
    ctx.beginPath(); ctx.moveTo(4,pike?0:5); ctx.bezierCurveTo(-15,11,-23,35,sweep-7,59);
    ctx.quadraticCurveTo(sweep-2,67,sweep+4,64); ctx.bezierCurveTo(13,53,23,23,12,pike?7:10); ctx.closePath();
    ctx.fillStyle = fish; ctx.fill(); ctx.strokeStyle = edge; ctx.lineWidth = 2; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(7,26); ctx.quadraticCurveTo(24,32,14,42); ctx.lineTo(4,38);
    ctx.fillStyle = fin; ctx.fill();
    stroke([[8,26],[4,28],[1,33]], edge, 1.4);
    ellipse(5,16,pike?3.8:5,4.7,'#ffcf8a',edge,1); ellipse(6,16,2.7,2.7,'#1c2631');
    ellipse(5,14.4,1,1.2,'#ffedc8');
    for (const [x,y] of [[-10,27],[-4,31],[-8,38],[1,42],[-6,46],[-3,54]]) ellipse(x+sweep*(y/72)**2,y,pike?2.4:1.8,1.55,pike?'#d2d38a':'#ffd197');
    ctx.restore();
  }

  let tailLifted=false, tailSlapped=false;
  let tailSprays=[];
  function trackFightTail(tail,t,now,speed,tip) {
    if (!tail || tailSlapped) return;
    const [fishStart]=catches.fight[0];
    const ambient=time=>now+(time-t)/speed;
    // A quick-play frame can pass an entire water contact between two paints.
    const sample=time=>{
      if (time===t) return tail;
      const [x,y,tension]=bobberPosition('fight',time,tip,ambient(time));
      const [load]=poseAt(loads.fight,time);
      return tailTip(x,y,catchPose(time,fishStart,'pike',clamp(tension+load*.19),0,false));
    };
    const wet=time=>{
      const [x,y]=sample(time);
      return y>=surfaceAt(x,ambient(time));
    };
    const liftEnd=Math.min(t,FIGHT_LIFT_CHECK);
    if (!tailLifted && !wet(liftEnd)) {
      tailLifted=true;
      splash(fishStart,liftEnd,false);
    }
    const slapEnd=Math.min(t,FIGHT_SLAP_FRAME);
    if (tailLifted && t>FIGHT_LIFT_CHECK && wet(slapEnd)) {
      tailSlapped=true;
      splash(FIGHT_LIFT_CHECK,slapEnd,true);
    }

    function splash(from,to,slap) {
      for (let i=0;i<8;i++) {
        const mid=(from+to)/2;
        if (wet(mid)===slap) to=mid;
        else from=mid;
      }
      const contact=(from+to)/2;
      const [x]=sample(contact);
      const y=surfaceAt(x,now);
      const [beforeX,beforeY]=sample(contact-6);
      const [afterX,afterY]=sample(contact+6);
      const vx=(afterX-beforeX)/12, vy=(afterY-beforeY)/12;
      const force=clamp(Math.hypot(vx,vy)*.72,.38,1);
      const direction=clamp(vx*78,-46,46);
      releaseDrops(slap?'slap':'tail',x,y-2,now,speed,force,direction);
      tailSprays.push({x,y,now,duration:(slap?465:420)/Math.min(speed,2.35),direction,force,slap});
      lastTailImpact=now;
      onTailSplash?.(force,slap);
    }
  }

  function drawTailSprays(now) {
    tailSprays=tailSprays.filter(spray=>now-spray.now<spray.duration);
    for (const spray of tailSprays) {
      const {x,y,direction,force,slap}=spray;
      const u=(now-spray.now)/spray.duration;
      const sign=direction<0?-1:1;
      ctx.save();
      ctx.globalAlpha=(1-u)**1.4;
      drawSurfaceRing(x+direction*u*.20,now,u,force,'#d5f8ff');
      if (slap && u<.62) {
        for (const [reach,height,opacity] of [[31,15,.90],[46,8,.71],[17,6,.63]]) {
          const stride=reach*force*(.62+u)+Math.abs(direction)*u*.3;
          const rise=height*force*(1-u);
          const foot=x+sign*u*11;
          ctx.globalAlpha=opacity*(1-u/.62)**1.55;
          ctx.beginPath();
          ctx.moveTo(foot,y);
          ctx.quadraticCurveTo(foot+sign*stride*.39,y-rise,foot+sign*stride,y-rise*.48);
          ctx.strokeStyle='#e1f5ef';
          ctx.lineWidth=1.6+force*.55;
          ctx.lineCap='round';
          ctx.stroke();
        }
      }
      if (tailWater.complete && tailWater.naturalWidth && u<.64) {
        const grow=clamp(.55+u*2.7,.55,1.36);
        const width=(slap?43+53*force:34+46*force)*grow;
        const height=(slap?16+26*force:23+38*force)*grow;
        ctx.save();
        ctx.globalAlpha=(1-u/.64)**1.15*.92;
        ctx.translate(x+direction*u*.75,y+3);
        ctx.rotate(sign*(.12+Math.abs(direction)*.003));
        ctx.scale(sign,1);
        ctx.drawImage(tailWater,-width*.38,-height,width,height);
        ctx.restore();
      }
      ctx.restore();
    }
  }

  const catchLandings = {
    skim:[1185],quiet:[1920],collect:[2230],fight:[1780],big:[1800,3240],
  };

  const swells=[
    [1536,637,75],[1628,642,70],[1503,657,60],
    [1593,660,127],[1642,672,74],[1546,681,113],[1613,692,88],
  ];

  function drawWater(drift) {
    const wash=ctx.createRadialGradient(1566,660,8,1566,660,106);
    wash.addColorStop(0,'#5a8e9c3d');
    wash.addColorStop(.72,'#2b657c26');
    wash.addColorStop(1,'#163b4b00');
    ellipse(1566,661,103,35,wash,null);
    ctx.save();
    ctx.beginPath(); ctx.rect(1447,627,220,deckEdge-627); ctx.clip();
    for (const [i,[x,y,width]] of swells.entries()) {
      const phase=drift*(.00062+i*.00007)+i*1.84;
      const travel=Math.sin(phase)*10;
      const float=Math.cos(phase)*1.25+surfaceAt(x+travel,drift)-water[1];
      const left=x-width/2+travel, right=x+width/2+travel;
      ctx.globalAlpha=.20+.20*(1+Math.sin(phase-.9))*.5;
      ctx.beginPath(); ctx.moveTo(left,y+float);
      ctx.bezierCurveTo(left+width*.30,y+float-5,right-width*.26,y+float+4,right,y+float);
      ctx.lineWidth=2.1; ctx.strokeStyle='#86b8c8'; ctx.stroke();
      ctx.globalAlpha*=.53;
      ctx.beginPath(); ctx.moveTo(left+width*.20,y+float+5);
      ctx.quadraticCurveTo(x+travel,y+float+1,right-width*.22,y+float+5);
      ctx.lineWidth=1.4; ctx.strokeStyle='#295267'; ctx.stroke();
    }
    ctx.restore();
  }

  function drawSurfaceRing(x,now,progress,force,color='#bce6ef',breakup=0) {
    const y=surfaceAt(x,now);
    const rx=(6+48*progress)*force, ry=(1.2+10*progress)*force;
    ctx.lineWidth=1.1+1.4*force;
    ctx.beginPath();
    ctx.ellipse(x,y,rx,ry,0,Math.PI+breakup*.68,tau-breakup);
    ctx.strokeStyle='#5c9aaf';
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(x,y,rx,ry,0,breakup,Math.PI-breakup*.42);
    ctx.strokeStyle=color;
    ctx.stroke();
    return rx;
  }

  function drawWaterContacts(key,t,now) {
    waterContacts=waterContacts.filter(contact=>now-contact.now<contact.duration);
    floatWake=floatWake.filter(sample=>now-sample.now<380);
    ctx.save();
    ctx.beginPath(); ctx.rect(1447,565,220,deckEdge-565); ctx.clip();
    for (const wake of floatWake) {
      const u=(now-wake.now)/380;
      const x=wake.x-wake.direction*u*12;
      const y=surfaceAt(x,now);
      const length=(6+17*u)*wake.force;
      ctx.globalAlpha=(1-u)**1.8*.71*wake.force;
      ctx.beginPath();
      ctx.moveTo(x-wake.direction*length,y-2-u*3);
      ctx.quadraticCurveTo(x,y-2,x+wake.direction*2,y);
      ctx.quadraticCurveTo(x,y+2,x-wake.direction*length,y+2+u*4);
      ctx.lineWidth=2.2;
      ctx.strokeStyle='#b1e3e9';
      ctx.stroke();
    }
    for (const contact of waterContacts) {
      const u=(now-contact.now)/contact.duration;
      const x=contact.x+contact.direction*u*.45;
      ctx.globalAlpha=(1-u)**1.25*(contact.lifting?.68:.82);
      drawSurfaceRing(x,now,u,Math.max(.28,contact.force*(contact.lifting?.65:.82)),'#c9edf4');
      if (!contact.lifting && u>.16) {
        ctx.globalAlpha*=.67;
        drawSurfaceRing(x,now,(u-.16)/.84,contact.force*.76);
      }
    }
    for (const at of catchLandings[key] || []) {
      const u=ramp(t,at,at+490);
      if (u<=0 || u>=1) continue;
      ctx.globalAlpha=.62*(1-u);
      drawSurfaceRing(water[0],now,u,.71);
    }
    ctx.restore();
  }

  const reactions = {
    cast:[318,CAST_CONTACT],
    nibble:[255,530], skim:[520,945],
    line:[320], loot:[640,825,1010], collect:[900,1630], fight:FIGHT_REBOUND,
    ice:[980], iceDouble:[980,1530], escape:[865], big:[745,2440],
    free:[720], extra:[590], exit:[830], quiet:[1650],
  };
  let lastToken, lastFrame, from, start=0, winding=0;
  return (gesture, elapsed, now, token, speed=1) => {
    const clip = clips[gesture];
    const time = clip ? Math.min(elapsed,clip.duration) : 0;
    const handling=handPoses[gesture] ? poseAt(handPoses[gesture],time) : [0,0,0,0];
    const crank=crankPoses[gesture] ? poseAt(crankPoses[gesture],time)[0] : 0;
    const target=clip ? [...poseAt(clip.pose,time,2),...poseAt(loads[gesture],time),...handling,crank]
      : [0,0,0,0,0,...handling,crank];
    if (token!==lastToken) {
      tailLifted=tailSlapped=false;
      castSent=false;
      from=lastFrame;
      start=elapsed;
      winding=(from?.pose[2] ?? 0)-target[2];
      lastToken=token;
    }
    const progress=ease(ramp(elapsed,start,start+(gesture==='fight'?105:160)));
    target[2]+=winding;
    const kick=(reactions[gesture] || []).reduce((sum,hit)=>sum+rebound(time,hit,420,2),0);
    target[1]+=.145*kick;
    target[0]+=.024*kick;
    const pose=from?.pose.map((value,index)=>mix(value,target[index],progress)) ?? target;
    const sway=[...pose];
    sway[0] += .010*Math.sin(now*.0014);
    sway[1] += .024*Math.sin(now*.0021);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    if (gesture==='cast' && !castSent && time>=CAST_RELEASE) {
      castSent=true;
      onMotionSound?.('cast',.53);
    }
    ctx.save(); ctx.translate(-1415,-119);
    drawWater(now);
    ellipse(1467,761,50,9,'#36251666',null);
    panel(1420,751,82,12,'#765038','#392e24',4,3);
    panel(1435,713,49,43,'#9a5a31','#422c20',6,4);
    panel(1431,704,57,13,'#dba665','#68402a',4,3);
    stroke([[1439,709],[1478,709]],'#f6d197',2.6);
    ellipse(1429,755,3.2,2.4,'#dfad65','#5c3b23',1.3);
    ellipse(1492,755,3.2,2.4,'#dfad65','#5c3b23',1.3);
    const settle=clip?ease(ramp(elapsed,clip.duration,clip.duration+520)):0;
    const bobber=drawRod(sway,gesture,time,now,{from,progress},speed,settle);
    drawWaterContacts(gesture,time,now);
    drawTailSprays(now);
    drawDropletReturns(now);
    lastFrame={pose,bobber};
    ctx.restore();
  };
}
