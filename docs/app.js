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
  filters: { dynasty: "唐", period: "全部", author: "全部", theme: "全部" },
  comparePoets: [],
  compareTopN: 10,
  compareMeasure: "count",
  networkCategories: new Set(),
  networkLimit: 24,
  networkWeight: 4,
  networkView: "network",
  selectedNetworkImage: null,
  trendImages: [],
  wordTopN: 20,
  wordMode: "count",
  wordPageMeasure: "poem",
  wordPageImageOnly: true,
  wordPageSortDesc: true,
  wordPageTopN: 20,
  wordPageQuery: "",
  wordPageScope: "current",
  wordPageScopeValue: null,
  selectedWord: null,
  wordTrendMeasure: "coverage",
  wordTrendWords: [],
  wordCompareTopN: 12,
  wordComparePoets: [],
  overviewAuthor: null,
  selectedPoemId: null,
  searchQuery: "",
  searchLimit: 30,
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
    initWordPage();
    const hashPage = location.hash.replace("#", "");
    if (["overview", "words", "network", "compare", "ai", "search"].includes(hashPage)) {
      state.page = hashPage;
    }
    syncNav();
    renderPage();
    document.getElementById("loading").classList.add("hidden");
    window.addEventListener("hashchange", () => {
      const page = location.hash.replace("#", "");
      if (["overview", "words", "network", "compare", "ai", "search"].includes(page) && page !== state.page) {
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
      title: title ? { text: title, x: 0.01, xanchor: "left", font: { size: 18, family: CHART_FONT } } : undefined,
      autosize: true,
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: CHART_FONT, color: INK, size: 13.5 },
      margin: { l: 54, r: 24, t: title ? 48 : 24, b: 45 },
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.08, font: { size: 12 }, bgcolor: "rgba(0,0,0,0)" },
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
  if (element.querySelector(".empty-state")) element.innerHTML = "";
  return Plotly.react(element, traces, layout, PLOT_CONFIG);
}

const computeCache = new Map();

function cacheValue(key, factory) {
  if (computeCache.has(key)) return computeCache.get(key);
  const value = factory();
  computeCache.set(key, value);
  return value;
}

function showEmptyState(elementId, message) {
  const element = document.getElementById(elementId);
  if (!element) return;
  if (window.Plotly) Plotly.purge(element);
  element.innerHTML = `<div class="empty-state">${escapeHtml(message)}</div>`;
}

function downloadCsv(filename, rows) {
  if (!rows || !rows.length) return;
  const headers = Object.keys(rows[0]);
  const escapeCsv = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
  const csv = [headers.map(escapeCsv).join(","), ...rows.map((row) => headers.map((header) => escapeCsv(row[header])).join(","))].join("\r\n");
  const blob = new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

function updateFilterStatus(poems) {
  const labels = { dynasty: "朝代", period: "时期", author: "诗人", theme: "题材" };
  const chips = Object.entries(state.filters)
    .filter(([, value]) => value !== "全部")
    .map(([key, value]) => `<span class="filter-chip">${labels[key]}：${escapeHtml(value)}</span>`);
  const target = document.getElementById("filterStatus");
  target.innerHTML = `${chips.join("") || '<span class="filter-chip">当前筛选：全部作品</span>'}<span class="filter-count">命中 ${fmt(poems.length)} 首</span>`;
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
  state.filters.dynasty = document.getElementById("filterDynasty").value;
  ["filterDynasty", "filterPeriod", "filterAuthor", "filterTheme"].forEach((id) => {
    document.getElementById(id).addEventListener("change", (event) => {
      const key = id.replace("filter", "").toLowerCase();
      state.filters[key] = event.target.value;
      state.overviewAuthor = null;
      state.selectedNetworkImage = null;
      renderPage();
    });
  });
  document.getElementById("clearFilters").addEventListener("click", () => {
    state.filters = { dynasty: "全部", period: "全部", author: "全部", theme: "全部" };
    document.getElementById("filterDynasty").value = "全部";
    document.getElementById("filterPeriod").value = "全部";
    document.getElementById("filterAuthor").value = "全部";
    document.getElementById("filterTheme").value = "全部";
    state.overviewAuthor = null;
    state.selectedPoemId = null;
    state.selectedNetworkImage = null;
    state.searchQuery = "";
    state.searchLimit = 30;
    document.getElementById("searchInput").value = "";
    renderPage();
  });
  document.getElementById("exportFiltered").addEventListener("click", () => downloadCsv("filtered_poems.csv", filteredPoems()));
  state.comparePoets = [...DATA.poets]
    .sort((a, b) => b.poem_count - a.poem_count)
    .slice(0, 3)
    .map((item) => item.author);
  updateFilterStatus(filteredPoems());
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
  updateFilterStatus(filteredPoems());
  if (state.page === "overview") renderOverview();
  if (state.page === "compare") renderCompare();
  if (state.page === "network") renderNetwork();
  if (state.page === "words") renderWordPage();
  if (state.page === "ai") renderAi();
  if (state.page === "search") renderSearch();
}

function filteredPoems(ignoreAuthor = false) {
  return DATA.poems.filter((poem) => {
    if (state.filters.dynasty !== "全部" && poem.dynasty !== state.filters.dynasty) return false;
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
  if (!poems.length) {
    showEmptyState("overviewPeriod", "当前筛选没有匹配作品，请调整筛选条件或清除全部筛选。");
    showEmptyState("overviewTheme", "当前筛选没有匹配作品。");
    showEmptyState("overviewImages", "当前筛选没有匹配作品。");
    showEmptyState("overviewTreemap", "当前筛选没有匹配作品。");
    document.getElementById("overviewMetrics").innerHTML = "";
    document.getElementById("overviewInsights").innerHTML = "";
    document.getElementById("wordCloud").innerHTML = "";
    document.getElementById("overviewPoemTable").innerHTML = "";
    return;
  }
  const images = sortedImageCounts(poems);
  renderMetricStrip("overviewMetrics", [
    [fmt(poems.length), "诗词作品"],
    [fmt(new Set(poems.map((poem) => poem.author)).size), "代表诗人"],
    [fmt(images.length), "识别意象"],
    [fmt(images.reduce((sum, item) => sum + item.count, 0)), "意象出现"],
  ]);
  if (poems.length < 5) {
    ["overviewPeriod", "overviewTheme", "overviewImages", "overviewTreemap"].forEach((id) => showEmptyState(id, "当前筛选样本少于 5 首，暂不生成稳定图表。请扩大筛选范围。"));
    document.getElementById("overviewInsights").innerHTML = `<div class="empty-state">当前筛选样本少于 5 首，暂不生成自动洞察。</div>`;
    document.getElementById("wordCloud").innerHTML = "";
    renderPoemTable(document.getElementById("overviewPoemTable"), poems, 8);
    return;
  }
  if (!images.length) {
    ["overviewImages", "overviewTreemap"].forEach((id) => showEmptyState(id, "当前作品未识别到词典意象。"));
    document.getElementById("wordCloud").innerHTML = "";
  } else {
    const topImages = images.slice(0, 20).reverse();
    drawChart("overviewImages", [{
      type: "bar",
      orientation: "h",
      x: topImages.map((item) => item.count),
      y: topImages.map((item) => item.name),
      marker: { color: topImages.map((item) => categoryColor(imageMeta(item.name).category)) },
      customdata: topImages.map((item) => [imageMeta(item.name).category, item.poems]),
      hovertemplate: "%{y}<br>出现 %{x} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[0]}<extra></extra>",
    }], baseLayout("", { showlegend: false }));
    renderWordCloudElement("wordCloud", images.slice(0, 45));
    const treeData = images.slice(0, 40);
    drawChart("overviewTreemap", [{
      type: "treemap",
      labels: treeData.map((item) => item.name),
      parents: treeData.map(() => ""),
      values: treeData.map((item) => item.count),
      marker: { colors: treeData.map((item) => categoryColor(imageMeta(item.name).category)) },
      customdata: treeData.map((item) => [imageMeta(item.name).category, item.poems]),
      textinfo: "label+value",
      hovertemplate: "%{label}<br>出现 %{value} 次<br>覆盖 %{customdata[1]} 首<br>%{customdata[0]}<extra></extra>",
    }], baseLayout("", { showlegend: false, margin: { l: 10, r: 10, t: 15, b: 10 } }));
  }

  const periodCounts = DATA.periods.map((period) => poems.filter((poem) => poem.period === period).length);
  drawChart("overviewPeriod", [{
    type: "pie",
    hole: 0.64,
    labels: DATA.periods,
    values: periodCounts,
    marker: { colors: [MOSS, GOLD, CINNABAR, BLUE], line: { color: PAPER, width: 2 } },
    textinfo: "label+percent",
    hovertemplate: "%{label}<br>%{value} 首<extra></extra>",
  }], baseLayout("", { showlegend: false, annotations: [{ text: `<b>${poems.length}</b><br><span style="font-size:11px">首</span>`, showarrow: false, font: { size: 20 } }] }));

  const themeCounts = DATA.themes.map((theme) => ({ theme, count: poems.filter((poem) => poem.theme === theme).length })).sort((a, b) => a.count - b.count);
  drawChart("overviewTheme", [{
    type: "bar",
    orientation: "h",
    x: themeCounts.map((item) => item.count),
    y: themeCounts.map((item) => item.theme),
    marker: { color: MOSS },
    text: themeCounts.map((item) => `${item.count} 首 · ${((item.count / poems.length) * 100).toFixed(1)}%`),
    textposition: "outside",
    cliponaxis: false,
    customdata: themeCounts.map((item) => (item.count / poems.length) * 100),
    hovertemplate: "%{y}<br>%{x} 首 · %{customdata:.1f}%<extra></extra>",
  }], baseLayout("作品题材分布", { showlegend: false, xaxis: { range: [0, Math.max(...themeCounts.map((item) => item.count)) * 1.25] } }));

  const pairCounter = new Map();
  for (const poem of poems) {
    const names = [...new Set(poem.images.map((image) => image.name))].sort();
    for (let first = 0; first < names.length; first += 1) {
      for (let second = first + 1; second < names.length; second += 1) {
        const key = `${names[first]}\u0000${names[second]}`;
        pairCounter.set(key, (pairCounter.get(key) || 0) + 1);
      }
    }
  }
  const topPair = [...pairCounter.entries()].sort((a, b) => b[1] - a[1])[0];
  const topImage = images[0];
  const topTheme = [...themeCounts].sort((a, b) => b.count - a.count)[0];
  const insightItems = [
    ["最高频意象", topImage ? `${topImage.name}出现 ${topImage.count} 次，覆盖 ${topImage.poems} 首作品。` : "当前范围没有识别到意象。"],
    ["最常见意象组合", topPair ? `${topPair[0].split("\u0000").join(" — ")} 共现 ${topPair[1]} 首。` : "当前范围没有稳定共现组合。"],
    ["主导题材", `${topTheme.theme}占当前作品的 ${((topTheme.count / poems.length) * 100).toFixed(1)}%。`],
  ];
  document.getElementById("overviewInsights").innerHTML = insightItems.map(([title, text]) => `<div class="insight-card"><strong>${escapeHtml(title)}</strong><span>${escapeHtml(text)}</span></div>`).join("");

  const poetCounts = [...new Set(poems.map((poem) => poem.author))]
    .map((author) => ({ author, count: poems.filter((poem) => poem.author === author).length }))
    .sort((a, b) => b.count - a.count);
  if (state.overviewAuthor && !poetCounts.some((item) => item.author === state.overviewAuthor)) state.overviewAuthor = null;
  const poetChart = document.getElementById("overviewPoets");
  Plotly.react(poetChart, [{
    type: "bar",
    orientation: "h",
    x: poetCounts.map((item) => item.count),
    y: poetCounts.map((item) => item.author),
    marker: {
      color: poetCounts.map((item) => item.author === state.overviewAuthor ? CINNABAR : "rgba(158,52,40,.30)"),
      line: { color: CINNABAR, width: 0.5 },
    },
    customdata: poetCounts.map((item) => item.author),
    hovertemplate: "%{y}<br>%{x} 首<extra></extra>",
  }], baseLayout("", { showlegend: false, yaxis: { autorange: "reversed", gridcolor: "rgba(31,29,26,.05)" } }), PLOT_CONFIG).then(() => {
    poetChart.removeAllListeners?.("plotly_click");
    poetChart.on("plotly_click", (event) => {
      state.overviewAuthor = event.points[0].y;
      renderOverview();
    });
  });
  const tablePoems = state.overviewAuthor ? poems.filter((poem) => poem.author === state.overviewAuthor) : poems;
  renderPoemTable(document.getElementById("overviewPoemTable"), tablePoems, state.overviewAuthor ? 10 : 8);
  document.getElementById("exportOverviewPoems").onclick = () => downloadCsv("filtered_poems.csv", poems);
}
function renderCompareChips() {
  const available = new Set(filteredPoems().map((poem) => poem.author));
  const wrapper = document.getElementById("comparePoetChips");
  const poets = [...DATA.poets].sort((a, b) => a.author.localeCompare(b.author, "zh-Hans-CN"));
  wrapper.innerHTML = poets.map((item) => {
    const active = state.comparePoets.includes(item.author);
    const disabled = !active && (!available.has(item.author) || state.comparePoets.length >= 3);
    return `<button class="poet-chip ${active ? "active" : ""}" data-author="${escapeHtml(item.author)}" ${disabled ? "disabled" : ""}>${escapeHtml(item.author)}</button>`;
  }).join("");
  wrapper.querySelectorAll("button[data-author]").forEach((button) => {
    button.addEventListener("click", () => {
      const author = button.dataset.author;
      if (state.comparePoets.includes(author)) {
        if (state.comparePoets.length <= 2) return;
        state.comparePoets = state.comparePoets.filter((name) => name !== author);
      } else if (state.comparePoets.length < 3) {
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
  const poems = filteredPoems();
  const available = [...new Set(poems.map((poem) => poem.author))];
  if (available.length < 2) {
    document.getElementById("comparePoetChips").innerHTML = "";
    ["compareChart", "compareRadar", "compareHeatmap"].forEach((id) => showEmptyState(id, `当前筛选仅剩 ${available.length} 位诗人，至少需要 2 位才能比较。请清除诗人筛选或扩大范围。`));
    document.getElementById("compareSummary").innerHTML = "";
    document.getElementById("compareCommon").innerHTML = "";
    return;
  }
  state.comparePoets = state.comparePoets.filter((author) => available.includes(author));
  if (state.comparePoets.length < 2) {
    state.comparePoets = available
      .sort((a, b) => poems.filter((poem) => poem.author === b).length - poems.filter((poem) => poem.author === a).length)
      .slice(0, 3);
  }
  state.comparePoets = state.comparePoets.slice(0, 3);
  renderCompareChips();
  const selected = state.comparePoets;
  const subset = poems.filter((poem) => selected.includes(poem.author));
  const stats = poetImageStats(subset);
  const valueKey = state.compareMeasure === "count" ? "count" : "poems";
  const unionScores = new Map();
  for (const poet of selected) {
    for (const [image, values] of (stats.get(poet) || new Map()).entries()) unionScores.set(image, (unionScores.get(image) || 0) + values[valueKey]);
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
    polar: { bgcolor: "rgba(0,0,0,0)", radialaxis: { gridcolor: "rgba(31,29,26,.12)", tickfont: { size: 10 } }, angularaxis: { gridcolor: "rgba(31,29,26,.12)" } },
  }));

  const imageNames = DATA.images.map((item) => item.name);
  const vectors = selected.map((poet) => {
    const imageMap = stats.get(poet) || new Map();
    return imageNames.map((name) => imageMap.get(name)?.count || 0);
  });
  const cacheKey = `cosine:${poems.map((poem) => poem.poem_id).join(",")}:${selected.join(",")}`;
  const cosineMatrix = cacheValue(cacheKey, () => vectors.map((first) => vectors.map((second) => {
    const dot = first.reduce((sum, value, index) => sum + value * second[index], 0);
    const normA = Math.sqrt(first.reduce((sum, value) => sum + value * value, 0));
    const normB = Math.sqrt(second.reduce((sum, value) => sum + value * value, 0));
    return normA && normB ? dot / (normA * normB) : 0;
  })));
  const zValues = cosineMatrix.map((row, rowIndex) => row.map((value, columnIndex) => columnIndex < rowIndex ? value : null));
  const texts = cosineMatrix.map((row, rowIndex) => row.map((value, columnIndex) => columnIndex < rowIndex ? `${Math.round(value * 100)}%` : ""));
  drawChart("compareHeatmap", [{
    type: "heatmap",
    z: zValues,
    x: selected,
    y: selected,
    colorscale: [[0, "#eee4d2"], [1, CINNABAR]],
    zmin: 0,
    zmax: 1,
    text: texts,
    texttemplate: "%{text}",
    hovertemplate: "%{y} × %{x}<br>余弦相似度 %{z:.3f}<extra></extra>",
    colorbar: { thickness: 10, title: "相似度" },
  }], baseLayout("仅显示下三角", { showlegend: false }));

  const topSets = new Map(selected.map((poet) => {
    const imageMap = stats.get(poet) || new Map();
    return [poet, new Set([...imageMap.entries()].sort((a, b) => b[1][valueKey] - a[1][valueKey]).slice(0, state.compareTopN).map(([name]) => name))];
  }));
  const common = [...topSets.get(selected[0])].filter((image) => selected.slice(1).every((poet) => topSets.get(poet).has(image)));
  const pairLines = [];
  for (let first = 0; first < selected.length; first += 1) {
    for (let second = first + 1; second < selected.length; second += 1) {
      const shared = [...topSets.get(selected[first])].filter((image) => topSets.get(selected[second]).has(image));
      pairLines.push(`${selected[first]} × ${selected[second]}：${shared.length ? shared.join(" / ") : "无共同 Top 意象"}`);
    }
  }
  document.getElementById("compareCommon").innerHTML = `<strong>共同高频意象</strong><br>${common.length ? common.map((name) => `<span class="image-chip">${escapeHtml(name)}</span>`).join("") : "当前范围内没有共同 Top 意象"}<br><br>${pairLines.map(escapeHtml).join("<br>")}`;

  const summaryRows = selected.map((poet) => {
    const poetPoems = subset.filter((poem) => poem.author === poet);
    const themeCounts = {};
    poetPoems.forEach((poem) => { themeCounts[poem.theme] = (themeCounts[poem.theme] || 0) + 1; });
    const topTheme = Object.entries(themeCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || "—";
    return { 诗人: poet, 作品: poetPoems.length, 平均字数: poetPoems.length ? (poetPoems.reduce((sum, poem) => sum + poem.char_count, 0) / poetPoems.length).toFixed(1) : "0.0", 主导题材: topTheme, 高频意象: [...topSets.get(poet)].join(" / ") };
  });
  document.getElementById("compareSummary").innerHTML = `<table><thead><tr><th>诗人</th><th>作品</th><th>平均字数</th><th>主导题材</th><th>高频意象</th></tr></thead><tbody>${summaryRows.map((row) => `<tr><td>${escapeHtml(row["诗人"])}</td><td>${row["作品"]}</td><td>${row["平均字数"]}</td><td>${escapeHtml(row["主导题材"])}</td><td>${escapeHtml(row["高频意象"])}</td></tr>`).join("")}</tbody></table>`;
  document.getElementById("exportCompare").onclick = () => downloadCsv("poet_comparison.csv", summaryRows);
  document.getElementById("exportCosine").onclick = () => downloadCsv("poet_image_cosine_similarity.csv", selected.map((poet, index) => ({ 诗人: poet, ...Object.fromEntries(selected.map((other, column) => [other, cosineMatrix[index][column].toFixed(4)])) })));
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
  document.querySelectorAll("#networkViewMode button").forEach((button) => {
    button.addEventListener("click", () => {
      state.networkView = button.dataset.view;
      document.querySelectorAll("#networkViewMode button").forEach((item) => item.classList.toggle("active", item === button));
      renderNetwork();
    });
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

function filteredTrends(poems) {
  const periodPoems = Object.fromEntries(DATA.periods.map((period) => [period, poems.filter((poem) => poem.period === period).length]));
  const rows = [];
  const imageNames = [...new Set(poems.flatMap((poem) => poem.images.map((image) => image.name)))];
  for (const image of imageNames) {
    for (const period of DATA.periods) {
      const matching = poems.filter((poem) => poem.period === period && poem.images.some((item) => item.name === image));
      rows.push({ period, image_name: image, poem_count: matching.length, total_count: matching.reduce((sum, poem) => sum + (poem.images.find((item) => item.name === image)?.count || 0), 0), period_poems: periodPoems[period], poem_share: periodPoems[period] ? matching.length / periodPoems[period] : 0 });
    }
  }
  return rows;
}

function renderNetwork() {
  const poems = filteredPoems();
  if (poems.length < 5) {
    ["networkGraph", "networkCentral", "networkPairs", "trendChart", "trendHeatmap"].forEach((id) => showEmptyState(id, `当前筛选仅有 ${poems.length} 首作品，样本不足，暂不生成意象网络。请扩大筛选范围。`));
    document.getElementById("networkNodeDetail").innerHTML = "";
    return;
  }
  const images = sortedImageCounts(poems);
  const metadata = new Map(DATA.images.map((item) => [item.name, item]));
  const eligible = images.filter((item) => state.networkCategories.has(metadata.get(item.name)?.category || "自然")).slice(0, state.networkLimit);
  if (eligible.length < 2) {
    showEmptyState("networkGraph", "当前筛选和类别组合下没有足够的意象节点。");
    return;
  }
  const topNames = new Set(eligible.map((item) => item.name));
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
  const staticPositions = new Map(DATA.network.nodes.map((node) => [node.name, node]));
  const cacheKey = `network:${poems.map((poem) => poem.poem_id).join(",")}:${[...state.networkCategories].sort().join(",")}:${state.networkLimit}:${state.networkWeight}`;
  const networkData = cacheValue(cacheKey, () => {
    const nodes = eligible.map((item, index) => {
      const staticNode = staticPositions.get(item.name);
      const angle = (index / eligible.length) * Math.PI * 2;
      return { ...item, category: metadata.get(item.name)?.category || "自然", x: staticNode?.x ?? Math.cos(angle), y: staticNode?.y ?? Math.sin(angle) };
    });
    const edges = [...pairCounts.entries()].filter(([, weight]) => weight >= state.networkWeight).map(([key, weight]) => {
      const [source, target] = key.split("\u0000");
      return { source, target, weight };
    });
    return { nodes, edges };
  });
  const { nodes, edges } = networkData;
  if (state.networkView === "matrix") {
    const matrixNames = nodes.slice(0, 15).map((node) => node.name);
    const matrix = matrixNames.map(() => matrixNames.map(() => 0));
    const index = Object.fromEntries(matrixNames.map((name, position) => [name, position]));
    for (const edge of edges) {
      if (edge.source in index && edge.target in index) {
        matrix[index[edge.source]][index[edge.target]] = edge.weight;
        matrix[index[edge.target]][index[edge.source]] = edge.weight;
      }
    }
    drawChart("networkGraph", [{
      type: "heatmap", z: matrix, x: matrixNames, y: matrixNames,
      colorscale: [[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]],
      hovertemplate: "%{y} × %{x}<br>共现 %{z} 首<extra></extra>",
      colorbar: { title: "共现作品", thickness: 10 },
    }], baseLayout("意象共现矩阵", { showlegend: false }));
  } else {
    const position = Object.fromEntries(nodes.map((node) => [node.name, node]));
    const fig = [];
    const groups = [
      edges.filter((edge) => edge.weight < 8),
      edges.filter((edge) => edge.weight >= 8 && edge.weight < 15),
      edges.filter((edge) => edge.weight >= 15),
    ];
    const styles = [[1, 0.24], [1.8, 0.44], [2.8, 0.72]];
    groups.forEach((group, groupIndex) => {
      if (!group.length) return;
      const xValues = [];
      const yValues = [];
      for (const edge of group) {
        const a = position[edge.source];
        const b = position[edge.target];
        if (!a || !b) continue;
        xValues.push(a.x, b.x, null);
        yValues.push(a.y, b.y, null);
      }
      fig.push({ type: "scatter", mode: "lines", x: xValues, y: yValues, line: { width: styles[groupIndex][0], color: `rgba(111,103,91,${styles[groupIndex][1]})` }, hoverinfo: "skip", showlegend: false });
    });
    const topLabels = new Set(nodes.slice(0, 14).map((node) => node.name));
    fig.push({
      type: "scatter",
      mode: "markers+text",
      x: nodes.map((node) => node.x),
      y: nodes.map((node) => node.y),
      text: nodes.map((node) => topLabels.has(node.name) ? node.name : ""),
      textposition: "top center",
      textfont: { size: 11, color: INK },
      marker: { size: nodes.map((node) => 12 + Math.sqrt(node.poems) * 7.2), color: nodes.map((node) => categoryColor(node.category)), line: { color: "rgba(255,250,240,.92)", width: 1.2 }, opacity: 0.92 },
      hovertext: nodes.map((node) => `<b>${escapeHtml(node.name)}</b><br>出现 ${node.count} 次<br>覆盖 ${node.poems} 首<br>${escapeHtml(node.category)}`),
      hovertemplate: "%{hovertext}<extra></extra>",
      customdata: nodes.map((node) => node.name),
      showlegend: false,
    });
    drawChart("networkGraph", fig, baseLayout(`意象共现网络 · ${nodes.length} 个节点 / ${edges.length} 条边`, { xaxis: { visible: false }, yaxis: { visible: false }, hovermode: "closest", showlegend: false }));
    const chart = document.getElementById("networkGraph");
    chart.removeAllListeners?.("plotly_click");
    chart.on("plotly_click", (event) => {
      const clicked = event.points[0]?.customdata;
      state.selectedNetworkImage = clicked || null;
      renderNetworkDetail(nodes, edges, pairCounts);
    });
  }
  if (state.selectedNetworkImage) renderNetworkDetail(nodes, edges, pairCounts);

  const centralRows = nodes.slice(0, 10).map((node) => ({ 意象: node.name, 类别: node.category, 出现次数: node.count, 覆盖作品: node.poems }));
  document.getElementById("networkCentral").innerHTML = `<table><thead><tr><th>意象</th><th>类别</th><th>出现</th><th>覆盖作品</th></tr></thead><tbody>${centralRows.map((row) => `<tr><td>${escapeHtml(row["意象"])}</td><td>${escapeHtml(row["类别"])}</td><td>${row["出现次数"]}</td><td>${row["覆盖作品"]}</td></tr>`).join("")}</tbody></table>`;
  const pairRows = [...pairCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([key, count]) => ({ 组合: key.split("\u0000").join(" — "), 共现作品: count }));
  document.getElementById("networkPairs").innerHTML = `<table><thead><tr><th>组合</th><th>共现作品</th></tr></thead><tbody>${pairRows.map((row) => `<tr><td>${escapeHtml(row["组合"])}</td><td>${row["共现作品"]}</td></tr>`).join("")}</tbody></table>`;
  document.getElementById("exportNetworkNodes").onclick = () => downloadCsv("network_nodes.csv", centralRows);
  document.getElementById("exportNetworkPairs").onclick = () => downloadCsv("network_pairs.csv", pairRows);

  renderTrendChips(images.slice(0, 14).map((item) => item.name));
  const trends = filteredTrends(poems);
  const trendTraces = state.trendImages.map((name, index) => {
    const rows = trends.filter((row) => row.image_name === name);
    return {
      type: "scatter", mode: "lines+markers", name,
      x: DATA.periods,
      y: DATA.periods.map((period) => (rows.find((row) => row.period === period)?.poem_share || 0) * 100),
      line: { color: POET_COLORS[index % POET_COLORS.length], width: 2.1 },
      marker: { size: 7 },
      hovertemplate: `${escapeHtml(name)}<br>%{x}：%{y:.1f}%<extra></extra>`,
    };
  });
  drawChart("trendChart", trendTraces, baseLayout("当前筛选下的意象覆盖率", { yaxis: { title: "作品覆盖率 %", gridcolor: "rgba(31,29,26,.07)" } }));
  const heatNames = nodes.slice(0, 16).map((node) => node.name);
  const heatValues = heatNames.map((name) => DATA.periods.map((period) => ((trends.find((row) => row.image_name === name && row.period === period)?.poem_share || 0) * 100)));
  drawChart("trendHeatmap", [{ type: "heatmap", z: heatValues, x: DATA.periods, y: heatNames, colorscale: [[0, "#f4eddd"], [0.45, "#c9ae82"], [1, CINNABAR]], hovertemplate: "%{y}<br>%{x}：%{z:.1f}%<extra></extra>", colorbar: { title: "覆盖率 %", thickness: 10 } }], baseLayout("当前筛选下的 Top 意象覆盖率", { showlegend: false }));
}

function renderNetworkDetail(nodes, edges, pairCounts) {
  const node = nodes.find((item) => item.name === state.selectedNetworkImage);
  if (!node) return;
  const relatedPairs = [...pairCounts.entries()]
    .filter(([key]) => key.split("\u0000").includes(node.name))
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([key, count]) => `${key.split("\u0000").join("—")} ${count}首`);
  const relatedPoems = filteredPoems().filter((poem) => poem.images.some((image) => image.name === node.name)).slice(0, 5).map((poem) => `${poem.title}（${poem.author}）`);
  document.getElementById("networkNodeDetail").innerHTML = `<strong>${escapeHtml(node.name)}</strong><br>出现 ${node.count} 次，覆盖 ${node.poems} 首作品。<br>常见组合：${escapeHtml(relatedPairs.join(" / ") || "暂无达到门槛的共现组合")}<br>相关诗词：${escapeHtml(relatedPoems.join(" / ") || "暂无相关作品")}`;
}
function initAiControls() {
  const select = document.getElementById("similarPoetSelect");
  [...DATA.poets].sort((a, b) => b.poem_count - a.poem_count).forEach((poet) => {
    select.insertAdjacentHTML("beforeend", `<option value="${escapeHtml(poet.author)}">${escapeHtml(poet.author)}</option>`);
  });
  select.addEventListener("change", renderAi);
}
function renderAi() {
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
      name: `${poets[0]?.cluster_label || `聚类 ${clusterId + 1}`} · ${poets[0]?.cluster_subtitle || ""}`,
      customdata: poets.map((poet) => [poet.top_images.join(" / "), poet.keywords.join(" / "), poet.poem_count]),
      hovertemplate: "<b>%{text}</b><br>作品 %{customdata[2]} 首<br>高频意象：%{customdata[0]}<br>文本特征：%{customdata[1]}<extra></extra>",
    };
  });
  const variance = Object.fromEntries((DATA.pca_variance || []).map((row) => [Number(row.component), Number(row.explained_variance_ratio)]));
  drawChart("clusterChart", scatterTraces, baseLayout("诗人文本特征 PCA 投影", { xaxis: { title: `主成分 1（解释方差 ${((variance[1] || 0) * 100).toFixed(1)}%）`, gridcolor: "rgba(31,29,26,.07)" }, yaxis: { title: `主成分 2（解释方差 ${((variance[2] || 0) * 100).toFixed(1)}%）`, gridcolor: "rgba(31,29,26,.07)" }, legend: { orientation: "h", y: -0.18, x: 0 }, margin: { l: 54, r: 24, t: 32, b: 85 } }));
  document.getElementById("clusterCards").innerHTML = DATA.clusters.map((cluster) => `
    <article class="cluster-card">
      <strong>${escapeHtml(cluster.cluster_label)}</strong>
      <span>${escapeHtml(cluster.cluster_subtitle || "")}<br>${escapeHtml(cluster.poets)}<br>意象：${escapeHtml(cluster.top_images)}</span>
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
    z: DATA.similarity.matrix.map((row, rowIndex) => row.map((value, columnIndex) => rowIndex === columnIndex ? null : value)),
    x: authors,
    y: authors,
    colorscale: [[0, "#f4eddd"], [1, MOSS]],
    zmin: 0,
    zmax: 1,
    hovertemplate: "%{y} × %{x}<br>%{z:.3f}<extra></extra>",
    colorbar: { thickness: 10 },
  }], baseLayout("对角线已隐藏", { showlegend: false, margin: { l: 70, r: 20, t: 20, b: 60 } }));
  document.getElementById("exportSimilarity").onclick = () => downloadCsv("poet_similarity.csv", authors.map((author, rowIndex) => ({ 诗人: author, ...Object.fromEntries(authors.map((other, columnIndex) => [other, DATA.similarity.matrix[rowIndex][columnIndex]])) })));

  const detail = DATA.poets.find((poet) => poet.author === selected);
  document.getElementById("poetDetail").innerHTML = `
    <div class="section-heading"><span>文本特征与代表意象</span><small>FEATURES</small></div>
    <div class="poet-detail-title">${escapeHtml(detail.author)}</div>
    <div class="poet-detail-meta">${detail.poem_count} 首作品 · 平均 ${detail.avg_length.toFixed(1)} 字 · ${escapeHtml(detail.cluster_label)} · ${escapeHtml(detail.cluster_subtitle || "")}</div>
    <div class="detail-section"><h4>高频意象</h4><div>${detail.top_images.map((name) => `<span class="image-chip">${escapeHtml(name)}</span>`).join("")}</div></div>
    <div class="detail-section"><h4>字符 TF-IDF 特征</h4><div>${detail.keywords.map((name) => `<span class="image-chip">${escapeHtml(name)}</span>`).join("")}</div></div>`;
}

function renderWordCloudElement(elementId, items) {
  const target = document.getElementById(elementId);
  if (!target) return;
  const palette = [CINNABAR, MOSS, GOLD, BLUE, INK_SOFT, "#7d4337", "#4f6652"];
  const maximum = Math.max(...items.map((item) => item.count), 1);
  const cloudKey = `cloud:${elementId}:${items.map((item) => `${item.name}:${item.count}`).join("|")}`;
  target.innerHTML = cacheValue(cloudKey, () => items.map((item, index) => {
    const ratio = Math.sqrt(item.count / maximum);
    const size = Math.max(13, Math.min(68, 12 + ratio * 56));
    const color = palette[index % palette.length];
    const rotate = index % 10 === 0 ? -4 : index % 13 === 0 ? 3 : 0;
    return `<span style="font-size:${size}px;color:${color};transform:rotate(${rotate}deg);opacity:${0.66 + (index % 4) * 0.09}" title="${escapeHtml(item.name)}：${item.count} 次">${escapeHtml(item.name)}</span>`;
  }).join(""));
}

function renderWordFrequency() {
  const poems = DATA.poems;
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
  document.getElementById("exportWordFrequency").onclick = () => downloadCsv("word_frequency.csv", top.map((item) => ({ 词语: item.name, 出现次数: item.count, 覆盖作品: item.poems, 统计值: item.value.toFixed(2) })));
}

function initWordPage() {
  document.querySelectorAll("#wordPageMeasure button").forEach((button) => {
    button.addEventListener("click", () => {
      state.wordPageMeasure = button.dataset.measure;
      document.querySelectorAll("#wordPageMeasure button").forEach((item) => item.classList.toggle("active", item === button));
      renderWordPage();
    });
  });
  document.getElementById("wordPageImageOnly").addEventListener("change", (event) => {
    state.wordPageImageOnly = event.target.checked;
    renderWordPage();
  });
  document.querySelectorAll("#wordPageSort button").forEach((button) => {
    button.addEventListener("click", () => {
      state.wordPageSortDesc = button.dataset.sort === "desc";
      document.querySelectorAll("#wordPageSort button").forEach((item) => item.classList.toggle("active", item === button));
      renderWordPage();
    });
  });
  document.getElementById("wordPageTopN").addEventListener("input", (event) => {
    state.wordPageTopN = Number(event.target.value);
    document.getElementById("wordPageTopNValue").textContent = state.wordPageTopN;
    renderWordPage();
  });
  document.getElementById("wordPageQuery").addEventListener("input", (event) => {
    state.wordPageQuery = event.target.value.trim();
    renderWordPage();
  });
  document.querySelectorAll("#wordPageScope button").forEach((button) => {
    button.addEventListener("click", () => {
      state.wordPageScope = button.dataset.scope;
      state.wordPageScopeValue = null;
      document.querySelectorAll("#wordPageScope button").forEach((item) => item.classList.toggle("active", item === button));
      renderWordPage();
    });
  });
  document.getElementById("wordScopeValue").addEventListener("change", (event) => {
    state.wordPageScopeValue = event.target.value;
    renderWordPage();
  });
  document.getElementById("restoreWordFilters").addEventListener("click", () => {
    state.filters = { dynasty: "全部", period: "全部", author: "全部", theme: "全部" };
    document.getElementById("filterDynasty").value = "全部";
    document.getElementById("filterPeriod").value = "全部";
    document.getElementById("filterAuthor").value = "全部";
    document.getElementById("filterTheme").value = "全部";
    state.wordPageScope = "current";
    state.wordPageScopeValue = null;
    state.selectedWord = null;
    state.wordPageQuery = "";
    state.wordTrendWords = [];
    state.wordComparePoets = [];
    document.getElementById("wordPageQuery").value = "";
    document.querySelectorAll("#wordPageScope button").forEach((item) => item.classList.toggle("active", item.dataset.scope === "current"));
    renderPage();
  });
  document.querySelectorAll("#wordPageTrendMeasure button").forEach((button) => {
    button.addEventListener("click", () => {
      state.wordTrendMeasure = button.dataset.trendMeasure;
      document.querySelectorAll("#wordPageTrendMeasure button").forEach((item) => item.classList.toggle("active", item === button));
      renderWordPage();
    });
  });
  document.getElementById("wordPageCompareTopN").addEventListener("input", (event) => {
    state.wordCompareTopN = Number(event.target.value);
    document.getElementById("wordPageCompareTopNValue").textContent = state.wordCompareTopN;
    renderWordPage();
  });
}

function wordCategory(word) {
  const item = DATA.images.find((image) => image.name === word);
  return item?.category || "一般词语";
}

function wordScopePoems() {
  const base = filteredPoems();
  const select = document.getElementById("wordScopeValue");
  if (state.wordPageScope === "current" || !base.length) {
    select.closest("label").style.display = "none";
    select.innerHTML = "";
    return base;
  }
  const values = state.wordPageScope === "poet"
    ? [...new Set(base.map((poem) => poem.author))].sort((a, b) => a.localeCompare(b, "zh-Hans-CN"))
    : DATA.periods.filter((period) => base.some((poem) => poem.period === period));
  select.closest("label").style.display = "";
  if (!values.includes(state.wordPageScopeValue)) state.wordPageScopeValue = values[0] || null;
  select.innerHTML = values.map((value) => `<option value="${escapeHtml(value)}" ${value === state.wordPageScopeValue ? "selected" : ""}>${escapeHtml(value)}</option>`).join("");
  if (!state.wordPageScopeValue) return base;
  return state.wordPageScope === "poet"
    ? base.filter((poem) => poem.author === state.wordPageScopeValue)
    : base.filter((poem) => poem.period === state.wordPageScopeValue);
}

function buildWordPageStats(poems, measure, imageOnly, query, sortDesc) {
  const signature = `word-stats:${poems.map((poem) => poem.poem_id).join(",")}:${measure}:${imageOnly}:${query}:${sortDesc}`;
  return cacheValue(signature, () => {
    const totalPoems = new Set(poems.map((poem) => poem.poem_id)).size || 1;
    const totalChars = poems.reduce((sum, poem) => sum + poem.char_count, 0) || 1;
    const map = new Map();
    for (const poem of poems) {
      for (const word of poem.words || []) {
        if (imageOnly && wordCategory(word.name) === "一般词语") continue;
        if (query && !word.name.includes(query)) continue;
        const current = map.get(word.name) || { name: word.name, count: 0, poemIds: new Set(), category: wordCategory(word.name) };
        current.count += word.count;
        current.poemIds.add(poem.poem_id);
        map.set(word.name, current);
      }
    }
    const rows = [...map.values()].map((item) => ({
      name: item.name,
      count: item.count,
      poems: item.poemIds.size,
      coverage: item.poemIds.size / totalPoems,
      per1000: item.count / totalChars * 1000,
      category: item.category,
    }));
    rows.sort((a, b) => {
      const av = measure === "count" ? a.count : measure === "poem" ? a.poems : a.per1000;
      const bv = measure === "count" ? b.count : measure === "poem" ? b.poems : b.per1000;
      return sortDesc ? bv - av || b.count - a.count : av - bv || a.count - b.count;
    });
    rows.forEach((row, index) => {
      row.rank = index + 1;
      row.score = row[measure === "count" ? "count" : measure === "poem" ? "poems" : "per1000"];
    });
    return rows;
  });
}

function renderWordPage() {
  const base = filteredPoems();
  if (!base.length) {
    ["wordCloudPlot", "wordBarPlot", "wordPageTable", "wordPageCompareChart", "wordPageTrendChart"].forEach((id) => showEmptyState(id, "当前筛选没有作品，请恢复全量数据。"));
    document.getElementById("wordPageMetrics").innerHTML = "";
    document.getElementById("wordPageDetail").innerHTML = "";
    document.getElementById("wordPageInsights").innerHTML = "";
    return;
  }
  const poems = wordScopePoems();
  const stats = buildWordPageStats(poems, state.wordPageMeasure, state.wordPageImageOnly, state.wordPageQuery, state.wordPageSortDesc);
  const totalWords = poems.reduce((sum, poem) => sum + (poem.words || []).reduce((sub, word) => sub + word.count, 0), 0);
  const uniqueWords = new Set(poems.flatMap((poem) => (poem.words || []).map((word) => word.name))).size;
  const imageWords = new Set(poems.flatMap((poem) => (poem.words || []).map((word) => word.name).filter((word) => wordCategory(word) !== "一般词语"))).size;
  const topCoverage = [...stats].sort((a, b) => b.coverage - a.coverage)[0];
  renderMetricStrip("wordPageMetrics", [
    [fmt(poems.length), "诗词数量"],
    [fmt(new Set(poems.map((poem) => poem.author)).size), "诗人数量"],
    [fmt(totalWords), "总词数"],
    [fmt(uniqueWords), "独立词数"],
    [fmt(imageWords), "意象词数"],
    [topCoverage?.name || "—", "最高覆盖率"],
  ]);
  if (!stats.length) {
    showEmptyState("wordCloudPlot", "当前筛选或词表中没有匹配词语。");
    showEmptyState("wordBarPlot", "当前筛选或词表中没有匹配词语。");
    document.getElementById("wordPageDetail").innerHTML = "";
    document.getElementById("wordPageInsights").innerHTML = "";
    document.getElementById("wordPageTable").innerHTML = "";
    return;
  }
  if (!stats.some((row) => row.name === state.selectedWord)) state.selectedWord = stats[0].name;
  document.getElementById("exportWordPageCsv").onclick = () => downloadCsv("word_frequency_filtered.csv", stats.map((row) => ({ 排名: row.rank, 词语: row.name, 出现次数: row.count, 覆盖作品数: row.poems, 覆盖率: row.coverage.toFixed(4), 每千字频次: row.per1000.toFixed(4), 类别: row.category })));
  renderWordCloudPlot(stats);
  renderWordBarPlot(stats);
  renderWordPageDetail(stats, poems);
  renderWordPageInsights(stats, poems);
  renderWordCompare(poems);
  renderWordTrend(stats, poems);
  document.getElementById("wordPageTable").innerHTML = `<table><thead><tr><th>排名</th><th>词语</th><th>出现次数</th><th>覆盖作品数</th><th>覆盖率</th><th>每千字频次</th><th>类别</th></tr></thead><tbody>${stats.slice(0, state.wordPageTopN).map((row) => `<tr class="clickable" data-word="${escapeHtml(row.name)}"><td>${row.rank}</td><td>${escapeHtml(row.name)}</td><td>${row.count}</td><td>${row.poems}</td><td>${(row.coverage * 100).toFixed(1)}%</td><td>${row.per1000.toFixed(2)}</td><td>${escapeHtml(row.category)}</td></tr>`).join("")}</tbody></table>`;
  document.querySelectorAll("#wordPageTable tr[data-word]").forEach((row) => row.addEventListener("click", () => { state.selectedWord = row.dataset.word; renderWordPage(); }));
}
function renderWordCloudPlot(stats) {
  const cloudStats = stats.slice(0, 70);
  const groups = new Map();
  cloudStats.forEach((row, index) => {
    const angle = index * 2.399963229728653;
    const radius = Math.sqrt((index + 0.5) / Math.max(cloudStats.length, 1)) * 0.42;
    row.x = 0.5 + Math.cos(angle) * radius;
    row.y = 0.5 + Math.sin(angle) * radius;
    row.font = Math.max(12, 44 - Math.min(index, 65) * 0.48) + (row.name === state.selectedWord ? 4 : 0);
    if (!groups.has(row.category)) groups.set(row.category, []);
    groups.get(row.category).push(row);
  });
  const traces = [...groups.entries()].map(([category, rows]) => ({
    type: "scatter",
    mode: "text",
    x: rows.map((row) => row.x),
    y: rows.map((row) => row.y),
    text: rows.map((row) => row.name),
    name: category,
    textfont: {
      size: rows.map((row) => row.font),
      color: rows.map((row) => row.name === state.selectedWord ? CINNABAR : categoryColor(category)),
    },
    customdata: rows.map((row) => [row.name, row.count, row.poems, row.coverage, row.per1000, row.category]),
    hovertemplate: "<b>%{customdata[0]}</b><br>出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首<br>覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<br>%{customdata[5]}<extra></extra>",
  }));
  drawChart("wordCloudPlot", traces, baseLayout("交互式词云 · 点击词语查看详情", {
    xaxis: { visible: false, range: [0, 1] },
    yaxis: { visible: false, range: [0, 1], scaleanchor: "x" },
    showlegend: true,
  }));
  const chart = document.getElementById("wordCloudPlot");
  chart.removeAllListeners?.("plotly_click");
  chart.on("plotly_click", (event) => {
    state.selectedWord = event.points[0]?.customdata?.[0] || null;
    renderWordPage();
  });
  document.getElementById("wordCloudLegend").innerHTML = [...groups.keys()].map((category) => `<span class="image-chip" style="border-color:${categoryColor(category)};color:${categoryColor(category)}">${escapeHtml(category)}</span>`).join("");
  document.getElementById("exportWordPagePng").onclick = () => Plotly.downloadImage(chart, { format: "png", filename: "word_cloud", width: 1200, height: 700, scale: 2 });
}

function renderWordBarPlot(stats) {
  const top = stats.slice(0, state.wordPageTopN).slice().reverse();
  drawChart("wordBarPlot", [{
    type: "bar",
    orientation: "h",
    x: top.map((row) => row.score),
    y: top.map((row) => row.name),
    marker: { color: top.map((row) => row.name === state.selectedWord ? CINNABAR : categoryColor(row.category)) },
    text: top.map((row) => `${row.rank}. ${row.score.toFixed(2)}`),
    textposition: "outside",
    cliponaxis: false,
    customdata: top.map((row) => [row.name, row.count, row.poems, row.coverage, row.per1000, row.category]),
    hovertemplate: "<b>%{customdata[0]}</b><br>出现 %{customdata[1]} 次<br>覆盖 %{customdata[2]} 首<br>覆盖率 %{customdata[3]:.1%}<br>每千字 %{customdata[4]:.2f}<br>%{customdata[5]}<extra></extra>",
  }], baseLayout(`Top ${state.wordPageTopN} · ${{ count: "出现次数", poem: "覆盖作品数", per1000: "每千字频次" }[state.wordPageMeasure]}`, {
    showlegend: false,
    margin: { l: 78, r: 60, t: 48, b: 45 },
  }));
  const chart = document.getElementById("wordBarPlot");
  chart.removeAllListeners?.("plotly_click");
  chart.on("plotly_click", (event) => {
    state.selectedWord = event.points[0]?.customdata?.[0] || null;
    renderWordPage();
  });
}

function renderWordPageDetail(stats, poems) {
  const row = stats.find((item) => item.name === state.selectedWord);
  if (!row) return;
  const wordPoems = poems.filter((poem) => (poem.words || []).some((word) => word.name === row.name));
  const cooccurrence = new Map();
  wordPoems.forEach((poem) => {
    [...new Set((poem.words || []).map((word) => word.name))]
      .filter((word) => word !== row.name)
      .forEach((word) => cooccurrence.set(word, (cooccurrence.get(word) || 0) + 1));
  });
  const coRows = [...cooccurrence.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
  document.getElementById("wordPageDetail").innerHTML = `<strong>${escapeHtml(row.name)}</strong> · ${escapeHtml(row.category)}<br>出现 ${row.count} 次，覆盖 ${row.poems} 首，覆盖率 ${(row.coverage * 100).toFixed(1)}%，每千字频次 ${row.per1000.toFixed(2)}。<br><br><strong>代表诗词</strong><br>${wordPoems.slice(0, 5).map((poem) => `${escapeHtml(poem.title)}（${escapeHtml(poem.author)}）`).join(" / ")}<br><br><strong>常见共现词</strong><br>${coRows.map(([word, count]) => `${escapeHtml(word)}（${count} 首）`).join(" / ") || "暂无"}`;
}

function renderWordPageInsights(stats, poems) {
  const top = [...stats].sort((a, b) => b.coverage - a.coverage)[0];
  const imageTotal = stats.filter((row) => row.category !== "一般词语").reduce((sum, row) => sum + row.count, 0) || 1;
  const naturalShare = stats.filter((row) => row.category === "自然").reduce((sum, row) => sum + row.count, 0) / imageTotal;
  const wordPoems = poems.filter((poem) => (poem.words || []).some((word) => word.name === top.name));
  const co = new Map();
  wordPoems.forEach((poem) => {
    [...new Set((poem.words || []).map((word) => word.name))]
      .filter((word) => word !== top.name)
      .forEach((word) => co.set(word, (co.get(word) || 0) + 1));
  });
  const topCo = [...co.entries()].sort((a, b) => b[1] - a[1])[0];
  const insights = [
    ["覆盖率最高的词", `${top.name}覆盖 ${top.poems} 首作品，覆盖率为 ${(top.coverage * 100).toFixed(1)}%。`],
    ["自然类意象占比", `自然类意象词占当前词频总次数的 ${(naturalShare * 100).toFixed(1)}%。`],
    topCo ? ["常见共现组合", `${top.name}与${topCo[0]}在 ${topCo[1]} 首作品中共同出现。`] : ["常见共现组合", "当前样本没有稳定共现组合。"],
  ];
  document.getElementById("wordPageInsights").innerHTML = insights.map(([title, text]) => `<div class="insight-card"><strong>${escapeHtml(title)}</strong><span>${escapeHtml(text)}</span></div>`).join("");
}
function renderWordCompare(poems) {
  const authors = [...new Set(poems.map((poem) => poem.author))];
  const chips = document.getElementById("wordPageComparePoets");
  if (authors.length < 2) {
    chips.innerHTML = "";
    showEmptyState("wordPageCompareChart", "至少需要两位诗人才能进行词频对比。");
    return;
  }
  state.wordComparePoets = state.wordComparePoets.filter((author) => authors.includes(author));
  if (state.wordComparePoets.length < 2) {
    state.wordComparePoets = [...authors]
      .sort((a, b) => poems.filter((poem) => poem.author === b).length - poems.filter((poem) => poem.author === a).length)
      .slice(0, 3);
  }
  chips.innerHTML = authors.sort((a, b) => a.localeCompare(b, "zh-Hans-CN")).map((author) => `<button class="poet-chip ${state.wordComparePoets.includes(author) ? "active" : ""}" data-author="${escapeHtml(author)}">${escapeHtml(author)}</button>`).join("");
  chips.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
    const author = button.dataset.author;
    if (state.wordComparePoets.includes(author)) {
      if (state.wordComparePoets.length > 2) state.wordComparePoets = state.wordComparePoets.filter((item) => item !== author);
    } else if (state.wordComparePoets.length < 3) {
      state.wordComparePoets.push(author);
    }
    renderWordPage();
  }));
  const longRows = [];
  const sets = new Map();
  for (const author of state.wordComparePoets) {
    const authorPoems = poems.filter((poem) => poem.author === author);
    const rows = buildWordPageStats(authorPoems, state.wordPageMeasure, true, "", true).slice(0, state.wordCompareTopN);
    sets.set(author, new Set(rows.map((row) => row.name)));
    rows.forEach((row) => longRows.push({ author, ...row }));
  }
  const words = [...new Set(longRows.map((row) => row.name))];
  const fig = state.wordComparePoets.map((author, index) => ({
    type: "bar",
    orientation: "h",
    name: author,
    y: words,
    x: words.map((word) => longRows.find((row) => row.author === author && row.name === word)?.score || 0),
    marker_color: POET_COLORS[index % POET_COLORS.length],
    hovertemplate: `${escapeHtml(author)}<br>%{y}：%{x:.2f}<extra></extra>`,
  }));
  drawChart("wordPageCompareChart", fig, baseLayout("诗人词频对比", { barmode: "group" }));
  const common = [...sets.get(state.wordComparePoets[0])].filter((word) => state.wordComparePoets.slice(1).every((author) => sets.get(author).has(word)));
  document.getElementById("wordPageCompareSummary").innerHTML = `<strong>共同高频词</strong>：${common.length ? common.map(escapeHtml).join(" / ") : "无"}<br>` + state.wordComparePoets.map((author) => {
    const others = new Set(state.wordComparePoets.filter((item) => item !== author).flatMap((item) => [...sets.get(item)]));
    const unique = [...sets.get(author)].filter((word) => !others.has(word));
    return `<strong>${escapeHtml(author)}独有词</strong>：${unique.length ? unique.map(escapeHtml).join(" / ") : "无"}`;
  }).join("<br>");
}

function renderWordTrend(stats, poems) {
  const available = stats.slice(0, 15).map((row) => row.name);
  state.wordTrendWords = state.wordTrendWords.filter((word) => available.includes(word));
  if (!state.wordTrendWords.length) {
    state.wordTrendWords = [state.selectedWord, ...available.filter((word) => word !== state.selectedWord)].slice(0, 3).filter(Boolean);
  }
  const chips = document.getElementById("wordPageTrendWords");
  chips.innerHTML = available.map((word) => `<button class="image-chip ${state.wordTrendWords.includes(word) ? "active" : ""}" data-word="${escapeHtml(word)}">${escapeHtml(word)}</button>`).join("");
  chips.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
    const word = button.dataset.word;
    if (state.wordTrendWords.includes(word)) {
      if (state.wordTrendWords.length > 1) state.wordTrendWords = state.wordTrendWords.filter((item) => item !== word);
    } else if (state.wordTrendWords.length < 6) {
      state.wordTrendWords.push(word);
    }
    renderWordPage();
  }));
  const traces = state.wordTrendWords.map((word, index) => {
    const values = DATA.periods.map((period) => {
      const periodPoems = poems.filter((poem) => poem.period === period);
      const containing = periodPoems.filter((poem) => (poem.words || []).some((item) => item.name === word));
      const totalChars = periodPoems.reduce((sum, poem) => sum + poem.char_count, 0) || 1;
      const count = containing.reduce((sum, poem) => sum + (poem.words.find((item) => item.name === word)?.count || 0), 0);
      return {
        label: `${period} n=${periodPoems.length}`,
        value: state.wordTrendMeasure === "coverage" ? containing.length / Math.max(periodPoems.length, 1) * 100 : count / totalChars * 1000,
      };
    });
    return {
      type: "scatter",
      mode: "lines+markers",
      name: word,
      x: values.map((item) => item.label),
      y: values.map((item) => item.value),
      line: { color: POET_COLORS[index % POET_COLORS.length], width: 2.2 },
      marker: { size: 7 },
      hovertemplate: `${escapeHtml(word)}<br>%{x}<br>%{y:.2f}<extra></extra>`,
    };
  });
  drawChart("wordPageTrendChart", traces, baseLayout(state.wordTrendMeasure === "coverage" ? "时期词频覆盖率" : "时期每千字频次", {
    yaxis: { title: state.wordTrendMeasure === "coverage" ? "覆盖率 %" : "每千字频次" },
  }));
}

function initSearch() {
  const input = document.getElementById("searchInput");
  input.addEventListener("input", (event) => {
    state.searchQuery = event.target.value.trim();
    state.selectedPoemId = null;
    state.searchLimit = 30;
    renderSearch();
  });
  document.getElementById("clearSearch").addEventListener("click", () => {
    state.searchQuery = "";
    state.selectedPoemId = null;
    state.searchLimit = 30;
    input.value = "";
    renderSearch();
  });
  document.getElementById("resetSearchFilters").addEventListener("click", () => {
    state.filters = { dynasty: "全部", period: "全部", author: "全部", theme: "全部" };
    document.getElementById("filterDynasty").value = "全部";
    document.getElementById("filterPeriod").value = "全部";
    document.getElementById("filterAuthor").value = "全部";
    document.getElementById("filterTheme").value = "全部";
    state.searchQuery = "";
    state.searchLimit = 30;
    input.value = "";
    renderPage();
  });
  document.getElementById("showMoreSearch").addEventListener("click", () => {
    state.searchLimit += 30;
    renderSearch();
  });
}

function poemImageText(poem) {
  return poem.images.map((image) => image.name).join(" / ");
}

function commonPoemFeatures(firstId, secondId) {
  const first = DATA.poems.find((poem) => poem.poem_id === firstId);
  const second = DATA.poems.find((poem) => poem.poem_id === secondId);
  if (!first || !second) return { images: [], words: [] };
  const firstImages = new Set(first.images.map((item) => item.name));
  const secondImages = new Set(second.images.map((item) => item.name));
  const firstWords = new Set((first.words || []).map((item) => item.name));
  const secondWords = new Set((second.words || []).map((item) => item.name));
  return {
    images: [...firstImages].filter((name) => secondImages.has(name)).slice(0, 3),
    words: [...firstWords].filter((name) => secondWords.has(name)).sort((a, b) => b.length - a.length || a.localeCompare(b, "zh-Hans-CN")).slice(0, 3),
  };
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
  const displayed = results.slice(0, state.searchLimit);
  document.getElementById("searchCount").textContent = `共找到 ${fmt(results.length)} 首诗词，当前显示 ${fmt(displayed.length)} 首。`;
  const showMore = document.getElementById("showMoreSearch");
  showMore.hidden = state.searchLimit >= results.length;
  showMore.textContent = `显示更多（剩余 ${Math.max(0, results.length - state.searchLimit)} 首）`;
  document.getElementById("exportSearch").onclick = () => downloadCsv("search_results.csv", results.map((poem) => ({ 诗题: poem.title, 诗人: poem.author, 时期: poem.period, 题材: poem.theme, 字数: poem.char_count, 意象: poemImageText(poem) })));
  if (!results.length) {
    document.getElementById("searchResults").innerHTML = `<div class="empty-state">当前筛选范围内没有匹配作品，请清空搜索或重置筛选条件。</div>`;
    document.getElementById("poemDetail").innerHTML = `<div class="empty-state">选择作品后将在此显示原文、意象高亮与作品信息。</div>`;
    document.getElementById("nearbyPoems").innerHTML = "";
    return;
  }
  if (!state.selectedPoemId || !results.some((poem) => poem.poem_id === state.selectedPoemId)) {
    state.selectedPoemId = displayed[0]?.poem_id || results[0].poem_id;
  }
  const list = document.getElementById("searchResults");
  list.innerHTML = displayed.map((poem) => `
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

  const neighbors = (DATA.poem_neighbors[poem.poem_id] || []).map((item) => ({ ...item, poem: DATA.poems.find((candidate) => candidate.poem_id === item.poem_id) })).filter((item) => item.poem);
  const maximum = Math.max(...neighbors.map((item) => Number(item.score)), 1e-9);
  document.getElementById("nearbyPoems").innerHTML = neighbors.map((item, index) => {
    const common = commonPoemFeatures(poem.poem_id, item.poem.poem_id);
    const explanation = [common.images.length ? `共同意象：${common.images.join(" / ")}` : "", common.words.length ? `共同词语：${common.words.join(" / ")}` : ""].filter(Boolean).join("；") || "文本用字与句式较接近";
    return `<button class="nearby-card result-item" data-poem-id="${escapeHtml(item.poem.poem_id)}">
      <strong>${index + 1}. ${escapeHtml(item.poem.title)}</strong>
      <span>${escapeHtml(item.poem.author)} · ${escapeHtml(item.poem.theme)} · 相对匹配度 ${(Number(item.score) / maximum * 100).toFixed(0)}%<br>${escapeHtml(explanation)}</span>
    </button>`;
  }).join("");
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