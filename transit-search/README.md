# Finding a planet in 41 numbers

[Interactive study](https://www.khalilnayef.ca/projects/transit-search/) · [Methods](https://www.khalilnayef.ca/projects/transit-search/#methods) · [Read the experiment](https://www.khalilnayef.ca/blog/kepler-neural-network/) · [Run locally](#run-it)

A three-hour shift in the observation window reduced my neural network’s detections from 233 of 252 transits to four. After I varied the timing of simulated transits during training, it detected 229 at the same offset.

Each input contains 41 brightness readings spaced half an hour apart. I compared a convolutional neural network using all 41 with a simple average of the middle seven.

![Three hours late, the original neural network catches four transits, the seven-point mean catches 109 and the retrained network catches 229.](timing.svg)

The two time ranges on the right describe how far I let a synthetic transit move from the middle **during training**. The horizontal axis is how far I moved the observation window **during testing**. The dots follow the same 252 transits at all 13 offsets.

| Method | On time | Three hours late | Flags half an orbit away |
| --- | ---: | ---: | ---: |
| Mean of seven readings | 225 | 109 | 5 |
| CNN trained within 24 minutes | 233 | 4 | 8 |
| CNN trained within three hours | 230 | 229 | 5 |

I trained on 8,192 windows of real stellar noise and a copy of each with a trapezoidal dip added. I used 16 stars for training, four more to set each cutoff at the 99th percentile, and 20 different stars with confirmed planets for the test. Within each pair of runs I held the initial weights, noise, depths, durations and batch order fixed.

The table uses seed 444. Three hours late, the network caught one transit with each of two other seeds. After retraining, it caught 228 and 230. I picked the wider range after seeing the first results. I’d want fresh stars before quoting a recall estimate for a new survey.

## What if I have to find the orbit too?

I fitted a repeating box-shaped dip to the first quarter of data I used (Q5) and took those dates into Q6. I got within 1% of the catalogue period for 14 of 20 planets. For Kepler-461 b I estimated 10.287 days instead of 8.314. Given the catalogue times, my original network caught eight of eight. Given my times it caught zero of eight.

[Kepler’s blind spot](../kepler-blind-spot/) examines how gaps in the observation schedule affect the search.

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
