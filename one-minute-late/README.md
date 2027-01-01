# One Minute Late

[Schedule snapshot](20261222.json) · [Run locally](#try-it) · [Limits](#what-about-actual-delays)

**[Hold or go?](dispatch.html)** Download the HTML file and open it in a browser. You get six calls at Kipling. Decide when to close the doors before you know how fast two people can walk.

I tested a one-minute subway delay against 376 scheduled westbound arrivals at Kipling Station. With a three-minute walk, 36 arrivals required a later 45A bus and one missed the last bus.

For example, the 6:12:35 a.m. arrival leaves 25 seconds to spare before the 6:16 bus. A minute late, I reach the stop at 6:16:35. The next bus leaves at 6:26.

Those are scheduled times for Tuesday, December 22, 2026. The minute of delay and the walk are my assumptions. I tried the same thing with every scheduled westbound arrival at Kipling that day, holding the buses on time.

| Walk | Could connect initially | Had to take a later 45A | Missed the last 45A |
| --- | ---: | ---: | ---: |
| 2 min | 376 | 22 | 0 |
| 3 min | 376 | 36 | 1 |
| 4 min | 375 | 48 | 0 |

Why does the last column go back to zero? The final subway arrives at 2:16:15 a.m. The last bus leaves at 2:20. With a four-minute walk I’d already missed it before I added the delay.

I count a tie as making the bus. The cost is the difference between two bus departure times. I count each train once, regardless of how many people were on it. Missing the last bus gets its own column because I don’t know what I’d do next.

## Try it

Run `python kipling.py` with Python 3.10+ and no dependencies. [The snapshot](20261222.json) contains only the two sorted lists of times, in seconds since the start of the service day. Keeping hours past 24 avoids putting the last train before the first one. Run `python -m unittest` for boundary cases.

To try another service day, download [TTC Routes and Schedules](https://open.toronto.ca/dataset/ttc-routes-and-schedules/) and [TTC Subway Delay Data](https://open.toronto.ca/dataset/ttc-subway-delay-data/) (the CSV starting in 2025). Use a date covered by your schedule.

```
python kipling.py schedule.zip 20261222 delay.csv
```

The schedule changes. My December 17 download included 127 weekday northbound 45A trips. Five didn’t allow pickup at Kipling, leaving 122 departures. I applied service exceptions and excluded stops where passengers couldn’t board or alight.

## What about actual delays?

I found 172 positive delay reports through October 2026 labelled exactly KIPLING STATION, westbound, on the Bloor–Danforth line. The median reported delay was four minutes. There are other spellings of the station name. More importantly, the incident log doesn’t tell me how many trains arrived on time. Dividing 172 by the number of trips in a different schedule would give me a pretty meaningless probability.

## Would you hold the bus for 30 seconds?

For the 6:16 bus at the top of the page, I’d still miss it by five seconds. Try a 6:16:20 arrival at the bus stop instead. A 30-second hold saves me 9½ minutes compared with catching the 6:26. If 30 people are already on board, they lose 15 minutes between them. I need one other person making the transfer for the two of us to come out ahead of that cost.

Run `python hold.py` to replay each delayed train separately. Keep the three-minute walk, the one-minute delay and 30 people on the bus. Only hold a bus if the delay costs the connection and a full 30-second hold restores it before the next departure.

| People transferring | Net time saved | Break-even | Net time lost | Last bus recovered |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0 | 18 | 1 |
| 2 | 17 | 1 | 0 | 1 |
| 3 | 18 | 0 | 0 | 1 |

Each cell counts trains. Of the 36 misses with a later bus, half were beyond the reach of a 30-second hold. The last bus is separate because there’s no next departure to measure against.

This is a break-even calculation. I assumed passenger counts, treated every minute equally and stopped the clock at Kipling. Before recommending a hold I’d want counts of people transferring, people already aboard and people waiting downstream.

## What if the driver leaves as soon as I board?

I gave the driver permission to wait up to 30 seconds. Why spend all 30 if I show up after ten?

With ten minutes between buses and 30 people aboard, waiting ten seconds costs them five passenger-minutes. I save nine minutes and 50 seconds. In fact, the longest whole-second hold that saves time for one rider and the group combined is 19 seconds. Each extra second costs the 30 people aboard a second apiece and cuts my saving by another second.

The second table from `python hold.py` uses the same 18 connections with later service. For a single transferring rider, leaving on arrival turns **8 of 18** losses into gains. With two riders transferring together, all 18 save time. The last bus stays separate.

Both comparisons assume the driver knows who will make it within 30 seconds. I’ve also allowed zero time to board. That makes this an optimistic benchmark.

## What if my three-minute walk takes three minutes and ten seconds?

Two people are transferring together. The driver expects them within 30 seconds, waits until they board or the clock runs out, and leaves. If they’re already there, the bus leaves on time.

I kept the same 18 predicted connections and changed the walk **after** deciding which buses to hold. Otherwise I’d quietly drop the cases where the driver waited for nothing. Run `python uncertainty.py` to reproduce the totals.

| Actual walk | Already aboard | Caught during hold | Timed out | Net passenger-minutes saved |
| --- | ---: | ---: | ---: | ---: |
| 2:45 | 7 | 11 | 0 | +162.4 |
| 3:00 | 0 | 18 | 0 | +172.5 |
| 3:05 | 0 | 12 | 6 | +16.9 |
| 3:10 | 0 | 8 | 10 | −84.7 |
| 3:15 | 0 | 7 | 11 | −122.9 |

At 3:10 the driver still saves eight transfers. The other ten holds cost 15 passenger-minutes each and wipe out the gain. I’d measure how often riders actually reach the bus within the wait limit before recommending this rule.

These are sums across separate scenarios, each with 30 people aboard. I applied the same timing error to every walk to test for systematic bias. The schedule alone can’t tell me how often any of these scenarios occurs.

## How much room do I have to be wrong?

If the walk could run 15 seconds long, I’d only ask the driver to wait when we’d still save time at that limit. Two people transferring, 30 on board, leave as soon as we get there.

That cuts the list from 18 possible holds to seven. With a three-minute walk I give up 74.4 passenger-minutes of savings. With a 3:15 walk I save 42.1 instead of losing 122.9.

Run `python guard.py` to try different buffers. For each connection I check both the driver’s 30-second limit and the cost to people aboard. With eight minutes between buses, waiting the full 30 seconds breaks even. I’d want us there by second 29.

## Who’s waiting farther up Kipling?

Holding the 2:13 p.m. bus for ten seconds costs people at later stops **19 times** as much waiting time as holding the 2:23 bus for ten seconds, under a simple assumption about how people arrive.

The 2:13 bus already has a 13-minute gap ahead of it and ten minutes behind. The 2:23 bus has ten on each side. A hold stretches the first gap and shrinks the second. If people arrive at a steady rate, the longer gap has more people in it to begin with.

Run `python downstream.py` for the original 18 transfers with the three-minute walk. At five arrivals per minute across all later stops combined, the estimated saving drops from 172.5 to 154.3 passenger-minutes. I assumed everyone could board, the same gaps at every stop and no time made up along the way. I’d need actual stop arrivals and bus loads to price this properly.

Would I still hold all seven buses with that 15-second buffer? At a 3:15 walk, **the 2:13 and 2:33 p.m. holds lose time** once I count the people waiting up the road. Both transfers still make it.

The second table in `python downstream.py` counts five arrivals per minute when scoring both rules. If I also use that rate to decide when to wait, I’d hold five buses. At a 3:15 walk, savings rise from 21.4 to 24.2 passenger-minutes. At 3:00 they fall from 91.3 to 70.4.

## What’s one more second worth?

Say the walk takes three minutes 60% of the time and 3:20 the rest. I’d hold seven buses. Change that 3:20 to **3:21** and I’d hold five. On the two extra buses, the riders go from arriving right at the 30-second limit to watching the bus leave.

I kept the same hold decisions and varied how often the longer walk happens. Each row assumes the same mix at every connection. Read across for the rule that saves the most passenger time among the three options.

| Longer walk | Hold seven | Hold five | Always leave on time |
| --- | ---: | ---: | ---: |
| 3:15 | Below 88.1% | Above 88.1% | Never |
| 3:20 | Below 65.5% | 65.5% to 87.3% | Above 87.3% |
| 3:21 | Below 31.7% | 31.7% to 44.9% | Above 44.9% |

Run `python walk_mix.py` for the pairwise comparisons. The cutoffs are rounded ties. The schedule can’t tell me how often riders actually make that last second.

**Does boarding count toward the 30 seconds?** Give the two riders three seconds in total to board. If the bus has to leave by second 30, the driver stops waiting at second 27. Now five holds beat seven for both walks. If riders can start boarding at second 30 and leave at second 33, that one second of walking still changes the winner.

| Deadline | Longer walk | Seven holds | Five holds |
| --- | --- | ---: | ---: |
| Finish boarding by 30 s | 3:20 or 3:21 | −0.33 | +6.03 |
| Start boarding by 30 s | 3:20 | +32.93 | +29.57 |
| Start boarding by 30 s | 3:21 | −5.90 | +2.35 |

These are passenger-minutes saved versus leaving on time, with the same 60/40 mix and the same buses held. Both deadlines and the boarding time are assumptions. Run `python boarding.py` to vary boarding time from zero to ten seconds.

## When should I give up waiting?

The six calls in the game are handpicked. I also tried all 53 connections across the five schedules below with both neighbouring buses and enough time for the faster pair to board. Each is a separate one-minute subway delay. I used the same 60/40 walk mix, 30 aboard, three seconds to board and five arrivals per minute at later stops with Kipling’s gaps.

Giving riders until second 27 saved 120.46 passenger-minutes versus leaving on time. Leaving if nobody showed up by the first predicted arrival saved **179.64**. Choosing the best of those two deadlines or leaving on time for each case saved 262.40. Run `python dispatch.py` to reproduce the totals and the game scores.

**One second of uncertainty reverses that result.** I let each walk finish a second early, exactly on time or a second late, with equal chances. The average walk stayed the same. A driver who leaves at the first predicted arrival now misses a third of the faster pairs.

| Timing error | First predicted arrival | Wait up to 27 s | Game choices | Game choices with 2 s grace |
| --- | ---: | ---: | ---: | ---: |
| None | +179.64 | +120.46 | +262.40 | +250.82 |
| ±1 s | −9.08 | +104.84 | +161.56 | +242.89 |
| ±2 s | −43.16 | +98.06 | +143.34 | +241.38 |

These are expected passenger-minutes saved across the same 53 cases. I fixed the game’s best choices before adding any timing error. The grace period extends the 26 short waits by two seconds. The other 12 holds and 15 decisions to leave stay put. The last row gives each whole second from −2 to +2 equal weight. These are assumed walks. The sharp reversal comes from setting a deadline exactly where so many riders arrive.

## What if I only know the average walk and its range?

Both of these walks average 3:08. The two-second grace rule saves **250.82 passenger-minutes** if 60% take 3:00 and 40% take 3:20. It loses **77.10** if 80% take 3:05 and 20% take 3:20.

I let the walk take any whole number of seconds from 3:00 to 3:20, keeping the mean at 3:08 for each connection. For each bus I chose the deadline with the highest worst-case expected saving, including the option to leave immediately.

| Same 53 cases, passenger-minutes saved | Holds | Original mix | Worst common mix | Worst mix per connection |
| --- | ---: | ---: | ---: | ---: |
| Game choices | 38 | +262.40 | −48.15 | −49.07 |
| Two seconds of grace | 38 | +250.82 | −77.10 | −78.02 |
| Maximize the minimum | 19 | +189.33 | +187.15 | +157.79 |

Run `python walk_bounds.py` to check every deadline from 0 to 27 seconds. The same savings were possible with just the game’s three options. The worst mix can always be found by checking one or two walk times because expected savings are linear in the probabilities and only their sum and mean are fixed. The bounds depend on the assumed range, loads and bus gaps. They describe averages across scenarios, not a promise to each rider.

## What if the slow walks happen on the buses I hold?

Keep the same 60/40 split across all 53 cases, giving each case equal weight. I can give all 19 holds a 3:20 walk and still have some slow walks left for the other 34 buses. The same deadlines now **lose 23.48 passenger-minutes**. The average walk is still 3:08.

How extreme is that? Even assigning slow walks first where they do the most damage, **85.66%** of walks on the 19 holds have to be slow to erase the gain. That’s a break-even point in the model. I don’t have walk times by departure to say how close Kipling gets.

I reran the choice using only the 3:00–3:20 range. For each bus I picked the deadline that did best on its worst walk. That cuts the list to 11 holds and the original saving from 189.33 to 155.44 minutes. Even giving each bus its worst walk still saves **67.22 passenger-minutes**. Run `python walk_bounds.py` to reproduce both tests.

**Why wait if we miss the bus anyway?** At 2:15 a.m. on January 1 (26:15 on the December 31 schedule), the previous bus left 12 minutes ago and the next one is 20 minutes away. Those gaps persist at all 45 later stops. If we miss the 27-second deadline, 30 people aboard lose 13.50 passenger-minutes. At five arrivals per minute across later stops, evening out the gaps saves 16.99. The hold breaks even at about **3.97 arrivals per minute**. I don’t know how busy those stops are at 2 a.m.

I let demand range from zero to five arrivals per minute, split any way across the stops. I kept each deadline and cancelled a hold at departure if any walk or demand pattern could wipe out its gain. With 30 aboard, only the 2:15 fails. With 40 aboard, keeping eight of the 11 turns a worst-case loss of 9.93 passenger-minutes into a saving of 12.57. The last table from `python stop_gaps.py schedule.zip` uses each stop’s scheduled gaps and assumes the delay lasts the whole trip.

**Where are people getting off?** On that same 2:15, suppose we miss the bus and one rider gets off at each of the first 30 stops. The driver starts making up the 27 seconds after Taber Road, recovering evenly in scheduled travel time. Should the bus be back on time by Farr Avenue or by Steeles?

I’d previously counted only waiting time for later riders and split five arrivals per minute across all 45 stops. Steeles is the last stop. I redistributed those arrivals over the 44 places you can still board and go somewhere. I also followed riders to their destinations. Anyone who catches the bus during the hold would otherwise have taken the next one.

| Passenger-minutes saved versus leaving on time | Later riders’ wait only | Including their ride, across all destination mixes |
| --- | ---: | ---: |
| Back on time by Farr | +0.06 | +0.69 to +22.33 |
| Back on time by Steeles | +1.06 | +1.68 to +24.92 |

My earlier estimate of a 0.24-minute loss at Farr disappears. Even keeping the old arrival rate at each of the 44 stops, the smallest saving including ride time is 0.37 minutes.

If everyone boarding along the way rides one stop, the slower recovery saves another minute. Switch **12.66%** of riders at each stop before Farr to a trip ending at Farr and the two plans tie. Above that share the faster recovery wins. Run `python recovery.py schedule.zip` to compare both plans with the same destinations. I checked the adjacent buses serve the same stops. Demand, exits, room to board and recovery are assumptions.

**What if the bus fills up?** Keep the missed transfer and early exits. Give the 2:15 a hypothetical capacity of 54 people. If everyone boarding before Farr rides to Farr and the bus recovers by then, holding saves **3.72 passenger-minutes on average but loses time 52.47% of the time**.

The original riders lose 13½ minutes between them. Getting one extra person to Farr saves 20 minutes. When both departures fill up, someone boarding early just takes a spot someone farther up Kipling would have used.

| Capacity on the 2:15 | Mean minutes saved by recovering at Farr | Chance of a net saving at Farr | Mean minutes saved by recovering at Steeles |
| ---: | ---: | ---: | ---: |
| 53 | −0.87 | 36.35% | −8.44 |
| 54 | +3.72 | 47.53% | −3.79 |
| 55 | +8.34 | 58.02% | +0.93 |

Run `python capacity.py schedule.zip`. To get five arrivals per minute across 44 stops, I put one rider at each stop every 528 seconds with an independent, uniformly random start. Both departures face the same arrivals and capacity. From Farr onward, everyone rides one stop. I assume the next bus has room for anyone left behind and boarding takes no extra time. The probabilities describe that arrival model. I don’t have observed queues or vehicle capacities.

**Can the timing of arrivals change the answer?** At 53 places, yes. Keep the same five riders per minute on average and recover by Farr. With irregular solo arrivals the hold picks up slightly fewer extra riders, but it also leaves fewer people behind farther up Kipling. That flips the sign.

| Arrivals at each stop | Riders who catch the bus thanks to the hold | Riders displaced downstream | Mean passenger-minutes saved | Chance of saving time |
| --- | ---: | ---: | ---: | ---: |
| Regular | 1.763 | 1.131 | −0.87 | 36.35% |
| Random singles | 1.714 | 0.954 | +1.69 | 39.32% |
| Random pairs | 1.669 | 0.893 | +2.03 | 29.94% |
| Random groups of four | 1.604 | 0.828 | +2.03 | 19.48% |

Pairs and groups of four give the same average saving to two decimals. With groups of four, the hold helps on only one trip in five.

Run `python queues.py schedule.zip`. The random cases use independent Poisson arrivals at each stop, with groups of four arriving a quarter as often as singles. Groups can split. I track both buses stop by stop on the same queues because a place opening up later can’t help someone already left behind. Rider counts are means per trip.

**One rider can flip the decision.** Keep 53 places and regular arrivals. If the first person in line at Bloor gets off at Taber instead of Farr, holding goes from costing 0.87 passenger-minutes to saving **3.27** on average. That rider arrives 27 seconds late. Their seat can save someone else 20 minutes, and the held bus is more likely to need it.

I changed the first arrival’s destination at one stop at a time, testing every earlier exit before Farr. Holding saved time on average in **740 of 741** cases. Only Penlea to Finch still favoured leaving on time, by 0.70 minutes. With random singles, holding stayed ahead in all 741. These are hypothetical trips, each with its own average. The counts don’t tell us how often to hold a bus. Run `python early_exit.py schedule.zip`.

**How much boarding time wipes out that gain?** Keep the Bloor to Taber rider. At four seconds per additional boarding the hold saves **0.21 passenger-minutes** on average. At five seconds it costs **0.70**. The extra second lets more people catch the held bus before Farr (0.962 extra riders versus 0.943 per trip), but everyone still aboard pays for the delay.

I took the on-time trip as the baseline. At each stop I counted the queue on arrival, then added time for each extra boarding or gave it back for each fewer boarding. That changes who can catch the bus at later stops. The driver still makes up the original 27 seconds by Farr. Any extra boarding delay carries through. The sign changes between 4.23 and 4.24 seconds in this model.

**What do TTC passenger counts suggest?** [Miller et al. (2018), Figure 1](https://tmg.utoronto.ca/files/Reports/Surface%20Transit%20Speed%20Updating%20Report_Final.pdf#page=5) estimated 1.9577 seconds per boarding and 1.1219 per exit from 89,598 observations on one day. They excluded intersection stops. I don’t have measurements for this late-night 45A.

I used both estimates in `python dwell.py schedule.zip`. Both buses stop everywhere, so the fixed time per stop cancels. Different exit counts at Farr affect riders farther up the line. At 53 places, holding saves **1.92 passenger-minutes** if the Bloor rider gets off at Taber and costs **2.10** if they stay until Farr. At 52 places both trips favour leaving on time. At 54 both favour holding.

**Would the crowding icons be enough?** [Route 45’s daily totals](https://cdn.ttc.ca/-/media/Project/TTC/DevProto/Documents/Home/Transparency-and-accountability/2025-Fall-Service-Hours-and-Boardings-by-Route.pdf#page=1) can’t tell me who was aboard at 2:15. I tried the [TTC’s occupancy bands](https://www.ttc.ca/en/riding-the-ttc/Real-Time-Bus-Occupancy-Info) instead. I treated its approximate 51-person standard bus capacity as a hard limit and assumed an accurate reading at departure. The guide includes 15 riders in both lower bands, so I checked both.

I kept the missed transfer, spread the original riders’ exits over the first 30 stops and tried both destinations for the Bloor rider. For each reading I picked the action that gave up the fewest passenger-minutes in the worst case, compared with knowing both the load and destination. I averaged over queue arrivals before comparing actions.

| Information at departure | When to hold | Worst loss from choosing wrong |
| --- | --- | ---: |
| None | Never | 7.69 min |
| Occupancy band | One icon only | 2.12 min |
| Exact count | 0–13 aboard | 1.18 min |

Even a perfect count leaves a gap. At 15 aboard, holding saves 0.55 minutes if the Bloor rider exits at Taber and costs 2.12 if they ride to Farr. Run `python occupancy.py schedule.zip`. This only prices the case where the pair misses the bus despite the hold.

**What if the count is stale?** Suppose up to 12 more people board after the reading. One icon could mean anything from an empty bus to 27 aboard at departure. The best rule using the three icons now leaves every time. Its worst loss is back to **7.69 passenger-minutes**.

A single yes/no alert does better. Hold if the last count was **seven or fewer**. The worst loss drops to **4.03 minutes**, matching what I could do with the full stale count. If the load could also fall by 12, the cutoff rises to 13 and the loss to 6.87.

I tried every cutoff, including always holding and always leaving. For each assumed limit on the change in load from 0 to 51, the best cutoff matched a separate decision for every reading. I don’t know how stale the readings actually are. Run `python stale.py schedule.zip`.

**What if we actually catch the bus?** With 30 aboard and 51 places, the two of us save almost 40 passenger-minutes getting to Farr. But if the Bloor rider goes to Farr too, an average of 1.63 fewer people board along the way than if the bus left on time. Even when we make it, everyone combined **loses 7.34 minutes**.

The driver has to decide before seeing us. I gave us a 60% chance of reaching the doors 23 seconds late and a 40% chance of taking 43 seconds. At 1.9577 seconds each to board, the last whole second we can start is 26. If we’re still missing then, the bus goes. The driver makes up the wait by Farr. Extra boarding time carries through.

| Places on the 2:15 | Mean passenger-minutes saved if the Bloor rider exits at Taber | At Farr |
| ---: | ---: | ---: |
| 51 | −4.30 | −7.93 |
| 52 | +1.12 | −3.83 |
| 53 | +7.60 | +1.59 |

With 53 places I’d wait under either destination assumption. The missed-transfer calculation alone would have told me to leave if the Bloor rider went to Farr. Run `python transfer.py schedule.zip`. The capacities and walk odds are hypothetical. I still assume the next bus has room for everyone left behind.

**What if the next bus fills up too?** With 52 places and the Bloor rider going to Farr, waiting goes from costing 3.83 passenger-minutes to **saving 7.18**. Holding the 2:15 leaves 0.55 fewer people waiting after the 2:35 on average. Each faces another 20 minutes. That’s almost the entire 11-minute difference.

I checked that the 2:35, 2:55 and 3:15 serve the same stops 20 minutes apart. I kept the regular arrivals at all 39 stops before Farr until the 2:35 passed each one, then stopped adding riders. All of them ride to Farr. Apart from the pair if they missed the 2:15, the later buses start empty and run on schedule. Everyone gets a ride by the 3:15.

What if arrivals continue through the last 45A? Even the shortest gap brings at least two new riders per stop, enough to fill each later bus. At 52 places, **113.77** people on average miss the last bus if the 2:15 leaves on time and **113.22** if it waits. I left those misses unpriced. These large numbers come from extending my assumed demand for a full hour. I don’t have counts for that night. Run `python spillover.py schedule.zip`.

**Do those stops get busy together?** Give each of the 39 stops a coin flip. Heads, people keep arriving for five minutes after the scheduled pickup. Tails, they keep arriving for 15. The driver decides whether to hold the 2:15 before seeing the result.

With 52 places and a separate coin at each stop, waiting **costs 1.68 passenger-minutes** on average. Use one coin for the whole route and waiting **saves 1.68**. Each stop sees exactly the same odds either way. With one coin, half the nights get 15 minutes of arrivals at every stop. A place on the 2:15 can spare someone a second 20-minute wait.

For comparison, if arrivals always last ten minutes, waiting costs 3.74 minutes. The first whole second with a gain is 10:57 after each scheduled pickup. That precision comes from the assumed regular arrivals. Run `python busy_stops.py schedule.zip`.

**How many stops need to share a coin?** Ten in this simulation. I gave one stretch of neighbouring stops a common coin and kept the rest independent. I tried all 780 stretches before Farr, keeping the same 52 places and the same odds of a five or 15-minute arrival period at every stop.

With nine stops, holding costs about three passenger-seconds on average in all 31 locations. With ten, it saves about 15 passenger-seconds in all 30. Moving a stretch of any fixed length changes the result by less than a tenth of a passenger-second. That’s a narrow margin on a route where I assumed identical arrival rates and a common destination. Run `python neighbours.py schedule.zip`.

**Would I still wait at ten?** No. I kept total demand fixed and made 13 consecutive stops 10% busier, cutting arrivals at the other 26 by 5%. I tried the first, middle and last thirds in turn. Holding now costs **18 to 37 passenger-seconds** across all 90 ways to place the busy third and the ten stops sharing a coin. At 12 stops I’d wait in 45 of 84 cases. At 13 I’d wait in all 81.

Make the last third 20% busier and cut the rest by 10%, and even one coin for all 39 stops gives a virtual tie (less than a tenth of a passenger-second). At 50% busier and 25% quieter, the regular spacing itself guarantees at least two riders per busy stop and one per quiet stop in the 12-minute gap. That’s 52 riders for 52 places before counting either of us. I’d want to see how often people actually arrive that evenly before trusting a cutoff.

**What if people arrive together?** I put the first ten stops on one coin and gave every stop before Farr the same average of one rider every 8.8 minutes. I alternated short and long gaps at each stop, starting at a random point in the cycle. Here’s what holding saves in passenger-minutes.

| Gaps between riders | If everyone left behind fits on the 2:35 | Extra saving when the 2:35 can fill up | Total |
| --- | ---: | ---: | ---: |
| Always 8.8 minutes | −3.83 | +4.07 | +0.24 |
| 6.6 then 11 minutes | −3.83 | +3.46 | −0.36 |
| 4.4 then 13.2 minutes | −0.02 | +4.13 | +4.11 |
| Pairs every 17.6 minutes | +4.25 | +6.36 | +10.61 |

In the first two rows the hold gets the same 0.55 extra riders aboard on average. The decision flips because fewer people avoid another 20-minute wait. With 4.4 and 13.2 minute gaps, I’d wait even if every stop flipped its own coin. That also held when the last third was 10% or 50% busier and I scaled the gaps to preserve each stop’s rate. Nobody misses the last bus in these simulations. I don’t know the actual gaps. Run `python arrival_gaps.py schedule.zip`.

**Would I wait if it cost people time most nights?** Yes, if the aim is to save the most passenger-minutes overall. With random solo arrivals and independent cutoffs, waiting helped on **38.75% of nights** and still saved **9.39 passenger-minutes per night** on average. With evenly spaced riders at the same rate it cost 1.68.

| Random arrivals before Farr | Mean minutes saved with independent cutoffs | First ten stops share a cutoff | All 39 share one | Nights with a gain, independent cutoffs |
| --- | ---: | ---: | ---: | ---: |
| Singles | 9.39 | 10.57 | 15.89 | 38.75% |
| Pairs | 13.54 | 14.13 | 18.63 | 35.62% |

I ran 100,000 nights per row with independent Poisson arrivals at each stop. Pairs arrive half as often and can split. I replayed the same riders and walks under both policies. Sharing one cutoff across all stops added 6.50 minutes of savings for singles (6.28 to 6.72) and 5.09 for pairs (4.84 to 5.34). Those approximate 95% intervals cover simulation noise only, adjusted across six means and four paired differences.

I stopped counting time at the last bus. Nobody missed it in these runs. Even with 15 minutes of arrivals everywhere, the model puts the chance of leaving anyone behind below one in six million per night for either group size. That bound depends on arrivals stopping. Run `python random_queues.py schedule.zip`.

**What could I count at 2:15?** The previous bus has passed just 19 of the 39 stops before Farr. Suppose I could see everyone who’s joined those queues since it passed. On 50,000 simulated nights with solo arrivals and independent cutoffs, the best threshold was to **wait if I counted 14 riders or fewer**.

I froze that rule and tested it on 100,000 new nights per row. I also trained two rules that cheat by counting right up to each scheduled pickup. The table shows extra passenger-minutes saved per night over always waiting.

| Arrivals | At departure, 19 stops | Future counts, same 19 stops | Future counts, all 39 stops |
| --- | ---: | ---: | ---: |
| Singles | +1.38 (1.26 to 1.49) | +3.18 | +8.12 |
| Pairs | +0.59 (0.44 to 0.74) | +2.21 | +7.90 |

Even at the same 19 stops, looking ahead more than doubled the apparent gain. With solo arrivals the departure rule held 71,129 times and saved time on 33,784 of those holds. Nobody missed the last bus. The approximate 95% intervals cover simulation noise on the test nights, adjusted for six comparisons. I don’t have live queue counts. Run `python queue_signal.py schedule.zip`.

**What if the last count came in at 2:12?** Three minutes earlier, the previous bus had passed only 15 stops. With that older count the 14-rider rule left on time just 496 times in 100,000 new solo nights. Fitting the cutoff again on the original 50,000 solo nights brought it down to 9. The whole difference comes from nights when 10 to 14 people were waiting.

| Arrivals | Decisions changed per 100,000 nights | Passenger-minutes saved per night by lowering the cutoff |
| --- | ---: | ---: |
| Singles | 15,381 | +0.52 (0.41 to 0.63) |
| Pairs | 23,953 | −0.43 (−0.61 to −0.24) |

With pairs and the same average arrival rate, the new rule even lost 0.23 passenger-minutes a night against always waiting. Nobody missed the last bus in either simulation. I used the same arrivals for all seven readings from 0 to 11 minutes old. The approximate 95% intervals cover test simulation noise only, with a Bonferroni adjustment for 42 comparisons. Run `python queue_age.py schedule.zip`.

## Does Tuesday’s rule travel?

Only one of four other timetables separated the rules. On **January 2**, counting people at later stops meant letting the 7:40 and 9:19 p.m. buses leave on time, saving another 5.67 passenger-minutes. On the other three timetables the drivers would make exactly the same decisions either way.

I kept Tuesday’s 15-second buffer, three seconds to board, a hard departure limit of 30 seconds and the 60/40 mix of 3:00 and 3:20 walks. Both columns count later stops when scoring. Each cell shows holds and passenger-minutes saved versus leaving on time across separate scenarios.

| Service day | Decide at Kipling only | Include later stops |
| --- | ---: | ---: |
| Dec 22 (original) | 7 / −0.33 | 5 / +6.03 |
| Dec 26 | 4 / +32.97 | 4 / +32.97 |
| Dec 27 | 3 / +15.91 | 3 / +15.91 |
| Dec 31 | 6 / +79.48 | 6 / +79.48 |
| Jan 2 | 7 / +24.27 | 5 / +29.94 |

At a three-minute walk the delay cost one last bus on Tuesday and none on the other schedules. On Dec 26 and 27, 17 trains each day already arrived too late for the last 45A. On Jan 2 one did. I left those out of the savings.

Run `python service_days.py` for the [additional schedules](other_days.json). The [Toronto feed](https://open.toronto.ca/dataset/ttc-routes-and-schedules/) dated Dec 24 covers Dec 20, 2026 through Jan 2, 2027. I matched all 14 days to five distinct pairs of train and bus timetables, including an exact match to Tuesday. These are scheduled connections. Actual arrivals remain unknown. Verify with `python service_days.py schedule.zip` (SHA-256 `ea7dbd9ecb2ed7371cf11146c3cb24aae90654511036ca49ea43d8324e589adb`).

## How full is the bus?

With 35 people aboard, Tuesday’s five holds cost **1.77 passenger-minutes** between them. Three still save time individually. Keeping just those three saves 1.03 minutes versus leaving on time. At 40 aboard I’d skip all five.

I kept the hold lists above and asked how many riders could be on each bus before the whole list stopped saving time. For the rule that counts later stops, that cutoff ranged from **33 riders on Dec 22 to 81 on Dec 31**. These are mathematical limits. I assumed the same load on every bus and room for both transfers.

Run `python crowding.py` for both lists. The extra check uses the onboard count at departure and averages the gains and costs over both possible walks before deciding whether to cancel a hold. It assumes the same walk mix and boarding time even on busier trips. I don’t have observed loads to check that.

### Do the gaps at Kipling last all the way up the route?

On January 2 the 12:08 p.m. bus leaves ten minutes behind the previous 45A and twelve minutes ahead of the next one. A short hold evens out those gaps at Kipling. Farther north, the bus can already be closer to the one behind it.

I checked the 23 holds selected by the rule that counts later stops across the five timetables. Using each stop’s own scheduled gaps changed the savings on just two buses. For the 12:08, the largest onboard count that still made waiting worthwhile fell from **53 to 44**. With 45 aboard, a projected gain of 2.74 passenger-minutes became a near tie (−0.02).

Run `python stop_gaps.py schedule.zip` with the Dec 24 feed. I split five arrivals per minute evenly across 45 later stops and included any northbound 45A allowing pickup there, even if it skipped Kipling. I kept the same holds, walks and boarding times. The timetable gives me the gaps. I still have to assume how many people wait at each stop and how much of the hold reaches them.

**Where would I count riders first?** On the January 2 trip. Keep five arrivals per minute in total and suppose no stop gets more than 10% of them. With 45 aboard, holding the 12:08 could cost **3.41 passenger-minutes** or save **1.68**. With 34 or fewer aboard it saves time however those riders are spread out. With 51 or more it never saves time.

The second table from `stop_gaps.py` gives the extremes. Each stop’s waiting cost scales with its share of arrivals. I put 10% at each of the ten costliest stops, then did the same at the ten cheapest. The cap is hypothetical. On 21 of the 23 trips, moving riders between stops made no difference at all.

## Why not just move every bus back a minute?

Say every train runs a minute late. I move the whole 45A schedule a minute later to match. That fixes all 37 missed connections from the three-minute walk example. I’d still hesitate.

| Effect on the transfer | Trains | Total change in departure time |
| --- | ---: | ---: |
| Leave on an earlier bus | 36 | 322 minutes saved |
| Same bus, one minute later | 339 | 339 minutes lost |
| Get the last bus back | 1 | Unknown |

With one person transferring per train, that’s **17 minutes lost** across the 375 trips I can price. Getting the last rider home might be worth that on its own.

Run `python offset.py` for shifts in both directions, with on-time and delayed trains. I used the same train arrival times in each pair of schedules and counted everyone who could transfer, including people who never had a close call. This comparison only covers transfers at Kipling. It leaves out through riders, later stops and whether the revised timetable would work for the rest of the route.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/).
