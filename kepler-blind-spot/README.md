# Kepler’s blind spot

I made up a planet that passes in front of [KIC 10031470](https://archive.stsci.edu/pub/kepler/lightcurves/0100/010031470/) every 365 days. Here’s how many good readings Kepler took during each six-hour crossing.

| First crossing | Year 1 | Year 2 | Year 3 | Year 4 |
| --- | ---: | ---: | ---: | ---: |
| Day 443 | 0 | 0 | 2 | 4 |
| Day 444 | 11 | 10 | 8 | 8 |

I decided I needed six readings in the same crossing for it to count. Day 443 gives me six if I’m allowed to spread them over four years.

**How often does moving back a day cost me all four crossings?** Once in 1,460 starts. I checked every six-hour starting time in a year before I picked day 444.

[Move the planet yourself](https://khalilnayef.ca/projects/kepler/) · [Read the analysis](https://khalilnayef.ca/blog/kepler-transits/)

## Change the rules

Run these from this folder with Python 3.10+ and the included [six-hour counts](kepler.csv).

```sh
python kepler.py
python kepler.py --minimum 4
python kepler.py --days 372
python -m unittest
```

| Minimum readings | Starts with at least three usable crossings | Four to zero a day earlier |
| ---: | ---: | ---: |
| 4 | 973 / 1,460 | 0 |
| 6 | 848 / 1,460 | 1 |
| 8 | 677 / 1,460 | 3 |

With six readings, **58.1%** of starts give me at least three chances to look for the planet. Shuffle the same 5,840 bins and I’d expect **55.3%**. The script calculates that expectation exactly. For each possible start, draw as many bins without replacement as there are crossings left in the record. Count the chance of drawing at least three covered bins with the hypergeometric distribution, then average over starts.

I picked this star because quarters 7, 11 and 15 are missing. The gaps repeat. These percentages describe coverage on one observing schedule. To see whether a dip in brightness is actually detectable, I tried [a different experiment](../transit-search/).

## Rebuild the counts

Run `python -m pip install numpy astropy` and then `python kepler.py --download`, or pass `--fits path/to/files` for a local copy of the MAST long-cadence files. Either option replaces `kepler.csv`.

The first bin starts at day 131.25 in Kepler time (BKJD, or Barycentric Julian Date minus 2,454,833). I kept 38,877 readings in quarters 1–17 with finite timestamps, finite corrected flux and no quality flags. Empty bins stay in the file.
