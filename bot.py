import asyncio

from aiogram import Bot, Dispatcher
from datetime import datetime

from handlers import xui_router, main_router, server_router
from config import BOT_TOKEN
from services import XuiService, TelegramLogger

from middleware import DependenciesMiddleware, LoggerMiddleware




async def main():
    # Инициализируем xui service
    xui_service = XuiService()


    # Создаем бота с настройками по умолчанию
    bot = Bot(token=str(BOT_TOKEN))

    telegram_logger = TelegramLogger(bot=bot)

    dp = Dispatcher()
    
    dp.update.outer_middleware(DependenciesMiddleware(xui_service))
    dp.update.outer_middleware(LoggerMiddleware(telegram_logger))

    dp.include_router(xui_router)
    dp.include_router(main_router)
    dp.include_router(server_router)

    print(f"{datetime.now().ctime()} - Bot started")
    await dp.start_polling(bot, polling_timeout=30)


if __name__ == "__main__":
    asyncio.run(main())
