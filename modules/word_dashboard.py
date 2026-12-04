"""词频与词云独立核心页面。"""

from __future__ import annotations

import html
from math import sqrt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.config import BLUE, CINNABAR, GOLD, INK, INK_SOFT, MOSS, PAPER, PERIOD_ORDER
from modules.word_analysis import (
    build_word_stats,
    compare_poets_words,
    filtered_poem_words,
    generate_word_insights,
    period_word_trends,
    word_cloud_data,
    word_detail,
)
from modules.wordcloud_service import build_wordcloud_layout, generate_wordcloud_png

PLOT_CONFIG = {"displayModeBar": False, "responsive": True}
MEASURE_LABELS = {"count": "出现次数", "poem": "覆盖作品数", "per1000": "每千字频次"}
LABEL_MEASURES = {label: key for key, label in MEASURE_LABELS.items()}
CATEGORY_COLOR_FALLBACK = {
    "自然": MOSS,
    "情感": CINNABAR,
    "器物": GOLD,
    "地点": BLUE,
    "生物": "#8b6e50",
    "草木": "#72805e",
    "一般词语": "#8b8375",
}


def _section(title: str, caption: str = "") -> None:
    st.markdown(
        f'<div class="section-heading"><span>{html.escape(title)}</span><small>{html.escape(caption)}</small></div>',
        unsafe_allow_html=True,
    )


def _note(text: str) -> None:
    st.markdown(f'<div class="note">{html.escape(text)}</div>', unsafe_allow_html=True)


def _empty(text: str) -> None:
    st.markdown(f'<div class="empty-state">{html.escape(text)}</div>', unsafe_allow_html=True)


def _download_csv(frame: pd.DataFrame, label: str, filename: str, key: str) -> None:
    st.download_button(label, frame.to_csv(index=False).encode("utf-8-sig"), file_name=filename, mime="text/csv", key=key)


def _plot_layout(fig: go.Figure, height: int = 520, showlegend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Noto Serif SC, Songti SC, SimSun, serif", "color": INK, "size": 14},
        margin={"l": 30, "r": 20, "t": 42, "b": 35},
        showlegend=showlegend,
        legend={"orientation": "h", "y": 1.06, "x": 0, "font": {"size": 12}, "bgcolor": "rgba(0,0,0,0)"},
        title={"font": {"size": 19, "family": "Noto Serif SC, Songti SC, SimSun, serif"}, "x": 0.01, "xanchor": "left"},
        hoverlabel={"bgcolor": "#fffaf0", "font": {"family": "Noto Serif SC, Songti SC, SimSun, serif", "color": INK}},
    )
    fig.update_xaxes(gridcolor="rgba(31,29,26,.08)", zeroline=False, linecolor="rgba(31,29,26,.22)")
    fig.update_yaxes(gridcolor="rgba(31,29,26,.05)", zeroline=False, linecolor="rgba(31,29,26,.22)")
    return fig


@st.cache_data(show_spinner=False)
def _cached_word_stats(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    measure: str,
    image_only: bool,
    query: str,
    sort_desc: bool,
) -> pd.DataFrame:
    """缓存当前筛选范围的完整词频统计。"""
    return build_word_stats(poems, poem_word, images, measure, image_only, query, sort_desc, None)


@st.cache_data(show_spinner=False)
def _cached_cloud_layout(freq_items: tuple[tuple[str, float], ...], category_items: tuple[tuple[str, str], ...], max_words: int) -> pd.DataFrame:
    """缓存词云布局坐标。"""
    return build_wordcloud_layout(dict(freq_items), dict(category_items), max_words=max_words)


@st.cache_data(show_spinner=False)
def _cached_cloud_png(freq_items: tuple[tuple[str, float], ...], category_items: tuple[tuple[str, str], ...], max_words: int) -> bytes | None:
    """缓存词云 PNG 导出图。"""
    return generate_wordcloud_png(dict(freq_items), dict(category_items), max_words=max_words)


@st.cache_data(show_spinner=False)
def _cached_word_detail(word: str, poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame, limit: int) -> dict:
    """缓存选中词的统计、代表诗词与共现词。"""
    return word_detail(word, poems, poem_word, images, limit)


@st.cache_data(show_spinner=False)
def _cached_poet_compare(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    poets: tuple[str, ...],
    measure: str,
    top_n: int,
) -> tuple[pd.DataFrame, dict[str, list[str]], dict[str, list[str]]]:
    """缓存诗人词频对比结果。"""
    return compare_poets_words(poems, poem_word, images, list(poets), measure, top_n)


@st.cache_data(show_spinner=False)
def _cached_period_trends(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame, words: tuple[str, ...], measure: str) -> pd.DataFrame:
    """缓存词频时期趋势。"""
    return period_word_trends(poems, poem_word, images, list(words), measure)


def _restore_all_data() -> None:
    """恢复全部顶部筛选器和当前词选择。"""
    for key in ["f_dynasty", "f_period", "f_author", "f_theme"]:
        st.session_state[key] = "全部"
    st.session_state["selected_word"] = None
    st.session_state["word_query"] = ""
    st.session_state["word_compare_poets"] = []
    st.session_state["word_trend_words"] = []


def _category_color(category: str) -> str:
    return CATEGORY_COLOR_FALLBACK.get(category, GOLD)


def _handle_word_click(event: object) -> None:
    """从 Plotly 点选事件中同步共享选中词。"""
    try:
        points = event.get("selection", {}).get("points", [])
        if points:
            custom = points[0].get("customdata")
            word = custom[0] if isinstance(custom, (list, tuple)) else custom
            if word and st.session_state.get("selected_word") != word:
                st.session_state["selected_word"] = str(word)
                st.rerun()
    except Exception:
        return


def _render_word_cloud(stats: pd.DataFrame, measure: str, selected_word: str) -> None:
    """渲染可悬停、可点击的分类词云。"""
    cloud_stats = word_cloud_data(stats, max_words=55 if len(stats) > 50 else len(stats))
    if cloud_stats.empty:
        _empty("当前筛选范围没有可展示词云。")
        return
    freq_items = tuple((str(row.word), float(row.score)) for row in cloud_stats.itertuples(index=False))
    category_items = tuple((str(row.word), str(row.category)) for row in cloud_stats.itertuples(index=False))
    layout = _cached_cloud_layout(freq_items, category_items, max_words=len(cloud_stats))
    if layout.empty:
        _empty("词云布局生成失败，请调整 Top N 或筛选范围。")
        return
    layout = layout.merge(
        cloud_stats[["word", "count", "poem_count", "coverage_rate", "per_1000", "rank"]],
        on="word",
        how="left",
    )
    max_font = max(float(layout["font_size"].max()), 1.0)
    fig = go.Figure()
    for category, group in layout.groupby("category", observed=True):
        colors = [CINNABAR if word == selected_word else _category_color(category) for word in group["word"]]
        sizes = [
            max(10.0, min(56.0, float(size) * 0.30 + (2.5 if word == selected_word else 0.0)))
            for word, size in zip(group["word"], group["font_size"])
        ]
        fig.add_trace(
            go.Scatter(
                x=group["x"],
                y=group["y"],
                mode="text",
                text=group["word"],
                name=category,
                textfont={"size": sizes, "color": colors},
                customdata=np.stack(
                    [group["word"], group["count"], group["poem_count"], group["coverage_rate"], group["per_1000"]],
                    axis=-1,
                ),
                hovertemplate=(
                    f"<b>%{{customdata[0]}}</b><br>{html.escape(category)}<br>"
                    "出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首<br>"
                    "覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<extra></extra>"
                ),
            )
        )
    fig.update_layout(
        title="",
        xaxis={"visible": False, "range": [0, 1]},
        yaxis={"visible": False, "range": [0, 1], "scaleanchor": "x"},
        hovermode="closest",
    )
    _plot_layout(fig, 610, False)
    event = st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, on_select="rerun", selection_mode="points", key="word_cloud_click")
    _handle_word_click(event)
    legend = "".join(
        f'<span class="image-chip" style="border-color:{_category_color(cat)};color:{_category_color(cat)}">{html.escape(cat)}</span>'
        for cat in layout["category"].drop_duplicates().tolist()
    )
    st.markdown(f'<div class="word-legend">{legend}</div>', unsafe_allow_html=True)
    png = _cached_cloud_png(freq_items, category_items, max_words=len(cloud_stats))
    if png:
        st.download_button("导出词云 PNG", png, file_name="word_cloud.png", mime="image/png", key="download_word_cloud_png")


def _render_word_bar(stats: pd.DataFrame, measure: str, selected_word: str, top_n: int) -> None:
    """渲染与词云共享数据的 Top 词频横向柱状图。"""
    top = stats.head(top_n).sort_values("score")
    if top.empty:
        _empty("当前筛选范围没有可展示词频。")
        return
    colors = [CINNABAR if word == selected_word else _category_color(category) for word, category in zip(top["word"], top["category"])]
    text = [
        f"{int(rank)}. {row.score:.2f}"
        for rank, row in zip(top["rank"], top.itertuples(index=False))
    ]
    fig = go.Figure(
        go.Bar(
            x=top["score"],
            y=top["word"],
            orientation="h",
            marker={"color": colors},
            text=text,
            textposition="outside",
            cliponaxis=False,
            customdata=np.stack([top["word"], top["count"], top["poem_count"], top["coverage_rate"], top["per_1000"], top["category"]], axis=-1),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首<br>"
                "覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<br>%{customdata[5]}<extra></extra>"
            ),
        )
    )
    fig.update_layout(title=f"Top {top_n} · {MEASURE_LABELS[measure]}", xaxis_title=MEASURE_LABELS[measure])
    _plot_layout(fig, 590, False)
    event = st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, on_select="rerun", selection_mode="points", key="word_bar_click")
    _handle_word_click(event)


def _render_word_detail(chosen: str, stats: pd.DataFrame, poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame) -> None:
    """显示选中词统计、代表诗词和共现词。"""
    detail = _cached_word_detail(chosen, poems, poem_word, images, 5)
    row = detail.get("stats")
    if not row:
        _empty("选中词在当前筛选范围中不存在。")
        return
    _section(f"选中词：{chosen}", "WORD DETAIL")
    st.markdown(
        f'<div class="word-detail-head"><span class="image-chip" style="border-color:{_category_color(row["category"])};color:{_category_color(row["category"])}">{html.escape(row["category"])}</span>'
        f'<strong>{html.escape(chosen)}</strong></div>'
        f'<div class="word-summary-grid">'
        f'<div class="word-summary-item"><span>出现次数</span><b>{int(row["count"]):,}</b></div>'
        f'<div class="word-summary-item"><span>覆盖作品</span><b>{int(row["poem_count"]):,}</b></div>'
        f'<div class="word-summary-item"><span>覆盖率</span><b>{float(row["coverage_rate"]):.1%}</b></div>'
        f'<div class="word-summary-item"><span>每千字频次</span><b>{float(row["per_1000"]):.2f}</b></div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.35, 1])
    with left:
        _section("代表诗词", "REPRESENTATIVE POEMS")
        poem_table = detail["poems"][["title", "author", "period", "content"]].copy()
        poem_table["content"] = poem_table["content"].astype(str).str.replace("\n", " ", regex=False).str.slice(0, 34) + "…"
        st.dataframe(poem_table.rename(columns={"title": "诗题", "author": "诗人", "period": "时期", "content": "正文节选"}), use_container_width=True, hide_index=True, height=230)
        _download_csv(poem_table, "导出代表诗词 CSV", f"{chosen}_representative_poems.csv", "download_word_detail_poems")
    with right:
        _section("常见共现词", "CO-OCCURRENCE")
        co = detail["cooccurring"]
        if co.empty:
            _empty("没有达到条件的共现词。")
        else:
            st.dataframe(co.rename(columns={"word": "词语", "poem_count": "共现作品", "category": "类别"}), use_container_width=True, hide_index=True, height=230)
        _note("共现作品数表示：同一首作品中同时出现该词与共现词的作品数量。")

def _render_insights(insights: list[dict[str, str]]) -> None:
    """渲染当前数据动态生成的词频洞察。"""
    _section("自动洞察", "AUTO INSIGHTS")
    if not insights:
        _empty("当前范围数据不足，暂无法生成洞察。")
        return
    cards = "".join(
        f'<div class="insight-card"><strong>{html.escape(item["title"])}</strong><span>{html.escape(item["text"])}</span></div>'
        for item in insights
    )
    st.markdown(f'<div class="insight-grid">{cards}</div>', unsafe_allow_html=True)


def _render_poet_comparison(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame, measure: str) -> None:
    """比较 2—3 位诗人的高频词与覆盖率差异。"""
    _section("诗人词频对比", "POET WORD COMPARISON")
    authors = sorted(poems["author"].unique().tolist())
    if len(authors) < 2:
        _empty("当前筛选只剩 1 位诗人，至少需要 2 位才能对比。")
        return
    default = poems["author"].value_counts().head(3).index.tolist()
    poets = st.multiselect("选择 2—3 位诗人", authors, default=default, max_selections=3, key="word_compare_poets")
    if len(poets) < 2:
        _empty("请至少选择两位诗人进行词频对比。")
        return
    top_n = st.slider("对比词数", 5, 20, 12, key="word_compare_top_n")
    long, common, unique = _cached_poet_compare(poems, poem_word, images, tuple(poets), measure, top_n)
    if long.empty:
        _empty("所选诗人没有可比较的词频数据。")
        return
    word_order = long.groupby("word", observed=True)["score"].sum().sort_values(ascending=True).index.tolist()
    fig = go.Figure()
    colors = [CINNABAR, MOSS, GOLD]
    for index, poet in enumerate(poets):
        subset = long[long["poet"] == poet].set_index("word")["score"].reindex(word_order, fill_value=0)
        fig.add_trace(
            go.Bar(
                name=poet,
                x=subset.values,
                y=word_order,
                orientation="h",
                marker_color=colors[index % len(colors)],
                hovertemplate=f"{html.escape(poet)}<br>%{{y}}：%{{x:.2f}}<extra></extra>",
            )
        )
    fig.update_layout(title=f"诗人词频对比 · {MEASURE_LABELS[measure]}", barmode="group")
    _plot_layout(fig, 520, True)
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
    common_text = "；".join(f"{poet}共同词：{' / '.join(words) if words else '无'}" for poet, words in common.items())
    unique_text = "；".join(f"{poet}独有词：{' / '.join(words) if words else '无'}" for poet, words in unique.items())
    _note(common_text + "。" + unique_text + "。")
    _download_csv(long, "导出诗人词频对比 CSV", "poet_word_comparison.csv", "download_poet_word_comparison")


def _render_period_trends(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame, stats: pd.DataFrame, chosen: str) -> None:
    """展示 1—6 个词在四个时期的覆盖率或每千字频次。"""
    _section("时期词频趋势", "PERIOD WORD TREND")
    available = stats.head(20)["word"].tolist()
    if not available:
        _empty("当前范围没有可用于趋势分析的词。")
        return
    default = []
    for word in [chosen, *available]:
        if word not in default:
            default.append(word)
        if len(default) >= min(3, len(available)):
            break
    words = st.multiselect("选择 1—6 个词", available, default=default, max_selections=6, key="word_trend_words")
    if not words:
        _empty("请至少选择一个词查看时期趋势。")
        return
    measure_label = st.radio("趋势口径", ["覆盖率", "每千字频次"], horizontal=True, key="word_trend_measure")
    measure = "coverage" if measure_label == "覆盖率" else "per1000"
    trend = _cached_period_trends(poems, poem_word, images, tuple(words), measure)
    if trend.empty:
        _empty("当前范围没有可展示的时期词频数据。")
        return
    sample_sizes = trend.groupby("period", observed=True)["sample_size"].max().reindex(PERIOD_ORDER, fill_value=0)
    x_labels = [f"{period} n={int(sample_sizes[period])}" for period in PERIOD_ORDER]
    fig = go.Figure()
    colors = [CINNABAR, MOSS, GOLD, BLUE, "#7d4337", "#4f6652"]
    for index, word in enumerate(words):
        subset = trend[trend["word"] == word].set_index("period").reindex(PERIOD_ORDER)
        values = subset["metric"].fillna(0).values
        if measure == "coverage":
            values = values * 100
        fig.add_trace(
            go.Scatter(
                x=x_labels,
                y=values,
                mode="lines+markers",
                name=word,
                line={"color": colors[index % len(colors)], "width": 2.2},
                marker={"size": 7},
                hovertemplate=f"{html.escape(word)}<br>%{{x}}<br>%{{y:.2f}}{'%' if measure == 'coverage' else ''}<extra></extra>",
            )
        )
    fig.update_layout(title=f"时期词频变化 · {measure_label}", yaxis_title=measure_label)
    _plot_layout(fig, 460, True)
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
    _download_csv(trend, "导出时期词频趋势 CSV", "period_word_trends.csv", "download_period_word_trends")


def render_word_frequency_page(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    """渲染“词频与词云”核心页面。"""
    if filtered.empty:
        _empty("当前筛选没有作品，无法进行词频统计。请清除筛选或恢复全量数据。")
        st.button("恢复全量数据", on_click=_restore_all_data, key="word_restore_empty")
        return

    _section("词频与词云", "CORE VIEW · 同屏探索与精确统计")
    _note("词云用于快速感知，柱状图与词频表用于精确比较。点击词语即可查看相关诗词与共现词。")

    with st.container(border=True):
        first = st.columns([1.1, 1.05, 1, 1.25])
        measure_label = first[0].selectbox("排序口径", list(MEASURE_LABELS.values()), index=1, key="word_measure_select")
        measure = LABEL_MEASURES[measure_label]
        word_scope_type = first[1].selectbox("词表范围", ["只看意象词", "全部词"], key="word_vocab_select")
        image_only = word_scope_type == "只看意象词"
        sort_desc = first[2].selectbox("排序方向", ["降序", "升序"], key="word_sort_select") == "降序"
        top_n = first[3].slider("Top N", 10, 50, 20, key="word_top_n")

        second = st.columns([1.55, 1.1, 1])
        query = second[0].text_input("按词语搜索", placeholder="例如：月 / 山 / 风", key="word_query").strip()
        scope_mode = second[1].selectbox("词云范围", ["当前筛选", "诗人聚焦", "时期聚焦"], key="word_scope_select")
        second[2].button("恢复全量数据", on_click=_restore_all_data, key="word_restore_all", use_container_width=True)

        scope_poems = filtered
        if scope_mode == "诗人聚焦":
            poets = sorted(filtered["author"].unique().tolist())
            scope_poet = st.selectbox("聚焦诗人", poets, key="word_scope_poet")
            scope_poems = filtered[filtered["author"] == scope_poet]
        elif scope_mode == "时期聚焦":
            periods = [period for period in PERIOD_ORDER if period in set(filtered["period"].astype(str))]
            if not periods:
                _empty("当前筛选没有可用的时期。")
                return
            scope_period = st.selectbox("聚焦时期", periods, key="word_scope_period")
            scope_poems = filtered[filtered["period"].astype(str) == scope_period]

    stats = _cached_word_stats(scope_poems, data["poem_word"], data["images"], measure, image_only, query, sort_desc)
    all_words = filtered_poem_words(scope_poems, data["poem_word"])
    image_words = set(data["images"]["image_name"].astype(str))
    total_tokens = int(all_words["count"].sum())
    unique_words = all_words["word"].nunique()
    image_word_count = all_words[all_words["word"].isin(image_words)]["word"].nunique()
    top_coverage = stats.sort_values("coverage_rate", ascending=False).head(1)
    metrics = st.columns(6)
    metrics[0].metric("诗词数量", f"{len(scope_poems):,}")
    metrics[1].metric("诗人数量", f"{scope_poems['author'].nunique():,}")
    metrics[2].metric("总词数", f"{total_tokens:,}")
    metrics[3].metric("独立词数", f"{unique_words:,}")
    metrics[4].metric("意象词数", f"{image_word_count:,}")
    metrics[5].metric("最高覆盖率", str(top_coverage.iloc[0]["word"]) if not top_coverage.empty else "—")

    if stats.empty:
        _empty("当前筛选或词表中没有匹配词语。请调整筛选、搜索词或恢复全量数据。")
        st.button("恢复全量数据", on_click=_restore_all_data, key="word_restore_no_stats")
        return
    if not query and image_only and len(all_words[all_words["word"].isin(image_words)]) == 0:
        _empty("当前范围没有识别到意象词，可切换为“全部词”查看。")
        return

    selected_word = st.session_state.get("selected_word")
    if selected_word not in set(stats["word"]):
        selected_word = str(stats.iloc[0]["word"])
        st.session_state["selected_word"] = selected_word

    _section("主可视化", "词云与词频柱状图共享选中词")
    left, right = st.columns([1.55, 1])
    with left:
        _render_word_cloud(stats, measure, selected_word)
    with right:
        _render_word_bar(stats, measure, selected_word, top_n)
        _download_csv(stats.head(top_n), "导出当前词频 CSV", "word_frequency_filtered.csv", "download_word_frequency_filtered")

    _render_word_detail(selected_word, stats, scope_poems, data["poem_word"], data["images"])
    insights = generate_word_insights(stats, scope_poems, data["poem_word"], data["images"], selected_word=selected_word)
    _render_insights(insights)

    table_tab, compare_tab, trend_tab = st.tabs(["词频表", "诗人对比", "时期趋势"])
    with table_tab:
        table = stats[["rank", "word", "count", "poem_count", "coverage_rate", "per_1000", "category"]].rename(
            columns={
                "rank": "排名", "word": "词语", "count": "出现次数", "poem_count": "覆盖作品数",
                "coverage_rate": "覆盖率", "per_1000": "每千字频次", "category": "类别",
            }
        )
        table["覆盖率"] = table["覆盖率"].map(lambda value: f"{value:.1%}")
        table["每千字频次"] = table["每千字频次"].map(lambda value: f"{value:.2f}")
        st.dataframe(table.head(top_n), use_container_width=True, hide_index=True)
        _download_csv(table.head(top_n), "导出当前词频表 CSV", "word_frequency_table.csv", "download_word_frequency_table")
    with compare_tab:
        _render_poet_comparison(scope_poems, data["poem_word"], data["images"], measure)
    with trend_tab:
        _render_period_trends(scope_poems, data["poem_word"], data["images"], stats, selected_word)

    with st.expander("统计口径与分词说明"):
        _note(
            "分词方式：jieba 分词并加载意象自定义词典，过滤常见虚词、助词、标点；单字词只保留预设核心意象。"
            "覆盖率 = 包含该词的作品数 / 当前作品总数；每千字频次 = 出现次数 / 当前总字数 × 1000。"
            "所有统计基于当前顶部筛选与词云范围，不读取未筛选全量结果。"
        )