from pathlib import Path
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "og-source.png"
DESTINATION = ROOT / "assets" / "og.png"
TARGET_SIZE = (1200, 630)


with Image.open(SOURCE) as image:
    image = image.convert("RGB")
    source_ratio = image.width / image.height
    target_ratio = TARGET_SIZE[0] / TARGET_SIZE[1]

    if source_ratio > target_ratio:
        crop_width = round(image.height * target_ratio)
        left = (image.width - crop_width) // 2
        box = (left, 0, left + crop_width, image.height)
    else:
        crop_height = round(image.width / target_ratio)
        top = (image.height - crop_height) // 2
        box = (0, top, image.width, top + crop_height)

    image = image.crop(box).resize(TARGET_SIZE, Image.Resampling.LANCZOS)
    image.save(DESTINATION, "PNG", optimize=True)

with Image.open(DESTINATION) as result:
    if result.size != TARGET_SIZE or result.format != "PNG":
        raise RuntimeError("Open Graph image validation failed")

print(f"Created {DESTINATION} at {TARGET_SIZE[0]}x{TARGET_SIZE[1]}")
