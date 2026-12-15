import duckdb


DB_NAME = 'fvg.duckdb'
SCHEMAS = ['bronze', 'silver', 'gold']

def setup_database(conn):
    create_schemas(conn)
    create_bronze_tables(conn)

def create_schemas(conn):
    for schema in SCHEMAS:
        conn.execute(f'''
            CREATE SCHEMA IF NOT EXISTS {schema};
        ''')

def create_bronze_tables(conn):
    create_bronze_sp500_table(conn)
    create_bronze_daily_prices_table(conn)

def create_bronze_daily_prices_table(conn):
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

def create_bronze_sp500_table(conn):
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
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        setup_database(conn)
