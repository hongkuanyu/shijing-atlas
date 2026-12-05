"""基础词云图：使用教材第 7 章 WordCloud.generate() 与 to_file()。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wordcloud import WordCloud

from modules.basic_analysis import DEFAULT_FONT_PATH

PAPER = "#f4eddd"
WORD_COLORS = ("#9e3428", "#5f705c", "#a47f49", "#465d68", "#24231f")


def _poem_color(word: str, **_kwargs: Any) -> str:
    """让词云颜色稳定分布在朱砂、苔绿、赭金与黛蓝之间。"""
    index = sum(ord(character) for character in word) % len(WORD_COLORS)
    return WORD_COLORS[index]


def create_wordcloud(
    words: list[str],
    output_path: Path,
    *,
    font_path: Path = DEFAULT_FONT_PATH,
    width: int = 1500,
    height: int = 1200,
    max_words: int = 72,
) -> Path:
    """按教材流程生成并保存中文词云 PNG。"""
    if not words:
        raise ValueError("没有可生成词云的词语。")
    if not font_path.exists():
        raise FileNotFoundError(f"未找到中文字体：{font_path}")

    # 这是教材第 7 章词云实例的核心流程。
    cloud = WordCloud(
        font_path=str(font_path),
        width=width,
        height=height,
        background_color=PAPER,
        max_words=max_words,
        min_font_size=12,
        max_font_size=180,
        prefer_horizontal=0.88,
        relative_scaling=0.34,
        margin=10,
        random_state=42,
        color_func=_poem_color,
    )
    cloud.generate(" ".join(words))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cloud.to_file(str(output_path))
    return output_path

def create_wordcloud_from_frequencies(
    frequencies: dict[str, float],
    output_path: Path,
    *,
    font_path: Path = DEFAULT_FONT_PATH,
    width: int = 1500,
    height: int = 1200,
    max_words: int = 72,
) -> Path:
    """Generate a basic word cloud directly from a word-frequency dictionary."""
    if not frequencies:
        raise ValueError("没有可生成词云的词语。")
    if not font_path.exists():
        raise FileNotFoundError(f"未找到中文字体：{font_path}")

    cloud = WordCloud(
        font_path=str(font_path),
        width=width,
        height=height,
        background_color=PAPER,
        max_words=max_words,
        min_font_size=12,
        max_font_size=180,
        prefer_horizontal=0.88,
        relative_scaling=0.34,
        margin=10,
        random_state=42,
        color_func=_poem_color,
    )
    cloud.generate_from_frequencies({word: float(value) for word, value in frequencies.items()})
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cloud.to_file(str(output_path))
    return output_path
