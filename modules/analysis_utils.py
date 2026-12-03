"""跨 Streamlit 与静态导出的纯分析辅助函数。"""

from __future__ import annotations

from itertools import combinations
from typing import Iterable

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from modules.analyzer import build_image_trends


def filter_poems(
    poems: pd.DataFrame,
    dynasty: str = "全部",
    period: str = "全部",
    author: str = "全部",
    theme: str = "全部",
) -> pd.DataFrame:
    """按顶部筛选条件过滤诗词，口径由 Streamlit 与静态页共用。"""
    result = poems
    if dynasty != "全部" and "dynasty" in result.columns:
        result = result[result["dynasty"] == dynasty]
    if period != "全部":
        result = result[result["period"] == period]
    if author != "全部":
        result = result[result["author"] == author]
    if theme != "全部":
        result = result[result["theme"] == theme]
    return result.copy()


def filtered_image_counts(poems: pd.DataFrame, poem_image: pd.DataFrame) -> pd.DataFrame:
    """统计筛选后作品的意象出现次数与覆盖作品数。"""
    subset = poem_image[poem_image["poem_id"].isin(set(poems["poem_id"]))]
    if subset.empty:
        return pd.DataFrame(columns=["image_name", "total_count", "poem_count"])
    return (
        subset.groupby("image_name", observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
        .sort_values(["total_count", "poem_count"], ascending=False)
    )


def build_filtered_network(
    poems: pd.DataFrame,
    poem_image: pd.DataFrame,
    images: pd.DataFrame,
    categories: Iterable[str] | None = None,
    limit: int = 24,
    min_weight: int = 4,
) -> dict:
    """按筛选结果重新计算 Top 意象共现网络及节点统计。"""
    stats = filtered_image_counts(poems, poem_image)
    if stats.empty:
        return {"nodes": [], "edges": [], "stats": stats, "pairs": pd.DataFrame(columns=["image_a", "image_b", "weight"])}
    metadata = images.set_index("image_name")
    stats = stats[stats["image_name"].isin(metadata.index)].copy()
    stats["category"] = stats["image_name"].map(metadata["category"])
    if categories is not None:
        stats = stats[stats["category"].isin(set(categories))]
    stats = stats.head(max(2, int(limit))).reset_index(drop=True)
    names = stats["image_name"].tolist()

    subset = poem_image[poem_image["poem_id"].isin(set(poems["poem_id"])) & poem_image["image_name"].isin(names)]
    pair_counter: dict[tuple[str, str], int] = {}
    for _, group in subset.groupby("poem_id", observed=True):
        unique_names = sorted(group["image_name"].astype(str).unique())
        for pair in combinations(unique_names, 2):
            pair_counter[pair] = pair_counter.get(pair, 0) + 1

    graph = nx.Graph()
    for row in stats.itertuples(index=False):
        graph.add_node(str(row.image_name), total_count=int(row.total_count), poem_count=int(row.poem_count))
    for (first, second), weight in pair_counter.items():
        if weight >= int(min_weight):
            graph.add_edge(first, second, weight=int(weight))

    position = nx.spring_layout(
        graph,
        seed=42,
        k=1.2 / np.sqrt(max(len(graph), 2)),
        iterations=140,
    )
    nodes = []
    for row in stats.itertuples(index=False):
        name = str(row.image_name)
        x, y = position.get(name, (0.0, 0.0))
        nodes.append(
            {
                "name": name,
                "category": str(row.category),
                "total_count": int(row.total_count),
                "poem_count": int(row.poem_count),
                "x": float(x),
                "y": float(y),
            }
        )
    edges = [
        {"image_a": first, "image_b": second, "weight": int(attrs["weight"])}
        for first, second, attrs in graph.edges(data=True)
    ]
    pairs = pd.DataFrame(
        [{"image_a": first, "image_b": second, "weight": weight} for (first, second), weight in pair_counter.items()]
    ).sort_values("weight", ascending=False) if pair_counter else pd.DataFrame(columns=["image_a", "image_b", "weight"])
    return {"nodes": nodes, "edges": edges, "stats": stats, "pairs": pairs.reset_index(drop=True)}


def build_filtered_trends(poems: pd.DataFrame, poem_image: pd.DataFrame) -> pd.DataFrame:
    """严格使用筛选后的作品重新计算时期 × 意象趋势。"""
    if poems.empty:
        return pd.DataFrame(columns=["period", "image_name", "total_count", "poem_count", "period_poems", "poem_share"])
    return build_image_trends(poems, poem_image[poem_image["poem_id"].isin(set(poems["poem_id"]))])


def poet_image_cosine(
    poems: pd.DataFrame,
    poem_image: pd.DataFrame,
    images: pd.DataFrame,
    authors: list[str] | None = None,
) -> pd.DataFrame:
    """按意象频率向量计算诗人间余弦相似度，替代 Jaccard 集合重合度。"""
    authors = authors or sorted(poems["author"].unique().tolist())
    image_names = images["image_name"].tolist()
    ranking = poem_image.merge(poems[["poem_id", "author"]], on="poem_id", how="inner")
    matrix_rows = []
    for author in authors:
        subset = ranking[ranking["author"] == author]
        values = subset.groupby("image_name", observed=True)["count"].sum()
        matrix_rows.append(values.reindex(image_names, fill_value=0).to_numpy(dtype=float))
    if not matrix_rows:
        return pd.DataFrame(index=authors, columns=authors, dtype=float)
    similarity = cosine_similarity(np.vstack(matrix_rows))
    return pd.DataFrame(similarity, index=authors, columns=authors).round(4)


def common_poem_features(
    poem_word: pd.DataFrame,
    poem_image: pd.DataFrame,
    first_poem_id: str,
    second_poem_id: str,
    limit: int = 3,
) -> dict[str, list[str]]:
    """为相似诗词提供共同意象和共同词语解释。"""
    first_images = set(poem_image.loc[poem_image["poem_id"] == first_poem_id, "image_name"].astype(str))
    second_images = set(poem_image.loc[poem_image["poem_id"] == second_poem_id, "image_name"].astype(str))
    first_words = set(poem_word.loc[poem_word["poem_id"] == first_poem_id, "word"].astype(str))
    second_words = set(poem_word.loc[poem_word["poem_id"] == second_poem_id, "word"].astype(str))
    return {
        "images": sorted(first_images & second_images)[:limit],
        "words": sorted(first_words & second_words, key=lambda word: (-len(word), word))[:limit],
    }


def image_related_poems(poem_image: pd.DataFrame, image_name: str, poem_ids: set[str], limit: int = 5) -> list[str]:
    """返回包含指定意象且位于当前筛选范围中的代表作品编号。"""
    subset = poem_image[(poem_image["image_name"] == image_name) & (poem_image["poem_id"].isin(poem_ids))]
    counts = subset.groupby("poem_id", observed=True)["count"].sum().sort_values(ascending=False)
    return counts.head(limit).index.astype(str).tolist()