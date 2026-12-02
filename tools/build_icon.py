"""Build the transparent launcher portrait and Windows icon."""

from collections import deque
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SOURCE = ASSETS / "orion-face-source.png"
FACE = ASSETS / "orion-face.png"
ICON = ASSETS / "mod.ico"


def is_background(pixel: tuple[int, int, int, int]) -> bool:
    red, green, blue, alpha = pixel
    return (
        alpha > 0
        and min(red, green, blue) >= 170
        and max(red, green, blue) - min(red, green, blue) <= 65
        and max(abs(red - 250), abs(green - 250), abs(blue - 250)) <= 130
    )


def remove_connected_background(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    width, height = rgba.size
    pixels = rgba.load()
    background = bytearray(width * height)
    queue = deque()

    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:
        x, y = queue.popleft()
        index = y * width + x
        if background[index] or not is_background(pixels[x, y]):
            continue
        background[index] = 1
        for delta_y in (-1, 0, 1):
            for delta_x in (-1, 0, 1):
                next_x, next_y = x + delta_x, y + delta_y
                if 0 <= next_x < width and 0 <= next_y < height:
                    queue.append((next_x, next_y))

    fringe = bytearray(background)
    for y in range(height):
        for x in range(width):
            if not background[y * width + x]:
                continue
            for delta_y in (-1, 0, 1):
                for delta_x in (-1, 0, 1):
                    next_x, next_y = x + delta_x, y + delta_y
                    if not (0 <= next_x < width and 0 <= next_y < height):
                        continue
                    red, green, blue, alpha = pixels[next_x, next_y]
                    if (
                        alpha > 0
                        and min(red, green, blue) >= 135
                        and max(red, green, blue) - min(red, green, blue) <= 90
                    ):
                        fringe[next_y * width + next_x] = 1

    output = Image.new("RGBA", rgba.size)
    result = output.load()
    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pixels[x, y]
            result[x, y] = (0, 0, 0, 0) if fringe[y * width + x] else (red, green, blue, alpha)

    bounds = output.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("The portrait background removal left no visible image.")
    return output.crop(bounds)


def build() -> None:
    with Image.open(SOURCE) as source:
        face = remove_connected_background(source)

    fitted = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    scale = min(240 / face.width, 240 / face.height)
    face = face.resize(
        (round(face.width * scale), round(face.height * scale)),
        Image.Resampling.NEAREST,
    )
    fitted.alpha_composite(face, ((256 - face.width) // 2, (256 - face.height) // 2))
    fitted.resize((64, 64), Image.Resampling.LANCZOS).save(FACE, optimize=True)
    fitted.save(
        ICON,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


if __name__ == "__main__":
    build()
