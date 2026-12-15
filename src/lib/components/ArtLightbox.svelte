<script lang="ts">
	import type { Artwork } from '#lib/types';
	import { displayTitle, formatDateFromArt } from '#lib/data';
	import { rgbToHex } from '#lib/color';

	interface Props {
		art: Artwork | null;
		index?: number;
		total?: number;
		onclose: () => void;
		onprev: () => void;
		onnext: () => void;
	}

	let { art, index = 0, total = 0, onclose, onprev, onnext }: Props = $props();
</script>

{#if art}
	<div
		class="fixed inset-0 z-[100] flex items-center justify-center bg-ink p-3 sm:p-6"
		role="presentation"
		tabindex="-1"
		onclick={(e) => {
			if (e.target === e.currentTarget) onclose();
		}}
		onkeydown={(e) => {
			if (e.key === 'Escape') onclose();
		}}
	>
		<div
			class="panel relative grid max-h-[94vh] w-full max-w-6xl grid-rows-[minmax(0,1fr)_auto] overflow-hidden md:grid-cols-[minmax(0,1fr)_340px] md:grid-rows-1"
			role="dialog"
			tabindex="-1"
			aria-modal="true"
			aria-label={displayTitle(art)}
		>
			<button
				type="button"
				class="ui-btn absolute right-3 top-3 z-10 bg-ink p-2"
				onclick={onclose}
				aria-label="Закрыть"
			>
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
					><path d="M18 6 6 18M6 6l12 12" /></svg
				>
			</button>

			<div class="relative flex min-h-[38vh] items-center justify-center overflow-hidden bg-ink-2 p-3 sm:p-6">
				<img
					src={art.full}
					alt={displayTitle(art)}
					class="relative max-h-[70vh] w-auto max-w-full rounded-sm object-contain"
					style="image-rendering: pixelated"
					draggable="false"
				/>

				<button
					type="button"
					class="ui-btn absolute left-2 top-1/2 z-10 -translate-y-1/2 bg-ink p-2"
					onclick={onprev}
					aria-label="Предыдущая"
				>
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
						><path d="m15 18-6-6 6-6" /></svg
					>
				</button>
				<button
					type="button"
					class="ui-btn absolute right-2 top-1/2 z-10 -translate-y-1/2 bg-ink p-2"
					onclick={onnext}
					aria-label="Следующая"
				>
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
						><path d="m9 18 6-6-6-6" /></svg
					>
				</button>
			</div>

			<div class="flex flex-col gap-4 overflow-y-auto p-5">
				<div>
					<div
						class="flex items-center gap-2 font-mono text-[11px] tracking-[0.18em] text-faint uppercase md:pr-8"
					>
						<span>{formatDateFromArt(art, 'long')}</span>
						{#if total > 0}<span class="ml-auto">{index + 1} / {total}</span>{/if}
					</div>
					<h2 class="mt-2 text-xl font-semibold leading-tight text-white">{displayTitle(art)}</h2>
					<p class="mt-1 font-mono text-[11px] text-muted">
						{art.w} × {art.h} px
						{#if art.variant}<span class="text-faint"> · вариант {art.variant}</span>{/if}
					</p>
				</div>

				<div>
					<p class="mb-1.5 font-mono text-[10px] uppercase tracking-[0.18em] text-faint">палитра</p>
					<div class="flex flex-wrap gap-1.5">
						{#each art.palette as color}
							<span
								class="h-7 w-7 rounded-md"
								style="background:{rgbToHex(color)}"
								title={rgbToHex(color)}
							></span>
						{/each}
						<span
							class="flex h-7 items-center rounded-md px-2 font-mono text-[10px] text-muted"
							style="background:{art.avgHex}"
							title="Средний цвет"
						>
							средний
						</span>
					</div>
				</div>

				<div class="mt-auto flex flex-col gap-2">
					<a href={art.full} target="_blank" rel="noreferrer" class="ui-btn justify-center">
						Открыть в полном размере ↗
					</a>
					<p class="truncate font-mono text-[10px] text-faint" title={art.raw}>{art.raw}.png</p>
				</div>
			</div>
		</div>
	</div>
{/if}
