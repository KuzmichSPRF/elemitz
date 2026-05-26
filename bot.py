import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice, PreCheckoutQuery

# Токен вашего бота из BotFather
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
# URL, где хостится ваш index.html (обязательно HTTPS)
WEBAPP_URL = "https://your-domain.com/game/"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# 1. Реферальная система и запуск WebApp
@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    # Извлекаем параметр deep-link (например, t.me/Bot?start=ref_12345)
    args = command.args 
    user_id = message.from_user.id
    first_name = message.from_user.first_name

    if args and args.startswith("ref_"):
        referrer_id = args.split("_")[1]
        # TODO: Записать в БД (PostgreSQL/SQLite), что user_id приглашен referrer_id, начислить фишки.
        logging.info(f"User {user_id} was invited by {referrer_id}")
        await message.answer(f"Привет! Тебя пригласил игрок {referrer_id}. Вы оба получаете бонусные фишки!")
    else:
        await message.answer("Привет, пиксельный паучок! Готов покорить паутину?")

    # Клавиатура для запуска Mini App
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🕹 Играть", web_app=WebAppInfo(url=WEBAPP_URL))]
    ])
    
    # Кнопка для получения своей реферальной ссылки
    bot_info = await bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"
    
    await message.answer(
        f"Жми кнопку ниже, чтобы начать игру.\n\n"
        f"Твоя реферальная ссылка (приглашай друзей и получай фишки):\n`{ref_link}`",
        reply_markup=markup,
        parse_mode="Markdown"
    )


# 2. Интеграция Telegram Stars (генерация инвойса)
# Эту команду Mini App может триггерить через отправку данных или API вызов, 
# чтобы бот сгенерировал ссылку и отдал ее обратно во фронтенд.
@dp.message(F.text == "/buy_life")
async def send_stars_invoice(message: types.Message):
    """
    Генерация счета на покупку жизни за 1 Telegram Star (XTR).
    Для использования в WebApp можно использовать `create_invoice_link` 
    и передавать ссылку по API фронтенду.
    """
    prices = [LabeledPrice(label="Extra Life", amount=1)] # 1 Star
    
    # Создаем ссылку на инвойс, которую можно передать в tg.openInvoice()
    invoice_link = await bot.create_invoice_link(
        title="Дополнительная жизнь",
        description="Возродись на текущем месте и продолжи бить рекорды!",
        payload="extra_life_payload",
        currency="XTR", # Код валюты Telegram Stars
        prices=prices
    )
    
    # В данном примере просто отдаем ссылку пользователю. 
    # В реальной игре ваш FastAPI / Aiohttp сервер будет возвращать этот link по HTTP запросу от WebApp.
    await message.answer(f"Ссылка для оплаты: {invoice_link}")


# 3. Подтверждение готовности принять оплату (ОБЯЗАТЕЛЬНО ДЛЯ XTR)
@dp.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


# 4. Успешная оплата
@dp.message(F.successful_payment)
async def successful_payment_handler(message: types.Message):
    payment_info = message.successful_payment
    # TODO: Обновить баланс жизней пользователя в Базе Данных
    logging.info(f"User {message.from_user.id} bought Extra Life for {payment_info.total_amount} XTR")
    await message.answer("Оплата прошла успешно! Жизнь добавлена. Можешь продолжать игру в Mini App.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
