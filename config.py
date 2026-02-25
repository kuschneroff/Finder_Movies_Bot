import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
KINOPOISK_API_KEY = os.getenv('KINOPOISK_API_KEY')
MAX_RESULTS = 10

 # Настройки API
API_BASE_URL: str = "https://api.kinopoisk.dev/v1.4"

REQUESTS_PER_MINUTE: int = 10