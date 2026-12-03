"""Streamlit 交互界面：五个页面与统一视觉系统。"""

from __future__ import annotations

import ast
import html
import io
import os
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from wordcloud import WordCloud

from modules.analyzer import recommend_poems
from modules.config import (
    BLUE,
    CATEGORY_COLORS,
    CHART_FONT,
    CINNABAR,
    CLEAN_DIR,
    CLUSTER_SUMMARY_CSV,
    FONT_DIR,
    GOLD,
    IMAGE_COOCCURRENCE_CSV,
    IMAGE_DICT_JSON,
    IMAGE_STATS_CSV,
    IMAGE_TRENDS_CSV,
    IMAGES_CSV,
    INK,
    INK_SOFT,
    MOSS,
    PAPER,
    PERIOD_ORDER,
    POEM_IMAGE_CSV,
    POEM_WORD_FREQUENCY_CSV,
    WORD_FREQUENCY_CSV,
    POEMS_CSV,
    POET_FEATURES_CSV,
    POET_IMAGE_MATRIX_CSV,
    POET_SIMILARITY_CSV,
    ROOT,
    THEME_ORDER,
)

PAGES = ["数据总览", "诗人对比", "意象图谱", "AI 风格分析", "诗词检索"]
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


@st.cache_data(show_spinner=False, ttl=120)
def load_data() -> dict[str, pd.DataFrame]:
    required = [
        POEMS_CSV,
        IMAGES_CSV,
        POEM_IMAGE_CSV,
        POEM_WORD_FREQUENCY_CSV,
        WORD_FREQUENCY_CSV,
        POET_FEATURES_CSV,
        POET_SIMILARITY_CSV,
        CLUSTER_SUMMARY_CSV,
        IMAGE_STATS_CSV,
        IMAGE_COOCCURRENCE_CSV,
        IMAGE_TRENDS_CSV,
        POET_IMAGE_MATRIX_CSV,
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("缺少分析数据，请先运行：python -m modules.pipeline")
    return {
        "poems": pd.read_csv(POEMS_CSV, encoding="utf-8-sig"),
        "images": pd.read_csv(IMAGES_CSV, encoding="utf-8-sig"),
        "poem_image": pd.read_csv(POEM_IMAGE_CSV, encoding="utf-8-sig"),
        "poem_word": pd.read_csv(POEM_WORD_FREQUENCY_CSV, encoding="utf-8-sig"),
        "word_frequency": pd.read_csv(WORD_FREQUENCY_CSV, encoding="utf-8-sig"),
        "poet_features": pd.read_csv(POET_FEATURES_CSV, encoding="utf-8-sig"),
        "poet_similarity": pd.read_csv(POET_SIMILARITY_CSV, encoding="utf-8-sig", index_col=0),
        "cluster_summary": pd.read_csv(CLUSTER_SUMMARY_CSV, encoding="utf-8-sig"),
        "image_stats": pd.read_csv(IMAGE_STATS_CSV, encoding="utf-8-sig"),
        "cooccurrence": pd.read_csv(IMAGE_COOCCURRENCE_CSV, encoding="utf-8-sig"),
        "image_trends": pd.read_csv(IMAGE_TRENDS_CSV, encoding="utf-8-sig"),
        "poet_image_matrix": pd.read_csv(POET_IMAGE_MATRIX_CSV, encoding="utf-8-sig", index_col=0),
    }


def _css() -> str:
    return """
    <style>
    :root {
      --paper: #f4eddd;
      --paper-deep: #e8dcc4;
      --ink: #1f1d1a;
      --ink-soft: #6f675b;
      --cinnabar: #9e3428;
      --moss: #64705c;
      --gold: #b28b50;
    }
    html, body, [class*="css"] {
      font-family: "Noto Serif SC", "Songti SC", "SimSun", serif;
      color: var(--ink);
    }
    .stApp {
      background:
        radial-gradient(circle at 12% 8%, rgba(158,52,40,.055), transparent 30rem),
        radial-gradient(circle at 88% 24%, rgba(100,112,92,.07), transparent 34rem),
        linear-gradient(180deg, #f7f1e5 0%, var(--paper) 58%, #eee4d2 100%);
    }
    .stApp::before {
      content: "";
      position: fixed; inset: 0; pointer-events: none; opacity: .28; z-index: 0;
      background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.12'/%3E%3C/svg%3E");
    }
    header[data-testid="stHeader"] { background: transparent; }
    .block-container {
      max-width: 1240px;
      padding-top: 1.4rem;
      padding-bottom: 4.5rem;
      position: relative; z-index: 1;
    }
    h1, h2, h3 { font-family: "Noto Serif SC", "Songti SC", serif; letter-spacing: .02em; }
    h2 { font-size: 1.55rem !important; margin-top: .6rem !important; }
    h3 { font-size: 1.1rem !important; }
    p, label { line-height: 1.8; }
    .hero {
      position: relative; overflow: hidden;
      display: grid; grid-template-columns: 92px minmax(0,1fr) minmax(180px,260px);
      gap: 1.4rem; align-items: center;
      padding: 1.45rem 1.6rem 1.55rem;
      border-top: 1px solid rgba(31,29,26,.68);
      border-bottom: 1px solid rgba(31,29,26,.2);
      background: linear-gradient(105deg, rgba(255,255,255,.38), rgba(232,220,196,.28));
    }
    .hero::after {
      content: ""; position: absolute; right: 26%; top: -70%; width: 240px; height: 240px;
      border: 1px solid rgba(158,52,40,.16); border-radius: 50%;
    }
    .seal {
      width: 72px; height: 72px; display: grid; place-items: center;
      background: var(--cinnabar); color: #f8efdf; font-size: 2.1rem; font-weight: 700;
      border-radius: 7px 11px 8px 10px; transform: rotate(-2.5deg);
      box-shadow: inset 0 0 0 4px rgba(248,239,223,.16), 0 8px 24px rgba(76,24,18,.14);
      letter-spacing: .05em;
    }
    .hero-copy h1 {
      font-size: clamp(2.25rem, 5vw, 4.4rem); line-height: 1.02; margin: 0;
      font-weight: 600; letter-spacing: .12em;
    }
    .hero-copy p { margin: .65rem 0 0; color: var(--ink-soft); font-size: .98rem; letter-spacing: .08em; }
    .hero-verse {
      justify-self: end; writing-mode: vertical-rl; text-orientation: upright;
      font-size: 1.05rem; line-height: 2.05; letter-spacing: .12em;
      color: var(--ink-soft); border-left: 1px solid rgba(158,52,40,.42); padding-left: 1rem;
      max-height: 180px;
    }
    div[data-testid="stRadio"] { margin: .75rem 0 .15rem; }
    div[data-testid="stRadio"] > label { display: none; }
    div[data-testid="stRadio"] div[role="radiogroup"] {
      display: flex; gap: .25rem; flex-wrap: wrap;
      background: rgba(255,255,255,.28); border: 1px solid rgba(31,29,26,.14);
      padding: .28rem; border-radius: 2px;
    }
    div[data-testid="stRadio"] div[role="radiogroup"] label {
      padding: .45rem .85rem; border-radius: 1px; margin: 0 !important;
      color: var(--ink-soft); transition: background .15s ease, color .15s ease;
    }
    div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
      background: var(--ink); color: var(--paper) !important;
    }
    div[data-testid="stRadio"] div[role="radiogroup"] label p { font-size: .9rem !important; }
    .filter-rule {
      height: 1px; margin: 1.15rem 0 .8rem;
      background: linear-gradient(90deg, var(--cinnabar) 0 90px, rgba(31,29,26,.17) 90px 100%);
    }
    .metric-strip {
      display: grid; grid-template-columns: repeat(4, 1fr);
      margin: 1.2rem 0 .5rem; border-top: 1px solid rgba(31,29,26,.55);
      border-bottom: 1px solid rgba(31,29,26,.18);
    }
    .metric-cell { padding: 1rem 1.2rem 1.1rem; border-right: 1px solid rgba(31,29,26,.13); }
    .metric-cell:last-child { border-right: 0; }
    .metric-value { font-size: clamp(1.8rem, 3.4vw, 3rem); line-height: 1; font-weight: 500; color: var(--ink); }
    .metric-label { margin-top: .45rem; color: var(--ink-soft); font-size: .78rem; letter-spacing: .12em; }
    .section-heading {
      display: flex; align-items: baseline; gap: .8rem; margin: 1.45rem 0 .35rem;
      border-bottom: 1px solid rgba(31,29,26,.16); padding-bottom: .35rem;
    }
    .section-heading .cn { font-size: 1.15rem; font-weight: 600; }
    .section-heading .en { color: var(--ink-soft); font-size: .73rem; letter-spacing: .08em; }
    .note {
      color: var(--ink-soft); font-size: .82rem; line-height: 1.75;
      padding: .55rem .8rem; border-left: 2px solid var(--gold); background: rgba(178,139,80,.07);
    }
    .poet-card-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: .7rem; margin: .55rem 0 1rem; }
    .poet-card { border-top: 2px solid var(--cinnabar); background: rgba(255,255,255,.3); padding: .8rem; min-height: 112px; }
    .poet-card strong { display: block; font-size: 1.05rem; margin-bottom: .3rem; }
    .poet-card span { color: var(--ink-soft); font-size: .8rem; line-height: 1.6; }
    .poem-paper {
      background: rgba(255,252,245,.56); border: 1px solid rgba(31,29,26,.16);
      padding: 1.25rem 1.45rem; box-shadow: 0 14px 38px rgba(69,50,31,.055);
    }
    .poem-title { font-size: 1.55rem; font-weight: 600; margin-bottom: .2rem; }
    .poem-meta { color: var(--ink-soft); font-size: .82rem; margin-bottom: 1rem; }
    .poem-body { font-size: 1.08rem; line-height: 2.15; white-space: normal; letter-spacing: .03em; }
    mark { background: rgba(158,52,40,.12); color: var(--cinnabar); padding: 0 .08em; border-radius: 1px; }
    .image-chip {
      display: inline-block; margin: .22rem .28rem .22rem 0; padding: .18rem .5rem;
      border: 1px solid rgba(158,52,40,.28); color: var(--cinnabar);
      background: rgba(158,52,40,.05); font-size: .78rem;
    }
    .tiny { color: var(--ink-soft); font-size: .75rem; line-height: 1.7; }
    div[data-testid="stDataFrame"] { border: 1px solid rgba(31,29,26,.13); }
    .stButton button, .stDownloadButton button {
      border-radius: 1px; border: 1px solid rgba(31,29,26,.35); background: transparent; color: var(--ink);
    }
    .stButton button:hover, .stDownloadButton button:hover { border-color: var(--cinnabar); color: var(--cinnabar); }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div {
      background: rgba(255,255,255,.28) !important; border-radius: 1px !important;
      border-color: rgba(31,29,26,.2) !important;
    }
    @media (max-width: 760px) {
      .hero { grid-template-columns: 62px 1fr; padding: 1rem; }
      .seal { width: 54px; height: 54px; font-size: 1.55rem; }
      .hero-verse { display: none; }
      .metric-strip { grid-template-columns: repeat(2, 1fr); }
      .metric-cell:nth-child(2) { border-right: 0; }
      .poet-card-grid { grid-template-columns: repeat(2, 1fr); }
      .block-container { padding-left: 1rem; padding-right: 1rem; }
    }
    @media (prefers-reduced-motion: reduce) { * { scroll-behavior: auto !important; transition: none !important; } }
    </style>
    """


def _plot_layout(fig: go.Figure, height: int = 390, showlegend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": CHART_FONT, "color": INK, "size": 12},
        margin={"l": 20, "r": 20, "t": 48, "b": 28},
        showlegend=showlegend,
        legend={"orientation": "h", "y": 1.08, "x": 0, "font": {"size": 11}, "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": "#fffaf0", "font": {"family": CHART_FONT, "color": INK}, "bordercolor": PAPER},
        title={"font": {"size": 17, "family": CHART_FONT}, "x": 0.01, "xanchor": "left"},
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(31,29,26,.08)", zeroline=False, linecolor="rgba(31,29,26,.25)")
    fig.update_yaxes(showgrid=False, zeroline=False, linecolor="rgba(31,29,26,.25)")
    return fig


def _section(title: str, caption: str = "") -> None:
    st.markdown(
        f'<div class="section-heading"><span class="cn">{html.escape(title)}</span>'
        f'<span class="en">{html.escape(caption)}</span></div>',
        unsafe_allow_html=True,
    )


def _note(text: str) -> None:
    st.markdown(f'<div class="note">{html.escape(text)}</div>', unsafe_allow_html=True)


def _metric_strip(items: list[tuple[str, str]]) -> None:
    cells = "".join(
        f'<div class="metric-cell"><div class="metric-value">{html.escape(value)}</div>'
        f'<div class="metric-label">{html.escape(label)}</div></div>'
        for value, label in items
    )
    st.markdown(f'<div class="metric-strip">{cells}</div>', unsafe_allow_html=True)


def _hero() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="seal">诗</div>
          <div class="hero-copy">
            <h1>诗境图谱</h1>
            <p>中国古典诗词意象与诗人风格可视化</p>
          </div>
          <div class="hero-verse">今人不见古时月　今月曾经照古人</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _global_filters(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    poems = data["poems"]
    st.markdown('<div class="filter-rule"></div>', unsafe_allow_html=True)
    columns = st.columns([1, 1.2, 1.2, 1.35])
    dynasty = columns[0].selectbox("朝代", ["全部", *sorted(poems["dynasty"].dropna().unique())], key="f_dynasty")
    period = columns[1].selectbox("时期", ["全部", *PERIOD_ORDER], key="f_period")
    author = columns[2].selectbox("诗人", ["全部", *sorted(poems["author"].unique())], key="f_author")
    theme = columns[3].selectbox("题材", ["全部", *THEME_ORDER], key="f_theme")
    filtered = poems.copy()
    if dynasty != "全部":
        filtered = filtered[filtered["dynasty"] == dynasty]
    if period != "全部":
        filtered = filtered[filtered["period"] == period]
    if author != "全部":
        filtered = filtered[filtered["author"] == author]
    if theme != "全部":
        filtered = filtered[filtered["theme"] == theme]
    return filtered


def _filtered_image_data(data: dict[str, pd.DataFrame], poem_ids: set[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    poem_image = data["poem_image"]
    poem_image = poem_image[poem_image["poem_id"].isin(poem_ids)]
    stats = (
        poem_image.groupby("image_name", observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
        .merge(data["images"][["image_name", "category"]], on="image_name", how="left")
        .sort_values(["total_count", "poem_count"], ascending=False)
    )
    return poem_image, stats


def _wordcloud_bytes(frequencies: dict[str, int]) -> bytes | None:
    if not frequencies:
        return None
    candidates = [
        FONT_DIR / "MaShanZheng-Regular.ttf",
        Path("C:/Windows/Fonts/STKAITI.TTF"),
        Path("C:/Windows/Fonts/NotoSerifSC-VF.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
    ]
    font_path = next((str(path) for path in candidates if path.exists()), None)
    palette = [CINNABAR, MOSS, GOLD, BLUE, INK_SOFT, "#7d4337", "#4f6652"]

    def color_func(word, **_kwargs):
        return palette[sum(ord(char) for char in word) % len(palette)]

    cloud = WordCloud(
        width=1300,
        height=520,
        background_color=None,
        mode="RGBA",
        font_path=font_path,
        max_words=55,
        prefer_horizontal=0.9,
        relative_scaling=0.36,
        random_state=42,
        color_func=color_func,
        margin=5,
    ).generate_from_frequencies(frequencies)
    figure, axis = plt.subplots(figsize=(13, 5.2), dpi=150)
    figure.patch.set_alpha(0)
    axis.imshow(cloud, interpolation="bilinear")
    axis.axis("off")
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", transparent=True, pad_inches=0.04)
    plt.close(figure)
    return buffer.getvalue()


def _overview(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    st.markdown(f'<div class="tiny">当前范围：{len(filtered)} 首 / {filtered["author"].nunique()} 位诗人</div>', unsafe_allow_html=True)
    poem_image, image_stats = _filtered_image_data(data, set(filtered["poem_id"]))
    _metric_strip(
        [
            (f"{len(filtered):,}", "诗词作品"),
            (f"{filtered['author'].nunique()}", "代表诗人"),
            (f"{image_stats['image_name'].nunique()}", "识别意象"),
            (f"{int(poem_image['count'].sum()):,}", "意象出现"),
        ]
    )
    left, right = st.columns([1, 1.45])
    with left:
        _section("唐代分期", "PERIOD DISTRIBUTION")
        period_counts = filtered.groupby("period", observed=True).size().reindex(PERIOD_ORDER, fill_value=0)
        period_fig = go.Figure(
            go.Pie(
                labels=period_counts.index,
                values=period_counts.values,
                hole=0.64,
                marker={"colors": [MOSS, GOLD, CINNABAR, BLUE], "line": {"color": PAPER, "width": 2}},
                textinfo="label+percent",
                hovertemplate="%{label}<br>%{value} 首<extra></extra>",
            )
        )
        period_fig.add_annotation(text=f"<b>{len(filtered)}</b><br><span style='font-size:11px'>首</span>", showarrow=False, font={"size": 20})
        _plot_layout(period_fig, 330, False)
        st.plotly_chart(period_fig, use_container_width=True, config=PLOT_CONFIG)
    with right:
        _section("题材构成", "THEME COMPOSITION")
        theme_counts = filtered["theme"].value_counts().reindex(THEME_ORDER, fill_value=0).sort_values()
        theme_fig = go.Figure(
            go.Bar(
                x=theme_counts.values,
                y=theme_counts.index,
                orientation="h",
                marker={"color": [f"rgba(100,112,92,{0.42 + i * 0.07})" for i in range(len(theme_counts))]},
                hovertemplate="%{y}<br>%{x} 首<extra></extra>",
            )
        )
        theme_fig.update_traces(marker_line_width=0)
        theme_fig.update_layout(title="作品题材分布")
        _plot_layout(theme_fig, 330, False)
        st.plotly_chart(theme_fig, use_container_width=True, config=PLOT_CONFIG)

    left, right = st.columns([1.35, 1])
    with left:
        _section("高频意象 Top 20", "IMAGE FREQUENCY")
        top_images = image_stats.head(20).sort_values("total_count")
        image_fig = go.Figure(
            go.Bar(
                x=top_images["total_count"],
                y=top_images["image_name"],
                orientation="h",
                marker={"color": [CATEGORY_COLORS.get(c, GOLD) for c in top_images["category"]]},
                customdata=np.stack([top_images["category"], top_images["poem_count"]], axis=-1),
                hovertemplate="%{y}<br>出现 %{x} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[0]}<extra></extra>",
            )
        )
        _plot_layout(image_fig, 540, False)
        st.plotly_chart(image_fig, use_container_width=True, config=PLOT_CONFIG)
    with right:
        _section("意象云", "IMAGE CLOUD")
        frequencies = image_stats.head(45).set_index("image_name")["total_count"].astype(int).to_dict()
        cloud_bytes = _wordcloud_bytes(frequencies)
        if cloud_bytes:
            st.image(cloud_bytes, use_container_width=True)
        _note("字号按出现次数缩放；颜色仅用于区分，不编码额外数值。")

    _section("诗人作品排行", "POET RANKING · 点击柱形联动下方作品")
    ranking = filtered.groupby("author", observed=True).size().sort_values(ascending=False)
    poet_fig = go.Figure(
        go.Bar(
            x=ranking.values,
            y=ranking.index,
            orientation="h",
            marker={"color": "rgba(158,52,40,.74)", "line": {"color": CINNABAR, "width": 0.5}},
            customdata=ranking.index,
            hovertemplate="%{y}<br>%{x} 首<extra></extra>",
        )
    )
    _plot_layout(poet_fig, 440, False)
    event = st.plotly_chart(
        poet_fig,
        use_container_width=True,
        config=PLOT_CONFIG,
        on_select="rerun",
        selection_mode="points",
        key="overview_poet_ranking",
    )
    selected_author = ""
    try:
        points = event.get("selection", {}).get("points", [])
        if points:
            selected_author = points[0].get("y") or points[0].get("customdata", "")
    except Exception:
        selected_author = ""
    if selected_author:
        st.markdown(f'<div class="note">已选择：{html.escape(str(selected_author))}。下方列出该诗人的作品。</div>', unsafe_allow_html=True)
        display_poems = filtered[filtered["author"] == selected_author].head(10)
    else:
        display_poems = filtered.head(8)
    st.dataframe(
        display_poems[["title", "author", "period", "theme", "char_count"]].rename(
            columns={"title": "诗题", "author": "诗人", "period": "时期", "theme": "题材", "char_count": "字数"}
        ),
        use_container_width=True,
        hide_index=True,
        height=310,
    )


def _compare(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    poems = data["poems"]
    available = [author for author in poems["author"].unique() if author in set(filtered["author"])]
    if len(available) < 2:
        available = sorted(poems["author"].unique())
    default = sorted(poems["author"].unique(), key=lambda a: -int((poems["author"] == a).sum()))[:4]
    poets = st.multiselect(
        "选择 2—4 位诗人",
        options=sorted(poems["author"].unique()),
        default=[name for name in default if name in available][:4] or default[:4],
        max_selections=4,
        key="compare_poets",
    )
    if len(poets) < 2:
        st.warning("请至少选择两位诗人进行比较。")
        return
    controls = st.columns([2, 1])
    top_n = controls[0].slider("意象显示数量", 5, 15, 10, key="compare_top_n")
    measure = controls[0].radio("统计口径", ["出现次数", "覆盖作品数"], horizontal=True, key="compare_measure")
    subset = filtered[filtered["author"].isin(poets)]
    ranking = (
        data["poem_image"]
        .merge(subset[["poem_id", "author"]], on="poem_id", how="inner")
        .groupby(["author", "image_name"], observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
    )
    value_col = "total_count" if measure == "出现次数" else "poem_count"
    union_order = ranking.groupby("image_name", observed=True)[value_col].sum().sort_values(ascending=False).head(top_n).index.tolist()
    compare_fig = go.Figure()
    colors = [CINNABAR, MOSS, GOLD, BLUE]
    for index, poet in enumerate(poets):
        values = (
            ranking[ranking["author"] == poet]
            .set_index("image_name")[value_col]
            .reindex(union_order, fill_value=0)
        )
        compare_fig.add_trace(
            go.Bar(
                name=poet,
                x=union_order,
                y=values.values,
                marker_color=colors[index % len(colors)],
                hovertemplate=f"{poet}<br>%{{x}}：%{{y}}<extra></extra>",
            )
        )
    compare_fig.update_layout(barmode="group", title=f"诗人高频意象对比 · {measure}", xaxis_tickangle=-30)
    _plot_layout(compare_fig, 420)
    st.plotly_chart(compare_fig, use_container_width=True, config=PLOT_CONFIG)

    left, right = st.columns([1, 1])
    with left:
        _section("风格雷达", "CATEGORY PROFILE")
        merged = data["poem_image"].merge(subset[["poem_id", "author"]], on="poem_id", how="inner").merge(
            data["images"][["image_name", "category"]], on="image_name", how="left"
        )
        cat = merged.groupby(["author", "category"], observed=True)["count"].sum().reset_index()
        categories = list(CATEGORY_COLORS)
        radar = go.Figure()
        for index, poet in enumerate(poets):
            row = cat[cat["author"] == poet].set_index("category")["count"].reindex(categories, fill_value=0)
            total = max(float(row.sum()), 1)
            radar.add_trace(
                go.Scatterpolar(
                    r=(row / total * 100).values,
                    theta=categories,
                    fill="toself",
                    name=poet,
                    line={"color": colors[index % len(colors)], "width": 2},
                    opacity=0.68,
                )
            )
        radar.update_layout(
            polar={
                "bgcolor": "rgba(0,0,0,0)",
                "radialaxis": {"visible": True, "gridcolor": "rgba(31,29,26,.12)", "tickfont": {"size": 9}},
                "angularaxis": {"gridcolor": "rgba(31,29,26,.12)"},
            }
        )
        _plot_layout(radar, 390)
        st.plotly_chart(radar, use_container_width=True, config=PLOT_CONFIG)
    with right:
        _section("常用意象重合度", "JACCARD OVERLAP")
        image_sets = {
            poet: set(ranking[ranking["author"] == poet].nlargest(top_n, value_col)["image_name"])
            for poet in poets
        }
        matrix = []
        for first in poets:
            row = []
            for second in poets:
                union = image_sets[first] | image_sets[second]
                row.append(len(image_sets[first] & image_sets[second]) / len(union) if union else 0)
            matrix.append(row)
        heat = go.Figure(
            go.Heatmap(
                z=matrix,
                x=poets,
                y=poets,
                colorscale=[[0, "#eee4d2"], [1, CINNABAR]],
                text=np.round(np.array(matrix) * 100, 0),
                texttemplate="%{text:.0f}%",
                hovertemplate="%{y} × %{x}<br>重合度 %{z:.0%}<extra></extra>",
                colorbar={"title": "重合度", "thickness": 10},
            )
        )
        heat.update_layout(title="Top 意象集合相似度")
        _plot_layout(heat, 390, False)
        st.plotly_chart(heat, use_container_width=True, config=PLOT_CONFIG)

    summary = subset.groupby("author", observed=True).agg(作品=("poem_id", "count"), 平均字数=("char_count", "mean")).round(1)
    st.dataframe(summary, use_container_width=True)

def _image_network(
    data: dict[str, pd.DataFrame],
    filtered: pd.DataFrame,
) -> None:
    poem_ids = set(filtered["poem_id"])
    poem_image, stats = _filtered_image_data(data, poem_ids)
    controls = st.columns([1.3, 1, 1])
    categories = controls[0].multiselect(
        "意象类别",
        options=list(CATEGORY_COLORS),
        default=list(CATEGORY_COLORS),
        key="network_categories",
    )
    top_nodes = controls[1].slider("节点数量", 20, 50, 38, key="network_top_nodes")
    min_weight = controls[2].slider("最小共现次数", 1, 8, 2, key="network_min_weight")
    selected_stats = stats[stats["category"].isin(categories)]
    top_names = selected_stats.head(top_nodes)["image_name"].tolist()
    graph = nx.Graph()
    for row in selected_stats[selected_stats["image_name"].isin(top_names)].itertuples(index=False):
        graph.add_node(
            row.image_name,
            total_count=int(row.total_count),
            poem_count=int(row.poem_count),
            category=row.category,
        )
    pair_counts = (
        poem_image[poem_image["image_name"].isin(top_names)]
        .groupby("poem_id", observed=True)["image_name"]
        .apply(lambda values: sorted(set(values)))
    )
    edge_weights: dict[tuple[str, str], int] = {}
    for names in pair_counts:
        for first_index, first in enumerate(names):
            for second in names[first_index + 1 :]:
                edge_weights[(first, second)] = edge_weights.get((first, second), 0) + 1
    for (first, second), weight in edge_weights.items():
        if weight >= min_weight:
            graph.add_edge(first, second, weight=weight)

    position = nx.spring_layout(graph, seed=42, k=1.22 / np.sqrt(max(len(graph), 2)), iterations=120)
    edge_x, edge_y, edge_hover = [], [], []
    for first, second, attrs in graph.edges(data=True):
        x0, y0 = position[first]
        x1, y1 = position[second]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_hover.append(attrs["weight"])
    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line={"width": 1, "color": "rgba(111,103,91,.28)"},
        hoverinfo="skip",
        showlegend=False,
    )
    node_x, node_y, node_text, node_size, node_color, hover = [], [], [], [], [], []
    for node, attrs in graph.nodes(data=True):
        x, y = position[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(node)
        node_size.append(12 + np.sqrt(attrs["total_count"]) * 6.5)
        node_color.append(CATEGORY_COLORS.get(attrs["category"], GOLD))
        hover.append(
            f"<b>{node}</b><br>出现 {attrs['total_count']} 次<br>覆盖 {attrs['poem_count']} 首<br>{attrs['category']}"
        )
    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_text,
        textposition="top center",
        textfont={"size": 10, "color": INK},
        marker={
            "size": node_size,
            "color": node_color,
            "line": {"width": 1.2, "color": "rgba(255,250,240,.9)"},
            "opacity": 0.9,
        },
        customdata=hover,
        hovertemplate="%{customdata}<extra></extra>",
        showlegend=False,
    )
    network_fig = go.Figure([edge_trace, node_trace])
    network_fig.update_layout(
        title=f"意象共现网络 · {len(graph.nodes)} 个节点 / {len(graph.edges)} 条边",
        xaxis={"visible": False},
        yaxis={"visible": False},
        hovermode="closest",
    )
    _plot_layout(network_fig, 660, False)
    st.plotly_chart(network_fig, use_container_width=True, config=PLOT_CONFIG)
    _note("节点大小表示意象出现频率，连线表示同一首诗中的共现；仅展示当前筛选范围内的高频节点。")

    central = selected_stats.head(10)[["image_name", "category", "total_count", "poem_count"]].copy()
    pairs = (
        poem_image[poem_image["image_name"].isin(top_names)]
        .groupby("poem_id", observed=True)["image_name"]
        .apply(lambda values: tuple(sorted(set(values))))
    )
    pair_counter: dict[tuple[str, str], int] = {}
    for pair in pairs:
        for index, first in enumerate(pair):
            for second in pair[index + 1 :]:
                pair_counter[(first, second)] = pair_counter.get((first, second), 0) + 1
    common_pairs = sorted(pair_counter.items(), key=lambda item: item[1], reverse=True)[:6]
    left, right = st.columns([1, 1])
    with left:
        _section("中心意象", "CENTRAL NODES")
        st.dataframe(
            central.rename(columns={"image_name": "意象", "category": "类别", "total_count": "出现次数", "poem_count": "覆盖作品"}),
            use_container_width=True,
            hide_index=True,
            height=350,
        )
    with right:
        _section("常见意象组合", "CO-OCCURRENCE PAIRS")
        pair_rows = [{"组合": f"{first} — {second}", "共现作品": count} for (first, second), count in common_pairs]
        st.dataframe(pd.DataFrame(pair_rows), use_container_width=True, hide_index=True, height=350)

    _section("意象的时间流向", "TEMPORAL TREND")
    trends = data["image_trends"].copy()
    available_names = (
        trends.groupby("image_name", observed=True)["poem_count"].sum().sort_values(ascending=False).head(25).index.tolist()
    )
    chosen = st.multiselect("选择 1—6 个意象观察时期变化", available_names, default=available_names[:5], max_selections=6, key="trend_images")
    if chosen:
        selected_trend = trends[trends["image_name"].isin(chosen)].copy()
        line = go.Figure()
        trend_colors = [CINNABAR, MOSS, GOLD, BLUE, "#7d4337", "#4f6652"]
        for index, image_name in enumerate(chosen):
            part = selected_trend[selected_trend["image_name"] == image_name].set_index("period").reindex(PERIOD_ORDER)
            line.add_trace(
                go.Scatter(
                    x=PERIOD_ORDER,
                    y=(part["poem_share"].fillna(0) * 100).values,
                    mode="lines+markers",
                    name=image_name,
                    line={"width": 2.1, "color": trend_colors[index % len(trend_colors)]},
                    marker={"size": 6},
                    hovertemplate=f"{image_name}<br>%{{x}}：%{{y:.1f}}%<extra></extra>",
                )
            )
        line.update_layout(title="意象覆盖率（含该意象的作品 / 该时期作品）", yaxis_title="作品覆盖率 %")
        _plot_layout(line, 430)
        st.plotly_chart(line, use_container_width=True, config=PLOT_CONFIG)

    _section("时期 × 意象热力图", "PERIOD HEATMAP")
    top_heat = stats.head(16)["image_name"].tolist()
    heat_rows = []
    for image_name in top_heat:
        values = []
        for period in PERIOD_ORDER:
            row = trends[(trends["image_name"] == image_name) & (trends["period"] == period)]
            values.append(float(row["poem_share"].iloc[0] * 100) if len(row) else 0)
        heat_rows.append(values)
    heat_fig = go.Figure(
        go.Heatmap(
            z=heat_rows,
            x=PERIOD_ORDER,
            y=top_heat,
            colorscale=[[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]],
            hovertemplate="%{y}<br>%{x}：%{z:.1f}%<extra></extra>",
            colorbar={"title": "覆盖率 %", "thickness": 10},
        )
    )
    heat_fig.update_layout(title="Top 16 意象的时期覆盖率")
    _plot_layout(heat_fig, 520, False)
    st.plotly_chart(heat_fig, use_container_width=True, config=PLOT_CONFIG)


def _ai_analysis(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    features = data["poet_features"].copy()
    clusters = data["cluster_summary"].copy()
    _metric_strip(
        [
            (f"{len(features)}", "聚类诗人"),
            (f"{clusters.shape[0]}", "风格聚类"),
            ("TF-IDF", "文本向量化"),
            ("K-Means", "无监督聚类"),
        ]
    )
    _note("聚类仅依据诗词字符 TF-IDF 特征，是统计意义上的风格邻近，不等同于文学价值判断。")

    _section("诗人风格聚类", "STYLE CLUSTERS")
    scatter = go.Figure()
    cluster_colors = [CINNABAR, MOSS, GOLD, BLUE, "#7d4337"]
    for index, row in clusters.iterrows():
        members = features[features["cluster_id"] == row["cluster_id"]]
        scatter.add_trace(
            go.Scatter(
                x=members["pca_x"],
                y=members["pca_y"],
                mode="markers+text",
                text=members["author"],
                textposition="top center",
                textfont={"size": 11},
                marker={"size": 16, "color": cluster_colors[index % len(cluster_colors)], "line": {"width": 1, "color": PAPER}},
                name=row["cluster_label"],
                customdata=np.stack([members["top_images"], members["keywords"], members["poem_count"]], axis=-1),
                hovertemplate="<b>%{text}</b><br>作品 %{customdata[2]} 首<br>高频意象：%{customdata[0]}<br>文本特征：%{customdata[1]}<extra></extra>",
            )
        )
    scatter.update_layout(title="诗人文本特征 PCA 投影", xaxis_title="主成分 1", yaxis_title="主成分 2")
    _plot_layout(scatter, 520)
    st.plotly_chart(scatter, use_container_width=True, config=PLOT_CONFIG)

    cards = "".join(
        f'<div class="poet-card"><strong>{html.escape(str(row.cluster_label))}</strong>'
        f'<span>{html.escape(str(row.poets))}<br>意象：{html.escape(str(row.top_images))}</span></div>'
        for row in clusters.itertuples(index=False)
    )
    st.markdown(f'<div class="poet-card-grid">{cards}</div>', unsafe_allow_html=True)

    _section("词频统计", "WORD FREQUENCY")
    word_controls = st.columns([2, 1])
    top_word_count = word_controls[0].slider("显示词数", 10, 30, 20, key="word_top_n")
    word_measure = word_controls[1].radio("统计口径", ["出现次数", "每千字频次"], horizontal=True, key="word_measure")
    filtered_ids = set(filtered["poem_id"])
    poem_word = data["poem_word"][data["poem_word"]["poem_id"].isin(filtered_ids)].copy()
    if poem_word.empty:
        st.info("当前筛选范围内没有可统计的词频。")
    else:
        word_stats = (
            poem_word.groupby("word", observed=True)
            .agg(出现次数=("count", "sum"), 覆盖作品=("poem_id", "nunique"))
            .reset_index()
        )
        if word_measure == "每千字频次":
            total_chars = max(float(filtered["char_count"].sum()), 1.0)
            word_stats["频次"] = word_stats["出现次数"] / total_chars * 1000
            value_column = "频次"
            x_title = "每千字出现次数"
        else:
            word_stats["频次"] = word_stats["出现次数"].astype(float)
            value_column = "频次"
            x_title = "出现次数"
        word_stats = word_stats.sort_values(["频次", "覆盖作品"], ascending=False).head(top_word_count)

        left_word, right_word = st.columns([1.45, 1])
        with left_word:
            plot_stats = word_stats.sort_values(value_column)
            words_fig = go.Figure(
                go.Bar(
                    x=plot_stats["频次"],
                    y=plot_stats["word"],
                    orientation="h",
                    marker={"color": "rgba(100,112,92,.8)", "line": {"color": MOSS, "width": 0.4}},
                    customdata=plot_stats[["出现次数", "覆盖作品"]].values,
                    hovertemplate="%{y}<br>%{x:.2f} " + x_title + "<br>总次数 %{customdata[0]}<br>覆盖 %{customdata[1]} 首<extra></extra>",
                )
            )
            words_fig.update_layout(title=f"高频词 Top {top_word_count}", xaxis_title=x_title)
            _plot_layout(words_fig, 590, False)
            st.plotly_chart(words_fig, use_container_width=True, config=PLOT_CONFIG)
        with right_word:
            frequencies = word_stats.set_index("word")["出现次数"].astype(int).to_dict()
            cloud_bytes = _wordcloud_bytes(frequencies)
            if cloud_bytes:
                st.image(cloud_bytes, use_container_width=True)
            st.dataframe(
                word_stats[["word", "出现次数", "覆盖作品", "频次"]].rename(
                    columns={"word": "词语", "频次": "统计值"}
                ).round(2),
                use_container_width=True,
                hide_index=True,
                height=490,
            )
        _note("词频由 jieba 分词并结合意象自定义词典统计；单字词仅保留预设核心意象，常见虚词已过滤。")
    left, right = st.columns([1, 1.35])
    with left:
        _section("相似诗人", "SIMILARITY")
        selected = st.selectbox("选择诗人", sorted(features["author"].unique()), key="similar_author")
        similarity = data["poet_similarity"]
        scores = similarity.loc[selected].drop(selected).sort_values(ascending=False).head(6)
        sim_fig = go.Figure(
            go.Bar(
                x=scores.values,
                y=scores.index,
                orientation="h",
                marker={"color": "rgba(100,112,92,.78)"},
                hovertemplate="%{y}<br>相似度 %{x:.3f}<extra></extra>",
            )
        )
        sim_fig.update_layout(title=f"{selected} 的近邻诗人", xaxis_range=[0, 1])
        _plot_layout(sim_fig, 370, False)
        st.plotly_chart(sim_fig, use_container_width=True, config=PLOT_CONFIG)
    with right:
        _section("相似度矩阵", "COSINE SIMILARITY")
        matrix = similarity.values
        matrix_fig = go.Figure(
            go.Heatmap(
                z=matrix,
                x=similarity.columns,
                y=similarity.index,
                colorscale=[[0, "#f4eddd"], [1, MOSS]],
                zmin=0,
                zmax=1,
                hovertemplate="%{y} × %{x}<br>%{z:.3f}<extra></extra>",
                colorbar={"thickness": 10},
            )
        )
        _plot_layout(matrix_fig, 470, False)
        st.plotly_chart(matrix_fig, use_container_width=True, config=PLOT_CONFIG)

    _section("文本特征与代表意象", "FEATURES")
    selected_row = features[features["author"] == selected].iloc[0]
    detail = f"""
    <div class="poem-paper">
      <div class="poem-title">{html.escape(str(selected_row['author']))}</div>
      <div class="poem-meta">{int(selected_row['poem_count'])} 首作品 · 平均 {float(selected_row['avg_length']):.1f} 字 · {html.escape(str(selected_row['cluster_label']))}</div>
      <div class="tiny">高频意象</div><div>{''.join(f'<span class="image-chip">{html.escape(x.strip())}</span>' for x in str(selected_row['top_images']).split('/') if x.strip())}</div>
      <div class="tiny" style="margin-top:.7rem">字符 TF-IDF 特征</div><div>{''.join(f'<span class="image-chip">{html.escape(x.strip())}</span>' for x in str(selected_row['keywords']).split('/') if x.strip())}</div>
    </div>
    """
    st.markdown(detail, unsafe_allow_html=True)
    st.dataframe(
        clusters[["cluster_label", "poet_count", "poets", "top_images", "top_terms"]].rename(
            columns={"cluster_label": "聚类", "poet_count": "人数", "poets": "诗人", "top_images": "高频意象", "top_terms": "文本特征"}
        ),
        use_container_width=True,
        hide_index=True,
    )


def _highlight_poem(content: str, poem_images: pd.DataFrame, image_dictionary: pd.DataFrame) -> str:
    counts = poem_images.set_index("image_name")["count"].to_dict()
    found_images = set(counts)
    aliases: list[tuple[str, str]] = []
    for row in image_dictionary.itertuples(index=False):
        if row.image_name not in found_images:
            continue
        raw_aliases = row.aliases
        if isinstance(raw_aliases, str):
            try:
                raw_aliases = ast.literal_eval(raw_aliases)
            except (ValueError, SyntaxError):
                raw_aliases = [row.image_name]
        aliases.extend((str(alias), row.image_name) for alias in raw_aliases if str(alias) in content)
    aliases = sorted(set(aliases), key=lambda item: len(item[0]), reverse=True)
    escaped = html.escape(content)
    placeholders: dict[str, str] = {}
    for index, (alias, canonical) in enumerate(aliases):
        token = f"__IMG_{index}__"
        placeholders[token] = f'<mark title="{html.escape(canonical)}">{html.escape(alias)}</mark>'
        escaped = escaped.replace(html.escape(alias), token)
    for token, replacement in placeholders.items():
        escaped = escaped.replace(token, replacement)
    return escaped.replace("\n", "<br>")


def _search(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    poems = filtered.copy()
    image_dictionary = data["images"].copy()
    poem_image = data["poem_image"]
    query = st.text_input(
        "搜索诗题、作者、正文或意象",
        placeholder="例如：李白 / 明月 / 孤舟 / 边塞",
        key="search_query",
    ).strip()
    image_lookup = (
        poem_image.merge(image_dictionary[["image_name", "category"]], on="image_name", how="left")
        .groupby("poem_id", observed=True)["image_name"]
        .apply(lambda values: " / ".join(sorted(set(values))))
        .to_dict()
    )
    if query:
        query_lower = query.lower()
        title_hit = poems["title"].str.lower().str.contains(query_lower, regex=False)
        author_hit = poems["author"].str.lower().str.contains(query_lower, regex=False)
        content_hit = poems["content"].str.lower().str.contains(query_lower, regex=False)
        image_hit = poems["poem_id"].map(image_lookup).fillna("").str.lower().str.contains(query_lower, regex=False)
        scores = title_hit.astype(int) * 4 + author_hit.astype(int) * 3 + image_hit.astype(int) * 3 + content_hit.astype(int)
        poems = poems[scores > 0].assign(_score=scores[scores > 0]).sort_values(["_score", "char_count"], ascending=[False, False])
    else:
        poems = poems.sort_values(["author", "title"])

    st.markdown(f'<div class="note">共找到 {len(poems)} 首诗词。搜索范围包含诗题、作者、正文与已识别意象。</div>', unsafe_allow_html=True)
    if poems.empty:
        st.info("当前筛选范围内没有匹配作品，请减少筛选条件或更换关键词。")
        return

    result_table = poems[["poem_id", "title", "author", "period", "theme", "char_count"]].copy()
    result_table["意象"] = result_table["poem_id"].map(image_lookup).fillna("")
    st.dataframe(
        result_table[["title", "author", "period", "theme", "char_count", "意象"]].rename(
            columns={"title": "诗题", "author": "诗人", "period": "时期", "theme": "题材", "char_count": "字数"}
        ),
        use_container_width=True,
        hide_index=True,
        height=300,
    )
    options = result_table["poem_id"].tolist()
    poem_id = st.selectbox(
        "选择作品查看详情",
        options,
        format_func=lambda value: f"{result_table.set_index('poem_id').loc[value, 'title']} · {result_table.set_index('poem_id').loc[value, 'author']}",
        key="search_detail",
    )
    poem = poems[poems["poem_id"] == poem_id].iloc[0]
    selected_images = poem_image[poem_image["poem_id"] == poem_id].sort_values("count", ascending=False)
    selected_row = data["poet_features"][data["poet_features"]["author"] == poem["author"]].head(1)
    style = ""
    if len(selected_row):
        style = f"文本特征：{selected_row.iloc[0]['keywords']}"
    left, right = st.columns([1.6, 1])
    with left:
        body = _highlight_poem(str(poem["content"]), selected_images, image_dictionary)
        chips = "".join(
            f'<span class="image-chip">{html.escape(row.image_name)} × {int(row.count)}</span>'
            for row in selected_images.itertuples(index=False)
        )
        st.markdown(
            f"""
            <div class="poem-paper">
              <div class="poem-title">{html.escape(str(poem['title']))}</div>
              <div class="poem-meta">{html.escape(str(poem['author']))} · {html.escape(str(poem['period']))} · {html.escape(str(poem['theme']))} · {int(poem['char_count'])} 字</div>
              <div class="poem-body">{body}</div>
              <div style="margin-top:1rem;padding-top:.8rem;border-top:1px solid rgba(31,29,26,.14)">{chips or '<span class="tiny">未识别到词典中的意象</span>'}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(style)
    with right:
        _section("相近作品", "SIMILAR POEMS")
        recommendations = recommend_poems_cached(str(poem_id))
        for row in recommendations.itertuples(index=False):
            st.markdown(
                f'<div style="padding:.7rem 0;border-bottom:1px solid rgba(31,29,26,.12)">'
                f'<strong>{html.escape(str(row.title))}</strong><br>'
                f'<span class="tiny">{html.escape(str(row.author))} · {html.escape(str(row.theme))} · 相似度 {float(row.similarity):.2f}</span></div>',
                unsafe_allow_html=True,
            )
        _note("相似度由诗词字符 TF-IDF 的余弦距离计算，用于发现用词和意象接近的作品。")


@st.cache_data(show_spinner=False)
def recommend_poems_cached(poem_id: str) -> pd.DataFrame:
    poems = load_data()["poems"]
    return recommend_poems(poems, poem_id, limit=5)


def render() -> None:
    st.set_page_config(
        page_title="诗境图谱 · 中国古典诗词可视化",
        page_icon="诗",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(_css(), unsafe_allow_html=True)
    _hero()
    page = st.radio("页面导航", PAGES, horizontal=True, label_visibility="collapsed", key="page_nav")
    try:
        data = load_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.code("python -m modules.pipeline\nstreamlit run main.py", language="powershell")
        return
    filtered = _global_filters(data)
    if filtered.empty:
        st.warning("当前筛选组合没有作品，请调整朝代、时期、诗人或题材。")
        return
    if page == "数据总览":
        _overview(data, filtered)
    elif page == "诗人对比":
        _compare(data, filtered)
    elif page == "意象图谱":
        _image_network(data, filtered)
    elif page == "AI 风格分析":
        _ai_analysis(data, filtered)
    else:
        _search(data, filtered)
    st.markdown(
        '<div class="tiny" style="margin-top:2.5rem;border-top:1px solid rgba(31,29,26,.16);padding-top:.8rem">'
        '数据来源：chinese-poetry 开源项目 · 本地离线演示 · 分析结果仅用于课程信息可视化展示</div>',
        unsafe_allow_html=True,
    )