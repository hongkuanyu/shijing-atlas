"""离线数据与核心分析结果的轻量验收测试。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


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