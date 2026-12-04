"""把词频分析结果写成无 JavaScript 的静态网页。"""

from __future__ import annotations

import html
from pathlib import Path

from modules.basic_analysis import BasicCorpus

SITE_CSS = r'''
@font-face {
  font-family: "Ma Shan Zheng";
  src: url("assets/MaShanZheng-Regular.ttf") format("truetype");
  font-display: swap;
}

:root {
  --paper: #f4eddd;
  --paper-light: #fbf7ee;
  --ink: #20231f;
  --ink-soft: #6c675d;
  --cinnabar: #9e3428;
  --moss: #5f705c;
  --gold: #a47f49;
  --rule: rgba(32, 35, 31, .16);
  --rule-soft: rgba(32, 35, 31, .09);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  min-height: 100vh;
  color: var(--ink);
  background:
    radial-gradient(circle at 12% 2%, rgba(158, 52, 40, .075), transparent 29rem),
    radial-gradient(circle at 91% 28%, rgba(95, 112, 92, .075), transparent 34rem),
    linear-gradient(180deg, #faf6ed 0%, var(--paper) 58%, #eee4d2 100%);
  font-family: "Noto Serif SC", "Songti SC", "STSong", "SimSun", serif;
  line-height: 1.7;
}

body::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  opacity: .22;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.1'/%3E%3C/svg%3E");
}

a { color: var(--cinnabar); text-underline-offset: .2em; }
a:focus-visible { outline: 2px solid var(--cinnabar); outline-offset: 4px; }

.shell {
  width: min(1320px, calc(100% - 48px));
  margin: 0 auto;
}

.masthead {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr) auto;
  gap: 28px;
  align-items: center;
  min-height: 168px;
  border-top: 1px solid rgba(32, 35, 31, .72);
  border-bottom: 1px solid var(--rule);
}

.seal {
  display: grid;
  place-items: center;
  width: 76px;
  height: 76px;
  border-radius: 6px 9px 7px 10px;
  color: #fff8ea;
  background: var(--cinnabar);
  box-shadow: inset 0 0 0 4px rgba(255, 248, 234, .15), 0 10px 24px rgba(90, 28, 20, .14);
  font: 400 2.2rem/1 "Ma Shan Zheng", "Noto Serif SC", serif;
  transform: rotate(-2deg);
}

.title-wrap h1 {
  margin: 0;
  font: 400 clamp(2.4rem, 5vw, 4.4rem)/1 "Ma Shan Zheng", "Noto Serif SC", serif;
  letter-spacing: .13em;
}

.title-wrap p {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: .98rem;
  letter-spacing: .16em;
}

.verse {
  margin: 0;
  padding-left: 22px;
  border-left: 1px solid rgba(158, 52, 40, .38);
  color: var(--ink-soft);
  writing-mode: vertical-rl;
  text-orientation: upright;
  letter-spacing: .18em;
  line-height: 2;
  font-size: .92rem;
}

.scope {
  display: flex;
  flex-wrap: wrap;
  gap: 14px 34px;
  align-items: center;
  margin: 20px 0 18px;
  padding: 0 2px;
  color: var(--ink-soft);
  font-size: .82rem;
}

.scope strong {
  margin-right: 5px;
  color: var(--ink);
  font-size: 1.25rem;
  font-weight: 500;
}

.scope p { margin: 0 0 0 auto; }

.visual-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.36fr) minmax(360px, .9fr);
  gap: 20px;
  align-items: stretch;
}

.panel {
  overflow: hidden;
  border: 1px solid var(--rule);
  background: rgba(251, 247, 238, .78);
  box-shadow: 0 18px 48px rgba(67, 48, 27, .065);
}

.panel-head {
  display: flex;
  gap: 18px;
  align-items: flex-start;
  justify-content: space-between;
  padding: 20px 22px 16px;
  border-bottom: 1px solid var(--rule-soft);
}

.panel-head h2 {
  margin: 0;
  font-size: 1.28rem;
  font-weight: 600;
  letter-spacing: .06em;
}

.panel-head p {
  margin: 3px 0 0;
  color: var(--ink-soft);
  font-size: .78rem;
}

.download {
  flex: 0 0 auto;
  padding-bottom: 2px;
  border-bottom: 1px solid rgba(158, 52, 40, .35);
  font-size: .76rem;
  text-decoration: none;
  white-space: nowrap;
}

.download:hover { border-color: var(--cinnabar); }

.cloud-frame {
  min-height: 480px;
  padding: 18px;
  display: grid;
  place-items: center;
  background: #f4eddd;
}

.cloud-frame img {
  display: block;
  width: 100%;
  height: auto;
  mix-blend-mode: multiply;
}

.frequency-list {
  margin: 0;
  padding: 7px 22px 12px;
  list-style: none;
  counter-reset: frequency;
}

.frequency-row {
  counter-increment: frequency;
  display: grid;
  grid-template-columns: 1.8rem 4.3rem 3.4rem minmax(70px, 1fr);
  gap: 12px;
  align-items: center;
  min-height: 31px;
  border-bottom: 1px solid var(--rule-soft);
  font-size: .9rem;
}

.frequency-row::before {
  content: counter(frequency, decimal-leading-zero);
  color: var(--ink-soft);
  font-size: .66rem;
  font-variant-numeric: tabular-nums;
}

.frequency-row:first-child { border-top: 1px solid var(--rule-soft); }

.word { font-weight: 600; letter-spacing: .08em; }
.count {
  color: var(--cinnabar);
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.bar-track {
  height: 7px;
  overflow: hidden;
  background: rgba(32, 35, 31, .055);
}

.bar-fill {
  display: block;
  height: 100%;
  width: var(--bar);
  background: linear-gradient(90deg, var(--cinnabar), var(--gold));
}

.panel-note {
  margin: 0;
  padding: 5px 22px 20px;
  color: var(--ink-soft);
  font-size: .75rem;
}

.method-note {
  display: grid;
  grid-template-columns: 120px minmax(0, 1fr);
  gap: 22px;
  margin-top: 20px;
  padding: 17px 2px 0;
  border-top: 1px solid var(--rule);
  color: var(--ink-soft);
  font-size: .78rem;
}

.method-note strong { color: var(--ink); font-weight: 600; }
.method-note p { margin: 0; }

footer {
  margin-top: 42px;
  padding: 17px 0 34px;
  border-top: 1px solid var(--rule);
  color: var(--ink-soft);
  font-size: .74rem;
  letter-spacing: .03em;
}

@media (max-width: 960px) {
  .visual-grid { grid-template-columns: 1fr; }
  .cloud-frame { min-height: auto; }
  .masthead { grid-template-columns: 76px minmax(0, 1fr); }
  .verse { display: none; }
}

@media (max-width: 640px) {
  .shell { width: min(100% - 28px, 1320px); }
  .masthead { grid-template-columns: 62px minmax(0, 1fr); gap: 18px; min-height: 138px; }
  .seal { width: 58px; height: 58px; font-size: 1.7rem; }
  .title-wrap h1 { font-size: 2.35rem; }
  .title-wrap p { font-size: .8rem; letter-spacing: .08em; }
  .scope p { margin-left: 0; }
  .panel-head { padding: 17px 16px 14px; }
  .frequency-list { padding-left: 16px; padding-right: 16px; }
  .frequency-row { grid-template-columns: 1.6rem 3.6rem 2.7rem minmax(52px, 1fr); gap: 8px; }
  .method-note { grid-template-columns: 1fr; gap: 5px; }
  .cloud-frame { padding: 10px; }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
}
'''


def frequency_rows_html(corpus: BasicCorpus, limit: int = 20) -> str:
    top = corpus.counts[:limit]
    if not top:
        return '<li class="frequency-row"><span class="word">暂无数据</span></li>'
    maximum = max(count for _, count in top)
    rows = []
    for word, count in top:
        width = max(3.0, count / maximum * 100)
        rows.append(
            '<li class="frequency-row">'
            f'<span class="word">{html.escape(word)}</span>'
            f'<span class="count">{count}</span>'
            f'<span class="bar-track" aria-hidden="true"><span class="bar-fill" style="--bar:{width:.1f}%"></span></span>'
            '</li>'
        )
    return "\n".join(rows)


def write_static_site(corpus: BasicCorpus, site_dir: Path) -> Path:
    """生成 index.html 与 styles.css；页面不包含任何 JavaScript。"""
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "styles.css").write_text(SITE_CSS, encoding="utf-8")

    top_word, top_count = corpus.counts[0] if corpus.counts else ("—", 0)
    page = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="诗境图谱：唐诗词频统计与中文词云图。">
  <title>诗境图谱 · 词频与词云</title>
  <link rel="icon" href="favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="shell">
    <header class="masthead">
      <div class="seal" aria-hidden="true">诗</div>
      <div class="title-wrap">
        <h1>诗境图谱</h1>
        <p>唐诗词频统计与中文词云图</p>
      </div>
      <blockquote class="verse">今人不见古时月　今月曾经照古人</blockquote>
    </header>

    <main>
      <section class="scope" aria-label="统计范围">
        <span><strong>{corpus.poem_count}</strong>首唐诗</span>
        <span><strong>{corpus.author_count}</strong>位诗人</span>
        <span><strong>{corpus.token_count:,}</strong>个有效词次</span>
        <p>jieba 精确分词 · 停用词过滤 · 字典计数</p>
      </section>

      <div class="visual-grid">
        <section class="panel">
          <header class="panel-head">
            <div>
              <h2>词云图</h2>
              <p>字号越大，词语出现次数越多</p>
            </div>
            <a class="download" href="assets/wordcloud.png" download>保存图片</a>
          </header>
          <div class="cloud-frame">
            <img src="assets/wordcloud.png" alt="唐诗高频词词云图">
          </div>
          <p class="panel-note">词云用于观察高频词的整体轮廓，精确次数以词频统计表为准。</p>
        </section>

        <section class="panel">
          <header class="panel-head">
            <div>
              <h2>词频统计</h2>
              <p>按出现次数降序排列</p>
            </div>
            <a class="download" href="assets/word_frequency.csv" download>下载 CSV</a>
          </header>
          <ol class="frequency-list">
            {frequency_rows_html(corpus)}
          </ol>
          <p class="panel-note">前 20 个高频词；最高频词为“{html.escape(top_word)}”，共出现 {top_count} 次。</p>
        </section>
      </div>

      <aside class="method-note" aria-label="统计说明">
        <strong>统计口径</strong>
        <p>去除标点，使用 jieba 精确模式分词并过滤停用词；单字仅保留意象词典中的核心词。词频采用字典累计，词云与统计表共用同一份分词结果。</p>
      </aside>
    </main>

    <footer>词频统计：洪宽煜　词云图：衡泽文　数据来源：chinese-poetry</footer>
  </div>
</body>
</html>
'''
    index_path = site_dir / "index.html"
    index_path.write_text(page, encoding="utf-8")
    return index_path
