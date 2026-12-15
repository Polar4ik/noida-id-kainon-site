<script lang="ts">
	import type { ColorEntry } from '#lib/types';
	import { rgbToHex } from '#lib/color';

	interface Props {
		colors: ColorEntry[];
		limit: number;
	}

	let { colors, limit }: Props = $props();

	let hover = $state<{ color: ColorEntry; x: number; y: number } | null>(null);
	let copied = $state<string | null>(null);
	let copyTimer: ReturnType<typeof setTimeout> | undefined;

	let visible = $derived(colors.slice(0, limit));

	function showTip(event: PointerEvent, color: ColorEntry) {
		const w = 170;
		const x = Math.min(event.clientX + 14, window.innerWidth - w - 10);
		const y = Math.min(event.clientY + 14, window.innerHeight - 80);
		hover = { color, x: Math.max(8, x), y: Math.max(8, y) };
	}

	async function copy(color: ColorEntry) {
		const hex = rgbToHex(color);
		try {
			await navigator.clipboard?.writeText(hex);
			copied = hex;
			clearTimeout(copyTimer);
			copyTimer = setTimeout(() => (copied = null), 1500);
		} catch {
			copied = null;
		}
	}
</script>

<div class="grid gap-1" style="grid-template-columns: repeat(auto-fill, minmax(24px, 1fr));">
	{#each visible as color, i (`${color[0]}-${color[1]}-${color[2]}-${i}`)}
		<button
			type="button"
			class="aspect-square rounded-sm"
			style="background:{rgbToHex(color)}"
			onpointerenter={(e) => showTip(e, color)}
			onpointermove={(e) => showTip(e, color)}
			onpointerleave={() => (hover = null)}
			onclick={() => copy(color)}
			aria-label="Скопировать цвет {rgbToHex(color)}"
		></button>
	{/each}
</div>

{#if hover}
	<div class="pointer-events-none fixed z-40 w-[170px]" style="left:{hover.x}px; top:{hover.y}px">
		<div class="panel px-2.5 py-2">
			<p class="font-mono text-[11px] text-accent">{rgbToHex(hover.color)}</p>
			<p class="text-[11px] text-accent">в {hover.color[3]} работах</p>
		</div>
	</div>
{/if}

{#if copied}
	<div
		class="fixed bottom-5 left-1/2 z-50 -translate-x-1/2 rounded-sm bg-ink px-3 py-1.5 font-mono text-[11px] text-accent"
	>
		скопировано {copied}
	</div>
{/if}
