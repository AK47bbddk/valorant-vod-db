let ALL_VIDEOS = [];

async function loadDataset() {
  if (window.location.protocol !== "file:") {
    try {
      const resp = await fetch("data/videos.json", { cache: "no-store" });
      if (resp.ok) {
        return await resp.json();
      }
    } catch (_err) {
      // Fallback to window.VOD_DB_DATA below
    }
  }
  if (window.VOD_DB_DATA) {
    return window.VOD_DB_DATA;
  }
  throw new Error("動画データの読み込みに失敗しました。");
}

function populateSelect(id, items) {
  const sel = document.getElementById(id);
  for (const item of items) {
    const opt = document.createElement("option");
    opt.value = item;
    opt.textContent = item;
    sel.appendChild(opt);
  }
}

function formatStartSec(sec) {
  const s = Number(sec);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  if (h > 0) {
    return `${h}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }
  return `${m}:${String(rem).padStart(2, "0")}`;
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function updateActiveFilterStyles() {
  for (const id of ["agent", "map", "patch", "player", "query"]) {
    const el = document.getElementById(id);
    if (!el) continue;
    el.classList.toggle("is-active", el.value.trim() !== "");
  }
}

function renderVideos() {
  updateActiveFilterStyles();
  const agent = document.getElementById("agent").value;
  const mapName = document.getElementById("map").value;
  const patch = document.getElementById("patch").value;
  const player = document.getElementById("player").value;
  const sortBy = document.getElementById("sort").value;
  const query = document.getElementById("query").value.trim().toLowerCase();

  let filtered = ALL_VIDEOS.filter((v) => {
    if (agent && v.agent !== agent) return false;
    if (mapName && v.map !== mapName) return false;
    if (patch && v.patch !== patch) return false;
    if (player && v.player !== player) return false;
    if (query) {
      const hay = `${v.title} ${v.player} ${v.channel} ${v.agent} ${v.map}`.toLowerCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  });

  if (sortBy === "views_desc") {
    filtered = [...filtered].sort((a, b) => (b.views || 0) - (a.views || 0));
  } else {
    filtered = [...filtered].sort((a, b) => {
      const d = String(b.published_at || "").localeCompare(String(a.published_at || ""));
      return d !== 0 ? d : (b.views || 0) - (a.views || 0);
    });
  }

  document.getElementById("resultCount").textContent =
    `${ALL_VIDEOS.length}件中 ${filtered.length}件を表示`;

  const grid = document.getElementById("results");
  if (!filtered.length) {
    grid.innerHTML = '<p class="empty-msg">条件に一致するVODが見つかりませんでした。</p>';
    return;
  }

  grid.innerHTML = filtered.map((v) => {
    const details = [
      v.player,
      v.agent,
      v.map,
      `Patch ${v.patch}`,
    ];
    if (v.start_sec !== null && v.start_sec !== undefined) {
      details.push(`開始 ${formatStartSec(v.start_sec)}`);
    }
    const safeUrl = escapeHtml(v.url);
    const safeThumb = escapeHtml(v.thumbnail_url);
    return `
      <article class="card">
        <a class="card-thumb" href="${safeUrl}" target="_blank" rel="noopener noreferrer">
          <img src="${safeThumb}" alt="${escapeHtml(v.title)}" loading="lazy" />
        </a>
        <div class="card-body">
          <a class="card-title" href="${safeUrl}" target="_blank" rel="noopener noreferrer">${escapeHtml(v.title)}</a>
          <p class="card-details">${details.map((item) => escapeHtml(item)).join(" / ")}</p>
          <div class="meta">
            <span>${escapeHtml(v.channel)}</span>
            <span>${escapeHtml(v.published_at)} ・ ${Number(v.views || 0).toLocaleString()}回視聴</span>
          </div>
        </div>
      </article>
    `;
  }).join("");
}

function resetFilters() {
  for (const id of ["agent", "map", "patch", "player", "query"]) {
    document.getElementById(id).value = "";
  }
  document.getElementById("sort").value = "date_desc";
  renderVideos();
}

async function init() {
  try {
    const data = await loadDataset();
    ALL_VIDEOS = Array.isArray(data) ? data : (data.videos || []);
    const updated = data.generated_at ? data.generated_at.slice(0, 10) : "-";
    document.getElementById("stats").textContent =
      `公開動画: ${ALL_VIDEOS.length}件 ｜ 最終更新: ${updated}`;

    const agents = [...new Set(ALL_VIDEOS.map((v) => v.agent))].sort();
    const maps = [...new Set(ALL_VIDEOS.map((v) => v.map))].sort();
    const patches = [...new Set(ALL_VIDEOS.map((v) => v.patch))].sort().reverse();
    const players = [...new Set(ALL_VIDEOS.map((v) => v.player))].sort((a, b) =>
      a.localeCompare(b, "ja", { sensitivity: "base" })
    );

    populateSelect("agent", agents);
    populateSelect("map", maps);
    populateSelect("patch", patches);
    populateSelect("player", players);

    for (const id of ["agent", "map", "patch", "player", "sort"]) {
      document.getElementById(id).addEventListener("change", renderVideos);
    }
    document.getElementById("query").addEventListener("keydown", (e) => {
      if (e.key === "Enter") renderVideos();
    });
    document.getElementById("searchBtn").addEventListener("click", renderVideos);
    document.getElementById("resetBtn").addEventListener("click", resetFilters);

    renderVideos();
  } catch (err) {
    document.getElementById("stats").textContent = "読み込みエラー";
    document.getElementById("results").innerHTML =
      `<p class="empty-msg">${escapeHtml(err.message)}</p>`;
  }
}

init();
