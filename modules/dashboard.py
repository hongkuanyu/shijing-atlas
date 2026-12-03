"""Streamlit 交互界面：五个页面与统一视觉系统。"""

from __future__ import annotations

import ast
from collections import Counter
from itertools import combinations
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

from modules.analysis_utils import (
    build_filtered_network,
    build_filtered_trends,
    common_poem_features,
    filter_poems,
    image_related_poems,
    poet_image_cosine,
)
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
    PCA_VARIANCE_CSV,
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


FILTER_DEFAULTS = {"f_dynasty": "全部", "f_period": "全部", "f_author": "全部", "f_theme": "全部"}


def _reset_filter_state() -> None:
    """清空全部顶部筛选器状态。"""
    for key, value in FILTER_DEFAULTS.items():
        st.session_state[key] = value
    st.session_state["overview_author"] = None


def _clear_search_state() -> None:
    """清空搜索词并恢复默认结果数量。"""
    st.session_state["search_query"] = ""
    st.session_state["search_limit"] = 30


def _reset_search_limit() -> None:
    """搜索词变化时恢复默认 30 条结果。"""
    st.session_state["search_limit"] = 30


def _reset_all_callback() -> None:
    """顶部“清除全部筛选”按钮的回调。"""
    _reset_filter_state()
    _clear_search_state()


def _empty_state(message: str) -> None:
    """统一显示空状态或样本不足提示。"""
    st.markdown(f'<div class="empty-state">{html.escape(message)}</div>', unsafe_allow_html=True)


def _download_csv(frame: pd.DataFrame, label: str, filename: str, key: str) -> None:
    """输出 UTF-8 BOM CSV，兼容 Excel 中文打开。"""
    st.download_button(
        label,
        data=frame.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=key,
    )


def _filter_chips(values: dict[str, str]) -> str:
    """生成当前筛选状态标签。"""
    active = [f"{label}：{value}" for label, value in values.items() if value != "全部"]
    if not active:
        return '<span class="filter-chip">当前筛选：全部作品</span>'
    return "".join(f'<span class="filter-chip">{html.escape(item)}</span>' for item in active)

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
        PCA_VARIANCE_CSV,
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
        "pca_variance": pd.read_csv(PCA_VARIANCE_CSV, encoding="utf-8-sig"),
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
      color: #5f574d; font-size: .88rem; line-height: 1.8;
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
    .tiny { color: #5f574d; font-size: .82rem; line-height: 1.75; }
    div[data-testid="stDataFrame"] { border: 1px solid rgba(31,29,26,.13); }
    .stButton button, .stDownloadButton button {
      border-radius: 1px; border: 1px solid rgba(31,29,26,.35); background: transparent; color: var(--ink);
    }
    .stButton button:hover, .stDownloadButton button:hover { border-color: var(--cinnabar); color: var(--cinnabar); }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div {
      background: rgba(255,255,255,.28) !important; border-radius: 1px !important;
      border-color: rgba(31,29,26,.2) !important;
    }
    .filter-status { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; margin: .55rem 0 .85rem; }
    .filter-chip { display: inline-block; padding: .24rem .55rem; border: 1px solid rgba(158,52,40,.3); color: var(--cinnabar); background: rgba(158,52,40,.05); font-size: .76rem; }
    .filter-count { margin-left: auto; color: #5f574d; font-size: .78rem; }
    .empty-state { margin: 1rem 0; padding: 1rem 1.15rem; border-left: 3px solid var(--gold); background: rgba(178,139,80,.08); color: #4f493f; line-height: 1.85; }
    .insight-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: .75rem; margin: .75rem 0 1rem; }
    .insight-card { padding: .85rem .95rem; border-top: 2px solid var(--cinnabar); background: rgba(255,255,255,.3); min-height: 105px; }
    .insight-card strong { display: block; margin-bottom: .3rem; font-size: .93rem; }
    .insight-card span { color: #5f574d; font-size: .82rem; line-height: 1.7; }
    .network-detail { padding: .85rem 1rem; margin: .5rem 0 .8rem; border: 1px solid rgba(31,29,26,.14); background: rgba(255,255,255,.3); }
    .network-detail strong { color: var(--cinnabar); }
    .metric-definition { margin-top: .55rem; color: #5f574d; font-size: .78rem; line-height: 1.8; }
    @media (max-width: 980px) { .insight-grid { grid-template-columns: 1fr; } }    @media (max-width: 760px) {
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
        font={"family": CHART_FONT, "color": INK, "size": 14},
        margin={"l": 20, "r": 20, "t": 48, "b": 28},
        showlegend=showlegend,
        legend={"orientation": "h", "y": 1.08, "x": 0, "font": {"size": 12}, "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": "#fffaf0", "font": {"family": CHART_FONT, "color": INK}, "bordercolor": PAPER},
        title={"font": {"size": 19, "family": CHART_FONT}, "x": 0.01, "xanchor": "left"},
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
    """渲染统一的全局筛选器，并返回筛选后的诗词表。"""
    poems = data["poems"]
    st.markdown('<div class="filter-rule"></div>', unsafe_allow_html=True)
    columns = st.columns([1, 1.1, 1.1, 1.25, 0.95])
    columns[4].button(
        "清除全部筛选",
        key="clear_all_filters",
        use_container_width=True,
        on_click=_reset_all_callback,
    )
    dynasty = columns[0].selectbox("朝代", ["全部", *sorted(poems["dynasty"].dropna().unique())], key="f_dynasty")
    period = columns[1].selectbox("时期", ["全部", *PERIOD_ORDER], key="f_period")
    author = columns[2].selectbox("诗人", ["全部", *sorted(poems["author"].unique())], key="f_author")
    theme = columns[3].selectbox("题材", ["全部", *THEME_ORDER], key="f_theme")
    filtered = filter_poems(poems, dynasty=dynasty, period=period, author=author, theme=theme)
    chips = _filter_chips({"朝代": dynasty, "时期": period, "诗人": author, "题材": theme})
    st.markdown(f'<div class="filter-status">{chips}<span class="filter-count">命中 {len(filtered)} 首</span></div>', unsafe_allow_html=True)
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


@st.cache_data(show_spinner=False)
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
    """数据总览：指标、分布、意象树图、洞察与诗人联动。"""
    if filtered.empty:
        _empty_state("当前筛选没有匹配作品，请调整筛选条件或点击“清除全部筛选”。")
        return
    poem_image, image_stats = _filtered_image_data(data, set(filtered["poem_id"]))
    st.markdown(f'<div class="tiny">当前范围：{len(filtered)} 首 / {filtered["author"].nunique()} 位诗人</div>', unsafe_allow_html=True)
    _metric_strip(
        [
            (f"{len(filtered):,}", "诗词作品"),
            (f"{filtered['author'].nunique()}", "代表诗人"),
            (f"{image_stats['image_name'].nunique()}", "识别意象"),
            (f"{int(poem_image['count'].sum()):,}", "意象出现"),
        ]
    )
    if len(filtered) < 5:
        _empty_state(f"当前筛选仅有 {len(filtered)} 首作品，样本不足，暂不生成稳定图表。请扩大筛选范围。")
        return
    if image_stats.empty:
        _empty_state("当前作品中未识别到词典意象，无法生成意象分布图。")
        return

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
        percentages = theme_counts / max(len(filtered), 1) * 100
        theme_fig = go.Figure(
            go.Bar(
                x=theme_counts.values,
                y=theme_counts.index,
                orientation="h",
                marker={"color": MOSS},
                text=[f"{int(value)} 首 · {percent:.1f}%" for value, percent in zip(theme_counts.values, percentages.values)],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>%{x} 首 · %{customdata:.1f}%<extra></extra>",
                customdata=percentages.values,
            )
        )
        theme_fig.update_layout(title="作品题材分布", xaxis_range=[0, max(theme_counts.max() * 1.22, 1)])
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

    _section("意象矩形树图", "IMAGE TREEMAP")
    tree_data = image_stats.head(40)
    tree_fig = go.Figure(
        go.Treemap(
            labels=tree_data["image_name"],
            parents=[""] * len(tree_data),
            values=tree_data["total_count"],
            marker={"colors": [CATEGORY_COLORS.get(category, GOLD) for category in tree_data["category"]]},
            customdata=np.stack([tree_data["category"], tree_data["poem_count"]], axis=-1),
            textinfo="label+value",
            hovertemplate="%{label}<br>出现 %{value} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[0]}<extra></extra>",
        )
    )
    _plot_layout(tree_fig, 470, False)
    st.plotly_chart(tree_fig, use_container_width=True, config=PLOT_CONFIG)

    _section("自动洞察", "AUTO INSIGHTS")
    filtered_ids = set(filtered["poem_id"])
    pair_counter: Counter[tuple[str, str]] = Counter()
    for _, group in poem_image[poem_image["poem_id"].isin(filtered_ids)].groupby("poem_id", observed=True):
        names = sorted(group["image_name"].astype(str).unique())
        pair_counter.update(combinations(names, 2))
    common_pair = pair_counter.most_common(1)[0] if pair_counter else (("暂无明显共现", "—"), 0)
    top_image = image_stats.iloc[0]
    top_theme = theme_counts.sort_values(ascending=False).index[0]
    theme_share = theme_counts.max() / max(len(filtered), 1) * 100
    insight_items = [
        ("最高频意象", f"{top_image['image_name']}出现 {int(top_image['total_count'])} 次，覆盖 {int(top_image['poem_count'])} 首作品。"),
        ("最常见意象组合", f"{common_pair[0][0]} — {common_pair[0][1]} 共现 {int(common_pair[1])} 首。"),
        ("主导题材", f"{top_theme}占当前作品的 {theme_share:.1f}%。"),
    ]
    cards = "".join(
        f'<div class="insight-card"><strong>{html.escape(title)}</strong><span>{html.escape(text)}</span></div>'
        for title, text in insight_items
    )
    st.markdown(f'<div class="insight-grid">{cards}</div>', unsafe_allow_html=True)

    _section("诗人作品排行", "POET RANKING · 点击柱形联动作品列表")
    ranking = filtered.groupby("author", observed=True).size().sort_values(ascending=False)
    selected_author = st.session_state.get("overview_author")
    if selected_author not in ranking.index:
        selected_author = None
        st.session_state["overview_author"] = None
    colors = [
        CINNABAR if author == selected_author else "rgba(158,52,40,.30)"
        for author in ranking.index
    ]
    poet_fig = go.Figure(
        go.Bar(
            x=ranking.values,
            y=ranking.index,
            orientation="h",
            marker={"color": colors, "line": {"color": CINNABAR, "width": 0.5}},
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
    try:
        points = event.get("selection", {}).get("points", [])
        if points:
            clicked = str(points[0].get("y") or points[0].get("customdata", ""))
            if clicked and clicked != selected_author:
                st.session_state["overview_author"] = clicked
                st.rerun()
    except Exception:
        pass
    if selected_author:
        st.markdown(f'<div class="note">已选择：{html.escape(str(selected_author))}。下方列出该诗人的作品。</div>', unsafe_allow_html=True)
        display_poems = filtered[filtered["author"] == selected_author].head(10)
    else:
        display_poems = filtered.head(8)
    display_table = display_poems[["title", "author", "period", "theme", "char_count"]].rename(
        columns={"title": "诗题", "author": "诗人", "period": "时期", "theme": "题材", "char_count": "字数"}
    )
    st.dataframe(display_table, use_container_width=True, hide_index=True, height=310)
    _download_csv(filtered, "导出当前筛选诗词 CSV", "filtered_poems.csv", "download_filtered_poems")
    st.markdown(
        '<div class="metric-definition"><strong>指标口径：</strong>作品数按去重诗词统计；意象出现次数为词典词在正文中的累计命中；'
        '覆盖作品数为一首作品只计一次；题材百分比以当前筛选作品总数为分母。</div>',
        unsafe_allow_html=True,
    )

@st.cache_data(show_spinner=False)
def _cached_poet_cosine(
    poems: pd.DataFrame,
    poem_image: pd.DataFrame,
    images: pd.DataFrame,
    authors: tuple[str, ...],
) -> pd.DataFrame:
    """缓存筛选范围内的诗人意象频率余弦相似度。"""
    return poet_image_cosine(poems, poem_image, images, list(authors))

def _compare(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    """在筛选范围内比较最多 3 位诗人的意象频率与题材结构。"""
    if filtered.empty:
        _empty_state("当前筛选没有作品，无法进行诗人对比。请清除筛选后重试。")
        return
    available = sorted(filtered["author"].unique().tolist())
    if len(available) < 2:
        _empty_state(f"当前筛选仅剩 {len(available)} 位诗人，至少需要 2 位才能比较。请清除诗人筛选或扩大范围。")
        return
    default = sorted(available, key=lambda author: -int((filtered["author"] == author).sum()))[:3]
    poets = st.multiselect(
        "选择 2—3 位诗人",
        options=available,
        default=default,
        max_selections=3,
        key="compare_poets",
    )
    if len(poets) < 2:
        _empty_state("请至少选择两位诗人进行比较。")
        return
    controls = st.columns([2, 1, 1])
    top_n = controls[0].slider("意象显示数量", 5, 15, 10, key="compare_top_n")
    measure = controls[1].radio("统计口径", ["出现次数", "覆盖作品数"], horizontal=True, key="compare_measure")
    subset = filtered[filtered["author"].isin(poets)]
    small_samples = [poet for poet in poets if int((subset["author"] == poet).sum()) < 2]
    if small_samples:
        _empty_state(f"以下诗人当前样本不足 2 首：{'、'.join(small_samples)}。结果仅供观察。")

    ranking = (
        data["poem_image"]
        .merge(subset[["poem_id", "author"]], on="poem_id", how="inner")
        .groupby(["author", "image_name"], observed=True)
        .agg(total_count=("count", "sum"), poem_count=("poem_id", "nunique"))
        .reset_index()
    )
    if ranking.empty:
        _empty_state("当前诗人组合没有识别到意象，无法比较。")
        return
    value_col = "total_count" if measure == "出现次数" else "poem_count"
    union_order = ranking.groupby("image_name", observed=True)[value_col].sum().sort_values(ascending=False).head(top_n).index.tolist()
    compare_fig = go.Figure()
    colors = [CINNABAR, MOSS, GOLD]
    for index, poet in enumerate(poets):
        values = ranking[ranking["author"] == poet].set_index("image_name")[value_col].reindex(union_order, fill_value=0)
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
    _plot_layout(compare_fig, 430)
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
                "radialaxis": {"visible": True, "gridcolor": "rgba(31,29,26,.12)", "tickfont": {"size": 10}},
                "angularaxis": {"gridcolor": "rgba(31,29,26,.12)"},
            }
        )
        _plot_layout(radar, 400)
        st.plotly_chart(radar, use_container_width=True, config=PLOT_CONFIG)
    with right:
        _section("意象频率余弦相似度", "COSINE SIMILARITY")
        similarity = _cached_poet_cosine(subset, data["poem_image"], data["images"], tuple(poets))
        matrix = similarity.values.astype(float)
        displayed = matrix.copy()
        text_matrix = [["" for _ in poets] for _ in poets]
        for row_index in range(len(poets)):
            for column_index in range(len(poets)):
                if column_index < row_index:
                    text_matrix[row_index][column_index] = f"{matrix[row_index, column_index]:.0%}"
                else:
                    displayed[row_index, column_index] = np.nan
        heat = go.Figure(
            go.Heatmap(
                z=displayed,
                x=poets,
                y=poets,
                colorscale=[[0, "#eee4d2"], [1, CINNABAR]],
                zmin=0,
                zmax=1,
                text=text_matrix,
                texttemplate="%{text}",
                hovertemplate="%{y} × %{x}<br>余弦相似度 %{z:.3f}<extra></extra>",
                colorbar={"title": "相似度", "thickness": 10},
            )
        )
        heat.update_layout(title="仅显示下三角")
        _plot_layout(heat, 400, False)
        st.plotly_chart(heat, use_container_width=True, config=PLOT_CONFIG)

    _section("共同高频意象", "SHARED IMAGES")
    top_sets = {
        poet: set(ranking[ranking["author"] == poet].nlargest(top_n, value_col)["image_name"])
        for poet in poets
    }
    common = set.intersection(*top_sets.values()) if top_sets else set()
    pair_common = []
    for first, second in combinations(poets, 2):
        shared = top_sets[first] & top_sets[second]
        pair_common.append(f"{first} × {second}：{' / '.join(sorted(shared)) if shared else '无共同 Top 意象'}")
    common_html = "".join(f'<span class="image-chip">{html.escape(name)}</span>' for name in sorted(common))
    st.markdown(
        f'<div class="network-detail"><strong>共同高频意象</strong><br>{common_html or "当前范围内没有共同 Top 意象"}<br><br>'
        + "<br>".join(html.escape(item) for item in pair_common)
        + "</div>",
        unsafe_allow_html=True,
    )

    _section("诗人概览", "POET SUMMARY")
    summary_rows = []
    for poet in poets:
        poet_poems = subset[subset["author"] == poet]
        top_theme = poet_poems["theme"].value_counts().idxmax() if len(poet_poems) else "—"
        summary_rows.append(
            {
                "诗人": poet,
                "作品": len(poet_poems),
                "平均字数": round(float(poet_poems["char_count"].mean()), 1) if len(poet_poems) else 0,
                "主导题材": top_theme,
                "高频意象": " / ".join(sorted(top_sets.get(poet, set()))),
            }
        )
    summary = pd.DataFrame(summary_rows)
    st.dataframe(summary, use_container_width=True, hide_index=True)
    export_col, reset_col = st.columns([1, 1])
    with export_col:
        _download_csv(summary, "导出诗人对比 CSV", "poet_comparison.csv", "download_compare_summary")
    with reset_col:
        st.download_button(
            "导出余弦相似度 CSV",
            data=similarity.to_csv().encode("utf-8-sig"),
            file_name="poet_image_cosine_similarity.csv",
            mime="text/csv",
            key="download_compare_similarity",
        )

@st.cache_data(show_spinner=False)
def _cached_network(
    poems: pd.DataFrame,
    poem_image: pd.DataFrame,
    images: pd.DataFrame,
    categories: tuple[str, ...],
    limit: int,
    min_weight: int,
) -> dict:
    """缓存筛选后的网络布局与统计结果。"""
    return build_filtered_network(poems, poem_image, images, categories, limit, min_weight)


def _image_network(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    """按筛选结果展示降噪网络、共现矩阵、趋势和节点详情。"""
    if len(filtered) < 5:
        _empty_state(f"当前筛选仅有 {len(filtered)} 首作品，样本不足，暂不生成意象网络。请扩大筛选范围。")
        return
    controls = st.columns([1.3, 1, 1, 1])
    categories = controls[0].multiselect(
        "意象类别",
        options=list(CATEGORY_COLORS),
        default=list(CATEGORY_COLORS),
        key="network_categories",
    )
    if not categories:
        _empty_state("请至少选择一个意象类别。")
        return
    top_nodes = controls[1].slider("节点数量", 20, 50, 24, key="network_top_nodes")
    min_weight = controls[2].slider("最小共现次数", 1, 8, 4, key="network_min_weight")
    view_mode = controls[3].radio("视图模式", ["网络图", "共现矩阵"], key="network_view_mode")
    network = _cached_network(filtered, data["poem_image"], data["images"], tuple(categories), top_nodes, min_weight)
    nodes = pd.DataFrame(network["nodes"])
    edges = pd.DataFrame(network["edges"])
    if nodes.empty:
        _empty_state("当前筛选和类别组合下没有可展示的意象节点。")
        return
    if len(nodes) < 2:
        _empty_state("当前意象节点不足 2 个，无法形成网络关系。请降低共现门槛或扩大筛选范围。")
        return
    position = nodes.set_index("name")[["x", "y"]]
    color_map = {row["name"]: CATEGORY_COLORS.get(row["category"], GOLD) for _, row in nodes.iterrows()}
    if not edges.empty:
        edges["left"] = edges["image_a"].map(position["x"])
        edges["right"] = edges["image_b"].map(position["x"])
        edges["top"] = edges["image_a"].map(position["y"])
        edges["bottom"] = edges["image_b"].map(position["y"])

    if view_mode == "网络图":
        _section("意象共现网络", f"{len(nodes)} 个节点 / {len(edges)} 条边")
        fig = go.Figure()
        edge_groups = [
            ("弱共现", edges[edges["weight"] < 8], 1.0, 0.24),
            ("中共现", edges[(edges["weight"] >= 8) & (edges["weight"] < 15)], 1.8, 0.44),
            ("强共现", edges[edges["weight"] >= 15], 2.8, 0.72),
        ]
        for name, group, width, opacity in edge_groups:
            if group.empty:
                continue
            x_values: list[float | None] = []
            y_values: list[float | None] = []
            for row in group.itertuples(index=False):
                x_values.extend([row.left, row.right, None])
                y_values.extend([row.top, row.bottom, None])
            fig.add_trace(
                go.Scatter(
                    x=x_values,
                    y=y_values,
                    mode="lines",
                    line={"width": width, "color": f"rgba(111,103,91,{opacity})"},
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        label_names = set(nodes.head(14)["name"].tolist())
        node_text = [name if name in label_names else "" for name in nodes["name"]]
        hover_text = [
            f"<b>{row.name}</b><br>出现 {row.total_count} 次<br>覆盖 {row.poem_count} 首<br>{row.category}"
            for row in nodes.itertuples(index=False)
        ]
        fig.add_trace(
            go.Scatter(
                x=nodes["x"],
                y=nodes["y"],
                mode="markers+text",
                text=node_text,
                textposition="top center",
                textfont={"size": 11, "color": INK},
                marker={
                    "size": [12 + np.sqrt(count) * 7.2 for count in nodes["poem_count"]],
                    "color": [color_map[name] for name in nodes["name"]],
                    "line": {"width": 1.2, "color": "rgba(255,250,240,.92)"},
                    "opacity": 0.92,
                },
                hovertext=hover_text,
                hovertemplate="%{hovertext}<extra></extra>",
                customdata=nodes["name"].tolist(),
                showlegend=False,
            )
        )
        fig.update_layout(xaxis={"visible": False}, yaxis={"visible": False}, hovermode="closest")
        _plot_layout(fig, 650, False)
        event = st.plotly_chart(
            fig,
            use_container_width=True,
            config=PLOT_CONFIG,
            on_select="rerun",
            selection_mode="points",
            key="network_node_select",
        )
        selected_name = st.session_state.get("network_selected_image")
        try:
            points = event.get("selection", {}).get("points", [])
            if points:
                clicked = points[0].get("customdata")
                clicked = clicked[0] if isinstance(clicked, list) else clicked
                if clicked and clicked != selected_name:
                    st.session_state["network_selected_image"] = str(clicked)
                    st.rerun()
        except Exception:
            pass
        selected_name = st.session_state.get("network_selected_image")
        if selected_name:
            selected_row = nodes[nodes["name"] == selected_name]
            if not selected_row.empty:
                selected = selected_row.iloc[0]
                pairs = network["pairs"]
                related_pairs = pairs[(pairs["image_a"] == selected_name) | (pairs["image_b"] == selected_name)].head(5)
                pair_text = " / ".join(
                    f"{row.image_a}—{row.image_b} {int(row.weight)}首" for row in related_pairs.itertuples(index=False)
                ) or "暂无达到门槛的共现组合"
                related_ids = image_related_poems(data["poem_image"], selected_name, set(filtered["poem_id"]), 5)
                related = filtered[filtered["poem_id"].isin(related_ids)][["title", "author"]]
                related_text = " / ".join(f"{row.title}（{row.author}）" for row in related.itertuples(index=False)) or "暂无相关作品"
                st.markdown(
                    f'<div class="network-detail"><strong>{html.escape(selected_name)}</strong><br>'
                    f'出现 {int(selected["total_count"])} 次，覆盖 {int(selected["poem_count"])} 首作品。<br>'
                    f'常见组合：{html.escape(pair_text)}<br>相关诗词：{html.escape(related_text)}</div>',
                    unsafe_allow_html=True,
                )
    else:
        _section("意象共现矩阵", "CO-OCCURRENCE MATRIX")
        matrix_names = nodes.head(min(15, len(nodes)))["name"].tolist()
        matrix = np.zeros((len(matrix_names), len(matrix_names)), dtype=float)
        index = {name: position for position, name in enumerate(matrix_names)}
        for row in edges.itertuples(index=False):
            if row.image_a in index and row.image_b in index:
                first, second = index[row.image_a], index[row.image_b]
                matrix[first, second] = matrix[second, first] = row.weight
        matrix_fig = go.Figure(
            go.Heatmap(
                z=matrix,
                x=matrix_names,
                y=matrix_names,
                colorscale=[[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]],
                hovertemplate="%{y} × %{x}<br>共现 %{z} 首<extra></extra>",
                colorbar={"title": "共现作品", "thickness": 10},
            )
        )
        _plot_layout(matrix_fig, 650, False)
        st.plotly_chart(matrix_fig, use_container_width=True, config=PLOT_CONFIG)

    left, right = st.columns([1, 1])
    with left:
        _section("中心意象", "CENTRAL NODES")
        central = nodes.head(10)[["name", "category", "total_count", "poem_count"]].rename(
            columns={"name": "意象", "category": "类别", "total_count": "出现次数", "poem_count": "覆盖作品"}
        )
        st.dataframe(central, use_container_width=True, hide_index=True, height=350)
        _download_csv(central, "导出中心意象 CSV", "network_nodes.csv", "download_network_nodes")
    with right:
        _section("常见意象组合", "CO-OCCURRENCE PAIRS")
        pair_rows = network["pairs"].head(8).rename(columns={"image_a": "意象 A", "image_b": "意象 B", "weight": "共现作品"})
        st.dataframe(pair_rows, use_container_width=True, hide_index=True, height=350)
        _download_csv(pair_rows, "导出共现组合 CSV", "network_pairs.csv", "download_network_pairs")

    _section("意象的时间流向", "FILTERED TEMPORAL TREND")
    filtered_trends = build_filtered_trends(filtered, data["poem_image"])
    if filtered_trends.empty:
        _empty_state("当前筛选没有可用于趋势统计的意象数据。")
        return
    if filtered["period"].nunique() < 2:
        _empty_state("当前筛选只包含一个时期，趋势图无法比较时期变化；仅保留时期热力图供查看。")
    available_names = filtered_trends.groupby("image_name", observed=True)["poem_count"].sum().sort_values(ascending=False).head(20).index.tolist()
    chosen = st.multiselect(
        "选择 1—6 个意象观察时期变化",
        available_names,
        default=available_names[:5],
        max_selections=6,
        key="trend_images",
    )
    if chosen:
        line = go.Figure()
        trend_colors = [CINNABAR, MOSS, GOLD, BLUE, "#7d4337", "#4f6652"]
        for index, image_name in enumerate(chosen):
            part = filtered_trends[filtered_trends["image_name"] == image_name].set_index("period").reindex(PERIOD_ORDER)
            line.add_trace(
                go.Scatter(
                    x=PERIOD_ORDER,
                    y=(part["poem_share"].fillna(0) * 100).values,
                    mode="lines+markers",
                    name=image_name,
                    line={"width": 2.1, "color": trend_colors[index % len(trend_colors)]},
                    marker={"size": 7},
                    hovertemplate=f"{image_name}<br>%{{x}}：%{{y:.1f}}%<extra></extra>",
                )
            )
        line.update_layout(title="当前筛选下的意象覆盖率", yaxis_title="作品覆盖率 %")
        _plot_layout(line, 430)
        st.plotly_chart(line, use_container_width=True, config=PLOT_CONFIG)
        _download_csv(filtered_trends, "导出当前趋势 CSV", "filtered_image_trends.csv", "download_filtered_trends")

    _section("时期 × 意象热力图", "FILTERED PERIOD HEATMAP")
    heat_names = nodes.head(16)["name"].tolist()
    heat_rows = []
    for image_name in heat_names:
        values = []
        for period in PERIOD_ORDER:
            row = filtered_trends[(filtered_trends["image_name"] == image_name) & (filtered_trends["period"] == period)]
            values.append(float(row["poem_share"].iloc[0] * 100) if len(row) else 0.0)
        heat_rows.append(values)
    heat_fig = go.Figure(
        go.Heatmap(
            z=heat_rows,
            x=PERIOD_ORDER,
            y=heat_names,
            colorscale=[[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]],
            hovertemplate="%{y}<br>%{x}：%{z:.1f}%<extra></extra>",
            colorbar={"title": "覆盖率 %", "thickness": 10},
        )
    )
    heat_fig.update_layout(title="当前筛选下的 Top 意象覆盖率")
    _plot_layout(heat_fig, 520, False)
    st.plotly_chart(heat_fig, use_container_width=True, config=PLOT_CONFIG)

def _ai_analysis(data: dict[str, pd.DataFrame], filtered: pd.DataFrame) -> None:
    """全量诗人聚类、相似度与词频分析；顶部筛选不作用于本页。"""
    features = data["poet_features"].copy()
    clusters = data["cluster_summary"].copy()
    full_poems = data["poems"]
    pca_variance = data["pca_variance"].copy()
    _metric_strip(
        [
            (f"{len(features)}", "聚类诗人"),
            (f"{clusters.shape[0]}", "风格聚类"),
            ("TF-IDF", "文本向量化"),
            ("K-Means", "无监督聚类"),
        ]
    )
    _note(
        f"本页使用全量 {len(full_poems)} 首作品分析，顶部筛选不作用于聚类、相似度和词频统计。"
        "聚类仅依据字符 TF-IDF 特征，是统计意义上的风格邻近，不代表文学价值判断。"
    )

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
                name=f"{row['cluster_label']} · {row['cluster_subtitle']}",
                customdata=np.stack([members["top_images"], members["keywords"], members["poem_count"]], axis=-1),
                hovertemplate="<b>%{text}</b><br>作品 %{customdata[2]} 首<br>高频意象：%{customdata[0]}<br>文本特征：%{customdata[1]}<extra></extra>",
            )
        )
    variance_map = pca_variance.set_index("component")["explained_variance_ratio"].to_dict()
    scatter.update_layout(
        title="诗人文本特征 PCA 投影",
        xaxis_title=f"主成分 1（解释方差 {variance_map.get(1, 0):.1%}）",
        yaxis_title=f"主成分 2（解释方差 {variance_map.get(2, 0):.1%}）",
    )
    _plot_layout(scatter, 520)
    st.plotly_chart(scatter, use_container_width=True, config=PLOT_CONFIG)

    cards = "".join(
        f'<div class="poet-card"><strong>{html.escape(str(row.cluster_label))}</strong>'
        f'<span>{html.escape(str(row.cluster_subtitle))}<br>{html.escape(str(row.poets))}<br>'
        f'意象：{html.escape(str(row.top_images))}</span></div>'
        for row in clusters.itertuples(index=False)
    )
    st.markdown(f'<div class="poet-card-grid">{cards}</div>', unsafe_allow_html=True)

    _section("词频统计", "WORD FREQUENCY · FULL DATASET")
    word_controls = st.columns([2, 1])
    top_word_count = word_controls[0].slider("显示词数", 10, 30, 20, key="word_top_n")
    word_measure = word_controls[1].radio("统计口径", ["出现次数", "每千字频次"], horizontal=True, key="word_measure")
    poem_word = data["poem_word"][data["poem_word"]["poem_id"].isin(set(full_poems["poem_id"]))].copy()
    if poem_word.empty:
        _empty_state("全量作品中暂无可统计词频。")
    else:
        word_stats = (
            poem_word.groupby("word", observed=True)
            .agg(出现次数=("count", "sum"), 覆盖作品=("poem_id", "nunique"))
            .reset_index()
        )
        if word_measure == "每千字频次":
            total_chars = max(float(full_poems["char_count"].sum()), 1.0)
            word_stats["频次"] = word_stats["出现次数"] / total_chars * 1000
            x_title = "每千字出现次数"
        else:
            word_stats["频次"] = word_stats["出现次数"].astype(float)
            x_title = "出现次数"
        word_stats = word_stats.sort_values(["频次", "覆盖作品"], ascending=False).head(top_word_count)
        left_word, right_word = st.columns([1.45, 1])
        with left_word:
            plot_stats = word_stats.sort_values("频次")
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
                word_stats[["word", "出现次数", "覆盖作品", "频次"]].rename(columns={"word": "词语", "频次": "统计值"}).round(2),
                use_container_width=True,
                hide_index=True,
                height=490,
            )
        _note("词频由 jieba 分词并结合意象自定义词典统计；单字词仅保留预设核心意象，常见虚词已过滤。")
        _download_csv(word_stats, "导出全量词频 CSV", "word_frequency.csv", "download_ai_word_frequency")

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
        matrix = similarity.values.astype(float).copy()
        np.fill_diagonal(matrix, np.nan)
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
        matrix_fig.update_layout(title="对角线已隐藏")
        _plot_layout(matrix_fig, 470, False)
        st.plotly_chart(matrix_fig, use_container_width=True, config=PLOT_CONFIG)

    _section("文本特征与代表意象", "FEATURES")
    selected_row = features[features["author"] == selected].iloc[0]
    detail = f"""
    <div class="poem-paper">
      <div class="poem-title">{html.escape(str(selected_row['author']))}</div>
      <div class="poem-meta">{int(selected_row['poem_count'])} 首作品 · 平均 {float(selected_row['avg_length']):.1f} 字 · {html.escape(str(selected_row['cluster_label']))} · {html.escape(str(selected_row['cluster_subtitle']))}</div>
      <div class="tiny">高频意象</div><div>{''.join(f'<span class="image-chip">{html.escape(x.strip())}</span>' for x in str(selected_row['top_images']).split('/') if x.strip())}</div>
      <div class="tiny" style="margin-top:.7rem">字符 TF-IDF 特征</div><div>{''.join(f'<span class="image-chip">{html.escape(x.strip())}</span>' for x in str(selected_row['keywords']).split('/') if x.strip())}</div>
    </div>
    """
    st.markdown(detail, unsafe_allow_html=True)
    cluster_table = clusters[["cluster_label", "cluster_subtitle", "poet_count", "poets", "top_images", "top_terms"]].rename(
        columns={"cluster_label": "聚类", "cluster_subtitle": "语义副标题", "poet_count": "人数", "poets": "诗人", "top_images": "高频意象", "top_terms": "文本特征"}
    )
    st.dataframe(cluster_table, use_container_width=True, hide_index=True)
    export_columns = st.columns(2)
    with export_columns[0]:
        _download_csv(cluster_table, "导出聚类摘要 CSV", "cluster_summary.csv", "download_cluster_summary")
    with export_columns[1]:
        st.download_button(
            "导出相似度矩阵 CSV",
            data=similarity.to_csv().encode("utf-8-sig"),
            file_name="poet_similarity.csv",
            mime="text/csv",
            key="download_poet_similarity",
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
    """在筛选范围内检索诗词，并提供分页、推荐解释和导出。"""
    poems = filtered.copy()
    image_dictionary = data["images"].copy()
    poem_image = data["poem_image"]
    st.text_input(
        "搜索诗题、作者、正文或意象",
        placeholder="例如：李白 / 明月 / 孤舟 / 边塞",
        key="search_query",
        on_change=_reset_search_limit,
    )
    query = st.session_state.get("search_query", "").strip()
    action_left, action_right, action_count = st.columns([1, 1, 3])
    action_left.button("清空搜索", key="clear_search", on_click=_clear_search_state, use_container_width=True)
    action_right.button("重置筛选", key="reset_search_filters", on_click=_reset_all_callback, use_container_width=True)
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

    if poems.empty:
        _empty_state("当前筛选范围内没有匹配作品，请清空搜索词或重置筛选条件。")
        st.button("清空搜索", key="clear_search_empty", on_click=_clear_search_state)
        return

    result_table = poems[["poem_id", "title", "author", "period", "theme", "char_count"]].copy()
    result_table["意象"] = result_table["poem_id"].map(image_lookup).fillna("")
    limit = int(st.session_state.get("search_limit", 30))
    displayed = result_table.head(limit)
    action_count.markdown(
        f'<div class="tiny">共找到 {len(result_table)} 首，当前显示 {len(displayed)} 首</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        displayed[["title", "author", "period", "theme", "char_count", "意象"]].rename(
            columns={"title": "诗题", "author": "诗人", "period": "时期", "theme": "题材", "char_count": "字数"}
        ),
        use_container_width=True,
        hide_index=True,
        height=min(300, 36 + len(displayed) * 35),
    )
    if limit < len(result_table):
        st.button(
            f"显示更多（剩余 {len(result_table) - limit} 首）",
            key="show_more_search",
            on_click=lambda: st.session_state.__setitem__("search_limit", limit + 30),
        )
    _download_csv(result_table, "导出检索结果 CSV", "search_results.csv", "download_search_results")

    options = displayed["poem_id"].tolist()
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
        _section("相近作品", "SIMILAR POEMS · RELATIVE RANK")
        poem_ids = tuple(sorted(filtered["poem_id"].astype(str).tolist()))
        recommendations = recommend_poems_cached(str(poem_id), poem_ids)
        if recommendations.empty:
            _empty_state("当前筛选范围内没有足够的相近作品。")
        else:
            maximum = max(float(recommendations["similarity"].max()), 1e-9)
            for rank, row in enumerate(recommendations.itertuples(index=False), start=1):
                common = common_poem_features(data["poem_word"], data["poem_image"], str(poem_id), str(row.poem_id))
                explanation_parts = []
                if common["images"]:
                    explanation_parts.append("共同意象：" + " / ".join(common["images"]))
                if common["words"]:
                    explanation_parts.append("共同词语：" + " / ".join(common["words"]))
                explanation = "；".join(explanation_parts) or "文本用字与句式较接近"
                relative = float(row.similarity) / maximum * 100
                st.markdown(
                    f'<div style="padding:.7rem 0;border-bottom:1px solid rgba(31,29,26,.12)">'
                    f'<strong>{rank}. {html.escape(str(row.title))}</strong><br>'
                    f'<span class="tiny">{html.escape(str(row.author))} · {html.escape(str(row.theme))} · 相对匹配度 {relative:.0f}%</span><br>'
                    f'<span class="tiny">{html.escape(explanation)}</span></div>',
                    unsafe_allow_html=True,
                )
        _note("相近作品按当前筛选范围内的相对匹配度排序，不展示低绝对相似度；解释来自共同意象与共同词语。")

@st.cache_data(show_spinner=False)
def recommend_poems_cached(poem_id: str, poem_ids: tuple[str, ...]) -> pd.DataFrame:
    """缓存筛选范围内的相似诗词推荐。"""
    poems = load_data()["poems"]
    subset = poems[poems["poem_id"].astype(str).isin(set(poem_ids))]
    return recommend_poems(subset, poem_id, limit=5)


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
    if filtered.empty and page != "AI 风格分析":
        _empty_state("当前筛选组合没有作品，请调整筛选条件或点击“清除全部筛选”。")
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