'''#import re
#from typing import Dict, Any
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

# Импортируем из commands
from handlers.commands import SearchStates

# Импортируем сервисы
from database.db_handler import DatabaseHandler
from services.movie_api import MovieAPI
from services.pagination import PaginationService

# Импортируем клавиатуры
from keyboards.inline import (
    get_genre_keyboard,
    #get_watched_keyboard
)
# НЕ ИМПОРТИРУЕМ get_pagination_keyboard и get_history_filters_keyboard,
# так как они не используются в этом файле

# Создаем роутер
router = Router()

# Инициализируем сервисы
db = DatabaseHandler()
api = MovieAPI()
pagination = PaginationService()


@router.message(StateFilter(SearchStates.waiting_for_title))
async def process_movie_title(message: Message, state: FSMContext):
    """Обработка ввода названия фильма"""
    title = message.text.strip()

    if len(title) < 2:
        await message.answer("❌ Название должно содержать минимум 2 символа")
        return

    await state.update_data(title=title)
    await state.set_state(SearchStates.waiting_for_limit)

    await message.answer(
        "🔢 *Сколько результатов показать? (1-10):*",
        parse_mode="Markdown"
    )


@router.message(StateFilter(SearchStates.waiting_for_rating_min))
async def process_rating_min(message: Message, state: FSMContext):
    """Обработка минимального рейтинга"""
    try:
        rating = float(message.text.replace(',', '.'))
        if 0 <= rating <= 10:
            await state.update_data(rating_min=rating)
            await state.set_state(SearchStates.waiting_for_rating_max)
            await message.answer(
                f"⭐ *Введите максимальный рейтинг (от {rating} до 10):*",
                parse_mode="Markdown"
            )
        else:
            await message.answer("❌ Рейтинг должен быть от 0 до 10")
    except ValueError:
        await message.answer("❌ Введите число (например: 7.5)")


@router.message(StateFilter(SearchStates.waiting_for_rating_max))
async def process_rating_max(message: Message, state: FSMContext):
    """Обработка максимального рейтинга"""
    try:
        data = await state.get_data()
        rating_min = data.get('rating_min', 0)

        rating_max = float(message.text.replace(',', '.'))
        if rating_min <= rating_max <= 10:
            await state.update_data(rating_max=rating_max)
            await state.set_state(SearchStates.waiting_for_genre)
            await message.answer(
                "🎬 *Выберите жанр (опционально):*",
                parse_mode="Markdown",
                reply_markup=get_genre_keyboard()
            )
        else:
            await message.answer(
                f"❌ Рейтинг должен быть от {rating_min} до 10"
            )
    except ValueError:
        await message.answer("❌ Введите число (например: 8.5)")


@router.callback_query(StateFilter(SearchStates.waiting_for_genre), F.data.startswith("genre_"))
async def process_genre_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора жанра"""
    genre = callback.data.replace("genre_", "")
    if genre == "none":
        genre = None

    await state.update_data(genre=genre)
    await state.set_state(SearchStates.waiting_for_limit)

    await callback.message.edit_text(
        "🔢 *Сколько результатов показать? (1-10):*",
        parse_mode="Markdown"
    )
    await callback.answer()


@router.message(StateFilter(SearchStates.waiting_for_limit))
async def process_limit(message: Message, state: FSMContext):
    """Обработка количества результатов"""
    try:
        limit = int(message.text)
        if 1 <= limit <= 10:
            data = await state.get_data()

            # Сохраняем поиск в историю
            search_query = str(data)
            search = db.save_search(
                user_id=message.from_user.id,
                command="movie_search" if 'title' in data else "movie_by_rating",
                query=search_query
            )

            # Выполняем поиск
            movies = []
            if 'title' in data:
                movies = await api.search_movie(data['title'], limit)
            elif 'rating_min' in data:
                movies = await api.search_by_rating(
                    data['rating_min'],
                    data['rating_max'],
                    limit,
                    data.get('genre')
                )

            if movies:
                # Сохраняем фильмы в историю
                for movie in movies:
                    # Проверяем, что search.id существует
                    if search and hasattr(search, 'id'):
                        db.save_movie(search.id, movie)

                # Отправляем первую страницу
                await pagination.send_movies_page(
                    message,
                    movies,
                    page=1,
                    search_id=search.id if search else None
                )
            else:
                await message.answer("❌ Фильмы не найдены")

            await state.clear()
        else:
            await message.answer("❌ Введите число от 1 до 10")
    except ValueError:
        await message.answer("❌ Введите целое число")'''

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from handlers.commands import SearchStates, db, api
from keyboards.inline import get_genre_keyboard
from services.pagination import PaginationService

router = Router()

@router.message(StateFilter(SearchStates.waiting_for_title))
async def process_movie_title(message: Message, state: FSMContext):
    """Обработка ввода названия фильма"""
    title = message.text.strip()

    if len(title) < 2:
        await message.answer("❌ Название должно содержать минимум 2 символа")
        return

    await state.update_data(title=title)
    await state.set_state(SearchStates.waiting_for_limit)

    await message.answer(
        "🔢 *Сколько результатов показать? (1-10):*",
        parse_mode="Markdown"
    )

@router.message(StateFilter(SearchStates.waiting_for_rating_min))
async def process_rating_min(message: Message, state: FSMContext):
    """Обработка минимального рейтинга"""
    try:
        rating = float(message.text.replace(',', '.'))
        if 0 <= rating <= 10:
            await state.update_data(rating_min=rating)
            await state.set_state(SearchStates.waiting_for_rating_max)
            await message.answer(
                "⭐ *Введите максимальный рейтинг (от {min} до 10):*".format(min=rating),
                parse_mode="Markdown"
            )
        else:
            await message.answer("❌ Рейтинг должен быть от 0 до 10")
    except ValueError:
        await message.answer("❌ Введите число (например: 7.5)")

@router.message(StateFilter(SearchStates.waiting_for_rating_max))
async def process_rating_max(message: Message, state: FSMContext):
    """Обработка максимального рейтинга"""
    try:
        data = await state.get_data()
        rating_min = data.get('rating_min', 0)

        rating_max = float(message.text.replace(',', '.'))
        if rating_min <= rating_max <= 10:
            await state.update_data(rating_max=rating_max)
            await state.set_state(SearchStates.waiting_for_genre)
            await message.answer(
                "🎬 *Выберите жанр (опционально):*",
                parse_mode="Markdown",
                reply_markup=get_genre_keyboard()
            )
        else:
            await message.answer(
                f"❌ Рейтинг должен быть от {rating_min} до 10"
            )
    except ValueError:
        await message.answer("❌ Введите число (например: 8.5)")

@router.callback_query(StateFilter(SearchStates.waiting_for_genre), F.data.startswith("genre_"))
async def process_genre_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора жанра"""
    genre = callback.data.replace("genre_", "")
    if genre == "none":
        genre = None

    await state.update_data(genre=genre)
    await state.set_state(SearchStates.waiting_for_limit)

    await callback.message.edit_text(
        "🔢 *Сколько результатов показать? (1-10):*",
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(StateFilter(SearchStates.waiting_for_limit))
async def process_limit(message: Message, state: FSMContext):
    """Обработка количества результатов"""
    try:
        limit = int(message.text)
        if 1 <= limit <= 10:
            data = await state.get_data()

            # Сохраняем поиск в историю
            search_query = str(data)
            search = db.save_search(
                user_id=message.from_user.id,
                command="movie_search" if 'title' in data else "movie_by_rating",
                query=search_query
            )

            # Выполняем поиск
            if 'title' in data:
                movies = await api.search_movie(data['title'], limit)
            elif 'rating_min' in data:
                movies = await api.search_by_rating(
                    data['rating_min'],
                    data['rating_max'],
                    limit,
                    data.get('genre')
                )

            if movies:
                # Сохраняем фильмы в историю
                for movie in movies:
                    db.save_movie(search.id, movie)

                # Создаем пагинацию
                pagination_service = PaginationService()
                await pagination_service.send_movies_page(
                    message,
                    movies,
                    page=1,
                    search_id=search.id
                )
            else:
                await message.answer("❌ Фильмы не найдены")

            await state.clear()
        else:
            await message.answer("❌ Введите число от 1 до 10")
    except ValueError:
        await message.answer("❌ Введите целое число")