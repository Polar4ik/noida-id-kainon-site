<svelte:head>
	<title>void*</title>
</svelte:head>

<div class="root-page">
	<p>Здесь нечего нет</p>
	<a class="demo-link" href="/demo">demo-26</a>
</div>

<style>
	.root-page {
		--demo-link-size: 1rem;
		--demo-link-x: 15rem;
		--demo-link-y: 0rem;

		position: relative;
		min-height: 100dvh;
	}

	.root-page p {
		margin: 1rem;
	}

	.demo-link {
		position: absolute;
		left: var(--demo-link-x);
		top: var(--demo-link-y);
		font-size: var(--demo-link-size);
		line-height: 1;
		color: inherit;
		text-decoration: none;
	}

	.demo-link:hover,
	.demo-link:focus-visible {
		text-decoration: underline;
		text-underline-offset: 0.15em;
		text-decoration-thickness: 0.06em;
	}
</style>
