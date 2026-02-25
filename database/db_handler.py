from datetime import datetime, timedelta
from database.models import User, SearchHistory, MovieHistory, create_tables

class DatabaseHandler:
    """Обработчик базы данных"""

    def __init__(self):
        create_tables()

    def get_or_create_user(self, user_id: int, username: str, first_name: str, last_name: str = None):
        """Получить или создать пользователя"""
        user, created = User.get_or_create(
            user_id=user_id,
            defaults={
                'username': username,
                'first_name': first_name,
                'last_name': last_name
            }
        )
        return user

    def save_search(self, user_id: int, command: str, query: str):
        """Сохранить поисковый запрос"""
        user = User.get(User.user_id == user_id)
        search = SearchHistory.create(
            user=user,
            command=command,
            query=query
        )
        return search

    def save_movie(self, search_id: int, movie_data: dict):
        """Сохранить найденный фильм"""
        movie = MovieHistory.create(
            search_id=search_id,
            movie_id=movie_data.get('id'),
            title=movie_data.get('name', 'Неизвестно'),
            description=movie_data.get('description', ''),
            rating=movie_data.get('rating', {}).get('kp'),
            year=movie_data.get('year'),
            genre=', '.join([g['name'] for g in movie_data.get('genres', [])[:3]]) if movie_data.get('genres') else None,
            age_rating=movie_data.get('ageRating'),
            poster_url=movie_data.get('poster', {}).get('url')
        )
        return movie

    def get_user_history(self, user_id: int, days: int = None):
        """Получить историю пользователя"""
        user = User.get(User.user_id == user_id)
        query = SearchHistory.select().where(SearchHistory.user == user)

        if days:
            date_from = datetime.now() - timedelta(days=days)
            query = query.where(SearchHistory.search_date >= date_from)

        return query.order_by(SearchHistory.search_date.desc())

    def mark_as_watched(self, movie_history_id: int, watched: bool = True):
        """Отметить фильм как просмотренный/непросмотренный"""
        movie = MovieHistory.get_by_id(movie_history_id)
        movie.watched = watched
        movie.save()
        return movie

    def clear_old_history(self, days_old: int = 30):
        """Очистить старую историю"""
        date_limit = datetime.now() - timedelta(days=days_old)
        query = SearchHistory.delete().where(SearchHistory.search_date < date_limit)
        return query.execute()