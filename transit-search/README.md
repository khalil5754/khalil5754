# Finding a planet in 41 numbers

Give me 20 hours of brightness readings, one every half hour. Can I tell whether a planet crossed in front of the star?

My first try was to average the middle seven numbers. My second was a convolutional neural network. I’d much rather have the first one if my clock is three hours off.

![Three hours late, the original neural network catches four transits, the seven-point mean catches 109 and the retrained network catches 229.](timing.svg)

The two time ranges on the right describe how far I let a synthetic transit move from the middle **during training**. The horizontal axis is how far I moved the observation window **during testing**. The dots follow the same 252 transits at all 13 offsets.

| Method | On time | Three hours late | Flags half an orbit away |
| --- | ---: | ---: | ---: |
| Mean of seven readings | 225 | 109 | 5 |
| CNN trained within 24 minutes | 233 | 4 | 8 |
| CNN trained within three hours | 230 | 229 | 5 |

I trained on 8,192 windows of real stellar noise and a copy of each with a trapezoidal dip added. I used 16 stars for training, four more to set each cutoff at the 99th percentile, and 20 different stars with confirmed planets for the test. Within each pair of runs I held the initial weights, noise, depths, durations and batch order fixed.

The table uses seed 444. With two other seeds the last column of the graph went from one to 228 and one to 230. I picked the wider range after seeing the first results. I’d want fresh stars before quoting a recall estimate for a new survey.

## What if I have to find the orbit too?

I fitted a repeating box-shaped dip to the first quarter of data I used (Q5) and took those dates into Q6. I got within 1% of the catalogue period for 14 of 20 planets. For Kepler-461 b I estimated 10.287 days instead of 8.314. Given the catalogue times, my original network caught eight of eight. Given my times it caught zero of eight.

[Try the search](https://khalilnayef.ca/projects/transit-search/) · [Read the experiment](https://khalilnayef.ca/blog/kepler-neural-network/) · [Explore gaps in the data](../kepler-blind-spot/)

## Run it

Run `python report.py` in this folder to compare all three seeds offline using [timing.csv](timing.csv). The control windows stay fixed half an orbit after each catalogue transit. A flag there could be another planet.

For a fresh run I used Python 3.13 and PyTorch on CPU. The scripts download [Kepler long-cadence light curves](https://archive.stsci.edu/pub/kepler/lightcurves/) into `fits/`. The [manifest](transit-stars.csv) fixes the splits and [catalogue periods and epochs](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html).

```sh
python -m pip install -r requirements.txt
python transits.py
python timing.py
python report.py --refresh
```

The first script also compares the two original methods at the catalogue times on 259 event and control pairs. It resamples whole stars 10,000 times to estimate the difference in recall. The timing experiment drops seven pairs with gaps at one or more offsets. The last command rebuilds the CSV and chart from `transit-timing.json`.
