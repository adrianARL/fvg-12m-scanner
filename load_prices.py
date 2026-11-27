import yfinance as yf
import duckdb
import pandas as pd


DB_NAME = 'fvg.duckdb'
START_DATE = '2000-01-01'
END_DATE = pd.Timestamp.now().strftime('%Y-%m-%d')


def load_prices(start_date=START_DATE, end_date=END_DATE):
    with duckdb.connect(database=DB_NAME, read_only=True) as conn:
        result = conn.execute(
            '''
            SELECT TICKER FROM bronze.sp500
            '''
        ).fetchall()

    tickers = [ticker[0] for ticker in result]
    n = len(tickers)
    
    downloaded_tickers = 0
    downloaded_tickers_no_data = 0
    downloaded_tickers_no_data_list = []
    tickers_with_errors = []

    for ticker in tickers:
        try:
            data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=False, multi_level_index=False, progress=False)
            if not data.empty:
                data = data.reset_index()
                data['ticker'] = ticker
                data = data.drop(columns=['Adj Close'])
                data = data.rename(columns={'Date': 'date', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'})

                with duckdb.connect(database=DB_NAME, read_only=False) as conn:
                        conn.execute('''
                            INSERT INTO bronze.daily_prices (ticker, date, open, high, low, close, volume, loaded_at)
                            SELECT ticker, date, open, high, low, close, volume, now() as loaded_at
                            FROM data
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

                downloaded_tickers += 1

            else:
                print("Data for ticker {} not found".format(ticker))
                downloaded_tickers_no_data += 1
                downloaded_tickers_no_data_list.append(ticker)
                
        except Exception as e:
            print("Yahoo Finance error downloading ticker {}:\n{}".format(ticker, e))
            downloaded_tickers_no_data += 1
            tickers_with_errors.append(ticker)
    
        print("Downloaded {}/{}".format(downloaded_tickers, n))

    if len(downloaded_tickers_no_data_list) > 0:
        print("{} tickers with no data found: {}".format(len(downloaded_tickers_no_data_list), downloaded_tickers_no_data_list))

    if len(tickers_with_errors) > 0:
        print("{} tickers not found on yahoo finance: {}".format(len(tickers_with_errors), tickers_with_errors))
    

if __name__ == "__main__":
    load_prices()