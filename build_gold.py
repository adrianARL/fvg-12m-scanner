import duckdb


DB_NAME = 'fvg.duckdb'
THRESHOLD = 0.05

def build_gold(conn):
    conn.execute('''
        CREATE OR REPLACE TABLE gold.fvg_12m AS
        WITH ordered_price AS (
            SELECT
                ticker,
                date,
                close,
                ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) AS rn
            FROM bronze.daily_prices
        ),
        latest_price AS (
            SELECT
                ticker,
                date,
                close
            FROM ordered_price
            WHERE rn = 1
        ),
        fvg_zones AS (
            SELECT
                ticker,
                year,
                LAG(year) OVER w AS prev_year,
                LEAD(year) OVER w AS next_year,
                CASE
                    WHEN
                        LAG(high) OVER w < LEAD(low) OVER w
                        AND LAG(year) OVER w = year - 1
                        AND LEAD(year) OVER w = year + 1
                        THEN 'Bullish FVG'
                    ELSE NULL END AS fvg_type,
                LAG(high) OVER w AS fvg_bottom,
                LEAD(low) OVER w AS fvg_top
            FROM silver.candles_12m
            WHERE is_complete
            WINDOW w AS (PARTITION BY ticker ORDER BY year)
        ),
        filtered_fvg_zones AS (
            SELECT
                *
            FROM fvg_zones
            WHERE fvg_type IS NOT NULL
        ),
        fvg_with_status AS (
            SELECT
                g.ticker,
                g.year,
                g.fvg_type,
                g.fvg_bottom,
                g.fvg_top,
                lp.close AS latest_close,
                CASE
                    WHEN min(s.low) <= g.fvg_bottom THEN 'filled'
                    WHEN min(s.low) > g.fvg_bottom AND min(s.low) < g.fvg_top AND lp.close >= g.fvg_top THEN 'touched'
                    WHEN min(s.low) > g.fvg_bottom AND min(s.low) < g.fvg_top AND lp.close < g.fvg_top AND lp.close > g.fvg_bottom THEN 'inside'
                    ELSE 'untouched'
                    END AS fvg_status
            FROM filtered_fvg_zones g
            LEFT JOIN silver.candles_12m s ON s.ticker = g.ticker AND s.year >= (g.year + 2)
            LEFT JOIN latest_price lp ON lp.ticker = g.ticker
            GROUP BY g.ticker, g.year, g.fvg_type, g.fvg_bottom, g.fvg_top, lp.close
        ),
        fvg_with_distance_pct AS (
            SELECT
                *,
                CASE
                    WHEN fvg_status IN ('touched', 'untouched') THEN ((latest_close - fvg_top) / fvg_top) END AS distance_pct
            FROM fvg_with_status
        )
        SELECT
            *,
            distance_pct <= $1 AS near_fvg
        FROM fvg_with_distance_pct
    ''', [THRESHOLD])


def build_daily_snapshot(conn):
    as_of_date = conn.execute('''
        SELECT max(date) FROM bronze.daily_prices
    ''').fetchone()[0]

    if as_of_date is None:
        raise ValueError("Aborted: 0 rows found in bronze.daily_prices")
    
    conn.begin()
    try:
        step = 'delete'
        conn.execute('''
            DELETE FROM gold.fvg_state_history
            WHERE as_of_date = $1
        ''', [as_of_date])

        step = 'insert'
        conn.execute('''
            INSERT INTO gold.fvg_state_history (ticker, year, as_of_date, fvg_status, distance_pct, near_fvg)
            SELECT
                ticker,
                year,
                $1 as as_of_date,
                fvg_status,
                distance_pct,
                near_fvg
            FROM gold.fvg_12m
        ''', [as_of_date])
        conn.commit()

    except Exception as e:
        conn.rollback()
        e.add_note(f"Failed during {step} on gold.fvg_state_history (as_of_date = {as_of_date})")
        raise

def main():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        build_gold(conn)
        build_daily_snapshot(conn)


if __name__ == '__main__':
    main()