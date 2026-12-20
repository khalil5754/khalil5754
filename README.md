# Hi, I’m Khalil.

I’m a data scientist in the Toronto area. I got into this through economics, which probably explains why I keep asking how much a bad prediction costs.

Back when I was at the University of Guelph, I wanted to know if a spike in stock market volatility was followed by a drop in foreign direct investment in Canada. In 2023, *SURG Journal* published my paper, [Canada’s Foreign Direct Investment Dependency Problem](https://doi.org/10.21083/surg.v15i1.7176).

I’ve since [revisited the question](https://khalilnayef.ca/projects/vix/). Try changing just one thing. Instead of using the highest daily close of the year for the VIX, use the average. How much does your answer change?

### [The missing arm](snowflake/)

If I broke an arm off a snowflake, how much of it could you draw back in? I built a [simulator](https://www.khalilnayef.ca/projects/snowflake/) where you can draw the weather, turn up the randomness and see when it pays to ignore the order of the branches.

### [Finding a planet in 41 numbers](transit-search/)

I trained a neural network to spot the dip in brightness when a planet passes in front of a star. It caught 233 of 252 transits when I told it exactly when to look. Three hours late, it caught four. I changed how I made the training examples and tried again.

### [Kepler’s blind spot](kepler-blind-spot/)

I gave a made-up planet a 365-day orbit around a real star. Start on day 444 and Kepler was watching for all four transits. Start a day earlier and it missed all four. I had to go through 1,460 possible starts to find that example.

### [One Minute Late](one-minute-late/)

Say I get off the subway at Kipling at 6:12:35 a.m. and give myself three minutes to walk to the 45A. If the subway is a minute late, I leave Kipling ten minutes later. I tried this with all 376 scheduled arrivals on a Tuesday.

### [The Revision Tax](revision-tax/)

I let my GDP model cheat by using revisions that came out years later. Its average error dropped. Take out May 2020 and the answer flips.

### [Can you call the Bank of Canada’s next move?](https://github.com/khalil5754/khalil5754/tree/main/next-move)

My model gave the June 2024 rate cut a 3.2% chance. I let it read the Bank’s statement and it went down to 3.0%. Over 32 decisions, both models got 20 right. Repeating the last move got 24.

### [How much electricity will Toronto households use tomorrow?](https://github.com/khalil5754/khalil5754/tree/main/toronto-hydro)

I used gradient boosting to bring the mean absolute error down from 68 to 41 MWh over 5,088 hours. I can make that sound a lot more impressive if you let me pick the day.

On March 2nd, 2026, I was off by just 0.171 MWh for the entire day. Add up the 24 hourly errors without letting the overestimates cancel out the underestimates and you get 530 MWh.

### [Which LLM would I use for $5?](https://github.com/khalil5754/khalil5754/tree/main/llm-selection)

I gave myself a $5 budget and looked at how nine models handled the same 100 product decisions. With equal weights on the three categories, I’d spend $4.90. If you get to pick the weights after I’ve picked the model, I’d spend 78 cents.

You can [read more of my work](https://khalilnayef.ca/), [find me on LinkedIn](https://www.linkedin.com/in/knayef/) or [email me](mailto:khalil.5754@gmail.com).
