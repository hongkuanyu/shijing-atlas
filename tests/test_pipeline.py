"""精简版词频与词云功能测试。"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from modules.basic_analysis import analyze_corpus
from modules.basic_site import write_static_site
from modules.basic_wordcloud import create_wordcloud


def test_corpus_counts_are_sorted_and_complete() -> None:
    corpus = analyze_corpus()
    assert corpus.poem_count == 354
    assert corpus.author_count == 20
    assert corpus.token_count == sum(count for _, count in corpus.counts)
    assert corpus.counts
    assert corpus.counts[0][1] > 0
    assert all(corpus.counts[index][1] >= corpus.counts[index + 1][1] for index in range(len(corpus.counts) - 1))


def test_stopwords_are_filtered() -> None:
    corpus = analyze_corpus()
    words = {word for word, _ in corpus.counts}
    assert "的" not in words
    assert "而" not in words
    assert "月" in words


def test_wordcloud_is_created_by_python() -> None:
    corpus = analyze_corpus()
    with TemporaryDirectory() as directory:
        output = create_wordcloud(corpus.words, Path(directory) / "wordcloud.png")
        data = output.read_bytes()
    assert data.startswith(b"\x89PNG")
    assert len(data) > 10_000


def test_static_page_has_no_javascript() -> None:
    corpus = analyze_corpus()
    with TemporaryDirectory() as directory:
        site_dir = Path(directory)
        index = write_static_site(corpus, site_dir)
        html = index.read_text(encoding="utf-8")
        assert "词云图" in html
        assert "词频统计" in html
        assert "<script" not in html.lower()
        assert "app.js" not in html.lower()
