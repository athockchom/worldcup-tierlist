# World Cup 2026 Crest Tier List 🏆

Rank all 48 World Cup 2026 national team crests into tiers, right in your browser. Drag and drop crests from S-tier glory down to F-tier shame, then share a screenshot of your takes with your friends.

**▶️ Play it here: https://athockchom.github.io/worldcup-tierlist/**

## How it works

- Everything runs client-side in a single `index.html` — no server, no build step, no dependencies.
- All 48 crests are embedded directly in the page, so it loads instantly and works offline.
- Drag crests between tiers, rearrange within a tier, and export/share your final tier list.

## Rebuilding

`template.html` is the source template. The `fetch_*.py` scripts download crest artwork (see `manifest.json`) and inline it into the template to produce `index.html`.
