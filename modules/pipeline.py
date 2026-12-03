"""一键构建清洗数据、意象表和全部分析产物。"""

from __future__ import annotations

import argparse

from modules.analyzer import run_analysis
from modules.collector import collect_poems
from modules.config import IMAGE_DICT_JSON, POEMS_CSV, RAW_DIR
from modules.image_extractor import extract_images, load_image_dictionary, write_jieba_dictionary
from modules.preprocessor import preprocess
from modules.word_frequency import build_word_frequency


def build(force_collect: bool = False) -> dict:
    raw_snapshot = RAW_DIR / "poems_raw.json"
    if force_collect or not raw_snapshot.exists():
        collect_poems(RAW_DIR, raw_snapshot)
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
    parser = argparse.ArgumentParser(description="重建诗境图谱全部本地数据")
    parser.add_argument("--recollect", action="store_true", help="从 data/raw 重新采集代表诗人快照")
    args = parser.parse_args()
    result = build(force_collect=args.recollect)
    print("构建完成")
    print(f"诗词：{len(result['poems'])}")
    print(f"诗人：{result['poet_features'].shape[0]}")
    print(f"意象：{len(result['images'])}（命中 {int((result['image_stats']['total_count'] > 0).sum())}）")
    print(f"主表：{POEMS_CSV}")


if __name__ == "__main__":
    main()