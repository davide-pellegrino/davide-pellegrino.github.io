# davide-pellegrino.github.io

My personal website: one page for each market analysis and each research project, with charts, limits and code, and my CV.

The site builds itself. After each new analysis, and several times a day, a [workflow](.github/workflows/site.yml) looks at [event-window](https://github.com/davidepellegrino-stack/event-window), where I keep the code and results of the analyses. If something is new, it builds the pages, checks them in Chrome and publishes them. If a check fails, the previous version stays online.

No framework and no dependencies: Python's standard library, one stylesheet, one script and one self-hosted font.

## How a page is made

Each analysis folder holds a `site.json`:

```json
{
  "slug": "ecb-hike-days",
  "date": "2026-12-17",
  "theme": "Banks and credit",
  "title": "Banks lagged the market on 7 of 12 ECB rate rises",
  "number": "7 of 12",
  "number_label": "rate-rise days on which euro area banks lagged",
  "text": ["What happened.", "What the data shows.", "What it means."],
  "limits": "What the result does not show.",
  "chart": {
    "type": "column",
    "title": "What the chart measures",
    "unit": " pts",
    "decimals": 2,
    "source": "Yahoo Finance daily closes",
    "rows": [["21 Jul 2022", -0.29, 1], ["8 Sep 2022", 2.76, 0]]
  }
}
```

- `chart.type` is `bar`, `column` or `line`. Rows are `[label, value, highlighted]`. For a line, add `"series": ["Hardware", "Software"]` and use rows `[label, value, value]`.
- `publish_after` (for example `2026-12-24T15:00:00+01:00`) holds a page back until that time.
- `sources` is an optional list of `{"label", "url"}`.
- `event_study` (optional, `true` or `false`) says whether the page links to the method. By default it does when the script is called `event_study.py`.
- Without a valid `site.json`, the page is made from the row of the README table.

`python3 build.py --check path/to/site.json` says whether a file is ready.

The same data make the [feed](https://davide-pellegrino.github.io/feed/). `feed.xml` is for news readers, and visitors are sent to the page `/feed/`.

The icon is drawn on a 16 by 16 grid in `src/favicon.svg`. The ICO and PNG files next to it are the same drawing at the sizes that browsers, phones and search engines ask for.

## Projects and CV

`projects.json` holds the three research projects: each section has a heading, a text and a chart in the same format as above, with figures copied from the result tables of the project repositories.

Two of those pages open with a tool:

- `explorer` shows every breach of the five VaR models. Its data, `src/backtest.json`, come from `python3 backtest_data.py ../portfolio-risk-analyzer`, which stops if the breaches do not match the published backtest table.
- `cutoff` lets the reader refuse the riskiest loans and see the cost. It uses the decile table of credit-scoring-model.

`cv.json` and `cv.fr.json` hold the CV in English and French. `pictures.py` also prints both as PDFs, and stops if one does not fit on a single A4 page.

## Run it

```bash
git clone https://github.com/davidepellegrino-stack/event-window
python3 build.py event-window dist
python3 pictures.py dist   # link previews and CV PDFs, needs Chrome
python3 check.py dist
```

The font is [Archivo](https://github.com/Omnibus-Type/Archivo), under the SIL Open Font License.
