import duckdb


DB_NAME = 'fvg.duckdb'

def setup_database():
    create_bronze_daily_prices_table()
    create_bronze_sp500_table()

def create_bronze_daily_prices_table():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        conn.execute('''
            CREATE SCHEMA IF NOT EXISTS bronze;
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS bronze.daily_prices (
                ticker varchar,
                date date,
                open double,
                high double,
                low double,
                close double,
                volume bigint,
                loaded_at timestamp,
                primary key (ticker, date)
            )
        ''')


def create_bronze_sp500_table():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS bronze.sp500 (
                symbol varchar,
                ticker varchar,
                name varchar,
                sector varchar,
                first_seen_at timestamp,
                last_seen_at timestamp,
                primary key (ticker)
            )
        ''')


if __name__ == "__main__":
    setup_database()
