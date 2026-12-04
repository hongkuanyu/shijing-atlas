"""课堂标准版词云：jieba 分词 + WordCloud.generate + matplotlib。负责人：衡泽文。"""

from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from wordcloud import WordCloud

from modules.config import CATEGORY_COLORS, PAPER
from modules.wordcloud_service import find_chinese_font

GENERAL_COLOR = "#8b8375"


def build_classic_wordcloud_png(
    stats: pd.DataFrame,
    categories: dict[str, str],
    measure: str = "poem",
    selected_word: str | None = None,
    max_words: int = 55,
    width: int = 1300,
    height: int = 560,
) -> bytes | None:
    """用 WordCloud.generate() 生成词云 PNG。

    为了保持词云与当前统计口径一致，先把当前词频值归一化为相对重复次数，
    再交给 WordCloud.generate() 计算字号。这仍然是课堂常见的
    jieba 分词 + WordCloud.generate + matplotlib 保存图片流程。
    """
    if stats.empty:
        return None
    value_column = {"count": "count", "poem": "poem_count", "per1000": "per_1000"}.get(measure, "count")
    data = stats.head(max(1, int(max_words))).copy()
    max_value = max(float(data[value_column].max()), 1.0)
    words: list[str] = []
    for row in data.itertuples(index=False):
        value = float(getattr(row, value_column))
        repeat = max(1, int(round(value / max_value * 30)))
        words.extend([str(row.word)] * repeat)
    text = " ".join(words)

    def color_func(word, **_kwargs):
        if selected_word and word == selected_word:
            return "#9e3428"
        return CATEGORY_COLORS.get(categories.get(word, ""), GENERAL_COLOR)

    cloud = WordCloud(
        font_path=find_chinese_font(),
        width=width,
        height=height,
        background_color=PAPER,
        max_words=max_words,
        prefer_horizontal=0.86,
        relative_scaling=0.36,
        random_state=42,
        color_func=color_func,
        margin=5,
    ).generate(text)

    figure, axis = plt.subplots(figsize=(13, 5.6), dpi=160)
    figure.patch.set_facecolor(PAPER)
    axis.imshow(cloud, interpolation="bilinear")
    axis.axis("off")
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", facecolor=PAPER, pad_inches=0.05)
    plt.close(figure)
    return buffer.getvalue()