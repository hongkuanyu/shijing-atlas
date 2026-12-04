# 诗境图谱 · 词频与词云

> 公网访问：<https://hongkuanyu.github.io/shijing-atlas/>  
> GitHub 仓库：<https://github.com/hongkuanyu/shijing-atlas>

这是一个精简版唐诗文本可视化作品，只保留两个基础功能：

1. **中文词云图**：使用 `jieba` 分词和 `WordCloud.generate()` 生成。
2. **词频统计**：使用 Python 字典累计词频，并按出现次数降序输出。

页面中的筛选、诗人对比、意象网络、聚类分析、相似度矩阵和检索功能均已移除。

## 教材对应内容

- 第 6 章：字典计数、按值排序、`jieba.lcut()` 中文分词。
- 第 7 章：文件读写、`WordCloud.generate()`、`WordCloud.to_file()`。
- 保留单字词时，仅保留意象词典中的核心词，避免虚词干扰统计。

## 运行

```	ext
python -m pip install -r requirements.txt
python -m streamlit run main.py
```

`main.py` 只调用一个精简 Streamlit 页面，页面中只有词云图和 Top 20 词频统计。

## 重新生成公网静态页面

GitHub Pages 不能直接运行 Python，因此由 Python 预先计算并生成静态文件：

```	ext
python tools/export_static_site.py
```

生成内容：

```text
docs/
├── index.html                  Python 生成的页面
├── styles.css                  Python 生成的样式
└── assets/
    ├── MaShanZheng-Regular.ttf 中文字体
    ├── wordcloud.png           词云图
    └── word_frequency.csv      完整词频表
```

`docs` 中没有任何 JavaScript。分词、计数、排序、图片生成和网页生成全部由 Python 完成；HTML/CSS 只负责展示。

## 代码结构

```text
main.py                         Streamlit 启动入口
modules/basic_analysis.py       jieba 分词、字典计数、词频排序
modules/basic_wordcloud.py      WordCloud 词云生成
modules/basic_dashboard.py      Streamlit 双栏页面
modules/basic_site.py           静态 HTML/CSS 生成
tools/export_static_site.py     一键生成 GitHub Pages 文件
tests/test_pipeline.py          基础功能测试
```

## 测试

```	ext
python -m pytest -q
```

## 数据来源

诗词文本来自 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) 开源项目，仅用于课程学习与展示。

词频统计：洪宽煜
词云图：衡泽文
