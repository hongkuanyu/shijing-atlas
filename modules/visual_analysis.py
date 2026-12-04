"""交互式词频分析的纯数据函数。"""

from __future__ import annotations

import pandas as pd

from modules.word_analysis import build_word_stats


MEASURE_COLUMNS = {"count": "count", "poem": "poem_count", "per1000": "per_1000"}


def filter_poems(
    poems: pd.DataFrame,
    periods: list[str] | None = None,
    authors: list[str] | None = None,
    themes: list[str] | None = None,
) -> pd.DataFrame:
    """按时期、诗人、题材筛选作品；空列表表示全部。"""
    result = poems.copy()
    if periods:
        result = result[result["period"].isin(periods)]
    if authors:
        result = result[result["author"].isin(authors)]
    if themes:
        result = result[result["theme"].isin(themes)]
    return result.reset_index(drop=True)


def scope_metrics(poems: pd.DataFrame) -> dict[str, int]:
    """返回当前作品范围的基础指标。"""
    return {
        "poems": int(poems["poem_id"].nunique()),
        "poets": int(poems["author"].nunique()),
        "themes": int(poems["theme"].nunique()),
        "characters": int(poems["char_count"].sum()),
    }


def category_composition(
    poets: list[str],
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    measure: str = "count",
) -> pd.DataFrame:
    """计算多位诗人的意象类别构成。"""
    column = MEASURE_COLUMNS.get(measure, "count")
    rows: list[dict] = []
    for poet in poets:
        poet_poems = poems[poems["author"] == poet]
        stats = build_word_stats(
            poet_poems,
            poem_word,
            images,
            measure=measure,
            image_only=True,
            limit=None,
        )
        if stats.empty:
            continue
        grouped = stats.groupby("category", observed=True)[column].sum()
        total = float(grouped.sum()) or 1.0
        for category, value in grouped.items():
            rows.append(
                {
                    "poet": poet,
                    "category": str(category),
                    "value": float(value),
                    "share": float(value) / total,
                }
            )
    return pd.DataFrame(rows, columns=["poet", "category", "value", "share"])


def top_word_share(stats: pd.DataFrame, measure: str = "count") -> float:
    """返回当前第一名词语占展示词总量的比例。"""
    column = MEASURE_COLUMNS.get(measure, "count")
    if stats.empty:
        return 0.0
    total = float(stats[column].sum()) or 1.0
    return float(stats.iloc[0][column]) / total


def poet_word_profiles(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame) -> pd.DataFrame:
    """生成诗人作品量、平均篇长和高频词画像。"""
    rows: list[dict] = []
    for poet, group in poems.groupby("author", observed=True):
        stats = build_word_stats(group, poem_word, images, measure="poem", image_only=True, limit=5)
        rows.append(
            {
                "author": str(poet),
                "poem_count": int(group["poem_id"].nunique()),
                "avg_length": float(group["char_count"].mean()),
                "top_words": " / ".join(stats["word"].astype(str).tolist()),
                "top_score": int(stats.iloc[0]["poem_count"]) if not stats.empty else 0,
            }
        )
    return pd.DataFrame(rows).sort_values(["poem_count", "author"], ascending=[False, True]).reset_index(drop=True)
