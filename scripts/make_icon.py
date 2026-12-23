# -*- coding: utf-8 -*-
"""
从用户提供的原始图标图片生成 Android 各密度 PNG。

源图：西班牙语学习_App_图标（扁平化风格，简洁极简设计）.jpg
处理：
  1. 自动定位图中的红色圆角方块（图标本体），裁掉周围留白
  2. 生成标准 Android 启动图标（各密度方形 PNG，圆角透明）
  3. 额外生成自适应图标前景（108dp 画布 + 72dp 安全区居中）

用法：
  python3 scripts/make_icon.py                      # 用默认源图
  python3 scripts/make_icon.py --src <图片路径>     # 指定源图
"""

import argparse
import pathlib

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

# 仓库内自带的图标源文件（保证构建可复现，不依赖 ~/Downloads）
DEFAULT_SRC = str(HERE.parent / "assets_src" / "app_icon.jpg")


def locate_icon(im):
    """在图片中定位红色圆角方块（图标本体），返回裁剪框 (left, top, right, bottom)。"""
    a = np.array(im.convert("RGB")).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (r > 170) & (g < 110) & (b < 110)
    if not red.any():
        raise SystemExit("未在图中找到红色方块")
    rows = np.where(red.sum(axis=1) > 50)[0]
    cols = np.where(red.sum(axis=0) > 50)[0]
    top, bottom = int(rows.min()), int(rows.max())
    left, right = int(cols.min()), int(cols.max())
    # 向外扩 2px，避免边缘抗锯齿被裁掉
    return (max(0, left - 2), max(0, top - 2),
            min(im.width, right + 3), min(im.height, bottom + 3))


def rounded_mask(size, radius_ratio=0.185):
    """圆角矩形遮罩（与原图圆角比例一致）。"""
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    r = int(size * radius_ratio)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
    return m


def generate(src_path, radius=0.185, out_root=None):
    """从源图生成图标，返回裁剪后的图标 Image。

    out_root: 图标输出根目录（含 res/mipmap-*/），默认仓库根目录。
    """
    base = pathlib.Path(out_root) if out_root else ROOT
    im = Image.open(src_path).convert("RGB")
    box = locate_icon(im)
    icon = im.crop(box)
    print(f"源图 {im.size} → 图标 {icon.size}")

    for folder, size in [("mipmap-mdpi", 48), ("mipmap-hdpi", 72),
                         ("mipmap-xhdpi", 96), ("mipmap-xxhdpi", 144),
                         ("mipmap-xxxhdpi", 192)]:
        out = base / "res" / folder / "ic_launcher.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        scaled = icon.resize((size, size), Image.LANCZOS).convert("RGBA")
        scaled.putalpha(rounded_mask(size, radius))
        scaled.save(out, "PNG", optimize=True)

    # 自适应图标前景（108dp 画布，内容占 72dp 安全区）
    for folder, size in [("mipmap-mdpi", 108), ("mipmap-hdpi", 162),
                         ("mipmap-xhdpi", 216), ("mipmap-xxhdpi", 324),
                         ("mipmap-xxxhdpi", 432)]:
        out = base / "res" / folder / "ic_launcher_fg.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        inner = int(size * 0.72)
        fg = icon.resize((inner, inner), Image.LANCZOS).convert("RGBA")
        fg.putalpha(rounded_mask(inner, radius))
        canvas.paste(fg, ((size - inner) // 2, (size - inner) // 2), fg)
        canvas.save(out, "PNG", optimize=True)

    preview = HERE / "_icon_preview.png"
    icon.resize((192, 192), Image.LANCZOS).save(preview, "PNG")
    print(f"预览：{preview}")
    return icon


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC, help="源图路径")
    ap.add_argument("--radius", type=float, default=0.185, help="圆角比例")
    args = ap.parse_args()

    src = pathlib.Path(args.src)
    if not src.exists():
        raise SystemExit(f"源图不存在：{src}\n"
                         f"请把图标源图放到该路径，或用 --src 指定")
    generate(str(src), args.radius)


if __name__ == "__main__":
    main()
