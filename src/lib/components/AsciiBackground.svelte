<script lang="ts">
	import { onMount } from 'svelte';
	import { ARTIST_HANDLE, ARTIST_NAME } from '#lib/site';

	interface Props {
		bottom?: string;
	}

	let { bottom = ARTIST_HANDLE }: Props = $props();

	const COLOR_LIST = [
		'#2e222f',
		'#3e3546',
		'#625565',
		'#966c6c',
		'#ab947a',
		'#694f62',
		'#7f708a',
		'#9babb2',
		'#c7dcd0',
		'#ffffff',
		'#6e2727',
		'#b33831',
		'#ea4f36',
		'#f57d4a',
		'#ae2334',
		'#e83b3b',
		'#fb6b1d',
		'#f79617',
		'#f9c22b',
		'#7a3045',
		'#9e4539',
		'#cd683d',
		'#e6904e',
		'#fbb954',
		'#4c3e24',
		'#676633',
		'#a2a947',
		'#d5e04b',
		'#fbff86',
		'#165a4c',
		'#239063',
		'#1ebc73',
		'#91db69',
		'#cddf6c',
		'#313638',
		'#374e4a',
		'#547e64',
		'#92a984',
		'#b2ba90',
		'#0b5e65',
		'#0b8a8f',
		'#0eaf9b',
		'#30e1b9',
		'#8ff8e2',
		'#323353',
		'#484a77',
		'#4d65b4',
		'#4d9be6',
		'#8fd3ff',
		'#45293f',
		'#6b3e75',
		'#905ea9',
		'#a884f3',
		'#eaaded',
		'#753c54',
		'#a24b6f',
		'#cf657f',
		'#ed8099',
		'#831c5d',
		'#c32454',
		'#f04f78',
		'#f68181',
		'#fca790',
		'#fdcbb0'
	];

	const CHARS: string[] = [];
	for (let code = 33; code <= 126; code++) CHARS.push(String.fromCharCode(code));

	function luminance(hex: string): number {
		const n = parseInt(hex.slice(1), 16);
		return (0.2126 * ((n >> 16) & 255) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255;
	}

	const DIM_COLORS = COLOR_LIST.filter((c) => luminance(c) < 0.5);

	function pickColor(): string {
		const pool = Math.random() < 0.82 ? DIM_COLORS : COLOR_LIST;
		return pool[Math.floor(Math.random() * pool.length)];
	}

	const TITLE_TOP = ARTIST_NAME;
	const TITLE_BLUE = '#4d9be6';

	const LAYERS = 3;
	const MARGIN = 96;
	const PARALLAX = 34;

	let host: HTMLDivElement;

	onMount(() => {
		const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

		let w = 0;
		let h = 0;
		let dpr = 1;
		let canvases: HTMLCanvasElement[] = [];
		let resizeTimer = 0;
		let raf = 0;
		let running = false;

		let targetX = 0;
		let targetY = 0;
		let curX = 0;
		let curY = 0;

		type TitleLetter = { ch: string; rot: number; color?: string };
		let titlePlan: {
			top: TitleLetter[];
			bottom: TitleLetter[];
			nx: number;
			ny: number;
		} | null = null;

		function ensureTitlePlan() {
			if (titlePlan) return titlePlan;
			titlePlan = {
				top: [...TITLE_TOP].map((ch) => ({ ch, rot: (Math.random() - 0.5) * 0.5 })),
				bottom: [...bottom].map((ch) => ({
					ch,
					rot: (Math.random() - 0.5) * 0.5,
					color: COLOR_LIST[Math.floor(Math.random() * COLOR_LIST.length)]
				})),
				nx: 0.24 + Math.random() * 0.52,
				ny: 0.24 + Math.random() * 0.52
			};
			return titlePlan;
		}

		function paintLine(
			c: CanvasRenderingContext2D,
			letters: TitleLetter[],
			size: number,
			cx: number,
			cy: number,
			fixedColor: string | null,
			alpha: number
		) {
			c.save();
			c.textAlign = 'center';
			c.textBaseline = 'middle';
			c.font = `${size.toFixed(1)}px 'IBM Plex Mono', ui-monospace, monospace`;

			const advances = letters.map((l) => (l.ch === ' ' ? size * 0.6 : c.measureText(l.ch).width));
			const total = advances.reduce((sum, v) => sum + v, 0);
			let x = cx - total / 2;

			for (let k = 0; k < letters.length; k++) {
				const letter = letters[k];
				const w = advances[k];
				if (letter.ch !== ' ') {
					c.save();
					c.translate(x + w / 2, cy);
					c.rotate(letter.rot);
					c.globalAlpha = alpha;
					c.fillStyle = fixedColor ?? letter.color ?? '#ffffff';
					c.fillText(letter.ch, 0, 0);
					c.restore();
				}
				x += w;
			}
			c.restore();
		}

		function paintTitle(c: CanvasRenderingContext2D, lw: number, lh: number) {
			const plan = ensureTitlePlan();
			const topSize = Math.min(Math.max(lw * 0.036, 17), 53);
			const bottomSize = topSize * 0.74;
			const cx = plan.nx * lw;
			const cy = plan.ny * lh;

			paintLine(c, plan.top, topSize, cx, cy, TITLE_BLUE, 0.5);
			paintLine(c, plan.bottom, bottomSize, cx, cy + topSize * 1.05, null, 0.55);
		}

		function paintLayer(c: CanvasRenderingContext2D, lw: number, lh: number, i: number) {
			const depth = (i + 1) / LAYERS;
			c.setTransform(dpr, 0, 0, dpr, 0, 0);
			c.textAlign = 'center';
			c.textBaseline = 'middle';

			const base = 8 + Math.pow(depth, 1.7) * 40;
			const spacing = base * (1.9 - depth * 0.7);
			const layerAlpha = 0.15 + depth * 0.22;

			for (let y = -spacing; y < lh + spacing; y += spacing) {
				for (let x = -spacing; x < lw + spacing; x += spacing) {
					const size = base * (0.65 + Math.random() * 0.8);
					const jx = (Math.random() - 0.5) * spacing * 0.85;
					const jy = (Math.random() - 0.5) * spacing * 0.85;

					c.save();
					c.translate(x + jx, y + jy);
					c.rotate((Math.random() - 0.5) * 0.35);
					c.font = `${size.toFixed(1)}px 'IBM Plex Mono', ui-monospace, monospace`;
					c.globalAlpha = Math.min(0.85, layerAlpha * (0.6 + Math.random() * 0.8));
					c.fillStyle = pickColor();
					c.fillText(CHARS[Math.floor(Math.random() * CHARS.length)], 0, 0);
					c.restore();
				}
			}

			if (i === LAYERS - 1) paintTitle(c, lw, lh);
		}

		function buildLayers() {
			while (host.firstChild) host.removeChild(host.firstChild);
			canvases = [];

			const lw = w + MARGIN * 2;
			const lh = h + MARGIN * 2;

			for (let i = 0; i < LAYERS; i++) {
				const wrap = document.createElement('div');
				wrap.className = 'ascii-drift';
				wrap.style.left = -MARGIN + 'px';
				wrap.style.top = -MARGIN + 'px';
				wrap.style.width = lw + 'px';
				wrap.style.height = lh + 'px';
				if (!reduceMotion) {
					wrap.style.animationDuration = 26 - i * 5 + 's';
					wrap.style.animationDelay = -i * 7 + 's';
				} else {
					wrap.style.animation = 'none';
				}

				const cvs = document.createElement('canvas');
				cvs.className = 'ascii-layer';
				cvs.width = Math.ceil(lw * dpr);
				cvs.height = Math.ceil(lh * dpr);
				cvs.style.width = '100%';
				cvs.style.height = '100%';
				const c = cvs.getContext('2d');
				if (c) paintLayer(c, lw, lh, i);

				wrap.appendChild(cvs);
				host.appendChild(wrap);
				canvases.push(cvs);
			}
		}

		function updateParallax() {
			for (let i = 0; i < canvases.length; i++) {
				const depth = (i + 1) / LAYERS;
				canvases[i].style.transform = `translate3d(${curX * depth * PARALLAX}px, ${
					curY * depth * PARALLAX
				}px, 0)`;
			}
		}

		function ease() {
			const dx = targetX - curX;
			const dy = targetY - curY;
			if (Math.abs(dx) < 0.0015 && Math.abs(dy) < 0.0015) {
				curX = targetX;
				curY = targetY;
				updateParallax();
				running = false;
				return;
			}
			curX += dx * 0.12;
			curY += dy * 0.12;
			updateParallax();
			raf = requestAnimationFrame(ease);
		}

		function startEase() {
			if (running) return;
			running = true;
			raf = requestAnimationFrame(ease);
		}

		function resize() {
			const rect = host.getBoundingClientRect();
			const nw = Math.max(1, Math.round(rect.width));
			const nh = Math.max(1, Math.round(rect.height));
			if (nw === w && nh === h) return;

			w = nw;
			h = nh;

			let nd = Math.min(window.devicePixelRatio || 1, 1.5);
			if (w * h > 1_500_000) nd = Math.min(nd, 1);
			dpr = nd;

			buildLayers();
			updateParallax();
		}

		function onMove(e: PointerEvent) {
			targetX = (e.clientX / window.innerWidth) * 2 - 1;
			targetY = (e.clientY / window.innerHeight) * 2 - 1;
			if (!reduceMotion) startEase();
		}

		function onPointerLeave(e: PointerEvent) {
			if (e.relatedTarget) return;
			targetX = 0;
			targetY = 0;
			if (!reduceMotion) startEase();
		}

		resize();

		const ro = new ResizeObserver(() => {
			clearTimeout(resizeTimer);
			resizeTimer = window.setTimeout(resize, 120);
		});
		ro.observe(host);

		if (!reduceMotion) {
			window.addEventListener('pointermove', onMove, { passive: true });
			window.addEventListener('pointerout', onPointerLeave);
		}

		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(resizeTimer);
			ro.disconnect();
			window.removeEventListener('pointermove', onMove);
			window.removeEventListener('pointerout', onPointerLeave);
		};
	});
</script>

<div class="ascii-backdrop" bind:this={host} aria-hidden="true"></div>
<div class="ascii-shade"></div>

<style>
	.ascii-backdrop {
		position: fixed;
		inset: 0;
		z-index: 0;
		overflow: hidden;
		pointer-events: none;
		background: var(--color-ink);
	}

	.ascii-shade {
		position: fixed;
		inset: 0;
		z-index: 0;
		pointer-events: none;
		background:
			radial-gradient(
				135% 115% at 50% 38%,
				rgba(11, 11, 11, 0.14) 0%,
				rgba(11, 11, 11, 0.34) 62%,
				rgba(11, 11, 11, 0.66) 100%
			),
			linear-gradient(180deg, rgba(11, 11, 11, 0.24), rgba(11, 11, 11, 0.42));
	}

	:global(.ascii-drift) {
		position: absolute;
		will-change: transform;
		animation-name: ascii-drift;
		animation-timing-function: ease-in-out;
		animation-iteration-count: infinite;
		animation-direction: alternate;
	}

	:global(.ascii-layer) {
		display: block;
		will-change: transform;
	}

	@keyframes ascii-drift {
		from {
			transform: translate3d(-7px, -5px, 0);
		}
		to {
			transform: translate3d(6px, 4px, 0);
		}
	}
</style>
