(() => {
  "use strict";

  const app = document.getElementById("app");
  const moonShell = document.getElementById("moon-shell");
  const wordLayer = document.getElementById("word-layer");
  const canvas = document.getElementById("ink-canvas");
  const cursorGlow = document.getElementById("cursor-glow");
  const selectedWordEl = document.getElementById("selected-word");
  const selectedMetaEl = document.getElementById("selected-meta");
  const selectedNoteEl = document.getElementById("selected-note");
  const hintEl = document.getElementById("atlas-hint");
  const legendEl = document.getElementById("legend");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const ctx = canvas.getContext("2d");
  let nodes = [];
  let nodeMap = new Map();
  let links = [];
  let neighborMap = new Map();
  let selectedWord = "";
  let activeWord = "";
  let ripples = [];
  let lastRipple = 0;
  let lastPointer = { x: 0, y: 0 };
  let frameHeight = 0;
  let frameHeightTimer = 0;
  let width = 0;
  let height = 0;
  let rafId = 0;

  function postMessage(type, data = {}) {
    window.parent.postMessage(
      Object.assign({ isStreamlitMessage: true, type }, data),
      "*"
    );
  }

  function setFrameHeight() {
    window.clearTimeout(frameHeightTimer);
    frameHeightTimer = window.setTimeout(() => {
      const shellWidth = moonShell.getBoundingClientRect().width;
      const next = Math.ceil(shellWidth + 72);
      if (Math.abs(next - frameHeight) > 2) {
        frameHeight = next;
        postMessage("streamlit:setFrameHeight", { height: frameHeight });
      }
    }, 120);
  }

  function setComponentValue(word) {
    postMessage("streamlit:setComponentValue", {
      value: word,
      dataType: "json",
    });
  }

  function formatPercent(value) {
    return `${(Number(value || 0) * 100).toFixed(1)}%`;
  }

  function formatNumber(value) {
    return new Intl.NumberFormat("zh-CN").format(Number(value || 0));
  }

  function updateCard(word) {
    const node = nodeMap.get(word);
    if (!node) {
      selectedWordEl.textContent = "—";
      selectedMetaEl.textContent = "当前范围没有可展示的意象词";
      selectedNoteEl.textContent = "调整左侧筛选后再试";
      return;
    }
    selectedWordEl.textContent = node.word;
    selectedMetaEl.textContent = `${node.category} · 出现 ${formatNumber(node.count)} 次 · 覆盖 ${formatNumber(node.poemCount)} 首 · ${formatPercent(node.coverage)}`;
    const neighbors = (neighborMap.get(node.word) || []).slice(0, 3).map((item) => item.word);
    selectedNoteEl.textContent = neighbors.length
      ? `常与 ${neighbors.map((item) => `“${item}”`).join("、")} 同现`
      : "朱砂为选中，细线表示同一首诗中的共现关系";
  }

  function updateHint(word) {
    const node = nodeMap.get(word);
    if (!node) return;
    const neighbors = (neighborMap.get(word) || []).slice(0, 3).map((item) => item.word);
    hintEl.textContent = neighbors.length
      ? `“${word}”常与 ${neighbors.map((item) => `“${item}”`).join(" ")} 相连`
      : `“${word}”暂未形成明显共现`;
  }

  function updateLegend() {
    const seen = new Map();
    nodes.forEach((node) => {
      if (!seen.has(node.category)) seen.set(node.category, node.color || "#8b8375");
    });
    legendEl.replaceChildren();
    Array.from(seen.entries()).slice(0, 7).forEach(([category, color]) => {
      const item = document.createElement("span");
      const swatch = document.createElement("i");
      swatch.style.setProperty("--swatch", color);
      item.append(swatch, document.createTextNode(category));
      legendEl.append(item);
    });
  }
  function applyFocus(word, dimOthers = true) {
    activeWord = word || "";
    const focusNode = nodeMap.get(activeWord);
    const neighborEntries = neighborMap.get(activeWord) || [];
    const neighborWords = new Set(neighborEntries.slice(0, 6).map((item) => item.word));

    wordLayer.querySelectorAll(".word").forEach((button) => {
      const current = button.dataset.word;
      const isActive = current === activeWord;
      const isNeighbor = neighborWords.has(current);
      button.classList.toggle("is-neighbor", isNeighbor);
      button.classList.toggle("is-dim", dimOthers && Boolean(focusNode) && !isActive && !isNeighbor);
      button.classList.toggle("is-selected", current === selectedWord);
      button.setAttribute("aria-pressed", current === selectedWord ? "true" : "false");
    });

    updateCard(activeWord || selectedWord);
    updateHint(activeWord || selectedWord);
    draw();
  }

  function addRipple(x, y, strength = 1) {
    if (reduceMotion) return;
    ripples.push({ x, y, started: performance.now(), strength });
    if (!rafId) rafId = requestAnimationFrame(animate);
  }

  function animate(now) {
    draw(now);
    if (ripples.length) {
      rafId = requestAnimationFrame(animate);
    } else {
      rafId = 0;
    }
  }

  function resizeCanvas(updateFrame = true) {
    const rect = moonShell.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = Math.max(rect.width, 1);
    height = Math.max(rect.height, 1);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
    if (updateFrame) setFrameHeight();
  }

  function draw(now = performance.now()) {
    if (!ctx || !width || !height) return;
    ctx.clearRect(0, 0, width, height);

    const active = nodeMap.get(activeWord);
    if (active) {
      const neighbors = (neighborMap.get(activeWord) || []).slice(0, 7);
      neighbors.forEach((neighbor, index) => {
        const target = nodeMap.get(neighbor.word);
        if (!target) return;
        const x1 = active.x * width;
        const y1 = active.y * height;
        const x2 = target.x * width;
        const y2 = target.y * height;
        const mx = (x1 + x2) / 2 + (index % 2 ? 6 : -6);
        const my = (y1 + y2) / 2 + (index % 2 ? -5 : 5);
        const alpha = Math.min(0.52, 0.2 + Number(neighbor.count) * 0.045);

        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.quadraticCurveTo(mx, my, x2, y2);
        ctx.strokeStyle = `rgba(158, 52, 40, ${alpha * 0.18})`;
        ctx.lineWidth = Math.min(7, 3 + Number(neighbor.count) * 0.45);
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.quadraticCurveTo(mx, my, x2, y2);
        ctx.strokeStyle = `rgba(158, 52, 40, ${alpha})`;
        ctx.lineWidth = Math.min(1.4, 0.6 + Number(neighbor.count) * 0.12);
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(x2, y2, 2.2, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(158, 52, 40, .46)";
        ctx.fill();
      });
    }

    ripples = ripples.filter((ripple) => {
      const age = now - ripple.started;
      if (age > 900) return false;
      const progress = age / 900;
      const radius = 8 + progress * 46 * ripple.strength;
      ctx.beginPath();
      ctx.arc(ripple.x, ripple.y, radius, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(158, 52, 40, ${(1 - progress) * 0.22})`;
      ctx.lineWidth = 0.7;
      ctx.stroke();
      return true;
    });
  }
  function createWordButton(node, index) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "word";
    button.dataset.word = node.word;
    button.textContent = node.word;
    button.style.setProperty("--x", node.x);
    button.style.setProperty("--y", node.y);
    button.style.setProperty("--word-color", node.color || "#20231f");
    button.style.setProperty("--delay", `${Math.min(index * 0.018, 0.62)}s`);
    button.style.setProperty("--drift-duration", `${6.2 + (index % 7) * 0.6}s`);
    button.style.setProperty("--drift-x", `${((index % 4) - 1.5) * 0.8}px`);
    button.style.setProperty("--drift-y", `${((index % 5) - 2) * 0.55}px`);
    const mobileScale = window.innerWidth < 640 ? 0.82 : 1;
    const fontPx = Math.max(12, Math.min(38, 11 + Math.sqrt(Number(node.fontSize || 20) / 150) * 28)) * mobileScale;
    button.style.setProperty("--word-size", `${fontPx.toFixed(1)}px`);
    button.setAttribute("aria-label", `${node.word}，${node.category}，出现${node.count}次，覆盖${node.poemCount}首作品`);

    button.addEventListener("pointerenter", () => applyFocus(node.word, true));
    button.addEventListener("pointerleave", () => applyFocus(selectedWord, false));
    button.addEventListener("focus", () => applyFocus(node.word));
    button.addEventListener("blur", () => applyFocus(selectedWord, false));
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      selectedWord = node.word;
      activeWord = node.word;
      const rect = moonShell.getBoundingClientRect();
      addRipple(node.x * rect.width, node.y * rect.height, 1.15);
      applyFocus(node.word, true);
      setComponentValue(node.word);
    });
    return button;
  }

  function buildNeighbors() {
    neighborMap = new Map();
    nodes.forEach((node) => neighborMap.set(node.word, []));
    links.forEach((link) => {
      if (neighborMap.has(link.source) && neighborMap.has(link.target)) {
        neighborMap.get(link.source).push({ word: link.target, count: link.count });
        neighborMap.get(link.target).push({ word: link.source, count: link.count });
      }
    });
    neighborMap.forEach((entries) => entries.sort((a, b) => Number(b.count) - Number(a.count)));
  }

  function render(args) {
    nodes = Array.isArray(args.words) ? args.words : [];
    links = Array.isArray(args.links) ? args.links : [];
    selectedWord = args.selectedWord || (nodes[0] && nodes[0].word) || "";
    activeWord = selectedWord;
    nodeMap = new Map(nodes.map((node) => [node.word, node]));
    buildNeighbors();
    wordLayer.replaceChildren();

    nodes.forEach((node, index) => {
      wordLayer.append(createWordButton(node, index));
    });

    updateLegend();
    applyFocus(selectedWord, false);
    resizeCanvas();
  }
  function handlePointerMove(event) {
    const rect = moonShell.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    const mx = Math.max(0, Math.min(100, (x / rect.width) * 100));
    const my = Math.max(0, Math.min(100, (y / rect.height) * 100));
    cursorGlow.style.setProperty("--mx", `${mx}%`);
    cursorGlow.style.setProperty("--my", `${my}%`);
    moonShell.classList.add("is-pointer");

    const distance = Math.hypot(x - lastPointer.x, y - lastPointer.y);
    const now = performance.now();
    if (distance > 10 && now - lastRipple > 260 && !reduceMotion) {
      addRipple(x, y, 0.42);
      lastRipple = now;
    }
    lastPointer = { x, y };
  }

  moonShell.addEventListener("pointermove", handlePointerMove);
  moonShell.addEventListener("pointerleave", () => {
    moonShell.classList.remove("is-pointer");
    applyFocus(selectedWord, false);
  });
  moonShell.addEventListener("click", (event) => {
    const rect = moonShell.getBoundingClientRect();
    addRipple(event.clientX - rect.left, event.clientY - rect.top, 0.7);
  });

  window.addEventListener("message", (event) => {
    if (event.data && event.data.type === "streamlit:render") {
      render(event.data.args || {});
    }
  });

  if (typeof ResizeObserver !== "undefined") {
    const observer = new ResizeObserver(() => resizeCanvas(false));
    observer.observe(app);
    observer.observe(moonShell);
  }
  window.addEventListener("resize", () => resizeCanvas(true));

  postMessage("streamlit:componentReady", { apiVersion: 1 });
  setFrameHeight();
})();
