# Toronto’s electricity forecast

[Daily forecast](https://www.khalilnayef.ca/projects/toronto-hydro/) · [Methods](https://www.khalilnayef.ca/projects/toronto-hydro/#methods) · [Hourly errors](https://www.khalilnayef.ca/blog/adding-up-forecast-errors/) · [Run locally](#run-it-locally)

I forecast residential electricity use one day ahead. Across 5,088 hours, a gradient boosting model with weather forecasts reduced mean absolute error by 40.3% relative to the historical median for comparable hours.

The largest demand of the test period came on July 14 at 5 p.m. EST. I predicted 1,312 MWh. The meters recorded 1,532 MWh.

![July 14 hourly residential use peaked well above the forecast. The historical median was lower still.](july-14.svg)

I used the IESO's residential smart-meter totals for postal codes starting with M. The model produces 24 estimates per day. I kept the clock on EST year-round to match the meter files. This is an independent project and covers only part of Toronto Hydro's load.

## How far off was I?

I trained a gradient boosting model on 14,592 hours that were available before the cutoff. I tested it on 5,088 hours from January through July 2026.

| Plan | Mean absolute error in MWh | Hours I came up short | Loss per hour at 9 to 1 |
| --- | ---: | ---: | ---: |
| Typical hour | 67.85 | 3,267 | 457.74 |
| Weather model | 40.54 | 3,240 | 253.99 |
| Estimated 90th percentile | 47.65 | 1,663 | 145.18 |
| Upper end of the adjusted interval | 55.83 | 966 | 119.98 |

For the last column I charged myself nine points per MWh I was short and one for each extra MWh. I made those numbers up to see how much the decision depends on the cost of a mistake. Run `python score.py --ratio 3`, then add `--hot` to keep only the 158 hours when the forecast called for at least 25 degrees Celsius. The plan with the lowest cost changes.

## Run it locally

I used Python 3.13. From this folder, in a fresh virtual environment, run

    python -m pip install -r requirements.txt
    python check.py
    python test_daily.py
    python score.py
    python toronto.py predict 2026-07-14

The first check hides all meter readings that were unavailable at training time, refits the models and compares the results with the saved predictions. To replace those predictions run `python toronto.py train`. The CSVs are included, so you can reproduce the backtest offline.

To refresh the training data from the original sources, run `python toronto.py fetch` in a separate copy. It downloads about 530 MB and replaces the input and manifest.

## Inputs and data lineage

- [IESO hourly consumption by FSA](https://reports-public.ieso.ca/public/HourlyConsumptionByFSA/). Monthly v1 files, Feb 2024 through Jul 2026. Manifest stores SHA-256 and the archive listing date used as a proxy for publication. The input contains only hourly sums across published residential M prefixes, in MWh, plus premise counts and the number of published groups. IESO applies privacy and quality filters. There was a reporting change in February 2026. Coverage may change over time.
- [Open-Meteo Previous Runs](https://open-meteo.com/en/docs/previous-runs-api), GEM seamless at 43.65 N, 79.38 W. Forecast temperatures in degrees Celsius, previous_day2. Weather data via Open-Meteo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with 24 and 72 hour trailing means added. These fixed-lead forecasts come from multiple model runs and cannot verify exact operational feed arrival times.
- Fixed UTC-05:00 clock, hour start. No DST conversion. Output columns are measured MWh, archived temperature forecast, trailing temperature mean, month/weekend/hour median, calendar-only forecast, weather forecast, raw 10th/90th quantiles and adjusted bounds.

## Evaluation and limits

The median and point models use 14,592 published hours. The interval models reserve every fifth training week for calibration. No October to December 2025 labels are eligible. The first seven months of 2026 are the only test period. Temperatures beyond the training range and changing meter coverage require special review. Adjacent observations are dependent. The adjusted band is an empirical check and is unreliable on hot days. The daily job uses the same model and no LLM calls.

## Scoring a different day

Run python toronto.py forecast 2026-12-13 or substitute another date on or after January 1, 2026. Run after noon EST the previous day for a next-day projection. The command requests 96 hours of fixed-lead GEM forecasts, including history for rolling features. The forecast column is weather, in MWh. A status of review_heat or review_unseen_temperature signals extra scrutiny. If the forecast series is incomplete or unavailable the script returns only typical and a fallback status. This is an offline-trained model, so its relevance will decay. Retraining in production would require a new data cutoff, calibration window and evaluation period. The supplied December example is an unscored demonstration, not a live operational forecast.

## Issue and score daily forecasts

Run `python daily.py` daily around noon Toronto time, with a retry after 18:00. Use a persistent directory. Python reads the frozen training snapshot and requests fresh GEM inputs. The job only issues tomorrow's 24 hours, using the Toronto calendar for the target date and fixed EST for the meter clock. A missing forecast before 18:00 returns an error for retry. After 18:00 a missing forecast triggers a labelled median fallback with no weather or prediction interval.

Keep toronto-live.json between runs and back it up. It stores the first forecast for each date, a SHA-256 fingerprint of toronto.py and the input file, issue time, flags and numeric series in hour order. Actuals are saved separately by date, with the first-release archive hash and date. Only complete days are scored. To reproduce the site, calculate the mean of absolute hourly differences, the signed sum of forecast minus actual, and the share of readings inside inclusive bounds. Fallback days count towards overall accuracy but have no bands.

Run python test_daily.py to check repeat runs, local dates and incomplete files. Set CHECK_IESO=1 to include a July archive comparison. These tests use temporary or in-memory records and leave the live log alone.
