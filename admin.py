import logging
import json
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен бота (должен быть таким же как в основном боте)
API_TOKEN = '8471217952:AAGlvdJOEqnnV3JlgAlS4MO1qABpq8BVZL4'

# ID администраторов (замените на свои ID)
ADMIN_IDS = [713476634]  # Ваш Telegram ID

# Инициализация бота и диспетчера
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Файл для хранения товаров
PRODUCTS_FILE = "products.json"


# Состояния для FSM
class ProductStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_image = State()
    waiting_for_edit_choice = State()
    waiting_for_edit_field = State()


# Функция для загрузки товаров
def load_products():
    try:
        if os.path.exists(PRODUCTS_FILE):
            with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки товаров: {e}")
    return []


# Функция для сохранения товаров
def save_products(products):
    try:
        with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения товаров: {e}")
        return False


# Функция для проверки администратора
def is_admin(user_id):
    return user_id in ADMIN_IDS


# Клавиатура админ-панели
def get_admin_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ ДОБАВИТЬ ТОВАР", callback_data="add_product")],
            [InlineKeyboardButton(text="📋 СПИСОК ТОВАРОВ", callback_data="list_products")],
            [InlineKeyboardButton(text="✏️ РЕДАКТИРОВАТЬ ТОВАР", callback_data="edit_products")],
            [InlineKeyboardButton(text="❌ УДАЛИТЬ ТОВАР", callback_data="delete_products")],
            [InlineKeyboardButton(text="🔙 ВЫХОД", callback_data="exit_admin")]
        ]
    )
    return keyboard


# Команда /admin - вход в админ-панель
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет доступа к админ-панели")
        return

    await message.answer(
        "🛠️ <b>АДМИН-ПАНЕЛЬ RE:DIESEL</b>\n\n"
        "Выберите действие:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )


# Обработчик кнопки "Добавить товар"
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


# Обработчик отмены добавления
@dp.callback_query(F.data == "cancel_add", StateFilter(ProductStates))
async def cancel_add_product(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🛠️ <b>АДМИН-ПАНЕЛЬ RE:DIESEL</b>\n\n"
        "Выберите действие:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# Обработчик ввода названия товара
@dp.message(ProductStates.waiting_for_name)
async def process_product_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(ProductStates.waiting_for_description)

    await message.answer(
        "📄 Введите описание товара:",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_add")]]
        )
    )


# Обработчик ввода описания товара
@dp.message(ProductStates.waiting_for_description)
async def process_product_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(ProductStates.waiting_for_price)

    await message.answer(
        "💰 Введите цену товара (или '0' если цена не указана):",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_add")]]
        )
    )


# Обработчик ввода цены товара
@dp.message(ProductStates.waiting_for_price)
async def process_product_price(message: types.Message, state: FSMContext):
    await state.update_data(price=message.text)
    await state.set_state(ProductStates.waiting_for_image)

    await message.answer(
        "🖼️ Отправьте фото товара (или любой текст чтобы пропустить):",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 ОТМЕНА", callback_data="cancel_add")]]
        )
    )


# Обработчик ввода изображения товара
@dp.message(ProductStates.waiting_for_image)
async def process_product_image(message: types.Message, state: FSMContext):
    product_data = await state.get_data()

    # Обрабатываем фото или текст
    image_path = ""
    if message.photo:
        # Сохраняем фото
        photo = message.photo[-1]
        file_id = photo.file_id
        file = await bot.get_file(file_id)
        file_path = file.file_path

        # Создаем папку для фото товаров если нет
        os.makedirs("product_images", exist_ok=True)

        # Сохраняем файл
        image_path = f"product_images/{file_id}.jpg"
        await bot.download_file(file_path, image_path)

    # Создаем объект товара
    product = {
        "name": product_data["name"],
        "description": product_data["description"],
        "price": product_data["price"],
        "image_path": image_path
    }

    # Добавляем товар в список
    products = load_products()
    products.append(product)

    if save_products(products):
        await message.answer(
            "✅ Товар успешно добавлен!",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "❌ Ошибка при сохранении товара",
            reply_markup=get_admin_keyboard()
        )

    await state.clear()


# Обработчик кнопки "Список товаров"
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
            text += f"   Цена: {product.get('price', 'Не указана')}\n"
            text += f"   Описание: {product['description'][:50]}...\n\n"

    await callback.message.edit_text(
        text,
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# Обработчик кнопки "Удалить товар"
@dp.callback_query(F.data == "delete_products")
async def delete_products_start(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()

    if not products:
        await callback.message.edit_text(
            "📦 Список товаров пуст",
            reply_markup=get_admin_keyboard()
        )
        return

    # Создаем клавиатуру с товарами для удаления
    keyboard = []
    for i, product in enumerate(products):
        keyboard.append([InlineKeyboardButton(
            text=f"❌ {product['name']}",
            callback_data=f"delete_{i}"
        )])

    keyboard.append([InlineKeyboardButton(text="🔙 НАЗАД", callback_data="back_to_admin")])

    await callback.message.edit_text(
        "🗑️ Выберите товар для удаления:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()


# Обработчик удаления конкретного товара
@dp.callback_query(F.data.startswith("delete_"))
async def delete_product(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    product_index = int(callback.data.split("_")[1])
    products = load_products()

    if 0 <= product_index < len(products):
        deleted_product = products.pop(product_index)
        if save_products(products):
            await callback.message.edit_text(
                f"✅ Товар '<b>{deleted_product['name']}</b>' удален",
                reply_markup=get_admin_keyboard(),
                parse_mode="HTML"
            )
        else:
            await callback.message.edit_text(
                "❌ Ошибка при удалении товара",
                reply_markup=get_admin_keyboard()
            )
    else:
        await callback.message.edit_text(
            "❌ Товар не найден",
            reply_markup=get_admin_keyboard()
        )

    await callback.answer()


# Обработчик кнопки "Редактировать товар"
@dp.callback_query(F.data == "edit_products")
async def edit_products_start(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа")
        return

    products = load_products()

    if not products:
        await callback.message.edit_text(
            "📦 Список товаров пуст",
            reply_markup=get_admin_keyboard()
        )
        return

    # Создаем клавиатуру с товарами для редактирования
    keyboard = []
    for i, product in enumerate(products):
        keyboard.append([InlineKeyboardButton(
            text=f"✏️ {product['name']}",
            callback_data=f"edit_{i}"
        )])

    keyboard.append([InlineKeyboardButton(text="🔙 НАЗАД", callback_data="back_to_admin")])

    await callback.message.edit_text(
        "✏️ Выберите товар для редактирования:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()


# Обработчик возврата в админ-панель
@dp.callback_query(F.data == "back_to_admin")
async def back_to_admin(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "🛠️ <b>АДМИН-ПАНЕЛЬ RE:DIESEL</b>\n\n"
        "Выберите действие:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# Обработчик выхода из админ-панели
@dp.callback_query(F.data == "exit_admin")
async def exit_admin(callback: types.CallbackQuery):
    await callback.message.edit_text("👋 До свидания!")
    await callback.answer()


# Запуск админ-панели
async def main():
    logger.info("Админ-панель RE:DIESEL запущена!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    import asyncio

    asyncio.run(main())