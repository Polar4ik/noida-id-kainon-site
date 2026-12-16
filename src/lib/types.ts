export interface Artwork {
	id: string;
	title: string;
	slug: string;
	raw: string;
	words: string[];
	date: string | null;
	year: number | null;
	month: number | null;
	day: number | null;
	weekday: number | null;
	variant: string | null;
	inStats: boolean;
	thumb: string;
	full: string;
	w: number;
	h: number;
	/** Original canvas size from the source .aseprite / .kra file. */
	origW: number;
	origH: number;
	dw: number;
	dh: number;
	x: number;
	y: number;
	avg: [number, number, number];
	avgHex: string;
	palette: [number, number, number][];
}

/** [r, g, b, count] — count = in how many paintings the colour appears. */
export type ColorEntry = [number, number, number, number];

export type LayoutMode = 'size' | 'date' | 'name';

export interface Layout {
	height: number;
	positions: Record<string, [number, number]>;
}

export interface Dataset {
	generatedAt: string;
	source: string;
	count: number;
	statsCount: number;
	skipped: string[];
	canvas: { w: number; h: number };
	layouts: Record<LayoutMode, Layout>;
	images: Artwork[];
	colors: ColorEntry[];
	totalColors: number;
	totalRawColors: number;
}
