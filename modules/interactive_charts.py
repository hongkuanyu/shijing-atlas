"""交互式词频可视化使用的 Plotly 图表。"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from modules.config import BLUE, CINNABAR, GOLD, INK, INK_SOFT, MOSS, PAPER

SERIF = "Noto Serif SC, Songti SC, STSong, SimSun, serif"
CATEGORY_COLORS = {
    "自然": MOSS,
    "情感": CINNABAR,
    "器物": GOLD,
    "地点": BLUE,
    "生物": "#8b6e50",
    "草木": "#72805e",
    "一般词语": "#8b8375",
}
POET_COLORS = [CINNABAR, MOSS, BLUE, GOLD, "#7b6655"]
MEASURE_LABELS = {"count": "出现次数", "poem": "覆盖作品数", "per1000": "每千字频次"}
MEASURE_COLUMNS = {"count": "count", "poem": "poem_count", "per1000": "per_1000"}


def _layout(fig: go.Figure, height: int = 520, showlegend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": SERIF, "color": INK, "size": 13},
        margin={"l": 28, "r": 24, "t": 26, "b": 34},
        showlegend=showlegend,
        legend={"orientation": "h", "x": 0, "y": 1.08, "font": {"size": 11}, "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": "#fffaf0", "bordercolor": "#d7cbb8", "font": {"family": SERIF, "color": INK}},
        uirevision="word-visual",
    )
    fig.update_xaxes(gridcolor="rgba(31,29,26,.07)", zeroline=False, linecolor="rgba(31,29,26,.18)")
    fig.update_yaxes(gridcolor="rgba(31,29,26,.05)", zeroline=False, linecolor="rgba(31,29,26,.18)")
    return fig


def empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font={"family": SERIF, "size": 15, "color": INK_SOFT})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _layout(fig, 420)


def wordcloud_figure(layout: pd.DataFrame, stats: pd.DataFrame, selected_word: str | None = None) -> go.Figure:
    """Render an interactive typographic word field."""
    if layout.empty or stats.empty:
        return empty_figure("当前筛选范围没有可展示词语")

    details = stats[["word", "count", "poem_count", "coverage_rate", "per_1000", "category"]]
    data = layout.merge(details, on="word", how="left", suffixes=("", "_detail"))
    data["category"] = data["category_detail"].fillna(data["category"])
    data["score"] = data["count"].astype(float)
    size_min = float(data["font_size"].min())
    size_max = float(data["font_size"].max())
    if size_max > size_min:
        data["display_size"] = 16.0 + (data["font_size"].astype(float) - size_min) / (size_max - size_min) * 38.0
    else:
        data["display_size"] = 28.0
    top_words = set(data.nlargest(14, "score")["word"].astype(str))

    if selected_word and selected_word in set(data["word"].astype(str)):
        selected = data[data["word"].astype(str) == selected_word]
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=selected["x"],
                y=selected["y"],
                mode="text",
                text=selected["word"],
                textfont={
                    "size": selected["display_size"].astype(float) + 18.0,
                    "color": "rgba(158, 52, 40, .14)",
                    "family": SERIF,
                },
                hoverinfo="skip",
                showlegend=False,
            )
        )
    else:
        fig = go.Figure()

    groups = [
        ("selected", CINNABAR, 1.0),
        ("primary", "#2b2a25", 1.0),
        ("secondary", "#6c665b", 0.9),
    ]
    for tone, color, opacity in groups:
        if tone == "selected":
            group = data[data["word"].astype(str) == selected_word]
        elif tone == "primary":
            group = data[data["word"].astype(str).isin(top_words) & (data["word"].astype(str) != selected_word)]
        else:
            group = data[~data["word"].astype(str).isin(top_words) & (data["word"].astype(str) != selected_word)]
        if group.empty:
            continue
        sizes = group["display_size"].astype(float)
        custom = np.stack(
            [
                group["word"].astype(str),
                group["count"].fillna(0).astype(int),
                group["poem_count"].fillna(0).astype(int),
                group["coverage_rate"].fillna(0).astype(float),
                group["per_1000"].fillna(0).astype(float),
                group["category"].astype(str),
            ],
            axis=-1,
        )
        fig.add_trace(
            go.Scatter(
                x=group["x"],
                y=group["y"],
                mode="text",
                text=group["word"],
                textfont={"size": sizes, "color": color, "family": SERIF},
                opacity=opacity,
                customdata=custom,
                hoverlabel={"bgcolor": "#fffaf0", "bordercolor": "#d7cbb8"},
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首"
                    "<br>覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<br>%{customdata[5]}<extra></extra>"
                ),
                showlegend=False,
            )
        )

    fig.update_xaxes(visible=False, range=[0.01, 0.99], fixedrange=True)
    fig.update_yaxes(visible=False, range=[0.01, 0.99], fixedrange=True)
    _layout(fig, 620, False)
    fig.update_layout(
        margin={"l": 8, "r": 8, "t": 18, "b": 8},
        hovermode="closest",
        clickmode="event+select",
        dragmode=False,
        selectdirection="any",
    )
    return fig


def frequency_bar(stats: pd.DataFrame, measure: str, top_n: int, selected_word: str | None = None) -> go.Figure:
    if stats.empty:
        return empty_figure("当前筛选范围没有可统计数据")
    column = MEASURE_COLUMNS[measure]
    data = stats.head(top_n).copy().sort_values(column, ascending=True)
    colors = []
    for word, category in zip(data["word"], data["category"]):
        colors.append(CINNABAR if word == selected_word else CATEGORY_COLORS.get(str(category), GOLD))
    custom = np.stack(
        [
            data["word"].astype(str),
            data["count"].astype(int),
            data["poem_count"].astype(int),
            data["coverage_rate"].astype(float),
            data["per_1000"].astype(float),
        ],
        axis=-1,
    )
    fig = go.Figure(
        go.Bar(
            x=data[column],
            y=data["word"],
            orientation="h",
            marker={"color": colors, "line": {"width": 0}},
            text=[f"{value:.2f}" if measure == "per1000" else f"{int(value)}" for value in data[column]],
            textposition="outside",
            cliponaxis=False,
            customdata=custom,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首"
                "<br>覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(title=MEASURE_LABELS[measure])
    fig.update_yaxes(autorange=True)
    _layout(fig, 560, False)
    fig.update_layout(margin={"l": 18, "r": 48, "t": 26, "b": 48}, clickmode="event+select", bargap=0.28)
    return fig


def comparison_bar(compare_df: pd.DataFrame, measure: str, top_n: int) -> go.Figure:
    if compare_df.empty:
        return empty_figure("请选择至少两位诗人")
    words = (
        compare_df.groupby("word", observed=True)["score"]
        .max()
        .sort_values(ascending=False)
        .head(top_n)
        .index
        .tolist()
    )
    order = list(reversed(words))
    fig = go.Figure()
    for index, (poet, group) in enumerate(compare_df.groupby("poet", observed=True, sort=False)):
        frame = group.set_index("word").reindex(order)
        custom = np.stack(
            [
                frame.index.astype(str),
                frame["count"].fillna(0).astype(int),
                frame["poem_count"].fillna(0).astype(int),
                frame["coverage_rate"].fillna(0).astype(float),
                frame["per_1000"].fillna(0).astype(float),
            ],
            axis=-1,
        )
        fig.add_trace(
            go.Bar(
                x=frame["score"].fillna(0),
                y=frame.index,
                orientation="h",
                name=str(poet),
                marker_color=POET_COLORS[index % len(POET_COLORS)],
                customdata=custom,
                hovertemplate=(
                    f"<b>{poet}</b><br>%{{customdata[0]}}<br>出现 %{{customdata[1]}} 次"
                    "<br>覆盖 %{customdata[2]} 首<br>覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<extra></extra>"
                ),
            )
        )
    fig.update_layout(barmode="group", xaxis_title=MEASURE_LABELS[measure])
    _layout(fig, 590, True)
    fig.update_layout(margin={"l": 20, "r": 26, "t": 42, "b": 46})
    return fig


def category_radar(category_df: pd.DataFrame) -> go.Figure:
    if category_df.empty:
        return empty_figure("当前范围没有意象类别数据")
    categories = ["自然", "情感", "器物", "地点", "生物", "草木"]
    fig = go.Figure()
    for index, (poet, group) in enumerate(category_df.groupby("poet", observed=True, sort=False)):
        values = []
        for category in categories:
            row = group[group["category"] == category]
            values.append(float(row["share"].iloc[0]) if not row.empty else 0.0)
        theta = categories + [categories[0]]
        radius = values + [values[0]]
        fig.add_trace(
            go.Scatterpolar(
                r=radius,
                theta=theta,
                fill="toself",
                name=str(poet),
                line={"color": POET_COLORS[index % len(POET_COLORS)], "width": 2},
                opacity=0.28,
                hovertemplate="%{theta}<br>占比 %{r:.1%}<extra></extra>",
            )
        )
    fig.update_layout(
        polar={
            "bgcolor": "rgba(0,0,0,0)",
            "radialaxis": {"visible": True, "tickformat": ".0%", "dtick": 0.1, "gridcolor": "rgba(31,29,26,.12)", "range": [0, max(0.4, float(category_df["share"].max()) * 1.08)]},
            "angularaxis": {"gridcolor": "rgba(31,29,26,.1)", "linecolor": "rgba(31,29,26,.14)"},
        }
    )
    _layout(fig, 470, True)
    fig.update_layout(margin={"l": 44, "r": 44, "t": 38, "b": 22})
    return fig


def trend_line(trend_df: pd.DataFrame, measure: str, words: list[str], selected_word: str | None = None) -> go.Figure:
    if trend_df.empty or not words:
        return empty_figure("请选择要观察的词语")
    column = "coverage_rate" if measure == "coverage" else "per_1000"
    order = ["初唐", "盛唐", "中唐", "晚唐"]
    fig = go.Figure()
    for index, word in enumerate(words):
        group = trend_df[trend_df["word"] == word].set_index("period").reindex(order).reset_index()
        width = 4 if word == selected_word else 2
        custom = np.stack(
            [
                group["count"].fillna(0).astype(int),
                group["poem_count"].fillna(0).astype(int),
                group["coverage_rate"].fillna(0).astype(float),
                group["per_1000"].fillna(0).astype(float),
                group["sample_size"].fillna(0).astype(int),
            ],
            axis=-1,
        )
        fig.add_trace(
            go.Scatter(
                x=group["period"],
                y=group[column],
                mode="lines+markers",
                name=str(word),
                line={"width": width, "color": POET_COLORS[index % len(POET_COLORS)], "shape": "linear"},
                marker={"size": 7},
                customdata=custom,
                hovertemplate=(
                    f"<b>{word}</b><br>%{{x}}<br>出现 %{{customdata[0]}} 次<br>覆盖 %{{customdata[1]}} 首"
                    "<br>覆盖率 %{customdata[2]:.1%}<br>每千字 %{customdata[3]:.2f}<br>样本 %{customdata[4]} 首<extra></extra>"
                ),
            )
        )
    fig.update_xaxes(categoryorder="array", categoryarray=order)
    fig.update_yaxes(title="覆盖率" if measure == "coverage" else "每千字频次", tickformat=".0%" if measure == "coverage" else None)
    _layout(fig, 480, True)
    return fig


def trend_heatmap(trend_df: pd.DataFrame, words: list[str], measure: str) -> go.Figure:
    if trend_df.empty or not words:
        return empty_figure("请选择要观察的词语")
    column = "coverage_rate" if measure == "coverage" else "per_1000"
    order = ["初唐", "盛唐", "中唐", "晚唐"]
    matrix = trend_df[trend_df["word"].isin(words)].pivot(index="word", columns="period", values=column).reindex(index=words, columns=order).fillna(0)
    text = matrix.map(lambda value: f"{value:.1%}" if measure == "coverage" else f"{value:.2f}")
    fig = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=order,
            y=matrix.index.tolist(),
            colorscale=[[0, "#f7f1e5"], [0.48, "#cfb17d"], [1, CINNABAR]],
            text=text.values,
            texttemplate="%{text}",
            hovertemplate="%{y} · %{x}<br>%{text}<extra></extra>",
            colorbar={"title": "覆盖率" if measure == "coverage" else "每千字", "thickness": 10},
            xgap=3,
            ygap=3,
        )
    )
    _layout(fig, 450, False)
    fig.update_xaxes(side="top")
    fig.update_layout(margin={"l": 24, "r": 64, "t": 54, "b": 26})
    return fig


def sample_size_bar(trend_df: pd.DataFrame) -> go.Figure:
    if trend_df.empty:
        return empty_figure("没有样本数据")
    data = trend_df[["period", "sample_size"]].drop_duplicates()
    order = ["初唐", "盛唐", "中唐", "晚唐"]
    data = data.set_index("period").reindex(order).reset_index().fillna(0)
    fig = go.Figure(go.Bar(x=data["period"], y=data["sample_size"], marker_color=MOSS, text=data["sample_size"], textposition="outside"))
    fig.update_yaxes(title="作品数")
    _layout(fig, 250, False)
    fig.update_layout(margin={"l": 20, "r": 16, "t": 12, "b": 32}, bargap=0.55)
    return fig
