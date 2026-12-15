<script lang="ts">
	interface ScatterPoint {
		x: number;
		y: number;
		r: number;
		color: string;
		label: string;
		sub?: string;
	}

	interface Props {
		points: ScatterPoint[];
		domain?: [number, number];
		mode?: 'lab' | 'polar';
		size?: number;
	}

	let { points, domain = [-90, 90], mode = 'lab', size = 560 }: Props = $props();

	const pad = 42;
	let plot = $derived(size - pad * 2);
	let span = $derived(Math.max(0.001, domain[1] - domain[0]));

	function sx(v: number): number {
		return pad + ((v - domain[0]) / span) * plot;
	}

	function sy(v: number): number {
		return pad + (1 - (v - domain[0]) / span) * plot;
	}

	let center = $derived({ x: sx(0), y: sy(0) });
	let ringR = $derived((1 / span) * plot);
	let sorted = $derived([...points].sort((a, b) => b.r - a.r));

	let hover = $state<{ point: ScatterPoint; x: number; y: number } | null>(null);
	let pinned = $state<{ point: ScatterPoint; x: number; y: number } | null>(null);
	let chartRoot: HTMLDivElement;

	function showTip(event: PointerEvent, point: ScatterPoint) {
		if (pinned) return;
		const w = 190;
		const x = Math.min(event.clientX + 14, window.innerWidth - w - 10);
		const y = Math.min(event.clientY + 14, window.innerHeight - 86);
		hover = { point, x: Math.max(8, x), y: Math.max(8, y) };
	}

	function pinTip(event: MouseEvent, point: ScatterPoint) {
		const w = 190;
		const x = Math.min(event.clientX + 14, window.innerWidth - w - 10);
		const y = Math.min(event.clientY + 14, window.innerHeight - 86);
		pinned = { point, x: Math.max(8, x), y: Math.max(8, y) };
		hover = null;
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

	const polarLabels = [
		{ angle: 0, text: '0° красный' },
		{ angle: Math.PI / 3, text: '60° жёлтый' },
		{ angle: (2 * Math.PI) / 3, text: '120° зелёный' },
		{ angle: Math.PI, text: '180° циан' },
		{ angle: (4 * Math.PI) / 3, text: '240° синий' },
		{ angle: (5 * Math.PI) / 3, text: '300° маджента' }
	];
</script>

<svelte:window onclick={clearPinnedOutside} />

<div bind:this={chartRoot} class="relative w-full">
	<svg viewBox="0 0 {size} {size}" class="h-auto w-full" role="img">
		{#if mode === 'lab'}
			<line
				x1={pad}
				x2={size - pad}
				y1={center.y}
				y2={center.y}
				stroke="var(--color-accent)"
				stroke-dasharray="3 5"
			/>
			<line
				x1={center.x}
				x2={center.x}
				y1={pad}
				y2={size - pad}
				stroke="var(--color-accent)"
				stroke-dasharray="3 5"
			/>

			<text
				x={size - pad}
				y={center.y - 8}
				text-anchor="end"
				font-size="10"
				fill="var(--color-accent)"
				font-family="var(--font-mono)"
			>
				+a красный
			</text>
			<text
				x={pad}
				y={center.y - 8}
				text-anchor="start"
				font-size="10"
				fill="var(--color-accent)"
				font-family="var(--font-mono)"
			>
				−a зелёный
			</text>
			<text
				x={center.x + 8}
				y={pad + 12}
				text-anchor="start"
				font-size="10"
				fill="var(--color-accent)"
				font-family="var(--font-mono)"
			>
				+b жёлтый
			</text>
			<text
				x={center.x + 8}
				y={size - pad - 2}
				text-anchor="start"
				font-size="10"
				fill="var(--color-accent)"
				font-family="var(--font-mono)"
			>
				−b синий
			</text>
		{:else}
			{#each [0.33, 0.66, 1] as f (f)}
				<circle
					cx={center.x}
					cy={center.y}
					r={(f / span) * plot}
					fill="none"
					stroke="var(--color-accent)"
					stroke-dasharray={f === 1 ? '0' : '2 5'}
				/>
			{/each}
			{#each polarLabels as item (item.text)}
				{@const lx = sx(1.14 * Math.cos(item.angle))}
				{@const ly = sy(1.14 * Math.sin(item.angle))}
				<text
					x={lx}
					y={ly}
					text-anchor="middle"
					dominant-baseline="middle"
					font-size="9"
					fill="var(--color-faint)"
					font-family="var(--font-mono)"
				>
					{item.text}
				</text>
			{/each}
		{/if}

		{#each sorted as p, i (p.label + i)}
			<circle
				cx={sx(p.x)}
				cy={sy(p.y)}
				r={p.r}
				fill={p.color}
				stroke={activeTip?.point === p ? 'var(--color-accent)' : 'var(--color-ink)'}
				stroke-width={activeTip?.point === p ? '1.7' : '0.7'}
				opacity={activeTip?.point === p ? '1' : '0.9'}
				role="presentation"
				data-chart-item
				onpointerenter={(e) => showTip(e, p)}
				onpointermove={(e) => showTip(e, p)}
				onpointerleave={() => (hover = null)}
				onclick={(e) => pinTip(e, p)}
				style="cursor:crosshair"
			/>
		{/each}
	</svg>

	{#if activeTip}
		<div
			class="pointer-events-none fixed z-40 w-[190px]"
			style="left:{activeTip.x}px; top:{activeTip.y}px"
		>
			<div class="panel px-2.5 py-2">
				<p class="truncate font-mono text-[11px] text-accent">{activeTip.point.label}</p>
				{#if activeTip.point.sub}<p class="text-[11px] text-accent">{activeTip.point.sub}</p>{/if}
			</div>
		</div>
	{/if}
</div>
