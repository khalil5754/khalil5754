# Cross-validating a snowflake

[Grow a crystal](https://www.khalilnayef.ca/projects/snowflake/) · [Model assumptions](https://www.khalilnayef.ca/projects/snowflake/#methods) · [Derivation](#why-it-works) · [Run locally](#run-it-with-node-24)

I simulated six arms growing in the same weather and used five to predict the sixth. At the noise level where two predictors had equal expected error, a 50/50 blend reduced expected squared error by about 8%. I checked the calculation across 10,000 simulated crystals.

Each arm grows a pair of branches in each of 18 rounds. To predict the fourth pair on a hidden arm, should I average the fourth pair on the five visible arms or use all 90 pairs?

## Run it with Node 24

```sh
node run.ts
node run.ts Dendrite 0.18 1948
node run.ts Pulse 0.6 42
node --test test.ts
```

The arguments are the weather trace (`Dendrite`, `Pulse`, `Thaw` or `Flat`), randomness from 0 to 1 (or `crossing`) and a seed. Each run writes an SVG and compares a single crystal, a simulation over seeds 70001–80000 and the exact expected errors.

## Leave one arm out

For each round I predict the missing length using the other five arms at the same round. My second guess pools all 90 lengths on those five arms. I take turns hiding each arm and average the 108 squared errors. The lengths are fractions of the space available at each round, so the taper near the tip doesn't enter the score.

Here’s the default run at the crossing, about 72.2% randomness.

| Mean squared error | Same round | Pooled | Half of each |
| --- | ---: | ---: | ---: |
| Seed 1948 | 0.05604 | 0.04800 | 0.04971 |
| 10,000 seeds | 0.05220 | 0.05217 | 0.04808 |
| Expected | 0.05214 | 0.05214 | 0.04803 |

On the first snowflake I’d have picked the pooled average. Over 10,000 snowflakes the 50/50 guess cut squared error by about 8%.

## Why it works

Write each branch length as $X_{aj}=(1-r)h_j+rU_{aj}$, where $h_j$ is shared weather on a zero-to-one scale and the $U$ values are independent uniform draws on that scale. Let $v=r^2/12$ and let $V$ be the population variance of the 18 weather values.

Put weight $w$ on the same-round guess and the rest on the pooled guess. The pooled noise is uncorrelated with the same-round deviation from it. That gives an expected squared error of

$$v + v/90 + (1-w)^2 S + w^2 P,$$

where $S=(1-r)^2 V$ is the squared bias of pooling averaged over rounds, and $P=17r^2/1080$ is the extra variance of matching rounds.

The best fixed weight is $S/(S+P)$ when the denominator is positive. At the crossing $S=P>0$, so the best weight is one half. With a constant signal and zero noise, every weight works.

I know the settings because I wrote the simulator. The result concerns these predictors under the [growth rule](snow-model.ts). The [drawing code](snow-art.ts) supplies the facets, sixfold skeleton and mirrored side branches. For the physics that inspired the question, see [Kenneth Libbrecht on snow crystals](https://www.its.caltech.edu/~atomic/publist/PWJan08libbrecht-plus-cover.pdf).
