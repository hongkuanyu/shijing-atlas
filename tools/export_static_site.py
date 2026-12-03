"""将 Streamlit 项目数据导出为 GitHub Pages 可用的静态 JSON。"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from modules.analyzer import _analysis_text
from modules.config import (
    CATEGORY_COLORS,
    CLEAN_DIR,
    IMAGE_COOCCURRENCE_CSV,
    IMAGE_DICT_JSON,
    IMAGE_STATS_CSV,
    IMAGE_TRENDS_CSV,
    IMAGES_CSV,
    PERIOD_ORDER,
    POEM_IMAGE_CSV,
    POEM_WORD_FREQUENCY_CSV,
    PCA_VARIANCE_CSV,
    POEMS_CSV,
    POET_FEATURES_CSV,
    POET_SIMILARITY_CSV,
    CLUSTER_SUMMARY_CSV,
    ROOT,
    THEME_ORDER,
)

SITE_DIR = ROOT / "docs"
DATA_DIR = SITE_DIR / "data"
VENDOR_DIR = SITE_DIR / "vendor"


def _read_image_aliases() -> dict[str, list[str]]:
    items = json.loads(IMAGE_DICT_JSON.read_text(encoding="utf-8"))
    return {item["image_name"]: list(item.get("aliases", [item["image_name"]])) for item in items}


def build_network(poem_image: pd.DataFrame, image_stats: pd.DataFrame, limit: int = 60) -> dict:
    selected = image_stats.head(limit).copy()
    names = selected["image_name"].tolist()
    graph = nx.Graph()
    for row in selected.itertuples(index=False):
        graph.add_node(str(row.image_name))
    pairs: dict[tuple[str, str], int] = {}
    subset = poem_image[poem_image["image_name"].isin(names)]
    for _, group in subset.groupby("poem_id", observed=True):
        unique = sorted(set(group["image_name"].astype(str)))
        for pair in combinations(unique, 2):
            pairs[pair] = pairs.get(pair, 0) + 1
    for (first, second), weight in pairs.items():
        if weight >= 2:
            graph.add_edge(first, second, weight=weight)
    positions = nx.spring_layout(graph, seed=42, k=1.05 / np.sqrt(max(len(graph), 2)), iterations=160)
    nodes = []
    for row in selected.itertuples(index=False):
        name = str(row.image_name)
        if name not in positions:
            continue
        nodes.append(
            {
                "name": name,
                "category": str(row.category),
                "count": int(row.total_count),
                "poem_count": int(row.poem_count),
                "degree": float(row.weighted_degree),
                "x": float(positions[name][0]),
                "y": float(positions[name][1]),
            }
        )
    edges = [
        {"source": first, "target": second, "weight": int(attrs["weight"])}
        for first, second, attrs in graph.edges(data=True)
    ]
    return {"nodes": nodes, "edges": edges}


def build_poem_neighbors(poems: pd.DataFrame, limit: int = 5) -> dict[str, list[dict]]:
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 3), min_df=1)
    matrix = vectorizer.fit_transform(poems["content"].map(_analysis_text))
    similarity = cosine_similarity(matrix)
    poem_ids = poems["poem_id"].tolist()
    result: dict[str, list[dict]] = {}
    for index, poem_id in enumerate(poem_ids):
        order = np.argsort(similarity[index])[::-1]
        neighbors = []
        for neighbor_index in order:
            if neighbor_index == index:
                continue
            neighbors.append({"poem_id": poem_ids[neighbor_index], "score": round(float(similarity[index, neighbor_index]), 4)})
            if len(neighbors) >= limit:
                break
        result[poem_id] = neighbors
    return result


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    VENDOR_DIR.mkdir(parents=True, exist_ok=True)
    poems = pd.read_csv(POEMS_CSV, encoding="utf-8-sig")
    images = pd.read_csv(IMAGES_CSV, encoding="utf-8-sig")
    poem_image = pd.read_csv(POEM_IMAGE_CSV, encoding="utf-8-sig")
    poem_word = pd.read_csv(POEM_WORD_FREQUENCY_CSV, encoding="utf-8-sig")
    image_stats = pd.read_csv(IMAGE_STATS_CSV, encoding="utf-8-sig")
    poets = pd.read_csv(POET_FEATURES_CSV, encoding="utf-8-sig")
    similarity = pd.read_csv(POET_SIMILARITY_CSV, encoding="utf-8-sig", index_col=0)
    clusters = pd.read_csv(CLUSTER_SUMMARY_CSV, encoding="utf-8-sig")
    cooccurrence = pd.read_csv(IMAGE_COOCCURRENCE_CSV, encoding="utf-8-sig")
    trends = pd.read_csv(IMAGE_TRENDS_CSV, encoding="utf-8-sig")
    pca_variance = pd.read_csv(PCA_VARIANCE_CSV, encoding="utf-8-sig")
    aliases = _read_image_aliases()

    image_by_poem: dict[str, list[dict]] = {}
    for row in poem_image.sort_values(["poem_id", "count"], ascending=[True, False]).itertuples(index=False):
        image_by_poem.setdefault(str(row.poem_id), []).append({"name": str(row.image_name), "count": int(row.count)})

    word_by_poem: dict[str, list[dict]] = {}
    for row in poem_word.sort_values(["poem_id", "count"], ascending=[True, False]).itertuples(index=False):
        word_by_poem.setdefault(str(row.poem_id), []).append({"name": str(row.word), "count": int(row.count)})

    poem_payload = []
    for row in poems.itertuples(index=False):
        poem_payload.append(
            {
                "poem_id": str(row.poem_id),
                "title": str(row.title),
                "author": str(row.author),
                "dynasty": str(row.dynasty),
                "period": str(row.period),
                "content": str(row.content),
                "char_count": int(row.char_count),
                "theme": str(row.theme),
                "tags": str(row.tags),
                "images": image_by_poem.get(str(row.poem_id), []),
                "words": word_by_poem.get(str(row.poem_id), []),
            }
        )

    image_payload = []
    for row in image_stats.itertuples(index=False):
        image_payload.append(
            {
                "name": str(row.image_name),
                "category": str(row.category),
                "description": str(row.description),
                "total_count": int(row.total_count),
                "poem_count": int(row.poem_count),
                "coverage_rate": round(float(row.coverage_rate), 5),
                "weighted_degree": round(float(row.weighted_degree), 3),
                "betweenness": round(float(row.betweenness), 6),
                "aliases": aliases.get(str(row.image_name), [str(row.image_name)]),
            }
        )

    poet_payload = []
    for row in poets.itertuples(index=False):
        poet_payload.append(
            {
                "author": str(row.author),
                "poem_count": int(row.poem_count),
                "top_images": [part.strip() for part in str(row.top_images).split("/") if part.strip()],
                "categories": [part.strip() for part in str(row.top_image_categories).split("/") if part.strip()],
                "avg_length": float(row.avg_length),
                "cluster_id": int(row.cluster_id),
                "cluster_label": str(row.cluster_label),
                "cluster_subtitle": str(row.cluster_subtitle),
                "keywords": [part.strip() for part in str(row.keywords).split("/") if part.strip()],
                "similar_poets": str(row.similar_poets),
                "pca_x": float(row.pca_x),
                "pca_y": float(row.pca_y),
            }
        )

    network = build_network(poem_image, image_stats)
    neighbors = build_poem_neighbors(poems)
    payload = {
        "meta": {
            "title": "诗境图谱",
            "subtitle": "中国古典诗词意象与诗人风格可视化",
            "poem_count": int(len(poems)),
            "author_count": int(poems["author"].nunique()),
            "image_count": int(len(images)),
            "image_hits": int(poem_image["count"].sum()),
            "built_at": datetime.now(timezone.utc).isoformat(),
            "source": "chinese-poetry",
        },
        "periods": PERIOD_ORDER,
        "themes": THEME_ORDER,
        "category_colors": CATEGORY_COLORS,
        "poems": poem_payload,
        "images": image_payload,
        "poets": poet_payload,
        "clusters": clusters.fillna("").to_dict(orient="records"),
        "pca_variance": pca_variance.to_dict(orient="records"),
        "similarity": {
            "authors": similarity.columns.tolist(),
            "matrix": similarity.round(4).values.tolist(),
        },
        "cooccurrence": cooccurrence.head(1200).to_dict(orient="records"),
        "trends": trends.assign(period=trends["period"].astype(str)).to_dict(orient="records"),
        "network": network,
        "poem_neighbors": neighbors,
    }
    output = DATA_DIR / "app_data.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    plotly_js = Path(__import__("plotly").__file__).parent / "package_data" / "plotly.min.js"
    shutil.copyfile(plotly_js, VENDOR_DIR / "plotly.min.js")
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"静态数据：{output} ({output.stat().st_size:,} bytes)")
    print(f"网络：{len(network['nodes'])} 节点 / {len(network['edges'])} 边")
    print(f"Plotly：{VENDOR_DIR / 'plotly.min.js'}")


if __name__ == "__main__":
    main()