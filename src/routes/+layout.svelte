<script lang="ts">
	import './layout.css';
	import { page } from '$app/state';
	import favicon from '#lib/assets/favicon.svg';
	import AsciiBackground from '#lib/components/AsciiBackground.svelte';
	import { ARTIST_HANDLE, DEMO_TITLE, SITE_TITLE } from '#lib/site';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	let isDemo = $derived(
		page.url.pathname === '/demo' || page.url.pathname.startsWith('/demo/')
	);

	let isRoot = $derived(page.url.pathname === '/');
</script>


<svelte:head>
	<link rel="icon" href={favicon} />
	<title>{isDemo ? DEMO_TITLE : SITE_TITLE}</title>
</svelte:head>

<div class="relative flex h-dvh w-full flex-col md:flex-row">
	{#if !isRoot}
		{#key isDemo}
			<AsciiBackground bottom={isDemo ? DEMO_TITLE : ARTIST_HANDLE} />
		{/key}
	{/if}
	<main class="relative z-10 min-h-0 min-w-0 flex-1 overflow-y-auto">
		{@render children()}
	</main>
</div>