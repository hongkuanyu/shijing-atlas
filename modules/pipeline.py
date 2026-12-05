"""一键构建清洗数据、意象表和全部分析产物。"""

from __future__ import annotations

import argparse
from pathlib import Path

from modules.analyzer import run_analysis
from modules.collector import collect_poems
from modules.config import IMAGE_DICT_JSON, POEMS_CSV, RAW_DIR
from modules.image_extractor import extract_images, load_image_dictionary, write_jieba_dictionary
from modules.preprocessor import preprocess
from modules.word_frequency import build_word_frequency


def build(force_collect: bool = False, raw_snapshot: Path | None = None) -> dict:
    raw_snapshot = raw_snapshot or RAW_DIR / "poems_raw.json"
    if force_collect:
        collect_poems(RAW_DIR, raw_snapshot)
    if not raw_snapshot.exists():
        raise FileNotFoundError(f"未找到诗文快照：{raw_snapshot}")
    if not IMAGE_DICT_JSON.exists():
        from tools.build_image_dict import main as build_dictionary

        build_dictionary()
    poems = preprocess(raw_snapshot)
    dictionary = load_image_dictionary()
    images, poem_image = extract_images(poems, dictionary)
    write_jieba_dictionary(dictionary)
    poem_word, word_frequency, poet_word_frequency = build_word_frequency(poems)
    result = run_analysis(poems, images, poem_image)
    return {
        "poems": poems,
        "images": images,
        "poem_image": poem_image,
        "poem_word": poem_word,
        "word_frequency": word_frequency,
        "poet_word_frequency": poet_word_frequency,
        **result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild poem atlas analysis data")
    parser.add_argument("--recollect", action="store_true", help="Recollect from local data/raw snapshots")
    parser.add_argument("--from-crawl", action="store_true", help="Use the textbook Requests + BeautifulSoup crawl snapshot")
    args = parser.parse_args()
    raw_snapshot = None
    if args.from_crawl:
        from modules.textbook_crawler import crawl_tang_poems

        crawled_snapshot = RAW_DIR / "textbook_crawl" / "poems_raw.json"
        if not crawled_snapshot.exists():
            crawled_snapshot = crawl_tang_poems()
        raw_snapshot = crawled_snapshot
    result = build(force_collect=args.recollect, raw_snapshot=raw_snapshot)
    print("Analysis complete")
    print(f"Poems: {len(result['poems'])}")
    print(f"Poets: {result['poet_features'].shape[0]}")
    print(f"Images: {len(result['images'])}, active: {int((result['image_stats']['total_count'] > 0).sum())}")
    print(f"Output: {POEMS_CSV}")


if __name__ == "__main__":
    main()