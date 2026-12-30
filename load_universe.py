import duckdb
import requests
import bs4 as bs
import pandas as pd


DB_NAME = 'fvg.duckdb'
SP500_URL = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
MIN_COMPANIES = 480
MAX_COMPANIES = 520

def fetch_sp500_wikipedia_table():
    response = requests.get(SP500_URL, headers={'User-Agent': 'FVG-Scanner/0.1 (+https://github.com/adrianARL/fvg-12m-scanner)'}, timeout=5)
    response.raise_for_status()
    soup = bs.BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table', {'id': 'constituents'})

    if not table:
        raise LookupError("Table constituents (SP500 companies) not found on Wikipedia")

    tickers = []
    for row in table.find_all('tr')[1:]:
        symbol = row.find_all('td')[0].text.strip()
        ticker = symbol.replace('.', '-')
        name = row.find_all('td')[1].text.strip()
        sector = row.find_all('td')[2].text.strip()
        tickers.append((symbol, ticker, name, sector))

    tickers_df = pd.DataFrame(tickers, columns=['symbol', 'ticker', 'name', 'sector'])

    companies_count = len(tickers_df)
    if not (MIN_COMPANIES <= companies_count <= MAX_COMPANIES):
        raise ValueError(f"The number of SP500 companies downloaded is out of range: {companies_count} [{MIN_COMPANIES}-{MAX_COMPANIES}]")

    return tickers_df

def insert_sp500_tickers(conn, tickers_df):
    conn.register("tickers_view", tickers_df)
    conn.execute('''
        INSERT INTO bronze.sp500 (symbol, ticker, name, sector, first_seen_at, last_seen_at)
        SELECT symbol, ticker, name, sector, now() as first_seen_at, now() as last_seen_at
        FROM tickers_view
        ON CONFLICT (ticker) DO UPDATE SET
            symbol = EXCLUDED.symbol,
            name = EXCLUDED.name,
            sector = EXCLUDED.sector,
            last_seen_at = now()
    ''')

def main():
    tickers_df = fetch_sp500_wikipedia_table()
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        insert_sp500_tickers(conn, tickers_df)
    
    
if __name__ == "__main__":
    main()