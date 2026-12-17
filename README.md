# Nursing Interview Prep

An independent review preview for nurses who want to practice for job interviews. Find questions for a nursing role, write down examples, rehearse out loud, and print or copy your notes. Notes stay in the browser. There is no recording or automated grading.

**Review site:** https://nursing-interview-prep-review.pages.dev/

The practice tools can be used from any country. The hospital directory and six employer guides are U.S.-specific; hiring processes and requirements vary. The prompts are original practice questions, not predictions or claims about what an employer will ask. Nothing here is clinical guidance.

## Build locally

`python3 build_gtm.py` builds `build/`. It downloads the five optimized images from the review site's `/photos/` directory so this source repo does not redistribute stock files. For an offline build, provide those files with `--photo-dir /path/to/photos`. Run `python3 -m http.server 8000 --directory build` and open `http://127.0.0.1:8000/`.

The generator writes static HTML, CSS and small browser-side tools. `brief.js` handles the questions and notes; `prep.js` handles the timer, examples and directory. The JSON files hold the practice content, sources and public CMS directory fields. Run `python3 check_gtm.py` to verify pages and practice flows; it needs Chrome Stable and Python's `websocket-client`. The output always includes noindex metadata and a noindex header for Cloudflare Pages. Nothing deploys automatically.

Photography is illustrative and credited on the [Sources & coverage page](https://nursing-interview-prep-review.pages.dev/sources/), under the [Pexels License](https://www.pexels.com/license/). The Barlow and Lora fonts have their own included licenses. The directory uses [CMS Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u), not live job listings.
