<script lang="ts">
	import { onMount } from 'svelte';
	import { artworks, dataset, displayTitle, formatDateFromArt } from '#lib/data';
	import type { Artwork, LayoutMode } from '#lib/types';
	import Minimap from '#lib/components/Minimap.svelte';
	import ArtLightbox from '#lib/components/ArtLightbox.svelte';
	import { computeMaxRectsLayout } from '#lib/maxrects';
	import { maxRectsConfig } from '#lib/maxrects.config';
	import Nav from '#lib/components/Nav.svelte';

	interface Props {
		root?: string;
	}

	let { root = '' }: Props = $props();

	const CW = dataset.canvas.w;
	const MIN_SCALE = 0.04;
	const MAX_SCALE = 2.4;

	let layoutMode = $state<LayoutMode>('size');
	let maxRectsMode = $state(false);
	let gap = $state(maxRectsConfig.defaultGap);
	let gapOpen = $state(false);
	let maxRectsLayout = $derived(computeMaxRectsLayout(artworks, CW, { gap }));
	let activeLayout = $derived(maxRectsMode ? maxRectsLayout : dataset.layouts[layoutMode]);
	let CH = $derived(activeLayout.height);

	const layoutOptions: { mode: LayoutMode; label: string }[] = [
		{ mode: 'size', label: 'по размеру' },
		{ mode: 'date', label: 'по дате' },
		{ mode: 'name', label: 'по имени' }
	];

	let viewport: HTMLDivElement;
	let vw = $state(0);
	let vh = $state(0);

	let scale = $state(0.12);
	let tx = $state(0);
	let ty = $state(0);
	let ready = $state(false);
	let dragging = $state(false);
	let moved = $state(false);
	let hintVisible = $state(true);

	let hover = $state<{ art: Artwork; x: number; y: number } | null>(null);
	let selected = $state<Artwork | null>(null);
	let query = $state('');
	let showLabels = $state(true);
	let interacting = $state(false);
	let interactTimer = 0;

	let pointers = new Map<number, { x: number; y: number }>();
	let last = { x: 0, y: 0 };
	let downPos = { x: 0, y: 0 };
	let pinchPrevDist = 0;
	let wheelRaf = 0;
	let wheelMult = 1;
	let wheelPos = { x: 0, y: 0 };

	function computeMatches(raw: string): Set<string> {
		const q = raw.trim().toLowerCase();
		if (!q) return new Set(artworks.map((a) => a.id));
		const terms = q.split(/\s+/).filter(Boolean);
		const set = new Set<string>();
		for (const a of artworks) {
			const hay = (
				a.title +
				' ' +
				a.words.join(' ') +
				' ' +
				(a.date ?? '') +
				' ' +
				a.raw
			).toLowerCase();
			if (terms.every((t) => hay.includes(t))) set.add(a.id);
		}
		return set;
	}

	let matches = $derived(computeMatches(query));
	let matchCount = $derived(matches.size);
	let hasQuery = $derived(query.trim().length > 0);

	let selectedIndex = $derived(selected ? artworks.findIndex((a) => a.id === selected!.id) : -1);

	let positioned = $derived.by(() =>
		artworks.map((a) => {
			const [px, py] = activeLayout.positions[a.id] ?? [a.x, a.y];
			return { ...a, x: px, y: py };
		})
	);
	let minimapCanvas = $derived({ w: CW, h: CH });

	function clampScale(value: number): number {
		return Math.min(MAX_SCALE, Math.max(MIN_SCALE, value));
	}

	function applyZoom(nextScale: number, cx: number, cy: number) {
		const rect = viewport.getBoundingClientRect();
		const px = cx - rect.left;
		const py = cy - rect.top;
		const wx = (px - tx) / scale;
		const wy = (py - ty) / scale;
		const ns = clampScale(nextScale);
		tx = px - wx * ns;
		ty = py - wy * ns;
		scale = ns;
	}

	function zoomCenter(factor: number) {
		const rect = viewport.getBoundingClientRect();
		applyZoom(scale * factor, rect.left + rect.width / 2, rect.top + rect.height / 2);
	}

	function fitRect(rx: number, ry: number, rw: number, rh: number, pad = 64) {
		const width = viewport.clientWidth;
		const height = viewport.clientHeight;
		const s = clampScale(
			Math.min((width - pad * 2) / Math.max(rw, 1), (height - pad * 2) / Math.max(rh, 1))
		);
		scale = s;
		tx = (width - rw * s) / 2 - rx * s;
		ty = (height - rh * s) / 2 - ry * s;
	}

	function fitAll() {
		fitRect(0, 0, CW, CH, 26);
	}

	function setLayout(mode: LayoutMode) {
		layoutMode = mode;
		maxRectsMode = false;
		requestAnimationFrame(fitAll);
	}

	function toggleMaxRects() {
		maxRectsMode = !maxRectsMode;
		requestAnimationFrame(fitAll);
	}

	function onGapFocusOut(e: FocusEvent) {
		const next = e.relatedTarget as Node | null;
		if (!next || !(e.currentTarget as HTMLElement).contains(next)) gapOpen = false;
	}

	function focusMatches() {
		const set = computeMatches(query);
		if (!set.size) return;
		let minX = Infinity;
		let minY = Infinity;
		let maxX = -Infinity;
		let maxY = -Infinity;
		for (const a of artworks) {
			if (!set.has(a.id)) continue;
			const [px, py] = activeLayout.positions[a.id] ?? [a.x, a.y];
			minX = Math.min(minX, px);
			minY = Math.min(minY, py);
			maxX = Math.max(maxX, px + a.dw);
			maxY = Math.max(maxY, py + a.dh + (showLabels ? 36 : 0));
		}
		if (minX === Infinity) return;
		fitRect(minX, minY, maxX - minX, maxY - minY, 90);
	}

	function centerOn(wx: number, wy: number) {
		const width = viewport.clientWidth;
		const height = viewport.clientHeight;
		tx = width / 2 - wx * scale;
		ty = height / 2 - wy * scale;
	}

	function tooltipPosition(e: PointerEvent) {
		const w = 260;
		const h = 116;
		const x = Math.min(e.clientX + 16, window.innerWidth - w - 12);
		const y = Math.min(e.clientY + 16, window.innerHeight - h - 12);
		return { x: Math.max(8, x), y: Math.max(8, y) };
	}

	function showHover(e: PointerEvent, art: Artwork) {
		if (dragging) return;
		hover = { art, ...tooltipPosition(e) };
	}

	function moveHover(e: PointerEvent) {
		if (!hover) return;
		hover = { art: hover.art, ...tooltipPosition(e) };
	}

	function onWheel(e: WheelEvent) {
		e.preventDefault();
		markInteracting();
		const factor = Math.exp(-e.deltaY * (e.deltaMode === 1 ? 0.05 : 0.0015));
		wheelMult *= factor;
		wheelPos = { x: e.clientX, y: e.clientY };
		if (!wheelRaf) {
			wheelRaf = requestAnimationFrame(() => {
				wheelRaf = 0;
				applyZoom(scale * wheelMult, wheelPos.x, wheelPos.y);
				wheelMult = 1;
			});
		}
	}

	function markInteracting() {
		interacting = true;
		clearTimeout(interactTimer);
		interactTimer = window.setTimeout(() => (interacting = false), 180);
	}

	function onPointerDown(e: PointerEvent) {
		if (e.pointerType === 'mouse' && e.button !== 0) return;
		downPos = { x: e.clientX, y: e.clientY };
		moved = false;
		pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
		if (pointers.size === 1) {
			dragging = true;
			last = { x: e.clientX, y: e.clientY };
			window.addEventListener('pointermove', onPointerMove);
			window.addEventListener('pointerup', onPointerUp);
			window.addEventListener('pointercancel', onPointerUp);
		} else if (pointers.size >= 2) {
			const pts = [...pointers.values()];
			pinchPrevDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
		}
		hintVisible = false;
		hover = null;
	}

	function onPointerMove(e: PointerEvent) {
		if (!pointers.has(e.pointerId)) return;
		pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

		if (pointers.size >= 2) {
			const pts = [...pointers.values()];
			const a = pts[0];
			const b = pts[1];
			const dist = Math.hypot(a.x - b.x, a.y - b.y);
			if (pinchPrevDist > 0) {
				applyZoom(scale * (dist / pinchPrevDist), (a.x + b.x) / 2, (a.y + b.y) / 2);
			}
			pinchPrevDist = dist;
			moved = true;
			markInteracting();
			return;
		}

		if (dragging) {
			if (Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y) > 4) moved = true;
			tx += e.clientX - last.x;
			ty += e.clientY - last.y;
			last = { x: e.clientX, y: e.clientY };
			if (moved) markInteracting();
		}
	}

	function onPointerUp(e: PointerEvent) {
		pointers.delete(e.pointerId);
		if (pointers.size < 2) pinchPrevDist = 0;
		if (pointers.size === 1) {
			const p = [...pointers.values()][0];
			last = { x: p.x, y: p.y };
			downPos = { x: p.x, y: p.y };
			dragging = true;
		} else if (pointers.size === 0) {
			dragging = false;
			window.removeEventListener('pointermove', onPointerMove);
			window.removeEventListener('pointerup', onPointerUp);
			window.removeEventListener('pointercancel', onPointerUp);
		}
	}

	function openArt(art: Artwork) {
		if (moved) return;
		selected = art;
	}

	function prevArt() {
		if (!artworks.length) return;
		const i = selectedIndex <= 0 ? artworks.length - 1 : selectedIndex - 1;
		selected = artworks[i];
	}

	function nextArt() {
		if (!artworks.length) return;
		const i = selectedIndex < 0 || selectedIndex >= artworks.length - 1 ? 0 : selectedIndex + 1;
		selected = artworks[i];
	}

	function onKeydown(e: KeyboardEvent) {
		const target = e.target as HTMLElement | null;
		const typing =
			!!target &&
			(target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable);

		if (selected) {
			if (e.key === 'Escape') {
				e.preventDefault();
				selected = null;
			} else if (e.key === 'ArrowLeft') {
				e.preventDefault();
				prevArt();
			} else if (e.key === 'ArrowRight') {
				e.preventDefault();
				nextArt();
			}
			return;
		}

		if (typing) {
			if (e.key === 'Escape') (target as HTMLInputElement).blur();
			return;
		}

		if (e.key === 'Escape') query = '';
		else if (e.key === '+' || e.key === '=') {
			e.preventDefault();
			zoomCenter(1.3);
		} else if (e.key === '-' || e.key === '_') {
			e.preventDefault();
			zoomCenter(1 / 1.3);
		} else if (e.key === '0' || e.key.toLowerCase() === 'f') {
			e.preventDefault();
			fitAll();
		}
	}

	onMount(() => {
		const q = new URLSearchParams(window.location.search).get('q');
		if (q) query = q;

		viewport.addEventListener('wheel', onWheel, { passive: false });

		const raf = requestAnimationFrame(() => {
			fitAll();
			ready = true;
		});
		const hintTimer = setTimeout(() => (hintVisible = false), 9000);

		return () => {
			cancelAnimationFrame(raf);
			cancelAnimationFrame(wheelRaf);
			clearTimeout(hintTimer);
			clearTimeout(interactTimer);
			viewport.removeEventListener('wheel', onWheel);
			window.removeEventListener('pointermove', onPointerMove);
			window.removeEventListener('pointerup', onPointerUp);
			window.removeEventListener('pointercancel', onPointerUp);
		};
	});
</script>

<svelte:window onkeydown={onKeydown} />

<div class="relative h-full w-full overflow-hidden">
	<div
		bind:this={viewport}
		bind:clientWidth={vw}
		bind:clientHeight={vh}
		class="absolute inset-0 overflow-hidden"
		style="touch-action:none; user-select:none; cursor:{dragging ? 'grabbing' : 'grab'}"
		role="application"
		onpointerdown={onPointerDown}
	>
		<div
			class="gallery-stage absolute top-0 left-0 origin-top-left transition-opacity duration-200 {ready
				? 'opacity-100'
				: 'opacity-0'}"
			class:is-interacting={interacting}
			style="width:{CW}px; height:{CH}px; transform: translate3d({tx}px, {ty}px, 0) scale({scale}); will-change: transform;"
		>
			{#each artworks as art (art.id)}
				{@const pos = activeLayout.positions[art.id] ?? [art.x, art.y]}
				<button
					type="button"
					data-art-id={art.id}
					class="absolute block text-left outline-none"
					class:pointer-events-none={hasQuery && !matches.has(art.id)}
					class:opacity-10={hasQuery && !matches.has(art.id)}
					class:grayscale={hasQuery && !matches.has(art.id)}
					style="left:{pos[0]}px; top:{pos[1]}px; width:{art.dw}px;"
					onclick={() => openArt(art)}
					onpointerenter={(e) => showHover(e, art)}
					onpointermove={moveHover}
					onpointerleave={() => (hover = null)}
					onfocus={() => {}}
					aria-label="{displayTitle(art)}, {formatDateFromArt(art)}"
				>
					<span
						class="relative block overflow-hidden rounded-sm"
						style="width:{art.dw}px; height:{art.dh}px; background:var(--color-ink)"
					>
						<img
							src={art.thumb}
							alt={displayTitle(art)}
							width={art.dw}
							height={art.dh}
							loading="lazy"
							decoding="async"
							draggable="false"
							class="h-full w-full object-cover"
							style="image-rendering: pixelated"
						/>
						<span
							class="art-block pointer-events-none absolute inset-0"
							style="background:{art.avgHex}"
						></span>
					</span>
					{#if showLabels && !maxRectsMode}
						<span
							class="art-label mt-1 block truncate font-mono text-[11px] leading-tight text-muted"
						>
							{displayTitle(art)}
						</span>
						<span class="art-label block truncate font-mono text-[10px] text-faint">
							{art.date ? formatDateFromArt(art) : '—'}
						</span>
					{/if}
				</button>
			{/each}
		</div>

		{#if hasQuery && matchCount === 0}
			<div class="pointer-events-none absolute inset-0 flex items-center justify-center">
				<div class="panel px-6 py-5 text-center">
					<p class="text-sm text-white">Ничего не найдено</p>
					<p class="mt-1 text-xs text-muted">Попробуйте другое слово или дату</p>
				</div>
			</div>
		{/if}
	</div>

	<!-- search -->
	<div class="pointer-events-none absolute inset-x-0 top-0 z-20 flex justify-center px-3 pt-4">
		<div class="panel pointer-events-auto w-full max-w-3xl p-2.5">
			<div class="flex items-center gap-2">
				<svg
					class="ml-1 shrink-0 text-faint"
					width="17"
					height="17"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="2"
					aria-hidden="true"
				>
					<circle cx="11" cy="11" r="7" />
					<path d="m20 20-3.5-3.5" />
				</svg>
				<input
					bind:value={query}
					type="text"
					placeholder="Поиск: название, слово, дата…"
					class="min-w-0 flex-1 border-0 bg-transparent p-1 text-sm text-white outline-none placeholder:text-faint focus:ring-0"
					onkeydown={(e) => {
						if (e.key === 'Enter') focusMatches();
					}}
				/>
				{#if query}
					<button
						type="button"
						class="ui-btn px-2 py-1"
						onclick={() => (query = '')}
						aria-label="Очистить"
					>
						<svg
							width="14"
							height="14"
							viewBox="0 0 24 24"
							fill="none"
							stroke="currentColor"
							stroke-width="2"
						>
							<path d="M18 6 6 18M6 6l12 12" />
						</svg>
					</button>
				{/if}
				<span class="hidden shrink-0 font-mono text-[11px] text-muted sm:block">
					{matchCount} / {artworks.length}
				</span>
				<button type="button" class="ui-btn is-solid shrink-0" onclick={focusMatches}>
					Показать
				</button>
			</div>

			<div class="no-scrollbar mt-2 flex items-center gap-1.5 overflow-x-auto pb-0.5">
				<span class="shrink-0 font-mono text-[10px] tracking-[0.16em] text-faint uppercase">
					сортировка
				</span>
				{#each layoutOptions as opt (opt.mode)}
					<button
						type="button"
						class="ui-btn shrink-0 px-2 py-0.5 text-[11px]"
						aria-pressed={layoutMode === opt.mode && !maxRectsMode}
						onclick={() => setLayout(opt.mode)}
					>
						{opt.label}
					</button>
				{/each}
			</div>
		</div>
	</div>

	<!-- zoom controls -->
	<div class="absolute bottom-4 left-4 z-20 flex items-center gap-2">
		<div class="flex items-center gap-1 bg-ink p-1">
			<button
				type="button"
				class="ui-btn px-2.5"
				onclick={() => zoomCenter(1 / 1.3)}
				aria-label="Уменьшить"
			>
				<svg
					width="16"
					height="16"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="2"
				>
					<path d="M5 12h14" />
				</svg>
			</button>
			<button
				type="button"
				class="ui-btn min-w-[62px] px-2 font-mono text-[11px]"
				onclick={fitAll}
				title="Показать всю канву"
			>
				{Math.round(scale * 100)}%
			</button>
			<button
				type="button"
				class="ui-btn px-2.5"
				onclick={() => zoomCenter(1.3)}
				aria-label="Увеличить"
			>
				<svg
					width="16"
					height="16"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="2"
				>
					<path d="M12 5v14M5 12h14" />
				</svg>
			</button>
		</div>
		<button
			type="button"
			class="ui-btn bg-ink px-2.5 py-2 text-[11px]"
			aria-pressed={showLabels}
			onclick={() => (showLabels = !showLabels)}
			title="Показать/скрыть подписи"
		>
			<svg
				width="15"
				height="15"
				viewBox="0 0 24 24"
				fill="none"
				stroke="currentColor"
				stroke-width="2"
			>
				<path d="M4 7h16M4 12h10M4 17h13" />
			</svg>
			<span class="hidden sm:inline">Подписи</span>
		</button>
		<div
			class="relative"
			role="presentation"
			onmouseenter={() => (gapOpen = true)}
			onmouseleave={() => (gapOpen = false)}
			onfocusin={() => (gapOpen = true)}
			onfocusout={onGapFocusOut}
		>
			<button
				type="button"
				class="ui-btn bg-ink px-2.5 py-2 text-[11px]"
				aria-pressed={maxRectsMode}
				onclick={toggleMaxRects}
				title="Укладка алгоритмом MaxRects"
			>
				<svg
					width="15"
					height="15"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="2"
				>
					<rect x="3" y="3" width="8" height="8" />
					<rect x="13" y="3" width="8" height="5" />
					<rect x="13" y="10" width="8" height="11" />
					<rect x="3" y="13" width="8" height="8" />
				</svg>
				<span class="hidden sm:inline">Максимальные квадраты</span>
			</button>

			{#if gapOpen}
				<div class="absolute bottom-full left-1/2 z-30 w-52 -translate-x-1/2 pb-2">
					<div class="panel border border-white/15 p-3">
						<div
							class="flex items-center justify-between font-mono text-[10px] tracking-[0.16em] text-faint uppercase"
						>
							<span>отступ</span>
							<span class="text-white">{gap}px</span>
						</div>
						<input
							type="range"
							min={maxRectsConfig.minGap}
							max={maxRectsConfig.maxGap}
							step={maxRectsConfig.step}
							bind:value={gap}
							class="mt-2 w-full accent-white"
							aria-label="Отступ между работами"
						/>
					</div>
				</div>
			{/if}
		</div>
	</div>

	<!-- minimap -->
	<div
		class="absolute right-4 bottom-4 z-20 hidden sm:block md:top-[calc(50%_+_2.75rem)] md:bottom-auto"
	>
		<Minimap
			images={positioned}
			canvas={minimapCanvas}
			{scale}
			{tx}
			{ty}
			viewportW={vw}
			viewportH={vh}
			onnavigate={centerOn}
		/>
	</div>

	<!-- hint -->
	{#if hintVisible}
		<div
			class="pointer-events-none absolute bottom-20 left-1/2 z-10 hidden -translate-x-1/2 font-mono text-[11px] text-faint sm:block"
		>
			перетаскивайте · колесо — зум · клик — работа
		</div>
	{/if}

	<!-- hover tooltip -->
	{#if hover && !dragging && !selected}
		<div class="pointer-events-none fixed z-40 w-[260px]" style="left:{hover.x}px; top:{hover.y}px">
			<div class="panel px-3 py-2">
				<p class="text-[13px] leading-snug font-medium text-white">{displayTitle(hover.art)}</p>
				<p class="mt-0.5 font-mono text-[11px] text-muted">
					{hover.art.date ? formatDateFromArt(hover.art, 'long') : 'дата неизвестна'} · {hover.art
						.w}×{hover.art.h}
				</p>
			</div>
		</div>
	{/if}
</div>

<Nav {root} />

<ArtLightbox
	art={selected}
	index={selectedIndex}
	total={artworks.length}
	onclose={() => (selected = null)}
	onprev={prevArt}
	onnext={nextArt}
/>

<style>
	.art-block {
		visibility: hidden;
	}

	/* Пока идёт зум/панорама, показываем цветные плашки вместо
	   369 картинок: это убирает повторную растеризацию всех <img>
	   на каждом кадре и убирает лаги. */
	.gallery-stage.is-interacting img {
		visibility: hidden;
	}

	.gallery-stage.is-interacting .art-block {
		visibility: visible;
	}

	.gallery-stage.is-interacting .art-label {
		visibility: hidden;
	}
</style>
