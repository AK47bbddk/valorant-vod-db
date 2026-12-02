"""Lightweight local Web UI server for searching Valorant Ranked VODs."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from valorant_vod_db.db import compute_stats, get_filter_options, search_videos

HTML_PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Valorant Ranked VOD Search DB (v1.1)</title>
  <style>
    :root { --bg: #0f1923; --card: #1b2733; --accent: #ff4655; --text: #ece8e1; --muted: #9aa5b1; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); }
    header { padding: 1.25rem 2rem; border-bottom: 1px solid #2b3a4a; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem; }
    h1 { margin: 0; font-size: 1.35rem; letter-spacing: 0.04em; }
    h1 span { color: var(--accent); }
    .stats { font-size: 0.85rem; color: var(--muted); }
    .filters { padding: 1rem 2rem; background: #14202c; display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; }
    select, input, button { padding: 0.5rem 0.75rem; border-radius: 6px; border: 1px solid #304254; background: var(--card); color: var(--text); font-size: 0.9rem; }
    button { background: var(--accent); border-color: var(--accent); cursor: pointer; font-weight: 600; }
    button.secondary { background: transparent; border-color: #455a70; }
    .grid { padding: 1.5rem 2rem; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.25rem; }
    .card { background: var(--card); border-radius: 10px; overflow: hidden; border: 1px solid #293847; display: flex; flex-direction: column; }
    .card img { width: 100%; aspect-ratio: 16/9; object-fit: cover; background: #0a1017; }
    .card-body { padding: 0.9rem; display: flex; flex-direction: column; gap: 0.5rem; flex: 1; }
    .card-title { font-size: 0.95rem; font-weight: 600; line-height: 1.35; color: var(--text); text-decoration: none; }
    .card-title:hover { color: var(--accent); }
    .badges { display: flex; flex-wrap: wrap; gap: 0.35rem; }
    .badge { font-size: 0.75rem; padding: 0.2rem 0.5rem; border-radius: 4px; background: #263646; color: #dbe2ea; }
    .badge.agent { background: #3b2229; color: #ff8f99; }
    .badge.map { background: #1e3545; color: #7cc4fa; }
    .badge.patch { background: #2c3322; color: #b7e18a; }
    .badge.unknown { opacity: 0.55; }
    .meta { margin-top: auto; font-size: 0.78rem; color: var(--muted); display: flex; justify-content: space-between; }
  </style>
</head>
<body>
  <header>
    <h1><span>VALORANT</span> Ranked VOD Search DB <small>(Immortal+ / Pro)</small></h1>
    <div class="stats" id="stats">Loading...</div>
  </header>
  <section class="filters">
    <select id="agent"><option value="">All Agents</option></select>
    <select id="map"><option value="">All Maps</option></select>
    <select id="patch"><option value="">All Patches</option></select>
    <select id="player"><option value="">All Players</option></select>
    <input id="query" type="text" placeholder="Title keyword..." />
    <button onclick="loadVideos()">Search</button>
    <button class="secondary" onclick="resetFilters()">Reset</button>
  </section>
  <main class="grid" id="results"></main>
  <script>
    async function init() {
      const [filters, stats] = await Promise.all([
        fetch('/api/filters').then(r => r.json()),
        fetch('/api/stats').then(r => r.json())
      ]);
      populate('agent', filters.agents);
      populate('map', filters.maps);
      populate('patch', filters.patches);
      populate('player', filters.players);
      const fr = stats.field_rates;
      document.getElementById('stats').textContent =
        `Total: ${stats.total_videos} VODs | Agent ${fr.agent.rate_pct}% | Map ${fr.map.rate_pct}% | Player ${fr.player.rate_pct}% | Patch ${fr.patch.rate_pct}%`;
      await loadVideos();
    }
    function populate(id, items) {
      const sel = document.getElementById(id);
      for (const item of items) {
        const opt = document.createElement('option');
        opt.value = item;
        opt.textContent = item;
        sel.appendChild(opt);
      }
    }
    function resetFilters() {
      for (const id of ['agent', 'map', 'patch', 'player', 'query']) document.getElementById(id).value = '';
      loadVideos();
    }
    async function loadVideos() {
      const params = new URLSearchParams();
      for (const id of ['agent', 'map', 'patch', 'player', 'query']) {
        const val = document.getElementById(id).value.trim();
        if (val) params.set(id, val);
      }
      const videos = await fetch('/api/videos?' + params.toString()).then(r => r.json());
      const grid = document.getElementById('results');
      if (!videos.length) {
        grid.innerHTML = '<p style="color:#9aa5b1">No matching VODs found.</p>';
        return;
      }
      grid.innerHTML = videos.map(v => {
        const conf = JSON.parse(v.confidence_json || '{}');
        const tsBadge = (v.start_sec !== null && v.start_sec !== undefined)
          ? `<span class="badge">Start: ${formatStartSec(v.start_sec)}</span>`
          : '';
        return `
          <article class="card">
            <a href="${v.url}" target="_blank" rel="noopener noreferrer">
              <img src="${v.thumbnail_url}" alt="${escapeHtml(v.title)}" loading="lazy" />
            </a>
            <div class="card-body">
              <a class="card-title" href="${v.url}" target="_blank" rel="noopener noreferrer">${escapeHtml(v.title)}</a>
              <div class="badges">
                <span class="badge agent ${v.agent === 'unknown' ? 'unknown' : ''}">Agent: ${escapeHtml(v.agent)} (${conf.agent || 'none'})</span>
                <span class="badge map ${v.map === 'unknown' ? 'unknown' : ''}">Map: ${escapeHtml(v.map)} (${conf.map || 'none'})</span>
                <span class="badge patch">Patch: ${escapeHtml(v.patch)}</span>
                <span class="badge ${v.player === 'unknown' ? 'unknown' : ''}">Player: ${escapeHtml(v.player)}</span>
                ${tsBadge}
              </div>
              <div class="meta">
                <span>${escapeHtml(v.channel)}</span>
                <span>${escapeHtml(v.published_at)} · ${Number(v.views).toLocaleString()} views</span>
              </div>
            </div>
          </article>
        `;
      }).join('');
    }
    function formatStartSec(sec) {
      const s = Number(sec);
      const m = Math.floor(s / 60);
      const rem = s % 60;
      return `${m}:${String(rem).padStart(2, '0')}`;
    }
    function escapeHtml(s) {
      return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }
    init();
  </script>
</body>
</html>
"""


def create_handler(db_path: Path):
    """Create an HTTP request handler bound to the given SQLite DB path."""

    class VodHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: object, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                body = HTML_PAGE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path == "/api/filters":
                self._send_json(get_filter_options(db_path))
                return

            if parsed.path == "/api/stats":
                self._send_json(compute_stats(db_path))
                return

            if parsed.path == "/api/videos":
                qs = parse_qs(parsed.query)
                results = search_videos(
                    db_path=db_path,
                    agent=qs.get("agent", [None])[0],
                    map_name=qs.get("map", [None])[0],
                    patch=qs.get("patch", [None])[0],
                    player=qs.get("player", [None])[0],
                    query=qs.get("query", [None])[0],
                    limit=int(qs.get("limit", ["100"])[0]),
                )
                self._send_json(results)
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return VodHandler


def run_server(db_path: Path, host: str = "127.0.0.1", port: int = 8765) -> None:
    """Start the local Web UI HTTP server."""
    server = ThreadingHTTPServer((host, port), create_handler(db_path))
    print(f"Serving Valorant VOD Search DB at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
