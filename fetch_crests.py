#!/usr/bin/env python3
"""Download 2026 World Cup national team crests from Wikipedia."""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

TEAMS = [
    # slug, display name, confederation, wikipedia article
    ("usa", "United States", "CONCACAF", "United States men's national soccer team"),
    ("mexico", "Mexico", "CONCACAF", "Mexico national football team"),
    ("canada", "Canada", "CONCACAF", "Canada men's national soccer team"),
    ("curacao", "Curaçao", "CONCACAF", "Curaçao national football team"),
    ("haiti", "Haiti", "CONCACAF", "Haiti national football team"),
    ("panama", "Panama", "CONCACAF", "Panama national football team"),
    ("australia", "Australia", "AFC", "Australia men's national soccer team"),
    ("iran", "Iran", "AFC", "Iran national football team"),
    ("iraq", "Iraq", "AFC", "Iraq national football team"),
    ("japan", "Japan", "AFC", "Japan national football team"),
    ("jordan", "Jordan", "AFC", "Jordan national football team"),
    ("south-korea", "South Korea", "AFC", "South Korea national football team"),
    ("qatar", "Qatar", "AFC", "Qatar national football team"),
    ("saudi-arabia", "Saudi Arabia", "AFC", "Saudi Arabia national football team"),
    ("uzbekistan", "Uzbekistan", "AFC", "Uzbekistan national football team"),
    ("algeria", "Algeria", "CAF", "Algeria national football team"),
    ("cape-verde", "Cape Verde", "CAF", "Cape Verde national football team"),
    ("dr-congo", "DR Congo", "CAF", "DR Congo national football team"),
    ("egypt", "Egypt", "CAF", "Egypt national football team"),
    ("ghana", "Ghana", "CAF", "Ghana national football team"),
    ("ivory-coast", "Ivory Coast", "CAF", "Ivory Coast national football team"),
    ("morocco", "Morocco", "CAF", "Morocco national football team"),
    ("senegal", "Senegal", "CAF", "Senegal national football team"),
    ("south-africa", "South Africa", "CAF", "South Africa national soccer team"),
    ("tunisia", "Tunisia", "CAF", "Tunisia national football team"),
    ("argentina", "Argentina", "CONMEBOL", "Argentina national football team"),
    ("brazil", "Brazil", "CONMEBOL", "Brazil national football team"),
    ("colombia", "Colombia", "CONMEBOL", "Colombia national football team"),
    ("ecuador", "Ecuador", "CONMEBOL", "Ecuador national football team"),
    ("paraguay", "Paraguay", "CONMEBOL", "Paraguay national football team"),
    ("uruguay", "Uruguay", "CONMEBOL", "Uruguay national football team"),
    ("new-zealand", "New Zealand", "OFC", "New Zealand men's national football team"),
    ("austria", "Austria", "UEFA", "Austria national football team"),
    ("belgium", "Belgium", "UEFA", "Belgium national football team"),
    ("bosnia", "Bosnia & Herzegovina", "UEFA", "Bosnia and Herzegovina national football team"),
    ("croatia", "Croatia", "UEFA", "Croatia national football team"),
    ("czechia", "Czechia", "UEFA", "Czech Republic national football team"),
    ("england", "England", "UEFA", "England national football team"),
    ("france", "France", "UEFA", "France national football team"),
    ("germany", "Germany", "UEFA", "Germany national football team"),
    ("netherlands", "Netherlands", "UEFA", "Netherlands national football team"),
    ("norway", "Norway", "UEFA", "Norway national football team"),
    ("portugal", "Portugal", "UEFA", "Portugal national football team"),
    ("scotland", "Scotland", "UEFA", "Scotland national football team"),
    ("spain", "Spain", "UEFA", "Spain national football team"),
    ("sweden", "Sweden", "UEFA", "Sweden national football team"),
    ("switzerland", "Switzerland", "UEFA", "Switzerland national football team"),
    ("turkey", "Türkiye", "UEFA", "Turkey national football team"),
]

API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "WorldCupTierList/1.0 (personal project)"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crests")


def fetch(url, binary=False):
    """GET with retries and backoff for 429/5xx."""
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            return body if binary else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 4:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def api_get(params):
    return fetch(API + "?" + urllib.parse.urlencode(params))


def get_image(article):
    """Return (image_url, wiki_file_title) for the article's page image."""
    data = api_get({
        "action": "query", "format": "json", "prop": "pageimages",
        "piprop": "original|thumbnail|name", "pithumbsize": "400",
        "pilicense": "any", "redirects": "1", "titles": article,
    })
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    orig = page.get("original", {}).get("source")
    thumb = page.get("thumbnail", {}).get("source")
    return orig or thumb, page.get("pageimage", "?")


def main():
    manifest = []
    failures = []
    for slug, name, conf, article in TEAMS:
        try:
            url, img_title = get_image(article)
            if not url:
                raise RuntimeError("no pageimage found")
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".png"
            path = os.path.join(OUT, slug + ext)
            data = fetch(url, binary=True)
            if len(data) < 500:
                raise RuntimeError(f"suspiciously small file ({len(data)} bytes)")
            with open(path, "wb") as f:
                f.write(data)
            manifest.append({"slug": slug, "name": name, "conf": conf,
                             "file": os.path.basename(path), "bytes": len(data), "src": url})
            print(f"OK   {name:<24} {os.path.basename(path):<20} {len(data)//1024:>5}KB  {img_title}")
        except Exception as e:
            failures.append((name, str(e)))
            print(f"FAIL {name:<24} {e}")
        time.sleep(1.0)
    with open(os.path.join(os.path.dirname(OUT), "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"\n{len(manifest)}/48 downloaded, {len(failures)} failures")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
