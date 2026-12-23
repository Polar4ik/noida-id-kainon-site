<script lang="ts">
	import VoidBackground from "#lib/assets/тяса-мезевок-аш-23-12-26.png"
</script>

<svelte:head>
	<title>void*</title>
</svelte:head>

<div class="root-page">
	<img class="root-bg" src={VoidBackground} alt="" aria-hidden="true" draggable="false" />
	<p style="position: absolute; left: 50rem; top: 20rem; font-size: 2rem;">Здесь нечего нет</p>
	<a class="demo-link" href="/demo">demo-26</a>
</div>

<style>
	.root-page {
		--demo-link-size: 1rem;
		--demo-link-x: 50rem;
		--demo-link-y: 25rem;

		position: relative;
		min-height: 100dvh;
		isolation: isolate;
	}

	.root-bg {
		position: absolute;
		inset: 0;
		z-index: 0;
		width: 100%;
		height: 100%;
		object-fit: cover;
		pointer-events: none;
		user-select: none;
		image-rendering: pixelated;
	}

	.root-page p {
		position: relative;
		z-index: 1;
		margin: 1rem;
	}

	.demo-link {
		position: absolute;
		left: var(--demo-link-x);
		top: var(--demo-link-y);
		z-index: 1;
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
