"""从本地 chinese-poetry 快照采集代表诗人作品。

项目默认离线运行。将 chinese-poetry 的 `poet.tang.*.json` 或
`唐诗三百首.json` 放入 data/raw 后，执行本模块即可重新生成
data/raw/poems_raw.json。运行时不访问网络。
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from modules.config import RAW_DIR, REPRESENTATIVE_POETS

SOURCE_NAME = "chinese-poetry"


def _read_json(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, list) else []


def _poem_key(poem: dict) -> tuple[str, str]:
    title = str(poem.get("title", "")).strip()
    paragraphs = poem.get("paragraphs") or poem.get("content") or []
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    body = "".join(str(line).strip() for line in paragraphs)
    return title, body


def _source_files(raw_dir: Path) -> list[Path]:
    tang = sorted(raw_dir.glob("poet.tang.*.json"))
    tang300 = raw_dir / "tang300.json"
    files = list(tang)
    if tang300.exists():
        # 唐诗三百首优先，确保名篇进入快照。
        files.insert(0, tang300)
    return files


def collect_poems(raw_dir: Path = RAW_DIR, output_path: Path | None = None) -> list[dict]:
    """按代表诗人列表和配额采集、去重并保存本地快照。"""
    output_path = output_path or raw_dir / "poems_raw.json"
    quota = {name: info[2] for name, info in REPRESENTATIVE_POETS.items()}
    selected: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, set[tuple[str, str]]] = defaultdict(set)

    for path in _source_files(raw_dir):
        for poem in _read_json(path):
            author = str(poem.get("author", "")).strip()
            if author not in quota or len(selected[author]) >= quota[author]:
                continue
            key = _poem_key(poem)
            body = key[1]
            if len(body) < 8 or key in seen[author]:
                continue
            seen[author].add(key)
            record = dict(poem)
            record["source"] = SOURCE_NAME
            record["period"] = REPRESENTATIVE_POETS[author][1]
            selected[author].append(record)

    poems: list[dict] = []
    for author in REPRESENTATIVE_POETS:
        poems.extend(selected.get(author, []))

    if len(poems) < 300:
        raise RuntimeError(f"仅采集到 {len(poems)} 首，未达到 300 首验收线。")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(poems, handle, ensure_ascii=False, indent=2)

    manifest = {
        "source": SOURCE_NAME,
        "source_url": "https://github.com/chinese-poetry/chinese-poetry",
        "license_note": "原始数据版权归原项目及相应整理者所有，本项目仅用于课程学习。",
        "poem_count": len(poems),
        "author_count": len({item["author"] for item in poems}),
        "files_used": [path.name for path in _source_files(raw_dir)],
    }
    with (raw_dir / "source_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    return poems


def load_snapshot(path: Path | None = None) -> list[dict]:
    path = path or RAW_DIR / "poems_raw.json"
    if not path.exists():
        return collect_poems()
    return _read_json(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="采集本地唐诗快照")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--output", type=Path, default=RAW_DIR / "poems_raw.json")
    args = parser.parse_args()
    poems = collect_poems(args.raw_dir, args.output)
    print(f"已写入 {len(poems)} 首诗词 -> {args.output}")


if __name__ == "__main__":
    main()