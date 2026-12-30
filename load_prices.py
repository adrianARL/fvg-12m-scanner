import yfinance as yf
import duckdb
import pandas as pd


DB_NAME = 'fvg.duckdb'
START_DATE = '2000-01-01'
END_DATE = pd.Timestamp.now().strftime('%Y-%m-%d')


def read_tickers(conn):
    result = conn.execute(
            '''
            SELECT TICKER FROM bronze.sp500
            '''
        ).fetchall()

    tickers = [ticker[0] for ticker in result]
    return tickers

def fetch_prices(tickers, start_date=START_DATE, end_date=END_DATE):
    n = len(tickers)
    
    downloaded_tickers = 0
    downloaded_tickers_no_data = 0
    downloaded_tickers_no_data_list = []
    tickers_with_errors = []

    tickers_dataframes = []

    for ticker in tickers:
        try:
            data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=False, multi_level_index=False, progress=False)
            if not data.empty:
                data = data.reset_index()
                data['ticker'] = ticker
                data = data.drop(columns=['Adj Close'])
                data = data.rename(columns={'Date': 'date', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'})
                tickers_dataframes.append(data)
                downloaded_tickers += 1

            else:
                print(f"Data for ticker {ticker} not found")
                downloaded_tickers_no_data += 1
                downloaded_tickers_no_data_list.append(ticker)
                
        except Exception as e:
            print(f"Yahoo Finance error downloading ticker {ticker}:\n{e}")
            downloaded_tickers_no_data += 1
            tickers_with_errors.append(ticker)
    
        print(f"Downloaded {downloaded_tickers}/{n}")

    if len(downloaded_tickers_no_data_list) > 0:
        print(f"{len(downloaded_tickers_no_data_list)} tickers with no data found: {downloaded_tickers_no_data_list}")

    if len(tickers_with_errors) > 0:
        print(f"{len(tickers_with_errors)} tickers not found on yahoo finance: {tickers_with_errors}")

    if len(tickers_dataframes) == 0:
        raise ValueError("No tickers were downloaded while fetching prices from Yahoo Finance")

    df = pd.concat(tickers_dataframes)
    return df

def save_prices(conn, df):
    conn.register("prices_view", df)
    conn.execute('''
        INSERT INTO bronze.daily_prices (ticker, date, open, high, low, close, volume, loaded_at)
        SELECT ticker, date, open, high, low, close, volume, now() as loaded_at
        FROM prices_view
        ON CONFLICT (ticker, date) DO UPDATE SET
            open = EXCLUDED.open,
            high = EXCLUDED.high,
            low = EXCLUDED.low,
            close = EXCLUDED.close,
            volume = EXCLUDED.volume,
            loaded_at = now()
        WHERE
            bronze.daily_prices.open IS DISTINCT FROM EXCLUDED.open OR
            bronze.daily_prices.high IS DISTINCT FROM EXCLUDED.high OR
            bronze.daily_prices.low IS DISTINCT FROM EXCLUDED.low OR
            bronze.daily_prices.close IS DISTINCT FROM EXCLUDED.close OR
            bronze.daily_prices.volume IS DISTINCT FROM EXCLUDED.volume
    ''')
    

def main():
    with duckdb.connect(database=DB_NAME, read_only=True) as conn:
        tickers = read_tickers(conn)
    prices_df = fetch_prices(tickers)
    with duckdb.connect(database=DB_NAME, read_only=False) as conn:
        save_prices(conn, prices_df)


if __name__ == "__main__":
    main()