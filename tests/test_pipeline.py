"""离线数据与核心分析结果的轻量验收测试。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from modules.analysis_utils import (
    build_filtered_network,
    build_filtered_trends,
    filter_poems,
    poet_image_cosine,
)


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "clean"


def test_dataset_scale() -> None:
    poems = pd.read_csv(DATA / "poems.csv", encoding="utf-8-sig")
    assert len(poems) >= 300
    assert poems["author"].nunique() == 20
    assert poems["poem_id"].is_unique
    assert poems["theme"].nunique() >= 6


def test_image_dictionary_and_extraction() -> None:
    dictionary = json.loads((ROOT / "data" / "config" / "image_dict.json").read_text(encoding="utf-8"))
    images = pd.read_csv(DATA / "images.csv", encoding="utf-8-sig")
    poem_image = pd.read_csv(DATA / "poem_image.csv", encoding="utf-8-sig")
    assert 80 <= len(dictionary) <= 120
    assert len(images) == len(dictionary)
    assert len(poem_image) > 500
    assert set(poem_image["image_name"]).issubset(set(images["image_name"]))


def test_analysis_outputs() -> None:
    features = pd.read_csv(DATA / "poet_features.csv", encoding="utf-8-sig")
    similarity = pd.read_csv(DATA / "poet_similarity.csv", encoding="utf-8-sig", index_col=0)
    network = pd.read_csv(DATA / "image_cooccurrence.csv", encoding="utf-8-sig")
    trends = pd.read_csv(DATA / "image_trends.csv", encoding="utf-8-sig")
    assert features["cluster_id"].nunique() >= 2
    assert similarity.shape == (20, 20)
    assert len(network) > 50
    assert len(trends) > 100
def test_word_frequency_outputs() -> None:
    poem_word = pd.read_csv(DATA / "poem_word_frequency.csv", encoding="utf-8-sig")
    overall = pd.read_csv(DATA / "word_frequency.csv", encoding="utf-8-sig")
    poet_word = pd.read_csv(DATA / "poet_word_frequency.csv", encoding="utf-8-sig")
    assert len(poem_word) > 5000
    assert len(overall) > 1000
    assert len(poet_word) > 1000
    assert {"poem_id", "word", "count", "position"}.issubset(poem_word.columns)
    assert {"rank", "word", "count", "poem_count", "coverage_rate"}.issubset(overall.columns)
def _load_analysis_frames():
    poems = pd.read_csv(DATA / "poems.csv", encoding="utf-8-sig")
    images = pd.read_csv(DATA / "images.csv", encoding="utf-8-sig")
    poem_image = pd.read_csv(DATA / "poem_image.csv", encoding="utf-8-sig")
    return poems, images, poem_image


def test_global_filter_behavior() -> None:
    poems, _, _ = _load_analysis_frames()
    filtered = filter_poems(poems, dynasty="唐", period="盛唐", author="李白")
    assert not filtered.empty
    assert set(filtered["author"]) == {"李白"}
    assert set(filtered["period"]) == {"盛唐"}
    empty = filter_poems(poems, author="不存在的诗人")
    assert empty.empty


def test_network_downsampling_defaults() -> None:
    poems, images, poem_image = _load_analysis_frames()
    network = build_filtered_network(poems, poem_image, images, categories=list(images["category"].unique()), limit=24, min_weight=4)
    assert 0 < len(network["nodes"]) <= 24
    assert all(edge["weight"] >= 4 for edge in network["edges"])
    assert all(node["poem_count"] >= 1 for node in network["nodes"])


def test_filtered_trends_recompute() -> None:
    poems, _, poem_image = _load_analysis_frames()
    filtered = filter_poems(poems, period="盛唐")
    trends = build_filtered_trends(filtered, poem_image)
    assert not trends.empty
    assert set(trends["period"].astype(str)) == {"盛唐"}
    assert trends["poem_share"].between(0, 1).all()


def test_empty_filter_analysis() -> None:
    poems, images, poem_image = _load_analysis_frames()
    empty = filter_poems(poems, theme="不存在的题材")
    network = build_filtered_network(empty, poem_image, images)
    trends = build_filtered_trends(empty, poem_image)
    assert empty.empty
    assert network["nodes"] == []
    assert trends.empty


def test_poet_image_cosine_matrix() -> None:
    poems, images, poem_image = _load_analysis_frames()
    authors = poems["author"].drop_duplicates().head(3).tolist()
    similarity = poet_image_cosine(poems, poem_image, images, authors)
    assert similarity.shape == (3, 3)
    assert similarity.index.tolist() == authors
    assert ((similarity.values >= 0) & (similarity.values <= 1.0001)).all()
    assert similarity.values.diagonal().round(6).tolist() == [1.0, 1.0, 1.0]
    assert similarity.round(6).equals(similarity.T.round(6))


def test_cluster_semantics_and_pca_variance() -> None:
    clusters = pd.read_csv(DATA / "cluster_summary.csv", encoding="utf-8-sig")
    variance = pd.read_csv(DATA / "pca_variance.csv", encoding="utf-8-sig")
    assert clusters["cluster_subtitle"].fillna("").str.len().gt(0).all()
    assert len(variance) == 2
    assert 0 < variance["explained_variance_ratio"].sum() <= 1.0001