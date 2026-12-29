"""Generate fictional ad platform exports and a media plan as CSV files in data/.

All clients, campaigns and numbers are made up. The same seed always gives the
same files. Problems are planted on purpose, and data/answer_key.json holds the
correct totals so the dbt models can be checked against them.

Run from the repo root: python scripts/generate_media_data.py
"""
import csv
import json
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
START, END = date(2020, 11, 1), date(2021, 1, 31)
UTC_OFFSET = timedelta(hours=5)  # New York is UTC-5 from 2 a.m. on November 1
OUT = Path(__file__).resolve().parent.parent / "data"

CLIENTS = {"NRTH": "Northwind Outdoor", "BLUM": "Bloom Skincare",
           "HRBR": "Harbor Bank", "CRSP": "Crisp Grocery"}
# platform: (channel code, objectives, average CPM, click rate, conversion rate)
PLATFORMS = {
    "google_ads": ("SEARCH", ("BRAND", "NONBRAND"), 38.0, 0.045, 0.060),
    "meta": ("SOCIAL", ("PROSPECT", "RETARGET"), 11.0, 0.012, 0.030),
    "trade_desk": ("PROG", ("AWARE",), 6.5, 0.0012, 0.015),
}

rng = random.Random(SEED)
problems = Counter()


def days():
    return [START + timedelta(n) for n in range((END - START).days + 1)]


def exported(day, extra_days=1):
    """Exports normally land at 11:00 UTC on the following day."""
    return datetime(day.year, day.month, day.day, 11) + timedelta(extra_days)


def messy(name):
    """Sometimes return a campaign name the way a rushed trader would type it."""
    if rng.random() > 0.03:
        return name
    problems["messy_campaign_names"] += 1
    return rng.choice([name.lower(), name.replace("_", "-"), name + " "])


def delivery(spend, platform):
    _, _, cpm, click_rate, conversion_rate = PLATFORMS[platform]
    impressions = round(spend / (cpm * rng.uniform(0.85, 1.15)) * 1000)
    clicks = round(impressions * click_rate * rng.uniform(0.8, 1.2))
    return impressions, clicks, round(clicks * conversion_rate * rng.uniform(0.6, 1.4))


def write(name, rows):
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    exports = {platform: [] for platform in PLATFORMS}
    plan, spend_cents = [], Counter()
    next_id = 1000

    for client_code, client_name in CLIENTS.items():
        for platform, (channel, objectives, *_) in PLATFORMS.items():
            for objective in objectives:
                next_id += 1
                campaign_id = str(next_id)
                name = f"{client_code}_{channel}_{objective}_2020Q4"
                budget = rng.randrange(40, 200) * 1000

                def plan_row(version, effective, amount):
                    return {"campaign_id": campaign_id, "client_code": client_code,
                            "client_name": client_name, "channel": channel,
                            "campaign_name": name, "flight_start": START,
                            "flight_end": END, "planned_budget_usd": amount,
                            "plan_version": version, "effective_date": effective}

                plan.append(plan_row(1, START - timedelta(14), budget))
                revised, changed_on = budget, None
                if rng.random() < 0.35:
                    problems["plan_revisions"] += 1
                    changed_on = START + timedelta(rng.randrange(30, 55))
                    revised = round(budget * rng.choice([0.8, 1.15, 1.3]))
                    plan.append(plan_row(2, changed_on, revised))

                pace = rng.choice([0.82, 0.96, 1.0, 1.03, 1.17])  # some miss budget
                for day in days():
                    current = revised if changed_on and day >= changed_on else budget
                    weekend = 0.8 if day.weekday() >= 5 else 1.08
                    spend = current / len(days()) * pace * weekend * rng.uniform(0.85, 1.15)
                    exports[platform] += export_rows(
                        platform, campaign_id, name, day, spend, spend_cents)

    for platform, rows in exports.items():
        copies = rng.sample(rows, len(rows) // 100)
        problems["exact_duplicate_rows"] += len(copies)
        rows += [dict(row) for row in copies]
        rng.shuffle(rows)
        write(f"{platform}_export", rows)
    write("media_plan", plan)

    key = {"note": "Correct totals after cleaning, by New York calendar date",
           "spend_usd": {p: round(c / 100, 2) for p, c in sorted(spend_cents.items())},
           "campaigns": next_id - 1000, "planted_problems": dict(problems)}
    (OUT / "answer_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    print(json.dumps(key, indent=2))


def export_rows(platform, campaign_id, name, day, spend, spend_cents):
    """Return one campaign day in the platform's own export layout."""
    if platform == "trade_desk":  # hourly rows, stamped in UTC
        rows = []
        for hour in range(24):
            cents = round(spend / 24 * rng.uniform(0.6, 1.4) * 100)
            spend_cents[platform] += cents
            impressions, clicks, conversions = delivery(cents / 100, platform)
            stamp = datetime(day.year, day.month, day.day, hour) + UTC_OFFSET
            rows.append({"ReportHourUTC": stamp, "CampaignId": campaign_id,
                         "CampaignName": messy(name), "Impressions": impressions,
                         "Clicks": clicks, "TotalConversions": conversions,
                         "AdvertiserCostUSD": f"{cents / 100:.2f}",
                         "ExportedAt": exported(day)})
        return rows

    cents = round(spend * 100)
    spend_cents[platform] += cents
    impressions, clicks, conversions = delivery(spend, platform)
    delay = 1
    if rng.random() < 0.02:
        problems["late_rows"] += 1
        delay = rng.randrange(4, 9)

    def row(amount_cents, exported_at):
        if platform == "google_ads":  # cost arrives in millionths of a dollar
            return {"segments_date": day, "campaign_id": campaign_id,
                    "campaign_name": messy(name), "impressions": impressions,
                    "clicks": clicks, "conversions": conversions,
                    "cost_micros": amount_cents * 10_000, "exported_at": exported_at}
        return {"date_start": day, "campaign_id": campaign_id,
                "campaign_name": messy(name), "impressions": impressions,
                "link_clicks": clicks, "purchases": conversions,
                "spend": f"{amount_cents / 100:.2f}", "exported_at": exported_at}

    if rng.random() < 0.04:  # first export was wrong, a later one corrects it
        problems["restated_rows"] += 1
        wrong = round(cents * rng.choice([0.9, 1.1]))
        return [row(wrong, exported(day, delay)), row(cents, exported(day, delay + 3))]
    return [row(cents, exported(day, delay))]


if __name__ == "__main__":
    main()
