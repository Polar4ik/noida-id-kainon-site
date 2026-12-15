import pathlib
from config import IMAGE_NAME_FILTER

IMAGE_PATH = pathlib.Path('C:/Users/Polar4ik/Pictures/rissenki')
BLACK_LIST = ['_desk']

def get_images_path_array() -> list[pathlib.Path]:
    images_path_array: list[pathlib.Path] = []
    for img in IMAGE_PATH.glob('*.png'):
        if any(name in img.stem for name in BLACK_LIST):
            continue
        if IMAGE_NAME_FILTER and any(name in img.stem for name in IMAGE_NAME_FILTER):
            continue
        images_path_array.append(img)

    return images_path_array
