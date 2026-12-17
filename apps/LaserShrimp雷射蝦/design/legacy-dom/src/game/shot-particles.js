const styles = {
  muzzle: {
    count: 9, life: 318, speed: 1.38, drag: 2.8, gravity: .17, spread: 1.2,
    forms: ['spark', 'bubble', 'spark', 'bubble'], width: .025,
  },
  impact: {
    count: 10, life: 425, speed: 2.18, drag: 2.45, gravity: .43, spread: 2.56,
    forms: ['spark', 'spark', 'bubble'], width: .020,
  },
  wild: {
    count: 13, life: 555, speed: 3.0, drag: 2.4, gravity: .58, spread: Math.PI * 2,
    forms: ['chip', 'spark', 'chip', 'bubble'], width: .028,
  },
  seat: {
    count: 8, life: 285, speed: 1.03, drag: 2.9, gravity: .17, spread: Math.PI,
    forms: ['bubble', 'spark', 'bubble'], width: .019,
  },
};

// Attribute each particle to a short, fixed trajectory. A late video frame
// changes the sample time, without picking a new set of shapes or velocities.
export function drawShotParticles(context, kind, elapsed, anchor, size, bearing, color) {
  const { count, life, speed, drag, gravity, spread, forms, width } = styles[kind];
  if (elapsed < 0 || elapsed >= life || size <= 0) return;
  const limitedCount = size < 57 ? Math.ceil(count * .8) : count;

  context.save();
  context.translate(anchor.x, anchor.y);
  context.scale(size, size);
  context.lineCap = 'round';
  context.lineJoin = 'round';
  for (let index = 0; index < limitedCount; index++) {
    const scatter = (index + .5 + ((index * 13 % 5) - 2) * .075) / limitedCount;
    const fraction = (elapsed - (index % 4) * (kind === 'muzzle' ? 8 : 12)) /
      (life * (.64 + .36 * scatter));
    if (fraction < 0 || fraction >= 1) continue;
    const form = forms[index % forms.length];
    const angle = kind === 'seat'
      ? -.16 - scatter * spread * .90
      : bearing + (scatter - .5) * spread;
    const dx = Math.cos(angle);
    const dy = Math.sin(angle);
    const velocity = speed * (.66 + (index % 5) * .145);
    const distance = .10 + velocity * (1 - Math.exp(-drag * fraction)) / drag;
    const bubble = form === 'bubble';
    const drift = bubble ? Math.sin(fraction * 3.6 + index) * fraction * .15 : 0;
    const x = dx * distance + drift;
    const rise = kind === 'muzzle' ? .5 : .32;
    const y = dy * distance + (bubble ? -rise * fraction ** 1.2 : gravity * fraction ** 2);
    const alpha = Math.min(1, .45 + fraction * 7) * (1 - fraction) ** 1.53;
    const thickness = Math.max(.65 / size, width * (1 - .55 * fraction));

    context.globalAlpha = alpha;
    context.lineWidth = thickness;
    context.strokeStyle = color;
    if (bubble) {
      const radius = .019 + (index % 3) * .008 + fraction * .017;
      context.globalAlpha *= .68;
      context.beginPath();
      context.ellipse(x, y, radius, radius * .83, -.28, 0, 2 * Math.PI);
      context.stroke();
      context.fillStyle = '#edfff4';
      context.beginPath();
      context.ellipse(x - radius * .35, y - radius * .26, radius * .27, radius * .18, 0, 0, 2 * Math.PI);
      context.fill();
    } else if (form === 'chip') {
      const rotation = angle + (index % 2 ? 1 : -1) * (1.2 + 5.2 * fraction);
      const tipX = Math.cos(rotation) * (.047 + scatter * .038);
      const tipY = Math.sin(rotation) * (.047 + scatter * .038);
      context.fillStyle = index % 3 ? '#ffbc66' : '#fff1a7';
      context.beginPath();
      context.moveTo(x + tipX, y + tipY);
      context.lineTo(x - tipX * .68 - tipY * .49, y - tipY * .68 + tipX * .49);
      context.lineTo(x - tipX * .83 + tipY * .41, y - tipY * .83 - tipX * .41);
      context.closePath();
      context.fill();
      context.strokeStyle = '#fff5cb';
      context.beginPath();
      context.moveTo(x + tipX, y + tipY);
      context.lineTo(x - tipX * .48, y - tipY * .48);
      context.stroke();
    } else {
      const tail = (.062 + scatter * .15) * (1 - fraction) ** 2;
      context.beginPath();
      context.moveTo(x - dx * tail, y - dy * tail - fraction * gravity * .08);
      context.lineTo(x, y);
      context.stroke();
      context.globalAlpha *= .83;
      context.strokeStyle = '#fffbe8';
      context.lineWidth = thickness * .62;
      context.beginPath();
      context.moveTo(x - dx * tail * .35, y - dy * tail * .35);
      context.lineTo(x, y);
      context.stroke();
    }
  }
  context.restore();
}
