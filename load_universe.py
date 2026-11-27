import duckdb
import requests
import bs4 as bs
import pandas as pd


DB_NAME = 'fvg.duckdb'
SP500_URL = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'

def load_universe():
    response = requests.get(SP500_URL, headers={'User-Agent': 'Chrome/91.0.4472.124'})
    response.raise_for_status()
    soup = bs.BeautifulSoup(response.text, 'html.parser')
    # table = soup.find('table', {'class': 'wikitable sortable mw-collapsible sticky-header'})
    table = soup.find('table', {'id': 'constituents'})

    tickers = []
    for row in table.find_all('tr')[1:]:
        symbol = row.find_all('td')[0].text.strip()
        ticker = symbol.replace('.', '-')
        name = row.find_all('td')[1].text.strip()
        sector = row.find_all('td')[2].text.strip()
        tickers.append((symbol, ticker, name, sector))

    tickers_df = pd.DataFrame(tickers, columns=['symbol', 'ticker', 'name', 'sector'])

    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        conn.execute('''
            INSERT INTO bronze.sp500 (symbol, ticker, name, sector, first_seen_at, last_seen_at)
            SELECT symbol, ticker, name, sector, now() as first_seen_at, now() as last_seen_at
            FROM tickers_df
            ON CONFLICT (ticker) DO UPDATE SET
                symbol = EXCLUDED.symbol,
                name = EXCLUDED.name,
                sector = EXCLUDED.sector,
                last_seen_at = now()
        ''')

    
if __name__ == "__main__":
    load_universe()