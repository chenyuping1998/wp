// Adapted from Ink Studio's ripple and beacon-halation recipes.
// Copyright (c) 2026 siliconjungle, MIT.
// See design/CREDITS_EFFECT_LIBRARIES.md for the source and license.

function displacement(rank, progress) {
  const wave = rank - progress;
  return Math.sin(wave * 32) * Math.exp(-Math.abs(wave) * 16) * Math.sin(progress * Math.PI);
}

export function drawEmitterHalation(context, point, radius, color, strength, angle = 0) {
  if (strength <= 0 || radius <= 0) return;
  context.save();
  context.translate(point.x, point.y);
  context.rotate(angle);
  context.scale(1, .76);
  context.globalCompositeOperation = 'screen';
  context.globalAlpha *= strength;
  const bloom = context.createRadialGradient(0, 0, 0, 0, 0, radius);
  bloom.addColorStop(0, '#fff7d3dc');
  bloom.addColorStop(.14, color + 'af');
  bloom.addColorStop(.43, color + '42');
  bloom.addColorStop(.67, color + '14');
  bloom.addColorStop(1, color + '00');
  context.fillStyle = bloom;
  context.fillRect(-radius, -radius, radius * 2, radius * 2);
  context.restore();
}

export function drawGateRipple(context, bounds, progress) {
  if (progress <= 0 || progress >= 1) return;
  const { x, y, width, height } = bounds;
  const spread = Math.min(1, progress * 1.23);
  context.save();
  context.beginPath();
  context.rect(x, y, width, height);
  context.clip();
  context.translate(x + width / 2, y + height / 2);
  context.globalCompositeOperation = 'screen';

  for (const [rankOffset, color, opacity] of [
    [.07, '#66d9d2', .51], [0, '#b9f6f7', .75], [-.064, '#86a7ff', .46],
  ]) {
    const rank = spread + rankOffset;
    if (rank <= 0 || rank > 1.18) continue;
    context.globalAlpha = opacity * Math.sin(Math.PI * progress);
    context.beginPath();
    for (let i = 0; i <= 64; i++) {
      const angle = Math.PI * 2 * i / 64;
      const q = rank + Math.sin(angle * 4 + progress * 8) * .025;
      const drift = displacement(q, progress) * .075;
      const ripple = q + drift;
      const px = Math.cos(angle) * width * .62 * ripple;
      const py = Math.sin(angle) * height * .62 * ripple;
      if (i) context.lineTo(px, py);
      else context.moveTo(px, py);
    }
    context.closePath();
    context.strokeStyle = color;
    context.lineWidth = 1.25 + (1 - progress) * 1.7;
    context.stroke();
  }
  context.restore();
}
