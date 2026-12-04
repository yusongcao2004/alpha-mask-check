"""Compare retained RGB values and, when supplied, reference alpha values."""

import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw


def load_png(path, mode):
    with path.open("rb") as stream:
        # Pillow can decode 16-bit RGB PNGs into 8-bit RGB. Reject that loss.
        header = stream.read(25)
        stream.seek(0)
        try:
            with Image.open(stream, formats=("PNG",)) as image:
                if (image.mode != mode
                        or header[24:25] != b"\x08" or image.is_animated):
                    raise ValueError(f"{path}: expected a single 8-bit {mode} PNG")
                image.verify()
            # Pillow's PNG verifier stops just after the IEND length and type.
            stream.seek(-8, 1)
            if stream.read(12) != b"\0\0\0\0IEND\xae\x42\x60\x82":
                raise ValueError(f"{path}: invalid PNG end chunk")
            stream.seek(0)
            with Image.open(stream, formats=("PNG",)) as image:
                return image.copy()
        except (SyntaxError, EOFError) as exc:
            raise ValueError(f"{path}: invalid PNG ({exc})") from exc


def compare(source, cutout, reference, check_corners):
    if source.size != cutout.size or (reference and reference.size != source.size):
        raise ValueError("all input images must have identical dimensions")

    original = source.load()
    candidate = cutout.load()
    ideal = reference.load() if reference is not None else None
    width, height = source.size
    visible = changed_rgb = lower_alpha = higher_alpha = 0
    for y in range(height):
        for x in range(width):
            pixel = candidate[x, y]
            alpha = pixel[3]
            if alpha > 0:
                visible += 1
                changed_rgb += pixel[:3] != original[x, y]
            if ideal is not None:
                lower_alpha += alpha < ideal[x, y]
                higher_alpha += alpha > ideal[x, y]

    nontransparent_corners = None
    if check_corners:
        corners = {(x, y) for x in (0, width - 1) for y in (0, height - 1)}
        nontransparent_corners = sum(candidate[p][3] > 0 for p in corners)
    return {
        "visible_pixels": visible,
        "changed_rgb_pixels": changed_rgb,
        "alpha_vs_reference": (
            {"lower_pixels": lower_alpha, "higher_pixels": higher_alpha}
            if reference is not None else None
        ),
        "nontransparent_corners": nontransparent_corners,
    }


def edge_preview(source, cutout, reference, box):
    left, top, right, bottom = box
    if not (0 <= left < right <= source.width and 0 <= top < bottom <= source.height):
        raise ValueError("the crop must lie inside the image and have positive area")
    width, height = right - left, bottom - top
    preview_size = ((2 * width + 1) * 8, height * 8)
    if (Image.MAX_IMAGE_PIXELS is not None
            and preview_size[0] * preview_size[1] > 2 * Image.MAX_IMAGE_PIXELS):
        raise ValueError("the enlarged preview exceeds Pillow's image limit; choose a smaller crop")

    before = source.crop(box)
    before.putalpha(reference.crop(box) if reference is not None else 255)
    after = cutout.crop(box)

    board = Image.new("RGB", before.size, (68, 68, 68))
    draw = ImageDraw.Draw(board)
    for y in range(0, height, 4):
        for x in range(0, width, 4):
            if (x // 4 + y // 4) % 2:
                draw.rectangle((x, y, x + 3, y + 3), fill=(112, 112, 112))
    strip = Image.new("RGB", (2 * width + 1, height), (24, 24, 24))
    for offset, layer in ((0, before), (width + 1, after)):
        panel = board.copy()
        panel.paste(layer, mask=layer.getchannel("A"))
        strip.paste(panel, (offset, 0))
    return strip.resize(preview_size, Image.Resampling.NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original RGB PNG")
    parser.add_argument("cutout", type=Path, help="candidate RGBA PNG")
    parser.add_argument("--reference", type=Path, help="expected alpha as a grayscale PNG")
    parser.add_argument("--check-corners", action="store_true",
                        help="also require each corner to be fully transparent")
    parser.add_argument("--preview", type=Path, help="write the enlarged edge to a new PNG")
    parser.add_argument("--crop", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="preview rectangle in source pixels (right and bottom excluded)")
    args = parser.parse_args()
    if (args.preview is None) != (args.crop is None):
        parser.error("--preview and --crop must be used together")

    try:
        source = load_png(args.source, "RGB")
        cutout = load_png(args.cutout, "RGBA")
        reference = load_png(args.reference, "L") if args.reference else None
        report = compare(source, cutout, reference, args.check_corners)
        if args.preview:
            preview = edge_preview(source, cutout, reference, args.crop)
            stream = args.preview.open("xb")
            try:
                with stream:
                    preview.save(stream, format="PNG")
            except BaseException:
                args.preview.unlink(missing_ok=True)
                raise
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")

    print(json.dumps(report, indent=2))
    counts = report["alpha_vs_reference"] or {}
    return int(bool(report["changed_rgb_pixels"] or any(counts.values())
                    or report["nontransparent_corners"]))


if __name__ == "__main__":
    try:
        if sys.stdout is None:
            raise OSError("standard output is closed")
        # Closing stdout here makes buffered write failures part of the CLI result.
        with sys.stdout:
            status = main()
    except OSError as exc:
        print(f"{Path(sys.argv[0]).name}: {exc}", file=sys.stderr)
        status = 2
    raise SystemExit(status)
