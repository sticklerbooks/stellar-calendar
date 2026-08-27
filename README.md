# The Stellar Calendar

A calendar based on the visible stars. Twelve months, each beginning when its
star or asterism crosses due south at midnight; nine days to the week, named for
the Moon, the seven other planets, and the Sun. After forty weeks comes Orion,
the festival that ends the year at the Winter Solstice.

The app edition covers **Year 4819** — December 21, 2026 to December 21, 2027 —
and converts any date in either direction, from Year 1 onward.

## Contents

| Path | What it is |
|---|---|
| `web/` | The app: a static site, installable as a PWA |
| `web/wall.html` | The printable wall calendar — 15 pages, portrait letter |
| `web/img/` | The asterism photographs, sized for print (`wall/`) and screen (`app/`) |
| `web/data.js` | Generated: structure, meditations, and the almanac |
| `generate.py` | Builds `data.js` and `wall.html`; holds the calendar rules |
| `prep_images.py` | Renders the asterism plates from the source photographs |
| `make_icons.py` | Builds the home-screen icons from `web/img/app/orion.jpg` |
| `meditations/*.json` | The daily meditations, one file per month |
| `server.js`, `package.json` | Zero-dependency Node server |
| `test_app.js` | Runs the shipped `app.js` against a DOM stub and checks what it renders |

## Run locally

```bash
node server.js
```

Then open http://localhost:3000.

## Deploy to Railway

1. Push this folder to a GitHub repo, or run `railway up` from inside it.
2. In Railway, choose **New Project → Deploy from repo**. Node is detected and
   `npm start` runs the server. No environment variables are needed.
3. Open the deployed URL on your phone and use **Add to Home Screen**. It
   installs as an app and works offline after the first load.

## Printing the wall calendar

Open `web/wall.html` and print with **Portrait**, **Letter**, margins
**Default**, and **Background graphics ON** — the photographs and the shaded
rest days depend on it. Fifteen pages: cover, year index, twelve months, Orion.

## Regenerating

```bash
python generate.py
```

Rewrites `web/data.js` and `web/wall.html`. A self-check runs first and fails
loudly if the year boundaries stop tiling anywhere between Year 1 and Year 5200,
if the epoch drifts off December 21, 2793 BCE, if a month has the wrong number
of meditations, or if an Orion star is missing its text. Then:

```bash
node test_app.js
```

which loads the shipped `app.js` against a small DOM stub and asserts on what it
actually renders — the epoch, the era boundary, the leap year, and every view. To point the build at a
different year, change `WALL_YEAR`; to extend the moon-and-holiday almanac,
change `ALMANAC_FROM` / `ALMANAC_TO` and the holiday tables beneath them.

`prep_images.py` only needs rerunning if the source photographs change.
`make_icons.py` only needs rerunning if you want a different crop or source
photo for the home-screen icon (currently Orion's Belt, from `orion.jpg`).

## How the year is kept

- Twelve months: eight of three nine-day weeks (27 days), four of four weeks
  (36 days) — Gemini, Spica, Arcturus, and Altair. Three hundred sixty days.
- Orion closes the year with five more: Rigel, Betelgeuse, Bellatrix, Saiph,
  and Orion's Belt.
- **Rest days** are Jupiter Day, Neptune Day, and Sun Day.
- **Long years.** Orion runs to six days when the February that follows it is a
  leap February, the sixth day being Meissa. The extra day therefore falls in
  the December *before* the leap day. That year's Sirius 1 lands on December 22
  rather than December 21, the two calendars run one day apart through
  February 29, and they come back into step on March 1. Century years follow
  the Gregorian rule: 1900 brought no extra day of Orion, 2000 did.
- **Year 1** begins at the solar eclipse that fell on the winter solstice of
  **December 21, 2793 BCE**. Dates are proleptic Gregorian in astronomical year
  numbering, where year 0 is 1 BCE — so the count crosses the era boundary with
  no gap: December 31 of 1 BCE is Sirius 11 and January 1 of 1 CE is Sirius 12,
  both in Year 2793. Year 4819 opens on December 21, 2026.

All of this is arithmetic — `generate.py` and the app implement the same rules
independently, and the app needs no stored data to convert a date. Only the
moon phases and holidays are specific to the years the almanac covers.
