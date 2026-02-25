import requests
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, timedelta

from database.models import User, SearchHistory, MovieHistory, create_tables
from config import KINOPOISK_API_KEY, MAX_RESULTS

# Создаем таблицы при импорте
create_tables()

router = Router()

# Состояния для FSM
class SearchStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_limit = State()
    waiting_for_rating_range = State()
    waiting_for_rating_genre = State()
    waiting_for_rating_limit = State()
    waiting_for_budget_genre = State()
    waiting_for_budget_limit = State()
    waiting_for_history_date = State()
    viewing_history = State()

# ==================== КЛАВИАТУРЫ ====================

def get_main_keyboard():
    """Главное меню"""
    buttons = [
        [InlineKeyboardButton(text="🎬 Поиск фильма", callback_data="search")],
        [InlineKeyboardButton(text="⭐ Поиск по рейтингу", callback_data="rating")],
        [InlineKeyboardButton(text="💰 Малобюджетные", callback_data="low_budget")],
        [InlineKeyboardButton(text="💎 Высокобюджетные", callback_data="high_budget")],
        [InlineKeyboardButton(text="📖 История", callback_data="history")],
        [InlineKeyboardButton(text="🆘 Помощь", callback_data="help")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_back_keyboard():
    """Кнопка возврата"""
    buttons = [[InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ==================== КОМАНДЫ ====================

@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    # Сохраняем пользователя
    User.get_or_create(
        user_id=message.from_user.id,
        defaults={
            'username': message.from_user.username,
            'first_name': message.from_user.first_name
        }
    )

    await message.answer(
        "🎬 *Добро пожаловать в Movie Finder!*\n\n"
        "Я помогу найти информацию о фильмах с помощью API Kinopoisk.\n"
        "Выберите действие:",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    await message.answer(
        "🆘 *Доступные команды:*\n\n"
        "/start - Запустить бота\n"
        "/help - Эта справка\n"
        "/history - История поиска\n\n"
        "*Функции:*\n"
        "• 🎬 Поиск фильма - по названию\n"
        "• ⭐ По рейтингу - фильмы в диапазоне рейтинга\n"
        "• 💰 Малобюджетные - фильмы с низким бюджетом\n"
        "• 💎 Высокобюджетные - фильмы с высоким бюджетом\n"
        "• 📖 История - просмотр истории поиска",
        parse_mode="Markdown"
    )

@router.message(Command("history"))
async def cmd_history(message: Message, state: FSMContext):
    """Обработчик команды /history"""
    await state.set_state(SearchStates.waiting_for_history_date)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📅 За сегодня", callback_data="history_today")],
            [InlineKeyboardButton(text="📅 За последние 7 дней", callback_data="history_week")],
            [InlineKeyboardButton(text="📅 За последние 30 дней", callback_data="history_month")],
            [InlineKeyboardButton(text="📅 За все время", callback_data="history_all")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ]
    )

    await message.answer(
        "📖 *Выберите период для просмотра истории:*",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# ==================== ОБРАБОТЧИКИ КНОПОК ====================

@router.callback_query(F.data == "search")
async def callback_search(callback: CallbackQuery, state: FSMContext):
    """Поиск по названию"""
    await state.set_state(SearchStates.waiting_for_title)
    await callback.message.edit_text(
        "🎬 *Введите название фильма для поиска:*",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "rating")
async def callback_rating(callback: CallbackQuery, state: FSMContext):
    """Поиск по рейтингу"""
    await state.set_state(SearchStates.waiting_for_rating_range)
    await callback.message.edit_text(
        "⭐ *Поиск по рейтингу*\n\n"
        "Введите минимальный и максимальный рейтинг через пробел\n"
        "Например: `7 9`\n\n"
        "*Диапазон:* от 0 до 10",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "low_budget")
async def callback_low_budget(callback: CallbackQuery, state: FSMContext):
    """Малобюджетные фильмы"""
    await state.update_data(budget_type="low", budget_max=10000000)
    await state.set_state(SearchStates.waiting_for_budget_genre)
    await callback.message.edit_text(
        "💰 *Малобюджетные фильмы*\n\n"
        "Поиск фильмов с бюджетом до $10 млн.\n\n"
        "🎭 *Выберите жанр (опционально)*\n\n"
        "Введите название жанра или отправьте `пропустить`\n\n"
        "Доступные жанры:\n"
        "• комедия\n"
        "• драма\n"
        "• боевик\n"
        "• фантастика\n"
        "• ужасы\n"
        "• триллер\n"
        "• мелодрама\n"
        "• детектив\n"
        "• приключения\n"
        "• мультфильм",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "high_budget")
async def callback_high_budget(callback: CallbackQuery, state: FSMContext):
    """Высокобюджетные фильмы"""
    await state.update_data(budget_type="high", budget_min=100000000)
    await state.set_state(SearchStates.waiting_for_budget_genre)
    await callback.message.edit_text(
        "💎 *Высокобюджетные фильмы*\n\n"
        "Поиск фильмов с бюджетом от $100 млн.\n\n"
        "🎭 *Выберите жанр (опционально)*\n\n"
        "Введите название жанра или отправьте `пропустить`\n\n"
        "Доступные жанры:\n"
        "• комедия\n"
        "• драма\n"
        "• боевик\n"
        "• фантастика\n"
        "• ужасы\n"
        "• триллер\n"
        "• мелодрама\n"
        "• детектив\n"
        "• приключения\n"
        "• мультфильм",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "history")
async def callback_history_menu(callback: CallbackQuery, state: FSMContext):
    """Показать меню выбора даты для истории"""
    await state.set_state(SearchStates.waiting_for_history_date)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📅 За сегодня", callback_data="history_today")],
            [InlineKeyboardButton(text="📅 За последние 7 дней", callback_data="history_week")],
            [InlineKeyboardButton(text="📅 За последние 30 дней", callback_data="history_month")],
            [InlineKeyboardButton(text="📅 За все время", callback_data="history_all")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ]
    )

    await callback.message.edit_text(
        "📖 *Выберите период для просмотра истории:*",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Показать помощь"""
    await callback.message.edit_text(
        "🆘 *Помощь*\n\n"
        "Этот бот помогает искать информацию о фильмах через API Kinopoisk.\n\n"
        "*Как пользоваться:*\n"
        "1. Выберите нужную функцию из меню\n"
        "2. Следуйте инструкциям бота\n"
        "3. Результаты появятся в чате\n\n"
        "*Команды:*\n"
        "/start - Запустить бота\n"
        "/help - Эта справка\n"
        "/history - История поиска",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    await callback.message.edit_text(
        "🎬 *Главное меню*\n\n"
        "Выберите действие:",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()

# ==================== ОБРАБОТЧИКИ ПОИСКА ПО РЕЙТИНГУ ====================

@router.message(SearchStates.waiting_for_rating_range)
async def process_rating_range(message: Message, state: FSMContext):
    """Обработка ввода диапазона рейтинга"""
    try:
        parts = message.text.strip().split()
        if len(parts) != 2:
            await message.answer(
                "❌ Введите два числа через пробел\n"
                "Например: `7 9`",
                parse_mode="Markdown",
                reply_markup=get_back_keyboard()
            )
            return

        min_rating = float(parts[0].replace(',', '.'))
        max_rating = float(parts[1].replace(',', '.'))

        if not (0 <= min_rating <= 10 and 0 <= max_rating <= 10):
            await message.answer(
                "❌ Рейтинг должен быть от 0 до 10",
                reply_markup=get_back_keyboard()
            )
            return

        if min_rating > max_rating:
            await message.answer(
                "❌ Минимальный рейтинг не может быть больше максимального",
                reply_markup=get_back_keyboard()
            )
            return

        await state.update_data(min_rating=min_rating, max_rating=max_rating)
        await state.set_state(SearchStates.waiting_for_rating_genre)

        await message.answer(
            "🎭 *Выберите жанр (опционально)*\n\n"
            "Введите название жанра или отправьте `пропустить`\n\n"
            "Доступные жанры:\n"
            "• комедия\n"
            "• драма\n"
            "• боевик\n"
            "• фантастика\n"
            "• ужасы\n"
            "• триллер\n"
            "• мелодрама\n"
            "• детектив\n"
            "• приключения\n"
            "• мультфильм",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )

    except ValueError:
        await message.answer(
            "❌ Введите числа через пробел\n"
            "Например: `7 9`",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )

@router.message(SearchStates.waiting_for_rating_genre)
async def process_rating_genre(message: Message, state: FSMContext):
    """Обработка выбора жанра для поиска по рейтингу"""
    genre = message.text.strip().lower()

    if genre in ['пропустить', '-', 'нет', 'skip', '']:
        await state.update_data(genre=None)
    else:
        available_genres = [
            'комедия', 'драма', 'боевик', 'фантастика', 'ужасы',
            'триллер', 'мелодрама', 'детектив', 'приключения', 'мультфильм'
        ]

        found_genre = None
        for g in available_genres:
            if genre in g or g in genre:
                found_genre = g
                break

        if found_genre:
            await state.update_data(genre=found_genre)
        else:
            await message.answer(
                f"❌ Жанр '{genre}' не найден\n"
                "Введите жанр из списка или отправьте `пропустить`",
                parse_mode="Markdown",
                reply_markup=get_back_keyboard()
            )
            return

    await state.set_state(SearchStates.waiting_for_rating_limit)
    await message.answer(
        f"🔢 *Сколько результатов показать? (1-{MAX_RESULTS}):*",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )

@router.message(SearchStates.waiting_for_rating_limit)
async def process_rating_limit(message: Message, state: FSMContext):
    """Обработка количества результатов для поиска по рейтингу"""
    try:
        limit = int(message.text)
        if 1 <= limit <= MAX_RESULTS:
            data = await state.get_data()
            min_rating = data.get('min_rating')
            max_rating = data.get('max_rating')
            genre = data.get('genre')

            genre_text = f" с жанром '{genre}'" if genre else ""
            await message.answer(f"🔍 Ищу фильмы с рейтингом от {min_rating} до {max_rating}{genre_text}...")

            movies = await search_movies_by_rating(min_rating, max_rating, limit, genre)

            if movies:
                user = User.get(User.user_id == message.from_user.id)
                query = f"рейтинг {min_rating}-{max_rating}"
                if genre:
                    query += f", жанр {genre}"

                search = SearchHistory.create(
                    user=user,
                    command="rating",
                    query=query
                )

                for movie in movies:
                    MovieHistory.create(
                        search=search,
                        movie_id=movie['id'],
                        title=movie['title'],
                        description=movie['description'],
                        rating=movie['rating'],
                        year=movie['year'],
                        genre=movie['genre'],
                        age_rating=movie['age_rating'],
                        poster_url=movie['poster']
                    )

                    text = f"🎬 *{movie['title']}*"
                    if movie['year']:
                        text += f" ({movie['year']})"
                    text += f"\n\n⭐ *Рейтинг:* {movie['rating']}/10"
                    if movie['genre']:
                        text += f"\n🎭 *Жанр:* {movie['genre']}"
                    if movie['age_rating']:
                        text += f"\n🔞 *Возрастной рейтинг:* {movie['age_rating']}+"
                    if movie['description']:
                        desc = movie['description'][:300] + "..." if len(movie['description']) > 300 else movie['description']
                        text += f"\n\n📝 *Описание:*\n{desc}"

                    if movie['poster']:
                        try:
                            await message.answer_photo(
                                photo=movie['poster'],
                                caption=text,
                                parse_mode="Markdown"
                            )
                        except Exception as e:
                            print(f"Ошибка отправки постера: {e}")
                            await message.answer(text, parse_mode="Markdown")
                    else:
                        await message.answer(text, parse_mode="Markdown")

                await message.answer(
                    f"✅ Найдено фильмов: {len(movies)}",
                    reply_markup=get_main_keyboard()
                )
            else:
                await message.answer(
                    "❌ Фильмы не найдены. Попробуйте другой диапазон рейтинга.",
                    reply_markup=get_main_keyboard()
                )

            await state.clear()
        else:
            await message.answer(
                f"❌ Введите число от 1 до {MAX_RESULTS}",
                reply_markup=get_back_keyboard()
            )
    except ValueError:
        await message.answer(
            "❌ Введите целое число",
            reply_markup=get_back_keyboard()
        )

# ==================== ОБРАБОТЧИКИ ПОИСКА ПО БЮДЖЕТУ ====================

@router.message(SearchStates.waiting_for_budget_genre)
async def process_budget_genre(message: Message, state: FSMContext):
    """Обработка выбора жанра для поиска по бюджету"""
    genre_input = message.text.strip().lower()

    if genre_input in ['пропустить', '-', 'нет', 'skip', '']:
        await state.update_data(genre=None)
    else:
        available_genres = [
            'комедия', 'драма', 'боевик', 'фантастика', 'ужасы',
            'триллер', 'мелодрама', 'детектив', 'приключения', 'мультфильм'
        ]

        found_genre = None
        for g in available_genres:
            if genre_input in g or g in genre_input:
                found_genre = g
                break

        if found_genre:
            await state.update_data(genre=found_genre)
        else:
            await message.answer(
                f"❌ Жанр '{genre_input}' не найден\n"
                "Введите жанр из списка или отправьте `пропустить`",
                parse_mode="Markdown",
                reply_markup=get_back_keyboard()
            )
            return

    await state.set_state(SearchStates.waiting_for_budget_limit)
    await message.answer(
        f"🔢 *Сколько результатов показать? (1-{MAX_RESULTS}):*",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )

@router.message(SearchStates.waiting_for_budget_limit)
async def process_budget_limit(message: Message, state: FSMContext):
    """Обработка количества результатов для поиска по бюджету"""
    try:
        limit = int(message.text)
        if 1 <= limit <= MAX_RESULTS:
            data = await state.get_data()
            budget_type = data.get('budget_type')
            genre = data.get('genre')

            budget_text = "до $10 млн" if budget_type == "low" else "от $100 млн"
            genre_text = f" с жанром '{genre}'" if genre else ""

            await message.answer(f"🔍 Ищу {budget_text} фильмы{genre_text}...")

            movies = await search_movies_by_budget(budget_type, limit, genre)

            if movies:
                user = User.get(User.user_id == message.from_user.id)
                query = f"{'малобюджетные' if budget_type == 'low' else 'высокобюджетные'}"
                if genre:
                    query += f", жанр {genre}"

                search = SearchHistory.create(
                    user=user,
                    command="budget",
                    query=query
                )

                for movie in movies:
                    MovieHistory.create(
                        search=search,
                        movie_id=movie['id'],
                        title=movie['title'],
                        description=movie['description'],
                        rating=movie['rating'],
                        year=movie['year'],
                        genre=movie['genre'],
                        age_rating=movie['age_rating'],
                        poster_url=movie['poster']
                    )

                    budget_display = ""
                    if movie.get('budget'):
                        budget_value = movie['budget'].get('value', 0)
                        budget_currency = movie['budget'].get('currency', 'USD')
                        if budget_value:
                            budget_display = f"\n💰 *Бюджет:* ${budget_value:,} {budget_currency}"

                    text = f"🎬 *{movie['title']}*"
                    if movie['year']:
                        text += f" ({movie['year']})"
                    text += f"\n\n⭐ *Рейтинг:* {movie['rating']}/10"
                    if movie['genre']:
                        text += f"\n🎭 *Жанр:* {movie['genre']}"
                    if movie['age_rating']:
                        text += f"\n🔞 *Возрастной рейтинг:* {movie['age_rating']}+"
                    text += budget_display
                    if movie['description']:
                        desc = movie['description'][:300] + "..." if len(movie['description']) > 300 else movie['description']
                        text += f"\n\n📝 *Описание:*\n{desc}"

                    if movie['poster']:
                        try:
                            await message.answer_photo(
                                photo=movie['poster'],
                                caption=text,
                                parse_mode="Markdown"
                            )
                        except Exception as e:
                            print(f"Ошибка отправки постера: {e}")
                            await message.answer(text, parse_mode="Markdown")
                    else:
                        await message.answer(text, parse_mode="Markdown")

                await message.answer(
                    f"✅ Найдено фильмов: {len(movies)}",
                    reply_markup=get_main_keyboard()
                )
            else:
                await message.answer(
                    "❌ Фильмы не найдены. Попробуйте другой жанр.",
                    reply_markup=get_main_keyboard()
                )

            await state.clear()
        else:
            await message.answer(
                f"❌ Введите число от 1 до {MAX_RESULTS}",
                reply_markup=get_back_keyboard()
            )
    except ValueError:
        await message.answer(
            "❌ Введите целое число",
            reply_markup=get_back_keyboard()
        )

# ==================== ПОИСК ПО НАЗВАНИЮ ====================

@router.message(SearchStates.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    """Обработка ввода названия фильма"""
    title = message.text.strip()

    if len(title) < 2:
        await message.answer(
            "❌ Название должно содержать минимум 2 символа",
            reply_markup=get_back_keyboard()
        )
        return

    await state.update_data(title=title)
    await state.set_state(SearchStates.waiting_for_limit)

    await message.answer(
        f"🔢 *Сколько результатов показать? (1-{MAX_RESULTS}):*",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )

@router.message(SearchStates.waiting_for_limit)
async def process_limit(message: Message, state: FSMContext):
    """Обработка количества результатов"""
    try:
        limit = int(message.text)
        if 1 <= limit <= MAX_RESULTS:
            data = await state.get_data()
            title = data.get('title')

            await message.answer(f"🔍 Ищу фильмы по запросу '{title}'...")

            movies = await search_movies_by_title(title, limit)

            if movies:
                user = User.get(User.user_id == message.from_user.id)
                search = SearchHistory.create(
                    user=user,
                    command="search",
                    query=title
                )

                for movie in movies:
                    MovieHistory.create(
                        search=search,
                        movie_id=movie['id'],
                        title=movie['title'],
                        description=movie['description'],
                        rating=movie['rating'],
                        year=movie['year'],
                        genre=movie['genre'],
                        age_rating=movie['age_rating'],
                        poster_url=movie['poster']
                    )

                    text = f"🎬 *{movie['title']}*"
                    if movie['year']:
                        text += f" ({movie['year']})"
                    text += f"\n\n⭐ *Рейтинг:* {movie['rating']}/10"
                    if movie['genre']:
                        text += f"\n🎭 *Жанр:* {movie['genre']}"
                    if movie['age_rating']:
                        text += f"\n🔞 *Возрастной рейтинг:* {movie['age_rating']}+"
                    if movie['description']:
                        desc = movie['description'][:300] + "..." if len(movie['description']) > 300 else movie['description']
                        text += f"\n\n📝 *Описание:*\n{desc}"

                    if movie['poster']:
                        try:
                            await message.answer_photo(
                                photo=movie['poster'],
                                caption=text,
                                parse_mode="Markdown"
                            )
                        except Exception as e:
                            print(f"Ошибка отправки постера: {e}")
                            await message.answer(text, parse_mode="Markdown")
                    else:
                        await message.answer(text, parse_mode="Markdown")

                await message.answer(
                    f"✅ Найдено фильмов: {len(movies)}",
                    reply_markup=get_main_keyboard()
                )
            else:
                await message.answer(
                    "❌ Фильмы не найдены. Попробуйте другое название.",
                    reply_markup=get_main_keyboard()
                )

            await state.clear()
        else:
            await message.answer(
                f"❌ Введите число от 1 до {MAX_RESULTS}",
                reply_markup=get_back_keyboard()
            )
    except ValueError:
        await message.answer(
            "❌ Введите целое число",
            reply_markup=get_back_keyboard()
        )

# ==================== ФУНКЦИИ API ====================

async def search_movies_by_title(title: str, limit: int = 5):
    """Поиск фильмов по названию через API Kinopoisk"""
    if not KINOPOISK_API_KEY or KINOPOISK_API_KEY == "ваш_ключ_от_kinopoiskdev_bot":
        return [
            {
                'id': 1,
                'title': f'Аватар (поиск: {title})',
                'year': 2009,
                'rating': 8.1,
                'description': 'Тестовое описание фильма для демонстрации работы бота.',
                'genre': 'фантастика, боевик',
                'age_rating': 12,
                'poster': 'https://avatars.mds.yandex.net/get-kinopoisk-image/1599028/4d6f1b9a-1e3c-4a1e-9c3c-8b9e9a8f9d9e/orig'
            },
            {
                'id': 2,
                'title': f'Аватар 2 (поиск: {title})',
                'year': 2022,
                'rating': 7.8,
                'description': 'Продолжение тестового фильма.',
                'genre': 'фантастика, приключения',
                'age_rating': 12,
                'poster': 'https://avatars.mds.yandex.net/get-kinopoisk-image/1899773/8e9f9b1a-2e3c-5a1e-4c3c-7b9e8a9f8d8e/orig'
            }
        ]

    url = "https://api.kinopoisk.dev/v1.4/movie/search"
    headers = {'X-API-KEY': KINOPOISK_API_KEY, 'Accept': 'application/json'}
    params = {'query': title, 'limit': limit}

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            movies = []
            for item in data.get('docs', []):
                poster = None
                if item.get('poster'):
                    poster = item['poster'].get('url')
                elif item.get('backdrop'):
                    poster = item['backdrop'].get('url')

                description = item.get('description') or item.get('shortDescription', 'Нет описания')

                genres = []
                if item.get('genres'):
                    genres = [g['name'] for g in item.get('genres', [])[:3]]

                movies.append({
                    'id': item.get('id', 0),
                    'title': item.get('name') or item.get('alternativeName', 'Неизвестно'),
                    'year': item.get('year', ''),
                    'rating': item.get('rating', {}).get('kp', 'Н/Д'),
                    'description': description,
                    'genre': ', '.join(genres) if genres else None,
                    'age_rating': item.get('ageRating', ''),
                    'poster': poster
                })
            return movies
        return []
    except Exception as e:
        print(f"Ошибка API: {e}")
        return []

async def search_movies_by_rating(min_rating: float, max_rating: float, limit: int = 5, genre: str = None):
    """Поиск фильмов по рейтингу"""
    if not KINOPOISK_API_KEY or KINOPOISK_API_KEY == "ваш_ключ_от_kinopoiskdev_bot":
        movies = []
        for i in range(1, limit + 1):
            movies.append({
                'id': i,
                'title': f'Фильм {i} с рейтингом {min_rating}-{max_rating}',
                'year': 2020 + i,
                'rating': round((min_rating + max_rating) / 2, 1),
                'description': f'Тестовое описание фильма. Жанр: {genre if genre else "любой"}.',
                'genre': genre if genre else 'драма, боевик',
                'age_rating': 12,
                'poster': None
            })
        return movies

    url = "https://api.kinopoisk.dev/v1.4/movie"
    headers = {'X-API-KEY': KINOPOISK_API_KEY, 'Accept': 'application/json'}
    params = {
        'limit': limit,
        'selectFields': ['id', 'name', 'description', 'rating', 'year', 'genres', 'ageRating', 'poster'],
        'rating.kp': f'{min_rating}-{max_rating}',
        'sortField': 'rating.kp',
        'sortType': -1
    }

    if genre:
        params['genres.name'] = genre

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            movies = []
            for item in data.get('docs', []):
                poster = None
                if item.get('poster'):
                    poster = item['poster'].get('url')
                elif item.get('backdrop'):
                    poster = item['backdrop'].get('url')

                description = item.get('description') or item.get('shortDescription', 'Нет описания')

                genres = []
                if item.get('genres'):
                    genres = [g['name'] for g in item.get('genres', [])[:3]]

                movies.append({
                    'id': item.get('id', 0),
                    'title': item.get('name') or item.get('alternativeName', 'Неизвестно'),
                    'year': item.get('year', ''),
                    'rating': item.get('rating', {}).get('kp', 'Н/Д'),
                    'description': description,
                    'genre': ', '.join(genres) if genres else None,
                    'age_rating': item.get('ageRating', ''),
                    'poster': poster
                })
            return movies
        return []
    except Exception as e:
        print(f"Ошибка API: {e}")
        return []

async def search_movies_by_budget(budget_type: str, limit: int = 5, genre: str = None):
    """Поиск фильмов по бюджету"""
    if not KINOPOISK_API_KEY or KINOPOISK_API_KEY == "ваш_ключ_от_kinopoiskdev_bot":
        movies = []
        for i in range(1, limit + 1):
            budget_value = 5000000 if budget_type == "low" else 150000000
            movies.append({
                'id': i,
                'title': f'{"Малобюджетный" if budget_type == "low" else "Высокобюджетный"} фильм {i}',
                'year': 2020 + i,
                'rating': round(7.0 + i * 0.2, 1),
                'description': f'Тестовое описание {"малобюджетного" if budget_type == "low" else "высокобюджетного"} фильма.',
                'genre': genre if genre else 'драма, боевик',
                'age_rating': 12,
                'poster': None,
                'budget': {'value': budget_value, 'currency': 'USD'}
            })
        return movies

    url = "https://api.kinopoisk.dev/v1.4/movie"
    headers = {'X-API-KEY': KINOPOISK_API_KEY, 'Accept': 'application/json'}
    params = {
        'limit': limit,
        'selectFields': ['id', 'name', 'description', 'rating', 'year', 'genres', 'ageRating', 'poster', 'budget'],
        'notNullFields': 'budget.value',
        'sortField': 'budget.value',
        'sortType': -1 if budget_type == 'high' else 1
    }

    if budget_type == 'low':
        params['budget.value'] = '1-10000000'
    else:
        params['budget.value'] = '100000000-1000000000'

    if genre:
        params['genres.name'] = genre

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            movies = []
            for item in data.get('docs', []):
                poster = None
                if item.get('poster'):
                    poster = item['poster'].get('url')
                elif item.get('backdrop'):
                    poster = item['backdrop'].get('url')

                description = item.get('description') or item.get('shortDescription', 'Нет описания')

                genres = []
                if item.get('genres'):
                    genres = [g['name'] for g in item.get('genres', [])[:3]]

                budget = item.get('budget', {})

                movies.append({
                    'id': item.get('id', 0),
                    'title': item.get('name') or item.get('alternativeName', 'Неизвестно'),
                    'year': item.get('year', ''),
                    'rating': item.get('rating', {}).get('kp', 'Н/Д'),
                    'description': description,
                    'genre': ', '.join(genres) if genres else None,
                    'age_rating': item.get('ageRating', ''),
                    'poster': poster,
                    'budget': budget
                })
            return movies
        return []
    except Exception as e:
        print(f"Ошибка API: {e}")
        return []

# ==================== ИСТОРИЯ С ПАГИНАЦИЕЙ ====================

@router.callback_query(F.data.startswith("history_today"))
@router.callback_query(F.data.startswith("history_week"))
@router.callback_query(F.data.startswith("history_month"))
@router.callback_query(F.data.startswith("history_all"))
async def process_history_date(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора даты и показ истории с пагинацией"""
    date_option = callback.data

    days_map = {
        "history_today": 1,
        "history_week": 7,
        "history_month": 30,
        "history_all": None
    }

    days = days_map.get(date_option, None)

    await show_history_paginated(callback.message, callback.from_user.id, days, page=1)
    await state.set_state(SearchStates.viewing_history)
    await callback.answer()

async def show_history_paginated(message: Message, user_id: int, days: int = None, page: int = 1, items_per_page: int = 3):
    """Показать историю с пагинацией"""
    try:
        user = User.get_or_none(User.user_id == user_id)

        if not user:
            await message.edit_text(
                "📖 *История поиска пуста*\n\n"
                "Вы еще не искали фильмы. Используйте функции поиска!",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard()
            )
            return

        query = SearchHistory.select().where(SearchHistory.user == user).order_by(SearchHistory.search_date.desc())

        if days:
            date_limit = datetime.now() - timedelta(days=days)
            query = query.where(SearchHistory.search_date >= date_limit)

        total_searches = query.count()

        if total_searches == 0:
            period_text = {
                1: "за сегодня",
                7: "за последние 7 дней",
                30: "за последние 30 дней",
                None: "за все время"
            }.get(days, "за выбранный период")

            await message.edit_text(
                f"📖 *Нет записей в истории {period_text}*",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard()
            )
            return

        total_pages = (total_searches + items_per_page - 1) // items_per_page
        page = max(1, min(page, total_pages))

        offset = (page - 1) * items_per_page
        searches = query.limit(items_per_page).offset(offset)

        period_text = {
            1: "ЗА СЕГОДНЯ",
            7: "ЗА 7 ДНЕЙ",
            30: "ЗА 30 ДНЕЙ",
            None: "ЗА ВСЕ ВРЕМЯ"
        }.get(days, "ЗА ВСЕ ВРЕМЯ")

        text = f"📖 *ИСТОРИЯ ПОИСКА {period_text}*\n"
        text += f"📊 Всего запросов: {total_searches}\n"
        text += f"📄 Страница {page} из {total_pages}\n\n"

        for search in searches:
            date = search.search_date.strftime("%d.%m.%Y %H:%M")
            text += f"📅 *{date}*\n"
            text += f"🔍 *Запрос:* {search.query}\n"

            movies = MovieHistory.select().where(MovieHistory.search == search)
            movies_count = movies.count()
            text += f"🎬 Найдено фильмов: {movies_count}\n"

            if movies_count > 0:
                text += "📽 *Фильмы:*\n"
                for i, movie in enumerate(movies.limit(2), 1):
                    watched_status = "✅" if movie.watched else "⭕️"
                    text += f"  {i}. {watched_status} {movie.title[:30]}"
                    if movie.year:
                        text += f" ({movie.year})"
                    text += "\n"

            text += "─" * 30 + "\n"

        keyboard = InlineKeyboardMarkup(inline_keyboard=[])

        # Кнопки для отметки фильмов
        row = []
        for search in searches.limit(1):
            movies = MovieHistory.select().where(MovieHistory.search == search).limit(2)
            for movie in movies:
                if not movie.watched:
                    row.append(InlineKeyboardButton(
                        text=f"✅ Отметить '{movie.title[:15]}...'",
                        callback_data=f"mark_watched_{movie.id}"
                    ))

        if row:
            keyboard.inline_keyboard.append(row)

        # Кнопки пагинации
        pagination_row = []
        if page > 1:
            pagination_row.append(InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"history_page_{page-1}_{days or 'all'}"
            ))

        pagination_row.append(InlineKeyboardButton(
            text=f"{page}/{total_pages}",
            callback_data="current_page"
        ))

        if page < total_pages:
            pagination_row.append(InlineKeyboardButton(
                text="Вперед ➡️",
                callback_data=f"history_page_{page+1}_{days or 'all'}"
            ))

        if pagination_row:
            keyboard.inline_keyboard.append(pagination_row)

        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text="🔙 Назад к выбору даты", callback_data="history"),
            InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")
        ])

        await message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=keyboard
        )

    except Exception as e:
        print(f"Ошибка в show_history_paginated: {e}")
        await message.answer(reply_markup=get_main_keyboard())

@router.callback_query(F.data.startswith("history_page_"))
async def history_pagination(callback: CallbackQuery, state: FSMContext):
    """Обработка пагинации истории"""
    try:
        parts = callback.data.split("_")
        page = int(parts[2])
        days_str = parts[3]

        days = None if days_str == "all" else int(days_str)

        await show_history_paginated(callback.message, callback.from_user.id, days, page)
        await callback.answer()

    except Exception as e:
        print(f"Ошибка пагинации: {e}")
        await callback.answer("Ошибка загрузки страницы")

@router.callback_query(F.data.startswith("mark_watched_"))
async def mark_movie_watched(callback: CallbackQuery):
    """Отметка фильма как просмотренного"""
    try:
        movie_id = int(callback.data.replace("mark_watched_", ""))

        movie = MovieHistory.get_or_none(MovieHistory.id == movie_id)

        if movie:
            movie.watched = True
            movie.save()

            await callback.answer(f"✅ Фильм '{movie.title[:30]}...' отмечен как просмотренный!")

            # Возвращаемся к истории (перезагружаем текущую страницу)
            await show_history_paginated(callback.message, callback.from_user.id, days=None, page=1)
        else:
            await callback.answer("❌ Фильм не найден")

    except Exception as e:
        print(f"Ошибка отметки фильма: {e}")
        await callback.answer("❌ Ошибка при отметке")

# ==================== ОБРАБОТЧИК ВСЕХ СООБЩЕНИЙ ====================

@router.message()
async def handle_all_messages(message: Message):
    """Обработчик всех остальных сообщений"""
    await message.answer(
        "Используйте кнопки меню или команды /start /help",
        reply_markup=get_main_keyboard()
    )