export type BetAnchor = { left: number; top: number; width: number; height: number };

export function inlineBetLayout(
 a: BetAnchor,
 view: { width: number; height: number },
 panelHeight = 460,
) {
 const margin = 12, gap = 8;
 const width = Math.min(408, Math.max(0, view.width - margin * 2));
 const left = Math.max(margin, Math.min(view.width - width - margin, a.left + a.width - width));
 const above = Math.max(0, a.top - gap - margin);
 const below = Math.max(0, view.height - margin - a.top - a.height - gap);
 const opensAbove = above >= 260 || above >= below;
 const height = Math.min(460, Math.max(0, view.height - margin * 2), opensAbove ? above : below);
 // Position using the rendered height, not just max-height: short menus must
 // still end immediately above the BET plate.
 const renderedHeight = Math.min(panelHeight, height);
 const top = opensAbove ? a.top - gap - renderedHeight : a.top + a.height + gap;
 return { left, top: Math.max(margin, Math.min(top, view.height - renderedHeight - margin)), width, height };
}
