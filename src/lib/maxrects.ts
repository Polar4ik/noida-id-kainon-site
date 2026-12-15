import type { Artwork, Layout } from './types';

export interface Rect {
	x: number;
	y: number;
	w: number;
	h: number;
}

export class MaxRects {
	readonly W: number;
	readonly H: number;
	readonly allowRotate: boolean;
	free: Rect[];

	constructor(w: number, h: number, allowRotate = false) {
		this.W = w;
		this.H = h;
		this.allowRotate = allowRotate;
		this.free = [{ x: 0, y: 0, w, h }];
	}

	insert(w: number, h: number): Rect | null {
		let best: Rect | null = null;
		let bestShort = Infinity;
		let bestLong = Infinity;

		for (const f of this.free) {
			for (const [rw, rh] of this.orientations(w, h)) {
				if (rw <= f.w && rh <= f.h) {
					const dw = f.w - rw;
					const dh = f.h - rh;
					const short = Math.min(dw, dh);
					const long = Math.max(dw, dh);

					if (short < bestShort || (short === bestShort && long < bestLong)) {
						best = { x: f.x, y: f.y, w: rw, h: rh };
						bestShort = short;
						bestLong = long;
					}
				}
			}
		}

		if (best === null) return null;

		this.place(best);
		return best;
	}

	private orientations(w: number, h: number): [number, number][] {
		const result: [number, number][] = [[w, h]];
		if (this.allowRotate && w !== h) result.push([h, w]);
		return result;
	}

	private place(best: Rect): void {
		const newFree: Rect[] = [];
		for (const f of this.free) newFree.push(...MaxRects.split(f, best));
		this.free = this.clear(newFree);
	}

	private static split(free: Rect, best: Rect): Rect[] {
		if (
			best.x >= free.x + free.w ||
			best.x + best.w <= free.x ||
			best.y >= free.y + free.h ||
			best.y + best.h <= free.y
		) {
			return [free];
		}

		const res: Rect[] = [];
		if (best.x > free.x) {
			res.push({ x: free.x, y: free.y, w: best.x - free.x, h: free.h });
		}
		if (best.x + best.w < free.x + free.w) {
			res.push({
				x: best.x + best.w,
				y: free.y,
				w: free.x + free.w - (best.x + best.w),
				h: free.h
			});
		}
		if (best.y > free.y) {
			res.push({ x: free.x, y: free.y, w: free.w, h: best.y - free.y });
		}
		if (best.y + best.h < free.y + free.h) {
			res.push({
				x: free.x,
				y: best.y + best.h,
				w: free.w,
				h: free.y + free.h - (best.y + best.h)
			});
		}
		return res;
	}

	private clear(rects: Rect[]): Rect[] {
		const out: Rect[] = [];
		for (let i = 0; i < rects.length; i++) {
			const a = rects[i];
			let contained = false;
			for (let j = 0; j < rects.length; j++) {
				if (i === j) continue;
				const b = rects[j];
				if (MaxRects.contains(b, a) && (!MaxRects.equals(a, b) || j < i)) {
					contained = true;
					break;
				}
			}
			if (!contained) out.push(a);
		}
		return out;
	}

	private static contains(a: Rect, b: Rect): boolean {
		return b.x >= a.x && b.y >= a.y && b.x + b.w <= a.x + a.w && b.y + b.h <= a.y + a.h;
	}

	private static equals(a: Rect, b: Rect): boolean {
		return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
	}
}

export interface MaxRectsOptions {
	gap?: number;
	labelH?: number;
	allowRotate?: boolean;
}

export function computeMaxRectsLayout(
	items: Artwork[],
	width: number,
	options: MaxRectsOptions = {}
): Layout {
	const gap = options.gap ?? 0;
	const labelH = options.labelH ?? 0;
	const pack = new MaxRects(width, Number.MAX_SAFE_INTEGER, options.allowRotate ?? false);

	const positions: Record<string, [number, number]> = {};
	let height = 0;

	for (const item of items) {
		const rect = pack.insert(item.dw + gap, item.dh + labelH + gap);
		if (rect) {
			positions[item.id] = [rect.x, rect.y];
			height = Math.max(height, rect.y + rect.h);
		} else {
			positions[item.id] = [0, 0];
		}
	}

	return { height: Math.max(height, 1), positions };
}
