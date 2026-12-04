"""Streamlit 精简页面：只展示词云图与词频统计。"""

from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from modules.basic_analysis import BasicCorpus, analyze_corpus
from modules.basic_site import frequency_rows_html
from modules.basic_wordcloud import create_wordcloud


def _css() -> str:
    return r'''
    <style>
    :root {
      --paper: #f4eddd;
      --paper-light: #fbf7ee;
      --ink: #20231f;
      --ink-soft: #6c675d;
      --cinnabar: #9e3428;
      --gold: #a47f49;
      --rule: rgba(32, 35, 31, .16);
      --rule-soft: rgba(32, 35, 31, .09);
    }
    .stApp {
      background:
        radial-gradient(circle at 12% 2%, rgba(158,52,40,.075), transparent 29rem),
        radial-gradient(circle at 91% 28%, rgba(95,112,92,.075), transparent 34rem),
        linear-gradient(180deg, #faf6ed 0%, var(--paper) 58%, #eee4d2 100%);
    }
    .block-container { max-width: 1320px; padding-top: 1.2rem; padding-bottom: 2.8rem; }
    h1, h2, h3, p { font-family: "Noto Serif SC", "Songti SC", "STSong", "SimSun", serif; }
    .basic-hero {
      display: grid; grid-template-columns: 78px minmax(0,1fr); gap: 24px; align-items: center;
      min-height: 150px; border-top: 1px solid rgba(32,35,31,.72); border-bottom: 1px solid var(--rule);
    }
    .basic-seal {
      display: grid; place-items: center; width: 68px; height: 68px; border-radius: 6px 9px 7px 10px;
      background: var(--cinnabar); color: #fff8ea; box-shadow: inset 0 0 0 4px rgba(255,248,234,.15);
      font: 400 1.95rem/1 "Ma Shan Zheng", "STKaiti", "KaiTi", "Noto Serif SC", serif; transform: rotate(-2deg);
    }
    .basic-hero h1 {
      margin: 0; font: 400 clamp(2.4rem, 5vw, 4rem)/1 "Ma Shan Zheng", "STKaiti", "KaiTi", "Noto Serif SC", serif;
      letter-spacing: .13em; color: var(--ink);
    }
    .basic-hero p { margin: 10px 0 0; color: var(--ink-soft); font-size: .92rem; letter-spacing: .15em; }
    .basic-scope { display: flex; flex-wrap: wrap; gap: 12px 30px; align-items: baseline; margin: 16px 0 12px; color: var(--ink-soft); font-size: .8rem; }
    .basic-scope strong { color: var(--ink); font-size: 1.18rem; font-weight: 500; margin-right: 4px; }
    .basic-scope .method { margin-left: auto; }
    .panel-copy { padding-top: 4px; }
    .panel-copy h2 { margin: 0; color: var(--ink); font-size: 1.27rem; letter-spacing: .06em; }
    .panel-copy p { margin: 3px 0 0; color: var(--ink-soft); font-size: .76rem; }
    .basic-note { margin: 10px 0 0; color: var(--ink-soft); font-size: .74rem; }
    .frequency-list { margin: 0; padding: 0; list-style: none; counter-reset: frequency; }
    .frequency-row {
      counter-increment: frequency; display: grid; grid-template-columns: 1.8rem 4.2rem 3.1rem minmax(60px,1fr);
      gap: 10px; align-items: center; min-height: 28px; border-bottom: 1px solid var(--rule-soft); font-size: .86rem;
    }
    .frequency-row:first-child { border-top: 1px solid var(--rule-soft); }
    .frequency-row::before { content: counter(frequency, decimal-leading-zero); color: var(--ink-soft); font-size: .64rem; }
    .frequency-row .word { font-weight: 600; letter-spacing: .07em; }
    .frequency-row .count { color: var(--cinnabar); text-align: right; font-variant-numeric: tabular-nums; }
    .bar-track { height: 7px; overflow: hidden; background: rgba(32,35,31,.055); }
    .bar-fill { display: block; height: 100%; width: var(--bar); background: linear-gradient(90deg, var(--cinnabar), var(--gold)); }
    .basic-footer { margin-top: 30px; padding-top: 15px; border-top: 1px solid var(--rule); color: var(--ink-soft); font-size: .72rem; }
    [data-testid="stImage"] img { background: var(--paper); }
    @media (max-width: 700px) {
      .basic-scope .method { margin-left: 0; }
      .basic-hero { grid-template-columns: 58px minmax(0,1fr); gap: 16px; min-height: 128px; }
      .basic-seal { width: 54px; height: 54px; font-size: 1.55rem; }
      .basic-hero h1 { font-size: 2.25rem; }
      .basic-hero p { font-size: .78rem; letter-spacing: .08em; }
    }
    </style>
    '''


@st.cache_data(show_spinner=False)
def _load_corpus() -> BasicCorpus:
    """缓存分词与词频统计结果。"""
    return analyze_corpus()


@st.cache_data(show_spinner=False)
def _wordcloud_png(words: tuple[str, ...]) -> bytes:
    """调用教材版 WordCloud 代码生成 PNG，再交给 Streamlit 展示。"""
    with tempfile.TemporaryDirectory() as directory:
        output = create_wordcloud(list(words), Path(directory) / "wordcloud.png")
        return output.read_bytes()


def render() -> None:
    st.set_page_config(page_title="诗境图谱 · 词频与词云", page_icon="诗", layout="wide")
    st.markdown(_css(), unsafe_allow_html=True)
    st.markdown(
        '''
        <header class="basic-hero">
          <div class="basic-seal" aria-hidden="true">诗</div>
          <div>
            <h1>诗境图谱</h1>
            <p>唐诗词频统计与中文词云图</p>
          </div>
        </header>
        ''',
        unsafe_allow_html=True,
    )

    try:
        corpus = _load_corpus()
    except (FileNotFoundError, ValueError) as error:
        st.error(str(error))
        return

    st.markdown(
        f'''
        <section class="basic-scope">
          <span><strong>{corpus.poem_count}</strong>首唐诗</span>
          <span><strong>{corpus.author_count}</strong>位诗人</span>
          <span><strong>{corpus.token_count:,}</strong>个有效词次</span>
          <span class="method">jieba 精确分词 · 停用词过滤 · 字典计数</span>
        </section>
        ''',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.36, 0.9], gap="large")
    with left:
        st.markdown(
            '<div class="panel-copy"><h2>词云图</h2><p>字号越大，词语出现次数越多</p></div>',
            unsafe_allow_html=True,
        )
        st.image(_wordcloud_png(tuple(corpus.words)), width="stretch")
        st.markdown(
            '<p class="basic-note">词云用于观察高频词的整体轮廓，精确次数以词频统计表为准。</p>',
            unsafe_allow_html=True,
        )

    with right:
        top_word, top_count = corpus.counts[0] if corpus.counts else ("—", 0)
        st.markdown(
            f'''
            <div class="panel-copy"><h2>词频统计</h2><p>按出现次数降序排列</p></div>
            <ol class="frequency-list">{frequency_rows_html(corpus)}</ol>
            <p class="basic-note">前 20 个高频词；最高频词为“{top_word}”，共出现 {top_count} 次。</p>
            ''',
            unsafe_allow_html=True,
        )

    st.markdown(
        '''
        <aside class="basic-note" style="margin-top:22px;padding-top:14px;border-top:1px solid rgba(32,35,31,.16)">
          统计口径：去除标点，使用 jieba 精确模式分词并过滤停用词；单字仅保留意象词典中的核心词。
          词频采用字典累计，词云与统计表共用同一份分词结果。
        </aside>
        <footer class="basic-footer">词频统计：洪宽煜　词云图：衡泽文　数据来源：chinese-poetry</footer>
        ''',
        unsafe_allow_html=True,
    )
