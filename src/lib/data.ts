import raw from './data/artworks.json';
import type { Artwork, Dataset } from './types';

export const dataset = raw as unknown as Dataset;
export const artworks = dataset.images;
export const statsArtworks = artworks.filter((a) => a.inStats);

export const MONTHS = [
	'Январь',
	'Февраль',
	'Март',
	'Апрель',
	'Май',
	'Июнь',
	'Июль',
	'Август',
	'Сентябрь',
	'Октябрь',
	'Ноябрь',
	'Декабрь'
];

export const MONTHS_SHORT = [
	'янв',
	'фев',
	'мар',
	'апр',
	'май',
	'июн',
	'июл',
	'авг',
	'сен',
	'окт',
	'ноя',
	'дек'
];

export const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
export const WEEKDAYS_FULL = [
	'Понедельник',
	'Вторник',
	'Среда',
	'Четверг',
	'Пятница',
	'Суббота',
	'Воскресенье'
];

export function displayTitle(art: Artwork): string {
	return art.title || 'Без названия';
}

export function formatDate(iso: string | null, style: 'long' | 'short' = 'short'): string {
	if (!iso) return 'дата неизвестна';
	const [y, m, d] = iso.split('-').map(Number);
	if (style === 'short') return `${String(d).padStart(2, '0')}.${String(m).padStart(2, '0')}.${y}`;
	return `${d} ${MONTHS[m - 1].toLowerCase()} ${y}`;
}

export function formatDateFromArt(art: Artwork, style: 'long' | 'short' = 'short'): string {
	return formatDate(art.date, style);
}

export function uniqueDates(images: Artwork[]): number {
	const set = new Set<string>();
	for (const a of images) if (a.date) set.add(a.date);
	return set.size;
}
