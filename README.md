# WordHunter website

Landing pages for WordHunter in the app's 11 languages (en, tr, de, es, fr, pt-BR, ru, ja, zh-Hans, ar, hi), published on GitHub Pages the same way as the Habitio site. Plain HTML, CSS and a small script, with no framework, build step or backend.

- `website/src/page.html`: the page template. Copy lives in `website/src/<lang>.json`; every file must have the same keys.
- `website/public/`: CSS, JS and images, copied as they are.
- `website/prepare.py`: renders `/` (EN) and `/<slug>/` for each other language (Arabic is `dir="rtl"`), with the language menu, canonical URLs, hreflang links (x-default = EN), sitemap and robots.txt for the given site URL.
- `website/tools/make_assets.py`: rebuilds `public/assets/` from the app repo's App Store screenshots (`AppStore/screenshots/1.1.0/<locale>`) and the app icon.
- `previews/`: full-page screenshots for review. They aren't published.

## Preview

```sh
python3 website/prepare.py --url https://ahmetozkanio.github.io/word-hunter --output /tmp/wh-site/word-hunter
python3 -m http.server 4180 --bind 127.0.0.1 --directory /tmp/wh-site
```

Open http://127.0.0.1:4180/word-hunter/. `prepare.py` refuses an output folder that already exists.

## Publish on GitHub Pages

The workflow targets a public `ahmetozkanio/word-hunter` repository and publishes to https://ahmetozkanio.github.io/word-hunter/.

1. Create the public repository and push this folder to its default branch.
2. In **Settings → Pages → Build and deployment → Source**, choose **GitHub Actions**.
3. Optional: to turn on Google Analytics, add the GA4 measurement ID (`G-…`) as the repository variable **GA_MEASUREMENT_ID** under **Settings → Secrets and variables → Actions → Variables**.
4. Run **Actions → Deploy WordHunter website → Run workflow**.

## Analytics

Without a measurement ID, the page has no analytics, cookies or banner. With one, visitors see a consent banner, and Google's gtag script loads only after they choose **Allow**. The choice is stored in `localStorage`, and a **Cookie settings** link in the footer reopens the banner.

## Search Console

`website/public/googlec8ae21e69f0ed9f8.html` is the same Google verification file Habitio uses, so the same Google account can verify the site:

1. In Search Console, add a **URL prefix** property: `https://ahmetozkanio.github.io/word-hunter/`.
2. Choose **HTML file** verification and press **Verify**. The file is already deployed.
3. Under **Sitemaps**, submit `sitemap.xml`.

## SEO

Each language page has its own title (60 characters or fewer) and meta description (155 or fewer), one H1, canonical and hreflang links (x-default = English), Open Graph and Twitter tags, and JSON-LD with `SoftwareApplication` and a `FAQPage` that matches the visible FAQ. The sitemap lists every language page with `lastmod` and its alternates. Don't add ratings or review counts to the JSON-LD.

## Checks

```sh
python3 -B -m unittest discover -s website/tests
node --check website/public/app.js
```

## Content notes

- Every claim comes from the App Store listing or the app's bundled data: thousands of English words (no exact figure: Word Lists shows 7,379 entries in 1.1.0), 20 words free and Pro removes the limit, 5 to 20 reviews a day, Safari save and highlight, sharing with a translation, Home Screen and Lock Screen widgets.
- The native Mac version isn't on the App Store yet (December 2026: the store lists only the iPhone/iPad app, "Designed for iPad" on Apple silicon Macs), so the Mac section says it's coming and the platform chips show only iPhone and iPad. When the Mac version ships, update `mac_*`, `hero_eyebrow`, the descriptions and the chips, and swap the HTML illustration for a real capture.
- The FAQ's offline answer follows the app: saved words and reviews are local, while new-word definitions come from online dictionaries (`WordInfoService.swift`).
- The hero background is a canvas copy of the app's launch screen word stream (`LaunchWordStreamView.swift`): 8 rows, 30 fps, paused offscreen or with reduced motion.
- The spaced repetition section uses the intervals in `WordHunter/Core/Enums/LearningLevel.swift` (0, 1, 2, 4, 7, 14 days, then mastered) and redraws the onboarding chart (`OnboardingRepetitionChartBackground.swift`) as SVG, revealed level by level when it scrolls into view. With reduced motion it shows the finished chart.
