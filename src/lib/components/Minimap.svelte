<script lang="ts">
	import type { Artwork } from '#lib/types';

	interface Props {
		images: Artwork[];
		canvas: { w: number; h: number };
		scale: number;
		tx: number;
		ty: number;
		viewportW: number;
		viewportH: number;
		onnavigate?: (worldX: number, worldY: number) => void;
	}

	let { images, canvas, scale, tx, ty, viewportW, viewportH, onnavigate }: Props = $props();

	const MAX_W = 118;
	const MAX_H = 300;

	let el: HTMLDivElement;
	let s = $derived(Math.min(MAX_W / canvas.w, MAX_H / canvas.h));
	let mw = $derived(Math.max(24, canvas.w * s));
	let mh = $derived(Math.max(24, canvas.h * s));

	let view = $derived.by(() => {
		const vx = -tx / scale;
		const vy = -ty / scale;
		const vw = viewportW / scale;
		const vh = viewportH / scale;
		const x0 = Math.max(0, vx);
		const y0 = Math.max(0, vy);
		const x1 = Math.min(canvas.w, vx + vw);
		const y1 = Math.min(canvas.h, vy + vh);
		return {
			x: x0,
			y: y0,
			w: Math.max(0, x1 - x0),
			h: Math.max(0, y1 - y0)
		};
	});

	function navigate(event: MouseEvent) {
		if (!onnavigate || !el) return;
		const rect = el.getBoundingClientRect();
		const wx = ((event.clientX - rect.left) / rect.width) * canvas.w;
		const wy = ((event.clientY - rect.top) / rect.height) * canvas.h;
		onnavigate(wx, wy);
	}

	function keyNavigate() {
		onnavigate?.(canvas.w / 2, canvas.h / 2);
	}
</script>

<div class="flex flex-col items-end gap-1.5">
	<span class="font-mono text-[10px] uppercase tracking-[0.2em] text-faint">карта</span>
	<div
		bind:this={el}
		class="relative cursor-crosshair overflow-hidden bg-ink-2"
		style="width:{mw}px;height:{mh}px"
		role="button"
		tabindex="0"
		aria-label="Карта канвы — нажмите, чтобы переместиться"
		onclick={navigate}
		onkeydown={(e) => {
			if (e.key === 'Enter' || e.key === ' ') {
				e.preventDefault();
				keyNavigate();
			}
		}}
	>
		<svg
			viewBox="0 0 {canvas.w} {canvas.h}"
			width="100%"
			height="100%"
			preserveAspectRatio="none"
			aria-hidden="true"
		>
			<rect x="0" y="0" width={canvas.w} height={canvas.h} fill="#0b0b0b" />
			{#each images as a (a.id)}
				<rect
					x={a.x}
					y={a.y}
					width={a.dw}
					height={a.dh}
					fill="var(--color-accent)"
				/>
			{/each}
			<rect
				x={view.x}
				y={view.y}
				width={view.w}
				height={view.h}
				fill="var(--color-ink)"
				stroke="var(--color-accent)"
				stroke-width="2"
				vector-effect="non-scaling-stroke"
			/>
		</svg>
	</div>
</div>
