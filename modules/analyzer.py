"""诗人风格聚类、相似度、意象网络与时间趋势分析。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from pathlib import Path
import re

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity, linear_kernel
from sklearn.preprocessing import normalize

from modules.config import (
    CLEAN_DIR,
    CLUSTER_SUMMARY_CSV,
    IMAGE_COOCCURRENCE_CSV,
    IMAGE_DICT_JSON,
    IMAGE_STATS_CSV,
    IMAGE_TRENDS_CSV,
    IMAGES_CSV,
    PERIOD_ORDER,
    POEM_IMAGE_CSV,
    PCA_VARIANCE_CSV,
    POEMS_CSV,
    POET_FEATURES_CSV,
    POET_IMAGE_MATRIX_CSV,
    POET_SIMILARITY_CSV,
)

RANDOM_STATE = 42
ANALYSIS_CLEAN_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]")

def _analysis_text(text: object) -> str:
    """去除标点与空白，只保留中英文和数字，避免标点进入文本特征。"""
    return ANALYSIS_CLEAN_RE.sub("", str(text))


def _cluster_subtitle(member_images: list[str], cluster_terms: list[str]) -> str:
    """根据簇内最高频意象组合生成可解释的语义副标题。"""
    pair_map = {
        frozenset(("山", "月")): "山水月夜与行旅感怀",
        frozenset(("天", "日")): "天日光色与节候书写",
        frozenset(("天", "书")): "书怀寄赠与远方意象",
        frozenset(("江", "云")): "江云行旅与空间想象",
        frozenset(("风", "花")): "风花时序与情感投射",
        frozenset(("酒", "月")): "月酒抒怀与人生感喟",
    }
    lead_pair = frozenset(member_images[:2])
    if lead_pair in pair_map:
        return pair_map[lead_pair]
    signals = set(member_images) | set(cluster_terms)
    rules = [
        ({"关", "塞", "马", "雪", "将军", "征", "烽", "胡", "边"}, "边塞征戍与家国想象"),
        ({"柳", "舟", "酒", "南浦", "送", "别", "浦", "帆"}, "送别行旅与离愁"),
        ({"宫", "楼", "帘", "镜", "妆", "君王", "妃", "妾", "相思"}, "宫阁情思与人物书写"),
        ({"愁", "恨", "泪", "梦", "孤", "心"}, "愁思追忆与内心抒情"),
    ]
    scored = [(len(signals & keywords), label) for keywords, label in rules]
    score, label = max(scored, key=lambda item: item[0])
    if score >= 2:
        return label
    lead = "、".join(member_images[:2]) if member_images else "综合"
    return f"{lead}意象聚合"

def _mean_author_vectors(matrix, poems: pd.DataFrame) -> tuple[list[str], np.ndarray]:
    authors = sorted(poems["author"].unique().tolist())
    author_rows = []
    labels = poems["author"].to_numpy()
    for author in authors:
        positions = np.flatnonzero(labels == author)
        author_rows.append(np.asarray(matrix[positions].mean(axis=0)).ravel())
    stacked = np.vstack(author_rows)
    return authors, normalize(stacked)


def _top_terms(vector: np.ndarray, terms: np.ndarray, limit: int = 10) -> list[str]:
    indices = np.argsort(np.asarray(vector).ravel())[::-1]
    result: list[str] = []
    for index in indices:
        term = str(terms[index]).strip()
        if term and term not in result:
            result.append(term)
        if len(result) >= limit:
            break
    return result


def _cluster_label(top_images: list[str], cluster_id: int) -> str:
    essence = "·".join(top_images[:2]) if top_images else "综合"
    return f"{cluster_id + 1:02d} · {essence}"


def build_poet_image_ranking(poems: pd.DataFrame, poem_image: pd.DataFrame) -> pd.DataFrame:
    merged = poem_image.merge(poems[["poem_id", "author"]], on="poem_id", how="left")
    grouped = (
        merged.groupby(["author", "image_name"], observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
    )
    grouped.sort_values(["author", "total_count", "poem_count"], ascending=[True, False, False], inplace=True)
    return grouped


def build_image_stats(poems: pd.DataFrame, images: pd.DataFrame, poem_image: pd.DataFrame) -> pd.DataFrame:
    total = poem_image.groupby("image_name", observed=True).agg(
        total_count=("count", "sum"), poem_count=("poem_id", "nunique")
    )
    stats = images[["image_id", "image_name", "category", "description"]].merge(
        total, left_on="image_name", right_index=True, how="left"
    )
    stats[["total_count", "poem_count"]] = stats[["total_count", "poem_count"]].fillna(0).astype(int)
    stats["coverage_rate"] = stats["poem_count"] / max(len(poems), 1)
    return stats.sort_values(["total_count", "poem_count"], ascending=False).reset_index(drop=True)


def build_cooccurrence(poem_image: pd.DataFrame) -> pd.DataFrame:
    pair_counter: Counter[tuple[str, str]] = Counter()
    for _, group in poem_image.groupby("poem_id", observed=True):
        names = sorted(group["image_name"].unique().tolist())
        pair_counter.update(combinations(names, 2))
    rows = [
        {"image_a": first, "image_b": second, "weight": weight}
        for (first, second), weight in pair_counter.items()
        if weight > 0
    ]
    frame = pd.DataFrame(rows, columns=["image_a", "image_b", "weight"])
    return frame.sort_values("weight", ascending=False).reset_index(drop=True)


def enrich_network_metrics(image_stats: pd.DataFrame, cooccurrence: pd.DataFrame) -> pd.DataFrame:
    graph = nx.Graph()
    for row in image_stats.itertuples(index=False):
        graph.add_node(row.image_name, total_count=int(row.total_count))
    for row in cooccurrence.itertuples(index=False):
        if graph.has_node(row.image_a) and graph.has_node(row.image_b):
            graph.add_edge(row.image_a, row.image_b, weight=float(row.weight))
    weighted_degree = dict(graph.degree(weight="weight"))
    degree_centrality = nx.degree_centrality(graph)
    betweenness = nx.betweenness_centrality(graph, weight=None)
    enriched = image_stats.copy()
    enriched["weighted_degree"] = enriched["image_name"].map(weighted_degree).fillna(0)
    enriched["degree_centrality"] = enriched["image_name"].map(degree_centrality).fillna(0)
    enriched["betweenness"] = enriched["image_name"].map(betweenness).fillna(0)
    return enriched.sort_values(["weighted_degree", "total_count"], ascending=False).reset_index(drop=True)


def build_image_trends(poems: pd.DataFrame, poem_image: pd.DataFrame) -> pd.DataFrame:
    merged = poem_image.merge(poems[["poem_id", "period"]], on="poem_id", how="left")
    period_counts = poems.groupby("period", observed=True)["poem_id"].nunique().to_dict()
    grouped = (
        merged.groupby(["period", "image_name"], observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
    )
    grouped["period_poems"] = grouped["period"].map(period_counts).fillna(0)
    grouped["poem_share"] = grouped["poem_count"].astype(float) / grouped["period_poems"].astype(float).replace(0, np.nan)
    grouped["period"] = pd.Categorical(grouped["period"], categories=PERIOD_ORDER, ordered=True)
    return grouped.sort_values(["period", "poem_count", "total_count"], ascending=[True, False, False])


def run_analysis(
    poems: pd.DataFrame,
    images: pd.DataFrame,
    poem_image: pd.DataFrame,
    n_clusters: int = 3,
) -> dict[str, pd.DataFrame]:
    poems = poems.copy()
    poems["author"] = poems["author"].astype(str)
    poem_image = poem_image.copy()
    author_ranking = build_poet_image_ranking(poems, poem_image)

    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 3),
        min_df=2,
        max_features=1800,
        sublinear_tf=True,
    )
    analysis_texts = poems["content"].map(_analysis_text)
    poem_vectors = vectorizer.fit_transform(analysis_texts)
    terms = vectorizer.get_feature_names_out()
    authors, author_vectors = _mean_author_vectors(poem_vectors, poems)

    cluster_count = min(max(2, n_clusters), max(2, len(authors) - 1))
    model = KMeans(n_clusters=cluster_count, random_state=RANDOM_STATE, n_init=20)
    clusters = model.fit_predict(author_vectors)
    pca_model = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca_model.fit_transform(author_vectors)
    pca_variance = pd.DataFrame(
        {
            "component": [1, 2],
            "explained_variance_ratio": pca_model.explained_variance_ratio_.astype(float),
        }
    )

    similarity = linear_kernel(author_vectors)
    similarity_frame = pd.DataFrame(similarity, index=authors, columns=authors).round(4)

    features: list[dict] = []
    for index, author in enumerate(authors):
        author_poems = poems[poems["author"] == author]
        ranking = author_ranking[author_ranking["author"] == author]
        top_images_rows = ranking.head(6)
        top_images = top_images_rows["image_name"].tolist()
        image_names = top_images_rows["image_name"].tolist()
        cat_counts = (
            images[images["image_name"].isin(image_names)]
            .merge(ranking, on="image_name", how="left")
            .groupby("category", observed=True)["total_count"]
            .sum()
            .sort_values(ascending=False)
        )
        top_categories = cat_counts.index.tolist()[:3]
        positions = np.flatnonzero(poems["author"].to_numpy() == author)
        author_vector = np.asarray(poem_vectors[positions].mean(axis=0)).ravel()
        keywords = _top_terms(author_vector, terms, 8)
        similar = similarity_frame.loc[author].drop(author).sort_values(ascending=False).head(3)
        features.append(
            {
                "author": author,
                "poem_count": len(author_poems),
                "top_images": " / ".join(top_images),
                "top_image_categories": " / ".join(top_categories),
                "avg_length": round(float(author_poems["char_count"].mean()), 1),
                "cluster_id": int(clusters[index]),
                "keywords": " / ".join(keywords),
                "similar_poets": " / ".join(f"{name} {score:.2f}" for name, score in similar.items()),
                "pca_x": float(coords[index, 0]),
                "pca_y": float(coords[index, 1]),
            }
        )

    features_frame = pd.DataFrame(features)
    cluster_labels: dict[int, str] = {}
    cluster_rows: list[dict] = []
    for cluster_id in range(cluster_count):
        member_mask = clusters == cluster_id
        members = [author for author, flag in zip(authors, member_mask) if flag]
        centroid = model.cluster_centers_[cluster_id]
        cluster_terms = _top_terms(centroid, terms, 10)
        member_images = (
            author_ranking[author_ranking["author"].isin(members)]
            .groupby("image_name", observed=True)["total_count"]
            .sum()
            .sort_values(ascending=False)
            .head(6)
            .index.tolist()
        )
        label = _cluster_label(member_images, cluster_id)
        subtitle = _cluster_subtitle(member_images, cluster_terms)
        cluster_labels[cluster_id] = label
        cluster_rows.append(
            {
                "cluster_id": cluster_id,
                "cluster_label": label,
                "cluster_subtitle": subtitle,
                "poet_count": len(members),
                "poets": " / ".join(members),
                "top_images": " / ".join(member_images),
                "top_terms": " / ".join(cluster_terms),
            }
        )
    features_frame["cluster_label"] = features_frame["cluster_id"].map(cluster_labels)
    subtitle_map = {int(row["cluster_id"]): row["cluster_subtitle"] for row in cluster_rows}
    features_frame["cluster_subtitle"] = features_frame["cluster_id"].map(subtitle_map)
    cluster_summary = pd.DataFrame(cluster_rows)

    image_stats = build_image_stats(poems, images, poem_image)
    cooccurrence = build_cooccurrence(poem_image)
    image_stats = enrich_network_metrics(image_stats, cooccurrence)
    trends = build_image_trends(poems, poem_image)

    poet_image_matrix = (
        author_ranking.pivot(index="author", columns="image_name", values="total_count")
        .fillna(0)
        .astype(int)
        .sort_index()
    )

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    pca_variance.to_csv(PCA_VARIANCE_CSV, index=False, encoding="utf-8-sig")
    features_frame.to_csv(POET_FEATURES_CSV, index=False, encoding="utf-8-sig")
    similarity_frame.to_csv(POET_SIMILARITY_CSV, encoding="utf-8-sig")
    cluster_summary.to_csv(CLUSTER_SUMMARY_CSV, index=False, encoding="utf-8-sig")
    image_stats.to_csv(IMAGE_STATS_CSV, index=False, encoding="utf-8-sig")
    cooccurrence.to_csv(IMAGE_COOCCURRENCE_CSV, index=False, encoding="utf-8-sig")
    trends.to_csv(IMAGE_TRENDS_CSV, index=False, encoding="utf-8-sig")
    poet_image_matrix.to_csv(POET_IMAGE_MATRIX_CSV, encoding="utf-8-sig")

    return {
        "poet_features": features_frame,
        "poet_similarity": similarity_frame,
        "cluster_summary": cluster_summary,
        "image_stats": image_stats,
        "cooccurrence": cooccurrence,
        "image_trends": trends,
        "poet_image_matrix": poet_image_matrix,
        "pca_variance": pca_variance,
    }


def recommend_poems(poems: pd.DataFrame, poem_id: str, limit: int = 5) -> pd.DataFrame:
    """基于字符 TF-IDF 的相似诗词推荐，结果在本地即时计算。"""
    if poem_id not in set(poems["poem_id"]):
        return poems.head(0)
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 3), min_df=1)
    matrix = vectorizer.fit_transform(poems["content"].map(_analysis_text))
    positions = np.flatnonzero(poems["poem_id"].to_numpy() == poem_id)
    if not len(positions):
        return poems.head(0)
    scores = cosine_similarity(matrix[positions[0]], matrix).ravel()
    order = np.argsort(scores)[::-1]
    order = [index for index in order if poems.iloc[index]["poem_id"] != poem_id][:limit]
    result = poems.iloc[order][["poem_id", "title", "author", "theme", "content"]].copy()
    result["similarity"] = [scores[index] for index in order]
    return result


def main() -> None:
    poems = pd.read_csv(POEMS_CSV, encoding="utf-8-sig")
    images = pd.read_csv(IMAGES_CSV, encoding="utf-8-sig")
    poem_image = pd.read_csv(POEM_IMAGE_CSV, encoding="utf-8-sig")
    result = run_analysis(poems, images, poem_image)
    print(f"诗人聚类：{result['poet_features']['cluster_label'].value_counts().to_dict()}")
    print(f"意象网络：{len(result['image_stats'])} 节点，{len(result['cooccurrence'])} 条边")
    print(f"输出目录：{CLEAN_DIR}")


if __name__ == "__main__":
    main()