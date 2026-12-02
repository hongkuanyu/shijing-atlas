"""诗词文本清洗、繁简转换、题材分类与主表生成。"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from modules.collector import load_snapshot
from modules.config import (
    CLEAN_DIR,
    PERIOD_ORDER,
    POEMS_CSV,
    TITLE_THEME_HINTS,
    THEME_ORDER,
    THEME_RULES,
)

try:
    from opencc import OpenCC

    _T2S = OpenCC("t2s")
except Exception:  # pragma: no cover - 仅在缺少 OpenCC 时兜底
    _T2S = None

AUTHOR_FALLBACK = {
    "李白": "李白", "杜甫": "杜甫", "王維": "王维", "孟浩然": "孟浩然",
    "韋應物": "韦应物", "劉長卿": "刘长卿", "岑參": "岑参", "王昌齡": "王昌龄",
    "李商隱": "李商隐", "杜牧": "杜牧", "白居易": "白居易", "元稹": "元稹",
    "柳宗元": "柳宗元", "韓愈": "韩愈", "李賀": "李贺", "駱賓王": "骆宾王",
    "王勃": "王勃", "陳子昂": "陈子昂", "張九齡": "张九龄", "高適": "高适",
}

PUNCT_RE = re.compile(r"[\s\u3000，。！？；：、“”‘’《》〈〉（）【】…—·,.!?;:'\"()\[\]{}<>/\\|~`@#$%^&*_+=-]+")


def to_simplified(text: str) -> str:
    if not text:
        return ""
    if _T2S is not None:
        return _T2S.convert(text)
    return AUTHOR_FALLBACK.get(text, text)


def clean_line(text: str) -> str:
    text = to_simplified(str(text)).replace("\ufeff", "")
    text = text.replace("......", "……").replace("...", "……")
    text = re.sub(r"[ \t\u3000]+", "", text)
    return text.strip()


def visible_char_count(text: str) -> int:
    return len(PUNCT_RE.sub("", text))


def infer_theme(tags: list[str], title: str, content: str) -> str:
    normalized_tags = [to_simplified(str(tag)) for tag in tags]
    tag_text = "|".join(normalized_tags)
    scores: Counter[str] = Counter()
    for theme, keywords in THEME_RULES.items():
        scores[theme] += sum(3 for keyword in keywords if keyword in tag_text)
    title_text = to_simplified(title)
    for theme, keywords in TITLE_THEME_HINTS.items():
        scores[theme] += sum(1 for keyword in keywords if keyword in title_text)
    body_text = to_simplified(content)
    body_hints = {
        "边塞征战": ("烽火", "将军", "征人", "玉门", "沙场", "胡马"),
        "送别怀友": ("送君", "别君", "故人", "离歌", "折柳"),
        "思乡怀人": ("故乡", "故园", "思归", "望乡", "乡书"),
        "山水田园": ("青山", "流水", "空山", "田园", "白云"),
        "羁旅愁思": ("羁旅", "漂泊", "孤舟", "客愁", "独夜"),
        "爱情宫怨": ("相思", "美人", "红颜", "青楼", "蛾眉"),
        "咏物怀古": ("怀古", "古人", "旧国", "兴亡", "遗迹"),
    }
    for theme, keywords in body_hints.items():
        scores[theme] += sum(1 for keyword in keywords if keyword in body_text)
    if not scores:
        return "羁旅愁思"
    return max(THEME_ORDER, key=lambda theme: (scores[theme], -THEME_ORDER.index(theme)))


def preprocess(raw_path: Path | None = None) -> pd.DataFrame:
    records = load_snapshot(raw_path)
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for index, item in enumerate(records, start=1):
        paragraphs = item.get("paragraphs") or item.get("content") or []
        if isinstance(paragraphs, str):
            paragraphs = [paragraphs]
        lines = [clean_line(line) for line in paragraphs]
        lines = [line for line in lines if line]
        content = "\n".join(lines)
        title = clean_line(item.get("title", "无题")) or "无题"
        author = to_simplified(str(item.get("author", "佚名")).strip())
        key = (title, content)
        if not content or visible_char_count(content) < 8 or key in seen:
            continue
        seen.add(key)
        period = to_simplified(str(item.get("period", "盛唐")))
        tags = [to_simplified(str(tag)) for tag in item.get("tags", []) or []]
        rows.append(
            {
                "poem_id": f"P{index:04d}",
                "title": title,
                "author": author,
                "dynasty": "唐",
                "period": period if period in PERIOD_ORDER else "盛唐",
                "content": content,
                "char_count": visible_char_count(content),
                "theme": infer_theme(tags, title, content),
                "tags": " / ".join(tags),
                "source": item.get("source", "chinese-poetry"),
            }
        )
    frame = pd.DataFrame(rows)
    frame = frame.drop_duplicates(subset=["title", "content"]).reset_index(drop=True)
    frame["poem_id"] = [f"P{i:04d}" for i in range(1, len(frame) + 1)]
    frame["period"] = pd.Categorical(frame["period"], categories=PERIOD_ORDER, ordered=True)
    frame["theme"] = pd.Categorical(frame["theme"], categories=THEME_ORDER, ordered=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    frame.to_csv(POEMS_CSV, index=False, encoding="utf-8-sig")
    return frame


def main() -> None:
    frame = preprocess()
    print(f"清洗完成：{len(frame)} 首，{frame['author'].nunique()} 位诗人")
    print(frame["theme"].value_counts().to_string())
    print(json.dumps({"output": str(POEMS_CSV)}, ensure_ascii=False))


if __name__ == "__main__":
    main()