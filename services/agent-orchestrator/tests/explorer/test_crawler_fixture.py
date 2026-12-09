"""F-031 crawler -- slice tests over a real stdlib HTTP fixture site."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.explorer.crawler import CrawlConfig, canonicalize, crawl  # noqa: E402

from fixture_site import HttpSiteAdapter, serve_site, site20  # noqa: E402


def _by_url(result):
    return {row.url: row for row in result.rows}


def test_f031_ac1_twenty_pages_are_inventoried_in_depth_url_order():
    with serve_site() as base:
        result = crawl(CrawlConfig(entry_url=base), HttpSiteAdapter())

    rows = result.rows
    assert len(rows) == 20
    assert {row.url for row in rows} == {base + path for path in site20()}
    assert [(row.depth, row.url) for row in rows] == sorted(
        (row.depth, row.url) for row in rows
    )
    assert result.elapsed_ms < 120_000

    bad = _by_url(result)[base + "/error"]
    assert bad.state == "error"
    assert bad.status_code == 500

    duplicate = _by_url(result)[base + "/dup-b"]
    assert duplicate.state == "duplicate"
    assert duplicate.duplicate_of and duplicate.duplicate_of.endswith("/dup-a")

    ok = _by_url(result)[base + "/"]
    assert ok.state == "ok" and ok.depth == 0 and ok.status_code == 200


def test_f031_ac2_same_content_is_one_ok_row_and_one_duplicate_row():
    with serve_site() as base:
        result = crawl(CrawlConfig(entry_url=base), HttpSiteAdapter())
    duplicates = [row for row in result.rows if row.state == "duplicate"]
    assert len(duplicates) == 1
    assert duplicates[0].content_hash == _by_url(result)[duplicates[0].duplicate_of].content_hash


def test_f031_ac3_depth_and_page_caps_are_recorded():
    with serve_site() as base:
        shallow = crawl(CrawlConfig(entry_url=base, max_depth=0), HttpSiteAdapter())
        capped = crawl(CrawlConfig(entry_url=base, max_pages=3), HttpSiteAdapter())

    assert len(shallow.rows) == 1 and shallow.rows[0].depth == 0
    assert shallow.truncated_reason
    assert len(capped.rows) == 3
    assert capped.truncated_reason
    assert all(row.truncated_reason for row in capped.rows)


def test_f031_ac4_one_row_per_canonical_url():
    pages = {
        "/": {"title": "Home", "status": 200,
              "links": ["/page/01", "/page/01#top", "/page/01?b=2&a=1", "/page/01?a=1&b=2"]},
        "/page/01": {"title": "One", "status": 200, "links": []},
    }
    with serve_site(pages) as base:
        result = crawl(CrawlConfig(entry_url=base), HttpSiteAdapter())
    urls = [row.url for row in result.rows]
    assert len(urls) == len(set(urls))
    assert base + "/page/01" in urls
    assert base + "/page/01?a=1&b=2" in urls
    assert all("#" not in url for url in urls)

    assert canonicalize("http://Example.TEST:80/a/./b/../c?z=1&a=2#frag") == "http://example.test/a/c?a=2&z=1"
    assert canonicalize("http://example.test") == "http://example.test/"
    assert canonicalize("https://example.test/Path/") == "https://example.test/Path/"


def test_f031_ac5_off_origin_links_are_skipped_and_runs_are_deterministic():
    pages = {
        "/": {"title": "Home", "status": 200,
              "links": ["/only", "http://other.example/away"]},
        "/only": {"title": "Only", "status": 200, "links": []},
        "http://other.example/away": {"title": "Away", "status": 200, "links": []},
    }
    with serve_site(pages) as base:
        first = crawl(CrawlConfig(entry_url=base), HttpSiteAdapter())
        second = crawl(CrawlConfig(entry_url=base), HttpSiteAdapter())

    assert [row.url for row in first.rows] == [base + "/", base + "/only"]
    assert [row.as_payload() for row in first.rows] == [row.as_payload() for row in second.rows]


def test_f031_config_defaults_match_the_contract():
    config = CrawlConfig(entry_url="http://example.test/")
    assert (config.max_depth, config.max_pages) == (3, 100)
    assert config.include_iframes is False


def test_f031_design_order_crawl_port_entry_config_also_works():
    with serve_site({"http://x": {"title": "x", "status": 200, "links": []}}) as base:
        adapter = HttpSiteAdapter()
        result = crawl(adapter, base, CrawlConfig(entry_url=base, max_pages=1))
    assert result.rows and result.rows[0].url == base + "/"
