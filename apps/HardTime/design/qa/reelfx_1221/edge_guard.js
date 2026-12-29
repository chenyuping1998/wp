// Injected by fg_turbo.mjs / spin_capture.mjs with GUARD=1 (2026-12-21, Reel FX v1 landing): every frame, find the
// symbol sprites drawn with no mask above them (the unmasked "animate" board layer) and record any that reach more
// than 6 px past the top or bottom of the board (by its cell, not its art) while its reel is bouncing (the landing
// overshoot).
(() => {
	const app = window.__PIXI_APP__;
	window.__EDGE__ = { frames: 0, bouncingFrames: 0, hits: [], layerSprites: 0, maskedSkipped: 0, onBouncing: 0, maxOver: -1e9, srcs: {}, rowsSeen: {}, lastCells: new Map(), switches: 0, switchPairs: {}, restarts: [], edgeMoments: [] };
	const masked = (o) => { for (let p = o; p; p = p.parent) if (p.mask) return true; return false; };
	const walk = (o, out, a = 1) => {
		a *= o.alpha ?? 1;
		if (!o.visible || a < 0.05) return;
		const src = o.texture?.source?.resource?.src || o.texture?.source?.label || '';
		if (/hardTimeSymbols\//.test(src)) out.push({ o, src });
		for (const c of o.children || []) walk(c, out, a);
	};
	const tick = () => {
		const E = window.__EDGE__;
		E.frames++;
		const reels = window.__HM_REELS__ ? window.__HM_REELS__() : [];
		const bouncing = reels.some((r) => r.motion === 'bouncing');
		// Land act continuity (2026-12-21): the act runs rest -> f2 ... f7 -> rest over 620 ms (symbolFrameAct.ts STOPS),
		// so if a Wild / Scatter / Searchlight restarts its act when it moves from the masked to the unmasked layer, its
		// frame number jumps backwards at that moment. Track every special's (reel, row) -> layer and frame each frame.
		{
			const hh = ((o) => { const f = (x) => { if (x.mask) return x; for (const c of x.children || []) { const r = f(c); if (r) return r; } return null; }; return f(o); })(app.stage);
			if (hh && hh.parent) {
				const top = hh.parent.children[hh.parent.children.indexOf(hh) + 1];
				const now = new Map();
				for (const [layer, root] of [['m', hh], ['u', top]]) {
					if (!root) continue;
					const list = []; walk(root, list);
					for (const { o, src } of list) {
						const file = src.split('/').pop();
						const m = /^(w|fs|sw)(?:_f(\d))?\./.exec(file);
						if (!m) continue;
						const b = o.getBounds();
						const c = hh.toLocal({ x: b.x + b.width / 2, y: b.y + b.height / 2 });
						const reel = Math.floor(c.x / 118);
						const cells = (reels[reel] && reels[reel].cells) || [];
						let row = null, best = 1e9;
						for (const [i, y] of cells) if (Math.abs(y - c.y) < best) { best = Math.abs(y - c.y); row = i; }
						now.set(`${reel}:${row}`, { layer, n: m[2] ? Number(m[2]) : 0, name: m[1] });
						// wall-clock moments a special sits in an edge row of a bouncing reel, for pulling screencast frames
						if (reels[reel] && reels[reel].motion === 'bouncing' && (row === 0 || row === 1 || row === 4) && E.edgeMoments.length < 400)
							E.edgeMoments.push({ at: Date.now(), reel, row, layer, name: m[1] });
					}
				}
				for (const [k, v] of now) {
					const p = E.lastCells.get(k);
					if (p && p.layer === 'm' && v.layer === 'u') {
						E.switches++;
						E.switchPairs[`${p.n}>${v.n}`] = (E.switchPairs[`${p.n}>${v.n}`] || 0) + 1;
						const back = (p.n >= 3 && v.n === 2) || (p.n >= 2 && p.n < 7 && v.n === 0) || (p.n > v.n && v.n > 0);
						if (back) E.restarts.push({ cell: k, name: v.name, before: p.n, after: v.n });
					}
				}
				E.lastCells = now;
			}
		}
		if (bouncing) {
			E.bouncingFrames++;
			// The board rectangle from the masked layer's own transform: BoardContainer's local space is board space
			// (5 x 118 by 4 x 118). The mask object's getBounds is not usable (it is not rendered).
			const holder = (o) => { if (o.mask) return o; for (const c of o.children || []) { const r = holder(c); if (r) return r; } return null; };
			const h = holder(app.stage);
			if (h) {
				const tl = h.toGlobal({ x: 0, y: 0 }), br = h.toGlobal({ x: 590, y: 472 });
				const mb = { x: tl.x, y: tl.y, width: br.x - tl.x, height: br.y - tl.y };
				const cellW = mb.width / 5;
				const list = [];
				// Board.svelte draws the reels twice: the masked BoardContainer and, right after it, the unmasked one
				// for animating symbols. Only that second layer is checked.
				const sib = h.parent ? h.parent.children[h.parent.children.indexOf(h) + 1] : null;
				if (sib) walk(sib, list);
				E.layerSprites += list.length;
				for (const { o, src } of list) {
					E.srcs[src.split('/').pop()] = (E.srcs[src.split('/').pop()] || 0) + 1;
					if (masked(o)) { E.maskedSkipped++; continue; }
					const b = o.getBounds();
					const reel = Math.floor((b.x + b.width / 2 - mb.x) / cellW);
					// only symbols on a reel that is in its landing bounce (a stopped reel's scatter burst may overflow)
					if (!reels[reel] || reels[reel].motion !== 'bouncing') continue;
					E.onBouncing++;
					// The act art is bigger than its cell on purpose (that is what the unmasked layer is for), so measure
					// the CELL: the art is centred on it, so its centre in board space +- half a cell (118 px).
					const c = h.toLocal({ x: b.x + b.width / 2, y: b.y + b.height / 2 });
					const over = Math.max(0 - (c.y - 59), c.y + 59 - 472);
					E.maxOver = Math.max(E.maxOver, over);
					// which row this sprite is: the reel's cell whose centre is nearest (reels expose [index, y]);
					// only the visible rows 1-4 may be on the unmasked layer
					const cells = reels[reel].cells || [];
					let row = null, best = 1e9;
					for (const [i, y] of cells) if (Math.abs(y - c.y) < best) { best = Math.abs(y - c.y); row = i; }
					E.rowsSeen[row] = (E.rowsSeen[row] || 0) + 1;
					if (row !== null && (row < 1 || row > 4) && E.hits.length < 200) E.hits.push({ t: Math.round(performance.now()), over: Math.round(over), src: src.split('/').pop(), reel, row, why: 'padding row on top', motions: reels.map((r) => r.motion[0]).join('') });
					if (over > 20 && E.hits.length < 200) E.hits.push({ t: Math.round(performance.now()), over: Math.round(over), src: src.split('/').pop(), reel, why: 'cell past the edge', motions: reels.map((r) => r.motion[0]).join('') });
				}
			}
		}
		requestAnimationFrame(tick);
	};
	requestAnimationFrame(tick);
	return true;
})();
