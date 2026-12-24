"""Makes the icon of the program from the sign in painting.py: window/icon.png, and icon.ico for the executable. Needs rsvg-convert (or another converter
of SVG) and Pillow; the files are a part of the project, so this is needed only after a change of the sign.

    python build_icon.py
"""
import io
import pathlib
import subprocess

from PIL import Image

from commensurable.painting import Sheet, paint_logo

FOLDER = pathlib.Path(__file__).resolve().parent / "commensurable" / "window"


def picture(size):
    sheet = Sheet(size, size)
    paint_logo(sheet, size)
    done = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=sheet.svg().encode(), capture_output=True, check=True)
    return Image.open(io.BytesIO(done.stdout)).convert("RGBA")


if __name__ == "__main__":
    picture(64).save(FOLDER / "icon.png")
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    largest = picture(256)
    largest.save(FOLDER / "icon.ico", sizes=[(n, n) for n in sizes], append_images=[picture(n) for n in sizes[:-1]])
    print("icon.png and icon.ico are written")
