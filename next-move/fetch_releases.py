"""Save one dated Bank of Canada release per decision for offline analysis."""

import json
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from baseline import read_rates

ROOT = Path(__file__).resolve().parent
SPECIAL = {
    "2020-03-13": "bank-of-canada-lowers-overnight-rate-target-to-%C2%BE-percent",
    "2020-03-27": "press-release-2020-03-27",
}


def source(day):
    slug = SPECIAL.get(day.isoformat(), f"fad-press-release-{day}")
    return f"https://www.bankofcanada.ca/{day:%Y/%m}/{slug}/"


def validate(day, record):
    html = record["html"]
    if record["url"] != source(day) or record["sha256"] != sha256(html.encode()).hexdigest():
        raise ValueError(f"{day}: source or checksum mismatch")
    if f'name="publication_date" content="{day}"' not in html:
        raise ValueError(f"{day}: unexpected publication date")
    return record


def snapshot(day, folder, offline=False):
    path = folder / f"{day}.json"
    if offline or path.exists():
        return validate(day, json.loads(path.read_text(encoding="utf8")))
    url = source(day)
    with urlopen(url, timeout=30) as response:
        html = response.read().decode("utf8")
    record = validate(day, dict(url=url, html=html, sha256=sha256(html.encode()).hexdigest(),
                                fetched=datetime.now(timezone.utc).isoformat()))
    folder.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf8")
    temp.replace(path)
    return record


if __name__ == "__main__":
    rates = read_rates(ROOT / "decisions.csv")
    for day, _ in rates:
        snapshot(day, ROOT / ".cache")
    print(f"Checked {len(rates)} dated releases.")
