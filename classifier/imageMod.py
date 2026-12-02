import time
from pathlib import Path

from PIL import Image


PIC_DIR = Path(__file__).with_name("Pic")


def rotate(img_path):
    with Image.open(img_path) as image:
        return image.rotate(-90, expand=True)


def crop(img):
    cropped_dir = PIC_DIR / "Cropped"
    cropped_dir.mkdir(parents=True, exist_ok=True)
    final_path = cropped_dir / f"{time.time()}.png"
    img.crop((40, 320, 480, 640)).save(final_path)
    return final_path
