# The Revision Tax

[Data source](https://doi.org/10.25318/3610049101-eng) · [Methods](#how-i-ran-it) · [Run locally](#reproduce-it)

I compared 141 Canadian GDP forecasts using the figures available on each release date and their later revisions. The revised inputs slightly reduced average error. Excluding May 2020 reversed the result.

| Mean absolute error in monthly growth, percentage points | As published | With revised inputs |
| --- | ---: | ---: |
| All 141 forecasts | 0.5535 | 0.5456 |
| Excluding May 2020 | 0.404 | 0.417 |

On June 30, 2020, the latest estimate of April’s change in Canadian real GDP was −11.64%. In the November 2026 release, it was −10.66%. I used the full history available in each version, ending in April, to predict May.

One forecast said −16.97%. The other said −14.06%. The first estimate for May was **+4.55%**.

That’s my biggest improvement from using revised data. I got a little closer to zero while predicting a collapse in a month the economy grew. Just that one forecast saved 2.91 percentage points of absolute error. Across the other 140 forecasts combined, revisions cost me about 1.81 points.

I picked May because it had the biggest effect. I’d keep it in the headline result. I’d also want to know if the result depended on it.

## How I ran it

I used Statistics Canada’s [historical monthly GDP releases](https://doi.org/10.25318/3610049101-eng), all industries, seasonally adjusted, chained dollars. The November 30, 2026 download had 142 releases. Each pair of consecutive releases gave me one forecast, covering January 2015 through September 2026.

1. Take the most recent 61 monthly growth rates available on the release date. Fit a straight line predicting one month’s growth from the previous month’s growth, using 60 pairs.
2. Refit using the November 2026 version of those same months. The model can see revisions but can’t read past the original cutoff.
3. Score both against the first published monthly growth rate for the next reference month. Calculate both levels for that growth rate from the same release.

In 19 of the 141 comparisons the most recent growth rate even changed sign. I excluded exact zeros from that count.

This is a small autoregressive benchmark. My next question is whether the result changes if I predict the direction of growth instead of its size.

## Reproduce it

Download [table 36-10-0491-01 as a ZIP](https://www150.statcan.gc.ca/n1/tbl/csv/36100491-eng.zip). Keep it compressed. The script reads the roughly 10 GB CSV in a single pass. Use Python 3.10+ with an English locale.

```
python replay.py 36100491-eng.zip
python -m unittest
```

New releases will change the comparison. My ZIP’s SHA-256 was `c1991f4f2b49fc734122757f12288a1df7be86831235374459e3454c7082d9b5`.
