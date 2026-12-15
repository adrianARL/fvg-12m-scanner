import duckdb


DB_NAME = 'fvg.duckdb'

def build_silver():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        conn.execute('''
            CREATE OR REPLACE TABLE silver.candles_12m AS
            WITH latest_year AS (
                SELECT MAX(YEAR(date)) AS max_year
                FROM bronze.daily_prices
            ),
            daily_grain AS (
                SELECT
                    ticker,
                    date,
                    open,
                    high,
                    low,
                    close,
                    YEAR(date) AS year,
                    ROW_NUMBER() OVER (PARTITION BY ticker, YEAR(date) ORDER BY date) AS first_day_year,
                    ROW_NUMBER() OVER (PARTITION BY ticker, YEAR(date) ORDER BY date DESC) AS last_day_year
                
                FROM bronze.daily_prices
            ),
            yearly_grain AS (
                SELECT
                    ticker,
                    year,
                    MAX(CASE WHEN first_day_year = 1 THEN open END) AS open,
                    MAX(high) AS high,
                    MIN(low) AS low,
                    MAX(CASE WHEN last_day_year = 1 THEN close END) AS close,
                    MIN(date) AS first_date,
                    MAX(date) AS last_date,
                    COUNT(*) AS trading_days,
                    year < (SELECT max_year FROM latest_year) AS is_complete

                FROM daily_grain
                GROUP BY ticker, year
            )
            SELECT
                *
            FROM yearly_grain
        ''')


if __name__ == '__main__':
    build_silver()