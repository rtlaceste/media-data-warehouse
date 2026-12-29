"""Load the generated CSV files into the raw_media dataset in BigQuery.

Each run replaces the tables, so it is safe to run again. Sign in first with:
    gcloud auth application-default login
Run from the repo root: python scripts/load_to_bigquery.py YOUR-PROJECT-ID
"""
import sys
from pathlib import Path

from google.cloud import bigquery

DATA = Path(__file__).resolve().parent.parent / "data"
DATASET = "raw_media"
LOCATION = "US"  # must match Google's public sample data

SCHEMAS = {
    "google_ads_export": "segments_date:DATE campaign_id:STRING campaign_name:STRING "
                         "impressions:INT64 clicks:INT64 conversions:INT64 "
                         "cost_micros:INT64 exported_at:TIMESTAMP",
    "meta_export": "date_start:DATE campaign_id:STRING campaign_name:STRING "
                   "impressions:INT64 link_clicks:INT64 purchases:INT64 "
                   "spend:NUMERIC exported_at:TIMESTAMP",
    "trade_desk_export": "ReportHourUTC:TIMESTAMP CampaignId:STRING CampaignName:STRING "
                         "Impressions:INT64 Clicks:INT64 TotalConversions:INT64 "
                         "AdvertiserCostUSD:NUMERIC ExportedAt:TIMESTAMP",
    "media_plan": "campaign_id:STRING client_code:STRING client_name:STRING "
                  "channel:STRING campaign_name:STRING flight_start:DATE "
                  "flight_end:DATE planned_budget_usd:NUMERIC plan_version:INT64 "
                  "effective_date:DATE",
}


def job_config(schema):
    fields = [bigquery.SchemaField(*column.split(":")) for column in schema.split()]
    return bigquery.LoadJobConfig(
        schema=fields, source_format="CSV", skip_leading_rows=1,
        write_disposition="WRITE_TRUNCATE")


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/load_to_bigquery.py YOUR-PROJECT-ID")
    missing = [t for t in SCHEMAS if not (DATA / f"{t}.csv").exists()]
    if missing:
        sys.exit("Run scripts/generate_media_data.py first. Missing: " + ", ".join(missing))

    client = bigquery.Client(project=sys.argv[1], location=LOCATION)
    dataset = bigquery.Dataset(f"{client.project}.{DATASET}")
    dataset.location = LOCATION
    client.create_dataset(dataset, exists_ok=True)
    for table, schema in SCHEMAS.items():
        with open(DATA / f"{table}.csv", "rb") as f:
            client.load_table_from_file(
                f, f"{client.project}.{DATASET}.{table}",
                job_config=job_config(schema)).result()
        rows = client.get_table(f"{client.project}.{DATASET}.{table}").num_rows
        print(f"{DATASET}.{table}: {rows:,} rows")


if __name__ == "__main__":
    main()
