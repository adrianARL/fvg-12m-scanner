import os
import requests
from os.path import join, dirname
from dotenv import load_dotenv


dotenv_path = join(dirname(__file__), '.env')
load_dotenv(dotenv_path)
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found in .env file or is empty")

if not TELEGRAM_CHAT_ID:
    raise ValueError("TELEGRAM_CHAT_ID not found in .env file or is empty")

def send_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    res = requests.post(url,
                        json={
                            'chat_id': TELEGRAM_CHAT_ID,
                            'text': message,
                            'parse_mode': 'HTML'
                        },
                        timeout=5,
                        )
    res.raise_for_status()

def main():
    send_message("S&P 500  #test")


if __name__ == '__main__':
    main()