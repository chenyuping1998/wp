import type { Graphics } from 'pixi.js';
import { ease } from './puttWinPresentation';
import { cellKey, winViewAt, type CellAct, type WinGroup, type WinPlan } from './winChoreography';

export function drawWinScorePlate(g: Graphics, size: number) {
	g.clear();
	const w = size * 4.2, h = size * 0.38;
	g.roundRect(-w/2, -h/2, w, h, 7).fill(0xfff4dc).stroke({ color: 0x173c30, width: 2.5 });
	g.moveTo(-w/2+12, h/2-6).lineTo(w/2-12, h/2-6).stroke({ color: 0xd49c38, width: 2 });
}

export const wayConnections = (group: WinGroup) => group.acts.flatMap(from =>
	group.acts.filter(to => to.cell.reel === from.cell.reel + 1).map(to => ({ from, to })));

const at = (from: { x: number; y: number }, to: { x: number; y: number }, u: number) => {
	const k = 1 - u, bend = (to.x - from.x) * 0.44;
	return { x: k**3*from.x + 3*k*k*u*(from.x+bend) + 3*k*u*u*(to.x-bend) + u**3*to.x,
		y: (k**3+3*k*k*u)*from.y + (3*k*u*u+u**3)*to.y };
};

/** A branching route through the REAL paying cells, rather than one arbitrary
 * payline. Its arrival times are the paintings' primary action times. */
export function drawWayPerformance(g: Graphics, plan: WinPlan, time: number, size: number, reelOffset = 0.03) {
	g.clear();
	const view = winViewAt(plan, time), group = view.group;
	if (!group) return;
	const point = (act: CellAct) => ({ x: (act.cell.reel + 0.5 + reelOffset) * size, y: (act.cell.row - 0.5 + 0.29) * size });
	const afterScore = ease((time - group.score) / (250 / group.rate));
	const alpha = view.alpha * (1 - 0.7 * afterScore);
	const edges = wayConnections(group);
	const firstReel = Math.min(...group.acts.map(a => a.cell.reel));
	const leaders = new Map<string, CellAct>();
	for (const { from, to } of edges) {
		const previous = leaders.get(cellKey(to.cell));
		if (!previous || Math.abs(from.cell.row - to.cell.row) < Math.abs(previous.cell.row - to.cell.row)) leaders.set(cellKey(to.cell), from);
	}
	const ball = (p: { x: number; y: number }, u: number) => {
		const lift = Math.sin(Math.PI * u) * size * 0.065;
		g.ellipse(p.x, p.y + 5, 6, 1.8).fill({ color: 0x173b2c, alpha: 0.3 * alpha });
		g.circle(p.x, p.y - lift, 5.5).fill({ color: 0xfffae7, alpha }).stroke({ color: 0x203c30, width: 1.3, alpha });
		g.circle(p.x + 1.5, p.y + 1 - lift, 0.8).fill({ color: 0xb3bda1, alpha });
	};
	for (const { from, to } of edges) {
		const progress = ease((time - from.hit) / Math.max(1, to.hit - from.hit));
		const a = point(from), b = point(to);
		const density = Math.sqrt(group.acts.filter(act => act.cell.reel === to.cell.reel).length);
		const draw = (head: number, color: number, width: number, opacity: number) => {
			if (head <= 0) return;
			g.moveTo(a.x, a.y);
			for (let i = 1; i <= 20; i++) { const p = at(a, b, head * i / 20); g.lineTo(p.x, p.y); }
			g.stroke({ color, width, alpha: opacity * alpha / density, cap: 'round', join: 'round' });
		};
		draw(progress, 0x183b2e, 4, 0.65);
		draw(progress, 0xf4d573, 1.8, 0.8);
		if (progress > 0 && progress < 1 && leaders.get(cellKey(to.cell)) === from) ball(at(a, b, progress), progress);
	}
	for (const act of group.acts) {
		const p = point(act);
		if (act.cell.reel === firstReel && time >= group.trace && time < act.hit) {
			const u = ease((time - group.trace) / Math.max(1, act.hit - group.trace));
			ball({ x: p.x - size * 0.58 * (1 - u), y: p.y }, u);
		}
		const age = (time - act.hit) * group.rate;
		if (age >= 0 && age < 380) {
			const u = age / 380, radius = size * (0.17 + 0.22 * ease(u));
			g.ellipse(p.x, p.y + 1, radius, radius * 0.2).stroke({ color: 0xffe7a0, width: 2.3 * (1-u), alpha: alpha * (1-u) });
		}
	}
}
