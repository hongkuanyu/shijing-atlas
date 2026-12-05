"""诗境图谱交互式词频分析工作台。"""

from __future__ import annotations

import html
import tempfile
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.config import (
    IMAGES_CSV,
    INK,
    PERIOD_ORDER,
    POEM_WORD_FREQUENCY_CSV,
    POEMS_CSV,
    THEME_ORDER,
)
from modules.interactive_charts import (
    CATEGORY_COLORS,
    MEASURE_LABELS,
    category_radar,
    comparison_bar,
    empty_figure,
    frequency_bar,
    sample_size_bar,
    trend_heatmap,
    trend_line,
    wordcloud_figure,
)
from modules.visual_analysis import (
    category_composition,
    filter_poems,
    scope_metrics,
)
from modules.word_analysis import (
    build_word_stats,
    compare_poets_words,
    generate_word_insights,
    period_word_trends,
    word_detail,
)
from modules.basic_wordcloud import create_wordcloud_from_frequencies
from modules.wordcloud_service import build_radial_word_layout

PLOT_CONFIG = {"displayModeBar": False, "responsive": True}
VIEWS = ["总览", "词频探索", "诗人对比", "时期趋势"]
MEASURE_OPTIONS = {"出现次数": "count", "覆盖作品数": "poem", "每千字频次": "per1000"}


@st.cache_data(show_spinner=False)
def _load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    poems = pd.read_csv(POEMS_CSV, encoding="utf-8-sig")
    images = pd.read_csv(IMAGES_CSV, encoding="utf-8-sig")
    poem_word = pd.read_csv(POEM_WORD_FREQUENCY_CSV, encoding="utf-8-sig")
    poems["poem_id"] = poems["poem_id"].astype(str)
    poem_word["poem_id"] = poem_word["poem_id"].astype(str)
    return poems, images, poem_word


@st.cache_data(show_spinner=False)
def _cached_basic_wordcloud(frequencies: tuple[tuple[str, float], ...]) -> bytes:
    with tempfile.TemporaryDirectory() as directory:
        output_path = Path(directory) / "wordcloud.png"
        create_wordcloud_from_frequencies(dict(frequencies), output_path, width=1200, height=820, max_words=56)
        return output_path.read_bytes()


@st.cache_data(show_spinner=False)
def _cached_wordcloud_layout(
    frequencies: tuple[tuple[str, float], ...],
    categories: tuple[tuple[str, str], ...],
    max_words: int,
) -> pd.DataFrame:
    return build_radial_word_layout(dict(frequencies), dict(categories), max_words=max_words)


MEASURE_COLUMNS = {"count": "count", "poem": "poem_count", "per1000": "per_1000"}


def _ease_out_cubic(progress: float) -> float:
    return 1.0 - (1.0 - progress) ** 3


def _render_animated_frequency_bar(
    stats: pd.DataFrame,
    measure: str,
    top_n: int,
    selected_word: str | None,
    chart_key: str,
) -> object:
    """用 Python 逐帧更新柱形，让数值从 0 增长到最终值。"""
    column = MEASURE_COLUMNS[measure]
    top = stats.head(top_n)
    token = (
        measure,
        top_n,
        tuple(zip(top["word"].astype(str), top[column].astype(float))),
    )
    state_key = f"_bar_animation_token_{chart_key}"
    if st.session_state.get(state_key) != token:
        placeholder = st.empty()
        progress_values = [0.0, 0.04, 0.09, 0.15, 0.23, 0.33, 0.45, 0.59, 0.74, 0.88, 1.0]
        for index, progress in enumerate(progress_values):
            animated = stats.copy()
            animated[column] = animated[column].astype(float) * _ease_out_cubic(progress)
            placeholder.plotly_chart(
                frequency_bar(animated, measure, top_n, selected_word),
                width="stretch",
                config=PLOT_CONFIG,
                key=f"{chart_key}_grow_{index}",
            )
            time.sleep(0.035)
        st.session_state[state_key] = token
        placeholder.empty()
    return st.plotly_chart(
        frequency_bar(stats, measure, top_n, selected_word),
        width="stretch",
        config=PLOT_CONFIG,
        on_select="rerun",
        selection_mode="points",
        key=chart_key,
    )

def _css() -> str:
    return r'''
    <style>
    @font-face {
      font-family: 'MaShanZheng';
      src: url('/app/static/fonts/MaShanZheng-wordcloud.woff') format('woff');
      font-display: swap;
    }
    :root {
      --paper: #f4eddd;
      --paper-light: #fbf7ee;
      --ink: #20231f;
      --ink-soft: #6d675d;
      --cinnabar: #9e3428;
      --moss: #5f705c;
      --gold: #a57f49;
      --blue: #526d7a;
      --line: rgba(32,35,31,.15);
      --line-soft: rgba(32,35,31,.08);
      --shadow: 0 18px 44px rgba(67,48,27,.06);
    }
    html, body, [class*="css"] {
      font-family: "Noto Serif SC", "Songti SC", "STSong", "SimSun", serif;
      color: var(--ink);
    }
    .stApp {
      background:
        radial-gradient(circle at 8% 3%, rgba(158,52,40,.075), transparent 31rem),
        radial-gradient(circle at 92% 24%, rgba(95,112,92,.07), transparent 36rem),
        linear-gradient(180deg, #faf6ed 0%, var(--paper) 58%, #eee4d2 100%);
    }
    header[data-testid="stHeader"] { display: none; }
    .stDeployButton { display: none; }
    #MainMenu { visibility: hidden; }
    .block-container {
      max-width: 1460px;
      padding-top: 1.1rem;
      padding-bottom: 3.2rem;
    }
    [data-testid="stSidebar"] {
      background: #20231f;
      border-right: 1px solid rgba(255,255,255,.08);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.1rem; }
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span, [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { color: #f3ebdd !important; }
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-baseweb="input"] > div {
      background: #f8f2e7 !important;
      border-color: rgba(255,255,255,.18) !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] span,
    [data-testid="stSidebar"] [data-baseweb="input"] input { color: var(--ink) !important; }
    [data-testid="stSidebar"] [data-baseweb="tag"] { background: rgba(158,52,40,.18) !important; }
    [data-testid="stSidebar"] [data-baseweb="tag"] span { color: #fff8ec !important; }
    [data-testid="stSidebar"] .stButton > button {
      width: 100%;
      border-color: rgba(255,255,255,.25);
      background: transparent;
      color: #f3ebdd;
    }
    [data-testid="stSidebar"] .stButton > button:hover { border-color: #d8b779; color: #fff; }
    .side-brand {
      display: grid; grid-template-columns: 46px minmax(0,1fr); gap: 12px; align-items: center;
      padding: 2px 0 18px; margin-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,.16);
    }
    .side-seal {
      display: grid; place-items: center; width: 44px; height: 44px; border-radius: 5px 8px 6px 8px;
      background: var(--cinnabar); color: #fff8ea; font: 400 1.35rem/1 "STKaiti", "KaiTi", serif;
      transform: rotate(-2deg);
    }
    .side-brand strong { display: block; color: #fffaf0; font-size: 1.04rem; letter-spacing: .08em; }
    .side-brand small { color: rgba(243,235,221,.62); font-size: .7rem; letter-spacing: .08em; }
    .app-hero {
      display: grid; grid-template-columns: 66px minmax(0,1fr) auto; gap: 22px; align-items: center;
      min-height: 122px; border-top: 1px solid rgba(32,35,31,.7); border-bottom: 1px solid var(--line);
    }
    .hero-seal {
      display: grid; place-items: center; width: 58px; height: 58px; border-radius: 5px 8px 6px 8px;
      background: var(--cinnabar); color: #fff8ea; box-shadow: inset 0 0 0 4px rgba(255,248,234,.15);
      font: 400 1.65rem/1 "STKaiti", "KaiTi", serif; transform: rotate(-2deg);
    }
    .hero-copy small { color: var(--ink-soft); letter-spacing: .14em; font-size: .68rem; }
    .hero-copy h1 {
      margin: 1px 0 0; font: 400 clamp(2.35rem,4vw,3.75rem)/1 "STKaiti", "KaiTi", "Songti SC", serif;
      letter-spacing: .11em; color: var(--ink);
    }
    .hero-copy p { margin: 6px 0 0; color: var(--ink-soft); font-size: .82rem; letter-spacing: .07em; }
    .hero-verse {
      max-height: 100px; padding-left: 16px; border-left: 1px solid rgba(158,52,40,.32); color: var(--ink-soft);
      writing-mode: vertical-rl; text-orientation: upright; letter-spacing: .12em; line-height: 1.75; font-size: .74rem;
    }
    .kpi-grid {
      display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 0; margin: 14px 0 10px;
      border-top: 1px solid rgba(32,35,31,.22); border-bottom: 1px solid var(--line);
      background: rgba(255,255,255,.22);
    }
    .kpi-card { min-height: 76px; padding: 11px 17px 10px; border-left: 1px solid var(--line); }
    .kpi-card:first-child { border-left: 0; }
    .kpi-card span { color: var(--ink-soft); font-size: .68rem; letter-spacing: .07em; }
    .kpi-card strong {
      display: block; margin-top: 3px; color: var(--ink); font-size: clamp(1.55rem,2.7vw,2rem);
      line-height: 1.08; font-weight: 500; font-variant-numeric: tabular-nums;
    }
    .kpi-card em { display: block; margin-top: 3px; color: var(--ink-soft); font-size: .65rem; font-style: normal; }
    .scope-line {
      display: flex; flex-wrap: wrap; gap: 7px; align-items: center; margin: 8px 0 12px;
      color: var(--ink-soft); font-size: .74rem;
    }
    .scope-chip {
      display: inline-block; padding: 3px 9px; border: 1px solid rgba(158,52,40,.25);
      background: rgba(158,52,40,.045); color: var(--cinnabar);
    }
    .quick-label { margin: 13px 0 5px; color: var(--ink-soft); font-size: .73rem; letter-spacing: .06em; }
    div[role="radiogroup"] {
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 3px;
      width: min(560px, 100%); padding: 3px; border: 1px solid var(--line);
      background: rgba(255,255,255,.22); margin: 3px 0 14px;
    }
    div[role="radiogroup"] button {
      border: 0 !important; border-radius: 1px !important; background: transparent !important;
      color: var(--ink-soft) !important; font-family: inherit !important; transition: background .18s ease, color .18s ease;
    }
    div[role="radiogroup"] button[data-selected="true"] {
      background: var(--ink) !important; color: var(--paper) !important;
    }
    div[role="radiogroup"] button[data-selected="true"] p { color: var(--paper) !important; }
    div[data-testid="stSegmentedControl"] button {
      border: 0 !important; background: transparent !important; color: var(--ink-soft) !important;
      font-family: inherit !important;
    }
    div[data-testid="stSegmentedControl"] button[aria-pressed="true"] {
      background: var(--ink) !important; color: var(--paper) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
      border-color: var(--line) !important;
      border-radius: 2px !important;
      background: rgba(251,247,238,.58) !important;
      box-shadow: 0 10px 30px rgba(67,48,27,.045);
    }
    .panel-title {
      display: flex; justify-content: space-between; gap: 20px; align-items: baseline;
      margin: 0 0 8px; padding-bottom: 7px; border-bottom: 1px solid var(--line-soft);
    }
    .panel-title strong { color: var(--ink); font-size: 1.02rem; letter-spacing: .04em; }
    .panel-title span { color: var(--ink-soft); font-size: .67rem; }
    .word-summary {
      display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 8px; margin: 10px 0 14px;
    }
    .word-summary div { padding: 11px 13px; border-left: 2px solid var(--gold); background: rgba(255,255,255,.3); }
    .word-summary span { display: block; color: var(--ink-soft); font-size: .69rem; }
    .word-summary b { display: block; color: var(--ink); font-size: 1.25rem; font-weight: 500; }
    .insight-grid { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 10px; }
    .insight-card {
      padding: 13px 14px; min-height: 116px; border-top: 1px solid rgba(158,52,40,.45);
      background: rgba(255,255,255,.3);
    }
    .insight-card strong { display: block; margin-bottom: 6px; color: var(--cinnabar); font-size: .8rem; }
    .insight-card span { color: var(--ink-soft); font-size: .73rem; line-height: 1.65; }
    .compare-grid { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 10px; }
    .compare-card { padding: 13px 14px; background: rgba(255,255,255,.3); border-top: 1px solid var(--line); }
    .compare-card strong { display: block; margin-bottom: 7px; font-size: .9rem; }
    .compare-card p { margin: 4px 0; color: var(--ink-soft); font-size: .72rem; line-height: 1.6; }
    .chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
    .word-chip {
      display: inline-block; padding: 3px 8px; border: 1px solid rgba(95,112,92,.25);
      background: rgba(95,112,92,.055); color: var(--moss); font-size: .72rem;
    }
    mark { padding: 0 .1em; background: rgba(158,52,40,.13); color: var(--cinnabar); }
    .poem-card { padding: 12px 14px; border-left: 2px solid var(--cinnabar); background: rgba(255,255,255,.3); }
    .poem-card strong { font-size: .94rem; }
    .poem-card small { margin-left: 8px; color: var(--ink-soft); font-size: .7rem; }
    .poem-card p { margin: 8px 0 0; color: var(--ink-soft); font-size: .78rem; line-height: 1.8; white-space: normal; }
    .empty-card { padding: 28px 20px; text-align: center; color: var(--ink-soft); border: 1px dashed var(--line); }
    .st-key-overview_toolbar, .st-key-explore_toolbar, .st-key-compare_toolbar, .st-key-trend_toolbar {
      background: rgba(255,255,255,.2) !important;
    }
    .st-key-overview_toolbar [data-testid="stVerticalBlockBorderWrapper"],
    .st-key-explore_toolbar [data-testid="stVerticalBlockBorderWrapper"],
    .st-key-compare_toolbar [data-testid="stVerticalBlockBorderWrapper"],
    .st-key-trend_toolbar [data-testid="stVerticalBlockBorderWrapper"] { box-shadow: none !important; }
    @keyframes cloudGrow {
      from { opacity: 0; transform: scale(.72); }
      60% { opacity: 1; }
      to { opacity: 1; transform: scale(1); }
    }
    .moon-cloud-stage { overflow: hidden; padding: 6px; }
    .moon-cloud-stage img {
      display: block; width: 100%; transform-origin: center;
      animation: cloudGrow 1.8s cubic-bezier(.16, 1, .3, 1) both;
      will-change: transform, opacity;
    }
    .cloud-legend { display: flex; flex-wrap: wrap; gap: 7px 14px; margin: 8px 2px 2px; color: var(--ink-soft); font-size: .7rem; }
    .cloud-legend span { display: inline-flex; gap: 5px; align-items: center; }
    .cloud-legend i { width: 7px; height: 7px; border-radius: 50%; background: var(--swatch); }
    .method-note { margin-top: 18px; padding-top: 12px; border-top: 1px solid var(--line); color: var(--ink-soft); font-size: .7rem; line-height: 1.7; }
    footer { margin-top: 30px; padding-top: 15px; border-top: 1px solid var(--line); color: var(--ink-soft); font-size: .69rem; }
    .stButton > button {
      border-radius: 2px; border-color: rgba(158,52,40,.3); color: var(--cinnabar);
      background: rgba(255,255,255,.22); font-family: inherit;
    }
    .stButton > button:hover { border-color: var(--cinnabar); background: rgba(158,52,40,.06); color: var(--cinnabar); }
    [data-testid="stDataFrame"] { border: 1px solid var(--line); }
    @media (max-width: 1050px) {
      .kpi-grid, .insight-grid { grid-template-columns: repeat(2, minmax(0,1fr)); }
      .word-summary { grid-template-columns: repeat(2, minmax(0,1fr)); }
      .compare-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 700px) {
      .app-hero { grid-template-columns: 58px minmax(0,1fr); gap: 15px; min-height: 124px; }
      .hero-seal { width: 52px; height: 52px; font-size: 1.5rem; }
      .hero-copy h1 { font-size: 2.35rem; }
      .hero-verse { display: none; }
      .kpi-grid, .insight-grid, .word-summary { grid-template-columns: 1fr 1fr; }
      .kpi-card { min-height: 82px; }
      div[role="radiogroup"] { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (prefers-reduced-motion: reduce) {
      .moon-cloud-stage img { animation: none !important; }
    }
    </style>
    '''


def _hero() -> None:
    st.markdown(
        '''
        <header class="app-hero">
          <div class="hero-seal" aria-hidden="true">诗</div>
          <div class="hero-copy">
            <small>唐诗词频与意象可视化</small>
            <h1>诗境图谱</h1>
            <p>筛选作品 · 探索词语 · 对比诗人 · 观察时期变化</p>
          </div>
          <div class="hero-verse" aria-hidden="true">今人不见古时月　今月曾经照古人</div>
        </header>
        ''',
        unsafe_allow_html=True,
    )


def _panel_title(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="panel-title"><strong>{html.escape(title)}</strong><span>{html.escape(subtitle)}</span></div>',
        unsafe_allow_html=True,
    )


def _kpis(poems: pd.DataFrame, stats: pd.DataFrame, image_only: bool) -> None:
    metrics = scope_metrics(poems)
    top_word = str(stats.iloc[0]["word"]) if not stats.empty else "—"
    top_count = int(stats.iloc[0]["count"]) if not stats.empty else 0
    word_label = "\u610f\u8c61\u8bcd\u6b21" if image_only else "\u6709\u6548\u8bcd\u6b21"
    st.markdown(
        f'''
        <div class="kpi-grid">
          <div class="kpi-card"><span>当前作品</span><strong>{metrics['poems']:,}</strong><em>首唐诗</em></div>
          <div class="kpi-card"><span>涉及诗人</span><strong>{metrics['poets']:,}</strong><em>位诗人</em></div>
          <div class="kpi-card"><span>{word_label}</span><strong>{int(stats['count'].sum()) if not stats.empty else 0:,}</strong><em>{len(stats):,} 个独立词</em></div>
          <div class="kpi-card"><span>最高频词</span><strong>{html.escape(top_word)}</strong><em>出现 {top_count:,} 次</em></div>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def _scope_chips(periods: list[str], authors: list[str], themes: list[str], image_only: bool) -> None:
    chips = []
    if periods and len(periods) < len(PERIOD_ORDER):
        chips.append("时期：" + " / ".join(periods))
    if authors:
        chips.append("诗人：" + " / ".join(authors))
    if themes:
        chips.append("题材：" + " / ".join(themes))
    if image_only:
        chips.append("仅意象词")
    if not chips:
        chips = ["全部唐诗作品"]
    content = "".join(f'<span class="scope-chip">{html.escape(chip)}</span>' for chip in chips)
    st.markdown(f'<div class="scope-line"><strong>当前范围</strong>{content}</div>', unsafe_allow_html=True)


def _reset_filters() -> None:
    st.session_state["f_periods"] = list(PERIOD_ORDER)
    st.session_state["f_authors"] = []
    st.session_state["f_themes"] = []
    st.session_state["f_image_only"] = True
    st.session_state["selected_word"] = None
    st.session_state.pop("trend_words", None)
    st.session_state.pop("compare_poets", None)

def _sidebar(poems: pd.DataFrame) -> tuple[list[str], list[str], list[str], bool]:
    st.sidebar.markdown(
        '<div class="side-brand"><div class="side-seal">诗</div><div><strong>诗境图谱</strong><small>词频分析工作台</small></div></div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("### 筛选作品")
    st.session_state.setdefault("f_periods", list(PERIOD_ORDER))
    periods = st.sidebar.multiselect("\u65f6\u671f", PERIOD_ORDER, key="f_periods")
    authors = st.sidebar.multiselect(
        "诗人",
        sorted(poems["author"].unique().tolist()),
        placeholder="全部诗人",
        key="f_authors",
    )
    themes = st.sidebar.multiselect(
        "题材",
        [theme for theme in THEME_ORDER if theme in set(poems["theme"])],
        placeholder="全部题材",
        key="f_themes",
    )
    st.session_state.setdefault("f_image_only", True)
    image_only = st.sidebar.toggle("\u4ec5\u7edf\u8ba1\u610f\u8c61\u8bcd", key="f_image_only")
    st.sidebar.button("重置全部筛选", on_click=_reset_filters, key="reset_filters")
    st.sidebar.markdown(
        '<p style="margin-top:18px;color:rgba(243,235,221,.58)!important;font-size:.68rem;line-height:1.65">'
        '未选择时期、诗人或题材时，默认为全部。所有图表共享同一筛选范围。</p>',
        unsafe_allow_html=True,
    )
    return periods, authors, themes, image_only


def _selected_from_event(event: object) -> str | None:
    if event is None:
        return None
    try:
        points = event.selection.points
    except AttributeError:
        try:
            points = event.get("selection", {}).get("points", [])
        except AttributeError:
            points = []
    if not points:
        return None
    point = points[0]
    custom = point.get("customdata") if isinstance(point, dict) else None
    if isinstance(custom, (list, tuple)) and custom:
        return str(custom[0])
    if isinstance(point, dict) and point.get("text"):
        return str(point["text"])
    if isinstance(point, dict) and point.get("y"):
        return str(point["y"])
    return None


def _word_picks(stats: pd.DataFrame, selected_word: str) -> str:
    words = stats["word"].head(6).astype(str).tolist()
    st.markdown('<div class="quick-label">快速聚焦</div>', unsafe_allow_html=True)
    columns = st.columns(len(words) if words else 1)
    for index, word in enumerate(words):
        with columns[index]:
            if st.button(word, key=f"focus_word_{word}", type="primary" if word == selected_word else "secondary", width="stretch"):
                st.session_state["selected_word"] = word
                st.rerun()
    return selected_word


def _render_detail(word: str, poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame) -> None:
    if not word:
        return
    detail = word_detail(word, poems, poem_word, images, limit=3)
    row = detail.get("stats")
    if not row:
        return
    color = CATEGORY_COLORS.get(str(row["category"]), CATEGORY_COLORS["一般词语"])
    st.markdown(
        f'''
        <div style="margin-top:6px"><span class="scope-chip" style="border-color:{color};color:{color}">{html.escape(str(row['category']))}</span></div>
        <div class="word-summary">
          <div><span>出现次数</span><b>{int(row['count']):,}</b></div>
          <div><span>覆盖作品</span><b>{int(row['poem_count']):,}</b></div>
          <div><span>覆盖率</span><b>{float(row['coverage_rate']):.1%}</b></div>
          <div><span>每千字频次</span><b>{float(row['per_1000']):.2f}</b></div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        _panel_title("相关诗句", "展示词语附近上下文，排序按该词出现次数")
        poems_frame = detail["poems"]
        if poems_frame.empty:
            st.info("当前筛选范围内没有匹配诗句。")
        for index, item in enumerate(poems_frame.itertuples(index=False)):
            raw = str(item.content).replace("\n", " ")
            position = raw.find(word)
            if position >= 0:
                start = max(0, position - 46)
                end = min(len(raw), position + len(word) + 58)
                excerpt = ("…" if start > 0 else "") + raw[start:end] + ("…" if end < len(raw) else "")
            else:
                excerpt = raw[:120] + ("…" if len(raw) > 120 else "")
            highlighted = html.escape(excerpt).replace(html.escape(word), f"<mark>{html.escape(word)}</mark>")
            st.markdown(
                f'<div class="poem-card"><strong>{html.escape(str(item.title))}</strong><small>{html.escape(str(item.author))} · {html.escape(str(item.period))}</small>'
                f'<p>{highlighted}</p></div>',
                unsafe_allow_html=True,
            )
            with st.expander(f"查看《{str(item.title)}》完整原诗", expanded=False):
                full_text = html.escape(str(item.content)).replace("\n", "<br>").replace(html.escape(word), f"<mark>{html.escape(word)}</mark>")
                st.markdown(full_text, unsafe_allow_html=True)
    with right:
        _panel_title("常见共现词", "同一作品同时出现")
        co = detail["cooccurring"]
        if co.empty:
            st.info("当前范围没有达到条件的共现词。")
        else:
            chips = "".join(f'<span class="word-chip">{html.escape(str(item.word))} · {int(item.poem_count)}首</span>' for item in co.itertuples(index=False))
            st.markdown(f'<div class="chip-row">{chips}</div>', unsafe_allow_html=True)
            options = co["word"].astype(str).tolist()
            picked = st.selectbox("继续探索一个共现词", options, index=None, placeholder="选择共现词", key=f"cooccur_{word}")
            if picked:
                st.session_state["selected_word"] = picked
                st.rerun()

def _overview(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    image_only: bool,
    selected_word: str | None,
) -> str | None:
    with st.container(border=True, key="overview_toolbar"):
        _panel_title("分析设置", "切换统计口径与排行范围，词频柱形会从 0 增长到最终值")
        controls = st.columns([1.2, 1.1, 1])
        with controls[0]:
            measure_label = st.selectbox("统计口径", list(MEASURE_OPTIONS), index=1, key="overview_measure")
        with controls[1]:
            top_n = st.slider("词频排行数量", 10, 40, 18, key="overview_top_n")
        with controls[2]:
            sort_desc = st.toggle("按高频优先", value=True, key="overview_sort")
        measure = MEASURE_OPTIONS[measure_label]
        stats = build_word_stats(poems, poem_word, images, measure=measure, image_only=image_only, sort_desc=sort_desc, limit=None)
        if stats.empty:
            st.markdown('<div class="empty-card">当前筛选范围没有匹配词语，请调整左侧筛选。</div>', unsafe_allow_html=True)
            return None
        if selected_word not in set(stats["word"]) or not selected_word:
            selected_word = str(stats.iloc[0]["word"])
            st.session_state["selected_word"] = selected_word
        _word_picks(stats, selected_word)

    cloud_frequencies = tuple(
        (str(word), float(score))
        for word, score in zip(stats["word"].head(73), stats["score"].head(73))
    )
    categories = tuple((str(word), str(category)) for word, category in zip(stats["word"], stats["category"]))
    layout = _cached_wordcloud_layout(cloud_frequencies, categories, 73)
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        with st.container(border=True):
            _panel_title("意象词场", "悬停查看词频，点击词语联动右侧统计与下方诗句")
            cloud_event = st.plotly_chart(
                wordcloud_figure(layout, stats, selected_word),
                width="stretch",
                config=PLOT_CONFIG,
                on_select="rerun",
                selection_mode="points",
                key="interactive_wordcloud",
            )
            picked_word = _selected_from_event(cloud_event)
            if picked_word and picked_word != selected_word:
                st.session_state["selected_word"] = picked_word
                st.rerun()
            st.caption("教材版由 WordCloud 生成；交互词场按词频分层排布，字号表示词频。")
            png = _cached_basic_wordcloud(cloud_frequencies)
            if png:
                st.download_button(
                    "下载基础词云 PNG",
                    png,
                    file_name="诗境图谱_基础词云.png",
                    mime="image/png",
                    key="download_basic_wordcloud",
                )
    with right:
        with st.container(border=True):
            _panel_title("Top 词频排行", f"{MEASURE_LABELS[measure]} · 当前选中词高亮")
            bar_event = _render_animated_frequency_bar(
                stats,
                measure,
                top_n,
                selected_word,
                "interactive_frequency_bar",
            )
            picked = _selected_from_event(bar_event)
            if picked and picked != selected_word:
                st.session_state["selected_word"] = picked
                st.rerun()
            table = stats.head(top_n)[["rank", "word", "count", "poem_count", "coverage_rate", "per_1000", "category"]].copy()
            table = table.rename(columns={"rank": "排名", "word": "词语", "count": "次数", "poem_count": "覆盖作品", "coverage_rate": "覆盖率", "per_1000": "每千字", "category": "类别"})
            st.download_button(
                "下载当前词频 CSV",
                table.to_csv(index=False).encode("utf-8-sig"),
                file_name="诗境图谱_词频.csv",
                mime="text/csv",
                key="download_frequency_csv",
            )

    st.divider()
    _panel_title(f"词语详情 · {selected_word or '—'}", "选中词贯穿词云、词频表与关联诗句")
    _render_detail(str(selected_word), poems, poem_word, images)

    st.divider()
    _panel_title("自动洞察", "根据当前筛选范围实时生成")
    insights = generate_word_insights(stats, poems, poem_word, images, selected_word)
    if insights:
        cards = "".join(f'<div class="insight-card"><strong>{html.escape(item["title"])}</strong><span>{html.escape(item["text"])}</span></div>' for item in insights)
        st.markdown(f'<div class="insight-grid">{cards}</div>', unsafe_allow_html=True)
    else:
        st.info("当前数据不足，暂时无法生成洞察。")
    return selected_word


def _explore(
    poems: pd.DataFrame,
    poem_word: pd.DataFrame,
    images: pd.DataFrame,
    image_only: bool,
    selected_word: str | None,
) -> str | None:
    with st.container(border=True, key="explore_toolbar"):
        _panel_title("探索设置", "搜索词语，切换口径，点击柱形继续下钻")
        controls = st.columns([1.5, 1, 1, 1])
        with controls[0]:
            query = st.text_input("搜索词语", placeholder="例如：月 / 山 / 风 / 长安", key="explore_query")
        with controls[1]:
            measure_label = st.selectbox("统计口径", list(MEASURE_OPTIONS), index=0, key="explore_measure")
        with controls[2]:
            top_n = st.slider("展示数量", 10, 50, 24, key="explore_top_n")
        with controls[3]:
            sort_desc = st.toggle("降序", value=True, key="explore_sort")
        measure = MEASURE_OPTIONS[measure_label]
    stats = build_word_stats(poems, poem_word, images, measure=measure, image_only=image_only, query=query, sort_desc=sort_desc, limit=None)
    if stats.empty:
        st.info("没有匹配词语，请更换搜索条件。")
        return selected_word
    if selected_word not in set(stats["word"]) or not selected_word:
        selected_word = str(stats.iloc[0]["word"])
        st.session_state["selected_word"] = selected_word
    with st.container(border=True):
        _panel_title("结果分布", f"共 {len(stats):,} 个词，当前选中：{selected_word}")
        event = _render_animated_frequency_bar(
            stats,
            measure,
            top_n,
            selected_word,
            "explore_frequency_bar",
        )
        picked = _selected_from_event(event)
        if picked:
            selected_word = picked
            st.session_state["selected_word"] = picked
    with st.container(border=True):
        _panel_title("词频明细", "支持排序、下载和词语选择")
        display = stats[["rank", "word", "count", "poem_count", "coverage_rate", "per_1000", "category"]].rename(
            columns={"rank": "排名", "word": "词语", "count": "次数", "poem_count": "覆盖作品", "coverage_rate": "覆盖率", "per_1000": "每千字", "category": "类别"}
        )
        st.dataframe(
            display,
            width="stretch",
            hide_index=True,
            height=430,
            column_config={
                "覆盖率": st.column_config.ProgressColumn("覆盖率", min_value=0.0, max_value=1.0, format="%.1%%"),
                "每千字": st.column_config.NumberColumn("每千字", format="%.2f"),
            },
        )
        st.download_button("下载完整词频 CSV", display.to_csv(index=False).encode("utf-8-sig"), file_name="诗境图谱_词频探索.csv", mime="text/csv", key="download_explore_csv")
    st.divider()
    _panel_title(f"词语详情 · {selected_word or '—'}")
    _render_detail(str(selected_word), poems, poem_word, images)
    return selected_word


def _compare(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame) -> None:
    _panel_title("诗人对比", "比较高频词、意象类别与共同/独有词汇")
    authors = sorted(poems["author"].unique().tolist())
    if len(authors) < 2:
        st.info("当前筛选范围不足两位诗人，请调整左侧筛选。")
        return
    default = poems["author"].value_counts().head(min(3, len(authors))).index.tolist()
    with st.container(border=True, key="compare_toolbar"):
        _panel_title("对比设置", "选择诗人、统计口径与每人展示词数")
        controls = st.columns([2.1, 1, 1])
        with controls[0]:
            poets = st.multiselect("选择 2—3 位诗人", authors, default=default, max_selections=3, key="compare_poets")
        with controls[1]:
            measure_label = st.selectbox("对比口径", list(MEASURE_OPTIONS), index=1, key="compare_measure")
        with controls[2]:
            top_n = st.slider("每人展示词数", 5, 15, 12, key="compare_top_n")
    if len(poets) < 2:
        st.info("请至少选择两位诗人。")
        return
    measure = MEASURE_OPTIONS[measure_label]
    compare_df, common, unique = compare_poets_words(poems, poem_word, images, poets, measure=measure, top_n=top_n)
    category_df = category_composition(poets, poems, poem_word, images, measure="count")
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.container(border=True):
            _panel_title("高频词对比", "同一词语在多位诗人之间的使用强度")
            st.plotly_chart(comparison_bar(compare_df, measure, top_n), width="stretch", config=PLOT_CONFIG)
    with right:
        with st.container(border=True):
            _panel_title("意象类别构成", "按词频占比绘制")
            st.plotly_chart(category_radar(category_df), width="stretch", config=PLOT_CONFIG)
    st.divider()
    _panel_title("共同词与独有词", "基于每位诗人 Top 高频词集合")
    cards = []
    for poet in poets:
        common_words = common.get(poet, [])
        unique_words = unique.get(poet, [])
        common_html = "".join(f'<span class="word-chip">{html.escape(word)}</span>' for word in common_words) or '<span class="word-chip">暂无共同高频词</span>'
        unique_html = "".join(f'<span class="word-chip">{html.escape(word)}</span>' for word in unique_words[:8]) or '<span class="word-chip">暂无独有高频词</span>'
        cards.append(
            f'<div class="compare-card"><strong>{html.escape(poet)}</strong>'
            f'<p>共同高频词</p><div class="chip-row">{common_html}</div>'
            f'<p style="margin-top:10px">独有高频词</p><div class="chip-row">{unique_html}</div></div>'
        )
    st.markdown(f'<div class="compare-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def _trends(poems: pd.DataFrame, poem_word: pd.DataFrame, images: pd.DataFrame, image_only: bool, selected_word: str | None) -> None:
    _panel_title("时期趋势", "观察词语在初唐、盛唐、中唐、晚唐之间的变化")
    base_stats = build_word_stats(poems, poem_word, images, measure="count", image_only=image_only, limit=30)
    words = base_stats["word"].astype(str).tolist()
    if not words:
        st.info("当前范围没有可分析词语。")
        return
    defaults = []
    if selected_word in words:
        defaults.append(selected_word)
    for word in words:
        if word not in defaults:
            defaults.append(word)
        if len(defaults) >= 3:
            break
    with st.container(border=True, key="trend_toolbar"):
        _panel_title("趋势设置", "最多选择 5 个词语，切换覆盖率或每千字频次")
        controls = st.columns([2.2, 1])
        with controls[0]:
            chosen = st.multiselect("观察词语", words, default=defaults, max_selections=5, key="trend_words")
        with controls[1]:
            measure_label = st.selectbox("趋势口径", ["覆盖率", "每千字频次"], index=0, key="trend_measure")
    if not chosen:
        st.info("请选择至少一个词语。")
        return
    measure = "coverage" if measure_label == "覆盖率" else "per1000"
    trend = period_word_trends(poems, poem_word, images, chosen, measure=measure)
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        with st.container(border=True):
            _panel_title("时期变化曲线", "悬停查看次数、覆盖率与样本量")
            st.plotly_chart(trend_line(trend, measure, chosen, selected_word), width="stretch", config=PLOT_CONFIG)
    with right:
        with st.container(border=True):
            _panel_title("各时期样本量", "样本越少，趋势解释越需谨慎")
            st.plotly_chart(sample_size_bar(trend), width="stretch", config=PLOT_CONFIG)
    with st.container(border=True):
        _panel_title("时期 × 词语热力图", "颜色越深，指标越高")
        st.plotly_chart(trend_heatmap(trend, chosen, measure), width="stretch", config=PLOT_CONFIG)
    st.markdown(
        '<div class="method-note">覆盖率 = 包含该词的作品数 / 该时期作品数；每千字频次 = 出现次数 / 该时期总字数 × 1000。</div>',
        unsafe_allow_html=True,
    )


def render() -> None:
    st.set_page_config(page_title="诗境图谱 · 词频分析工作台", page_icon="诗", layout="wide", initial_sidebar_state="auto")
    st.markdown(_css(), unsafe_allow_html=True)
    st.session_state.setdefault("selected_word", None)
    poems_all, images, poem_word = _load_data()
    periods, authors, themes, image_only = _sidebar(poems_all)
    poems = filter_poems(poems_all, periods=periods, authors=authors, themes=themes)
    _hero()
    if poems.empty:
        st.warning("当前筛选组合没有作品，请减少筛选条件或点击左侧“重置全部筛选”。")
        return
    global_stats = build_word_stats(poems, poem_word, images, measure="count", image_only=image_only, limit=None)
    _kpis(poems, global_stats, image_only)
    _scope_chips(periods, authors, themes, image_only)
    view = st.segmented_control("分析视图", VIEWS, default="总览", label_visibility="collapsed", key="analysis_view")
    if view is None:
        view = "总览"
    selected_word = st.session_state.get("selected_word")
    if view == "总览":
        selected_word = _overview(poems, poem_word, images, image_only, selected_word)
    elif view == "词频探索":
        selected_word = _explore(poems, poem_word, images, image_only, selected_word)
    elif view == "诗人对比":
        _compare(poems, poem_word, images)
    else:
        _trends(poems, poem_word, images, image_only, selected_word)
    st.markdown(
        '<footer>词频统计：洪宽煜　词云图：衡泽文　数据来源：chinese-poetry<br>'
        '全部业务逻辑使用 Python · Streamlit · pandas · Plotly · jieba · WordCloud</footer>',
        unsafe_allow_html=True,
    )
