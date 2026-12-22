import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';

const sourceDir = process.env.ART_SOURCE_DIR || 'C:/Users/Polar4ik/Pictures/rissenki';

if (process.env.SKIP_DATA_BUILD === '1') {
	console.log('[data] SKIP_DATA_BUILD=1 — пропускаю сборку данных');
	process.exit(0);
}

// На Vercel (и в любом окружении без локальных исходников) используем уже
// собранные static/art и src/lib/data/artworks.json.
if (!existsSync(sourceDir)) {
	console.log(`[data] исходники не найдены (${sourceDir}) — использую готовые данные`);
	process.exit(0);
}

const probe = spawnSync('uv', ['--version'], { stdio: 'ignore' });
if (probe.error || probe.status !== 0) {
	console.error('[data] uv не найден. Установи uv: https://docs.astral.sh/uv/');
	process.exit(1);
}

const result = spawnSync('uv', ['run', 'scripts/build_data.py'], {
	stdio: 'inherit',
	env: process.env
});

if (result.error) {
	console.error(`[data] не удалось запустить uv: ${result.error.message}`);
	process.exit(1);
}

process.exit(result.status ?? 1);
