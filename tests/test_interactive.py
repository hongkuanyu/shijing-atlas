"""交互式词频工作台测试。"""

from __future__ import annotations

from modules.interactive_charts import (
    category_radar,
    comparison_bar,
    frequency_bar,
    trend_heatmap,
    trend_line,
)
from modules.interactive_dashboard import _cached_moon_layout, _cached_png, _load_data
from modules.moon_atlas import build_moon_links, build_moon_nodes
from modules.visual_analysis import category_composition, filter_poems
from modules.word_analysis import build_word_stats, compare_poets_words, period_word_trends


def test_filter_and_sort_descending() -> None:
    poems, images, poem_word = _load_data()
    filtered = filter_poems(poems, periods=["盛唐"], authors=["李白"])
    assert not filtered.empty
    assert set(filtered["author"]) == {"李白"}
    stats = build_word_stats(filtered, poem_word, images, measure="count", image_only=True, sort_desc=True)
    assert not stats.empty
    assert stats.iloc[0]["count"] >= stats.iloc[-1]["count"]
    assert stats["count"].is_monotonic_decreasing


def test_category_composition_reaches_one() -> None:
    poems, images, poem_word = _load_data()
    categories = category_composition(["李白", "杜甫", "王维"], poems, poem_word, images)
    totals = categories.groupby("poet")["share"].sum()
    assert len(totals) == 3
    assert ((totals - 1.0).abs() < 1e-9).all()


def test_interactive_charts_build() -> None:
    poems, images, poem_word = _load_data()
    stats = build_word_stats(poems, poem_word, images, measure="poem", image_only=True)
    frequencies = tuple((str(row.word), float(row.score)) for row in stats.head(40).itertuples(index=False))
    categories = tuple((str(word), str(category)) for word, category in zip(stats["word"], stats["category"]))
    png = _cached_png(frequencies, categories, 40, str(stats.iloc[0]["word"]))
    assert png is not None
    assert png.startswith(b"\x89PNG")
    assert len(frequency_bar(stats, "poem", 12, str(stats.iloc[0]["word"])).data) == 1

    poets = ["李白", "杜甫", "王维"]
    compare, _, _ = compare_poets_words(poems, poem_word, images, poets, measure="poem", top_n=8)
    assert len(comparison_bar(compare, "poem", 8).data) == 3
    assert len(category_radar(category_composition(poets, poems, poem_word, images)).data) == 3

    trend = period_word_trends(poems, poem_word, images, ["月", "山", "风"], measure="coverage")
    assert len(trend_line(trend, "coverage", ["月", "山", "风"], "月").data) == 3
    assert len(trend_heatmap(trend, ["月", "山", "风"], "coverage").data) == 1

def test_moon_atlas_payload_contains_nodes_and_links() -> None:
    poems, images, poem_word = _load_data()
    stats = build_word_stats(poems, poem_word, images, measure="poem", image_only=True)
    frequencies = tuple((str(row.word), float(row.score)) for row in stats.head(55).itertuples(index=False))
    categories = tuple((str(word), str(category)) for word, category in zip(stats["word"], stats["category"]))
    layout = _cached_moon_layout(frequencies, categories, 55)
    nodes = build_moon_nodes(stats, layout, 55)
    assert len(nodes) == len(layout)
    assert {"word", "x", "y", "fontSize", "count", "poemCount", "category"} <= set(nodes[0])
    links = build_moon_links(poem_word, tuple(poems["poem_id"].astype(str)), tuple(node["word"] for node in nodes))
    assert links
    assert all(set(link) == {"source", "target", "count"} for link in links)
    assert all(link["count"] >= 1 for link in links)
