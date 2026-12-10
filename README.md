# alpha-mask-check

English · [简体中文](README.zh-CN.md) · [Deutsch](README.de.md)

I use this script to check a cutout against its original image. I drew a white mug on a white background to show how a cutout can keep every visible pixel's color and still lose part of its handle.

## Run the examples

I run these commands from the repository root with Pillow installed in the Python environment that `python3` selects. I tested Python 3.9 with Pillow 11.3 and Python 3.11 with Pillow 12.2.

```sh
python3 compare.py fixtures/source.png fixtures/good.png --reference fixtures/reference.png --check-corners
```

The JSON report counts 486 visible pixels. Their RGB values all match, every alpha value matches the reference, and all four corners are transparent. The command exits with status 0.

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png --reference fixtures/reference.png --check-corners --preview my-edge.png --crop 31 7 44 24
```

This example deliberately exits with status 1. The cutout retains 471 visible pixels with matching colors. Its alpha is too low at 15 pixels. I use a fresh output filename for each preview. I measure crop coordinates from the top left and exclude the right and bottom bounds. If the enlarged preview exceeds Pillow's image size limit, I choose a smaller crop.

![Reference handle on the left and a gap in the cutout handle on the right](edge-preview.png)

I used the same checkerboard and eightfold enlargement in both panels. The missing patch is three pixels wide and five pixels tall in the input.

## Check other cutouts

I start with aligned, single-frame, 8-bit PNGs of the same size. The first file holds RGB values and the second holds RGB with straight alpha. I use the same color encoding in both files. The script compares the stored channel values directly.

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png
```

This also prints a JSON report. It exits with status 0 because the RGB values match wherever the cutout's alpha is above zero, including partly transparent pixels. RGB under fully transparent pixels is ignored. Without a reference, even a fully erased cutout can pass. In that case `alpha_vs_reference` is `null`, and the left panel of a preview shows the original crop.

I add `--reference` with a grayscale mask when I know the intended opacity. Each pixel counts once if its alpha is too low or too high, even if it differs by just one level. I add `--check-corners` when every corner should be transparent. A failed comparison exits with status 1. An invalid argument or a file error exits with status 2.

## Reproduce the examples

I redraw the four fixture PNGs and run the offline tests with these commands. The tests check the reports against `expected.json` and the preview against the image above.

```sh
python3 fixtures/make.py
python3 tests/smoke.py -v
```
