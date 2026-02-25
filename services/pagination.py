from typing import List, Dict
from aiogram.types import Message
from aiogram.utils.media_group import MediaGroupBuilder
from keyboards.inline import get_pagination_keyboard

class PaginationService:
    """Сервис пагинации"""

    @staticmethod
    def format_movie_info(movie: Dict, index: int = None) -> str:
        """Форматирование информации о фильме"""
        title = movie.get('name', 'Неизвестно')
        rating = movie.get('rating', {}).get('kp', 'Н/Д')
        year = movie.get('year', 'Н/Д')
        age_rating = movie.get('ageRating', 'Н/Д')
        description = movie.get('description', 'Нет описания')

        # Обрезаем описание если слишком длинное
        if len(description) > 300:
            description = description[:300] + "..."

        # Формируем жанры
        genres = movie.get('genres', [])
        genre_text = ', '.join([g['name'] for g in genres[:3]]) if genres else 'Не указан'

        # Формируем бюджет
        budget = movie.get('budget', {})
        budget_value = budget.get('value') if budget else None
        budget_currency = budget.get('currency') if budget else None
        budget_text = f"{budget_value} {budget_currency}" if budget_value else "Неизвестно"

        info = f"""
🎬 *{title}* ({year})

⭐ *Рейтинг:* {rating}/10
🎭 *Жанр:* {genre_text}
🔞 *Возрастное ограничение:* {age_rating}+
💰 *Бюджет:* {budget_text}

📝 *Описание:*
{description}

📎 *ID:* `{movie.get('id', 'Н/Д')}`
"""

        if index is not None:
            info = f"*#{index + 1}*\n" + info

        return info

    async def send_movies_page(self, message: Message, movies: List[Dict],
                              page: int = 1, items_per_page: int = 3, search_id: int = None):
        """Отправка страницы с фильмами"""
        if not movies:
            await message.answer("❌ Фильмы не найдены")
            return

        total_pages = (len(movies) + items_per_page - 1) // items_per_page
        start_idx = (page - 1) * items_per_page
        end_idx = min(start_idx + items_per_page, len(movies))
        page_movies = movies[start_idx:end_idx]

        for idx, movie in enumerate(page_movies, start=start_idx):
            # Формируем сообщение с фильмом
            movie_info = self.format_movie_info(movie, idx)
            poster_url = movie.get('poster', {}).get('url')

            if poster_url:
                # Создаем медиагруппу с фото и текстом
                media_group = MediaGroupBuilder(
                    caption=movie_info,
                    parse_mode="Markdown"
                )
                media_group.add_photo(media=poster_url)

                await message.answer_media_group(
                    media=media_group.build()
                )
            else:
                await message.answer(
                    movie_info,
                    parse_mode="Markdown"
                )

        # Отправляем клавиатуру пагинации
        keyboard = get_pagination_keyboard(
            current_page=page,
            total_pages=total_pages,
            data_type="movies",
            data_id=search_id
        )

        await message.answer(
            f"📄 *Страница {page} из {total_pages}*\n"
            f"🎬 *Фильмы {start_idx + 1}-{end_idx} из {len(movies)}*",
            parse_mode="Markdown",
            reply_markup=keyboard
        )