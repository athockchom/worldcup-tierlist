#!/usr/bin/env python3
"""Third pass: read each article's infobox 'Badge' parameter — the actual crest file."""
import json
import os
import re
import sys
import time
import urllib.parse

from fetch_crests import TEAMS, HEADERS, OUT, fetch, api_get

REDO = ["usa", "haiti", "panama", "jordan", "south-korea", "qatar",
        "cape-verde", "dr-congo", "morocco", "senegal", "uruguay",
        "scotland", "sweden", "switzerland", "turkey"]


def badge_from_wikitext(article):
    data = api_get({"action": "parse", "format": "json", "page": article,
                    "prop": "wikitext", "section": "0", "redirects": "1"})
    text = data["parse"]["wikitext"]["*"]
    m = re.search(r"\|\s*[Bb]adge\s*=\s*([^\|\n{}]+)", text)
    if not m:
        return None
    fname = m.group(1).strip()
    fname = re.sub(r"^\[\[(File|Image):", "", fname, flags=re.I).split("]]")[0]
    return fname.strip()


def file_url(title):
    if not title.lower().startswith("file:"):
        title = "File:" + title
    data = api_get({"action": "query", "format": "json", "prop": "imageinfo",
                    "iiprop": "url", "titles": title})
    page = next(iter(data["query"]["pages"].values()))
    return page["imageinfo"][0]["url"]


def main():
    teams = {t[0]: t for t in TEAMS}
    with open(os.path.join(os.path.dirname(OUT), "manifest.json")) as f:
        manifest = {m["slug"]: m for m in json.load(f)}
    failures = []
    for slug in REDO:
        _, name, conf, article = teams[slug]
        try:
            badge = badge_from_wikitext(article)
            if not badge:
                raise RuntimeError("no Badge param in infobox")
            url = file_url(badge)
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".png"
            for old in os.listdir(OUT):
                if os.path.splitext(old)[0] == slug:
                    os.remove(os.path.join(OUT, old))
            path = os.path.join(OUT, slug + ext)
            data = fetch(url, binary=True)
            if len(data) < 500:
                raise RuntimeError(f"suspiciously small ({len(data)}B) from {badge}")
            with open(path, "wb") as f:
                f.write(data)
            manifest[slug] = {"slug": slug, "name": name, "conf": conf,
                              "file": os.path.basename(path), "bytes": len(data), "src": url}
            print(f"OK   {name:<24} {os.path.basename(path):<20} {len(data)//1024:>5}KB  {badge}")
        except Exception as e:
            failures.append((name, str(e)))
            print(f"FAIL {name:<24} {e}")
        time.sleep(2.0)
    ordered = [manifest[t[0]] for t in TEAMS if t[0] in manifest]
    with open(os.path.join(os.path.dirname(OUT), "manifest.json"), "w") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)
    print(f"\nmanifest now has {len(ordered)}/48 teams; {len(failures)} failures")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
