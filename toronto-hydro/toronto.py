"""Toronto residential electricity study. Python 3.11+, numpy, pandas, scikit-learn.
python toronto.py fetch     # optional, stream ~530 MB of Ontario archives, save hourly totals
python toronto.py train     # fit models and reproduce the backtest from toronto-input.csv
python toronto.py predict 2026-06-23  # replay one forecast from the saved feature history
python toronto.py forecast 2026-12-13  # use GEM forecast archive, independent of future labels
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from datetime import datetime
import hashlib, io, json, os, re, sys, time, zipfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'data' if ROOT.name == 'scripts' else ROOT
BASE = 'https://reports-public.ieso.ca/public/HourlyConsumptionByFSA/'
WX = ('https://previous-runs-api.open-meteo.com/v1/forecast?latitude=43.65&longitude=-79.38'
      '&start_date=2024-01-01&end_date=2026-07-31&hourly=temperature_2m_previous_day2'
      '&models=gem_seamless&timezone=EST')
CUTOFF = pd.Timestamp('2026-01-01')

def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=75) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

def aggregate(task):
    month, published = task
    cache = OUT / ('monthly-' + month + '.csv')
    if os.getenv('TORONTO_CACHE'):
        cache = Path(os.environ['TORONTO_CACHE']) / cache.name
        if cache.exists():
            return pd.read_csv(cache)
    archive = download(BASE + 'PUB_HourlyConsumptionByFSA_' + month + '_v1.zip')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        files = [f for f in z.namelist() if f.endswith('.csv')]
        if len(files) != 1:
            raise ValueError(month)
        with z.open(files[0]) as raw:
            chunks = pd.read_csv(raw, skiprows=3, chunksize=160000, dtype={'FSA':str})
            pieces = [c[(c.CUSTOMER_TYPE == 'Residential') & c.FSA.str.startswith('M',na=False)] for c in chunks]
    rows = pd.concat(pieces)
    if rows.duplicated(['FSA','DATE','HOUR','PRICE_PLAN']).any() or rows[['PREMISE_COUNT','TOTAL_CONSUMPTION']].isna().any().any():
        raise ValueError('Duplicate or missing meter totals: '+month)
    hourly = rows.groupby(['DATE','HOUR']).agg(mwh=('TOTAL_CONSUMPTION','sum'),
        premises=('PREMISE_COUNT','sum'),areas=('FSA','nunique')).reset_index()
    hourly['mwh'] = (hourly.mwh/1000).round(4)
    hourly['published'] = published
    hourly['source_sha256'] = hashlib.sha256(archive).hexdigest()
    if os.getenv('TORONTO_CACHE'):
        hourly.to_csv(cache,index=False)
    print(month, len(hourly), hourly.areas.min(), hourly.areas.max(), flush=True)
    return hourly

def fetch():
    index = download(BASE).decode()
    dates = dict(re.findall(r'_(202\d\d\d)_v1.zip</a>\s+(\S+)', index))
    tasks = [(d.strftime('%Y%m'),datetime.strptime(dates[d.strftime('%Y%m')],'%d-%b-%Y').date().isoformat())
             for d in pd.date_range('2024-02-01','2026-07-01',freq='MS')]
    with ThreadPoolExecutor(3) as pool:
        d = pd.concat(pool.map(aggregate, tasks), ignore_index=True)
    # Each IESO hour-ending label is paired with the forecast for its start, in fixed EST.
    d['time'] = pd.to_datetime(d.DATE) + pd.to_timedelta(d.HOUR-1, unit='h')
    assert pd.DatetimeIndex(d.time).equals(pd.date_range('2024-02-01','2026-07-31 23:00',freq='h'))
    w = pd.DataFrame(json.loads(download(WX))['hourly'])
    w.index = pd.to_datetime(w.pop('time'))
    w = w.rename(columns={'temperature_2m_previous_day2':'temp'})
    w['temp24'] = w.temp.rolling(24).mean().round(3)
    w['temp72'] = w.temp.rolling(72).mean().round(3)
    d = d.join(w, on='time', validate='one_to_one')
    assert d.notna().all().all() and (d.mwh>0).all() and (d.premises>0).all()
    d[['DATE','source_sha256','published']].assign(month=d.DATE.str[:7]).drop(columns='DATE').drop_duplicates().to_csv(OUT/'toronto-manifest.csv',index=False)
    d[['time','mwh','premises','areas','published','temp','temp24','temp72']].to_csv(OUT/'toronto-input.csv',index=False)
    print(d.describe())
def features(d):
    t = d.time.dt
    theta = 2*np.pi*t.dayofyear/365.25
    # Clock, weekday and season are known at issue time. Never use premise counts as predictors.
    return pd.DataFrame(dict(hour=t.hour, dow=t.dayofweek, weekend=(t.dayofweek>=5).astype(int),
                             month=t.month, sin=np.sin(theta), cos=np.cos(theta),
                             temp=d.temp, temp24=d.temp24, temp72=d.temp72))

def model(loss='absolute_error', quantile=None):
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(loss=loss, quantile=quantile, learning_rate=.07,
        max_iter=200, max_leaf_nodes=24, min_samples_leaf=24, l2_regularization=2,
        early_stopping=False, random_state=47)

def fit_predict(d, forecast=None):
    X = features(d)
    eligible = (d.published < CUTOFF-pd.Timedelta(days=2)) & (d.time<CUTOFF)
    test = d.time >= CUTOFF
    assert d.time.is_monotonic_increasing and d.time.is_unique
    assert X.notna().all().all() and d.loc[eligible, 'mwh'].gt(0).all()
    assert eligible.sum()==14592 and test.sum()==5088
    train, y = X.loc[eligible], d.mwh[eligible]
    future = X.loc[test] if forecast is None else features(forecast)
    keys = ['month','weekend','hour']
    medians = train.assign(load=y).groupby(keys).load.median()
    output = d.loc[test,['time','mwh','temp','temp24']].copy() if forecast is None else forecast[['time']].copy()
    output['typical'] = future.join(medians,on=keys).load
    if forecast is not None:
        if not np.isfinite(future.values).all():
            return output.assign(status='fallback_missing_weather').round(3)
        output['temp'] = future.temp
        output['status'] = np.select(
            [(future.temp>train.temp.max()) | (future.temp<train.temp.min()), future.temp>=25],
            ['review_unseen_temperature','review_heat'], default='model')
    output['calendar'] = model().fit(train.iloc[:,:6],y).predict(future.iloc[:,:6])
    output['weather'] = model().fit(train,y).predict(future)
    # Reserve entire weeks throughout the seasons to calibrate the interval only.
    calibration = ((train.index // (24*7)) % 5 == 4)
    fitted = [model('quantile',q).fit(train[~calibration],y[~calibration]) for q in (.10,.90)]
    def bounds(x):
        raw = np.stack([m.predict(x) for m in fitted])
        return raw.min(axis=0), raw.max(axis=0)
    lo, hi = bounds(train[calibration])
    scores = np.maximum(lo-y[calibration],y[calibration]-hi)
    adjustment = np.sort(scores)[int(np.ceil(.8*(len(scores)+1)))-1]
    output['q10'], output['q90'] = bounds(future)
    output['low'] = output.q10-adjustment
    output['high'] = output.q90+adjustment
    assert output.notna().all().all()
    return output.round(3)

def report(out):
    for col in ['typical','calendar','weather']:
        err = out[col]-out.mwh
        peaks = out.groupby(out.time.dt.date)[[col,'mwh']].max()
        print(col, 'MAE',err.abs().mean(),'RMSE',np.sqrt((err**2).mean()),'WAPE',err.abs().sum()/out.mwh.sum(),
              'bias',err.mean(),'peak MAE',(peaks[col]-peaks.mwh).abs().mean())
    out = out.assign(err=(out.weather-out.mwh).abs(),covered=out.mwh.between(out.q10,out.q90))
    print('Unadjusted, adjusted coverage, expansion',out.covered.mean(),
          out.mwh.between(out.low,out.high).mean(),(out.high-out.q90).mean())
    print(out.loc[out.mwh.idxmax()],out.loc[out.err.idxmax()])
    print(out.groupby(out.time.dt.month)[['mwh','weather','err','covered']].mean())
    print(out.groupby(pd.cut(out.temp,[-100,0,15,25,100],right=False),observed=True).agg(
        n=('err','size'),actual=('mwh','mean'),mae=('err','mean'),coverage=('covered','mean')))
    print('Top demand days',out.groupby(out.time.dt.date).mwh.max().nlargest(5))

def new_day(date):
    day = pd.Timestamp(datetime.strptime(date,'%Y-%m-%d'))
    if day<CUTOFF:
        raise ValueError('Forecast dates must follow training.')
    start = (day-pd.Timedelta(days=3)).date().isoformat()
    url = WX.replace('2024-01-01',start).replace('2026-07-31',date)
    idx = pd.date_range(start,periods=96,freq='h')
    try:
        w = pd.DataFrame(json.loads(download(url))['hourly'])
        if not pd.DatetimeIndex(w.time).equals(idx):
            raise ValueError('Missing or misaligned weather hours')
        temperatures = pd.to_numeric(w.temperature_2m_previous_day2, errors='coerce')
    except (OSError, KeyError, ValueError, AttributeError) as error:
        print('No complete weather feed. Using only the historical median.', error, file=sys.stderr)
        temperatures = pd.Series(np.nan,index=range(96))
    return pd.DataFrame(dict(time=idx,temp=temperatures,temp24=temperatures.rolling(24).mean().round(3),
                             temp72=temperatures.rolling(72).mean().round(3))).tail(24)

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['fetch','train','predict','forecast'])
    parser.add_argument('date',nargs='?')
    args = parser.parse_args()
    if args.command=='fetch':
        fetch()
        sys.exit(0)
    if args.command in ('predict','forecast') and not args.date:
        parser.error('Supply a date in YYYY-MM-DD format.')
    from threadpoolctl import threadpool_limits
    df = pd.read_csv(OUT/'toronto-input.csv',parse_dates=['time','published'])
    with threadpool_limits(limits=2):
        out = fit_predict(df, new_day(args.date) if args.command=='forecast' else None)
    if args.command=='forecast':
        print(out.to_csv(index=False,lineterminator="\n"),end='')
    elif args.command=='predict':
        day = out[out.time.dt.strftime('%Y-%m-%d')==args.date]
        if len(day)!=24:
            raise ValueError('Use a date between 2026-01-01 and 2026-07-31.')
        print(day.drop(columns='mwh').to_csv(index=False,lineterminator="\n"))
    else:
        out.to_csv(OUT/'toronto-forecast.csv',index=False)
        report(out)
