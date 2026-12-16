<script lang="ts">
	interface BarDatum {
		label: string;
		value: number;
		hint?: string;
		color?: string;
	}

	interface Props {
		data: BarDatum[];
		height?: number;
		tickEvery?: number;
		maxValue?: number;
		unit?: string;
		formatValue?: (value: number) => string;
		onSelect?: (index: number) => void;
		selectedIndex?: number;
		labelAngle?: number;
		labelFontSize?: number;
		tickFontSize?: number;
	}

	let {
		data,
		height = 260,
		tickEvery = 1,
		maxValue,
		unit = '',
		formatValue = (v) => String(Math.round(v)),
		onSelect,
		selectedIndex = -1,
		labelAngle = 0,
		labelFontSize = 16,
		tickFontSize = 16
	}: Props = $props();

	const W = 720;
	const pad = { top: 16, right: 10, left: 38 };
	const plotW = W - pad.left - pad.right;
	let padBottom = $derived.by(() => {
		if (!labelAngle) return 30;
		const radians = (Math.abs(labelAngle) * Math.PI) / 180;
		const maxChars = Math.max(1, ...data.map((d) => d.label.length));
		const extent = Math.ceil(maxChars * labelFontSize * 0.6 * Math.sin(radians));
		return Math.max(42, extent + 22);
	});
	let labelY = $derived(height - padBottom + 16);
	let plotH = $derived(height - pad.top - padBottom);

	let rawMax = $derived(maxValue ?? Math.max(1, ...data.map((d) => d.value)));
	let step = $derived(Math.max(1, Math.ceil(rawMax / 4)));
	let top = $derived(step * 4);
	let ticks = $derived([0, 1, 2, 3, 4].map((i) => i * step));
	let slot = $derived(plotW / Math.max(1, data.length));
	let barW = $derived(Math.min(48, slot * 0.66));

	let hover = $state<{ index: number; x: number; y: number } | null>(null);
	let pinned = $state<{ index: number; x: number; y: number } | null>(null);
	let chartRoot: HTMLDivElement;

	function yFor(value: number): number {
		return pad.top + plotH - (value / top) * plotH;
	}

	function showTip(event: PointerEvent, index: number) {
		if (pinned) return;
		const w = 190;
		const x = Math.min(event.clientX + 14, window.innerWidth - w - 10);
		const y = Math.min(event.clientY + 14, window.innerHeight - 84);
		hover = { index, x: Math.max(8, x), y: Math.max(8, y) };
	}

	function pinTip(event: MouseEvent, index: number) {
		const w = 190;
		const x = Math.min(event.clientX + 14, window.innerWidth - w - 10);
		const y = Math.min(event.clientY + 14, window.innerHeight - 84);
		pinned = { index, x: Math.max(8, x), y: Math.max(8, y) };
		hover = null;
		onSelect?.(index);
	}

	function clearPinnedOutside(event: MouseEvent) {
		if (!pinned) return;
		const target = event.target;
		if (
			!(target instanceof Element) ||
			!chartRoot?.contains(target) ||
			!target.closest('[data-chart-item]')
		) {
			pinned = null;
			hover = null;
		}
	}

	let activeTip = $derived(pinned ?? hover);
	let hovered = $derived(activeTip ? data[activeTip.index] : null);
</script>

<svelte:window onclick={clearPinnedOutside} />

<div bind:this={chartRoot} class="relative w-full">
	<svg viewBox="0 0 {W} {height}" class="h-auto w-full" role="img">
		{#each ticks as t (t)}
			<text
				x={pad.left - 8}
				y={yFor(t) + 3}
				text-anchor="end"
				font-size={tickFontSize}
				fill="var(--color-accent)"
				font-family="var(--font-mono)"
			>
				{t}
			</text>
		{/each}
		<line
			x1={pad.left}
			x2={W - pad.right}
			y1={yFor(0)}
			y2={yFor(0)}
			stroke="var(--color-accent)"
			stroke-width="1"
		/>

		{#each data as d, i (d.label + i)}
			{@const cx = pad.left + slot * i + slot / 2}
			{@const bh = (d.value / top) * plotH}
			{@const isHover = activeTip?.index === i || selectedIndex === i}
			<g
				role="presentation"
				data-chart-item
				onpointerenter={(e) => showTip(e, i)}
				onpointermove={(e) => showTip(e, i)}
				onpointerleave={() => (hover = null)}
				onclick={(e) => pinTip(e, i)}
				style={onSelect ? 'cursor:pointer' : ''}
			>
				<rect x={pad.left + slot * i} y={pad.top} width={slot} height={plotH} fill="transparent" />
				<rect
					x={cx - barW / 2}
					y={yFor(d.value)}
					width={barW}
					height={Math.max(1, bh)}
					rx="0"
					fill={d.color ?? (isHover ? 'var(--color-ink)' : 'var(--color-accent)')}
					stroke={isHover ? 'var(--color-accent)' : 'none'}
					stroke-width="1"
				/>
				{#if i % tickEvery === 0}
					<text
						x={cx}
						y={labelY}
						text-anchor={labelAngle ? 'end' : 'middle'}
						transform={labelAngle ? `rotate(${labelAngle} ${cx} ${labelY})` : undefined}
						font-size={labelFontSize}
						fill="var(--color-accent)"
						font-family="var(--font-mono)"
					>
						{d.label}
					</text>
				{/if}
			</g>
		{/each}
	</svg>

	{#if activeTip && hovered}
		<div
			class="pointer-events-none fixed z-40 w-[190px]"
			style="left:{activeTip.x}px; top:{activeTip.y}px"
		>
			<div class="panel px-2.5 py-2">
				<p class="font-mono text-[11px] text-accent">{hovered.label}</p>
				<p class="mt-0.5 text-sm font-semibold text-accent">{formatValue(hovered.value)}{unit}</p>
				{#if hovered.hint}
					<p class="mt-0.5 text-[11px] text-accent">{hovered.hint}</p>
				{/if}
			</div>
		</div>
	{/if}
</div>
