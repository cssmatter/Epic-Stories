# Instagram quote image campaign

100 finished 1080 × 1350 JPG quote images in `assets/bible-instagram/posts/`. Each contains text over original generated illustration. Ten underlying illustrations were generated with the built-in image generation tool; final layouts, quotes, and Scripture context were composed deterministically with Pillow. The image prompt set: Jesus with seniors, children and young adults in watercolor, golden cinematic and dark reflective scenes; generous upper space for typography; no generated text. Exact ten prompts were used during creation and are described by the artworks in `assets/bible-instagram/art/`.

Copy comes from the app's weekly lessons, exported to `data/bible-year/calendar.json`. The wording is original devotional reflection; the Scripture labels say “A reflection on” to avoid presenting a paraphrase as a direct Bible quote. `manifest.json` contains the exact visible wording and captions. At the owner's request, each future caption uses #Jesus #Bible #Trending #Instagram #BibleStudy. These are broad tags, not a claim that each is currently trending or will increase reach.

First image is manually published. Starting December 10, 2026 in America/New_York, the workflow attempts five posts per day at 8 AM, 11 AM, 2 PM, 5 PM and 8 PM Eastern time. It selects images 002–100, ending after the fourth slot of day 20. GitHub scheduled runs may be delayed. The automation is Instagram only and uses the existing God Is Greatest Instagram credentials. It has its own upload state and stops after image 100.

Rebuild locally with `python scripts/bible_instagram/build_posts.py` (Pillow required). Generated base art is committed to this repo so future rebuilds do not call a paid generator. The GitHub release `bible-instagram-100` hosts the finished public JPG files for Instagram's fetch endpoint.

The first sample and contact sheet should be visually reviewed on a phone. Captions contain the app name and a bio call to action. Instagram image captions do not guarantee clickable external links.
