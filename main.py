import logging
import asyncio
import os
import json
import re
from datetime import date

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен бота
API_TOKEN = '8471217952:AAGlvdJOEqnnV3JlgAlS4MO1qABpq8BVZL4'

# Инициализация бота и диспетчера
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Пути к файлам
LOGOS_DIR = "logos"
PRODUCTS_FILE = "products.json"
TEXTS_FILE = "texts.json"
PRODUCT_FILES_DIR = "product_files"
PRODUCT_IMAGES_DIR = "product_images"
STATS_FILE = "stats.json"

# ID администраторов (ЗАМЕНИТЕ НА ВАШ TELEGRAM ID)
ADMIN_IDS = [713476634, 418384595, 960452498]

# Словарь для хранения последних message_id меню
user_menu_messages = {}


# Функция для проверки администратора
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# Функция для преобразования !!текст!! в цитаты
def format_text_with_quotes(text: str) -> str:
    # Заменяем !!текст!! на <blockquote expandable>текст</blockquote>
    pattern = r'!!(.*?)!!'
    formatted_text = re.sub(pattern, r'<blockquote expandable>\1</blockquote>', text)
    return formatted_text


# Функции для работы со статистикой
def load_stats():
    try:
        if os.path.exists(STATS_FILE):
            with open(STATS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки статистики: {e}")

    # Статистика по умолчанию
    return {
        "section_views": {},
        "product_views": {},
        "file_downloads": {},
        "daily_stats": {}
    }


def save_stats(stats):
    try:
        with open(STATS_FILE, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения статистики: {e}")
        return False


def update_section_stats(section_name):
    """Обновление статистики просмотров разделов"""
    stats = load_stats()
    today = str(date.today())

    # Инициализация daily_stats
    if today not in stats["daily_stats"]:
        stats["daily_stats"][today] = {"section_views": {}, "product_views": {}, "file_downloads": {}}

    # Обновление общей статистики
    stats["section_views"][section_name] = stats["section_views"].get(section_name, 0) + 1

    # Обновление дневной статистики
    stats["daily_stats"][today]["section_views"][section_name] = stats["daily_stats"][today]["section_views"].get(
        section_name, 0) + 1

    save_stats(stats)


def update_product_stats(product_index):
    """Обновление статистики просмотров товаров"""
    stats = load_stats()
    today = str(date.today())

    # Инициализация daily_stats
    if today not in stats["daily_stats"]:
        stats["daily_stats"][today] = {"section_views": {}, "product_views": {}, "file_downloads": {}}

    # Обновление общей статистики
    stats["product_views"][str(product_index)] = stats["product_views"].get(str(product_index), 0) + 1

    # Обновление дневной статистики
    stats["daily_stats"][today]["product_views"][str(product_index)] = stats["daily_stats"][today]["product_views"].get(
        str(product_index), 0) + 1

    save_stats(stats)


def update_download_stats(product_index):
    """Обновление статистики скачиваний файлов"""
    stats = load_stats()
    today = str(date.today())

    # Инициализация daily_stats
    if today not in stats["daily_stats"]:
        stats["daily_stats"][today] = {"section_views": {}, "product_views": {}, "file_downloads": {}}

    # Обновление общей статистики
    stats["file_downloads"][str(product_index)] = stats["file_downloads"].get(str(product_index), 0) + 1

    # Обновление дневной статистики
    stats["daily_stats"][today]["file_downloads"][str(product_index)] = stats["daily_stats"][today][
                                                                            "file_downloads"].get(str(product_index),
                                                                                                  0) + 1

    save_stats(stats)


def get_stats_summary():
    """Получение сводной статистики"""
    stats = load_stats()
    products = load_products()

    summary = "📊 <b>СТАТИСТИКА ПОСЕЩАЕМОСТИ</b>\n\n"

    # Статистика разделов
    summary += "<b>📈 ПОПУЛЯРНЫЕ РАЗДЕЛЫ:</b>\n"
    section_names = {
        "about": "🏢 О НАС",
        "promo": "🎁 АКЦИИ",
        "prices": "💎 ЦЕНЫ",
        "products": "📚 СПРАВОЧНИК",
        "delivery": "🚚 ДОСТАВКА",
        "contacts": "📞 КОНТАКТЫ"
    }

    if stats["section_views"]:
        sorted_sections = sorted(stats["section_views"].items(), key=lambda x: x[1], reverse=True)
        for section, count in sorted_sections[:5]:  # Топ-5 разделов
            display_name = section_names.get(section, section)
            summary += f"  {display_name}: {count} просмотров\n"
    else:
        summary += "  Нет данных\n"

    summary += "\n"

    # Статистика товаров
    summary += "<b>📦 ПОПУЛЯРНЫЕ ТОВАРЫ:</b>\n"
    if stats["product_views"]:
        # Сортируем по количеству просмотров
        sorted_products = sorted(stats["product_views"].items(), key=lambda x: x[1], reverse=True)

        for product_index, count in sorted_products[:5]:  # Топ-5 товаров
            try:
                index = int(product_index)
                if index < len(products):
                    product_name = products[index]['name']
                    summary += f"  {product_name}: {count} просмотров\n"
            except (ValueError, IndexError):
                continue
    else:
        summary += "  Нет данных\n"

    summary += "\n"

    # Статистика скачиваний
    summary += "<b>📥 СКАЧИВАНИЯ ФАЙЛОВ:</b>\n"
    if stats["file_downloads"]:
        total_downloads = sum(stats["file_downloads"].values())
        summary += f"  Всего скачиваний: {total_downloads}\n"

        # Топ скачиваемых файлов
        sorted_downloads = sorted(stats["file_downloads"].items(), key=lambda x: x[1], reverse=True)
        for product_index, count in sorted_downloads[:3]:  # Топ-3 файла
            try:
                index = int(product_index)
                if index < len(products):
                    product_name = products[index]['name']
                    summary += f"  {product_name}: {count} скачиваний\n"
            except (ValueError, IndexError):
                continue
    else:
        summary += "  Нет скачиваний\n"

    # Ежедневная статистика
    summary += "\n<b>📅 СТАТИСТИКА ЗА СЕГОДНЯ:</b>\n"
    today = str(date.today())
    if today in stats["daily_stats"]:
        today_stats = stats["daily_stats"][today]
        total_views = sum(today_stats["section_views"].values()) + sum(today_stats["product_views"].values())
        total_downloads = sum(today_stats["file_downloads"].values())
        summary += f"  Просмотры: {total_views}\n"
        summary += f"  Скачивания: {total_downloads}\n"
    else:
        summary += "  Сегодня активности нет\n"

    return summary


# Загрузка и сохранение текстов
def load_texts():
    try:
        if os.path.exists(TEXTS_FILE):
            with open(TEXTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки текстов: {e}")
    # Тексты по умолчанию
    return {
        "about": """<b>🏭 RE:DIESEL - ЭКСПЕРТЫ ПО ФОРСУНКАМ COMMON RAIL 🏭</b>

<blockquote expandable>Наши специалисты обучались в центрах BOSCH!</blockquote>

<b>✅ ПОЧЕМУ КЛИЕНТЫ ВЫБИРАЮТ НАС?</b>

<blockquote expandable>🔥 Бесплатная доставка - заберем/привезем ваши форсунки из любой точки РФ</blockquote>
<blockquote expandable>🔥 Фиксированная цена - ремонт по фиксированной цене с учетом запчастей</blockquote>
<blockquote expandable>🔥 Подарок - дарим ремонт одной форсунки БЕСПЛАТНО при ремонте полного комплекта</blockquote>""",

        "promo": """<b>⚠️ АКЦИИ ⚠️</b>
<blockquote expandable>🔥 Хотите ремонт форсунок за 5400 руб/шт ?</blockquote>""",

        "prices": """<b>💰 НАШ ПРАЙС 💰</b>
<blockquote expandable>⚠️ На текущий момент мы ремонтируем форсунки Common Rail системы BOSCH</blockquote>""",

        "delivery": """<b>🚚 БЕСПЛАТНАЯ ДОСТАВКА ПО ВСЕЙ РОССИИ 🚚</b>
<blockquote expandable>Мы заберем и доставим ваши форсунки абсолютно бесплатно!</blockquote>""",

        "contacts": """<b>📞 КОНТАКТНАЯ ИНФОРМАЦИЯ RE:DIESEL 📞</b>
<blockquote expandable>Свяжитесь с нами удобным способом:</blockquote>"""
    }


def save_texts(texts):
    try:
        with open(TEXTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(texts, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения текстов: {e}")
        return False


# Функции для работы с товарами
def load_products():
    try:
        if os.path.exists(PRODUCTS_FILE):
            with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки товаров: {e}")
    return []


def save_products(products):
    try:
        with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения товаров: {e}")
        return False


# Создание папок
def create_dirs():
    os.makedirs(LOGOS_DIR, exist_ok=True)
    os.makedirs(PRODUCT_FILES_DIR, exist_ok=True)
    os.makedirs(PRODUCT_IMAGES_DIR, exist_ok=True)


# Клавиатура главного меню
def get_main_menu():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🏢 О НАС", callback_data="about"),
                InlineKeyboardButton(text="🎁 АКЦИИ", callback_data="promo")
            ],
            [
                InlineKeyboardButton(text="💎 ЦЕНЫ", callback_data="prices"),
                InlineKeyboardButton(text="📚 СПРАВОЧНИК", callback_data="products")
            ],
            [
                InlineKeyboardButton(text="🚚 ДОСТАВКА", callback_data="delivery"),
                InlineKeyboardButton(text="📞 КОНТАКТЫ", callback_data="contacts")
            ]
        ]
    )
    return keyboard


# Клавиатура админ-панели
def get_admin_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 РЕДАКТИРОВАТЬ ТЕКСТЫ", callback_data="edit_texts")],
            [InlineKeyboardButton(text="🛍️ УПРАВЛЕНИЕ ТОВАРАМИ", callback_data="manage_products")],
            [InlineKeyboardButton(text="📊 СТАТИСТИКА", callback_data="view_stats")],
            [InlineKeyboardButton(text="🔙 ГЛАВНОЕ МЕНЮ", callback_data="main_menu")]
        ]
    )
    return keyboard


# Клавиатура управления текстами
def get_texts_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏢 Текст 'О НАС'", callback_data="edit_about")],
            [InlineKeyboardButton(text="🎁 Текст 'АКЦИИ'", callback_data="edit_promo")],
            [InlineKeyboardButton(text="💎 Текст 'ЦЕНЫ'", callback_data="edit_prices")],
            [InlineKeyboardButton(text="🚚 Текст 'ДОСТАВКА'", callback_data="edit_delivery")],
            [InlineKeyboardButton(text="📞 Текст 'КОНТАКТЫ'", callback_data="edit_contacts")],
            [InlineKeyboardButton(text="🔙 В АДМИНКУ", callback_data="admin_panel")]
        ]
    )
    return keyboard


# Клавиатура управления товарами
def get_products_management_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ ДОБАВИТЬ ТОВАР", callback_data="add_product")],
            [InlineKeyboardButton(text="📋 СПИСОК ТОВАРОВ", callback_data="list_products")],
            [InlineKeyboardButton(text="✏️ РЕДАКТИРОВАТЬ ТОВАР", callback_data="edit_products")],
            [InlineKeyboardButton(text="❌ УДАЛИТЬ ТОВАР", callback_data="delete_products")],
            [InlineKeyboardButton(text="🔙 В АДМИНКУ", callback_data="admin_panel")]
        ]
    )
    return keyboard


# Клавиатура со списком товаров для пользователей
def get_products_keyboard():
    products = load_products()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])

    for i, product in enumerate(products):
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=product['name'], callback_data=f"product_{i}")
        ])

    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 ГЛАВНОЕ МЕНЮ", callback_data="main_menu")
    ])

    return keyboard


# Клавиатура для выбора товара для редактирования
def get_edit_products_keyboard():
    products = load_products()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])

    for i, product in enumerate(products):
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=product['name'], callback_data=f"edit_product_{i}")
        ])

    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 НАЗАД", callback_data="manage_products")
    ])

    return keyboard


# Клавиатура для выбора товара для удаления
def get_delete_products_keyboard():
    products = load_products()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])

    for i, product in enumerate(products):
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=product['name'], callback_data=f"delete_product_{i}")
        ])

    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 НАЗАД", callback_data="manage_products")
    ])

    return keyboard


# Клавиатура для детальной страницы товара
def get_product_detail_keyboard(product_index):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📥 СКАЧАТЬ ТЕСТ-ПЛАН", callback_data=f"download_{product_index}")],
            [InlineKeyboardButton(text="🔙 К ТОВАРАМ", callback_data="products")],
            [InlineKeyboardButton(text="🔙 ГЛАВНОЕ МЕНЮ", callback_data="main_menu")]
        ]
    )
    return keyboard


# Функция для обновления меню
async def update_menu_message(chat_id: int, photo_path: str, caption: str, reply_markup: InlineKeyboardMarkup):
    try:
        if os.path.exists(photo_path):
            photo = FSInputFile(photo_path)
            message = await bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=caption,
                reply_markup=reply_markup,
                parse_mode="HTML"
            )
        else:
            message = await bot.send_message(
                chat_id=chat_id,
                text=caption,
                reply_markup=reply_markup,
                parse_mode="HTML"
            )

        if chat_id in user_menu_messages:
            try:
                await bot.delete_message(chat_id, user_menu_messages[chat_id])
            except Exception as e:
                logger.warning(f"Не удалось удалить старое меню: {e}")

        user_menu_messages[chat_id] = message.message_id
        return message.message_id

    except Exception as e:
        logger.error(f"Ошибка при обновлении меню: {e}")
        return None


# ==================== СОСТОЯНИЯ FSM ====================

class ProductStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_brand = State()
    waiting_for_image = State()
    waiting_for_file = State()


class EditProductStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_brand = State()
    waiting_for_image = State()
    waiting_for_file = State()


class TextEditStates(StatesGroup):
    waiting_for_text = State()


# ==================== ОСНОВНЫЕ ОБРАБОТЧИКИ ====================

@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    texts = load_texts()
    welcome_text = """<b>⚡️ RE:DIESEL - ЦЕХ ПО РЕМОНТУ ТОПЛИВНЫХ ФОРСУНОК COMMON RAIL BOSCH ⚡️</b>

<blockquote expandable>🎯 ПРОФЕССИОНАЛЬНЫЙ РЕМОНТ ФОРСУНОК С ГАРАНТИЕЙ 6 МЕСЯЦЕВ</blockquote>"""

    start_photo_path = os.path.join(LOGOS_DIR, "START.jpg")
    await update_menu_message(message.chat.id, start_photo_path, welcome_text, get_main_menu())


@dp.message(Command("admin"))
async def admin_command(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет доступа к админ-панели")
        return

    admin_text = """<b>🛠️ АДМИН-ПАНЕЛЬ RE:DIESEL</b>

<blockquote expandable>Управление контентом и товарами</blockquote>"""

    admin_photo_path = os.path.join(LOGOS_DIR, "ADMIN.jpg")
    await update_menu_message(message.chat.id, admin_photo_path, admin_text, get_admin_keyboard())


# ==================== ОСНОВНЫЕ РАЗДЕЛЫ (с загрузкой текстов) ====================

@dp.callback_query(F.data == "about")
async def about_handler(callback: types.CallbackQuery):
    update_section_stats("about")
    texts = load_texts()
    about_photo_path = os.path.join(LOGOS_DIR, "О НАС.jpg")
    await update_menu_message(callback.message.chat.id, about_photo_path, texts["about"], get_main_menu())
    await callback.answer()


@dp.callback_query(F.data == "promo")
async def promo_handler(callback: types.CallbackQuery):
    update_section_stats("promo")
    texts = load_texts()
    promo_photo_path = os.path.join(LOGOS_DIR, "АКЦИИ.jpg")
    await update_menu_message(callback.message.chat.id, promo_photo_path, texts["promo"], get_main_menu())
    await callback.answer()


@dp.callback_query(F.data == "prices")
async def prices_handler(callback: types.CallbackQuery):
    update_section_stats("prices")
    texts = load_texts()
    prices_photo_path = os.path.join(LOGOS_DIR, "ЦЕНЫ.jpg")
    await update_menu_message(callback.message.chat.id, prices_photo_path, texts["prices"], get_main_menu())
    await callback.answer()


@dp.callback_query(F.data == "products")
async def products_handler(callback: types.CallbackQuery):
    update_section_stats("products")
    products = load_products()

    if not products:
        products_text = "📦 <b>ТОВАРЫ</b>\n\n<blockquote expandable>На данный момент товары отсутствуют</blockquote>"
        products_photo_path = os.path.join(LOGOS_DIR, "СПРАВОЧНИК.jpg")
        await update_menu_message(callback.message.chat.id, products_photo_path, products_text, get_main_menu())
    else:
        products_text = "📦 <b>ТОВАРЫ</b>\n\n<blockquote expandable>Выберите товар для подробной информации:</blockquote>"
        products_photo_path = os.path.join(LOGOS_DIR, "СПРАВОЧНИК.jpg")
        await update_menu_message(callback.message.chat.id, products_photo_path, products_text, get_products_keyboard())

    await callback.answer()


@dp.callback_query(F.data == "delivery")
async def delivery_handler(callback: types.CallbackQuery):
    update_section_stats("delivery")
    texts = load_texts()
    delivery_photo_path = os.path.join(LOGOS_DIR, "ДОСТАВКА.jpg")
    await update_menu_message(callback.message.chat.id, delivery_photo_path, texts["delivery"], get_main_menu())
    await callback.answer()


@dp.callback_query(F.data == "contacts")
async def contacts_handler(callback: types.CallbackQuery):
    update_section_stats("contacts")
    texts = load_texts()
    contacts_photo_path = os.path.join(LOGOS_DIR, "КОНТАКТЫ.jpg")
    await update_menu_message(callback.message.chat.id, contacts_photo_path, texts["contacts"], get_main_menu())
    await callback.answer()


@dp.callback_query(F.data == "main_menu")
async def main_menu_handler(callback: types.CallbackQuery):
    menu_text = """<b>⚡️ ГЛАВНОЕ МЕНЮ RE:DIESEL ⚡️</b>
<blockquote expandable>Выберите нужный раздел:</blockquote>"""
    menu_photo_path = os.path.join(LOGOS_DIR, "START.jpg")
    await update_menu_message(callback.message.chat.id, menu_photo_path, menu_text, get_main_menu())
    await callback.answer()


# ==================== ОБРАБОТЧИК ДЕТАЛЕЙ ТОВАРА ====================

@dp.callback_query(F.data.startswith("product_"))
async def product_detail_handler(callback: types.CallbackQuery):
    products = load_products()
    product_index = int(callback.data.split("_")[1])

    if product_index >= len(products):
        await callback.answer("❌ Товар не найден")
        return

    # Обновляем статистику просмотра товара
    update_product_stats(product_index)

    product = products[product_index]

    # Формируем текст товара
    product_text = f"<b>{product['name']}</b>\n\n"
    product_text += f"<b>Марка:</b> {product.get('brand', 'Не указана')}\n\n"
    product_text += f"<b>Описание:</b>\n{product['description']}"

    # Отправляем фото товара если есть
    if product.get('image_path') and os.path.exists(product['image_path']):
        photo = FSInputFile(product['image_path'])
        await bot.send_photo(
            chat_id=callback.message.chat.id,
            photo=photo,
            caption=product_text,
            reply_markup=get_product_detail_keyboard(product_index),
            parse_mode="HTML"
        )
    else:
        await bot.send_message(
            chat_id=callback.message.chat.id,
            text=product_text,
            reply_markup=get_product_detail_keyboard(product_index),
            parse_mode="HTML"
        )

    await callback.answer()


# ==================== ОБРАБОТЧИК СКАЧИВАНИЯ ФАЙЛА ====================

@dp.callback_query(F.data.startswith("download_"))
async def download_file_handler(callback: types.CallbackQuery):
    products = load_products()
    product_index = int(callback.data.split("_")[1])

    if product_index >= len(products):
        await callback.answer("❌ Товар не найден")
        return

    # Обновляем статистику скачиваний
    update_download_stats(product_index)

    product = products[product_index]

    if product.get('file_path') and os.path.exists(product['file_path']):
        file = FSInputFile(product['file_path'])
        await bot.send_document(
            chat_id=callback.from_user.id,
            document=file,
            caption=f"Файл для товара: {product['name']}"
        )
        await callback.answer("📥 Файл отправлен!")
    else:
        await callback.answer("❌ Файл не найден", show_alert=True)


# ==================== АДМИН-ПАНЕЛЬ ====================

@dp.callback_query(F.data == "admin_panel")
async def admin_panel_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return
    admin_text = """<b>🛠️ АДМИН-ПАНЕЛЬ RE:DIESEL</b>
<blockquote expandable>Управление контентом и товарами</blockquote>"""
    admin_photo_path = os.path.join(LOGOS_DIR, "ADMIN.jpg")
    await update_menu_message(callback.message.chat.id, admin_photo_path, admin_text, get_admin_keyboard())
    await callback.answer()


# ==================== СТАТИСТИКА ====================

@dp.callback_query(F.data == "view_stats")
async def view_stats_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    stats_summary = get_stats_summary()

    await callback.message.edit_text(
        stats_summary,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 ОБНОВИТЬ", callback_data="view_stats")],
                [InlineKeyboardButton(text="🔙 В АДМИНКУ", callback_data="admin_panel")]
            ]
        )
    )
    await callback.answer()


# ==================== РЕДАКТИРОВАНИЕ ТЕКСТОВ ====================

@dp.callback_query(F.data == "edit_texts")
async def edit_texts_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return
    texts = load_texts()
    texts_info = f"""<b>📝 РЕДАКТИРОВАНИЕ ТЕКСТОВ</b>

<blockquote expandable>Выберите раздел для редактирования:</blockquote>

<pre>🏢 О НАС: {len(texts['about'])} символов</pre>
<pre>🎁 АКЦИИ: {len(texts['promo'])} символов</pre>
<pre>💎 ЦЕНЫ: {len(texts['prices'])} символов</pre>
<pre>🚚 ДОСТАВКА: {len(texts['delivery'])} символов</pre>
<pre>📞 КОНТАКТЫ: {len(texts['contacts'])} символов</pre>"""

    await update_menu_message(callback.message.chat.id, os.path.join(LOGOS_DIR, "ADMIN.jpg"), texts_info,
                              get_texts_keyboard())
    await callback.answer()


# Обработчики выбора текста для редактирования
@dp.callback_query(F.data.startswith("edit_"))
async def edit_text_start(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    text_type = callback.data.replace("edit_", "")
    texts = load_texts()

    await state.update_data(text_type=text_type)
    await state.set_state(TextEditStates.waiting_for_text)

    text_names = {
        "about": "О НАС",
        "promo": "АКЦИИ",
        "prices": "ЦЕНЫ",
        "delivery": "ДОСТАВКА",
        "contacts": "КОНТАКТЫ"
    }

    await callback.message.edit_text(
        f"📝 <b>Редактирование текста '{text_names[text_type]}'</b>\n\n"
        f"Текущий текст:\n{texts[text_type]}\n\n"
        "Отправьте новый текст (используйте !!текст!! для создания цитат):",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_edit")]]
        )
    )
    await callback.answer()


# Обработчик ввода нового текста
@dp.message(TextEditStates.waiting_for_text)
async def process_new_text(message: types.Message, state: FSMContext):
    data = await state.get_data()
    text_type = data["text_type"]

    # Форматируем текст: заменяем !!текст!! на цитаты
    formatted_text = format_text_with_quotes(message.text)

    texts = load_texts()
    texts[text_type] = formatted_text

    if save_texts(texts):
        await message.answer("✅ Текст успешно обновлен!", reply_markup=get_texts_keyboard())
    else:
        await message.answer("❌ Ошибка при сохранении текста", reply_markup=get_texts_keyboard())

    await state.clear()


# Отмена редактирования текста
@dp.callback_query(F.data == "cancel_edit")
async def cancel_text_edit(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await edit_texts_handler(callback)


# ==================== УПРАВЛЕНИЕ ТОВАРАМИ ====================

@dp.callback_query(F.data == "manage_products")
async def manage_products_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()
    products_info = f"""<b>🛍️ УПРАВЛЕНИЕ ТОВАРАМИ</b>

<blockquote expandable>Всего товаров: {len(products)}</blockquote>"""

    await update_menu_message(callback.message.chat.id, os.path.join(LOGOS_DIR, "ADMIN.jpg"), products_info,
                              get_products_management_keyboard())
    await callback.answer()


# Добавление товара - начало
@dp.callback_query(F.data == "add_product")
async def add_product_start(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    await state.set_state(ProductStates.waiting_for_name)
    await callback.message.edit_text(
        "📝 Введите название товара:",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_add")]]
        )
    )
    await callback.answer()


# Обработчики состояний добавления товара
@dp.message(ProductStates.waiting_for_name)
async def process_product_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(ProductStates.waiting_for_description)
    await message.answer("📄 Введите описание товара:")


@dp.message(ProductStates.waiting_for_description)
async def process_product_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(ProductStates.waiting_for_brand)
    await message.answer("🏷️ Введите марку товара (например: BOSCH, DELPHI):")


@dp.message(ProductStates.waiting_for_brand)
async def process_product_brand(message: types.Message, state: FSMContext):
    await state.update_data(brand=message.text)
    await state.set_state(ProductStates.waiting_for_image)
    await message.answer("🖼️ Отправьте фото товара (или любой текст чтобы пропустить):")


@dp.message(ProductStates.waiting_for_image)
async def process_product_image(message: types.Message, state: FSMContext):
    product_data = await state.get_data()

    # Обработка фото
    image_path = ""
    if message.photo:
        photo = message.photo[-1]
        file_id = photo.file_id
        file = await bot.get_file(file_id)
        file_path = file.file_path

        image_path = f"{PRODUCT_IMAGES_DIR}/{file_id}.jpg"
        await bot.download_file(file_path, image_path)

    await state.update_data(image_path=image_path)
    await state.set_state(ProductStates.waiting_for_file)

    await message.answer(
        "📎 Хотите приложить файл к товару? (техническая документация, инструкция и т.д.)\nОтправьте файл или любой текст чтобы пропустить:")


@dp.message(ProductStates.waiting_for_file)
async def process_product_file(message: types.Message, state: FSMContext):
    product_data = await state.get_data()

    # Обработка файла
    file_path = ""
    file_name = ""
    if message.document:
        file_id = message.document.file_id
        file = await bot.get_file(file_id)
        file_path_server = file.file_path

        file_name = message.document.file_name
        file_path = f"{PRODUCT_FILES_DIR}/{file_id}_{file_name}"
        await bot.download_file(file_path_server, file_path)

    # Создаем объект товара
    product = {
        "name": product_data["name"],
        "description": product_data["description"],
        "brand": product_data["brand"],
        "image_path": product_data["image_path"],
        "file_path": file_path,
        "file_name": file_name
    }

    # Добавляем товар в список
    products = load_products()
    products.append(product)

    if save_products(products):
        await message.answer(
            f"✅ Товар успешно добавлен!\n\n"
            f"<b>Название:</b> {product['name']}\n"
            f"<b>Марка:</b> {product['brand']}\n"
            f"<b>Файл:</b> {product['file_name'] if product['file_name'] else 'Не приложен'}",
            parse_mode="HTML",
            reply_markup=get_products_management_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при сохранении товара", reply_markup=get_products_management_keyboard())

    await state.clear()


# Отмена добавления товара
@dp.callback_query(F.data == "cancel_add")
async def cancel_add_product(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await manage_products_handler(callback)


# Список товаров
@dp.callback_query(F.data == "list_products")
async def list_products(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()

    if not products:
        text = "📦 Список товаров пуст"
    else:
        text = "📦 <b>СПИСОК ТОВАРОВ:</b>\n\n"
        for i, product in enumerate(products, 1):
            text += f"{i}. <b>{product['name']}</b>\n"
            text += f"   Марка: {product.get('brand', 'Не указана')}\n"
            text += f"   Файл: {product.get('file_name', 'Нет')}\n"
            text += f"   Описание: {product['description'][:50]}...\n\n"

    await callback.message.edit_text(
        text,
        reply_markup=get_products_management_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== РЕДАКТИРОВАНИЕ ТОВАРОВ ====================

@dp.callback_query(F.data == "edit_products")
async def edit_products_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()

    if not products:
        await callback.message.edit_text(
            "❌ Нет товаров для редактирования",
            reply_markup=get_products_management_keyboard()
        )
        return

    await callback.message.edit_text(
        "📝 <b>Выберите товар для редактирования:</b>",
        parse_mode="HTML",
        reply_markup=get_edit_products_keyboard()
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("edit_product_"))
async def edit_product_selected(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    product_index = int(callback.data.split("_")[2])
    products = load_products()

    if product_index >= len(products):
        await callback.answer("❌ Товар не найден")
        return

    product = products[product_index]

    await state.update_data(product_index=product_index)
    await state.set_state(EditProductStates.waiting_for_name)

    await callback.message.edit_text(
        f"📝 <b>Редактирование товара:</b> {product['name']}\n\n"
        f"Текущее название: <b>{product['name']}</b>\n\n"
        "Введите новое название (или отправьте '-' чтобы оставить текущее):",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_edit_product")]]
        )
    )
    await callback.answer()


@dp.message(EditProductStates.waiting_for_name)
async def process_edit_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    product_index = data["product_index"]
    products = load_products()
    product = products[product_index]

    if message.text != "-":
        product["name"] = message.text

    await state.update_data(products=products)
    await state.set_state(EditProductStates.waiting_for_description)

    await message.answer(
        f"Текущее описание: {product['description']}\n\n"
        "Введите новое описание (или отправьте '-' чтобы оставить текущее):"
    )


@dp.message(EditProductStates.waiting_for_description)
async def process_edit_description(message: types.Message, state: FSMContext):
    data = await state.get_data()
    product_index = data["product_index"]
    products = data["products"]
    product = products[product_index]

    if message.text != "-":
        product["description"] = message.text

    await state.update_data(products=products)
    await state.set_state(EditProductStates.waiting_for_brand)

    await message.answer(
        f"Текущая марка: {product.get('brand', 'Не указана')}\n\n"
        "Введите новую марку (или отправьте '-' чтобы оставить текущую):"
    )


@dp.message(EditProductStates.waiting_for_brand)
async def process_edit_brand(message: types.Message, state: FSMContext):
    data = await state.get_data()
    product_index = data["product_index"]
    products = data["products"]
    product = products[product_index]

    if message.text != "-":
        product["brand"] = message.text

    await state.update_data(products=products)
    await state.set_state(EditProductStates.waiting_for_image)

    await message.answer(
        "🖼️ Отправьте новое фото товара (или любой текст чтобы оставить текущее):"
    )


@dp.message(EditProductStates.waiting_for_image)
async def process_edit_image(message: types.Message, state: FSMContext):
    data = await state.get_data()
    product_index = data["product_index"]
    products = data["products"]
    product = products[product_index]

    # Обработка нового фото
    if message.photo:
        # Удаляем старое фото если оно есть
        if product.get('image_path') and os.path.exists(product['image_path']):
            try:
                os.remove(product['image_path'])
            except Exception as e:
                logger.warning(f"Не удалось удалить старое фото: {e}")

        # Сохраняем новое фото
        photo = message.photo[-1]
        file_id = photo.file_id
        file = await bot.get_file(file_id)
        file_path = file.file_path

        image_path = f"{PRODUCT_IMAGES_DIR}/{file_id}.jpg"
        await bot.download_file(file_path, image_path)
        product["image_path"] = image_path

    await state.update_data(products=products)
    await state.set_state(EditProductStates.waiting_for_file)

    await message.answer(
        "📎 Отправьте новый файл для товара (или любой текст чтобы оставить текущий):"
    )


@dp.message(EditProductStates.waiting_for_file)
async def process_edit_file(message: types.Message, state: FSMContext):
    data = await state.get_data()
    product_index = data["product_index"]
    products = data["products"]
    product = products[product_index]

    # Обработка нового файла
    if message.document:
        # Удаляем старый файл если он есть
        if product.get('file_path') and os.path.exists(product['file_path']):
            try:
                os.remove(product['file_path'])
            except Exception as e:
                logger.warning(f"Не удалось удалить старый файл: {e}")

        # Сохраняем новый файл
        file_id = message.document.file_id
        file = await bot.get_file(file_id)
        file_path_server = file.file_path

        file_name = message.document.file_name
        file_path = f"{PRODUCT_FILES_DIR}/{file_id}_{file_name}"
        await bot.download_file(file_path_server, file_path)
        product["file_path"] = file_path
        product["file_name"] = file_name

    # Сохраняем изменения
    if save_products(products):
        await message.answer(
            f"✅ Товар успешно обновлен!\n\n"
            f"<b>Название:</b> {product['name']}\n"
            f"<b>Марка:</b> {product.get('brand', 'Не указана')}\n"
            f"<b>Файл:</b> {product.get('file_name', 'Не приложен')}",
            parse_mode="HTML",
            reply_markup=get_products_management_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при сохранении товара", reply_markup=get_products_management_keyboard())

    await state.clear()


@dp.callback_query(F.data == "cancel_edit_product")
async def cancel_edit_product(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await edit_products_handler(callback)


# ==================== УДАЛЕНИЕ ТОВАРОВ ====================

@dp.callback_query(F.data == "delete_products")
async def delete_products_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()

    if not products:
        await callback.message.edit_text(
            "❌ Нет товаров для удаления",
            reply_markup=get_products_management_keyboard()
        )
        return

    await callback.message.edit_text(
        "🗑️ <b>Выберите товар для удаления:</b>",
        parse_mode="HTML",
        reply_markup=get_delete_products_keyboard()
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("delete_product_"))
async def delete_product_selected(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    product_index = int(callback.data.split("_")[2])
    products = load_products()

    if product_index >= len(products):
        await callback.answer("❌ Товар не найден")
        return

    product = products[product_index]

    # Удаляем связанные файлы
    if product.get('image_path') and os.path.exists(product['image_path']):
        try:
            os.remove(product['image_path'])
        except Exception as e:
            logger.warning(f"Не удалось удалить фото товара: {e}")

    if product.get('file_path') and os.path.exists(product['file_path']):
        try:
            os.remove(product['file_path'])
        except Exception as e:
            logger.warning(f"Не удалось удалить файл товара: {e}")

    # Удаляем товар из списка
    del products[product_index]

    if save_products(products):
        await callback.message.edit_text(
            f"✅ Товар <b>{product['name']}</b> успешно удален!",
            parse_mode="HTML",
            reply_markup=get_products_management_keyboard()
        )
    else:
        await callback.message.edit_text(
            "❌ Ошибка при удалении товара",
            reply_markup=get_products_management_keyboard()
        )
    await callback.answer()


# Обработчик всех остальных сообщений
@dp.message()
async def echo_handler(message: types.Message):
    menu_text = """<b>⚡️ RE:DIESEL - ПРОФЕССИОНАЛЬНЫЙ РЕМОНТ ФОРСУНОК ⚡️</b>
<blockquote expandable>Используйте меню ниже для навигации 👇</blockquote>"""
    await update_menu_message(message.chat.id, os.path.join(LOGOS_DIR, "START.jpg"), menu_text, get_main_menu())


# Запуск бота
async def main():
    create_dirs()
    logger.info("Бот RE:DIESEL запущен!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())