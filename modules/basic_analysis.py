"""基础词频统计：字典计数、排序与 jieba 分词。

对应教材第 6 章的文本词频统计与 jieba 中文分词内容。
"""

from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import jieba

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POEMS_CSV = ROOT / "data" / "clean" / "poems.csv"
DEFAULT_IMAGE_DICT_JSON = ROOT / "data" / "config" / "image_dict.json"
DEFAULT_STOPWORDS_TXT = ROOT / "data" / "config" / "stopwords.txt"
DEFAULT_FONT_PATH = ROOT / "assets" / "fonts" / "MaShanZheng-Regular.ttf"

_CHINESE_RE = re.compile(r"[^\u4e00-\u9fff]")
_CHINESE_WORD_RE = re.compile(r"[\u4e00-\u9fff]+")
_DICTIONARY_LOADED = False


@dataclass(frozen=True)
class BasicCorpus:
    """词云与词频统计共用的基础分析结果。"""

    words: list[str]
    counts: list[tuple[str, int]]
    poem_count: int
    author_count: int
    character_count: int
    token_count: int

    @property
    def unique_word_count(self) -> int:
        return len(self.counts)

    @property
    def source_text(self) -> str:
        """教材第 7 章 WordCloud.generate() 使用的空格分词文本。"""
        return " ".join(self.words)


def load_stopwords(path: Path = DEFAULT_STOPWORDS_TXT) -> set[str]:
    """按行读取停用词，返回集合。"""
    if not path.exists():
        return set()
    with path.open("r", encoding="utf-8") as file:
        return {line.strip() for line in file if line.strip()}


def _configure_jieba(image_dict_path: Path) -> set[str]:
    """把意象词加入 jieba 词典，避免“明月”“长安”等词被拆开。"""
    global _DICTIONARY_LOADED
    if not image_dict_path.exists():
        return set()
    with image_dict_path.open("r", encoding="utf-8") as file:
        items = json.load(file)
    image_names = {str(item["image_name"]) for item in items if item.get("image_name")}
    if not _DICTIONARY_LOADED:
        for item in items:
            for alias in item.get("aliases", [item["image_name"]]):
                alias = str(alias).strip()
                if alias:
                    jieba.add_word(alias, freq=3000, tag="nz")
        _DICTIONARY_LOADED = True
    return image_names


def analyze_corpus(
    poems_csv: Path = DEFAULT_POEMS_CSV,
    image_dict_json: Path = DEFAULT_IMAGE_DICT_JSON,
    stopwords_txt: Path = DEFAULT_STOPWORDS_TXT,
) -> BasicCorpus:
    """读取诗词全文，完成分词、过滤、字典计数和降序排序。"""
    if not poems_csv.exists():
        raise FileNotFoundError(f"未找到诗词数据：{poems_csv}")

    jieba.setLogLevel(logging.WARNING)
    image_names = _configure_jieba(image_dict_json)
    stopwords = load_stopwords(stopwords_txt)

    with poems_csv.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError("诗词数据为空，无法统计词频。")

    contents = [str(row.get("content", "")) for row in rows]
    authors = {str(row.get("author", "")).strip() for row in rows}
    authors.discard("")
    full_text = "\n".join(contents)
    clean_text = _CHINESE_RE.sub("", full_text)

    words: list[str] = []
    for token in jieba.lcut(clean_text, cut_all=False):
        word = token.strip()
        if not word or word in stopwords or not _CHINESE_WORD_RE.fullmatch(word):
            continue
        # 单字只保留意象词典中的核心词，避免“之、而、其”一类噪声。
        if len(word) == 1 and word not in image_names:
            continue
        words.append(word)

    # 教材第 6 章：用字典累计词频，再把字典项按次数排序。
    counts: dict[str, int] = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    frequency_items = list(counts.items())
    frequency_items.sort(key=lambda item: (-item[1], item[0]))

    return BasicCorpus(
        words=words,
        counts=frequency_items,
        poem_count=len(rows),
        author_count=len(authors),
        character_count=len(clean_text),
        token_count=len(words),
    )
