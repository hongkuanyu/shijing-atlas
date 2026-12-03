"""项目级配置：路径、代表诗人、题材规则与视觉常量。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
CONFIG_DIR = DATA_DIR / "config"
ASSETS_DIR = ROOT / "assets"
IMAGE_DIR = ASSETS_DIR / "images"
FONT_DIR = ASSETS_DIR / "fonts"

POEMS_CSV = CLEAN_DIR / "poems.csv"
IMAGES_CSV = CLEAN_DIR / "images.csv"
POEM_IMAGE_CSV = CLEAN_DIR / "poem_image.csv"
POET_FEATURES_CSV = CLEAN_DIR / "poet_features.csv"
POET_SIMILARITY_CSV = CLEAN_DIR / "poet_similarity.csv"
CLUSTER_SUMMARY_CSV = CLEAN_DIR / "cluster_summary.csv"
IMAGE_STATS_CSV = CLEAN_DIR / "image_stats.csv"
IMAGE_COOCCURRENCE_CSV = CLEAN_DIR / "image_cooccurrence.csv"
IMAGE_TRENDS_CSV = CLEAN_DIR / "image_trends.csv"
POET_IMAGE_MATRIX_CSV = CLEAN_DIR / "poet_image_matrix.csv"
POEM_WORD_FREQUENCY_CSV = CLEAN_DIR / "poem_word_frequency.csv"
WORD_FREQUENCY_CSV = CLEAN_DIR / "word_frequency.csv"
POET_WORD_FREQUENCY_CSV = CLEAN_DIR / "poet_word_frequency.csv"
PCA_VARIANCE_CSV = CLEAN_DIR / "pca_variance.csv"
IMAGE_DICT_JSON = CONFIG_DIR / "image_dict.json"
STOPWORDS_TXT = CONFIG_DIR / "stopwords.txt"

# 20 位代表诗人。键为 chinese-poetry 原始数据中的繁体名。
# 值依次为：简体显示名、唐代分期、单诗人最多收录篇数。
REPRESENTATIVE_POETS: dict[str, tuple[str, str, int]] = {
    "李白": ("李白", "盛唐", 25),
    "杜甫": ("杜甫", "盛唐", 23),
    "王維": ("王维", "盛唐", 25),
    "孟浩然": ("孟浩然", "盛唐", 20),
    "韋應物": ("韦应物", "中唐", 20),
    "劉長卿": ("刘长卿", "中唐", 20),
    "岑參": ("岑参", "盛唐", 20),
    "王昌齡": ("王昌龄", "盛唐", 20),
    "李商隱": ("李商隐", "晚唐", 8),
    "杜牧": ("杜牧", "晚唐", 3),
    "白居易": ("白居易", "中唐", 20),
    "元稹": ("元稹", "中唐", 11),
    "柳宗元": ("柳宗元", "中唐", 18),
    "韓愈": ("韩愈", "中唐", 11),
    "李賀": ("李贺", "中唐", 20),
    "駱賓王": ("骆宾王", "初唐", 20),
    "王勃": ("王勃", "初唐", 20),
    "陳子昂": ("陈子昂", "初唐", 20),
    "張九齡": ("张九龄", "盛唐", 20),
    "高適": ("高适", "盛唐", 10),
}

PERIOD_ORDER = ["初唐", "盛唐", "中唐", "晚唐"]
THEME_ORDER = [
    "山水田园",
    "边塞征战",
    "思乡怀人",
    "送别怀友",
    "咏物怀古",
    "羁旅愁思",
    "爱情宫怨",
]

# 标签优先，标题与正文关键词兜底。
THEME_RULES: dict[str, tuple[str, ...]] = {
    "山水田园": ("山水", "田园", "写景", "自然", "山", "江河", "湖", "春", "夏", "秋", "冬"),
    "边塞征战": ("边塞", "战争", "从军", "征人", "将士", "沙场", "塞外", "边关", "烽火"),
    "思乡怀人": ("思乡", "思乡怀人", "思念", "怀人", "乡愁", "故园", "故乡", "家人"),
    "送别怀友": ("送别", "友情", "赠别", "怀友", "离别", "留别", "饯别"),
    "咏物怀古": ("咏物", "咏史", "怀古", "抒怀", "哲理", "励志", "咏怀", "咏物诗"),
    "羁旅愁思": ("羁旅", "愁思", "孤独", "漂泊", "伤怀", "忧国", "失意", "感伤", "惆怅"),
    "爱情宫怨": ("爱情", "宫怨", "闺情", "闺怨", "女子", "相思", "美人", "情人"),
}

TITLE_THEME_HINTS: dict[str, tuple[str, ...]] = {
    "送别怀友": ("送", "别", "赠", "寄", "怀", "忆", "酬", "答"),
    "边塞征战": ("塞", "关", "军", "征", "战", "从军", "出塞"),
    "思乡怀人": ("乡", "思", "望", "归", "月夜", "秋夜", "除夕"),
    "咏物怀古": ("咏", "古", "史", "怀古", "题", "赋"),
    "山水田园": ("山", "水", "江", "湖", "春", "秋", "望", "游", "田园"),
}

INK = "#1f1d1a"
INK_SOFT = "#6f675b"
PAPER = "#f4eddd"
PAPER_DEEP = "#e8dcc4"
CINNABAR = "#9e3428"
MOSS = "#64705c"
GOLD = "#b28b50"
BLUE = "#5b7182"

CATEGORY_COLORS = {
    "自然": "#64705c",
    "情感": "#9e3428",
    "器物": "#b28b50",
    "地点": "#5b7182",
    "生物": "#8b6e50",
    "草木": "#72805e",
}

CHART_FONT = "Noto Serif SC, Songti SC, SimSun, serif"