# Lean Playground site

The landing page of [Lean Playground](https://sergii-ziborov.github.io/lean-playground-site/), an iPhone and iPad app
that teaches Lean 4 and runs Lean on the device. English at `/`, Russian at `/ru/`, with the privacy policy, terms of
use and support pages in both languages.

Plain HTML and CSS written by `build.py` (Python standard library only): no JavaScript, no external fonts, no
trackers. The numbers on the page, the course outline and the labs are read from the app's data files when the site is
built, and the screenshots come from the same frames as the App Store page.

    python3 build.py                                   # writes every page in place
    LP_SITE_BASE=https://example.org/ python3 build.py # another address (adds a CNAME file)

Lean Playground is not made or endorsed by the Lean FRO or the Mathlib community. App Store and the App Store badge
are trademarks of Apple Inc.
