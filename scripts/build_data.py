"""Build the artwork dataset + optimized assets for the year-in-review site.

Reads PNGs from the artist's folder, parses names of the form
    title-words-DD-MM-YY.png
copies/generates web assets into static/art, packs a collage layout and
writes src/lib/data/artworks.json.

Run from the project root:  uv run scripts/build_data.py
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from hashlib import md5
from pathlib import Path

from PIL import Image

from origin_sizes import OriginIndex, resolve_canvas_size

# ----------------------------------------------------------------------------
# config
# ----------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = Path(os.environ.get("ART_SOURCE_DIR") or "C:/Users/Polar4ik/Pictures/rissenki")
ORIGIN_DIR = SOURCE_DIR / "origin"

STATIC_DIR = PROJECT_ROOT / "static"
ART_DIR = STATIC_DIR / "art"
THUMB_DIR = ART_DIR / "thumb"
FULL_DIR = ART_DIR / "full"
DATA_FILE = PROJECT_ROOT / "src" / "lib" / "data" / "artworks.json"

# Canvas curation from ex/risccanvi/imageloader.py + config.py
CANVAS_BLACKLIST = [
	"_desk",
	"валентинонь-сёрмамась-13-02-26",
	"elo-15-09-26",
]

# Statistics/colour curation from ex/tuskarisk/tussariska.py
STATS_BLACKLIST = [
	"_desk",
	"валентинонь-сёрмамась-13-02-26",
	"elo-15-09-26",
]

THUMB_MAX = 560
FULL_MAX = 1800

# collage packing
CANVAS_W = 2400
GAP = 18
LABEL_H = 36
DISPLAY_MAX = 300  # longest side of an image on the collage

DATE_RE = re.compile(r"(\d{1,2})[.\-](\d{1,2})[.\-](\d{2,4})")
SHORT_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})$")


# ----------------------------------------------------------------------------
# name parsing
# ----------------------------------------------------------------------------


def is_canvas_blacklisted(stem: str) -> bool:
	return any(token in stem for token in CANVAS_BLACKLIST)


def is_stats_blacklisted(name: str) -> bool:
	return any(token in name for token in STATS_BLACKLIST)


def parse_name(stem: str) -> dict:
	"""Turn a filename stem into title/date metadata."""
	work = stem

	# strip decorative suffixes that can appear before/after the date
	variant = None
	if "_alt" in work:
		work = work.replace("_alt", "")
		variant = "alt"
	trailing = re.search(r"_([01])$", work)
	if trailing:
		variant = variant or trailing.group(1)
		work = work[: trailing.start()]
	if work.endswith("_desk"):
		work = work[: -len("_desk")]

	# pull out (v2) / (цветпалитра) style markers
	marker_match = re.search(r"\((v\d+|цветпалитра)\)", work, flags=re.IGNORECASE)
	if marker_match:
		variant = marker_match.group(1).lower()
		work = work[: marker_match.start()] + work[marker_match.end() :]

	parsed_date: date | None = None

	# full dates: DD-MM-YY. Scan every position so overlapping candidates like
	# "---2-20-03-26" resolve to the rightmost valid date (20-03-26).
	valid_dates = []
	for i in range(len(work)):
		# don't start in the middle of a number (e.g. "25-05-26" -> "5-05-26")
		if i > 0 and work[i - 1].isdigit():
			continue
		m = DATE_RE.match(work, i)
		if not m:
			continue
		# and don't end in the middle of a number
		if m.end() < len(work) and work[m.end()].isdigit():
			continue
		day, month, year = (int(x) for x in m.groups())
		if year < 100:
			year += 2000
		if 1 <= day <= 31 and 1 <= month <= 12:
			try:
				valid_dates.append((m, date(year, month, day)))
			except ValueError:
				pass
	if valid_dates:
		m, parsed_date = max(valid_dates, key=lambda item: (item[0].end(), -item[0].start()))
		work = work[: m.start()] + work[m.end() :]

	# short dates: DD.MM (no year)
	if parsed_date is None:
		m = SHORT_DATE_RE.search(work)
		if m:
			day, month = int(m.group(1)), int(m.group(2))
			if 1 <= day <= 31 and 1 <= month <= 12:
				try:
					parsed_date = date(2026, month, day)
				except ValueError:
					parsed_date = None
				if parsed_date:
					work = work[: m.start()] + work[m.end() :]

	# what's left is the title slug
	title_raw = work.strip("-_ .")
	title_raw = re.sub(r"[-_]{2,}", "-", title_raw)
	title_raw = re.sub(r"[-_]+$", "", title_raw)
	title_raw = re.sub(r"^[-_]+", "", title_raw)

	title = title_raw.replace("-", " ").replace("_", " ").strip()
	title = re.sub(r"\s{2,}", " ", title)
	title = re.sub(r"^[.,;:!?]+|[.,;:!?]+$", "", title).strip()

	words = [w.strip("()[]{}.,;:!?…").lower() for w in title.split()]
	words = [w for w in words if w]

	if title:
		title = title[0].upper() + title[1:]

	slug = re.sub(r"[^a-z0-9]+", "-", title_raw.lower()).strip("-")

	return {
		"title": title,
		"slug": slug,
		"words": words,
		"date": parsed_date.isoformat() if parsed_date else None,
		"year": parsed_date.year if parsed_date else None,
		"month": parsed_date.month if parsed_date else None,
		"day": parsed_date.day if parsed_date else None,
		"weekday": parsed_date.weekday() if parsed_date else None,
		"variant": variant,
	}


# ----------------------------------------------------------------------------
# colours
# ----------------------------------------------------------------------------


def rgb_to_hex(rgb) -> str:
	r, g, b = (int(c) for c in rgb)
	return f"#{r:02x}{g:02x}{b:02x}"


def average_color(img: Image.Image) -> list[int]:
	small = img.convert("RGB").resize((1, 1), Image.BOX)
	return list(small.getpixel((0, 0)))


def dominant_palette(img: Image.Image, n: int = 6) -> list[list[int]]:
	small = img.convert("RGB")
	small.thumbnail((140, 140), Image.NEAREST)
	q = small.quantize(colors=n, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
	pal = q.getpalette() or []
	counts = q.getcolors() or []
	freq: dict[int, int] = {}
	for cnt, idx in counts:
		freq[idx] = freq.get(idx, 0) + cnt
	ordered = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
	out = []
	for idx, _ in ordered[:n]:
		base = idx * 3
		if base + 2 < len(pal):
			out.append([pal[base], pal[base + 1], pal[base + 2]])
	return out


def collect_colors(img: Image.Image) -> list[tuple[int, int, int]]:
	"""Same sampling as the artist's script: shrink by 6 with NEAREST, list unique colours."""
	small = img.convert("RGB")
	small = small.resize((max(1, small.width // 6), max(1, small.height // 6)), Image.NEAREST)
	colors_array = small.getcolors()
	if colors_array is None:
		colors_array = (
			small.quantize(256, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
			.convert("RGB")
			.getcolors(257)
		)
	return [tuple(color) for _, color in colors_array] if colors_array else []


# ----------------------------------------------------------------------------
# collage packing (skyline bottom-left)
# ----------------------------------------------------------------------------


def pack_size(items: list[dict]) -> tuple[dict[str, list[int]], int]:
	skyline: list[list] = [[0, 0, CANVAS_W]]  # [x, y, w]
	order = sorted(items, key=lambda it: (it["dh"] + LABEL_H, it["dw"]), reverse=True)
	positions: dict[str, list[int]] = {}

	for it in order:
		rw = it["dw"] + GAP
		rh = it["dh"] + LABEL_H + GAP
		best = None
		for i in range(len(skyline)):
			x = skyline[i][0]
			if x + rw > CANVAS_W:
				continue
			y = 0
			left = rw
			j = i
			while left > 0 and j < len(skyline):
				y = max(y, skyline[j][1])
				left -= skyline[j][2]
				j += 1
			if left > 0:
				continue
			if best is None or (y, x) < (best[1], best[0]):
				best = (x, y)
		if best is None:
			best = (0, max(seg[1] for seg in skyline))

		x, y = best
		positions[it["id"]] = [x, y]
		skyline = add_skyline(skyline, x, y + rh, rw)

	return positions, max(seg[1] for seg in skyline)


def pack_flow(items: list[dict], key) -> tuple[dict[str, list[int]], int]:
	"""Left-to-right, top-to-bottom flow that preserves the given order."""
	positions: dict[str, list[int]] = {}
	x = 0
	y = 0
	row_h = 0
	for it in sorted(items, key=key):
		w = it["dw"]
		h = it["dh"] + LABEL_H
		if x > 0 and x + w > CANVAS_W:
			x = 0
			y += row_h + GAP
			row_h = 0
		positions[it["id"]] = [x, y]
		x += w + GAP
		row_h = max(row_h, h)
	height = (y + row_h) if positions else 0
	return positions, height


def add_skyline(skyline: list[list], x: int, y: int, w: int) -> list[list]:
	x2 = x + w
	result: list[list] = []
	for sx, sy, sw in skyline:
		sx2 = sx + sw
		if sx2 <= x or sx >= x2:
			result.append([sx, sy, sw])
		else:
			if sx < x:
				result.append([sx, sy, x - sx])
			if sx2 > x2:
				result.append([x2, sy, sx2 - x2])
	result.append([x, y, w])
	result.sort(key=lambda s: s[0])
	merged: list[list] = []
	for seg in result:
		if merged and merged[-1][1] == seg[1] and merged[-1][0] + merged[-1][2] == seg[0]:
			merged[-1][2] += seg[2]
		else:
			merged.append(seg)
	return merged


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------


def refresh_origin_sizes() -> None:
	"""Patch only origW/origH in artworks.json, without touching web assets."""
	if not DATA_FILE.exists():
		raise SystemExit(f"dataset not found: {DATA_FILE}")
	payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
	origin_index = OriginIndex(ORIGIN_DIR)
	counts: dict[str, int] = {}
	for image in payload["images"]:
		png_path = SOURCE_DIR / f"{image['raw']}.png"
		(canvas_w, canvas_h), source = resolve_canvas_size(image["raw"], png_path, origin_index)
		if canvas_w and canvas_h:
			image["origW"] = canvas_w
			image["origH"] = canvas_h
			counts[source] = counts.get(source, 0) + 1
	DATA_FILE.write_text(
		json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
		encoding="utf-8",
	)
	print(f"updated canvas sizes for {sum(counts.values())}/{len(payload['images'])} images: {counts}")


def main() -> None:
	if "--sizes-only" in sys.argv:
		refresh_origin_sizes()
		return

	if not SOURCE_DIR.exists():
		print(f"source folder not found: {SOURCE_DIR}")
		print("skipping artwork data build; using existing dataset and static assets")
		return

	for d in (THUMB_DIR, FULL_DIR, DATA_FILE.parent):
		d.mkdir(parents=True, exist_ok=True)

	# remove stale assets from previous runs
	for d in (THUMB_DIR, FULL_DIR):
		for p in d.glob("*.png"):
			p.unlink()

	files = sorted(
		(p for p in SOURCE_DIR.glob("*.png") if not is_canvas_blacklisted(p.stem)),
		key=lambda p: p.name.lower(),
	)

	images: list[dict] = []
	color_counts: dict[str, dict] = {}
	skipped: list[str] = []
	origin_index = OriginIndex(ORIGIN_DIR)

	for index, path in enumerate(files):
		image_id = f"{index:04d}"
		try:
			img = Image.open(path)
			img.load()
		except Exception as exc:  # noqa: BLE001
			print(f"  ! skip {path.name}: {exc}")
			skipped.append(path.name)
			continue

		orig_w, orig_h = img.size
		(canvas_w, canvas_h), _canvas_source = resolve_canvas_size(
			path.stem, path, origin_index
		)
		meta = parse_name(path.stem)
		in_stats = not is_stats_blacklisted(path.name)

		# assets -----------------------------------------------------------------
		thumb = img.convert("RGB")
		thumb.thumbnail((THUMB_MAX, THUMB_MAX), Image.NEAREST)
		thumb_path = THUMB_DIR / f"{image_id}.png"
		thumb.save(thumb_path, optimize=True)
		thumb_version = md5(thumb_path.read_bytes()).hexdigest()[:8]

		full = img.convert("RGB")
		full.thumbnail((FULL_MAX, FULL_MAX), Image.NEAREST)
		full_path = FULL_DIR / f"{image_id}.png"
		full.save(full_path, optimize=True)
		full_version = md5(full_path.read_bytes()).hexdigest()[:8]

		# collage display size
		scale = min(DISPLAY_MAX / orig_w, DISPLAY_MAX / orig_h, 1.0)
		dw = max(1, round(orig_w * scale))
		dh = max(1, round(orig_h * scale))

		avg = average_color(img)
		palette = dominant_palette(img)

		# global colour table (statistics blacklist only)
		if in_stats:
			for color in collect_colors(img):
				key = md5(bytes(color)).hexdigest()
				entry = color_counts.get(key)
				if entry is None:
					color_counts[key] = {"rgb": list(color), "count": 1}
				else:
					entry["count"] += 1

		images.append(
			{
				"id": image_id,
				"title": meta["title"],
				"slug": meta["slug"],
				"raw": path.stem,
				"words": meta["words"],
				"date": meta["date"],
				"year": meta["year"],
				"month": meta["month"],
				"day": meta["day"],
				"weekday": meta["weekday"],
				"variant": meta["variant"],
				"inStats": in_stats,
				"thumb": f"/art/thumb/{image_id}.png?v={thumb_version}",
				"full": f"/art/full/{image_id}.png?v={full_version}",
				"w": orig_w,
				"h": orig_h,
				"origW": canvas_w,
				"origH": canvas_h,
				"dw": dw,
				"dh": dh,
				"x": 0,
				"y": 0,
				"avg": avg,
				"avgHex": rgb_to_hex(avg),
				"palette": palette,
			}
		)

		if (index + 1) % 40 == 0:
			print(f"  processed {index + 1}/{len(files)}")

	# clean + sort colours (appear in >= 2 paintings), like the artist's script
	stats_count = sum(1 for it in images if it["inStats"])
	clean = [v for v in color_counts.values() if v["count"] >= 2]
	clean.sort(key=lambda v: v["count"], reverse=True)

	total_colors = len(clean)
	clean = clean[:1600]

	# layouts: size (collage), date and name (ordered flow)
	size_pos, size_h = pack_size(images)
	date_pos, date_h = pack_flow(
		images, key=lambda it: (it["date"] or "9999-99-99", it["title"].lower())
	)
	name_pos, name_h = pack_flow(
		images, key=lambda it: (it["title"].lower() or "яяяя", it["date"] or "9999-99-99")
	)

	for it in images:
		xy = size_pos[it["id"]]
		it["x"], it["y"] = xy[0], xy[1]

	layouts = {
		"size": {"height": size_h, "positions": size_pos},
		"date": {"height": date_h, "positions": date_pos},
		"name": {"height": name_h, "positions": name_pos},
	}

	payload = {
		"generatedAt": date.today().isoformat(),
		"source": str(SOURCE_DIR),
		"count": len(images),
		"statsCount": stats_count,
		"skipped": skipped,
		"canvas": {"w": CANVAS_W, "h": size_h},
		"layouts": layouts,
		"images": images,
		"colors": [[*c["rgb"], c["count"]] for c in clean],
		"totalColors": total_colors,
		"totalRawColors": len(color_counts),
	}

	DATA_FILE.write_text(
		json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
		encoding="utf-8",
	)

	print("\n--- done ---")
	print(f"artworks : {len(images)} (canvas) / {stats_count} (stats)")
	print(f"colours  : {total_colors} (kept {len(clean)} of {len(color_counts)} raw)")
	print(f"canvas   : {CANVAS_W} x {size_h} (date {date_h}, name {name_h})")
	print(f"json     : {DATA_FILE} ({DATA_FILE.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
	main()
