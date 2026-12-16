"""Read original canvas sizes from .aseprite / .kra source files.

Falls back to detecting the pixel grid of the exported PNG when no
matching source file exists (e.g. 1536x768 exported at 600% -> 256x128).
"""

from __future__ import annotations

import difflib
import re
import struct
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops

ASEPRITE_MAGIC = 0xA5E0
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})[.\-](\d{1,2})[.\-](\d{2,4})(?!\d)")
NON_WORD_RE = re.compile(r"[^0-9a-zа-я]+", re.IGNORECASE)


def parse_aseprite_size(path: Path) -> tuple[int, int] | None:
	"""Canvas size from the 128-byte Aseprite file header."""
	try:
		with path.open("rb") as f:
			header = f.read(12)
	except OSError:
		return None
	if len(header) < 12:
		return None
	magic, _frames, width, height = struct.unpack("<HHHH", header[4:12])
	if magic != ASEPRITE_MAGIC or width <= 0 or height <= 0:
		return None
	return int(width), int(height)


def parse_kra_size(path: Path) -> tuple[int, int] | None:
	"""Canvas size from Krita's maindoc.xml (or mergedimage.png)."""
	try:
		with zipfile.ZipFile(path) as archive:
			names = set(archive.namelist())
			if "maindoc.xml" in names:
				root = ET.fromstring(archive.read("maindoc.xml"))
				for element in root.iter():
					if element.tag.rsplit("}", 1)[-1] == "IMAGE":
						width = int(element.attrib.get("width", 0))
						height = int(element.attrib.get("height", 0))
						if width > 0 and height > 0:
							return width, height
			if "mergedimage.png" in names:
				with archive.open("mergedimage.png") as stream:
					with Image.open(stream) as img:
						return img.size
	except (OSError, zipfile.BadZipFile, ET.ParseError, ValueError):
		return None
	return None


def parse_origin_size(path: Path) -> tuple[int, int] | None:
	suffix = path.suffix.lower()
	if suffix == ".aseprite":
		return parse_aseprite_size(path)
	if suffix == ".kra":
		return parse_kra_size(path)
	return None


def detect_pixel_scale(img: Image.Image, max_scale: int = 16) -> int:
	"""Largest integer N such that the image consists of N×N uniform blocks."""
	rgb = img.convert("RGB")
	width, height = rgb.size
	for scale in range(max_scale, 1, -1):
		if width % scale or height % scale:
			continue
		reduced = rgb.resize((width // scale, height // scale), Image.NEAREST)
		restored = reduced.resize((width, height), Image.NEAREST)
		if ImageChops.difference(restored, rgb).getbbox() is None:
			return scale
	return 1


def infer_canvas_size(png_path: Path) -> tuple[int, int] | None:
	"""Infer the original pixel-art canvas from the nearest-neighbour export."""
	try:
		with Image.open(png_path) as img:
			width, height = img.size
			scale = detect_pixel_scale(img)
	except OSError:
		return None
	return max(1, width // scale), max(1, height // scale)


def _dates(text: str) -> list[tuple[int, int, int]]:
	out: list[tuple[int, int, int]] = []
	for match in DATE_RE.finditer(text):
		day, month, year = (int(x) for x in match.groups())
		if year < 100:
			year += 2000
		if 1 <= day <= 31 and 1 <= month <= 12:
			out.append((year, month, day))
	return out


def _normalize(text: str) -> str:
	text = unicodedata.normalize("NFKC", text).casefold()
	text = text.replace("ё", "е").replace("…", ".")
	text = NON_WORD_RE.sub("-", text)
	return re.sub(r"-+", "-", text).strip("-")


class OriginIndex:
	def __init__(self, origin_dir: Path):
		self.origin_dir = origin_dir
		self.exact: dict[str, tuple[int, int]] = {}
		self.normalized: dict[str, tuple[int, int]] = {}
		self.by_date: dict[tuple[int, int, int], list[tuple[str, str, tuple[int, int]]]] = {}

		if not origin_dir.is_dir():
			return

		for path in sorted(origin_dir.iterdir()):
			if path.suffix.lower() not in (".aseprite", ".kra"):
				continue
			size = parse_origin_size(path)
			if size is None:
				continue
			stem = path.stem
			self.exact[stem] = size
			self.exact.setdefault(stem.casefold(), size)
			self.normalized.setdefault(_normalize(stem), size)
			for dt in _dates(stem):
				self.by_date.setdefault(dt, []).append(
					(path.name, _normalize(stem), size)
				)

	def lookup(self, raw_name: str) -> tuple[tuple[int, int], str] | None:
		if raw_name in self.exact:
			return self.exact[raw_name], "origin"
		folded = raw_name.casefold()
		if folded in self.exact:
			return self.exact[folded], "origin"
		norm = _normalize(raw_name)
		if norm in self.normalized:
			return self.normalized[norm], "origin"

		best_score: tuple[float, int] | None = None
		best_size: tuple[int, int] | None = None
		for dt in _dates(raw_name):
			for filename, origin_norm, size in self.by_date.get(dt, []):
				ratio = difflib.SequenceMatcher(None, norm, origin_norm).ratio()
				if ratio < 0.82:
					continue
				# prefer higher similarity, then a cleaner/simpler source name
				score = (ratio, -len(filename))
				if best_score is None or score > best_score:
					best_score = score
					best_size = size
		if best_size is not None:
			return best_size, "origin-fuzzy"
		return None


def resolve_canvas_size(
	raw_name: str,
	png_path: Path,
	index: OriginIndex,
) -> tuple[tuple[int, int], str]:
	hit = index.lookup(raw_name)
	if hit is not None:
		return hit
	inferred = infer_canvas_size(png_path)
	if inferred is not None:
		return inferred, "inferred"
	return (0, 0), "missing"
