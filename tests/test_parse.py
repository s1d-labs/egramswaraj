"""Parsing tests on a saved GP page: fast, no network."""
import json
from datetime import date
from pathlib import Path

import family
import geotag

PAGES = Path(__file__).parent / "pages"


def test_gp_page_rows():
    d = geotag.parse_gp((PAGES / "gp-2024-273090.html").read_text(encoding="utf-8"))
    assert d["columns"][:3] == ["S.No", "Activity Code", "Activity Name"]
    rows = d["rows"]
    assert rows and all(r["activity_code"].isdigit() for r in rows)
    assert all(r["photo"].startswith("getMactionPhoto.do") for r in rows)
    assert all(r["lat"] and 6 < r["lat"] < 38 and 68 < r["lon"] < 98 for r in rows if r["lat"])
    assert [r["sno"] for r in rows] == list(range(1, len(rows) + 1))


def test_empty_page_gives_nothing():
    assert geotag.parse_gp("<html><body>No data</body></html>")["rows"] == []


class Site:
    def __init__(self, rows): self.content = json.dumps(rows).encode()
    def get(self, path): return self


def queued(item, rows):
    out = []
    geotag.run_item(geotag.LocalHub(), Site(rows), item, out.extend)
    return out


def test_monthly_run_goes_down_the_tree():
    assert family.monthly(date(2027, 3, 4)) == {"key": "year-2026-2027-2027m03", "payload": {"year": "2026-2027", "run": "2027m03"}}
    assert family.monthly(date(2027, 4, 4))["key"] == "year-2027-2028-2027m04"
    item = family.monthly(date(2026, 12, 4))
    for level, code in (("zp", 36), ("bp", 464), ("gl", 5424)):
        item, = queued(item, [{"code": code, "name": "N", "count": 3}, {"code": 1, "name": "none", "count": 0}])
        assert item["key"].startswith(level + "-2026-2027-36") and item["key"].endswith("-2026m12") and item["payload"]["run"] == "2026m12"
    gp, = queued(item, [{"code": 202752, "name": "Thallada", "count": 3}])
    assert gp["key"] == "gp-2026-202752-n3" and "run" not in gp["payload"] and gp["payload"]["start_year"] == "2026"


def test_first_run_keys_stay():
    zp, = queued({"key": "year-2024-2025", "payload": {"year": "2024-2025"}}, [{"code": 36, "name": "Telangana", "count": 3}])
    assert zp == {"key": "zp-2024-2025-36", "payload": {"year": "2024-2025", "state": 36, "state_name": "Telangana"}}
    gp, = queued({"key": "gl-2024-2025-36-5", "payload": {"year": "2024-2025", "state": 36, "bp": 5}}, [{"code": 7, "name": "G", "count": 2}])
    assert gp["key"] == "gp-2024-7"
