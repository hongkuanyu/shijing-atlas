"""可交互词云布局与 PNG 导出服务。"""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from wordcloud import WordCloud

from modules.config import CATEGORY_COLORS, FONT_DIR, PAPER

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