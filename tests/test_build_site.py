"""When a scan may be published.  Run: python tests/test_build_site.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import build_site  # noqa: E402

ALL = ("gazette", "hks", "hls", "college", "ash", "shorenstein", "fairbank", "newsletter", "suggested")

CASES = [
    # (what, events, failed sources, may be published)
    ("mid-term", 412, (), True),
    ("winter recess, 27 Dec 2026", 99, (), True),
    ("recess with one small calendar down, 18 Dec 2026", 120, ("fairbank",), True),
    ("one large calendar down", 250, ("gazette",), True),
    ("nothing read", 0, (), False),
    ("almost nothing read", 24, (), False),
    ("both law and Kennedy schools down", 300, ("hls", "hks"), False),
    ("both large calendars down", 130, ("gazette", "college"), False),
]


def test_cases():
    keep = build_site.DATA
    try:
        with tempfile.TemporaryDirectory() as tmp:
            build_site.DATA = Path(tmp)
            for what, n, down, want in CASES:
                scan = {"stats": {"events": n},
                        "sources": [{"id": s, "ok": s not in down, "error": "timeout" if s in down else None} for s in ALL]}
                (Path(tmp) / "events.json").write_text(json.dumps(scan), encoding="utf-8")
                assert build_site.check_scan(build_site.MIN_EVENTS) is want, what
    finally:
        build_site.DATA = keep


if __name__ == "__main__":
    test_cases()
    print("build checks passed")
