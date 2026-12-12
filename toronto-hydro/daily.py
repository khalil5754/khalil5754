"""Issue tomorrow's Toronto residential forecast once. Reconcile with IESO v1 releases."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
import toronto as study

TORONTO = ZoneInfo("America/Toronto")
LEDGER = study.OUT / "toronto-live.json"
HISTORY = study.OUT / "toronto-input.csv"


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def tomorrow(clock):
    return (clock.astimezone(TORONTO).date() + timedelta(days=1)).isoformat()


def forecast(day):
    history = pd.read_csv(HISTORY, parse_dates=["time", "published"])
    features = study.new_day(day)
    with threadpool_limits(limits=2):
        prediction = study.fit_predict(history, features)
    issued = now()
    if day != tomorrow(issued):
        raise RuntimeError("Day changed while fitting. Run again.")
    fallback = "weather" not in prediction
    if fallback and issued.astimezone(TORONTO).hour < 18:
        raise RuntimeError("Incomplete weather. Retry today, median fallback available after 6 pm.")
    if not prediction.time.equals(pd.Series(pd.date_range(day, periods=24, freq="h"), index=prediction.index)):
        raise ValueError("Forecast hours out of order")
    version = hashlib.sha256(Path(study.__file__).read_bytes().replace(b"\r\n", b"\n") +
                             HISTORY.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    return dict(issued=issued.isoformat(), version=version,
                model="median" if fallback else "GEM + boosted trees",
                forecast=prediction["typical" if fallback else "weather"].tolist(),
                typical=prediction.typical.tolist(), flags=prediction.status.tolist(),
                **({} if fallback else dict(low=prediction.low.tolist(), high=prediction.high.tolist(),
                   **{c: features[c].tolist() for c in ("temp", "temp24", "temp72")})))


def releases():
    listing = study.download(study.BASE).decode()
    matches = re.findall(r'PUB_HourlyConsumptionByFSA_(\d{6})_v1\.zip</a>\s+(\S+)', listing)
    if not matches:
        raise ValueError("IESO index format changed")
    return {k: datetime.strptime(v, "%d-%b-%Y").date().isoformat() for k, v in matches}


def reconcile(book, available, today):
    pending = defaultdict(list)
    for day in book["forecasts"]:
        key = day[:7].replace("-", "")
        if day < today and day not in book["actuals"] and key in available and available[key] <= today:
            pending[key].append(day)
    for key, days in pending.items():
        frame = study.aggregate((key, available[key]))
        for day in days:
            rows = frame[frame.DATE == day].sort_values("HOUR")
            if (rows.HOUR.tolist() != list(range(1, 25)) or
                not np.isfinite(rows.mwh).all() or not rows.mwh.gt(0).all() or
                not rows.premises.gt(0).all() or not rows.areas.gt(0).all()):
                raise ValueError("Incomplete readings for " + day)
            book["actuals"][day] = dict(mwh=rows.mwh.tolist(), published=available[key],
                source_sha256=rows.source_sha256.iloc[0], recorded=now().isoformat())


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def save(book):
    body = (json.dumps(book, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    atomic(LEDGER, body)
    target = study.OUT.parent / "dist" / "data" / LEDGER.name
    if study.OUT.name == "data" and target.parent.is_dir():
        atomic(target, body)


def run():
    book = json.loads(LEDGER.read_bytes()) if LEDGER.exists() else dict(forecasts={}, actuals={})
    day = tomorrow(now())
    if day not in book["forecasts"]:
        book["forecasts"][day] = forecast(day)
    # Never lose a valid issue because the separate meter archive is unavailable.
    save(book)
    record = book["forecasts"][day]
    print(day, record["issued"], record["model"], round(sum(record["forecast"]), 1), "MWh")
    available = releases()
    checked = now()
    reconcile(book, available, checked.astimezone(TORONTO).date().isoformat())
    book.update(checked=checked.isoformat(), latest=max(available))
    save(book)
    print(len(book["actuals"]), "scored of", len(book["forecasts"]), "issued. Latest IESO month", book["latest"])


if __name__ == "__main__":
    # OS releases this lock automatically on exit, even on interruption.
    with open(study.ROOT / ".daily.lock", "a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
