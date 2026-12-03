"use strict";

const PAPER = "#f4eddd";
const INK = "#1f1d1a";
const INK_SOFT = "#6f675b";
const CINNABAR = "#9e3428";
const MOSS = "#64705c";
const GOLD = "#b28b50";
const BLUE = "#5b7182";
const CHART_FONT = '"Noto Serif SC", "Songti SC", "SimSun", serif';
const POET_COLORS = [CINNABAR, MOSS, GOLD, BLUE, "#7d4337", "#4f6652"];
const PLOT_CONFIG = { displayModeBar: false, responsive: true, displaylogo: false };

let DATA = null;
const state = {
  page: "overview",
  filters: { period: "全部", author: "全部", theme: "全部" },
  comparePoets: [],
  compareTopN: 10,
  compareMeasure: "count",
  networkCategories: new Set(),
  networkLimit: 38,
  networkWeight: 2,
  trendImages: [],
  wordTopN: 20,
  wordMode: "count",
  overviewAuthor: null,
  selectedPoemId: null,
  searchQuery: "",
};

document.addEventListener("DOMContentLoaded", init);

async function init() {
  try {
    const response = await fetch("data/app_data.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`数据加载失败：${response.status}`);
    DATA = await response.json();
    state.networkCategories = new Set(Object.keys(DATA.category_colors));
    populateFilters();
    initNavigation();
    initCompareControls();
    initNetworkControls();
    initSearch();
    initTrendControls();
    initAiControls();
    const hashPage = location.hash.replace("#", "");
    if (["overview", "compare", "network", "ai", "search"].includes(hashPage)) {
      state.page = hashPage;
    }
    syncNav();
    renderPage();
    document.getElementById("loading").classList.add("hidden");
    window.addEventListener("hashchange", () => {
      const page = location.hash.replace("#", "");
      if (["overview", "compare", "network", "ai", "search"].includes(page) && page !== state.page) {
        state.page = page;
        syncNav();
        renderPage();
      }
    });
  } catch (error) {
    const loading = document.getElementById("loading");
    loading.innerHTML = `<div class="error-banner"><strong>页面加载失败</strong><p>${escapeHtml(error.message)}</p><p>请通过本地 HTTP 服务或 GitHub Pages 访问，不要直接双击 index.html。</p></div>`;
  }
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function fmt(number) {
  return Number(number).toLocaleString("zh-CN");
}

function categoryColor(category) {
  return DATA.category_colors[category] || GOLD;
}

function baseLayout(title = "", extra = {}) {
  return Object.assign(
    {
      title: title ? { text: title, x: 0.01, xanchor: "left", font: { size: 16, family: CHART_FONT } } : undefined,
      autosize: true,
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: CHART_FONT, color: INK, size: 12 },
      margin: { l: 54, r: 24, t: title ? 48 : 24, b: 45 },
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.08, font: { size: 11 }, bgcolor: "rgba(0,0,0,0)" },
      hoverlabel: { bgcolor: "#fffaf0", bordercolor: PAPER, font: { family: CHART_FONT, color: INK } },
      xaxis: { gridcolor: "rgba(31,29,26,.08)", zeroline: false, linecolor: "rgba(31,29,26,.22)" },
      yaxis: { gridcolor: "rgba(31,29,26,.06)", zeroline: false, linecolor: "rgba(31,29,26,.22)" },
    },
    extra
  );
}

function drawChart(id, traces, layout) {
  const element = document.getElementById(id);
  if (!element) return Promise.resolve();
  return Plotly.react(element, traces, layout, PLOT_CONFIG);
}

function populateFilters() {
  const period = document.getElementById("filterPeriod");
  DATA.periods.forEach((value) => period.insertAdjacentHTML("beforeend", `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`));
  const author = document.getElementById("filterAuthor");
  [...DATA.poets]
    .sort((a, b) => a.author.localeCompare(b.author, "zh-Hans-CN"))
    .forEach((item) => author.insertAdjacentHTML("beforeend", `<option value="${escapeHtml(item.author)}">${escapeHtml(item.author)}</option>`));
  const theme = document.getElementById("filterTheme");
  DATA.themes.forEach((value) => theme.insertAdjacentHTML("beforeend", `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`));
  ["filterPeriod", "filterAuthor", "filterTheme"].forEach((id) => {
    document.getElementById(id).addEventListener("change", (event) => {
      state.filters[id.replace("filter", "").toLowerCase()] = event.target.value;
      state.overviewAuthor = null;
      renderPage();
    });
  });
  document.getElementById("filterDynasty").addEventListener("change", () => {});
  state.comparePoets = [...DATA.poets]
    .sort((a, b) => b.poem_count - a.poem_count)
    .slice(0, 4)
    .map((item) => item.author);
}

function initNavigation() {
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.addEventListener("click", () => {
      state.page = button.dataset.page;
      syncNav();
      history.replaceState(null, "", `#${state.page}`);
      renderPage();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
}

function syncNav() {
  document.querySelectorAll(".nav-item").forEach((button) => button.classList.toggle("active", button.dataset.page === state.page));
  document.querySelectorAll(".page").forEach((section) => section.classList.toggle("active", section.id === `page-${state.page}`));
}

function renderPage() {
  if (!DATA) return;
  if (state.page === "overview") renderOverview();
  if (state.page === "compare") renderCompare();
  if (state.page === "network") renderNetwork();
  if (state.page === "ai") renderAi();
  if (state.page === "search") renderSearch();
}

function filteredPoems(ignoreAuthor = false) {
  return DATA.poems.filter((poem) => {
    if (state.filters.period !== "全部" && poem.period !== state.filters.period) return false;
    if (!ignoreAuthor && state.filters.author !== "全部" && poem.author !== state.filters.author) return false;
    if (state.filters.theme !== "全部" && poem.theme !== state.filters.theme) return false;
    return true;
  });
}

function countImages(poems) {
  const counts = new Map();
  for (const poem of poems) {
    for (const image of poem.images) {
      const current = counts.get(image.name) || { count: 0, poems: 0 };
      current.count += image.count;
      current.poems += 1;
      counts.set(image.name, current);
    }
  }
  return counts;
}

function sortedImageCounts(poems) {
  const counts = countImages(poems);
  return [...counts.entries()]
    .map(([name, value]) => ({ name, ...value }))
    .sort((a, b) => b.count - a.count || b.poems - a.poems);
}

function imageMeta(name) {
  return DATA.images.find((item) => item.name === name) || { category: "自然", description: "" };
}

function renderMetricStrip(elementId, items) {
  const target = document.getElementById(elementId);
  target.innerHTML = items
    .map(([value, label]) => `<div class="metric-cell"><div class="metric-value">${escapeHtml(value)}</div><div class="metric-label">${escapeHtml(label)}</div></div>`)
    .join("");
}

function renderPoemTable(container, poems, limit = 12) {
  const rows = poems.slice(0, limit).map((poem) => `
    <tr class="clickable" data-poem-id="${escapeHtml(poem.poem_id)}">
      <td>${escapeHtml(poem.title)}</td><td>${escapeHtml(poem.author)}</td><td>${escapeHtml(poem.period)}</td>
      <td>${escapeHtml(poem.theme)}</td><td>${poem.char_count}</td>
    </tr>`).join("");
  container.innerHTML = `<table><thead><tr><th>诗题</th><th>诗人</th><th>时期</th><th>题材</th><th>字数</th></tr></thead><tbody>${rows}</tbody></table>`;
  container.querySelectorAll("tr[data-poem-id]").forEach((row) => {
    row.addEventListener("click", () => {
      state.selectedPoemId = row.dataset.poemId;
      state.page = "search";
      syncNav();
      history.replaceState(null, "", "#search");
      renderSearch();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
}

function renderOverview() {
  const poems = filteredPoems();
  document.getElementById("overviewRange").textContent = `当前范围：${fmt(poems.length)} 首 / ${new Set(poems.map((poem) => poem.author)).size} 位诗人`;
  const images = sortedImageCounts(poems);
  renderMetricStrip("overviewMetrics", [
    [fmt(poems.length), "诗词作品"],
    [fmt(new Set(poems.map((poem) => poem.author)).size), "代表诗人"],
    [fmt(images.length), "识别意象"],
    [fmt(images.reduce((sum, item) => sum + item.count, 0)), "意象出现"],
  ]);

  const periodCounts = DATA.periods.map((period) => poems.filter((poem) => poem.period === period).length);
  drawChart(
    "overviewPeriod",
    [{
      type: "pie",
      hole: 0.64,
      labels: DATA.periods,
      values: periodCounts,
      marker: { colors: [MOSS, GOLD, CINNABAR, BLUE], line: { color: PAPER, width: 2 } },
      textinfo: "label+percent",
      hovertemplate: "%{label}<br>%{value} 首<extra></extra>",
    }],
    baseLayout("", { showlegend: false, annotations: [{ text: `<b>${poems.length}</b><br><span style="font-size:11px">首</span>`, showarrow: false, font: { size: 20 } }] })
  );

  const themeCounts = DATA.themes.map((theme) => ({ theme, count: poems.filter((poem) => poem.theme === theme).length })).sort((a, b) => a.count - b.count);
  drawChart(
    "overviewTheme",
    [{ type: "bar", orientation: "h", x: themeCounts.map((item) => item.count), y: themeCounts.map((item) => item.theme), marker: { color: themeCounts.map((_, index) => `rgba(100,112,92,${0.4 + index * 0.075})`) }, hovertemplate: "%{y}<br>%{x} 首<extra></extra>" }],
    baseLayout("作品题材分布", { showlegend: false })
  );

  const topImages = images.slice(0, 20).reverse();
  drawChart(
    "overviewImages",
    [{
      type: "bar",
      orientation: "h",
      x: topImages.map((item) => item.count),
      y: topImages.map((item) => item.name),
      marker: { color: topImages.map((item) => categoryColor(imageMeta(item.name).category)) },
      customdata: topImages.map((item) => [imageMeta(item.name).category, item.poems]),
      hovertemplate: "%{y}<br>出现 %{x} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[0]}<extra></extra>",
    }],
    baseLayout("", { showlegend: false, margin: { l: 50, r: 20, t: 20, b: 40 } })
  );

  const cloud = document.getElementById("wordCloud");
  const palette = [CINNABAR, MOSS, GOLD, BLUE, INK_SOFT, "#7d4337", "#4f6652"];
  cloud.innerHTML = images.slice(0, 45).map((item, index) => {
    const size = Math.max(12, Math.min(72, 10 + Math.sqrt(item.count) * 4.9));
    const color = palette[index % palette.length];
    const rotate = index % 9 === 0 ? -4 : index % 11 === 0 ? 3 : 0;
    return `<span style="font-size:${size}px;color:${color};transform:rotate(${rotate}deg);opacity:${0.65 + (index % 4) * 0.09}" title="出现 ${item.count} 次">${escapeHtml(item.name)}</span>`;
  }).join("");

  const poetCounts = [...new Set(poems.map((poem) => poem.author))]
    .map((author) => ({ author, count: poems.filter((poem) => poem.author === author).length }))
    .sort((a, b) => b.count - a.count);
  const poetChart = document.getElementById("overviewPoets");
  Plotly.react(
    poetChart,
    [{
      type: "bar",
      orientation: "h",
      x: poetCounts.map((item) => item.count),
      y: poetCounts.map((item) => item.author),
      marker: { color: "rgba(158,52,40,.74)", line: { color: CINNABAR, width: 0.5 } },
      customdata: poetCounts.map((item) => item.author),
      hovertemplate: "%{y}<br>%{x} 首<extra></extra>",
    }],
    baseLayout("", { showlegend: false, yaxis: { autorange: "reversed", gridcolor: "rgba(31,29,26,.05)" } }),
    PLOT_CONFIG
  ).then(() => {
    poetChart.removeAllListeners?.("plotly_click");
    poetChart.on("plotly_click", (event) => {
      state.overviewAuthor = event.points[0].y;
      renderPoemTable(document.getElementById("overviewPoemTable"), poems.filter((poem) => poem.author === state.overviewAuthor), 10);
    });
  });
  const tablePoems = state.overviewAuthor ? poems.filter((poem) => poem.author === state.overviewAuthor) : poems;
  renderPoemTable(document.getElementById("overviewPoemTable"), tablePoems, state.overviewAuthor ? 10 : 8);
}

function renderCompareChips() {
  const base = filteredPoems(true);
  const available = new Set(base.map((poem) => poem.author));
  const wrapper = document.getElementById("comparePoetChips");
  const poets = [...DATA.poets].sort((a, b) => a.author.localeCompare(b.author, "zh-Hans-CN"));
  wrapper.innerHTML = poets.map((item) => {
    const active = state.comparePoets.includes(item.author);
    const disabled = !active && (!available.has(item.author) || state.comparePoets.length >= 4);
    return `<button class="poet-chip ${active ? "active" : ""}" data-author="${escapeHtml(item.author)}" ${disabled ? "disabled" : ""}>${escapeHtml(item.author)}</button>`;
  }).join("");
  wrapper.querySelectorAll("button[data-author]").forEach((button) => {
    button.addEventListener("click", () => {
      const author = button.dataset.author;
      if (state.comparePoets.includes(author)) {
        if (state.comparePoets.length <= 2) return;
        state.comparePoets = state.comparePoets.filter((name) => name !== author);
      } else if (state.comparePoets.length < 4) {
        state.comparePoets.push(author);
      }
      renderCompare();
    });
  });
}

function initCompareControls() {
  document.getElementById("compareTopN").addEventListener("input", (event) => {
    state.compareTopN = Number(event.target.value);
    document.getElementById("compareTopNValue").textContent = state.compareTopN;
    renderCompare();
  });
  document.querySelectorAll("#compareMeasure button").forEach((button) => {
    button.addEventListener("click", () => {
      state.compareMeasure = button.dataset.measure;
      document.querySelectorAll("#compareMeasure button").forEach((item) => item.classList.toggle("active", item === button));
      renderCompare();
    });
  });
}

function poetImageStats(poems) {
  const result = new Map();
  for (const poem of poems) {
    if (!result.has(poem.author)) result.set(poem.author, new Map());
    const imageMap = result.get(poem.author);
    for (const image of poem.images) {
      const current = imageMap.get(image.name) || { count: 0, poems: 0 };
      current.count += image.count;
      current.poems += 1;
      imageMap.set(image.name, current);
    }
  }
  return result;
}

function renderCompare() {
  renderCompareChips();
  const poems = filteredPoems(true);
  const selected = state.comparePoets;
  const stats = poetImageStats(poems);
  const valueKey = state.compareMeasure === "count" ? "count" : "poems";
  const unionScores = new Map();
  for (const poet of selected) {
    const imageMap = stats.get(poet) || new Map();
    for (const [image, values] of imageMap.entries()) unionScores.set(image, (unionScores.get(image) || 0) + values[valueKey]);
  }
  const topImages = [...unionScores.entries()].sort((a, b) => b[1] - a[1]).slice(0, state.compareTopN).map(([name]) => name);
  const traces = selected.map((poet, index) => {
    const imageMap = stats.get(poet) || new Map();
    return {
      type: "bar",
      name: poet,
      x: topImages,
      y: topImages.map((image) => imageMap.get(image)?.[valueKey] || 0),
      marker: { color: POET_COLORS[index % POET_COLORS.length] },
      hovertemplate: `${escapeHtml(poet)}<br>%{x}：%{y}<extra></extra>`,
    };
  });
  drawChart("compareChart", traces, baseLayout(`诗人高频意象对比 · ${state.compareMeasure === "count" ? "出现次数" : "覆盖作品数"}`, { barmode: "group", xaxis: { tickangle: -30, gridcolor: "rgba(31,29,26,.06)" } }));

  const categories = Object.keys(DATA.category_colors);
  const radarTraces = selected.map((poet, index) => {
    const values = categories.map((category) => {
      let total = 0;
      for (const [image, counts] of (stats.get(poet) || new Map()).entries()) {
        if (imageMeta(image).category === category) total += counts.count;
      }
      return total;
    });
    const sum = values.reduce((a, b) => a + b, 0) || 1;
    return {
      type: "scatterpolar",
      r: values.map((value) => (value / sum) * 100),
      theta: categories,
      fill: "toself",
      name: poet,
      line: { color: POET_COLORS[index % POET_COLORS.length], width: 2 },
      opacity: 0.68,
    };
  });
  drawChart("compareRadar", radarTraces, baseLayout("", {
    polar: { bgcolor: "rgba(0,0,0,0)", radialaxis: { gridcolor: "rgba(31,29,26,.12)", tickfont: { size: 9 } }, angularaxis: { gridcolor: "rgba(31,29,26,.12)" } },
  }));

  const imageSets = new Map(selected.map((poet) => {
    const imageMap = stats.get(poet) || new Map();
    return [poet, new Set([...imageMap.entries()].sort((a, b) => b[1][valueKey] - a[1][valueKey]).slice(0, state.compareTopN).map(([name]) => name))];
  }));
  const matrix = selected.map((first) => selected.map((second) => {
    const a = imageSets.get(first);
    const b = imageSets.get(second);
    const union = new Set([...a, ...b]);
    const intersection = [...a].filter((item) => b.has(item)).length;
    return union.size ? intersection / union.size : 0;
  }));
  drawChart("compareHeatmap", [{
    type: "heatmap", z: matrix, x: selected, y: selected,
    colorscale: [[0, "#eee4d2"], [1, CINNABAR]], zmin: 0, zmax: 1,
    text: matrix.map((row) => row.map((value) => `${Math.round(value * 100)}%`)),
    texttemplate: "%{text}", hovertemplate: "%{y} × %{x}<br>重合度 %{z:.0%}<extra></extra>",
    colorbar: { thickness: 10, title: "重合度" },
  }], baseLayout("Top 意象集合相似度", { showlegend: false }));

  const summary = selected.map((poet) => {
    const subset = poems.filter((poem) => poem.author === poet);
    const avg = subset.length ? subset.reduce((sum, poem) => sum + poem.char_count, 0) / subset.length : 0;
    return `<tr><td>${escapeHtml(poet)}</td><td>${subset.length}</td><td>${avg.toFixed(1)}</td><td>${escapeHtml((DATA.poets.find((item) => item.author === poet)?.top_images || []).join(" / "))}</td></tr>`;
  }).join("");
  document.getElementById("compareSummary").innerHTML = `<table><thead><tr><th>诗人</th><th>作品</th><th>平均字数</th><th>高频意象</th></tr></thead><tbody>${summary}</tbody></table>`;
}
function initNetworkControls() {
  const wrapper = document.getElementById("networkCategories");
  wrapper.innerHTML = Object.entries(DATA.category_colors).map(([category, color]) => `<button class="image-chip" data-category="${escapeHtml(category)}" style="border-color:${color}66">${escapeHtml(category)}</button>`).join("");
  wrapper.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      const category = button.dataset.category;
      if (state.networkCategories.has(category)) {
        if (state.networkCategories.size > 1) state.networkCategories.delete(category);
      } else {
        state.networkCategories.add(category);
      }
      button.classList.toggle("active", state.networkCategories.has(category));
      button.style.background = state.networkCategories.has(category) ? `${categoryColor(category)}22` : "transparent";
      renderNetwork();
    });
    button.classList.add("active");
    button.style.background = `${categoryColor(button.dataset.category)}22`;
  });
  document.getElementById("networkLimit").addEventListener("input", (event) => {
    state.networkLimit = Number(event.target.value);
    document.getElementById("networkLimitValue").textContent = state.networkLimit;
    renderNetwork();
  });
  document.getElementById("networkWeight").addEventListener("input", (event) => {
    state.networkWeight = Number(event.target.value);
    document.getElementById("networkWeightValue").textContent = state.networkWeight;
    renderNetwork();
  });
}

function initTrendControls() {
  state.trendImages = DATA.images.slice(0, 5).map((item) => item.name);
}

function renderTrendChips(imageNames) {
  const wrapper = document.getElementById("trendImageChips");
  wrapper.innerHTML = imageNames.slice(0, 14).map((name) => `<button class="image-chip ${state.trendImages.includes(name) ? "active" : ""}" data-image="${escapeHtml(name)}">${escapeHtml(name)}</button>`).join("");
  wrapper.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      const name = button.dataset.image;
      if (state.trendImages.includes(name)) {
        if (state.trendImages.length > 1) state.trendImages = state.trendImages.filter((item) => item !== name);
      } else if (state.trendImages.length < 6) {
        state.trendImages.push(name);
      }
      renderNetwork();
    });
  });
}

function renderNetwork() {
  const poems = filteredPoems();
  const images = sortedImageCounts(poems);
  const metadata = new Map(DATA.images.map((item) => [item.name, item]));
  const eligible = images.filter((item) => state.networkCategories.has(metadata.get(item.name)?.category || "自然")).slice(0, state.networkLimit);
  const topNames = new Set(eligible.map((item) => item.name));
  const positions = new Map(DATA.network.nodes.map((node) => [node.name, node]));
  const pairCounts = new Map();
  for (const poem of poems) {
    const names = [...new Set(poem.images.map((image) => image.name).filter((name) => topNames.has(name)))].sort();
    for (let first = 0; first < names.length; first += 1) {
      for (let second = first + 1; second < names.length; second += 1) {
        const key = `${names[first]}\u0000${names[second]}`;
        pairCounts.set(key, (pairCounts.get(key) || 0) + 1);
      }
    }
  }
  const edges = [];
  for (const [key, weight] of pairCounts.entries()) {
    if (weight < state.networkWeight) continue;
    const [source, target] = key.split("\u0000");
    edges.push({ source, target, weight });
  }
  const xLines = [];
  const yLines = [];
  for (const edge of edges) {
    const a = positions.get(edge.source);
    const b = positions.get(edge.target);
    if (!a || !b) continue;
    xLines.push(a.x, b.x, null);
    yLines.push(a.y, b.y, null);
  }
  const nodeValues = eligible.map((item) => {
    const node = positions.get(item.name);
    return node || { x: Math.cos(eligible.indexOf(item)) * 2, y: Math.sin(eligible.indexOf(item)) * 2 };
  });
  const edgeTrace = {
    type: "scatter",
    mode: "lines",
    x: xLines,
    y: yLines,
    line: { color: "rgba(111,103,91,.26)", width: 0.9 },
    hoverinfo: "skip",
    showlegend: false,
  };
  const nodeTrace = {
    type: "scatter",
    mode: "markers+text",
    x: nodeValues.map((node) => node.x),
    y: nodeValues.map((node) => node.y),
    text: eligible.map((item) => item.name),
    textposition: "top center",
    textfont: { size: 10, color: INK },
    marker: {
      size: eligible.map((item) => 12 + Math.sqrt(item.count) * 6.5),
      color: eligible.map((item) => categoryColor(metadata.get(item.name)?.category || "自然")),
      line: { color: "rgba(255,250,240,.92)", width: 1.2 },
      opacity: 0.92,
    },
    customdata: eligible.map((item) => [item.count, item.poems, metadata.get(item.name)?.category || "自然"]),
    hovertemplate: "<b>%{text}</b><br>出现 %{customdata[0]} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[2]}<extra></extra>",
    showlegend: false,
  };
  drawChart("networkGraph", [edgeTrace, nodeTrace], baseLayout(`意象共现网络 · ${eligible.length} 个节点 / ${edges.length} 条边`, {
    xaxis: { visible: false, showgrid: false, zeroline: false },
    yaxis: { visible: false, showgrid: false, zeroline: false },
    hovermode: "closest",
    showlegend: false,
  }));

  const central = eligible.slice(0, 10).map((item) => {
    const meta = metadata.get(item.name) || {};
    return `<tr><td>${escapeHtml(item.name)}</td><td>${escapeHtml(meta.category || "")}</td><td>${item.count}</td><td>${item.poems}</td></tr>`;
  }).join("");
  document.getElementById("networkCentral").innerHTML = `<table><thead><tr><th>意象</th><th>类别</th><th>出现</th><th>覆盖作品</th></tr></thead><tbody>${central}</tbody></table>`;

  const topPairs = [...pairCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6);
  document.getElementById("networkPairs").innerHTML = `<table><thead><tr><th>组合</th><th>共现作品</th></tr></thead><tbody>${topPairs.map(([key, count]) => {
    const [first, second] = key.split("\u0000");
    return `<tr><td>${escapeHtml(first)} — ${escapeHtml(second)}</td><td>${count}</td></tr>`;
  }).join("")}</tbody></table>`;

  renderTrendChips(images.slice(0, 14).map((item) => item.name));
  const trendTraces = state.trendImages.map((name, index) => {
    const rows = DATA.trends.filter((row) => row.image_name === name);
    const values = DATA.periods.map((period) => {
      const row = rows.find((item) => item.period === period);
      return row ? Number(row.poem_share) * 100 : 0;
    });
    return {
      type: "scatter",
      mode: "lines+markers",
      name,
      x: DATA.periods,
      y: values,
      line: { color: POET_COLORS[index % POET_COLORS.length], width: 2.1 },
      marker: { size: 6 },
      hovertemplate: `${escapeHtml(name)}<br>%{x}：%{y:.1f}%<extra></extra>`,
    };
  });
  drawChart("trendChart", trendTraces, baseLayout("意象覆盖率（含该意象的作品 / 该时期作品）", { yaxis: { title: "作品覆盖率 %", gridcolor: "rgba(31,29,26,.07)" } }));

  const heatImages = images.slice(0, 16).map((item) => item.name);
  const heatValues = heatImages.map((name) => DATA.periods.map((period) => {
    const row = DATA.trends.find((item) => item.image_name === name && item.period === period);
    return row ? Number(row.poem_share) * 100 : 0;
  }));
  drawChart("trendHeatmap", [{
    type: "heatmap",
    z: heatValues,
    x: DATA.periods,
    y: heatImages,
    colorscale: [[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]],
    hovertemplate: "%{y}<br>%{x}：%{z:.1f}%<extra></extra>",
    colorbar: { title: "覆盖率 %", thickness: 10 },
  }], baseLayout("Top 16 意象的时期覆盖率", { showlegend: false }));
}

function initAiControls() {
  const select = document.getElementById("similarPoetSelect");
  [...DATA.poets].sort((a, b) => b.poem_count - a.poem_count).forEach((poet) => {
    select.insertAdjacentHTML("beforeend", `<option value="${escapeHtml(poet.author)}">${escapeHtml(poet.author)}</option>`);
  });
  select.addEventListener("change", renderAi);
  document.getElementById("wordTopN").addEventListener("input", (event) => {
    state.wordTopN = Number(event.target.value);
    document.getElementById("wordTopNValue").textContent = state.wordTopN;
    renderWordFrequency();
  });
  document.querySelectorAll("#wordMode button").forEach((button) => {
    button.addEventListener("click", () => {
      state.wordMode = button.dataset.mode;
      document.querySelectorAll("#wordMode button").forEach((item) => item.classList.toggle("active", item === button));
      renderWordFrequency();
    });
  });
}

function renderAi() {
  renderWordFrequency();
  renderMetricStrip("aiMetrics", [
    [fmt(DATA.poets.length), "聚类诗人"],
    [fmt(DATA.clusters.length), "风格聚类"],
    ["TF-IDF", "文本向量化"],
    ["K-Means", "无监督聚类"],
  ]);
  const clusterIds = [...new Set(DATA.poets.map((poet) => poet.cluster_id))].sort((a, b) => a - b);
  const scatterTraces = clusterIds.map((clusterId, index) => {
    const poets = DATA.poets.filter((poet) => poet.cluster_id === clusterId);
    return {
      type: "scatter",
      mode: "markers+text",
      x: poets.map((poet) => poet.pca_x),
      y: poets.map((poet) => poet.pca_y),
      text: poets.map((poet) => poet.author),
      textposition: "top center",
      textfont: { size: 11 },
      marker: { size: 15, color: POET_COLORS[index % POET_COLORS.length], line: { color: PAPER, width: 1 } },
      name: poets[0]?.cluster_label || `聚类 ${clusterId + 1}`,
      customdata: poets.map((poet) => [poet.top_images.join(" / "), poet.keywords.join(" / "), poet.poem_count]),
      hovertemplate: "<b>%{text}</b><br>作品 %{customdata[2]} 首<br>高频意象：%{customdata[0]}<br>文本特征：%{customdata[1]}<extra></extra>",
    };
  });
  drawChart("clusterChart", scatterTraces, baseLayout("诗人文本特征 PCA 投影", { xaxis: { title: "主成分 1", gridcolor: "rgba(31,29,26,.07)" }, yaxis: { title: "主成分 2", gridcolor: "rgba(31,29,26,.07)" }, legend: { orientation: "h", y: -0.18, x: 0 }, margin: { l: 54, r: 24, t: 32, b: 85 } }));
  document.getElementById("clusterCards").innerHTML = DATA.clusters.map((cluster) => `
    <article class="cluster-card">
      <strong>${escapeHtml(cluster.cluster_label)}</strong>
      <span>${escapeHtml(cluster.poets)}<br>意象：${escapeHtml(cluster.top_images)}</span>
    </article>`).join("");

  const select = document.getElementById("similarPoetSelect");
  const selected = select.value || DATA.poets[0].author;
  const authors = DATA.similarity.authors;
  const rowIndex = authors.indexOf(selected);
  const scoreRows = authors
    .map((author, index) => ({ author, score: DATA.similarity.matrix[rowIndex]?.[index] || 0 }))
    .filter((item) => item.author !== selected)
    .sort((a, b) => b.score - a.score)
    .slice(0, 6);
  drawChart("similarChart", [{
    type: "bar",
    orientation: "h",
    x: scoreRows.map((item) => item.score),
    y: scoreRows.map((item) => item.author),
    marker: { color: "rgba(100,112,92,.78)" },
    hovertemplate: "%{y}<br>相似度 %{x:.3f}<extra></extra>",
  }], baseLayout(`${selected} 的近邻诗人`, { showlegend: false, xaxis: { range: [0, 1], gridcolor: "rgba(31,29,26,.07)" }, yaxis: { autorange: "reversed" } }));
  drawChart("similarityHeatmap", [{
    type: "heatmap",
    z: DATA.similarity.matrix,
    x: authors,
    y: authors,
    colorscale: [[0, "#f4eddd"], [1, MOSS]],
    zmin: 0,
    zmax: 1,
    hovertemplate: "%{y} × %{x}<br>%{z:.3f}<extra></extra>",
    colorbar: { thickness: 10 },
  }], baseLayout("", { showlegend: false, margin: { l: 70, r: 20, t: 20, b: 60 } }));

  const detail = DATA.poets.find((poet) => poet.author === selected);
  document.getElementById("poetDetail").innerHTML = `
    <div class="section-heading"><span>文本特征与代表意象</span><small>FEATURES</small></div>
    <div class="poet-detail-title">${escapeHtml(detail.author)}</div>
    <div class="poet-detail-meta">${detail.poem_count} 首作品 · 平均 ${detail.avg_length.toFixed(1)} 字 · ${escapeHtml(detail.cluster_label)}</div>
    <div class="detail-section"><h4>高频意象</h4><div>${detail.top_images.map((name) => `<span class="image-chip">${escapeHtml(name)}</span>`).join("")}</div></div>
    <div class="detail-section"><h4>字符 TF-IDF 特征</h4><div>${detail.keywords.map((name) => `<span class="image-chip">${escapeHtml(name)}</span>`).join("")}</div></div>`;
}

function renderWordCloudElement(elementId, items) {
  const target = document.getElementById(elementId);
  if (!target) return;
  const palette = [CINNABAR, MOSS, GOLD, BLUE, INK_SOFT, "#7d4337", "#4f6652"];
  const maximum = Math.max(...items.map((item) => item.count), 1);
  target.innerHTML = items.map((item, index) => {
    const ratio = Math.sqrt(item.count / maximum);
    const size = Math.max(13, Math.min(68, 12 + ratio * 56));
    const color = palette[index % palette.length];
    const rotate = index % 10 === 0 ? -4 : index % 13 === 0 ? 3 : 0;
    return `<span style="font-size:${size}px;color:${color};transform:rotate(${rotate}deg);opacity:${0.66 + (index % 4) * 0.09}" title="${escapeHtml(item.name)}：${item.count} 次">${escapeHtml(item.name)}</span>`;
  }).join("");
}

function renderWordFrequency() {
  const poems = filteredPoems();
  const counts = new Map();
  for (const poem of poems) {
    for (const word of poem.words || []) {
      const current = counts.get(word.name) || { name: word.name, count: 0, poems: 0 };
      current.count += word.count;
      current.poems += 1;
      counts.set(word.name, current);
    }
  }
  let rows = [...counts.values()];
  if (!rows.length) {
    document.getElementById("wordFrequencyChart").innerHTML = "";
    document.getElementById("wordFrequencyCloud").innerHTML = `<p class="note">当前筛选范围没有可统计的词频。</p>`;
    document.getElementById("wordFrequencyTable").innerHTML = "";
    return;
  }
  const totalChars = poems.reduce((sum, poem) => sum + poem.char_count, 0) || 1;
  rows = rows.map((item) => ({
    ...item,
    value: state.wordMode === "per1000" ? (item.count / totalChars) * 1000 : item.count,
  }));
  rows.sort((a, b) => b.value - a.value || b.poems - a.poems);
  const top = rows.slice(0, state.wordTopN);
  const xTitle = state.wordMode === "per1000" ? "每千字出现次数" : "出现次数";
  drawChart("wordFrequencyChart", [{
    type: "bar",
    orientation: "h",
    x: [...top].reverse().map((item) => item.value),
    y: [...top].reverse().map((item) => item.name),
    marker: { color: "rgba(100,112,92,.82)", line: { color: MOSS, width: 0.4 } },
    customdata: [...top].reverse().map((item) => [item.count, item.poems]),
    hovertemplate: `%{y}<br>%{x:.2f} ${xTitle}<br>总次数 %{customdata[0]}<br>覆盖 %{customdata[1]} 首<extra></extra>`,
  }], baseLayout(`高频词 Top ${state.wordTopN}`, {
    showlegend: false,
    xaxis: { title: xTitle, gridcolor: "rgba(31,29,26,.07)" },
    margin: { l: 78, r: 24, t: 50, b: 55 },
  }));
  renderWordCloudElement("wordFrequencyCloud", top.slice(0, 30));
  document.getElementById("wordFrequencyTable").innerHTML = `
    <table><thead><tr><th>排名</th><th>词语</th><th>出现次数</th><th>覆盖作品</th><th>统计值</th></tr></thead>
    <tbody>${top.map((item, index) => `<tr><td>${index + 1}</td><td>${escapeHtml(item.name)}</td><td>${item.count}</td><td>${item.poems}</td><td>${item.value.toFixed(2)}</td></tr>`).join("")}</tbody></table>`;
}

function initSearch() {  document.getElementById("searchInput").addEventListener("input", (event) => {
    state.searchQuery = event.target.value.trim();
    state.selectedPoemId = null;
    renderSearch();
  });
}

function poemImageText(poem) {
  return poem.images.map((image) => image.name).join(" / ");
}

function renderSearch() {
  const base = filteredPoems();
  const query = state.searchQuery.toLowerCase();
  let results;
  if (query) {
    results = base.map((poem) => {
      const title = poem.title.toLowerCase().includes(query);
      const author = poem.author.toLowerCase().includes(query);
      const content = poem.content.toLowerCase().includes(query);
      const images = poemImageText(poem).toLowerCase().includes(query);
      const score = (title ? 4 : 0) + (author ? 3 : 0) + (images ? 3 : 0) + (content ? 1 : 0);
      return { poem, score };
    }).filter((item) => item.score > 0).sort((a, b) => b.score - a.score || b.poem.char_count - a.poem.char_count).map((item) => item.poem);
  } else {
    results = [...base].sort((a, b) => a.author.localeCompare(b.author, "zh-Hans-CN") || a.title.localeCompare(b.title, "zh-Hans-CN"));
  }
  document.getElementById("searchCount").textContent = `共找到 ${fmt(results.length)} 首诗词。搜索范围包含诗题、作者、正文与已识别意象。`;
  const list = document.getElementById("searchResults");
  if (!results.length) {
    list.innerHTML = `<p class="note">当前筛选范围内没有匹配作品，请减少筛选条件或更换关键词。</p>`;
    document.getElementById("poemDetail").innerHTML = `<p class="note">请选择一首作品查看详情。</p>`;
    document.getElementById("nearbyPoems").innerHTML = "";
    return;
  }
  if (!state.selectedPoemId || !results.some((poem) => poem.poem_id === state.selectedPoemId)) {
    state.selectedPoemId = results[0].poem_id;
  }
  list.innerHTML = results.slice(0, 150).map((poem) => `
    <button class="result-item ${poem.poem_id === state.selectedPoemId ? "active" : ""}" data-poem-id="${escapeHtml(poem.poem_id)}">
      <strong>${escapeHtml(poem.title)}</strong>
      <span>${escapeHtml(poem.author)} · ${escapeHtml(poem.period)} · ${escapeHtml(poem.theme)} · ${poem.char_count} 字</span>
    </button>`).join("");
  list.querySelectorAll("button[data-poem-id]").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedPoemId = button.dataset.poemId;
      renderSearch();
    });
  });

  const poem = results.find((item) => item.poem_id === state.selectedPoemId);
  const images = poem.images.map((image) => `<span class="image-chip">${escapeHtml(image.name)} × ${image.count}</span>`).join("");
  document.getElementById("poemDetail").innerHTML = `
    <div class="poem-title">${escapeHtml(poem.title)}</div>
    <div class="poem-meta">${escapeHtml(poem.author)} · ${escapeHtml(poem.period)} · ${escapeHtml(poem.theme)} · ${poem.char_count} 字</div>
    <div class="poem-body">${highlightPoem(poem)}</div>
    <div class="image-list">${images || '<span class="note">未识别到词典中的意象</span>'}</div>`;

  const poemMap = new Map(DATA.poems.map((item) => [item.poem_id, item]));
  const nearby = (DATA.poem_neighbors[poem.poem_id] || []).map((item) => ({ ...item, poem: poemMap.get(item.poem_id) })).filter((item) => item.poem);
  document.getElementById("nearbyPoems").innerHTML = nearby.map((item) => `
    <button class="nearby-card result-item" data-poem-id="${escapeHtml(item.poem.poem_id)}">
      <strong>${escapeHtml(item.poem.title)}</strong>
      <span>${escapeHtml(item.poem.author)} · ${escapeHtml(item.poem.theme)} · 相似度 ${Number(item.score).toFixed(2)}</span>
    </button>`).join("");
  document.querySelectorAll("#nearbyPoems button[data-poem-id]").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedPoemId = button.dataset.poemId;
      renderSearch();
      document.querySelector(".poem-detail-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
}

function highlightPoem(poem) {
  const found = new Set(poem.images.map((image) => image.name));
  const aliases = [];
  for (const item of DATA.images) {
    if (!found.has(item.name)) continue;
    for (const alias of item.aliases || [item.name]) {
      if (poem.content.includes(alias)) aliases.push([alias, item.name]);
    }
  }
  const unique = [...new Map(aliases.map((item) => [item[0], item])).values()].sort((a, b) => b[0].length - a[0].length);
  let text = escapeHtml(poem.content);
  const placeholders = new Map();
  unique.forEach(([alias, canonical], index) => {
    const token = `__IMG_${index}__`;
    placeholders.set(token, `<mark title="${escapeHtml(canonical)}">${escapeHtml(alias)}</mark>`);
    text = text.split(escapeHtml(alias)).join(token);
  });
  for (const [token, replacement] of placeholders.entries()) text = text.split(token).join(replacement);
  return text.replace(/\n/g, "<br>");
}