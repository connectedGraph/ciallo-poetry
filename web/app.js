/* Ciallo 古诗生成器 —— 前端逻辑（无依赖） */

const KAOMOJI = ["～(∠・ω< )⌒★", "～(∠・ω< )⌒☆"];
const VIEWS = ["random", "gallery", "play"];


const state = {
  pool: [],          // 随机池（精简）
  gallery: [],       // 画廊
  meta: null,
  sort: "score",
  genre: "",
  dynasty: "",
  q: "",
  shown: 0,
  drawGenre: "",
  current: null,
  view: "random",
};

/* ------------------------------------------------------------ 工具 */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/** 把渲染结果里的 Cia / llo / 颜文字着色（单遍扫描，避免嵌套包裹）。 */
const TOKEN_RE = /(～\(∠・ω< \)⌒[★☆])|(Ciallo)|(Cia cia)|(Cia)|(llo)/g;

function colored(text) {
  let out = "";
  let last = 0;
  text.replace(TOKEN_RE, (m, kao, ciallo, ciacia, cia, llo, idx) => {
    out += esc(text.slice(last, idx));
    if (kao) out += `<span class="kao">${esc(kao)}</span>`;
    else if (ciallo) out += '<span class="cia">Cia</span><span class="llo">llo</span>';
    else if (ciacia) out += '<span class="cia">Cia cia</span>';
    else if (cia) out += '<span class="cia">Cia</span>';
    else if (llo) out += '<span class="llo">llo</span>';
    last = idx + m.length;
    return m;
  });
  out += esc(text.slice(last));
  return out;
}

function toast(msg) {
  let el = $(".toast");
  if (!el) {
    el = document.createElement("div");
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.classList.add("on");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove("on"), 1800);
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast("已复制");
  } catch {
    toast("复制失败，请手动选中");
  }
}

/* ------------------------------------------------------------ 视图切换 */

function setView(v, push = true) {
  if (!VIEWS.includes(v)) v = "random";
  state.view = v;
  $$(".tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.view === v));
  $$(".view").forEach((s) => s.classList.toggle("active", s.id === "view-" + v));
  if (push && location.hash !== "#" + v) history.replaceState(null, "", "#" + v);
  if (v === "gallery" && !state.galleryReady) {
    state.galleryReady = true;
    renderGallery(true);
  }
  window.scrollTo({ top: 0, behavior: "auto" });
}

function setupTabs() {
  $("#tabs").onclick = (e) => {
    const b = e.target.closest(".tab");
    if (b) setView(b.dataset.view);
  };
  window.addEventListener("hashchange", () => setView(location.hash.slice(1), false));
  setView(location.hash.slice(1) || "random", false);
}

/* ------------------------------------------------------------ 数据加载 */

async function loadJSON(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

async function boot() {
  try {
    const [meta, pool, gallery] = await Promise.all([
      loadJSON("./data/meta.json"),
      loadJSON("./data/pool.json"),
      loadJSON("./data/gallery.json"),
    ]);
    state.meta = meta;
    state.pool = pool;
    state.gallery = gallery;
  } catch (e) {
    console.error(e);
    $("#heroStats").innerHTML =
      '<p class="pg-empty">数据还没生成。先在项目根目录跑 <code>./install.sh</code> 或 <code>./serve.sh</code>。</p>';
    return;
  }

  fillHero();
  setupTheme();
  setupTabs();
  setupDraw();
  setupGallery();
  setupPlayground();
}

function fillHero() {
  const s = state.meta.stats;
  $("#statDocs").textContent = s.docs.toLocaleString();
  $("#statHits").textContent = s.hits.toLocaleString();
  $("#statNames").textContent = s.authors.toLocaleString();
}

/* ------------------------------------------------------------ 抽卡 */

const SUN_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>`;
const MOON_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>`;

function themeNow() {
  return document.documentElement.dataset.theme ||
    (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
}

function applyTheme(v) {
  document.documentElement.dataset.theme = v;
  const next = v === "dark" ? "light" : "dark";
  const btn = $("#themeToggle");
  btn.innerHTML = next === "light" ? SUN_SVG : MOON_SVG;
  const label = next === "light" ? "切换到日间" : "切换到夜间";
  btn.setAttribute("aria-label", label);
  btn.setAttribute("title", label);
}

function setupTheme() {
  const saved = localStorage.getItem("ciallo-theme");
  if (saved === "light" || saved === "dark") applyTheme(saved);
  else applyTheme(themeNow());
  $("#themeToggle").onclick = () => {
    const next = themeNow() === "dark" ? "light" : "dark";
    localStorage.setItem("ciallo-theme", next);
    applyTheme(next);
  };
}

/** 加权随机：score 越高越容易被抽中，但低的也有机会。 */
function pickWeighted(arr) {
  if (!arr._cum || arr._cum.length !== arr.length) {
    const cum = new Float64Array(arr.length);
    let acc = 0;
    for (let i = 0; i < arr.length; i++) {
      // 跨度越大越难被抽中：隔十几个字凑出来的「Cia…llo」读着太割裂
      const soft = 1 / (1 + (arr[i].span || 0) * 0.45);
      acc += Math.max(0.05, (arr[i].score ?? 0) + 1) * soft;
      cum[i] = acc;
    }
    arr._cum = cum;
    arr._total = acc;
  }
  const r = Math.random() * arr._total;
  let lo = 0, hi = arr.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (arr._cum[mid] < r) lo = mid + 1;
    else hi = mid;
  }
  return arr[lo];
}

function setupChips() {
  const wrap = $("#filterChips");
  const genres = ["", "诗", "词", "曲", "诗经", "楚辞"];
  genres.forEach((g) => {
    const b = document.createElement("button");
    b.className = "chip" + (g === "" ? " active" : "");
    b.textContent = g === "" ? "不限" : g;
    b.onclick = () => {
      $$(".chip", wrap).forEach((x) => x.classList.toggle("active", x === b));
      state.drawGenre = g;
      drawCard();
    };
    wrap.appendChild(b);
  });
}

function setupDraw() {
  $("#deckMore").onclick = drawCard;
  const card = $("#bigCard");
  card.onclick = () => state.current && copy(state.current.text);
  card.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      drawCard();
    }
  });
  setupChips();
  drawCard();
}

function deckPool() {
  return state.drawGenre ? state.pool.filter((r) => r.genre === state.drawGenre) : state.pool;
}

function drawCard() {
  const pool = deckPool();
  if (!pool.length) {
    $("#bigCard").innerHTML = '<p class="pg-empty">这个体裁下暂时没有数据。</p>';
    return;
  }
  const r = pickWeighted(pool);
  state.current = r;
  const card = $("#bigCard");
  card.innerHTML = `
    <div class="bc-orig">${esc(r.line)}</div>
    <div class="bc-line">${colored(r.text)}</div>
    <div class="bc-foot">
      <span class="bc-src">${esc(r.author || "佚名")}《${esc(r.title || "无题")}》</span>
      <span class="bc-tag">${r.wordish ? "成词 " + esc(r.pair) : "相隔 " + r.span + " 字"}</span>
    </div>`;
  card.classList.remove("is-in");
  void card.offsetWidth;
  card.classList.add("is-in");
}

/* ------------------------------------------------------------ 画廊 */

function setupGallery() {
  $("#search").oninput = (e) => {
    state.q = e.target.value.trim();
    renderGallery(true);
  };

  $("#sortGroup").onclick = (e) => {
    const b = e.target.closest(".pill");
    if (!b) return;
    state.sort = b.dataset.sort;
    $$("#sortGroup .pill").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery(true);
  };

  $("#genreGroup").onclick = (e) => {
    const b = e.target.closest(".pill");
    if (!b) return;
    state.genre = b.dataset.genre;
    $$("#genreGroup .pill").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery(true);
  };

  $("#dynastyGroup").onclick = (e) => {
    const b = e.target.closest(".pill");
    if (!b) return;
    state.dynasty = b.dataset.dynasty;
    $$("#dynastyGroup .pill").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery(true);
  };

  $("#btnMore").onclick = () => renderGallery(false);
}

const PAGE = 36;

function filtered() {
  let rows = state.gallery;
  if (state.genre) rows = rows.filter((r) => r.genre === state.genre);
  if (state.dynasty) rows = rows.filter((r) => r.dynasty === state.dynasty);
  if (state.q) {
    const q = state.q.toLowerCase();
    rows = rows.filter(
      (r) =>
        r.line.includes(state.q) ||
        (r.author || "").toLowerCase().includes(q) ||
        (r.title || "").toLowerCase().includes(q)
    );
  }
  if (state.sort === "heat") rows = [...rows].sort((a, b) => b.heat - a.heat);
  else if (state.sort === "score") rows = [...rows].sort((a, b) => b.score - a.score);
  else if (state.sort === "short") {
    rows = [...rows].sort(
      (a, b) => a.line.replace(/[^一-鿿]/g, "").length - b.line.replace(/[^一-鿿]/g, "").length
    );
  } else if (state.sort === "random") {
    rows = [...rows];
    for (let i = rows.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [rows[i], rows[j]] = [rows[j], rows[i]];
    }
  }
  return rows;
}

function renderGallery(reset) {
  const grid = $("#grid");
  if (reset) {
    state.shown = 0;
    grid.innerHTML = "";
  }
  const rows = filtered();
  const slice = rows.slice(state.shown, state.shown + PAGE);
  state.shown += slice.length;

  for (const r of slice) {
    const card = document.createElement("article");
    card.className = "card";
    card.innerHTML = `
      <div class="card-original">${esc(r.line)}</div>
      <div class="card-line">${colored(r.text)}</div>
      <div class="card-foot">
        <span class="card-title">${esc(r.author || "佚名")}《${esc(r.title || "无题")}》</span>
        <span class="card-score">${r.wordish ? "成词" : "跨度 " + r.span}</span>
      </div>`;
    card.onclick = () => copy(r.text);
    grid.appendChild(card);
  }

  $("#counter").textContent = `已显示 ${state.shown} / ${rows.length}`;
  $("#btnMore").hidden = state.shown >= rows.length;
  if (!rows.length) {
    grid.innerHTML = '<p class="pg-empty">没有匹配的句子，换个条件试试。</p>';
  }
}

/* ------------------------------------------------------------ 生成器 */

async function setupPlayground() {
  $("#btnSample").onclick = () => {
    $("#pgText").value = `我欲乘风归去，又恐琼楼玉宇。
一点寒芒先到，随后枪出如龙。
欲穷千里目，更上一层楼。
问君能有几多愁，恰似一江春水向东流。`;
  };
  $("#btnRun").onclick = runPlayground;
  $("#pgFull").onchange = runPlayground;
  setTimeout(runPlayground, 50);
}

async function runPlayground() {
  const text = $("#pgText").value.trim();
  const out = $("#pgOutput");
  if (!text) {
    out.innerHTML = '<p class="pg-empty">输入一点中文再试试。</p>';
    return;
  }
  const full = $("#pgFull").checked;
  out.innerHTML = '<p class="pg-empty">计算中…</p>';
  try {
    const r = await fetch("./api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, mode: full ? "full" : "match" }),
    });
    if (!r.ok) throw new Error(r.status);
    renderPlayground(await r.json());
  } catch (e) {
    out.innerHTML =
      '<p class="pg-empty">接口不可用（静态预览模式）。用 <code>./serve.sh</code> 启动完整服务后，这里可以逐字标注。</p>';
  }
}

function renderPlayground(data) {
  const out = $("#pgOutput");
  if (!data.items || !data.items.length) {
    out.innerHTML = '<p class="pg-empty">没有可以替换的字。</p>';
    return;
  }
  const box = document.createElement("div");
  for (const it of data.items) {
    const div = document.createElement("div");
    div.className = "pg-line";
    const cands = (it.options || [])
      .map(
        (o) =>
          `<div class="pg-cand"><span class="t">${esc(o.kind)}</span><span>${colored(o.text)}</span></div>`
      )
      .join("");
    div.innerHTML = `
      <div class="pg-src">${esc(it.text)}</div>
      <div class="pg-out">${colored(it.rendered)}</div>
      ${cands}
      ${annotHTML(it.cells)}`;
    box.appendChild(div);
  }
  out.innerHTML = "";
  out.appendChild(box);
}

function annotHTML(cells) {
  if (!cells || !cells.length) return "";
  const parts = cells.map((c) => {
    let cls = "";
    if (c.cia === 1) cls = "cia";
    else if (c.llo === 1) cls = "llo";
    const title = c.cia ? `声母 ${c.pinyin} · 可作 Cia` : c.llo ? `声母 ${c.pinyin} · 可作 llo` : c.pinyin;
    return `<span class="ch ${cls}" title="${esc(title)}">${esc(c.ch)}<span class="py">${esc(c.pinyin || "")}</span></span>`;
  });
  return `<div class="annot">${parts.join("")}</div>`;
}

/* ------------------------------------------------------------ 启动 */

boot();
