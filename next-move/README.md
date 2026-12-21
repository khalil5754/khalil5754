# The Bank of Canada’s next move

[Read the analysis](https://www.khalilnayef.ca/blog/bank-of-canada-next-move/) · [Decisions](decisions.csv) · [Results](#did-reading-the-statements-help) · [Run locally](#replay-the-calls)

I tested whether the Bank’s statements helped predict its next rate decision. Adding the text increased log loss by 1.53%. Both models called 20 of 32 decisions correctly. Repeating the previous move got 24.

On [April 10, 2024](https://www.bankofcanada.ca/2024/04/fad-press-release-2024-04-10/), the Bank held its rate at 5% for the sixth meeting in a row. Would you have guessed another hold? [June brought a cut](https://www.bankofcanada.ca/2024/06/fad-press-release-2024-06-05/).

The question is whether the wording of the April statement gave that away. I compared two models that see the same rate history. Only one got to read the statement. [Skip to the results](#did-reading-the-statements-help).

## How far can you get without reading a word?

Make a call immediately after each announcement. Predict the direction of the next decision, ignoring the size of the move.

| Rule | Apr 2018 – Dec 2025 | Mar 2022 – Dec 2025 |
| --- | ---: | ---: |
| Always guess hold | 40 of 64 | 12 of 31 |
| Repeat the last move | 50 of 64 | 23 of 31 |

The starting date matters. In the first 33 calls, guessing hold won 28 to 27. In the last 31, repeating the last move won 23 to 12. A single accuracy number hides how much the result depends on the mix of quiet stretches and rate changes.

Repeating the last move misses all 14 switches by construction. A model that spotted the June 2024 cut but called for cuts throughout the spring could easily do worse. I counted false alarms alongside the switches the text model caught.

## Replay the calls

Run `python baseline.py` here with Python 3.10 or newer. Each row shows when the guess was made, which meeting it covers, the guess and the outcome.

[decisions.csv](decisions.csv) records the announced overnight rate target in basis points (500 means 5%). January 2018 supplies the starting level, March supplies the first move, and April is the first scored decision.

The target is the next announcement, including unscheduled decisions. March 2020 has three cuts. The [March 13](https://www.bankofcanada.ca/2020/03/bank-of-canada-lowers-overnight-rate-target-to-%C2%BE-percent/) and [March 27](https://www.bankofcanada.ca/2020/03/press-release-2020-03-27/) statements have special URLs. For the other statements, substitute the announcement date into `https://www.bankofcanada.ca/YYYY/MM/fad-press-release-YYYY-MM-DD/`.

Run `python verify_rates.py` online to check each target against the first daily observation after the announcement in the Bank of Canada’s [V39079 series](https://www.bankofcanada.ca/valet/observations/V39079/json?start_date=2018-01-17&end_date=2025-12-17). The March 13 cut, for example, took effect on March 16. This check verifies levels only. A missing hold would leave the daily rate unchanged.

## Download the statements

Run `python fetch_releases.py` to save each release in `.cache/` with its source URL, retrieval time in UTC and SHA-256 checksum. Each page must match its announcement date. Rerunning checks existing files and downloads only missing ones. Keep a copy of this directory to replay the same snapshot, since the Bank can update its pages.

Run `python statements.py` offline after downloading. Each line of `.cache/statements.jsonl` contains the announcement date, statement text and source metadata. The checksum refers to the original HTML. The parser keeps the decision and discussion up to the information note. This matters because the navigation and related links on an old page can mention events that happened years later. The pages reflect their contents at retrieval time, so edits to the statement itself remain possible.

Run `python check_targets.py` to compare the opening paragraph of every cached statement with the date and rate in the CSV. This gives a second check on the daily series. For example, a cut of 50 basis points to ¾ percent leaves the target at 75 basis points.

## What changed while the rate stayed at 5%?

Run `python edits.py 2024-04-10` to compare April with [March](https://www.bankofcanada.ca/2024/03/fad-press-release-2024-03-06/). Look for “wage pressures may” in the removals and “wage pressures are” in the additions. Both statements described signs of easing wage pressure. Did the shift in wording carry any extra information about June? One pair alone can’t tell us.

The script skips the opening paragraph, lowercases the discussion and counts overlapping three-word phrases. Each line shows how much a phrase’s count rose (+) or fell (-) since the previous statement. A single word change can affect three overlapping phrases. Treat these as clues to read in context.

## What would count as an improvement?

Run `python evaluation.py` to print the dates for 32 forecasts for January 2022 through December 2025. Each forecast starts just after an announcement. At that point the previous forecast has an outcome, so it can join the training set. The target date is for scoring only. Even the time until the next announcement could give away an emergency meeting.

The primary comparison uses two regularized logistic models. Both get the current rate, the latest change in basis points and the previous two changes where available. The second also gets the current discussion and changes in phrasing since the previous release. Fit the vocabulary, weights and scaling from scratch on each training window. Compare both models on the same dates. Keep the simple hold and repeat rules as accuracy benchmarks.

Score the probability assigned to the actual decision using mean negative natural log probability. Lower is better. Before fitting either model, I chose a 5% relative reduction in this loss as a practical threshold. It’s a judgment call. Report the paired differences and uncertainty, and check whether the gain survives leaving out each calendar year in turn. If the estimate is too imprecise to distinguish a useful improvement from no gain, call it inconclusive.

This is a retrospective comparison. I’ve already examined the simple rules and the spring 2024 statements. Even a weak result here would tell us little about the Bank’s intentions.

## How badly did the rate model miss June?

Using only rates through April 10, 2024, the model gave a June cut a **3.2% chance**. It put 87.2% on another hold. That confident miss is one reason to score probabilities. A model that gave a cut 40% and a hold 60% would also have guessed wrong, but it would have lost fewer points.

Across all 32 decisions the rate model averaged **0.9158 log loss**.

In a Python 3.13 virtual environment, run `python -m pip install -r requirements.txt` and then `python rate_model.py`. The script refits the scaler and logistic regression at each announcement. It uses zero for unavailable early changes and keeps the regularization setting fixed at `C=1`. The table rounds probabilities to three decimals. The score uses full precision.

## Did reading the statements help?

I gave the model the April statement. Its probability of a June cut went from **3.16% to 2.98%**. I’d managed to make it a little more confident in the wrong answer.

Over all 32 decisions from January 2022 through December 2025, here’s how often I got the direction right.

| Forecast | Correct | Mean log loss |
| --- | ---: | ---: |
| Always hold | 13 | — |
| Repeat the last move | 24 | — |
| Rates | 20 | 0.9158 |
| Rates and statements | 20 | 0.9298 |

The Bank changed direction or switched between moving and holding eight times. The text model missed all eight and called for a switch four times when the Bank repeated its move.

The two rules only make a call, so I didn’t give them probability scores. The model with text put more probability on the actual decision 11 times. Its best day was June 7, 2023. It raised the probability of a hike from 2.17% to 2.75%. I’d still have missed it by a mile.

The mean paired difference in loss (rates minus text) was **−0.0140**. That’s a **1.53% deterioration**. Dropping each year from scoring in turn gave relative improvements of −0.52%, −3.41%, −0.65% and −1.76%, in chronological order. Those checks keep the original training histories.

I resampled the 32 pairs of losses in consecutive blocks of four meetings, wrapping at the end, 10,000 times. The middle 95% of relative improvements ran from −4.54% to +1.32%. With blocks of eight, it was −4.45% to +1.49%. Both ranges include zero and fall short of the 5% I wanted. With just four years and a run of hikes followed by a run of cuts, I’d be careful about treating these ranges as a guide to another cycle.

### Did one bad call sink the model?

I let the text model throw out its worst meeting relative to the rate model, June 1, 2022. I removed that same meeting from both scores and left the training data alone. Text still lost by 0.94%. Across all 32 ways of leaving out one decision, the deterioration ranged from 0.94% to 2.69%.

### Why I stopped

I thought a change in wording might signal a change in policy. I wanted at least a 5% improvement to justify collecting and processing every release. Even the favourable ends of both resampling ranges fell well short. I’d stick with rates alone for probabilities. Trying more ways of splitting up the text on these same 32 decisions would make it too easy to fit a story to meetings I already knew.

A small benefit is still plausible. This test can’t tell me whether a person reading the statements would do better, or whether the Bank deliberately kept its intentions vague.

### Reproduce the comparison

After downloading the releases and installing the pinned packages, run `python compare.py` and `python -m unittest` here. The output shows each model’s probability of the observed move and the paired loss difference for every meeting.

I used the same rate inputs and regularization as before. For each discussion I counted three-word phrases, then gave additions and removals separate entries. I fit a TF-IDF transform on the training discussions and their edits, normalized each combined text vector to unit length, and appended it to the standardized rates. The model never sees the next statement when it makes a call.
