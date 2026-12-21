# Comparing LLMs on a $5 budget

[Compare models](https://www.khalilnayef.ca/projects/llm-benchmark/) · [Methods](https://www.khalilnayef.ca/projects/llm-benchmark/#methods) · [Read the analysis](https://www.khalilnayef.ca/blog/choosing-an-llm/) · [Run locally](#try-another-budget)

I compared nine language models on 100 product decisions using [David Kelly’s Ship Sense results](https://github.com/dkships/ship-sense/tree/0877ae36a76fd631a169836a065564d44f80dfec) from December 11, 2026. Five fit a $5 USD budget. I tested how the choice changed as I varied the weights on three scoring criteria.

![Three models lead in different parts of the triangle. GPT-6.3 Astra leads at the centre.](budget-500.svg)

Each corner gives one category the entire vote. Restraint covers what to build or pass on. Honesty measures whether the model spots the limitations of the data. Conviction covers when to stick with a decision and when to change it.

With equal weights I get GPT-6.3 Astra at $4.90. If you get to pick the weights after I pick the model, I’d go with Muse Ember 1.1 at $0.78. You won’t find it anywhere on the map.

## How can a model that never wins be my pick?

I calculated how far each model could fall behind the best one I could afford. Any rival’s lead is a weighted average of three differences. The highest that average can get is the largest of the three. That means I only have to check the corners.

Muse’s largest gap was 5.11 points. GPT’s was 5.99. I’m treating the scores as fixed for that calculation. For the original equal weights, GPT’s lead over Muse was 2.41 points with a paired 95% interval of −0.23 to 5.04. I wouldn’t call that a clear win.

## Try another budget

From this folder, run the following with Node 24. The saved scores are enough to draw the map offline.

```sh
node compare.ts 5
node compare.ts 8
```

The argument is your budget in USD. The script prints the scores and writes an SVG named with the budget in cents. [selection.ts](selection.ts) cuts the triangle along the line where two models tie. Each colour shows the weights for which a model leads. Area is a share of possible weights, not a share of correct answers.

To rebuild the inputs with Python 3.11 or later, run `python benchmark.py --budget 5 --weights 1 1 1`. The script verifies the source hashes. I took the cost estimates from the author’s notes because some prices in the main table refer to an older 95-case run. Muse’s cost is the list-price estimate during a free promotion.

The paired intervals come from Ship Sense v4.11 and apply to the original weights. They don’t adjust for trying multiple pairs. The cases are private, so I can’t resample them for different weights. David Kelly’s MIT licence is included in [the data file](llm-benchmark.json).
