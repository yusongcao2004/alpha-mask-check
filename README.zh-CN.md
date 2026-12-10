# alpha-mask-check

[English](README.md) · 简体中文 · [Deutsch](README.de.md)

我用这个脚本把抠图和原图对照检查。我画了一个白色背景上的白色杯子，用来说明一张抠图可以保留每个可见像素的颜色，却仍然丢掉一部分杯柄。

## 运行示例

我在仓库根目录运行这些命令，`python3` 所选的 Python 环境里装了 Pillow。我测试过 Python 3.9 配 Pillow 11.3，以及 Python 3.11 配 Pillow 12.2。

```sh
python3 compare.py fixtures/source.png fixtures/good.png --reference fixtures/reference.png --check-corners
```

JSON 报告统计出 486 个可见像素。它们的 RGB 值全部一致，每个 alpha 值都和参考一致，四个角都是透明的。命令以状态 0 退出。

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png --reference fixtures/reference.png --check-corners --preview my-edge.png --crop 31 7 44 24
```

这个示例故意以状态 1 退出。抠图保留了 471 个颜色一致的可见像素，有 15 个像素的 alpha 太低。每次生成预览我都用一个新的输出文件名。裁剪坐标从左上角量起，不包含右边界和下边界。如果放大后的预览超过 Pillow 的图像尺寸上限，我就选一个更小的裁剪区域。

![左侧是参考图的杯柄，右侧是抠图杯柄上的缺口](edge-preview.png)

两个面板我用的是同样的棋盘格和八倍放大。缺失的那块在输入图里宽 3 像素、高 5 像素。

## 检查其他抠图

我从对齐的、单帧、8 位、尺寸相同的 PNG 开始。第一个文件存 RGB 值，第二个存带 straight alpha 的 RGB。两个文件我用同一种颜色编码。脚本直接比较存储的通道值。

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png
```

这同样会打印一份 JSON 报告。它以状态 0 退出，因为在抠图 alpha 大于零的地方 RGB 值都一致，包括半透明像素。完全透明像素下的 RGB 会被忽略。没有参考图时，即使是被完全擦掉的抠图也能通过。这种情况下 `alpha_vs_reference` 为 `null`，预览的左侧面板显示原图的裁剪区域。

当我知道预期的不透明度时，就加上 `--reference` 和一张灰度遮罩。alpha 太低或太高的像素各计一次，哪怕只差一级。当每个角都应该透明时，我加上 `--check-corners`。比较失败时以状态 1 退出。参数无效或文件出错时以状态 2 退出。

## 复现示例

我用下面的命令重新绘制四张 fixture PNG 并运行离线测试。测试会把报告和 `expected.json` 对照，并把预览和上面的图片对照。

```sh
python3 fixtures/make.py
python3 tests/smoke.py -v
```
