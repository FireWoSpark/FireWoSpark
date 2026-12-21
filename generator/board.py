"""Build the static status board: one page of issues, pull requests and the week's counts.

The page is a single HTML file with the data inside it. Filtering happens in
the browser, so GitHub Pages can serve it as it is. Repositories are the
account's public, non-fork repositories. The week is Monday 00:00 in
Asia/Shanghai through the moment the page is generated.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from generator import data
from generator.data import DataError

logger = logging.getLogger(__name__)

TZ = ZoneInfo("Asia/Shanghai")
PAGE_LIMIT = 5
OUT = Path("site")


def week_bounds(now: datetime | None = None) -> tuple[datetime, datetime]:
    """Monday 00:00 Asia/Shanghai, and the generation moment, both timezone-aware."""
    moment = (now or datetime.now(TZ)).astimezone(TZ)
    start = moment.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=moment.weekday())
    return start, moment


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _get(http, url: str, token: str, params: dict | None = None):
    response = data._request(http, "GET", url, token, params=params or {})
    if data._rate_limited(response):
        raise DataError("GitHub rate limit reached before the status board could be read. "
                        "Set GITHUB_TOKEN to raise the limit, or try again in an hour.")
    return response


def _pages(http, url: str, token: str, params: dict | None = None) -> list:
    items = []
    for page in range(1, PAGE_LIMIT + 1):
        query = dict(params or {}, per_page=100, page=page)
        response = _get(http, url, token, query)
        if response.status_code == 404:
            return items
        response.raise_for_status()
        batch = response.json()
        if not isinstance(batch, list):
            raise DataError(f"GitHub's answer for {url} was not a list.")
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def _labels(raw) -> list[dict]:
    labels = []
    for label in raw or []:
        if isinstance(label, dict) and label.get("name"):
            labels.append({"name": label["name"], "color": str(label.get("color") or "888888")})
        elif isinstance(label, str):
            labels.append({"name": label, "color": "888888"})
    return labels


def _item(repo: str, raw: dict) -> dict | None:
    pull = raw.get("pull_request")
    kind = "pr" if pull else "issue"
    state = raw.get("state") or "open"
    if kind == "pr" and state == "closed" and pull.get("merged_at"):
        state = "merged"
    title = (raw.get("title") or "").strip()
    if not title or not raw.get("html_url"):
        return None
    author = ((raw.get("user") or {}).get("login")) or ""
    return {
        "repo": repo,
        "kind": kind,
        "number": int(raw.get("number") or 0),
        "title": title,
        "state": state,
        "labels": _labels(raw.get("labels")),
        "author": author,
        "created": raw.get("created_at") or "",
        "updated": raw.get("updated_at") or "",
        "url": raw["html_url"],
        "comments": int(raw.get("comments") or 0),
    }


def _release(repo: str, raw: dict) -> dict | None:
    if raw.get("draft"):
        return None
    published = raw.get("published_at") or raw.get("created_at") or ""
    if not published or not raw.get("html_url"):
        return None
    return {
        "repo": repo,
        "name": (raw.get("name") or raw.get("tag_name") or "").strip(),
        "tag": raw.get("tag_name") or "",
        "published": published,
        "url": raw["html_url"],
    }


def _commit(repo: str, raw: dict) -> dict | None:
    commit = raw.get("commit") or {}
    author = commit.get("author") or {}
    date = author.get("date") or ""
    message = (commit.get("message") or "").splitlines()[0].strip()
    url = raw.get("html_url") or ""
    if not date or not url:
        return None
    login = ((raw.get("author") or {}).get("login")) or author.get("name") or ""
    return {
        "repo": repo,
        "sha": (raw.get("sha") or "")[:7],
        "message": message,
        "date": date,
        "url": url,
        "author": login,
    }


def _order(repos: list[dict], projects: list) -> list[dict]:
    preferred = []
    for project in projects or []:
        name = str(project.get("repo") or "").split("/")[-1]
        if name and name not in preferred:
            preferred.append(name)
    rank = {name: index for index, name in enumerate(preferred)}
    return sorted(repos, key=lambda repo: (rank.get(repo["name"], len(rank)), repo["name"].lower()))


def fetch_board(login: str, token: str, projects: list | None = None, now: datetime | None = None,
                http=requests) -> dict:
    """Read every public repository of the account and return the board payload."""
    start, moment = week_bounds(now)
    since = _iso(start)
    listed = _pages(http, f"{data.REST_URL}/users/{login}/repos", token, {"type": "owner", "sort": "updated"})
    if not listed and _get(http, f"{data.REST_URL}/users/{login}", token).status_code == 404:
        raise DataError(f"GitHub has no user '{login}'.")

    repos = []
    items = []
    releases = []
    commits = []
    for raw in listed:
        if raw.get("fork") or raw.get("private"):
            continue
        name = raw.get("name") or ""
        full = raw.get("full_name") or f"{login}/{name}"
        if not name:
            continue
        repos.append({
            "name": name,
            "full_name": full,
            "description": (raw.get("description") or "").strip(),
            "url": raw.get("html_url") or f"https://github.com/{full}",
        })
        for entry in _pages(http, f"{data.REST_URL}/repos/{full}/issues", token, {"state": "all", "sort": "updated"}):
            item = _item(name, entry)
            if item:
                items.append(item)
        for entry in _pages(http, f"{data.REST_URL}/repos/{full}/releases", token):
            release = _release(name, entry)
            if release:
                releases.append(release)
        for entry in _pages(http, f"{data.REST_URL}/repos/{full}/commits", token, {"since": since}):
            commit = _commit(name, entry)
            if commit:
                commits.append(commit)

    repos = _order(repos, projects or [])
    open_counts = {repo["name"]: {"issues": 0, "prs": 0} for repo in repos}
    for item in items:
        if item["state"] == "open" and item["repo"] in open_counts:
            open_counts[item["repo"]]["issues" if item["kind"] == "issue" else "prs"] += 1
    for repo in repos:
        repo["open_issues"] = open_counts[repo["name"]]["issues"]
        repo["open_prs"] = open_counts[repo["name"]]["prs"]

    return {
        "login": login,
        "generated": _iso(moment),
        "week": {
            "start": since,
            "end": _iso(moment),
            "label": f"{start.month}月{start.day}日 – {moment.month}月{moment.day}日",
        },
        "repos": repos,
        "items": items,
        "releases": releases,
        "commits": commits,
    }


def render_page(board: dict) -> str:
    """One HTML file: sidebar of repositories, the week's counts, and filterable cards."""
    payload = json.dumps(board, ensure_ascii=False).replace("<", "\\u003c")
    login = board.get("login") or ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{login} · 仓库状态</title>
  <style>
    :root {{
      --bg: #f2faf6;
      --ink: #10241c;
      --mute: #4d6b5e;
      --line: #cfe3d8;
      --card: #ffffff;
      --accent: #0d7a58;
      --accent-soft: #d7f3e8;
      --open: #0d7a58;
      --closed: #9a5b32;
      --merged: #3d5a80;
      --shadow: 0 10px 30px rgba(16, 36, 28, 0.06);
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; min-height: 100%; background: var(--bg); color: var(--ink); }}
    body {{
      font-family: "Avenir Next", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", sans-serif;
      line-height: 1.45;
    }}
    a {{ color: inherit; }}
    .shell {{ display: grid; grid-template-columns: 240px 1fr; min-height: 100vh; }}
    aside {{
      border-right: 1px solid var(--line);
      padding: 28px 18px;
      background: #e7f6ef;
      position: sticky;
      top: 0;
      height: 100vh;
      overflow: auto;
    }}
    .brand {{ margin: 0 0 6px; font-size: 13px; letter-spacing: 0.08em; color: var(--accent); }}
    h1 {{ margin: 0 0 22px; font-size: 22px; font-weight: 650; }}
    .repo {{
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
      width: 100%; margin: 0 0 6px; padding: 10px 12px; border: 0; border-radius: 12px;
      background: transparent; color: inherit; text-align: left; cursor: pointer; font: inherit;
    }}
    .repo:hover, .repo[aria-current="true"] {{ background: #fff; box-shadow: var(--shadow); }}
    .repo small {{ color: var(--mute); }}
    main {{ padding: 28px 32px 48px; }}
    .week {{ color: var(--mute); margin: 0 0 16px; }}
    .stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 22px; }}
    .stat {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 16px 18px; box-shadow: var(--shadow); }}
    .stat b {{ display: block; font-size: 28px; font-weight: 650; }}
    .stat span {{ color: var(--mute); font-size: 13px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 10px 16px; margin-bottom: 18px; align-items: center; }}
    .group {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
    .group em {{ font-style: normal; color: var(--mute); font-size: 13px; margin-right: 4px; }}
    .chip {{
      border: 1px solid var(--line); background: #fff; color: inherit; border-radius: 999px;
      padding: 5px 11px; font: inherit; cursor: pointer;
    }}
    .chip[aria-pressed="true"] {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    .cards {{ display: grid; gap: 12px; }}
    .card {{
      display: block; text-decoration: none; background: var(--card); border: 1px solid var(--line);
      border-radius: 16px; padding: 16px 18px; box-shadow: var(--shadow);
    }}
    .card:hover {{ border-color: var(--accent); }}
    .meta {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; color: var(--mute); font-size: 13px; }}
    .badge {{ border-radius: 999px; padding: 2px 8px; background: var(--accent-soft); color: var(--accent); }}
    .badge.closed {{ background: #f6e6db; color: var(--closed); }}
    .badge.merged {{ background: #e4ebf4; color: var(--merged); }}
    .title {{ margin: 0 0 10px; font-size: 18px; font-weight: 650; }}
    .labels {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .label {{ border-radius: 999px; padding: 2px 8px; font-size: 12px; color: #10241c; }}
    .empty {{ color: var(--mute); padding: 28px 4px; }}
    @media (max-width: 860px) {{
      .shell {{ grid-template-columns: 1fr; }}
      aside {{ position: static; height: auto; border-right: 0; border-bottom: 1px solid var(--line); }}
      .stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      main {{ padding: 20px 16px 36px; }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <aside>
      <p class="brand">{login}</p>
      <h1>仓库状态</h1>
      <nav id="repos"></nav>
    </aside>
    <main>
      <p class="week" id="week"></p>
      <section class="stats" id="stats"></section>
      <section class="filters" id="filters"></section>
      <section class="cards" id="cards"></section>
    </main>
  </div>
  <script id="board" type="application/json">{payload}</script>
  <script>
    const board = JSON.parse(document.getElementById("board").textContent);
    const state = {{ repo: "all", status: "open", kind: "all", label: "all" }};

    function inWeek(value) {{
      const time = Date.parse(value);
      return time >= Date.parse(board.week.start) && time <= Date.parse(board.week.end);
    }}
    function forRepo(entry) {{
      return state.repo === "all" || entry.repo === state.repo;
    }}
    function labelsInScope() {{
      const names = new Set();
      board.items.filter(forRepo).forEach(item => item.labels.forEach(label => names.add(label.name)));
      return Array.from(names).sort((a, b) => a.localeCompare(b, "zh"));
    }}
    function visibleItems() {{
      return board.items.filter(item => {{
        if (!forRepo(item)) return false;
        if (state.status === "open" && item.state !== "open") return false;
        if (state.status === "closed" && item.state === "open") return false;
        if (state.kind !== "all" && item.kind !== state.kind) return false;
        if (state.label !== "all" && !item.labels.some(label => label.name === state.label)) return false;
        return true;
      }});
    }}
    function weekStats() {{
      return {{
        issues: board.items.filter(item => forRepo(item) && item.kind === "issue" && inWeek(item.created)).length,
        prs: board.items.filter(item => forRepo(item) && item.kind === "pr" && inWeek(item.created)).length,
        releases: board.releases.filter(item => forRepo(item) && inWeek(item.published)).length,
        commits: board.commits.filter(item => forRepo(item) && inWeek(item.date)).length,
      }};
    }}
    function button(label, pressed, onClick) {{
      const node = document.createElement("button");
      node.type = "button";
      node.className = "chip";
      node.textContent = label;
      node.setAttribute("aria-pressed", pressed ? "true" : "false");
      node.addEventListener("click", onClick);
      return node;
    }}
    function renderRepos() {{
      const nav = document.getElementById("repos");
      nav.replaceChildren();
      const rows = [{{
        name: "all",
        title: "全部",
        open_issues: board.repos.reduce((sum, repo) => sum + repo.open_issues, 0),
        open_prs: board.repos.reduce((sum, repo) => sum + repo.open_prs, 0),
      }}].concat(board.repos);
      rows.forEach(repo => {{
        const node = document.createElement("button");
        node.type = "button";
        node.className = "repo";
        if (state.repo === repo.name) node.setAttribute("aria-current", "true");
        const title = document.createElement("span");
        title.textContent = repo.title || repo.name;
        const count = document.createElement("small");
        count.textContent = (repo.open_issues || 0) + " / " + (repo.open_prs || 0);
        node.append(title, count);
        node.addEventListener("click", () => {{
          state.repo = repo.name;
          state.label = "all";
          location.hash = "#/" + repo.name;
          render();
        }});
        nav.append(node);
      }});
    }}
    function renderStats() {{
      const stats = weekStats();
      const root = document.getElementById("stats");
      root.replaceChildren();
      [["issues", "本周 Issue"], ["prs", "本周 PR"], ["releases", "本周 Release"], ["commits", "本周 Commit"]].forEach(([key, label]) => {{
        const card = document.createElement("div");
        card.className = "stat";
        const value = document.createElement("b");
        value.textContent = String(stats[key]);
        const name = document.createElement("span");
        name.textContent = label;
        card.append(value, name);
        root.append(card);
      }});
      const selected = board.repos.find(repo => repo.name === state.repo);
      document.getElementById("week").textContent = "本周 " + board.week.label + (selected && selected.description ? " · " + selected.description : "");
    }}
    function renderFilters() {{
      const root = document.getElementById("filters");
      root.replaceChildren();
      const groups = [
        ["状态", [["open", "打开"], ["closed", "已关闭"], ["all", "全部"]], "status"],
        ["类型", [["all", "全部"], ["issue", "Issue"], ["pr", "PR"]], "kind"],
      ];
      groups.forEach(([title, options, key]) => {{
        const group = document.createElement("div");
        group.className = "group";
        const name = document.createElement("em");
        name.textContent = title;
        group.append(name);
        options.forEach(([value, label]) => {{
          group.append(button(label, state[key] === value, () => {{ state[key] = value; render(); }}));
        }});
        root.append(group);
      }});
      const labels = labelsInScope();
      if (labels.length) {{
        const group = document.createElement("div");
        group.className = "group";
        const name = document.createElement("em");
        name.textContent = "标签";
        group.append(name);
        group.append(button("全部", state.label === "all", () => {{ state.label = "all"; render(); }}));
        labels.forEach(label => {{
          group.append(button(label, state.label === label, () => {{ state.label = label; render(); }}));
        }});
        root.append(group);
      }}
    }}
    function inkFor(hex) {{
      const value = String(hex || "888888").replace("#", "");
      const red = parseInt(value.slice(0, 2), 16) || 0;
      const green = parseInt(value.slice(2, 4), 16) || 0;
      const blue = parseInt(value.slice(4, 6), 16) || 0;
      return (0.299 * red + 0.587 * green + 0.114 * blue) > 150 ? "#10241c" : "#ffffff";
    }}
    function stateLabel(value) {{
      return value === "open" ? "打开" : value === "merged" ? "已合并" : "已关闭";
    }}
    function renderCards() {{
      const root = document.getElementById("cards");
      root.replaceChildren();
      const items = visibleItems();
      if (!items.length) {{
        const empty = document.createElement("p");
        empty.className = "empty";
        empty.textContent = "当前筛选下没有 Issue 或 PR。";
        root.append(empty);
        return;
      }}
      items.forEach(item => {{
        const card = document.createElement("a");
        card.className = "card";
        card.href = item.url;
        card.target = "_blank";
        card.rel = "noreferrer";
        const meta = document.createElement("div");
        meta.className = "meta";
        const kind = document.createElement("span");
        kind.className = "badge" + (item.state === "open" ? "" : " " + item.state);
        kind.textContent = (item.kind === "pr" ? "PR" : "Issue") + " · " + stateLabel(item.state);
        const where = document.createElement("span");
        where.textContent = item.repo + " #" + item.number;
        const who = document.createElement("span");
        who.textContent = item.author;
        meta.append(kind, where, who);
        const title = document.createElement("p");
        title.className = "title";
        title.textContent = item.title;
        card.append(meta, title);
        if (item.labels.length) {{
          const labels = document.createElement("div");
          labels.className = "labels";
          item.labels.forEach(label => {{
            const chip = document.createElement("span");
            chip.className = "label";
            chip.textContent = label.name;
            chip.style.background = "#" + label.color;
            chip.style.color = inkFor(label.color);
            labels.append(chip);
          }});
          card.append(labels);
        }}
        root.append(card);
      }});
    }}
    function render() {{
      renderRepos();
      renderStats();
      renderFilters();
      renderCards();
    }}
    const fromHash = decodeURIComponent((location.hash || "").replace(/^#\\/?/, ""));
    if (fromHash === "all" || board.repos.some(repo => repo.name === fromHash)) state.repo = fromHash || "all";
    render();
  </script>
</body>
</html>
"""


def write_site(board: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    page = out_dir / "index.html"
    page.write_text(render_page(board), encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    (out_dir / "board.json").write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return page
