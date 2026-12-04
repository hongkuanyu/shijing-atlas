# 诗境图谱
 
> 公网访问：<https://hongkuanyu.github.io/shijing-atlas/>  
> GitHub 仓库：<https://github.com/hongkuanyu/shijing-atlas>

> 中国古典诗词意象与诗人风格可视化平台  
> Python + pandas + scikit-learn + NetworkX + Plotly + Streamlit

## 本次定向优化

- 全局筛选统一作用于总览、对比、意象网络和检索；AI 页明确标注为全量分析。
- 意象趋势和热力图改为按当前筛选作品实时重算，并补足样本不足提示。
- 网络默认 24 节点、最小共现 4 次，节点大小表示覆盖作品数，支持网络/矩阵切换和节点详情。
- 总览新增材料数量与百分比、意象矩形树图、自动洞察和指标口径说明。
- 诗人对比最多 3 人，意象相似度改为频率向量余弦相似度，仅展示下三角矩阵。
- AI 页增加 PCA 解释方差、聚类语义副标题和隐藏对角线；推荐说明改为相对匹配度与共同特征。
- 检索默认显示 30 首，支持显示更多、清空搜索、重置筛选和 CSV 导出。
- 网络布局、词云和相似度结果使用缓存。
## 1. 项目简介

本项目把唐诗转换为一个可筛选、可比较、可探索的数据图谱。它不停留在“诗词阅读页”或“词云展示”，而是围绕 **诗人、时期、题材、意象** 四条线索建立分析链路：

- 20 位代表诗人、354 首唐诗；
- 100 个常见意象，覆盖自然、情感、器物、地点、生物、草木；
- 字符 TF-IDF + K-Means 诗人风格聚类；
- 余弦相似度推荐相似诗人与相似诗词；
- 意象共现网络、中心意象与常见组合；
- 初唐、盛唐、中唐、晚唐的意象覆盖率趋势；
- 六个可交互页面与本地 CSV 缓存，断网仍可演示。

## 2. 快速启动

建议 Python 3.10 及以上版本。

```powershell
cd C:\Users\cristiano\Desktop\01_SourceCode
python -m pip install -r requirements.txt
streamlit run main.py
```

也可以双击或在 PowerShell 中运行：

```powershell
.\run.ps1
```

默认地址为 <http://localhost:8501>。

### 如果分析数据缺失

仓库已附带 `data/clean` 下的结果文件。需要从原始快照重新构建时运行：

```powershell
python -m modules.pipeline
```

重新采集代表诗人快照：

```powershell
python -m modules.pipeline --recollect
```

## 3. 界面预览

![数据总览](assets/images/previews/overview.png)

![意象共现网络](assets/images/previews/network.png)

## 4. 页面功能

### 数据总览

- 作品数、诗人数、意象数、意象出现次数；
- 唐代分期环形图、题材构成、高频意象 Top 20；
- 中文字体词云；
- 诗人作品排行，点击柱形可在下方联动查看作品。

### 诗人对比

- 同时比较 2—4 位诗人；
- 高频意象分组柱状图；
- “出现次数 / 覆盖作品数”双口径切换；
- 意象类别雷达图；
- Top 意象 Jaccard 重合度热力图。

### 意象图谱

- Top 20—50 意象共现网络；
- 节点大小表示出现频率，连线表示同诗共现；
- 中心意象与常见意象组合；
- 意象在不同时期的覆盖率折线图；
- 时期 × 意象热力图。

### 词频与词云（默认首页）

- jieba 分词、意象自定义词典和停用词过滤；
- 出现次数、覆盖作品数、每千字频次三种排序口径；
- 使用 jieba + WordCloud.generate + matplotlib 的课堂标准版词云；
- 词云与 Top 词频柱状图共享选中词状态，柱形点击后高亮对应词；
- 选中词详情、代表诗词和常见共现词；
- 两位或三位诗人的词频对比；
- 初唐至晚唐的词频趋势和样本量提示；
- 自动洞察、CSV 导出和 PNG 导出。
### AI 风格分析

- 诗人字符 TF-IDF 特征；
- K-Means 风格聚类与 PCA 二维投影；
- 聚类代表诗人、意象和文本特征；
- 诗人余弦相似度矩阵与近邻推荐；
- 页面明确提示：聚类结果是统计结果，不是文学价值判断。

### 诗词检索

- 按诗题、作者、正文、意象搜索；
- 点击/选择作品查看详情；
- 原文中的意象高亮；
- 基于字符 TF-IDF 的相似诗词推荐；
- 与全局朝代、时期、诗人、题材筛选联动。

### 课堂标准版词云实现

核心实现位于 `modules/wordcloud_classic.py`，使用课程中常见的代码流程：

```python
text = " ".join(jieba.cut(content))
wc = WordCloud(
    font_path=font_path,
    background_color="#f4eddd",
    width=1300,
    height=560,
).generate(text)
plt.imshow(wc, interpolation="bilinear")
plt.axis("off")
plt.savefig("word_cloud.png")
```

项目在此基础上增加了当前筛选、词频口径、类别颜色和选中词高亮。
## 5. 数据流程

```text
chinese-poetry 原始 JSON
        │
        ▼
modules/collector.py        20 位诗人配额采集、去重、本地快照
        │
        ▼
modules/preprocessor.py     OpenCC 繁简转换、标点/空白清洗、题材分类
        │
        ▼
modules/image_extractor.py  100 意象词典匹配与计数
        │
        ▼
modules/analyzer.py         TF-IDF、K-Means、PCA、相似度、共现网络、趋势
        │
        ▼
data/clean/*.csv            Streamlit 离线读取与交互展示
        │
        ▼
modules/dashboard.py        页面路由与总览、意象、对比、AI、检索
modules/word_dashboard.py   词频与词云核心页面
modules/word_analysis.py    词频统计与洞察
modules/wordcloud_service.py 交互词云布局与 PNG 导出
```

## 6. 目录结构

```text
01_SourceCode/
├── main.py
├── run.ps1
├── modules/
│   ├── collector.py
│   ├── preprocessor.py
│   ├── image_extractor.py
│   ├── analyzer.py
│   ├── dashboard.py
│   ├── pipeline.py
│   └── config.py
├── tools/
│   └── build_image_dict.py
├── data/
│   ├── raw/
│   │   ├── poems_raw.json
│   │   ├── source_manifest.json
│   │   └── poet.tang.*.json
│   ├── clean/
│   │   ├── poems.csv
│   │   ├── images.csv
│   │   ├── poem_image.csv
│   │   ├── poet_features.csv
│   │   ├── poet_similarity.csv
│   │   ├── image_stats.csv
│   │   ├── image_cooccurrence.csv
│   │   ├── image_trends.csv
│   │   └── poet_image_matrix.csv
│   └── config/
│       ├── image_dict.json
│       ├── image_words.txt
│       └── stopwords.txt
├── assets/
│   ├── fonts/
│   └── images/
├── tests/
│   └── test_pipeline.py
├── requirements.txt
└── README.md
```

## 7. 核心字段

`data/clean/poems.csv`

| 字段 | 说明 |
|---|---|
| poem_id | 作品编号 |
| title | 诗题 |
| author | 诗人 |
| dynasty | 朝代 |
| period | 唐代分期 |
| content | 清洗后的正文 |
| char_count | 去标点后的字数 |
| theme | 七类题材之一 |
| tags | 原始标签 |
| source | 数据来源 |

`data/clean/poem_image.csv` 记录每首诗命中的意象、出现次数和首次出现位置。`poet_features.csv` 记录作品量、高频意象、平均篇幅、聚类编号、关键词、相似诗人与 PCA 坐标。

## 8. 方法与解释

- **意象提取**：优先采用 100 项人工整理词典，按意象规范名在正文中计数，避免古诗分词器把“明月”“故园”等复合词拆散。
- **分词辅助**：意象别名写入 `data/config/image_words.txt`，可加载为 jieba 自定义词典。
- **词频统计**：使用 jieba 分词，单字词仅保留预设核心意象；支持原始次数、覆盖作品数和每千字频次，并输出全局、诗人、诗词三级词频表。
- **风格特征**：为了适配古诗缺少空格的文本特点，聚类使用字符 2—3 gram TF-IDF，而非完全依赖现代汉语分词。
- **聚类解释**：K-Means 只衡量文本向量邻近程度，不能直接推出诗人高下。
- **共现网络**：同首诗中出现的一对意象记一条边，重复出现归一为一次共现，边权表示共同出现的作品数。
- **时期趋势**：使用“含该意象的作品数 / 该时期作品数”作为覆盖率，降低诗人作品数量差异的影响。

## 9. 测试

```powershell
python -m pytest -q
```

验收点包括：300 首以上、20 位诗人、80—120 个意象、网络边和时期趋势数据齐全。

## 10. 数据来源与离线说明

原始文本取自开源项目 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) 的唐诗数据快照，仅供课程学习与展示。项目已把采集后的 354 首作品和全部分析结果保存在本地，运行时不需要访问网络。

词云会优先使用 `assets/fonts/MaShanZheng-Regular.ttf`；若不存在，则在 Windows 上回退到本地中文字体。没有可用中文字体时，其他图表仍可正常运行。

## 11. 四人分工对应

| 角色 | 主要文件 | 可讲解内容 |
|---|---|---|
| 数据采集与清洗 | `collector.py`、`preprocessor.py` | 配额采集、繁简转换、去重、题材规则 |
| 意象词典与提取 | `image_extractor.py`、`build_image_dict.py` | 100 意象体系、别名、计数与 jieba 词典 |
| AI 与关系分析 | `analyzer.py` | TF-IDF、K-Means、PCA、余弦相似度、NetworkX |
| 可视化与集成 | `dashboard.py`、`main.py`、`pipeline.py` | 五页交互、图表联动、样式和离线缓存 |

## 12. 已知限制

- 第一版聚焦唐代代表诗人，朝代筛选目前只有“唐”，时期筛选承担主要时间比较功能。
- 词典匹配存在同形词误判可能，例如地名、人名中的单字意象。
- K-Means 的簇数与初始值会影响结果，本项目固定随机种子以保证可复现。
- 相似度与聚类仅用于辅助观察，不应替代文学史与文本细读。