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

## Two calls before the numbers come out

On December 29, 2026 I froze these forecasts of monthly real GDP growth. I knew [Statistics Canada’s advance estimate for November](https://www150.statcan.gc.ca/n1/daily-quotidien/261223/dq261223a-eng.htm) was **−0.1%**. Both fits went the other way. December is the cleaner test because its advance estimate was still to come.

| Model | November 2026 | December 2026 |
| --- | ---: | ---: |
| Least squares | +0.1913% | +0.1877% |
| Theil–Sen | +0.2261% | +0.2318% |
| Repeat October | +0.2030% | +0.2030% |

I used 120 growth pairs through October from the December 23 release. Each model feeds its November prediction straight back into the same line for December. I’ll score absolute error and direction against the first official release for each month. Two calls can settle a bet, but they won’t tell me which model is better in general.

[`forward.py`](forward.py) records the calls to ten decimals. Run `python forward.py 36100491-eng.zip` as the historical table catches up. It checks the original 122 GDP levels before scoring and leaves missing outcomes open. To reproduce the calls now, use `python forward.py 36100434-eng.zip` with the December 23 [current table](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610043401) (vector `v65201210`). A newer vintage won’t pass the input check.

### What did waiting one more release buy me?

I replayed the December approach for 140 targets from February 2015 through September 2026. For each target I made a two-step forecast, then used the next release twice. First I refit on the same months to isolate revisions. Then I rolled the 120 pairs forward one month and made a one-step forecast. All three calls face the same first estimate.

| Mean absolute error saved, percentage points | Revisions alone | Rolling forward after revisions | Total (adjusted interval) | Months improved |
| --- | ---: | ---: | ---: | ---: |
| Least squares | −0.00264 | +0.06962 | +0.06698 (−0.20985 to +0.45634) | 67/140 |
| Theil–Sen | −0.00124 | +0.01019 | +0.00896 (−0.02102 to +0.05741) | 74/140 |
| Repeat last month | −0.00665 | +0.14991 | +0.14326 (−0.06131 to +0.64696) | 65/140 |

Updating least squares saved **22.72 points on June 2020 alone**. Take that month out of scoring and the update costs 0.096 points per forecast. I picked June because it moved the result most. Excluding all 2020 targets, updating raised average error slightly for all three rules.

I resampled paired monthly gains in six-month blocks 50,000 times, adjusting for nine comparisons across the three rules and three gains (5% Bonferroni). The intervals cover the full sample only. I’ll keep the December calls frozen.

**Can I tell when to update?** I took the median of the 121 growth rates available when I made each two-step forecast. One release later I accepted the new forecast only if it was closer to that original median. I tried this after seeing the results above.

| Across 140 months | Updates accepted | Picked the smaller error | Mean absolute error saved vs never updating | vs always updating | vs forecasting the median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Least squares | 45 | 60 | +0.16044 | +0.09346 | +0.01516 |
| Theil–Sen | 19 | 57 | −0.00301 | −0.01196 | +0.00093 |
| Repeat last month | 79 | 88 | +0.19245 | +0.04920 | −0.03867 |

With least squares I picked the worse forecast **80 times** and still came out ahead. Rejecting May 2020’s update saved 15.85 points. Without May, always updating wins. Accepting June’s saved 22.72 points. Without June, never updating wins.

For repeat last month, I picked the better forecast 62.9% of the time (adjusted interval 51.4% to 74.3%). Simply forecasting the median still did better on average. That gap is uncertain. Of the nine error differences in percentage points, only the small Theil–Sen loss against never updating excluded zero (−0.00605 to −0.00048). I used the same block resampling, adjusting across those nine differences and three success rates. There were no ties.

**What if I split GDP into goods and services?** I kept the same rule for choosing which month’s growth to repeat. Each sector got its own median and first estimates. Both matched all 142 national release dates and cutoffs.

| Sector | Better choice out of 140 | Error saved vs always updating | Error saved vs forecasting the median |
| --- | ---: | ---: | ---: |
| Goods (T002) | 87 | +0.17607 (+0.01371 to +0.41882) | −0.11408 (−0.21821 to −0.01227) |
| Services (T003) | 94 | +0.00005 (−0.17523 to +0.10409) | −0.03726 (−0.18015 to +0.07240) |

For goods, I could use the median to decide when to update and beat always updating. I did even better just using the median as my forecast. Dropping 2020 from scoring left both gaps much the same (+0.130 and −0.112 percentage points).

I paired the sectors by month. None of the differences between sectors excluded zero. The intervals use the same block method, adjusting for the success rate and three error comparisons in each sector and their four differences. The sectors share shocks and dates with the national series. This is an exploratory check.

**Would hindsight change my mind?** I rebuilt each pair of forecasts from the November 2026 vintage, stopping at the same two cutoffs. I recalculated the median at the earlier cutoff and kept the first release as the answer. In both sectors the median still beat selective updating, which still beat always updating.

That hides **104 changed decisions**. I tried using hindsight only to pick between the two forecasts I actually had at the time.

| Sector | Changed choices | Helped | Hurt | Mean error saved across all 140 months, percentage points |
| --- | ---: | ---: | ---: | ---: |
| Goods | 57 | 25 | 32 | −0.01637 (−0.09714 to +0.06274) |
| Services | 47 | 20 | 27 | −0.01198 (−0.04026 to +0.01542) |

Only four switches came from 2020. I can’t tell whether the extra error would persist. I used the same block method and adjusted for six comparisons. In each sector I tested the effect of changing the choice alone and how rebuilding both forecasts changed the two error gaps in the previous table.

**How many changes disappear by the twelfth release?** For March 2016 goods GDP, I’d have accepted the update. Rebuilding the choice from releases 1–3 said to keep the old forecast. Releases 4–10 said to update, 11 said to keep it, and 12 said to update again.

I followed the same 129 target months through October 2025 in both sectors. Release 0 is the day I could first update. Even then, rebuilding the older forecast from that day’s data can change the choice. Release 1 contains the first estimate, which I kept out of the decision.

| Sector | Different on update day | Ever different through release 12 | Still different at 12 | Back to the original choice at 12 after a switch |
| --- | ---: | ---: | ---: | ---: |
| Goods | 14 | 69 | 47 | 22 |
| Services | 12 | 66 | 39 | 27 |

Comparing just the original choice and release 12 missed changes in **49 of 258 decisions** (19.0%, approximate 95% interval 14.7% to 23.6%). I resampled 12-month blocks of target months 50,000 times, keeping both sectors and each month’s full history together.

**Did those 49 decisions matter?** In March 2016 alone, the temporary switches added 0.612 percentage points of absolute error in goods and saved 0.223 in services. Leave that month out and the average effect in goods changes sign.

I scored each choice using the two original forecasts and the first estimate. I gave releases 0–11 equal weight, including days when the choice stayed put. Release 12 only tells me which switches disappeared. I added up the size of every change in absolute error, counting a point saved and a point lost as two points of movement. Temporary switches accounted for **17.5% of that movement in goods and 26.5% in services**.

| Error from temporary switches, averaged over all 129 months (percentage points) | Saved | Added | Net saved (adjusted interval) | Net saved without March 2016 |
| --- | ---: | ---: | ---: | ---: |
| Goods | 0.00979 | 0.01010 | −0.00031 (−0.01646 to +0.01405) | +0.00446 |
| Services | 0.00262 | 0.00520 | −0.00258 (−0.00811 to +0.00317) | −0.00434 |

March 2016 had the largest effect in both sectors, so I picked it after seeing the results. Both net intervals include zero using the same 12-month blocks and a 5% Bonferroni adjustment across the two sectors. This measures how the score depends on which release I open. I couldn’t have known which switches would disappear when making the forecast.

**Can a month that never switched decide the winner?** In services, selective updating beat always updating by just 0.00106 percentage points of mean absolute error over the 129 months. Let revised data pick between the same two original forecasts and always updating wins at releases 2–12. The median forecast still beats both. In goods the order never changes.

I split the services switches into two groups. Changing only the choices that returned to the original by release 12 flipped the ranking at releases 2–11. Changing only the choices still different at 12 flipped it at 2–12. Either group could erase that tiny lead.

Then I left each month out of scoring in turn. **April 2020 was the only omission that put selective updating ahead throughout.** It lost 8.16 points that month and never changed its choice. Keeping every 2020 decision fixed still produced all 11 reversals. Removing 2020 from scoring erased them all. I kept the training histories intact either way.

These are repeated scores on the same months. All 14 services intervals against always updating include zero. I used 50,000 draws of 12-month blocks, adjusting across both sectors and all 14 comparisons per sector. Run `python switch_ranks.py 36100491-eng.zip`.

**How much should one bad forecast count?** I kept all 129 months and capped each forecast’s absolute error before comparing the two. With a one-point cap, a miss of four points costs the same as a miss of one.

| Services GDP | Real-time error saved by selective updating (percentage points) | Winner across the original choices and 13 replays |
| --- | ---: | --- |
| Cap at 1 point | +0.03291 | Selective every time |
| Cap at 10 points | −0.01089 | Always update every time |
| No cap | +0.00106 | Depends on the release |

In April 2020 the two errors were 9.70 points for selective updating and 1.54 for always updating. In May they were 11.55 and 13.09. A ten-point cap counts the entire April loss and wipes out the May gain. The real-time lead changes hands at **8.294 and 12.954 points** as I raise the cap from one. I found the crossings by tracing the straight lines between successive error sizes.

At one point the real-time interval is +0.00383 to +0.06199, adjusting for the two sectors. I chose that example after seeing the scores. Allowing for the whole range of caps widens the services band to **±0.12043** around each estimate, enough to include zero at one point. I took the largest absolute change anywhere on each real-time curve in each of 50,000 paired 12-month block resamples and used the 97.5th percentile per sector.

**How long does a bad forecast stay with you?** Starting in February 2020 I picked whichever rule had the lower total absolute error over the previous 60 months. Ties went to always updating. For services I switched to always updating in May 2020 and stayed there through April 2025. The moment April 2020 dropped out, I switched back.

I removed one score at a time from each comparison, leaving the forecasts alone. **Only April 2020 changed any services decisions. It changed 60 of them.** With three or four years of history, the switch lasted exactly three or four years.

Then I capped past errors at the 90th percentile of both rules’ errors pooled within each window. Each month I used only first estimates already public and scored the next forecast in full. Over the same 80 months through September 2026, the capped version picked selective updating every time. Only 29 of the 60 disagreements with the five-year rule produced different errors.

| Services forecast | Mean absolute error (percentage points) |
| --- | ---: |
| Pick using five years of full errors | 0.73009 |
| Pick using capped errors or stick with selective updating | 0.64936 |
| Always update | 0.62864 |
| Forecast the historical median | 0.60063 |

The cap saved 0.08073 points against the five-year rule but gave me nothing over sticking with selective updating. The approximate adjusted interval barely cleared zero (+0.00032 to +0.22289). Both shorter windows included zero. I resampled the resulting error differences in 12-month blocks 50,000 times, adjusting for three windows and two sectors. The windows overlap and I designed this check after seeing April’s miss. Run `python rule_memory.py 36100491-eng.zip`.

**Does it matter if I save my old forecasts?** For goods, I’d have made the same call 79 times out of 80. The exception nearly doubled my error.

On June 30, 2020, I could pick a rule for May using five years of saved forecasts. Or I could recreate those forecasts from the GDP history published that day, stopping at each original cutoff. I kept the first estimates as answers and gave both rules the same two forecasts for May.

| Goods track record | Selective rule’s total lead over 60 months | Absolute error for May 2020 |
| --- | ---: | ---: |
| Saved forecasts | +4.989 | 12.53 |
| Rebuilt on June 30 | −1.808 | 24.92 |
| Rebuilt with November 2026 hindsight | −0.008 | 24.92 |

All figures are percentage points. The first estimate on July 31 was +7.95%. Rebuilding the record with data already public cost 0.155 points of mean absolute error across the 80 months. One miss accounts for the entire difference. The approximate interval runs from 0 to 0.620 using the same block method across two sectors and two rebuilds.

For services, April 2020 still decided 58 of the original 60 calls when I rebuilt the record each month. In the other two, January and April 2025, both rules gave the same forecast. Using November 2026 data throughout restored all 60. Run `python track_record.py 36100491-eng.zip`.

**What if I wrote down “keep” or “update” but lost the numbers?** With three years of goods GDP history, rebuilding the entire scorecard reproduced all 80 rule choices. Keeping my old decisions and rebuilding only the numbers changed seven. A “keep” in my notes could now give credit to a forecast I never made.

Four of those seven changes made no difference to absolute error. The other three cost 1.21 points in November 2024, 0.82 in February 2025 and 0.22 in March 2026. I used only data public by each decision date to fill in the blanks and scored the original next forecast against the first estimate.

| Goods history | Rule changes out of 80 vs a complete archive, decisions saved / nothing saved | Extra mean absolute error from saving decisions alone vs rebuilding both (points, adjusted interval) |
| --- | ---: | ---: |
| 3 years | 7 / 0 | +0.028 (0 to 0.105) |
| 4 years | 11 / 1 | +0.034 (0 to 0.124) |
| 5 years | 5 / 1 | +0.020 (0 to 0.071) |

Saving just the numbers gave the same errors as rebuilding both. For services, all four approaches gave the same errors. I used 50,000 draws of 12-month blocks and adjusted across both partial archives, three windows and two sectors. Every interval includes zero. These few misses show how the records can disagree. They’re thin evidence for a lasting penalty.

**How many decimals would I keep?** One decimal place reproduced all 480 rule choices. I’d keep two. With one decimal I could only verify 376 choices from the rounded figures alone.

I kept the original “keep” or “update” decisions and rounded each first estimate of monthly growth. For the repeat-last rule, today’s result becomes next month’s updated forecast and then the following month’s old forecast. I made each number take the same value in all three roles.

For April 2020 services GDP, the printed figures gave selective updating a five-year lead of 1.4 percentage points. Allowing for rounding put that lead anywhere from **−1.5 to +4.1**. The choice mattered. Always updating would have cut that month’s absolute error by 8.16 points.

I checked 80 months × two sectors × three history lengths. With one decimal, either rule could lead in 96 comparisons. Another eight reached a tie only at the rounding boundary. I included both ends of each rounding interval and treated the saved decisions as fixed. These are worst cases for each comparison separately. With two decimals every interval gave the original choice. Run `python precision.py 36100491-eng.zip`.

**What if I lost the decisions too?** For March 2020 goods GDP, my old forecast of 0.2164% was closer to the original median of 0.1542% than the update of 0.0868%. Round all three to two decimals and I’d update. Now 0.09 is closer to 0.15 than 0.22 is.

I saved each first estimate and the median available when I made the old forecast, both rounded. Then I reconstructed the 140 monthly decisions in each sector and used them to compare selective updating with always updating.

| Decimal places | Monthly decisions reconstructed incorrectly out of 280 | Rule winners I could verify out of 480 |
| ---: | ---: | ---: |
| 1 | 27 | 276 |
| 2 | 5 | 480 |
| 3 | 1 | 480 |
| 4 | 0 | 480 |

At two decimals, 16 monthly decisions could go either way. I allowed either decision wherever rounding left room for doubt, even in combinations that might be impossible together. The closest contest still had at least 0.30 percentage points of total error separating the rules. It was the four-year services comparison for March 2020. Four decimals settled every individual decision in this sample. Run `python missing_log.py 36100491-eng.zip`.

**Could I throw away the medians too?** For picking the next rule, yes in this sample. I kept only the first growth estimates to two decimals. At each decision date I took the GDP release then available and recalculated each old median over its original 121 months. I rounded those medians to two decimals too.

Compared with keeping the original rounded medians, rebuilding them changed at least one replay of seven past months in goods and seven in services. Yet **all 480 rule winners survived**. Even if each median came from a different release between the original forecast and the decision date, the four-year services comparison for March 2020 still had at least 0.18 points to spare, down from 0.30.

I used the historical archive to check that bound, allowing for rounding and every uncertain decision as above. At one decimal, the replay still matched all 480 winners but I could verify only 276. Run `python rebuilt_medians.py 36100491-eng.zip`.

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

## Would I pick the fitted model over repeating last month?

With the original data, yes. With revised inputs, no. I used the same 141 cutoffs and first estimates for both.

| Mean absolute error in percentage points | As published | With revised inputs |
| --- | ---: | ---: |
| Fitted AR(1) | **0.55348** | 0.54564 |
| Repeat last month | 0.55621 | **0.54195** |

Both errors fell. The simpler rule gained enough to turn a 0.00273-point loss into a 0.00369-point win.

I dropped each month from scoring in turn, keeping the forecasts fixed. The ranking still flipped in 126 of 141 runs. Dropping May 2020 alone gave the fitted model both wins. So did dropping all of 2020.

Those runs share almost all their data. To gauge uncertainty, I calculated each month’s error gap (fitted minus simple) and resampled the **change in that gap** in six-month blocks. The average change was +0.00642 points, with a 95% bootstrap interval of −0.02547 to +0.03918. Both individual gaps also had intervals spanning zero. The ranking flipped in this sample, but I can’t say which rule forecasts better.

## What if I just take the median?

For May 2020 the fitted model predicted a 16.97% drop. The median of the same 61 monthly growth rates predicted a **0.19% rise**. It missed most of the rebound, but that one forecast saved 17.16 percentage points of absolute error.

| Median’s lead over AR(1) in mean absolute error, percentage points | As published | With revised inputs |
| --- | ---: | ---: |
| All 141 forecasts | +0.08630 | +0.07556 |
| Excluding May 2020 | −0.03565 | −0.02585 |
| Excluding all of 2020 | −0.00169 | −0.00216 |

Once I added the median, revisions no longer changed which rule came first. The median won with both vintages in the full sample and in 140 of the 141 runs dropping one month. The exception was May 2020. Leave it out and the fitted model wins both times.

The median’s average error actually rose from 0.46717 to 0.47008 points with revised inputs. The 95% six-month block bootstrap intervals for both full-sample leads included zero. I’d be wary of picking a winner when one month has that much say.

## How soon did the ranking flip?

One release was enough for the two original rules to switch places. I took the next release, cut the input history back to the original 61 months and ran both rules again. Even though the file now contained the answer, I used that first estimate only for scoring.

The table shows the fitted model’s mean absolute error minus the error from repeating last month, in percentage points. Positive numbers favour repeating last month.

| Targets | Original inputs | One release later | Six later | Twelve later |
| --- | ---: | ---: | ---: | ---: |
| All 141 | −0.00273 | +0.01398 | — | — |
| First 130, through October 2025 | +0.00119 | +0.01942 | +0.03927 | +0.02022 |

Only 130 targets had twelve later releases. On those same months, repeating last month won at every step, including the starting point. The fitted model led by 0.04902 points over the eleven months I had to drop. Removing them alone changed the winner.

Across all 141 targets the first revision moved the gap by +0.01671 points. Its 95% six-month block bootstrap interval ran from −0.00765 to +0.05245. The script prints each release separately. These are retrospective comparisons, and the intervals apply to each step individually.

## Why did one release matter?

The last growth rate does two jobs. It helps fit the line, then I plug it into that line to forecast the next month. I changed those two things separately, in both orders, and averaged each step’s contribution to the change in the error gap. When I changed the input, I gave the same rate to the repeat rule.

| Contribution to the first revision’s +0.01671 point shift | Average | 95% interval, six-month blocks |
| --- | ---: | ---: |
| Plug in the revised growth rate | +0.00454 | −0.00872 to +0.01809 |
| Refit the line | +0.01217 | −0.00076 to +0.03755 |

**April 2020 alone accounted for 90% of the net refit contribution.** I picked it after looking for the largest absolute refit effect. Leaving April out of scoring cut that average to +0.00119 points. The fitted model then beat repeating last month with either set of inputs.

## Would a more stable forecast be more accurate?

In April 2020, the least-squares forecast moved 1.53 percentage points when I updated the inputs by one release. A Theil–Sen fit moved just 0.15 points. Its original forecast was **farther** from April’s first estimate, missing by 11.13 points against 10.37.

I used the same 60 pairs for both fits. For Theil–Sen I took the median slope between pairs of points with different horizontal coordinates, then the median of the resulting intercepts. I compared how far each forecast moved in either direction and how far the original forecast missed by.

| Theil–Sen minus least squares, in percentage points | Mean absolute forecast movement | Mean absolute error at issue |
| --- | ---: | ---: |
| All 141 months | −0.00628 | −0.09689 |
| Leave April 2020 out of scoring | +0.00350 | −0.10303 |
| Leave May 2020 out of scoring | −0.00712 | +0.01228 |

With five years of training pairs, the apparent stability advantage disappears without April. The accuracy advantage disappears without May. I chose those checks after seeing the 2020 results. Paired six-month block bootstrap intervals for the full sample include zero for both movement (−0.02596 to +0.00453) and error (−0.30568 to +0.01229).

**Does the length of the training window matter?** I tried 36, 60 and 120 monthly pairs on the same 141 targets. Leave April 2020 out of scoring and Theil–Sen forecasts moved more than least squares with three or five years of history. With ten years they still moved 0.00332 percentage points less on average.

With all months included, the ten-year forecasts moved 0.01531 points for Theil–Sen and 0.02239 for least squares. The difference was small but its bootstrap interval stayed below zero (−0.02126 to −0.00085) after a Bonferroni adjustment across three windows and two measures. All three adjusted intervals for accuracy included zero. This was an exploratory check on the same data.

## How long does 2020 stay in the model?

I scored only February 2021 through September 2026. For all 68 forecasts, the latest growth rate was dated after 2020. The ten-year fits still included the crash and rebound.

| Mean absolute forecast movement after one release, percentage points | Least squares | Theil–Sen |
| --- | ---: | ---: |
| Original 120 pairs | 0.01991 | **0.01755** |
| Drop 13 pairs with either growth rate dated 2020 | **0.00423** | 0.01086 |
| Replace those 13 with older pairs | **0.00443** | 0.01045 |

Both models became more stable. Least squares gained enough to switch places with Theil–Sen. I kept the latest input and first estimate fixed across training choices within each vintage. I formed pairs before dropping any, so December 2019 never predicts January 2021.

Replacing the pairs shifted the stability gap by +0.00838 points (Theil–Sen minus least squares). The paired six-month block bootstrap interval was +0.00574 to +0.01175. For the change in the accuracy gap it was −0.01835 to +0.00631. These are separate exploratory 95% intervals. I can see a difference in sensitivity to revisions here, with little evidence of a payoff in accuracy.

**Would replacing any year do that?** I repeated the swap for every other complete calendar year with all 13 pairs in every training window. At each cutoff I used the same 13 older pairs for all four swaps.

| Year replaced | Average forecast movement, Theil–Sen minus least squares (percentage points) |
| --- | ---: |
| 2017 | −0.00419 |
| 2018 | −0.00201 |
| 2019 | −0.00321 |
| 2020 | +0.00602 |

Only 2020 flipped the ranking. The closest comparison was 2018. The gap differed by 0.00803 points, with a paired interval of 0.00535 to 0.01176. I resampled the monthly contrasts in six-month blocks and used a Bonferroni adjustment across the three comparisons at the 5% level. These years share most of their training data. This checks sensitivity to the year I picked and can’t establish why 2020 differed.

**Which part of 2020 matters?** March and June were the only months whose removal flipped the stability ranking. For March I swapped out February → March and March → April, then filled both places with older pairs. The gap went from −0.00236 to +0.01366 points. Doing the same for May pushed it the other way, to −0.03976.

I also ran the experiment backwards. Starting with all 13 pairs replaced, I restored just the two touching March and gave up two older pairs. The gap went from +0.00602 to −0.06038. That shift was −0.06640 points, with an adjusted interval of −0.10035 to −0.04626.

I checked all twelve months in both directions on the same 68 targets. The intervals cover changes in the gap using 50,000 six-month block draws with a Bonferroni adjustment across 24 checks. Adjacent months share a pair, so their effects overlap. Removing March growth also removes a pair containing April’s collapse.

**Which side of March?** At each cutoff I kept 119 training pairs fixed and tried each of the 13 pairs touching 2020 in the last spot. With February → March, raising the latest growth rate by 0.10 percentage points would raise the fitted least-squares forecast by 0.003 points on average. With March → April, it would raise it by **0.120**. Only that pair pushed the slope above one, at all 68 cutoffs.

| Pair in the last spot | Mean slope | Movement with fit frozen | Movement with refit | First-release error |
| --- | ---: | ---: | ---: | ---: |
| Older replacement | 0.050 | 0.00301 | 0.00443 | 0.23341 |
| February → March | 0.028 | 0.00214 | 0.00381 | 0.21950 |
| March → April | 1.202 | 0.07357 | 0.07332 | 0.36396 |
| April → May | −0.355 | 0.02137 | 0.02040 | 0.25089 |

Movement and error are mean absolute values in percentage points. With March → April, freezing the original line and updating only the latest input gave nearly the same average movement as refitting. April → May had even higher average leverage (0.911 versus 0.834), yet the slope went the other way.

Against the older replacement, March → April increased movement by 0.06889 points (0.04778 to 0.10463) and error by 0.13054 (0.05355 to 0.22848). I used 50,000 paired six-month block draws with a 5% Bonferroni adjustment across 13 swaps and two outcomes. This isolates one pair with the rest of 2020 excluded. The full ten-year fit moved just 0.01991 points on average.

**What cancels out the crash?** I kept March → April in every fit and tried all 4,096 subsets of the other 12 pairs. Each time I put a pair back, I took out the oldest replacement to keep 120 observations.

Adding April → May reduced average forecast movement in **all 2,048 comparisons** with the other pairs held fixed. Adding May → June increased it in every comparison. June → July went each way exactly half the time.

| Pair restored | Change averaged over all restoration orders | Smallest to largest change across subsets |
| --- | ---: | ---: |
| April → May | −0.04957 | −0.06075 to −0.04018 |
| May → June | +0.00379 | +0.00125 to +0.00632 |
| June → July | −0.00593 | −0.01477 to +0.00223 |

The 12 order averages (Shapley values) sum to −0.05340 percentage points, the change from the isolated pair to the full fit before rounding. The ranges show how much the choice of other pairs matters. All subsets reuse the same 68 forecast dates. Resampling those dates gave an interval of −0.07337 to −0.03523 points for April → May (50,000 six-month block draws, 5% Bonferroni adjustment across 12 contributions). This is exploratory. I picked March → April after seeing the earlier results.

**Why did June → July split exactly in half?** It depended on whether April → May was already in the fit. I gave each pair its own older observation to replace, kept March → April and tried all 1,024 subsets of the remaining ten pairs. I scored accuracy against the first release using the forecast made before it came out.

| Change from adding June → July, percentage points | Mean absolute movement | Mean absolute error (adjusted interval) |
| --- | ---: | ---: |
| Without April → May | −0.01250 | −0.04167 (−0.06755 to −0.02147) |
| With April → May | +0.00153 | +0.00181 (−0.00251 to +0.00480) |
| Difference between the two effects | +0.01403 | +0.04348 (+0.02439 to +0.06907) |

Both columns changed sign in all 1,024 comparisons, even after swapping which older observations the two pairs replaced. But those are the same 68 months each time. The accuracy gain disappears with April → May in the fit. The evidence for an actual penalty is weak.

I averaged across subsets within each month before resampling six-month blocks 50,000 times. The 5% Bonferroni adjustment covers 12 contrasts across both assignments, including the differences between effects. It doesn’t cover the earlier search that suggested this comparison.

**Does the reversal survive a different fit?** I repeated the same swaps with Theil–Sen. Adding June → July increased forecast movement by 0.00135 points without April → May and 0.00143 with it. Movement increased in every subset under both assignments of the older pairs. Neither change in first-release error was distinguishable from zero.

I compared the two models directly. Each interaction below is the effect of adding June → July with April → May present minus its effect with April → May absent.

| Interaction in percentage points | Least squares | Theil–Sen | Theil–Sen minus least squares (adjusted interval) |
| --- | ---: | ---: | ---: |
| Forecast movement | +0.01403 | +0.00008 | −0.01395 (−0.02120 to −0.00969) |
| First-release absolute error | +0.04348 | −0.00030 | −0.04378 (−0.07036 to −0.02423) |

The reversal depends on how I fit the line. This comparison alone can’t tell me which model forecasts better overall. I paired the models by month and subset before the same block bootstrap, adjusting across 16 contrasts including both assignments. The table shows the first assignment.

## Reproduce it

Download [table 36-10-0491-01 as a ZIP](https://www150.statcan.gc.ca/n1/tbl/csv/36100491-eng.zip). Keep it compressed. The script reads the roughly 10 GB CSV in a single pass. Use Python 3.10+ with an English locale.

```
python replay.py 36100491-eng.zip
python refresh.py 36100491-eng.zip
python selector.py 36100491-eng.zip
python sectors.py 36100491-eng.zip
python switches.py 36100491-eng.zip
python switch_cost.py 36100491-eng.zip
python switch_ranks.py 36100491-eng.zip
python error_caps.py 36100491-eng.zip
python rule_memory.py 36100491-eng.zip
python track_record.py 36100491-eng.zip
python partial_record.py 36100491-eng.zip
python precision.py 36100491-eng.zip
python missing_log.py 36100491-eng.zip
python rebuilt_medians.py 36100491-eng.zip
python robust.py 36100491-eng.zip
python training.py 36100491-eng.zip
python leverage.py 36100491-eng.zip
python restore.py 36100491-eng.zip
python interaction.py 36100491-eng.zip
python median_swaps.py 36100491-eng.zip
python -m unittest
```

New releases will change the comparison. My ZIP’s SHA-256 was `c1991f4f2b49fc734122757f12288a1df7be86831235374459e3454c7082d9b5`.
