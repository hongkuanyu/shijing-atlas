# 诗境图谱 · 唐诗词频分析工作台

> 交互式公网版：<https://shijing-atlas.streamlit.app/>
> 静态预览：<https://hongkuanyu.github.io/shijing-atlas/>
> GitHub 仓库：<https://github.com/hongkuanyu/shijing-atlas>

本项目是《计算机语言基础（Python）》信息可视化方向作品。它以 354 首唐诗、20 位代表诗人和 100 个意象词为基础，通过词频统计、中文词云和交互式图表展示唐代诗人的用词特征与时期变化。

## 功能

### 1. 总览

- 全局筛选：时期、诗人、题材、是否只看意象词；
- 交互词云：悬停查看次数、覆盖率、每千字频次，点击选中词语；
- Top 词频排行：出现次数、覆盖作品数、每千字频次三种口径；
- 选中词详情、代表诗句、常见共现词；
- 四时期月相词云 GIF，自动循环展示初唐至晚唐的变化；
- 根据当前数据自动生成分析洞察；
- 导出词云 PNG、动态 GIF 和词频 CSV。

### 2. 词频探索

- 搜索指定词语；
- 切换统计口径和升降序；
- 点击柱形同步选中词；
- 查看完整词频表并下载。

### 3. 诗人对比

- 同时比较 2—3 位诗人；
- 高频词分组柱状图；
- 六类意象构成雷达图；
- 共同高频词与诗人独有高频词。

### 4. 时期趋势

- 查看词语在初唐、盛唐、中唐、晚唐的变化；
- 覆盖率与每千字频次两种口径；
- 折线图、热力图和各时期作品样本量。

## 运行

建议 Python 3.10 及以上版本。

```text
python -m pip install -r requirements.txt
python -m streamlit run main.py
```

默认地址：<http://localhost:8501>

## 公网静态预览

GitHub Pages 无法运行 Streamlit，因此公网地址展示的是由 Python 预先计算并生成的静态版页面：

```text
python tools/export_static_site.py
```

静态版只包含词云图和词频统计，用于在线查看作品视觉风格；完整交互功能通过本地 Streamlit 版本展示。

## 教材知识对应

- 第 6 章：列表、字典、集合、字典累计词频、排序、`jieba.lcut()` 中文分词；
- 第 7 章：CSV 文件读写、`WordCloud.generate()`、`WordCloud.to_file()`；
- 第 8 章：自顶向下设计、函数模块化、第三方库使用；
- 第 10 章：数据采集与数据清洗思路。

## 代码结构

```text
main.py                           Streamlit 启动入口
modules/
├── visual_analysis.py            数据筛选与类别构成
├── word_analysis.py              词频、覆盖率、共现、对比与趋势
├── interactive_charts.py         Plotly 交互图表
├── interactive_dashboard.py      Streamlit 工作台页面
├── wordcloud_service.py          词云布局与 PNG 导出
├── basic_analysis.py             课堂基础版词频统计
└── basic_site.py                 静态网页生成
data/
├── raw/                          原始诗词快照
├── clean/                        清洗后的诗词与词频 CSV
└── config/                       停用词和意象词典
docs/                             公网静态预览
tests/                            Python 自动测试
tools/export_static_site.py      静态页面生成脚本
```

## 测试

```text
python -m pytest -q
```

当前测试覆盖词频排序、筛选、类别构成、词云布局、词频柱状图、诗人对比和时期趋势。

## 数据与实现说明

- 诗词数据来自开源项目 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)，仅用于课程学习与展示。
- 分词使用 `jieba`；词云使用 `WordCloud`；交互图表使用 Plotly；页面使用 Streamlit。
- 业务逻辑、数据处理和图表生成全部使用 Python。
- `docs` 静态预览不包含 JavaScript。
- AI 用于需求梳理、视觉方案建议、代码审查和文档完善；作品中的数据结论由 Python 规则计算生成。

## 分工标注

- 词频统计与数据分析：洪宽煜
- 词云图与视觉呈现：衡泽文

其余成员可分别在数据清洗、图表封装、交互页面、测试与文档模块中标注具体负责函数。
