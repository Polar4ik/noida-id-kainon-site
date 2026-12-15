export type RGB = [number, number, number];

export function clamp(value: number, min: number, max: number): number {
	return Math.min(max, Math.max(min, value));
}

export function rgbToHex(rgb: RGB | number[]): string {
	const [r, g, b] = rgb;
	return '#' + [r, g, b].map((c) => clamp(Math.round(c), 0, 255).toString(16).padStart(2, '0')).join('');
}

export function hexToRgb(hex: string): RGB {
	const clean = hex.replace('#', '');
	const n = parseInt(clean.length === 3 ? clean.replace(/(.)/g, '$1$1') : clean, 16);
	return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** Hue/saturation/lightness in 0..1 (same as Python's colorsys). */
export function rgbToHsl(rgb: RGB | number[]): { h: number; s: number; l: number } {
	const r = rgb[0] / 255;
	const g = rgb[1] / 255;
	const b = rgb[2] / 255;
	const max = Math.max(r, g, b);
	const min = Math.min(r, g, b);
	const l = (max + min) / 2;
	let h = 0;
	let s = 0;
	if (max !== min) {
		const d = max - min;
		s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
		switch (max) {
			case r:
				h = (g - b) / d + (g < b ? 6 : 0);
				break;
			case g:
				h = (b - r) / d + 2;
				break;
			default:
				h = (r - g) / d + 4;
				break;
		}
		h /= 6;
	}
	return { h, s, l };
}

export function hslToRgb(h: number, s: number, l: number): RGB {
	if (s === 0) {
		const v = Math.round(l * 255);
		return [v, v, v];
	}
	const hue2rgb = (p: number, q: number, t: number) => {
		if (t < 0) t += 1;
		if (t > 1) t -= 1;
		if (t < 1 / 6) return p + (q - p) * 6 * t;
		if (t < 1 / 2) return q;
		if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
		return p;
	};
	const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
	const p = 2 * l - q;
	return [
		Math.round(hue2rgb(p, q, h + 1 / 3) * 255),
		Math.round(hue2rgb(p, q, h) * 255),
		Math.round(hue2rgb(p, q, h - 1 / 3) * 255)
	];
}

/** sRGB → CIE Lab (D65), mirrors the artist's Python helper. */
export function rgbToLab(rgb: RGB | number[]): [number, number, number] {
	const lin = (c: number) => {
		const v = c / 255;
		return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92;
	};
	const r = lin(rgb[0]);
	const g = lin(rgb[1]);
	const b = lin(rgb[2]);

	let x = (r * 0.4124564 + g * 0.3575761 + b * 0.1804375) / 0.95047;
	let y = r * 0.2126729 + g * 0.7151522 + b * 0.072175;
	let z = (r * 0.0193339 + g * 0.119192 + b * 0.9503041) / 1.08883;

	const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : t / (3 * 0.1284185) + 4 / 29);
	x = f(x);
	y = f(y);
	z = f(z);

	return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}

export function textColorFor(rgb: RGB | number[]): string {
	const { l } = rgbToHsl(rgb);
	return l > 0.62 ? '#0a0b0f' : '#f5f7fb';
}

export function relativeLuminance(rgb: RGB | number[]): number {
	const lin = (c: number) => {
		const v = c / 255;
		return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
	};
	return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
}
