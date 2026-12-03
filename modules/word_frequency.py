"""基于 jieba 与意象自定义词典的诗词词频统计。"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from pathlib import Path

import jieba
import pandas as pd

from modules.config import (
    CLEAN_DIR,
    IMAGE_DICT_JSON,
    POEMS_CSV,
    POEM_WORD_FREQUENCY_CSV,
    POET_WORD_FREQUENCY_CSV,
    STOPWORDS_TXT,
    WORD_FREQUENCY_CSV,
)

jieba.setLogLevel(logging.WARNING)
CLEAN_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]")
_DICT_LOADED = False
_IMAGE_NAMES: set[str] = set()


def load_stopwords(path: Path = STOPWORDS_TXT) -> set[str]:
    if not path.exists():
        return set()
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def load_image_words(path: Path = IMAGE_DICT_JSON) -> tuple[list[dict], set[str]]:
    items = json.loads(path.read_text(encoding="utf-8"))
    names = {str(item["image_name"]) for item in items}
    return items, names


def configure_jieba(items: list[dict]) -> None:
    global _DICT_LOADED
    if _DICT_LOADED:
        return
    for item in items:
        for alias in item.get("aliases", [item["image_name"]]):
            alias = str(alias).strip()
            if alias:
                jieba.add_word(alias, freq=3000, tag="nz")
    _DICT_LOADED = True


def tokenize_content(content: str, stopwords: set[str]) -> Counter[str]:
    """统计分词结果；单字词仅保留意象词典中的核心意象。"""
    text = CLEAN_RE.sub("", str(content))
    counts: Counter[str] = Counter()
    for token in jieba.cut(text, cut_all=False):
        word = token.strip()
        if not word or word in stopwords or word.isdigit():
            continue
        if len(word) == 1 and word not in _IMAGE_NAMES:
            continue
        if not re.search(r"[\u4e00-\u9fffA-Za-z]", word):
            continue
        counts[word] += 1
    return counts


def build_word_frequency(poems: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    global _IMAGE_NAMES
    if poems is None:
        poems = pd.read_csv(POEMS_CSV, encoding="utf-8-sig")
    items, _IMAGE_NAMES = load_image_words()
    configure_jieba(items)
    stopwords = load_stopwords()

    rows: list[dict] = []
    for poem in poems.itertuples(index=False):
        counts = tokenize_content(str(poem.content), stopwords)
        for word, count in counts.items():
            rows.append(
                {
                    "poem_id": str(poem.poem_id),
                    "word": word,
                    "count": int(count),
                    "position": str(poem.content).find(word) + 1,
                }
            )
    poem_word = pd.DataFrame(rows, columns=["poem_id", "word", "count", "position"])
    if poem_word.empty:
        raise RuntimeError("词频统计为空，请检查分词与输入文本。")

    merged = poem_word.merge(poems[["poem_id", "author"]], on="poem_id", how="left")
    word_frequency = (
        poem_word.groupby("word", observed=True)
        .agg(count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
        .sort_values(["count", "poem_count"], ascending=False)
        .reset_index(drop=True)
    )
    word_frequency["coverage_rate"] = word_frequency["poem_count"] / max(len(poems), 1)
    word_frequency.insert(0, "rank", range(1, len(word_frequency) + 1))

    poet_word_frequency = (
        merged.groupby(["author", "word"], observed=True)
        .agg(count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
        .sort_values(["author", "count", "poem_count"], ascending=[True, False, False])
    )

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    poem_word.to_csv(POEM_WORD_FREQUENCY_CSV, index=False, encoding="utf-8-sig")
    word_frequency.to_csv(WORD_FREQUENCY_CSV, index=False, encoding="utf-8-sig")
    poet_word_frequency.to_csv(POET_WORD_FREQUENCY_CSV, index=False, encoding="utf-8-sig")
    return poem_word, word_frequency, poet_word_frequency


def main() -> None:
    poem_word, overall, poet_word = build_word_frequency()
    print(f"词频明细：{len(poem_word):,} 行")
    print(f"全局词表：{len(overall):,} 个词")
    print(f"诗人词表：{len(poet_word):,} 行")
    print(overall.head(15)[["word", "count", "poem_count"]].to_string(index=False))


if __name__ == "__main__":
    main()