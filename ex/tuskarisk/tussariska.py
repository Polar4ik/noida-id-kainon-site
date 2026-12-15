from PIL import Image
from pathlib import Path
from hashlib import md5
import matplotlib.pyplot as plt
import numpy as np
import colorsys
import math

IMAGES_PATH = Path("C:/Users/Polar4ik/Pictures/rissenki")
IMAGE_BLACK_LIST_NAME = ["_desk","шивалгома-10-06-26", "валентинонь-сёрмамась-13-02-26", "градиентне-06-02-26", "сёпомс-01-02-26", "---02-02-26", "alliengänger-03-02-26", "---04-02-26", "elo-15-09-26", "е-28-03-26.png", "вастонь-сиводи-13-03-26.png", "тюс-оду-12-06-26.png"]

colors_table = {}

def get_image_array() -> list[Path]:
    image_path_array: list[Path] = []
    for img in IMAGES_PATH.glob("*.png"):
        if not any(name in img.name for name in IMAGE_BLACK_LIST_NAME):
            image_path_array.append(img)

    return image_path_array

MAX_COLORS = 32

def get_image_colors(image_path: Path) -> list:
    img = Image.open(image_path).convert("RGB")
    img = img.resize((img.width // 6, img.height // 6), Image.NEAREST)
    img = img.quantize(MAX_COLORS, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    colors_array = img.convert("RGB").getcolors(MAX_COLORS + 1) or []
    return [color for _, color in colors_array]

def clean_by_paintings(data, min_paintings=2):
    return {h: v for h, v in data.items() if v["count"] >= min_paintings}

def hashing_color(colors: list) -> int:
    for color in colors:
        color_hex = md5(bytes(color)).hexdigest()
        if colors_table.get(color_hex) == None:
            colors_table[color_hex] = {"rgb": color, "count": 1}
        else:
            colors_table[color_hex]["count"] += 1


def _sorted_items(data, top=None):
    items = sorted(data.items(), key=lambda kv: kv[1]["count"], reverse=True)
    return items[:top] if top else items


def _n_paintings(data):
    return max(v["count"] for v in data.values())


def plot_hue_histogram(data, bins=72, sat_threshold=0.1, title=None):
    n = bins
    edges = np.linspace(0, 360, n + 1)
    widths = np.diff(edges)
    centers = (edges[:-1] + edges[1:]) / 2

    rgb_sum = np.zeros((n, 3))
    weight = np.zeros(n)
    achromatic = 0

    for h, v in data.items():
        r, g, b = [c / 255 for c in v["rgb"]]
        hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
        if ss < sat_threshold:
            achromatic += v["count"]
            continue
        idx = min(int(hh * n), n - 1)
        rgb_sum[idx] += np.array([r, g, b]) * v["count"]
        weight[idx] += v["count"]

    bar_colors = np.ones((n, 3))
    for i in range(n):
        bar_colors[i] = (rgb_sum[i] / weight[i]) if weight[i] > 0 else (0.93, 0.93, 0.93)

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.bar(centers, weight, width=widths, color=bar_colors,
           edgecolor="white", linewidth=0.3)
    ax.set_xlim(0, 360)
    ax.set_xticks(range(0, 361, 30))
    ax.set_xlabel("Hue (°)")
    ax.set_ylabel("суммарно «картин × цвет»")
    ax.set_title(title or f"Распределение по оттенкам, цвет бара = средний цвет "
                          f"(ахроматика: {achromatic})")
    plt.savefig("hue.png")

def plot_palette_grid(data, top=600, cols=30, title=None):
    items = _sorted_items(data)
    rows = math.ceil(len(items) / cols)
    grid = np.ones((rows, cols, 3))   # белый фон для пустых ячеек

    for i, (h, v) in enumerate(items):
        r, c = divmod(i, cols)
        grid[r, c] = np.array(v["rgb"]) / 255.0

    fig, ax = plt.subplots(figsize=(13, 13 * rows / cols))
    ax.imshow(grid, interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title or f"Палитра: {len(items)} из {len(data)} цветов (по числу картин)")
    fig.tight_layout()
    plt.savefig("grid.png")

def plot_top_bars_with_strip(data, top=40, title=None):
    items = _sorted_items(data)
    top_items = items[:top]
    vals = np.array([v["count"] for _, v in top_items])
    n_paint = _n_paintings(data)
    cols = np.array([v["rgb"] for _, v in top_items]) / 255.0

    fig, ax = plt.subplots(figsize=(10, 10))
    y = np.arange(len(top_items))
    ax.barh(y, vals, color=cols)

    ax.set_xlim(0, max(vals) * 1.05)

    labels = []
    for h, v in top_items:
        r, g, b = v["rgb"]
        hex_color = f"#{r:02x}{g:02x}{b:02x}"
        labels.append(f"{hex_color}")

    ax.set_yticks(y)
    ax.set_yticklabels(labels, family="monospace", fontsize=8)
    ax.invert_yaxis()

    ax.set_xlabel("в скольких картинах встречается")
    ax.set_title(title or f"Топ-{len(top_items)} из {len(items)} цветов")
    fig.subplots_adjust(left=0.15)
    plt.savefig("top_bars.png")


def _srgb_to_lab(rgb_01):
    mask = rgb_01 > 0.04045
    lin = np.where(mask, ((rgb_01 + 0.055) / 1.055) ** 2.4, rgb_01 / 12.92)
    M = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    d = 6 / 29
    f = lambda t: np.where(t > d**3, np.cbrt(t), t / (3 * d**2) + 4 / 29)
    fx, fy, fz = f(xyz[:, 0]), f(xyz[:, 1]), f(xyz[:, 2])
    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b = 200 * (fy - fz)
    return np.stack([L, a, b], axis=1)

def plot_color_map_ab(data, min_count=1, max_size=300, title=None):
    items = [(h, v) for h, v in data.items() if v["count"] >= min_count]
    if not items:
        raise ValueError(f"нет цветов с count >= {min_count}")

    rgb = np.array([v["rgb"] for _, v in items], dtype=float) / 255.0
    counts = np.array([v["count"] for _, v in items], dtype=float)
    lab = _srgb_to_lab(rgb)
    a, b = lab[:, 1], lab[:, 2]

    # размер ∝ count (площадь точки); sqrt для визуальной соразмерности
    sizes = max_size * (counts / counts.max())

    fig, ax = plt.subplots(figsize=(10, 10))
    ax.scatter(a, b, s=sizes, c=rgb, edgecolors="black",
               linewidths=0.4, alpha=0.85)

    ax.axhline(0, color="grey", lw=0.5, ls=":")
    ax.axvline(0, color="grey", lw=0.5, ls=":")
    ax.set_xlabel("a*   (− зелёный → + красный)")
    ax.set_ylabel("b*   (− синий → + жёлтый)")
    ax.set_aspect("equal")
    ax.set_title(title or f"Карта палитры в a*b* ({len(items)} цветов)")
    fig.tight_layout()
    plt.savefig("color_map_ab.png")

def plot_polar_color_wheel(data, min_count=1, title=None):
    items = [(h, v) for h, v in data.items() if v["count"] >= min_count]
    rgb = np.array([v["rgb"] for _, v in items], dtype=float) / 255.0
    counts = np.array([v["count"] for _, v in items], dtype=float)

    hls = np.array([colorsys.rgb_to_hls(*c) for c in rgb])
    H = hls[:, 0] * 2 * np.pi
    S = hls[:, 2]
    x, y = S * np.cos(H), S * np.sin(H)

    sizes = 20 + 250 * (counts / counts.max())
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.scatter(x, y, s=sizes, c=rgb, edgecolors="black",
               linewidths=0.3, alpha=0.85)

    theta = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(theta), np.sin(theta), "grey", lw=0.5, ls=":")

    for angle, label in [(0, "0° red"), (np.pi/3, "60° yellow"),
                         (2*np.pi/3, "120° green"), (np.pi, "180° cyan"),
                         (4*np.pi/3, "240° blue"), (5*np.pi/3, "300° magenta")]:
        ax.text(1.12 * np.cos(angle), 1.12 * np.sin(angle), label,
                ha="center", va="center", fontsize=9, color="0.4")

    ax.set_aspect("equal")
    ax.set_xlim(-1.35, 1.35); ax.set_ylim(-1.35, 1.35)
    ax.set_title(title or "Полярная карта: угол = hue, радиус = saturation")
    plt.savefig("polar_color_whell.png")


def main():
    imgs = get_image_array()
    for img in imgs:
        print(img.name)
        hashing_color(get_image_colors(img))

    print("--creating graph--")

    clean = clean_by_paintings(colors_table, 2)
    # plot_hue_histogram(clean)
    # plot_palette_grid(clean)
    # plot_top_bars_with_strip(clean, 50)
    # plot_color_map_ab(clean)
    # plot_polar_color_wheel(clean)

if __name__ == "__main__":
    main()

