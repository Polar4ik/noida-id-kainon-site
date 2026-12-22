<script lang="ts">
	import { page } from '$app/state';

	interface Props {
		root?: string;
	}

	let { root = '' }: Props = $props();

	const links = $derived([
		{ href: root || '/', label: 'канва' },
		{ href: `${root}/stats`, label: 'статистика' }
	]);

	let pathname = $derived(page.url.pathname.replace(/\/+$/, '') || '/');

	function isActive(href: string): boolean {
		return pathname === (href.replace(/\/+$/, '') || '/');
	}
</script>

<nav
	class="fixed right-4 bottom-16 z-30 flex w-max flex-col gap-1 p-2 md:top-1/2 md:bottom-auto md:w-32 md:-translate-y-1/2"
	aria-label="Разделы"
>
	{#each links as link (link.href)}
		<a
			href={link.href}
			aria-current={isActive(link.href) ? 'page' : undefined}
			class="ui-btn justify-start bg-black px-3 py-3 text-[13px] md:w-full md:py-2"
		>
			{link.label}
		</a>
	{/each}
</nav>
