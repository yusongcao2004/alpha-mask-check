"""Draw a white enamel mug and two cutouts of the same pixels."""

from pathlib import Path

from PIL import Image, ImageDraw


def main():
    here = Path(__file__).resolve().parent
    source = Image.new("RGB", (48, 32), "white")
    ink = ImageDraw.Draw(source)
    ink.line((7, 8, 27, 8), fill=(188, 195, 199))
    ink.line((7, 10, 7, 22), fill=(229, 233, 235))
    ink.line((27, 10, 27, 22), fill=(216, 222, 225))
    ink.line((8, 24, 26, 24), fill=(203, 210, 214))
    ink.line((29, 19, 35, 19), fill=(222, 227, 230))
    source.save(here / "source.png")

    reference = Image.new("L", source.size, 0)
    shape = ImageDraw.Draw(reference)
    # Mug body and stepped foot.
    shape.rectangle((6, 7, 28, 22), fill=255)
    shape.rectangle((7, 23, 27, 24), fill=255)
    shape.rectangle((9, 25, 25, 25), fill=255)
    # A thin handle with a partially covered outer column.
    shape.rectangle((29, 10, 37, 11), fill=255)
    shape.rectangle((29, 19, 37, 20), fill=255)
    shape.rectangle((37, 11, 38, 19), fill=255)
    shape.rectangle((39, 12, 39, 18), fill=96)
    reference.save(here / "reference.png")

    clipped = reference.copy()
    ImageDraw.Draw(clipped).rectangle((37, 13, 39, 17), fill=0)
    for filename, mask in (("good.png", reference), ("clipped.png", clipped)):
        cutout = source.copy()
        cutout.putalpha(mask)
        cutout.save(here / filename)


if __name__ == "__main__":
    main()
