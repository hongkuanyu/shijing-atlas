"""用 Python 生成 GitHub Pages 静态站点：只包含词云图和词频统计。"""

from __future__ import annotations

import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.basic_analysis import DEFAULT_FONT_PATH, analyze_corpus
from modules.basic_site import write_static_site
from modules.basic_wordcloud import create_wordcloud

SITE_DIR = ROOT / "docs"
ASSETS_DIR = SITE_DIR / "assets"


def _write_frequency_csv(corpus, output_path: Path) -> None:
    """按教材第 7 章文件写入方法保存词频统计结果。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["排名", "词语", "出现次数"])
        for rank, (word, count) in enumerate(corpus.counts, start=1):
            writer.writerow([rank, word, count])


def main() -> None:
    corpus = analyze_corpus()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    create_wordcloud(corpus.words, ASSETS_DIR / "wordcloud.png")
    _write_frequency_csv(corpus, ASSETS_DIR / "word_frequency.csv")
    shutil.copy2(DEFAULT_FONT_PATH, ASSETS_DIR / DEFAULT_FONT_PATH.name)

    index_path = write_static_site(corpus, SITE_DIR)
    print(f"词云图：{ASSETS_DIR / 'wordcloud.png'}")
    print(f"词频表：{ASSETS_DIR / 'word_frequency.csv'}")
    print(f"网页：{index_path}")
    print(f"统计：{corpus.poem_count} 首 / {corpus.author_count} 位诗人 / {corpus.token_count:,} 个有效词次")


if __name__ == "__main__":
    main()
