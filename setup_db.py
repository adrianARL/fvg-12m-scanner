import duckdb


DB_NAME = 'fvg.duckdb'
SCHEMAS = ['bronze', 'silver', 'gold']

def setup_database(conn):
    create_schemas(conn)
    create_bronze_tables(conn)
    create_gold_tables(conn)

def create_schemas(conn):
    for schema in SCHEMAS:
        conn.execute(f'''
            CREATE SCHEMA IF NOT EXISTS {schema};
        ''')

def create_bronze_tables(conn):
    create_bronze_sp500_table(conn)
    create_bronze_daily_prices_table(conn)

def create_gold_tables(conn):
    create_gold_fvg_state_history_table(conn)
    create_gold_alerts_sent_table(conn)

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

def create_gold_fvg_state_history_table(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS gold.fvg_state_history (
            ticker varchar,
            year bigint,
            as_of_date date,
            fvg_status varchar,
            distance_pct double,
            near_fvg boolean,
            primary key (ticker, year, as_of_date)
        )
    ''')

def create_gold_alerts_sent_table(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS gold.alerts_sent (
            ticker varchar,
            year bigint,
            as_of_date date,
            alert_type varchar,
            sent_at timestamp,
            primary key (ticker, year, as_of_date, alert_type)
        )
    ''')

def main():
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        setup_database(conn)


if __name__ == "__main__":
    main()