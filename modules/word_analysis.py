"""词频统计、覆盖与共现分析。负责人：洪宽煜。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations

import pandas as pd

MEASURE_LABELS = {
    "count": "出现次数",
    "poem": "覆盖作品数",
    "per1000": "每千字频次",
}


def build_word_category_map(images: pd.DataFrame) -> dict[str, str]:
    """返回意象词到类别的映射；未收录词归入“一般词语”。"""
    return {str(row.image_name): str(row.category) for row in images.itertuples(index=False)}


def filtered_poem_words(poems: pd.DataFrame, poem_word: pd.DataFrame) -> pd.DataFrame:
    """只保留当前筛选作品对应的词频明细。"""
    poem_ids = set(poems["poem_id"].astype(str))
    if poem_word.empty or not poem_ids:
        return poem_word.iloc[0:0].copy()
    return poem_word[poem_word["poem_id"].astype(str).isin(poem_ids)].copy()


def build_word_stats(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    measure: str = "poem",
    image_only: bool = True,
    query: str = "",
    sort_desc: bool = True,
    limit: int | None = None,
) -> pd.DataFrame:
    """按当前作品范围计算词频、覆盖率、每千字频次和类别。"""
    if measure not in MEASURE_LABELS:
        raise ValueError(f"不支持的统计口径：{measure}")
    subset = filtered_poem_words(poems, poem_word)
    if subset.empty:
        return pd.DataFrame(
            columns=[
                "rank", "word", "count", "poem_count", "coverage_rate",
                "per_1000", "category", "is_image", "score",
            ]
        )
    category_map = build_word_category_map(images)
    if image_only:
        subset = subset[subset["word"].astype(str).isin(category_map)]
    query = str(query).strip()
    if query:
        subset = subset[subset["word"].astype(str).str.contains(query, regex=False)]
    if subset.empty:
        return pd.DataFrame(
            columns=[
                "rank", "word", "count", "poem_count", "coverage_rate",
                "per_1000", "category", "is_image", "score",
            ]
        )
    total_poems = max(int(poems["poem_id"].nunique()), 1)
    total_chars = max(float(poems["char_count"].sum()), 1.0)
    stats = (
        subset.groupby("word", observed=True)
        .agg(count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
    )
    stats["coverage_rate"] = stats["poem_count"] / total_poems
    stats["per_1000"] = stats["count"] / total_chars * 1000
    stats["category"] = stats["word"].map(category_map).fillna("一般词语")
    stats["is_image"] = stats["word"].isin(category_map)
    measure_column = {"count": "count", "poem": "poem_count", "per1000": "per_1000"}[measure]
    stats["score"] = stats[measure_column].astype(float)
    stats = stats.sort_values(
        ["score", "count", "poem_count", "word"],
        ascending=[not sort_desc, False, False, True],
    ).reset_index(drop=True)
    stats.insert(0, "rank", range(1, len(stats) + 1))
    if limit is not None:
        stats = stats.head(max(int(limit), 1)).copy()
    return stats


def word_cloud_data(stats: pd.DataFrame, max_words: int = 70) -> pd.DataFrame:
    """词云与柱状图共享同一份词频数据，仅限制展示数量。"""
    if stats.empty:
        return stats.copy()
    return stats.head(max(1, int(max_words))).copy()


def word_detail(
    word: str,
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    limit: int = 5,
) -> dict:
    """返回选中词统计、代表诗词和常见共现词。"""
    stats = build_word_stats(poems, poem_word, images, measure="count", image_only=False, limit=None)
    row = stats[stats["word"] == word]
    subset = filtered_poem_words(poems, poem_word)
    word_rows = subset[subset["word"] == word]
    poem_ids = set(word_rows["poem_id"].astype(str))
    representative = (
        word_rows.assign(poem_id=word_rows["poem_id"].astype(str))
        .groupby("poem_id", observed=True)["count"].sum()
        .sort_values(ascending=False)
        .head(limit)
        .reset_index()
    )
    representative = representative.merge(poems[["poem_id", "title", "author", "period", "content"]], on="poem_id", how="left")
    co_rows = subset[subset["poem_id"].astype(str).isin(poem_ids) & (subset["word"] != word)]
    if co_rows.empty:
        cooccurring = pd.DataFrame(columns=["word", "poem_count", "category"])
    else:
        cooccurring = (
            co_rows.groupby("word", observed=True)["poem_id"]
            .nunique()
            .sort_values(ascending=False)
            .head(limit)
            .reset_index(name="poem_count")
        )
        category_map = build_word_category_map(images)
        cooccurring["category"] = cooccurring["word"].map(category_map).fillna("一般词语")
    return {
        "stats": row.iloc[0].to_dict() if not row.empty else None,
        "poems": representative,
        "cooccurring": cooccurring,
    }


def compare_poets_words(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    poets: list[str],
    measure: str = "poem",
    top_n: int = 12,
) -> tuple[pd.DataFrame, dict[str, list[str]], dict[str, list[str]]]:
    """比较 2—3 位诗人的词频，并返回共同与独有高频词。"""
    rows = []
    top_sets: dict[str, set[str]] = {}
    for poet in poets:
        poet_poems = poems[poems["author"] == poet]
        stats = build_word_stats(poet_poems, poem_word, images, measure=measure, image_only=True, limit=None)
        top_sets[poet] = set(stats.head(top_n)["word"].astype(str))
        for row in stats.head(top_n).itertuples(index=False):
            rows.append(
                {
                    "poet": poet,
                    "word": row.word,
                    "score": float(row.score),
                    "count": int(row.count),
                    "poem_count": int(row.poem_count),
                    "coverage_rate": float(row.coverage_rate),
                    "per_1000": float(row.per_1000),
                    "category": row.category,
                }
            )
    common = set.intersection(*top_sets.values()) if top_sets else set()
    unique = {poet: sorted(top_sets[poet] - set().union(*(top_sets[other] for other in top_sets if other != poet))) for poet in top_sets}
    return pd.DataFrame(rows), {poet: sorted(top_sets[poet] & common) for poet in top_sets}, unique


def period_word_trends(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    words: list[str],
    measure: str = "coverage",
) -> pd.DataFrame:
    """计算指定词在四个时期的覆盖率和每千字频次，并附样本量。"""
    rows = []
    category_map = build_word_category_map(images)
    for period in ["初唐", "盛唐", "中唐", "晚唐"]:
        period_poems = poems[poems["period"] == period]
        total_poems = max(int(period_poems["poem_id"].nunique()), 1)
        total_chars = max(float(period_poems["char_count"].sum()), 1.0)
        subset = filtered_poem_words(period_poems, poem_word)
        for word in words:
            word_rows = subset[subset["word"] == word]
            count = int(word_rows["count"].sum())
            poem_count = int(word_rows["poem_id"].nunique())
            rows.append(
                {
                    "period": period,
                    "word": word,
                    "sample_size": int(period_poems["poem_id"].nunique()),
                    "count": count,
                    "poem_count": poem_count,
                    "coverage_rate": poem_count / total_poems,
                    "per_1000": count / total_chars * 1000,
                    "category": category_map.get(word, "一般词语"),
                    "metric": (poem_count / total_poems) if measure == "coverage" else (count / total_chars * 1000),
                }
            )
    return pd.DataFrame(rows)


def generate_word_insights(
    stats: pd.DataFrame,
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    selected_word: str | None = None,
) -> list[dict[str, str]]:
    """从当前筛选数据动态生成 3—5 条词频洞察。"""
    if stats.empty:
        return []
    insights: list[dict[str, str]] = []
    top = stats.iloc[0]
    insights.append(
        {
            "title": "覆盖率最高的词",
            "text": f"{top['word']} 覆盖 {int(top['poem_count'])} 首作品，覆盖率为 {top['coverage_rate']:.1%}。",
        }
    )
    total_image_hits = stats["count"].sum()
    natural_hits = stats.loc[stats["category"] == "自然", "count"].sum()
    if total_image_hits:
        insights.append(
            {
                "title": "自然类意象占比",
                "text": f"自然类意象词占当前词频总次数的 {natural_hits / total_image_hits:.1%}。",
            }
        )
    word = selected_word or str(top["word"])
    genre = word_detail(word, poems, poem_word, images, limit=5)
    if not genre["cooccurring"].empty:
        pair = genre["cooccurring"].iloc[0]
        insights.append(
            {
                "title": "常见共现组合",
                "text": f"“{word}”与“{pair['word']}”在 {int(pair['poem_count'])} 首作品中共同出现。",
            }
        )
    authors = poems["author"].value_counts().head(2).index.tolist()
    if len(authors) == 2 and word:
        author_rows = []
        for author in authors:
            author_poems = poems[poems["author"] == author]
            author_stats = build_word_stats(author_poems, poem_word, images, measure="per1000", image_only=False, limit=None)
            row = author_stats[author_stats["word"] == word]
            if not row.empty:
                author_rows.append((author, float(row.iloc[0]["per_1000"])))
        if len(author_rows) == 2 and author_rows[0][1] != author_rows[1][1]:
            first, second = sorted(author_rows, key=lambda item: item[1], reverse=True)
            insights.append(
                {
                    "title": "诗人用词差异",
                    "text": f"{first[0]}使用“{word}”的每千字频次为 {first[1]:.2f}，高于{second[0]}的 {second[1]:.2f}。",
                }
            )
    trend = period_word_trends(poems, poem_word, images, [word], measure="coverage")
    if not trend.empty:
        high = trend.sort_values("coverage_rate", ascending=False).iloc[0]
        low = trend.sort_values("coverage_rate", ascending=True).iloc[0]
        if high["coverage_rate"] > low["coverage_rate"] and high["sample_size"] and low["sample_size"]:
            insights.append(
                {
                    "title": "时期变化",
                    "text": f"“{word}”在{high['period']}的覆盖率为 {high['coverage_rate']:.1%}，比{low['period']}高 {(high['coverage_rate'] - low['coverage_rate']) * 100:.1f} 个百分点。",
                }
            )
    return insights[:5]