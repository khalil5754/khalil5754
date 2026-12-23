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

## Did I at least get the direction right?

Both versions got **103 of 141** months right. Calling growth every month would have got me 102. Each model caught just two of the 39 declines.

The forecasts disagreed twice. Here’s monthly growth in percent, rounded after scoring.

| Month | As published | With revised inputs | First estimate |
| --- | ---: | ---: | ---: |
| April 2020 | −1.273 | +0.173 | −11.638 |
| June 2025 | +0.063 | −0.031 | −0.079 |

Revisions cost me April 2020 and gave me June 2025. Both versions got 102 months right together and missed the same 37. I counted exactly zero as a separate direction. No first estimate was flat.

I resampled the monthly differences in correct calls together in six-month blocks, wrapping around at the end and trimming each draw to 141 months. The middle 95% of 10,000 draws ran from −2.13 to +2.13 percentage points in accuracy (revised minus original). Three- and twelve-month blocks gave the same endpoints. With only two disagreements, that range tells me little about how often revisions might matter in another sample.

## Would I have picked a different model?

Yes, by a hair. I compared the fitted model with a rule that simply repeats the last monthly growth rate. I used the same 141 cutoffs and first estimates for both.

| Mean absolute error in percentage points | As published | With revised inputs |
| --- | ---: | ---: |
| Fitted AR(1) | **0.55348** | 0.54564 |
| Repeat last month | 0.55621 | **0.54195** |

Both errors fell. The simpler rule gained enough to turn a 0.00273-point loss into a 0.00369-point win.

I dropped each month from scoring in turn, keeping the forecasts fixed. The ranking still flipped in 126 of 141 runs. Dropping May 2020 alone gave the fitted model both wins. So did dropping all of 2020.

Those runs share almost all their data. To gauge uncertainty, I calculated each month’s error gap (fitted minus simple) and resampled the **change in that gap** in six-month blocks. The average change was +0.00642 points, with a 95% bootstrap interval of −0.02547 to +0.03918. Both individual gaps also had intervals spanning zero. The ranking flipped in this sample, but I can’t say which rule forecasts better.

## Reproduce it

Download [table 36-10-0491-01 as a ZIP](https://www150.statcan.gc.ca/n1/tbl/csv/36100491-eng.zip). Keep it compressed. The script reads the roughly 10 GB CSV in a single pass. Use Python 3.10+ with an English locale.

```
python replay.py 36100491-eng.zip
python -m unittest
```

New releases will change the comparison. My ZIP’s SHA-256 was `c1991f4f2b49fc734122757f12288a1df7be86831235374459e3454c7082d9b5`.
