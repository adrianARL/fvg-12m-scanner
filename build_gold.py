import duckdb


DB_NAME = 'fvg.duckdb'

def build_gold():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        conn.execute('''
            CREATE OR REPLACE TABLE gold.fvg_12m AS
            WITH fvg_zones AS (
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
            )
            SELECT
                ticker,
                year,
                fvg_type,
                fvg_bottom,
                fvg_top
            FROM fvg_zones
            WHERE fvg_type IS NOT NULL
        ''')


if __name__ == '__main__':
    build_gold()