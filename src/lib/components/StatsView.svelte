<script lang="ts">
	import { goto } from '$app/navigation';
	import {
		dataset,
		statsArtworks,
		MONTHS,
		MONTHS_SHORT,
		WEEKDAYS,
		WEEKDAYS_FULL,
		formatDate
	} from '#lib/data';
	import { rgbToHsl, rgbToLab, rgbToHex } from '#lib/color';
	import type { ColorEntry } from '#lib/types';
	import BarChart from '#lib/components/charts/BarChart.svelte';
	import ScatterChart from '#lib/components/charts/ScatterChart.svelte';
	import PaletteGrid from '#lib/components/charts/PaletteGrid.svelte';
	import StatCard from '#lib/components/StatCard.svelte';
	import Nav from '#lib/components/Nav.svelte';

	interface Props {
		root?: string;
	}

	let { root = '' }: Props = $props();

	interface ScatterPt {
		x: number;
		y: number;
		r: number;
		color: string;
		label: string;
		sub: string;
	}

	const dated = statsArtworks.filter((a) => a.date && a.month !== null);
	const colors = dataset.colors;
	const polarDomain: [number, number] = [-1.18, 1.18];

	// --- rhythm -------------------------------------------------------------
	let monthCounts = $derived.by(() =>
		Array.from({ length: 12 }, (_, i) => dated.filter((a) => a.month === i + 1).length)
	);

	let monthData = $derived(
		MONTHS_SHORT.map((label, i) => ({
			label,
			value: monthCounts[i],
			hint: MONTHS[i]
		}))
	);

	let weekdayCounts = $derived.by(() =>
		Array.from({ length: 7 }, (_, i) => dated.filter((a) => a.weekday === i).length)
	);

	let weekdayData = $derived(
		WEEKDAYS.map((label, i) => ({
			label,
			value: weekdayCounts[i],
			hint: WEEKDAYS_FULL[i]
		}))
	);

	// --- canvas sizes -------------------------------------------------------
	let sizeGroups = $derived.by(() => {
		const map = new Map<string, { w: number; h: number; count: number }>();
		for (const art of statsArtworks) {
			const w = art.origW || art.w;
			const h = art.origH || art.h;
			const key = `${w}x${h}`;
			const entry = map.get(key);
			if (entry) entry.count += 1;
			else map.set(key, { w, h, count: 1 });
		}
		return [...map.values()].sort((a, b) => b.count - a.count || b.w * b.h - a.w * a.h);
	});

	let sizeData = $derived(
		sizeGroups.map((group) => ({
			label: `${group.w}×${group.h}`,
			value: group.count,
			hint: `${group.w} × ${group.h} px · ${((group.count / Math.max(1, statsArtworks.length)) * 100).toFixed(1)}%`
		}))
	);

	let topSize = $derived(sizeGroups[0] ?? { w: 0, h: 0, count: 0 });

	let orientationCounts = $derived.by(() => {
		let horizontal = 0;
		let vertical = 0;
		let square = 0;
		for (const art of statsArtworks) {
			const w = art.origW || art.w;
			const h = art.origH || art.h;
			if (w > h) horizontal += 1;
			else if (h > w) vertical += 1;
			else square += 1;
		}
		return { horizontal, vertical, square };
	});

	let orientationData = $derived([
		{
			label: 'гор.',
			value: orientationCounts.horizontal,
			hint: 'ширина больше высоты'
		},
		{
			label: 'верт.',
			value: orientationCounts.vertical,
			hint: 'высота больше ширины'
		},
		{
			label: 'квадр.',
			value: orientationCounts.square,
			hint: 'квадратный холст'
		}
	]);

	// --- words --------------------------------------------------------------
	let wordFreq = $derived.by(() => {
		const freq = new Map<string, number>();
		for (const a of statsArtworks) {
			for (const w of a.words) {
				if (w.length < 2 || /^\d+$/.test(w)) continue;
				freq.set(w, (freq.get(w) ?? 0) + 1);
			}
		}
		return [...freq.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30);
	});
	let wordMax = $derived(Math.max(1, wordFreq[0]?.[1] ?? 1));

	// --- colours ------------------------------------------------------------
	let hueBins = $state(48);
	let paletteLimit = $state(120);

	let maxColorCount = $derived(Math.max(1, ...colors.map((c) => c[3])));

	let hue = $derived.by(() => {
		const n = hueBins;
		const weights = new Array(n).fill(0);
		const rgbSums = Array.from({ length: n }, () => [0, 0, 0]);
		let achromatic = 0;

		for (const [r, g, b, count] of colors) {
			const { h, s } = rgbToHsl([r, g, b]);
			if (s < 0.1) {
				achromatic += count;
				continue;
			}
			const idx = Math.min(n - 1, Math.floor(h * n));
			weights[idx] += count;
			rgbSums[idx][0] += r * count;
			rgbSums[idx][1] += g * count;
			rgbSums[idx][2] += b * count;
		}

		const data = Array.from({ length: n }, (_, i) => {
			const a0 = Math.round((i * 360) / n);
			const a1 = Math.round(((i + 1) * 360) / n);
			return {
				label: `${a0}°`,
				value: weights[i],
				hint: `${a0}–${a1}°`,
				color:
					weights[i] > 0 ? rgbToHex(rgbSums[i].map((channel) => channel / weights[i])) : '#ededed'
			};
		});

		return { data, achromatic };
	});

	let hueTickEvery = $derived(Math.max(1, Math.round(hueBins / 12)));

	function buildLab(): ScatterPt[] {
		return colors.map(([r, g, b, count]) => {
			const [, a, bb] = rgbToLab([r, g, b]);
			const hex = rgbToHex([r, g, b]);
			return {
				x: a,
				y: bb,
				r: 1.6 + 8 * Math.sqrt(count / maxColorCount),
				color: hex,
				label: hex,
				sub: `a* ${a.toFixed(0)} · b* ${bb.toFixed(0)} · ${count} работ`
			};
		});
	}
	let labPoints = $derived(buildLab());

	let labDomain = $derived.by(() => {
		let m = 20;
		for (const p of labPoints) m = Math.max(m, Math.abs(p.x), Math.abs(p.y));
		const edge = Math.ceil((m * 1.08) / 10) * 10;
		return [-edge, edge] as [number, number];
	});

	function buildPolar(): ScatterPt[] {
		const out: ScatterPt[] = [];
		for (const [r, g, b, count] of colors) {
			const { h, s } = rgbToHsl([r, g, b]);
			if (s < 0.08) continue;
			const angle = h * 2 * Math.PI;
			const hex = rgbToHex([r, g, b]);
			out.push({
				x: s * Math.cos(angle),
				y: s * Math.sin(angle),
				r: 1.6 + 8 * Math.sqrt(count / maxColorCount),
				color: hex,
				label: hex,
				sub: `оттенок ${Math.round(h * 360)}° · насыщ. ${Math.round(s * 100)}%`
			});
		}
		return out;
	}
	let polarPoints = $derived(buildPolar());

	let topColors = $derived(colors.slice(0, 10));

	// --- summary ------------------------------------------------------------
	let topMonthIndex = $derived(
		monthCounts.reduce((best, v, i) => (v > monthCounts[best] ? i : best), 0)
	);
	let topWeekdayIndex = $derived(
		weekdayCounts.reduce((best, v, i) => (v > weekdayCounts[best] ? i : best), 0)
	);
	let firstDate = $derived(
		[...dated].sort((a, b) => (a.date! < b.date! ? -1 : 1))[0]?.date ?? null
	);
	let lastDate = $derived(
		[...dated].sort((a, b) => (a.date! < b.date! ? -1 : 1)).at(-1)?.date ?? null
	);
	let topWord = $derived(wordFreq[0]?.[0] ?? '—');
	let topWordCount = $derived(wordFreq[0]?.[1] ?? 0);

	function colorHex(c: ColorEntry): string {
		return rgbToHex([c[0], c[1], c[2]]);
	}

	function canvasHref(query: string): string {
		return `${root || '/'}?q=${encodeURIComponent(query)}`;
	}

	function openMonth(index: number) {
		const q = `2026-${String(index + 1).padStart(2, '0')}`;
		goto(canvasHref(q));
	}

	const hueBinOptions = [24, 36, 48, 72, 96];
	const paletteOptions = [60, 120, 240, 480];
</script>

<div class="mx-auto max-w-[1320px] px-4 pt-6 pb-24 font-sans text-accent sm:px-6">
	<section class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
		<StatCard label="работ" value={dataset.statsCount} hint="за год" />
		<StatCard
			label="пик месяца"
			value={MONTHS[topMonthIndex]}
			hint="{monthCounts[topMonthIndex]} работ"
		/>
		<StatCard label="частое слово" value={topWord} hint="{topWordCount} раз" />
		<StatCard label="цветов" value={dataset.totalColors} hint="в ≥ 2 работах" />
		<StatCard label="частый размер" value="{topSize.w}×{topSize.h}" hint="{topSize.count} работ" />
		<!-- <StatCard
			label="период"
			value="2026"
			hint="{formatDate(firstDate, 'short')} — {formatDate(lastDate, 'short')}"
		/> -->
	</section>

	<section class="mt-10">
		<div class="mb-3 flex items-end justify-between gap-3">
			<h2 class="text-lg font-semibold tracking-tight text-accent">Месяца</h2>
			<p class="font-mono text-[11px] text-faint">клик по месяцу — открыть его работы в канве</p>
		</div>

		<div class="grid gap-4 lg:grid-cols-2">
			<div class="panel p-4">
				<div class="mb-2 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Работы по месяцам</p>
				</div>
				<BarChart data={monthData} height={360} onSelect={openMonth} />
			</div>

			<div class="panel p-4">
				<div class="mb-2 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Дни недели</p>
					<span class="font-mono text-[11px] text-faint">
						пик — {WEEKDAYS_FULL[topWeekdayIndex]}
					</span>
				</div>
				<BarChart data={weekdayData} height={360} />
			</div>
		</div>
	</section>

	<section class="mt-10">
		<div class="mb-3 flex items-end justify-between gap-3">
			<h2 class="text-lg font-semibold tracking-tight text-accent">Размеры</h2>
			<p class="font-mono text-[11px] text-faint">оригинальные холсты до экспорта в PNG</p>
		</div>

		<div class="grid gap-4 lg:grid-cols-2">
			<div class="panel p-4">
				<div class="mb-2 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Размеры холстов</p>
					<span class="font-mono text-[11px] text-faint">{sizeGroups.length} вариантов</span>
				</div>
				<BarChart data={sizeData} height={360} labelAngle={-60} labelFontSize={15} />
			</div>

			<div class="panel p-4">
				<div class="mb-2 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Ориентация</p>
					<span class="font-mono text-[11px] text-faint">
						{orientationCounts.horizontal} гор. / {orientationCounts.vertical} верт.
					</span>
				</div>
				<BarChart data={orientationData} height={360} />
			</div>
		</div>
	</section>

	<section class="mt-10">
		<div class="mb-3 flex items-end justify-between gap-3">
			<h2 class="text-lg font-semibold tracking-tight text-accent">Слова в названиях</h2>
			<p class="font-mono text-[11px] text-faint">клик — показать работы с этим словом</p>
		</div>

		<div class="panel p-4">
			<div class="grid gap-x-8 gap-y-1.5 md:grid-cols-2">
				{#each wordFreq as [word, count], i (word)}
					<a href={canvasHref(word)} class="flex items-center gap-3 px-1 py-0.5">
						<span class="w-6 shrink-0 text-right font-mono text-[10px] text-faint">{i + 1}</span>
						<span class="w-28 shrink-0 truncate text-sm text-accent">{word}</span>
						<span class="relative h-1.5 flex-1 overflow-hidden">
							<span
								class="absolute inset-y-0 left-0 bg-accent"
								style="width:{(count / wordMax) * 100}%"
							></span>
						</span>
						<span class="w-8 shrink-0 text-right font-mono text-[11px] text-muted">{count}</span>
					</a>
				{/each}
			</div>
		</div>
	</section>

	<section class="mt-10">
		<div class="mb-3 flex items-end justify-between gap-3">
			<h2 class="text-lg font-semibold tracking-tight text-accent">Цвет</h2>
			<p class="font-mono text-[11px] text-faint">
				{dataset.totalRawColors} цветов найдено · {dataset.totalColors} повторяются
			</p>
		</div>

		<div class="grid gap-4 lg:grid-cols-2">
			<div class="panel p-4">
				<div class="mb-3 flex flex-wrap items-center justify-between gap-2">
					<p class="text-sm font-medium text-accent">Распределение по оттенкам</p>
					<div class="flex items-center gap-1">
						{#each hueBinOptions as option (option)}
							<button
								type="button"
								class="ui-btn px-2 py-1 font-mono text-[10px]"
								aria-pressed={hueBins === option}
								onclick={() => (hueBins = option)}
							>
								{option}
							</button>
						{/each}
					</div>
				</div>
				<BarChart data={hue.data} height={250} tickEvery={hueTickEvery} />
				<p class="mt-1 text-[11px] text-faint">Ахроматика: {hue.achromatic} (не показана).</p>
			</div>

			<div class="panel p-4">
				<div class="mb-3 flex flex-wrap items-center justify-between gap-2">
					<p class="text-sm font-medium text-accent">Палитра</p>
					<div class="flex items-center gap-1">
						{#each paletteOptions as option (option)}
							<button
								type="button"
								class="ui-btn px-2 py-1 font-mono text-[10px]"
								aria-pressed={paletteLimit === option}
								onclick={() => (paletteLimit = option)}
							>
								{option}
							</button>
						{/each}
					</div>
				</div>
				<PaletteGrid {colors} limit={paletteLimit} />
				<p class="mt-3 text-[11px] text-faint">
					Показано {Math.min(paletteLimit, colors.length)} из {dataset.totalColors} цветов. Клик по квадрату
					копирует HEX.
				</p>
			</div>
		</div>

		<div class="panel mt-4 p-4">
			<div class="mb-3 flex items-center justify-between">
				<p class="text-sm font-medium text-accent">Самые частые цвета</p>
				<span class="font-mono text-[11px] text-faint">по числу картин</span>
			</div>
			<div class="grid gap-x-8 gap-y-1.5 md:grid-cols-2">
				{#each topColors as color, i (colorHex(color) + i)}
					<div class="flex items-center gap-3">
						<span class="h-5 w-5 shrink-0 rounded" style="background:{colorHex(color)}"></span>
						<span class="w-20 shrink-0 font-mono text-[11px] text-accent">{colorHex(color)}</span>
						<span class="relative h-1.5 flex-1 overflow-hidden">
							<span
								class="absolute inset-y-0 left-0"
								style="width:{(color[3] / maxColorCount) * 100}%"
								style:background={colorHex(color)}
							></span>
						</span>
						<span class="w-8 shrink-0 text-right font-mono text-[11px] text-muted">{color[3]}</span>
					</div>
				{/each}
			</div>
		</div>

		<div class="mt-4 grid gap-4 lg:grid-cols-2">
			<div class="panel p-4">
				<div class="mb-1 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Карта палитры в a*b*</p>
					<span class="font-mono text-[11px] text-faint">размер = число картин</span>
				</div>
				<p class="mb-2 text-[11px] text-faint">
					Ось a*: зелёный → красный, ось b*: синий → жёлтый.
				</p>
				<ScatterChart points={labPoints} domain={labDomain} mode="lab" />
			</div>

			<div class="panel p-4">
				<div class="mb-1 flex items-center justify-between">
					<p class="text-sm font-medium text-accent">Полярная карта цвета</p>
					<span class="font-mono text-[11px] text-faint">угол = оттенок</span>
				</div>
				<p class="mb-2 text-[11px] text-faint">
					Радиус — насыщенность, центр — серые и белые тона.
				</p>
				<ScatterChart points={polarPoints} domain={polarDomain} mode="polar" />
			</div>
		</div>

		<Nav {root} />
	</section>
</div>
