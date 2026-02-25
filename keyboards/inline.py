from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_main_keyboard():
    """Главная клавиатура с командами"""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="🎬 Поиск фильма", callback_data="movie_search"),
        InlineKeyboardButton(text="⭐ По рейтингу", callback_data="movie_by_rating")
    )

    builder.row(
        InlineKeyboardButton(text="💰 Малобюджетные", callback_data="low_budget_movie"),
        InlineKeyboardButton(text="💎 Высокобюджетные", callback_data="high_budget_movie")
    )

    builder.row(
        InlineKeyboardButton(text="📖 История", callback_data="history"),
        InlineKeyboardButton(text="🆘 Помощь", callback_data="help")
    )

    return builder.as_markup()

def get_genre_keyboard():
    """Клавиатура выбора жанра"""
    genres = [
        "комедия", "драма", "боевик", "фантастика", "ужасы",
        "триллер", "мелодрама", "детектив", "приключения", "мультфильм"
    ]

    builder = InlineKeyboardBuilder()

    for i in range(0, len(genres), 2):
        row = genres[i:i+2]
        if len(row) == 2:
            builder.row(
                InlineKeyboardButton(text=row[0].title(), callback_data=f"genre_{row[0]}"),
                InlineKeyboardButton(text=row[1].title(), callback_data=f"genre_{row[1]}")
            )
        else:
            builder.row(
                InlineKeyboardButton(text=row[0].title(), callback_data=f"genre_{row[0]}")
            )

    builder.row(
        InlineKeyboardButton(text="❌ Без жанра", callback_data="genre_none")
    )

    return builder.as_markup()

def get_pagination_keyboard(current_page: int, total_pages: int, data_type: str, data_id: int = None):
    """Клавиатура пагинации"""
    builder = InlineKeyboardBuilder()

    if current_page > 1:
        builder.add(InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=f"page_{data_type}_{current_page-1}_{data_id or ''}"
        ))

    builder.add(InlineKeyboardButton(
        text=f"{current_page}/{total_pages}",
        callback_data="current_page"
    ))

    if current_page < total_pages:
        builder.add(InlineKeyboardButton(
            text="Вперед ➡️",
            callback_data=f"page_{data_type}_{current_page+1}_{data_id or ''}"
        ))

    return builder.as_markup()

def get_history_filters_keyboard():
    """Клавиатура фильтров истории"""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="📅 За сегодня", callback_data="history_today"),
        InlineKeyboardButton(text="📅 За неделю", callback_data="history_week")
    )

    builder.row(
        InlineKeyboardButton(text="📅 За месяц", callback_data="history_month"),
        InlineKeyboardButton(text="📅 Вся история", callback_data="history_all")
    )

    return builder.as_markup()

def get_watched_keyboard(movie_id: int, is_watched: bool = False):
    """Клавиатура отметки просмотра"""
    builder = InlineKeyboardBuilder()

    if is_watched:
        builder.add(InlineKeyboardButton(
            text="✅ Просмотрено",
            callback_data=f"watched_{movie_id}_false"
        ))
    else:
        builder.add(InlineKeyboardButton(
            text="❌ Не просмотрено",
            callback_data=f"watched_{movie_id}_true"
        ))

    return builder.as_markup()