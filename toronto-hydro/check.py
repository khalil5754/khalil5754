"""Run from the study folder. Refit without any post-cutoff labels and compare saved predictions."""
import pandas as pd
import numpy as np
from threadpoolctl import threadpool_limits
from toronto import fit_predict, CUTOFF, OUT

raw = pd.read_csv(OUT/'toronto-input.csv', parse_dates=['time','published'])
ref = pd.read_csv(OUT/'toronto-forecast.csv',parse_dates=['time'])
assert len(raw)==21888 and len(ref)==5088
assert raw.time.diff().dropna().eq(pd.Timedelta(hours=1)).all()
assert ref.time.min()==CUTOFF and ref.time.max()==pd.Timestamp('2026-07-31 23:00')
assert raw.loc[raw.published < CUTOFF, 'time'].max()==pd.Timestamp('2025-09-30 23:00')
assert np.allclose(raw.loc[raw.time>=CUTOFF,'mwh'],ref.mwh,atol=.001)
raw.loc[raw.published>=CUTOFF,'mwh']=999999
raw['premises']=0
with threadpool_limits(limits=2):
    blind=fit_predict(raw)
columns=['typical','calendar','weather','q10','q90','low','high']
assert np.allclose(blind[columns],ref[columns],atol=.01,rtol=0)
assert ref.low.le(ref.high).all()
mae=(ref.weather-ref.mwh).abs().mean()
assert round(mae,1)==40.5
assert round(ref.mwh.between(ref.low,ref.high).mean()*100,1)==77.6
assert round(ref.mwh.between(ref.low,ref.high)[ref.temp>=25].mean()*100,1)==49.4
print("Time index, availability cutoff, blinded refit, ordering and metrics passed.")

future = raw.iloc[-24:][['time','temp','temp24','temp72']].copy()
future['temp'] = np.nan
fallback = fit_predict(raw, future)
assert len(fallback)==24 and fallback.status.eq("fallback_missing_weather").all()
assert 'weather' not in fallback and 'mwh' not in fallback
assert np.allclose(fallback.typical, ref.typical.tail(24))
print("Missing weather fallback passed.")
