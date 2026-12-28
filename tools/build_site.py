"""Assemble the static website in site/ for GitHub Pages (or any static host).

site/ = everything in web/ + the latest data/events.json. The GitHub Actions workflow
(.github/workflows/pages.yml) runs this after each scan and publishes site/.

Refuses to build (exit code 1) when the scan looks broken, so the site keeps yesterday's list
instead of showing an empty one.

    python tools/build_site.py [--min-events 25] [--ping-votes]
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
WEB, DATA, SITE = ROOT / "web", ROOT / "data", ROOT / "site"

# Only an almost empty scan counts as broken. Quiet weeks are normal: the calendars list about 400 events
# in mid-term but fewer than 100 over the winter recess, and a higher limit froze the site from 12 Dec 2026.
MIN_EVENTS = 25
# In each pair at least one calendar must have answered: the two richest in food, and the two largest.
NEEDED = (("hls", "hks"), ("gazette", "college"))


def check_scan(min_events):
    data = json.loads((DATA / "events.json").read_text(encoding="utf-8"))
    n, ok = data["stats"]["events"], [s["id"] for s in data["sources"] if s["ok"]]
    failed = [f'{s["id"]}: {s["error"]}' for s in data["sources"] if not s["ok"]]
    print(f"scan: {n} events, sources ok: {', '.join(ok)}" + (f"; FAILED: {failed}" if failed else ""))
    problems = [f"only {n} events (minimum {min_events})"] if n < min_events else []
    problems += [f"{a} and {b} both failed" for a, b in NEEDED if not ({a, b} & set(ok))]
    if problems:
        print("refusing to publish: " + "; ".join(problems))
    return not problems


def ping_votes():
    """Touch the Supabase votes table so a free project isn't paused for inactivity."""
    cfg = (WEB / "config.js").read_text(encoding="utf-8")
    url = re.search(r'supabaseUrl:\s*"([^"]*)"', cfg).group(1)
    key = re.search(r'supabaseAnonKey:\s*"([^"]*)"', cfg).group(1)
    if not (url and key):
        print("votes: not configured (config.js empty), skipping ping")
        return
    r = requests.get(url.rstrip("/") + "/rest/v1/votes?select=event_id&limit=1",
                     headers={"apikey": key, **({"Authorization": f"Bearer {key}"} if key.startswith("eyJ") else {})},
                     timeout=30)
    print(f"votes: Supabase answered {r.status_code}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-events", type=int, default=MIN_EVENTS)
    ap.add_argument("--ping-votes", action="store_true")
    args = ap.parse_args()
    if not check_scan(args.min_events):
        return 1
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(WEB, SITE)
    shutil.copy2(DATA / "events.json", SITE / "events.json")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")     # serve files as-is, no Jekyll processing
    print(f"built {SITE.relative_to(ROOT)}/ ({sum(1 for _ in SITE.rglob('*') if _.is_file())} files)")
    if args.ping_votes:
        try:
            ping_votes()
        except Exception as ex:                                  # a sleepy vote database must not block the site
            print("votes ping failed:", ex)
    return 0


if __name__ == "__main__":
    sys.exit(main())
