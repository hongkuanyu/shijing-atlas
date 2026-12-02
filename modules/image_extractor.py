"""基于意象词典的诗词意象匹配、计数与明细表生成。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from modules.config import CLEAN_DIR, IMAGE_DICT_JSON, IMAGE_STATS_CSV, IMAGES_CSV, POEM_IMAGE_CSV, POEMS_CSV


def load_image_dictionary(path: Path = IMAGE_DICT_JSON) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        items = json.load(handle)
    if not 80 <= len(items) <= 120:
        raise ValueError(f"意象词典应为 80—120 项，当前为 {len(items)} 项")
    return items


def extract_images(poems: pd.DataFrame, dictionary: list[dict] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    dictionary = dictionary or load_image_dictionary()
    image_frame = pd.DataFrame(dictionary)
    rows: list[dict] = []
    for poem in poems.itertuples(index=False):
        content = str(poem.content)
        for image in dictionary:
            name = image["image_name"]
            count = content.count(name)
            if count <= 0:
                continue
            rows.append(
                {
                    "poem_id": poem.poem_id,
                    "image_name": name,
                    "count": count,
                    "position": content.find(name) + 1,
                }
            )
    poem_image = pd.DataFrame(rows, columns=["poem_id", "image_name", "count", "position"])
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    image_frame.to_csv(IMAGES_CSV, index=False, encoding="utf-8-sig")
    poem_image.to_csv(POEM_IMAGE_CSV, index=False, encoding="utf-8-sig")
    return image_frame, poem_image


def write_jieba_dictionary(dictionary: list[dict], path: Path | None = None) -> Path:
    """将意象别名写入 jieba 用户词典，提升古汉语分词稳定性。"""
    path = path or IMAGE_DICT_JSON.parent / "image_words.txt"
    words: set[str] = set()
    for item in dictionary:
        words.update(item.get("aliases", [item["image_name"]]))
    with path.open("w", encoding="utf-8") as handle:
        for word in sorted(words, key=lambda value: (-len(value), value)):
            handle.write(f"{word} 2000 n\n")
    return path


def main() -> None:
    poems = pd.read_csv(POEMS_CSV, encoding="utf-8-sig")
    dictionary = load_image_dictionary()
    images, poem_image = extract_images(poems, dictionary)
    write_jieba_dictionary(dictionary)
    print(f"意象词 {len(images)}，命中记录 {len(poem_image)}，覆盖诗词 {poem_image['poem_id'].nunique()}")
    print(f"输出：{POEM_IMAGE_CSV}")
    print(f"统计入口：{IMAGE_STATS_CSV}")


if __name__ == "__main__":
    main()