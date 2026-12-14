# Can you call the Bank of Canada’s next move?

On [April 10, 2024](https://www.bankofcanada.ca/2024/04/fad-press-release-2024-04-10/), the Bank held its rate at 5% for the sixth meeting in a row. Would you have guessed another hold? [June brought a cut](https://www.bankofcanada.ca/2024/06/fad-press-release-2024-06-05/).

The question is whether the wording of the April statement gave that away. To find out, I want to compare two models that see the same rate history. Only one gets to read the statement.

## How far can you get without reading a word?

Make a call immediately after each announcement. Predict the direction of the next decision, ignoring the size of the move.

| Rule | Correct calls, March 2022 through December 2025 |
| --- | ---: |
| Always guess hold | 12 of 31 |
| Repeat the last move | 23 of 31 |

The second rule gets 74% right and misses all eight switches by construction. A model that spotted the June cut but called for cuts throughout the spring could easily do worse. I’ll count false alarms alongside the switches it catches.

This short stretch includes long runs of hikes and cuts. It’s a starting point for checking the scoring code. The model comparison needs a longer history and chronological evaluation.

## Replay the calls

Run `python baseline.py` here with Python 3.10 or newer. Each row shows when the guess was made, which meeting it covers, the guess and the outcome.

[decisions.csv](decisions.csv) records the announced overnight rate target in basis points (500 means 5%). December 2021 supplies the starting level, January 2022 supplies the first move, and March is the first scored meeting.

Source: Bank of Canada [rate announcements](https://www.bankofcanada.ca/core-functions/monetary-policy/key-interest-rate/). To open a statement, substitute its date into `https://www.bankofcanada.ca/YYYY/MM/fad-press-release-YYYY-MM-DD/`. Targets were checked against the first observation after each announcement in [series V39079](https://www.bankofcanada.ca/valet/observations/V39079/json?start_date=2021-12-08&end_date=2025-12-15).
