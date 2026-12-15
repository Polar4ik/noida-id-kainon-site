<script lang="ts">
	import './layout.css';
	import favicon from '#lib/assets/favicon.svg';
	import Nav from '#lib/components/Nav.svelte';
	import AsciiBackground from '#lib/components/AsciiBackground.svelte';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<title>demo-2026</title>
</svelte:head>

<div class="relative flex h-dvh w-full flex-col md:flex-row">
	<AsciiBackground />
	<main class="relative z-10 min-h-0 min-w-0 flex-1 overflow-y-auto">
		{@render children()}
	</main>
</div>
