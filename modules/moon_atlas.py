"""月面星图：Python 数据层与前端交互组件。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd
import streamlit.components.v1 as components

_COMPONENT_DIR = Path(__file__).resolve().parent.parent / "components" / "moon_atlas"
_moon_atlas_component = components.declare_component(
    "shijing_moon_atlas",
    path=str(_COMPONENT_DIR),
)


def build_moon_nodes(stats: pd.DataFrame, layout: pd.DataFrame, max_words: int = 55) -> list[dict[str, object]]:
    """把词频统计和词云布局合并成前端节点数据。"""
    if stats.empty or layout.empty:
        return []
    top = stats.head(max_words).copy()
    data = layout.merge(top, on="word", how="inner", suffixes=("_layout", ""))
    if data.empty:
        return []
    data = data.sort_values("score", ascending=False).reset_index(drop=True)
    max_score = float(data["score"].max()) if len(data) else 1.0
    return [
        {
            "word": str(row.word),
            "x": round(float(row.x), 5),
            "y": round(float(row.y), 5),
            "fontSize": round(float(row.font_size), 2),
            "orientation": round(float(row.orientation), 2),
            "category": str(row.category),
            "color": str(row.color),
            "count": int(row.count),
            "poemCount": int(row.poem_count),
            "coverage": round(float(row.coverage_rate), 5),
            "per1000": round(float(row.per_1000), 4),
            "score": round(float(row.score) / max(max_score, 1e-9), 5),
        }
        for row in data.itertuples(index=False)
    ]


def build_moon_links(
    poem_word: pd.DataFrame,
    poem_ids: tuple[str, ...] | list[str],
    words: tuple[str, ...] | list[str],
    limit: int = 140,
) -> list[dict[str, object]]:
    """根据同一首诗中的共现关系生成星座连线。"""
    if poem_word.empty:
        return []
    word_set = set(map(str, words))
    if len(word_set) < 2:
        return []
    ids = set(map(str, poem_ids))
    subset = poem_word[
        poem_word["poem_id"].astype(str).isin(ids)
        & poem_word["word"].astype(str).isin(word_set)
    ]
    if subset.empty:
        return []
    pair_counts: Counter[tuple[str, str]] = Counter()
    for _, group in subset.groupby("poem_id", observed=True):
        present = sorted(set(group["word"].astype(str)))
        if len(present) < 2:
            continue
        pair_counts.update(combinations(present, 2))
    links = []
    for (source, target), count in pair_counts.most_common(max(1, int(limit))):
        links.append({"source": source, "target": target, "count": int(count)})
    return links


def moon_atlas(
    words: list[dict[str, object]],
    links: list[dict[str, object]],
    selected_word: str | None,
    key: str = "moon_atlas",
) -> str | None:
    """渲染可点击的月面星图，并把选中的意象词回传给 Python。"""
    value = _moon_atlas_component(
        words=words,
        links=links,
        selectedWord=selected_word or "",
        key=key,
        default=None,
    )
    if isinstance(value, dict):
        picked = value.get("word")
        return str(picked) if picked else None
    return str(value) if value else None
