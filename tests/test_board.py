"""The status board: repository lists, the current week, and the static page."""

from datetime import datetime
from zoneinfo import ZoneInfo

from generator.board import fetch_board, render_page, week_bounds, write_site

TZ = ZoneInfo("Asia/Shanghai")


class Answer:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.headers = {}
        self.text = ""

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeHTTP:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs.get("params")))
        payload = self.routes.get(url)
        if payload is None:
            return Answer({"message": "Not Found"}, 404)
        return Answer(payload)


def sample_routes():
    return {
        "https://api.github.com/users/FireWoSpark/repos": [
            {"name": "solve-it", "full_name": "FireWoSpark/solve-it", "description": "索引",
             "html_url": "https://github.com/FireWoSpark/solve-it", "fork": False, "private": False},
            {"name": "innate-motion", "full_name": "FireWoSpark/innate-motion", "description": "剪视频",
             "html_url": "https://github.com/FireWoSpark/innate-motion", "fork": False, "private": False},
            {"name": "forked", "full_name": "FireWoSpark/forked", "fork": True, "private": False},
        ],
        "https://api.github.com/repos/FireWoSpark/solve-it/issues": [
            {"number": 1, "title": "打开的问题", "state": "open", "html_url": "https://github.com/FireWoSpark/solve-it/issues/1",
             "user": {"login": "FireWoSpark"}, "created_at": "2026-12-21T02:00:00Z", "updated_at": "2026-12-21T02:00:00Z",
             "comments": 1, "labels": [{"name": "idea", "color": "0d7a58"}]},
            {"number": 2, "title": "关掉的问题", "state": "closed", "html_url": "https://github.com/FireWoSpark/solve-it/issues/2",
             "user": {"login": "FireWoSpark"}, "created_at": "2026-12-01T02:00:00Z", "updated_at": "2026-12-02T02:00:00Z",
             "comments": 0, "labels": []},
        ],
        "https://api.github.com/repos/FireWoSpark/innate-motion/issues": [
            {"number": 4, "title": "打开的改动", "state": "open", "html_url": "https://github.com/FireWoSpark/innate-motion/pull/4",
             "user": {"login": "FireWoSpark"}, "created_at": "2026-12-20T02:00:00Z", "updated_at": "2026-12-20T03:00:00Z",
             "comments": 0, "labels": [{"name": "tool", "color": "9a5b32"}],
             "pull_request": {"merged_at": None}},
            {"number": 3, "title": "已合并的改动", "state": "closed", "html_url": "https://github.com/FireWoSpark/innate-motion/pull/3",
             "user": {"login": "FireWoSpark"}, "created_at": "2026-12-10T02:00:00Z", "updated_at": "2026-12-11T02:00:00Z",
             "comments": 2, "labels": [], "pull_request": {"merged_at": "2026-12-11T02:00:00Z"}},
        ],
        "https://api.github.com/repos/FireWoSpark/solve-it/releases": [
            {"name": "v0.1", "tag_name": "v0.1", "published_at": "2026-12-21T01:00:00Z",
             "html_url": "https://github.com/FireWoSpark/solve-it/releases/tag/v0.1", "draft": False},
        ],
        "https://api.github.com/repos/FireWoSpark/innate-motion/releases": [],
        "https://api.github.com/repos/FireWoSpark/solve-it/commits": [
            {"sha": "abcdef123", "html_url": "https://github.com/FireWoSpark/solve-it/commit/abcdef123",
             "commit": {"message": "记下一次尝试\n\n细节", "author": {"name": "innate", "date": "2026-12-21T04:00:00Z"}},
             "author": {"login": "FireWoSpark"}},
        ],
        "https://api.github.com/repos/FireWoSpark/innate-motion/commits": [],
    }


def test_the_week_starts_on_monday_in_shanghai():
    start, moment = week_bounds(datetime(2026, 12, 21, 14, 20, tzinfo=TZ))
    assert start == datetime(2026, 12, 21, 0, 0, tzinfo=TZ)
    assert moment.hour == 14


def test_the_board_keeps_public_repos_and_splits_issues_from_pull_requests():
    board = fetch_board("FireWoSpark", "tok", [{"repo": "FireWoSpark/innate-motion"}],
                        now=datetime(2026, 12, 21, 14, 20, tzinfo=TZ), http=FakeHTTP(sample_routes()))
    assert [repo["name"] for repo in board["repos"]] == ["innate-motion", "solve-it"]
    assert board["week"]["label"] == "12月21日 – 12月21日"
    kinds = {(item["repo"], item["kind"], item["state"], item["title"]) for item in board["items"]}
    assert ("solve-it", "issue", "open", "打开的问题") in kinds
    assert ("innate-motion", "pr", "merged", "已合并的改动") in kinds
    assert board["repos"][0]["open_prs"] == 1
    assert board["repos"][1]["open_issues"] == 1
    assert board["releases"][0]["tag"] == "v0.1"
    assert board["commits"][0]["message"] == "记下一次尝试"


def test_the_page_defaults_to_open_cards_and_names_every_repo():
    board = fetch_board("FireWoSpark", "tok", [], now=datetime(2026, 12, 21, 14, 20, tzinfo=TZ),
                        http=FakeHTTP(sample_routes()))
    html = render_page(board)
    assert 'status: "open"' in html
    assert "innate-motion" in html and "solve-it" in html
    assert "本周 Issue" in html and "本周 PR" in html and "本周 Release" in html and "本周 Commit" in html
    assert "打开的问题" in html and "idea" in html


def test_write_site_creates_the_page_and_the_payload(tmp_path):
    board = fetch_board("FireWoSpark", "tok", [], now=datetime(2026, 12, 21, 14, 20, tzinfo=TZ),
                        http=FakeHTTP(sample_routes()))
    page = write_site(board, tmp_path / "site")
    assert page.name == "index.html" and page.exists()
    assert (tmp_path / "site" / "board.json").exists()
    assert (tmp_path / "site" / ".nojekyll").exists()
