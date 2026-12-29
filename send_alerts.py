import duckdb
import pandas as pd
from telegram_client import send_message


DB_NAME = 'fvg.duckdb'


def format_price(ticker, year, value, value_name):
    if pd.isna(value):
        print(f"Value '{value_name}' not found for ticker {ticker} and year {year}")
        return 'n/a'
    else:
        return round(value, 2)

def format_alert(row):
    ticker = row['ticker']
    year = row['year']
    fvg_bottom = format_price(ticker, year, row['fvg_bottom'], 'fvg_bottom')
    fvg_top = format_price(ticker, year, row['fvg_top'], 'fvg_top')
    latest_close = format_price(ticker, year, row['latest_close'], 'latest_close')
    as_of_date = row['as_of_date']

    lines = [
        f"<b>{ticker} · FVG {year} · inside</b>",
        "",
        f"Zone:  {fvg_bottom} – {fvg_top}",
        f"Close: {latest_close}",
        f"As of: {as_of_date.strftime('%Y/%m/%d')}",
    ]
    return "\n".join(lines)

def get_alerts(conn):
    result = conn.execute('''
        WITH snapshots AS (
            SELECT
                *,
                MIN(as_of_date) OVER (PARTITION BY ticker, year) AS first_date,
                MIN(as_of_date) OVER ()                          AS history_start,
                MAX(as_of_date) OVER ()                          AS latest_date,
                LAG(fvg_status) OVER (
                    PARTITION BY ticker, year
                    ORDER BY as_of_date
                )                                                AS previous_status
            FROM gold.fvg_state_history
        )

        SELECT
            s.*,
            f.fvg_bottom,
            f.fvg_top,
            f.latest_close
        FROM snapshots s
        LEFT JOIN gold.fvg_12m f ON f.year = s.year AND f.ticker = s.ticker
        WHERE s.as_of_date = s.latest_date
            AND s.fvg_status = 'inside'
            AND (
                    -- new FVG today (not on the first run)
                    (s.first_date = s.as_of_date AND s.first_date > s.history_start)
                    -- or it wasn't inside in the previous snapshot
                OR (s.previous_status IS NOT NULL AND s.previous_status <> 'inside')
            )
        ORDER BY s.ticker, s.year
    ''').df()

    return result
    



if __name__ == '__main__':
    with duckdb.connect(database=DB_NAME, read_only=True) as conn:
        alerts = get_alerts(conn)
        if alerts.empty:
            print("No new alerts")
        else:
            for _, row in alerts.iterrows():
                alert = format_alert(row)
                send_message(alert)