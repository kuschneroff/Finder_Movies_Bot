import aiohttp
from typing import List, Dict, Optional
from config import config

class MovieAPI:
    """Класс для работы с API Kinopoisk"""

    def __init__(self):
        self.base_url = config.API_BASE_URL
        self.api_key = config.KINOPOISK_API_KEY
        self.headers = {
            'X-API-KEY': self.api_key,
            'Accept': 'application/json'
        }

    async def search_movie(self, title: str, limit: int = 10) -> List[Dict]:
        """Поиск фильма по названию"""
        url = f"{self.base_url}/movie"
        params = {
            'limit': limit,
            'selectFields': ['id', 'name', 'description', 'rating', 'year',
                           'genres', 'ageRating', 'poster', 'budget'],
            'name': title
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('docs', [])
                return []

    async def search_by_rating(self, min_rating: float, max_rating: float,
                              limit: int = 10, genre: str = None) -> List[Dict]:
        """Поиск фильмов по рейтингу"""
        url = f"{self.base_url}/movie"
        params = {
            'limit': limit,
            'selectFields': ['id', 'name', 'description', 'rating', 'year',
                           'genres', 'ageRating', 'poster', 'budget'],
            'rating.kp': f'{min_rating}-{max_rating}'
        }

        if genre:
            params['genres.name'] = genre

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('docs', [])
                return []

    async def search_by_budget(self, budget_type: str, limit: int = 10) -> List[Dict]:
        """Поиск фильмов по бюджету"""
        url = f"{self.base_url}/movie"

        # Сортировка по бюджету
        sort_field = 'budget.value' if budget_type == 'high' else 'budget.value'
        sort_order = -1 if budget_type == 'high' else 1

        params = {
            'limit': limit,
            'selectFields': ['id', 'name', 'description', 'rating', 'year',
                           'genres', 'ageRating', 'poster', 'budget'],
            'sortField': sort_field,
            'sortType': sort_order,
            'notNullFields': 'budget.value'
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('docs', [])
                return []

    async def get_movie_details(self, movie_id: int) -> Optional[Dict]:
        """Получить детальную информацию о фильме"""
        url = f"{self.base_url}/movie/{movie_id}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    return await response.json()
                return None