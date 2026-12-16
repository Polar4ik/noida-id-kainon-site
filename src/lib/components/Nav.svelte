<script lang="ts">
	import { page } from '$app/state';

	const links = [
		{ href: '/', label: 'канва' },
		{ href: '/stats', label: 'статистика' }
	];

	let path = $derived(page.url.pathname);
</script>

<nav
	class="fixed right-4 bottom-16 z-30 flex w-max flex-col gap-1 p-2 md:top-1/2 md:bottom-auto md:w-32 md:-translate-y-1/2"
	aria-label="Разделы"
>
	{#each links as link}
		<a
			href={link.href}
			aria-current={path === link.href ? 'page' : undefined}
			class="ui-btn justify-start bg-black px-3 py-3 text-[13px] md:w-full md:py-2"
		>
			{link.label}
		</a>
	{/each}
</nav>
