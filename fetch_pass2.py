#!/usr/bin/env python3
"""Second pass: for problem teams, list all images on the article and pick the crest."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from fetch_crests import TEAMS, API, HEADERS, OUT, fetch, api_get

# slugs that failed or got a flag instead of a crest
REDO = ["usa", "canada", "haiti", "panama", "jordan", "south-korea", "qatar",
        "cape-verde", "dr-congo", "morocco", "senegal", "uruguay", "austria",
        "scotland", "sweden", "switzerland", "turkey"]

BAD = re.compile(r"flag_of|kit_|kit\s|roundel|map|icon|wiki|question|commons-logo|sound|\.ogg|\.oga|stadium|trophy|cup(?!a)|pictogram|increase|decrease|steady|chart", re.I)
GOOD = [(r"crest", 6), (r"badge", 6), (r"national.*(football|soccer).*(logo|seal)", 6),
        (r"seal", 4), (r"logo", 4),
        (r"federation|association|f\.?a\.?|fútbol|futbol|football", 2)]


def list_images(article):
    data = api_get({"action": "query", "format": "json", "prop": "images",
                    "imlimit": "100", "redirects": "1", "titles": article})
    page = next(iter(data["query"]["pages"].values()))
    return [im["title"] for im in page.get("images", [])]


def score(title):
    t = title.lower()
    if BAD.search(t):
        return -100
    if not t.endswith((".svg", ".png")):
        return -100
    s = 0
    for pat, pts in GOOD:
        if re.search(pat, t):
            s += pts
    if t.endswith(".svg"):
        s += 1
    return s


def file_url(title):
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
        slug_, name, conf, article = teams[slug]
        try:
            imgs = list_images(article)
            ranked = sorted(imgs, key=score, reverse=True)
            best = ranked[0] if ranked and score(ranked[0]) > 0 else None
            print(f"--- {name}: top candidates: {ranked[:3]}")
            if not best:
                raise RuntimeError("no crest-like image found")
            url = file_url(best)
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".png"
            # remove any earlier download for this slug (may have different ext)
            for old in os.listdir(OUT):
                if os.path.splitext(old)[0] == slug:
                    os.remove(os.path.join(OUT, old))
            path = os.path.join(OUT, slug + ext)
            data = fetch(url, binary=True)
            if len(data) < 500:
                raise RuntimeError(f"suspiciously small ({len(data)}B) from {best}")
            with open(path, "wb") as f:
                f.write(data)
            manifest[slug] = {"slug": slug, "name": name, "conf": conf,
                              "file": os.path.basename(path), "bytes": len(data), "src": url}
            print(f"OK   {name:<24} {os.path.basename(path):<20} {len(data)//1024:>5}KB  {best}")
        except Exception as e:
            failures.append((name, str(e)))
            print(f"FAIL {name:<24} {e}")
        time.sleep(1.5)
    ordered = [manifest[t[0]] for t in TEAMS if t[0] in manifest]
    with open(os.path.join(os.path.dirname(OUT), "manifest.json"), "w") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)
    print(f"\nmanifest now has {len(ordered)}/48 teams; {len(failures)} failures")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
