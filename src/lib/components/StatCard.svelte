<script lang="ts">
	interface Props {
		label: string;
		value: string | number;
		hint?: string;
	}

	let { label, value, hint }: Props = $props();
</script>

<div class="panel p-4">
	<p class="font-mono text-[10px] tracking-[0.16em] text-faint uppercase">{label}</p>
	<p class="mt-2 truncate text-[20px] leading-tight text-accent" title={String(value)}>{value}</p>
	{#if hint}
		<p class="mt-1 truncate text-[11px] text-muted" title={hint}>{hint}</p>
	{/if}
</div>
