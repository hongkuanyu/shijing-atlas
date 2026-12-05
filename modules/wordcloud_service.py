"""可交互词云布局与 PNG 导出服务。"""

from __future__ import annotations

import io
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter
from wordcloud import WordCloud

from modules.config import CATEGORY_COLORS, CINNABAR, FONT_DIR, PAPER

GENERAL_COLOR = "#8b8375"


def find_chinese_font() -> str | None:
    """优先使用项目内中文字体，其次使用常见系统中文字体。"""
    candidates = [
        FONT_DIR / "MaShanZheng-Regular.ttf",
        Path("C:/Windows/Fonts/STKAITI.TTF"),
        Path("C:/Windows/Fonts/NotoSerifSC-VF.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def word_color(word: str, category: str | None = None) -> str:
    """按意象类别返回稳定颜色；非意象词使用中性墨褐色。"""
    if category and category in CATEGORY_COLORS:
        return CATEGORY_COLORS[category]
    return GENERAL_COLOR


def build_wordcloud_layout(
    frequencies: dict[str, float],
    categories: dict[str, str],
    max_words: int = 70,
    width: int = 1000,
    height: int = 560,
) -> pd.DataFrame:
    """计算词云布局坐标，供 Plotly 文本散点实现悬停和点击。"""
    if not frequencies:
        return pd.DataFrame(columns=["word", "x", "y", "font_size", "orientation", "category", "color", "value"])
    cloud = WordCloud(
        width=width,
        height=height,
        background_color=None,
        mode="RGBA",
        font_path=find_chinese_font(),
        max_words=max(1, int(max_words)),
        prefer_horizontal=0.84,
        relative_scaling=0.36,
        random_state=42,
        margin=4,
    )
    cloud.generate_from_frequencies(frequencies)
    rows = []
    for item in cloud.layout_:
        word_info = item[0]
        word = str(word_info[0]) if isinstance(word_info, (tuple, list)) else str(word_info)
        font_size, position, orientation = item[1], item[2], item[3]
        rows.append(
            {
                "word": word,
                "raw_x": float(position[0]),
                "raw_y": float(position[1]),
                "font_size": float(font_size),
                "orientation": float(orientation or 0),
                "category": categories.get(word, "一般词语"),
                "color": word_color(word, categories.get(word)),
                "value": float(frequencies.get(word, 0)),
            }
        )
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    x_min, x_max = frame["raw_x"].min(), frame["raw_x"].max()
    y_min, y_max = frame["raw_y"].min(), frame["raw_y"].max()
    frame["x"] = 0.08 if x_max == x_min else 0.08 + (frame["raw_x"] - x_min) / (x_max - x_min) * 0.84
    frame["y"] = 0.08 if y_max == y_min else 0.08 + (frame["raw_y"] - y_min) / (y_max - y_min) * 0.84
    return frame.drop(columns=["raw_x", "raw_y"])


def build_radial_word_layout(
    frequencies: dict[str, float],
    categories: dict[str, str],
    max_words: int = 34,
) -> pd.DataFrame:
    """Create a controlled radial typographic layout without drawing a shape."""
    if not frequencies:
        return pd.DataFrame(columns=["word", "x", "y", "font_size", "orientation", "category", "color", "value"])

    ordered = sorted(frequencies.items(), key=lambda item: float(item[1]), reverse=True)[: max(1, int(max_words))]
    ring_specs = [
        (1, 0.0, -90.0, 54.0),
        (7, 0.20, -90.0, 38.0),
        (12, 0.33, -78.0, 28.0),
        (18, 0.46, -66.0, 21.0),
        (99, 0.58, -54.0, 17.0),
    ]
    rows = []
    cursor = 0
    for ring_index, (limit, radius, start_angle, base_size) in enumerate(ring_specs):
        count = min(limit, len(ordered) - cursor)
        if count <= 0:
            break
        for index in range(count):
            word, value = ordered[cursor]
            if radius == 0:
                x, y = 0.5, 0.5
                font_size = base_size
            else:
                angle = math.radians(start_angle + 360.0 * index / count)
                x = 0.5 + radius * math.cos(angle)
                y = 0.5 + radius * 0.93 * math.sin(angle)
                font_size = max(13.0, base_size - index * (0.8 if ring_index == 1 else 0.35))
            rows.append(
                {
                    "word": str(word),
                    "x": round(x, 5),
                    "y": round(y, 5),
                    "font_size": round(font_size, 2),
                    "orientation": 0.0,
                    "category": categories.get(str(word), "一般词语"),
                    "color": word_color(str(word), categories.get(str(word))),
                    "value": float(value),
                }
            )
            cursor += 1
        if cursor >= len(ordered):
            break
    return pd.DataFrame(rows)


def build_moon_cloud_layout(
    frequencies: dict[str, float],
    categories: dict[str, str],
    max_words: int = 55,
    size: int = 900,
) -> pd.DataFrame:
    """在圆形月面内计算稳定、无重叠的词位置，供前端星图使用。"""
    if not frequencies:
        return pd.DataFrame(columns=["word", "x", "y", "font_size", "orientation", "category", "color"])

    center = size // 2
    radius = int(size * 0.44)
    mask = Image.new("L", (size, size), 255)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((center - radius, center - radius, center + radius, center + radius), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(2))

    cloud = WordCloud(
        font_path=find_chinese_font(),
        mask=np.array(mask),
        mode="RGBA",
        background_color=None,
        max_words=max(1, int(max_words)),
        prefer_horizontal=0.82,
        relative_scaling=0.38,
        min_font_size=14,
        max_font_size=150,
        margin=9,
        random_state=21,
    ).generate_from_frequencies(frequencies)

    rows = []
    for item in cloud.layout_:
        word_info = item[0]
        word = str(word_info[0]) if isinstance(word_info, (tuple, list)) else str(word_info)
        font_size, position, orientation = item[1], item[2], item[3]
        rows.append(
            {
                "word": word,
                "raw_x": float(position[0]),
                "raw_y": float(position[1]),
                "font_size": float(font_size),
                "orientation": float(orientation or 0),
                "category": categories.get(word, "一般词语"),
                "color": word_color(word, categories.get(word)),
            }
        )
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["x"] = ((frame["raw_x"] - (center - radius)) / max(radius * 2, 1)).clip(0.01, 0.99)
    frame["y"] = ((frame["raw_y"] - (center - radius)) / max(radius * 2, 1)).clip(0.01, 0.99)
    return frame.drop(columns=["raw_x", "raw_y"])


def generate_wordcloud_png(
    frequencies: dict[str, float],
    categories: dict[str, str],
    max_words: int = 70,
    width: int = 1300,
    height: int = 560,
) -> bytes | None:
    """生成纸张背景的分类词云 PNG，颜色与页面交互词云一致。"""
    if not frequencies:
        return None

    def color_func(word, **_kwargs):
        return word_color(word, categories.get(word))

    cloud = WordCloud(
        width=width,
        height=height,
        background_color=PAPER,
        font_path=find_chinese_font(),
        max_words=max(1, int(max_words)),
        prefer_horizontal=0.84,
        relative_scaling=0.36,
        random_state=42,
        color_func=color_func,
        margin=5,
    ).generate_from_frequencies(frequencies)
    figure, axis = plt.subplots(figsize=(13, 5.6), dpi=160)
    figure.patch.set_facecolor(PAPER)
    axis.imshow(cloud, interpolation="bilinear")
    axis.axis("off")
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", facecolor=PAPER, pad_inches=0.05)
    plt.close(figure)
    return buffer.getvalue()

def generate_moon_wordcloud_png(
    frequencies: dict[str, float],
    categories: dict[str, str],
    selected_word: str | None = None,
    max_words: int = 55,
    size: int = 1100,
) -> bytes | None:
    """生成圆形“月相”词云：类别配色、选中词朱砂高亮、纸张渐变背景。"""
    if not frequencies:
        return None

    def moon_color(word: str, **_kwargs) -> str:
        if selected_word and word == selected_word:
            return CINNABAR
        return word_color(word, categories.get(word))

    center = size // 2
    radius = int(size * 0.45)
    mask = Image.new("L", (size, size), 255)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((center - radius, center - radius, center + radius, center + radius), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(2))

    cloud = WordCloud(
        font_path=find_chinese_font(),
        mask=np.array(mask),
        mode="RGBA",
        background_color=None,
        max_words=max(1, int(max_words)),
        prefer_horizontal=0.9,
        relative_scaling=0.38,
        min_font_size=11,
        max_font_size=150,
        margin=8,
        random_state=21,
        color_func=moon_color,
    ).generate_from_frequencies(frequencies)
    words_layer = cloud.to_image().convert("RGBA")

    background = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pixels = background.load()
    outer = (radius * 1.015) ** 2
    for y in range(size):
        for x in range(size):
            dx = x - center
            dy = y - center
            if dx * dx + dy * dy > outer:
                continue
            distance = min(1.0, ((dx / size) ** 2 + (dy / size) ** 2) * 2.6)
            red = int(248 + (232 - 248) * distance)
            green = int(242 + (220 - 242) * distance)
            blue = int(231 + (199 - 231) * distance)
            pixels[x, y] = (red, green, blue, 255)

    border = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    border_draw = ImageDraw.Draw(border)
    border_draw.ellipse(
        (center - radius, center - radius, center + radius, center + radius),
        outline=(164, 127, 73, 55),
        width=2,
    )

    result = Image.alpha_composite(background, words_layer)
    result = Image.alpha_composite(result, border)
    buffer = io.BytesIO()
    result.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
