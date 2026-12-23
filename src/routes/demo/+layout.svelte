<script lang="ts">
	import AsciiBackground from '#lib/components/AsciiBackground.svelte';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<title>demo-26</title>
</svelte:head>

<div class="relative flex h-dvh w-full flex-col md:flex-row">
	<AsciiBackground bottom="demo-26" />
	<main class="relative z-10 min-h-0 min-w-0 flex-1 overflow-y-auto">
		{@render children()}
	</main>
</div>
