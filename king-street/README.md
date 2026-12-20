# Ten seconds on King

[Follow the 504 from Spadina to Bay](https://www.khalilnayef.ca/projects/king-street/)

At 5:00:48 I send an eastbound streetcar down King twice. On the second trip I let it ask for up to ten extra seconds of green at each of six lights.

| Crossing | Usual lights | With priority | Lead |
| --- | ---: | ---: | ---: |
| University | 5:03:12 | 5:02:37 | 35 s |
| York | 5:03:24 | 5:03:10 | 14 s |
| Bay | 5:04:24 | 5:04:24 | 0 s |

The 504 gets through University early enough to spend another 21 seconds at York and 14 at Bay. Meanwhile 47 drivers on University finish their trips later. They lose 706 seconds between them.

[Leave seven seconds later](https://www.khalilnayef.ca/projects/king-street/?trip=55.10.520.504.-1.42.4) and the streetcar asks for one extra second at Peter and one at Simcoe. Each passenger saves 80 seconds. Twenty drivers lose 92 seconds in total. With two riders I’m ahead by 68 person-seconds.

## Run the comparison

From this folder, use Node 24 or newer. There are no packages to install.

```sh
node run.ts
node run.ts 55 42 10 520 504
node --test test.ts
```

The arguments are seconds past 5 pm (0–79), riders (1–150), maximum extension per light (0–15 seconds), traffic (260, 520 or 760 cars per hour on a reference lane) and the random seed (0–999999). The first table reports seconds since 5 pm. The website and this script use the same [simulation](king-model.ts).

## Would I switch priority off before leaving Spadina?

I try all 80 departure seconds with the same drivers. With the original settings, on 20 departures I expect the 504 to arrive at the same time with or without priority. I turn it off for those trips. I make the decision assuming the doors stay open for 16 seconds at John and 16 seconds at York.

Then I vary how long the doors actually stay open. I give each pair of whole-second stop times equal weight. I compare the rule with always allowing the streetcar to ask for priority, using 42 riders and one driver per car.

| Stop times at each stop | Cases | Cases where my rule delays the 504 | Net person-seconds saved per trip |
| --- | ---: | ---: | ---: |
| 16 s | 80 | 0 | +27.54 |
| 14–18 s | 2,000 | 30 | +9.66 |
| 12–20 s | 6,480 | 170 | −6.36 |
| 8–24 s | 23,120 | 1,044 | −42.39 |

At 12–20 seconds my rule saves drivers 208,251 seconds over 6,480 cases. A rider loses 5,940 seconds across those same cases. Multiply by 42 and I’ve cost everyone 41,229 seconds.

## What the numbers describe

I chose signal offsets that would let me show a useful hold and a wasted one. On each 80-second clock, King gets 36 seconds, followed by four seconds for clearance, 36 for cross traffic and four for clearance. I subtract any extension from the cross street’s green. Cars keep a ten-metre gap and at most one car per lane clears a light every two seconds. Drivers enter from 4:57 until just before 5:06. I let the queues clear before scoring anyone.

The streets are simplified from the [City of Toronto Centreline](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial/FeatureServer/2). The traffic and clocks are synthetic. Everyone rides the full segment. Cars stay on their routes. There are no turns, blocked intersections, pedestrians or other streetcars. The results describe these assumptions and this arrival stream.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/).
