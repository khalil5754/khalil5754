# Ten seconds on King

[Follow the 504 from Spadina to Bay](https://www.khalilnayef.ca/projects/king-street/)

## The 5:06:32 green

I picked two streetcars ten minutes apart in the [TTC timetable](https://open.toronto.ca/dataset/ttc-routes-and-schedules/). How much time does each rider save if I let the 504 ask for a longer green? Everything in this table is simulated.

| Which street gets green at 5:06:32? | Leave Spadina at 5:04:25 | Leave at 5:14:25 | Mean |
| --- | ---: | ---: | ---: |
| King | 68 s | 12 s | 40 s |
| Bay | 5 s | 75 s | 40 s |

I could get the average exactly right and still give priority to the wrong streetcar.

### Where I got the clocks

Toronto’s [timing file](https://open.toronto.ca/dataset/traffic-signal-timing/) has a pair of green starts at King and Bay at 5:06:32 pm on June 20, 2024. I matched signal numbers to the [inventory](https://open.toronto.ca/dataset/traffic-signals-tabular/). Using the [usual main street convention](https://www.toronto.ca/wp-content/uploads/2024/11/96dc-TSSignal-Op2024-10-26Synchro-11-GuidelinesFinal.pdf#page=42), I assign simultaneous starts of phases 2 and 6 to the first street and 4 and 8 to the second. That makes King my first guess at Bay. I reverse that assignment for the second row.

I repeat the first paired King green I find between 4 and 7 pm at Simcoe, York and Bay every 80 seconds. Peter, John and University keep the original offsets. This is a strong assumption. Simcoe’s two recorded starts are 1,000 seconds apart, leaving a remainder of 40 seconds. One fixed clock can’t explain both. Try the last recorded greens instead. The City supplies [current plans separately](https://www.toronto.ca/services-payments/streets-parking-transportation/traffic-management/traffic-signals-street-signs/request-signal-timing-information/).

### How close is the replay?

- I used [City surveys](https://open.toronto.ca/dataset/traffic-volumes-at-intersections-for-all-modes/) from 2024 and 2025. In the 5:00–5:15 pm window they total 766 through cars on the approaches I model. My baseline counts 768, with a mean absolute difference of 5.3 cars per crossing. This checks the fit to the inputs. It tells me little about another day.
- I draw arrival seconds within each 15-minute bin, subtract free travel time to King and let queues form. I start five minutes before the bin, include the next bin and follow cars to the ends of their routes. I omit the few northbound Simcoe readings. The other streets on the map use synthetic traffic.
- Across 51 arrival streams the first trip’s extra seven seconds of green at Peter cost drivers between 0 and 178 seconds in total. The median is 32. Drivers can queue behind one another but cannot block the streetcar.
- I use 18 eastbound departures for December 22, 2026, excluding replacement buses. For each scheduled leg I subtract 16 seconds for a stop at John or York and an expected signal wait of (1 + … + 44) / 80 = 12.375 seconds per light. I distribute the remaining time by distance. The timetable sets the pace. I have no observed streetcar running times for these trips.

### Run the rush-hour version

Use Node 24 or newer. The first argument indexes departures from 0 to 17. The second selects the first or last paired greens, or reverses the first green at Bay. The four signals with a transit flag are eligible by default.

```sh
node rush.ts 6 first
node rush.ts 7 reverse
node rush.ts 6 last
node --test test.ts
```

[king-data.ts](king-data.ts) contains the selected counts, local phase events, timetable seconds relative to 5 pm and hashes of all four downloads. [extract.py](extract.py) reads the City files with Python 3.11 or newer. The City replaces these files. Keep the originals to reproduce a snapshot. The extractor checks the log date and the schedule before producing output.

```sh
python extract.py downloads > candidate.ts
```

## Original experiment

[Replay the original 5:00:48 departure](https://www.khalilnayef.ca/projects/king-street/?trip=48.10.520.504.-1.42.4)

At 5:00:48 I send an eastbound streetcar down King twice. On the second trip I let it ask for up to ten extra seconds of green at each of six lights.

| Crossing | Usual lights | With priority | Lead |
| --- | ---: | ---: | ---: |
| University | 5:03:12 | 5:02:37 | 35 s |
| York | 5:03:24 | 5:03:10 | 14 s |
| Bay | 5:04:24 | 5:04:24 | 0 s |

The 504 gets through University early enough to spend another 21 seconds at York and 14 at Bay. Meanwhile 47 drivers on University finish their trips later. They lose 706 seconds between them.

[Leave seven seconds later](https://www.khalilnayef.ca/projects/king-street/?trip=55.10.520.504.-1.42.4) and the streetcar asks for one extra second at Peter and one at Simcoe. Each passenger saves 80 seconds. Twenty drivers lose 92 seconds in total. With two riders I’m ahead by 68 person-seconds.

### Run the comparison

From this folder, use Node 24 or newer. There are no packages to install.

```sh
node run.ts
node run.ts 55 42 10 520 504
node --test test.ts
```

The arguments are seconds past 5 pm (0–79), riders (1–150), maximum extension per light (0–15 seconds), traffic (260, 520 or 760 cars per hour on a reference lane) and the random seed (0–999999). The first table reports seconds since 5 pm. The website and this script use the same [simulation](king-model.ts).

### Would I switch priority off before leaving Spadina?

I try all 80 departure seconds with the same drivers. With the original settings, on 20 departures I expect the 504 to arrive at the same time with or without priority. I turn it off for those trips. I make the decision assuming the doors stay open for 16 seconds at John and 16 seconds at York.

Then I vary how long the doors actually stay open. I give each pair of whole-second stop times equal weight. I compare the rule with always allowing the streetcar to ask for priority, using 42 riders and one driver per car.

| Stop times at each stop | Cases | Cases where my rule delays the 504 | Net person-seconds saved per trip |
| --- | ---: | ---: | ---: |
| 16 s | 80 | 0 | +27.54 |
| 14–18 s | 2,000 | 30 | +9.66 |
| 12–20 s | 6,480 | 170 | −6.36 |
| 8–24 s | 23,120 | 1,044 | −42.39 |

At 12–20 seconds my rule saves drivers 208,251 seconds over 6,480 cases. A rider loses 5,940 seconds across those same cases. Multiply by 42 and I’ve cost everyone 41,229 seconds.

### What the original numbers describe

I chose signal offsets that would let me show a useful hold and a wasted one. On each 80-second clock, King gets 36 seconds, followed by four seconds for clearance, 36 for cross traffic and four for clearance. I subtract any extension from the cross street’s green. Cars keep a ten-metre gap and at most one car per lane clears a light every two seconds. Drivers enter from 4:57 until just before 5:06. I let the queues clear before scoring anyone.

The streets are simplified from the [City of Toronto Centreline](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial/FeatureServer/2). The traffic and clocks are synthetic. Everyone rides the full segment. Cars stay on their routes. There are no turns, blocked intersections, pedestrians or other streetcars. The results describe these assumptions and this arrival stream.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/).
