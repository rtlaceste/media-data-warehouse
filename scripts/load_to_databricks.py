"""Load the generated CSV files into the raw_media schema in Databricks.

Each run replaces the tables, so it is safe to run again. A browser window opens
the first time so you can sign in. Run from the repo root:
    python scripts/load_to_databricks.py YOUR-SERVER-HOSTNAME
"""
import sys
import time
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

DATA = Path(__file__).resolve().parent.parent / "data"
CATALOG = "workspace"
SCHEMA = "raw_media"
VOLUME = "landing"  # a folder in Databricks that holds the uploaded CSV files

TABLES = {
    "google_ads_export": "segments_date DATE, campaign_id STRING, campaign_name STRING, "
                         "impressions BIGINT, clicks BIGINT, conversions BIGINT, "
                         "cost_micros BIGINT, exported_at TIMESTAMP",
    "meta_export": "date_start DATE, campaign_id STRING, campaign_name STRING, "
                   "impressions BIGINT, link_clicks BIGINT, purchases BIGINT, "
                   "spend DECIMAL(18,2), exported_at TIMESTAMP",
    "trade_desk_export": "ReportHourUTC TIMESTAMP, CampaignId STRING, CampaignName STRING, "
                         "Impressions BIGINT, Clicks BIGINT, TotalConversions BIGINT, "
                         "AdvertiserCostUSD DECIMAL(18,2), ExportedAt TIMESTAMP",
    "media_plan": "campaign_id STRING, client_code STRING, client_name STRING, "
                  "channel STRING, campaign_name STRING, flight_start DATE, "
                  "flight_end DATE, planned_budget_usd DECIMAL(18,2), "
                  "plan_version BIGINT, effective_date DATE",
}


def run_sql(client, warehouse_id, statement):
    """Run one statement, wait for it to finish, and return its rows."""
    result = client.statement_execution.execute_statement(
        statement=statement, warehouse_id=warehouse_id)
    while result.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2)
        result = client.statement_execution.get_statement(result.statement_id)
    if result.status.state != StatementState.SUCCEEDED:
        error = result.status.error
        sys.exit(f"Databricks could not run:\n{statement}\n\n"
                 f"{error.message if error else result.status.state}")
    return result.result.data_array if result.result else None


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/load_to_databricks.py YOUR-SERVER-HOSTNAME")
    missing = [t for t in TABLES if not (DATA / f"{t}.csv").exists()]
    if missing:
        sys.exit("Run scripts/generate_media_data.py first. Missing: " + ", ".join(missing))

    host = sys.argv[1].removeprefix("https://").split("/")[0]
    client = WorkspaceClient(host=f"https://{host}", auth_type="external-browser")
    warehouse = next(iter(client.warehouses.list()), None)
    if warehouse is None:
        sys.exit("No SQL warehouse found. Create one under SQL Warehouses in Databricks.")

    run_sql(client, warehouse.id, f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
    run_sql(client, warehouse.id, f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.{VOLUME}")

    for table, columns in TABLES.items():
        name = f"{CATALOG}.{SCHEMA}.{table}"
        remote = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}/{table}.csv"
        with open(DATA / f"{table}.csv", "rb") as f:
            client.files.upload(remote, f, overwrite=True)
        column_names = ", ".join(column.split()[0] for column in columns.split(", "))
        run_sql(client, warehouse.id,
                f"CREATE OR REPLACE TABLE {name} AS SELECT {column_names}
                f"FROM read_files('{remote}', format => 'csv', header => true, "
                f"mode => 'FAILFAST', schema => '{columns}')")
        rows = run_sql(client, warehouse.id, f"SELECT COUNT(*) FROM {name}")
        print(f"{name}: {int(rows[0][0]):,} rows")


if __name__ == "__main__":
    main()