import imageloader
from maxrects import MaxRects
from PIL import Image

CANVAS_W = 1500
CANVAS_H = 1100

def main():
    items = []
    for img_path in imageloader.get_images_path_array():
        img = Image.open(img_path)
        img = img.reduce(16)
        while img.width > 300:
            img = img.reduce(16)
        items.append(img)

    canvas = Image.new("RGB", (CANVAS_H, CANVAS_W), "white")
    pack = MaxRects(CANVAS_H, CANVAS_W)
    for img in items:
        r = pack.insert(img.width, img.height)
        print(r)
        if r is not None:
            x = r.x
            y = r.y
            canvas.paste(img, (x, y))
        
    canvas.save("out.png")

if __name__ == "__main__":
    main()
