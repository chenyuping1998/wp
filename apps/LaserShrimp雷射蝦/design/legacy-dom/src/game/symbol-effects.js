const materials = {
  crystal: { form: 'shard', color: '#90fff1', count: 7, spread: .83, rise: .10, size: .078 },
  coil: { form: 'arc', color: '#52d8ff', count: 3, spread: .52, rise: .035, size: .19 },
  shell: { form: 'bubble', color: '#ffe9a5', count: 5, spread: .62, rise: .25, size: .058 },
  capsule: { form: 'bubble', color: '#a8ff87', count: 8, spread: .40, rise: .54, size: .036 },
  coral: { form: 'frond', color: '#ff97c5', count: 6, spread: .64, rise: .29, size: .13 },
  energy: { form: 'arc', color: '#dcb5ff', count: 4, spread: .66, rise: .04, size: .12 },
  beacon: { form: 'bubble', color: '#ffce84', count: 4, spread: .50, rise: .34, size: .054 },
  wild: { form: 'shard', color: '#ffce79', count: 8, spread: .73, rise: .18, size: .061 },
};

export function drawSymbolWake(context, art, point, footprint, progress, bearing, signal = false) {
  if (progress <= 0 || progress >= 1) return;
  const { form, color, count, spread, rise, size } = materials[art];
  const glide = 1 - (1 - progress) ** 2;
  const opacity = Math.sin(Math.PI * progress) ** .7;
  const particles = signal ? Math.ceil(count * .65) : count;
  context.save();
  context.translate(point.x, point.y);
  context.scale(footprint, footprint);
  context.globalAlpha = opacity * (signal ? .68 : .84);
  context.strokeStyle = color;
  context.fillStyle = color;
  context.lineCap = 'round';
  context.lineWidth = Math.max(.012, 1.15 / footprint);

  for (let index = 0; index < particles; index++) {
    const angle = (index / particles) * Math.PI * 2 + bearing + (form === 'arc' ? progress * 2.8 : .24);
    const radius = .29 + glide * spread * (.56 + (index % 3) * .18) * (signal ? .62 : 1);
    const x = Math.cos(angle) * radius;
    const y = Math.sin(angle) * radius * .81 - progress * rise;
    const mark = size * (.78 + (index % 3) * .18) * (1 - progress * .52);
    context.beginPath();
    if (form === 'shard') {
      const dx = Math.cos(angle) * mark;
      const dy = Math.sin(angle) * mark;
      context.moveTo(x + dx, y + dy);
      context.lineTo(x - dx - dy * .55, y - dy + dx * .55);
      context.lineTo(x - dx * .6 + dy * .46, y - dy * .6 - dx * .46);
      context.closePath();
      context.fill();
      context.moveTo(x + dx, y + dy);
      context.lineTo(x - dx * .46, y - dy * .46);
      context.stroke();
    } else if (form === 'arc') {
      context.ellipse(0, -progress * rise, radius, radius * .68, -.27, angle, angle + mark * 3.5);
      context.stroke();
      context.beginPath();
      context.ellipse(x * .89, y * .84, .028, .019, angle, 0, Math.PI * 2);
      context.fill();
    } else if (form === 'frond') {
      const curl = mark * (index % 2 ? -1 : 1);
      context.moveTo(x - curl * .85, y + mark);
      context.quadraticCurveTo(x + curl, y + mark * .40, x, y - mark * .24);
      context.stroke();
    } else {
      context.ellipse(x, y, mark, mark * (art === 'capsule' ? 1.4 : .89), -.22, 0, Math.PI * 2);
      context.stroke();
      context.beginPath();
      context.ellipse(x - mark * .32, y - mark * .34, mark * .30, mark * .21, 0, 0, Math.PI * 2);
      context.fill();
    }
  }
  context.restore();
}
