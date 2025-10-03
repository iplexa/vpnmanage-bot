import asyncio

from aiogram import Bot, Dispatcher

from handlers import xui_router, main_router, server_router
from config import BOT_TOKEN
from services import XuiService 



async def main():
    # Инициализируем xui service
    xui_service = XuiService()

    # Создаем бота с настройками по умолчанию
    bot = Bot(token=str(BOT_TOKEN))
    dp = Dispatcher()
    
    dp['xui_service'] = xui_service

    dp.include_router(xui_router)
    dp.include_router(main_router)
    dp.include_router(server_router)



    await dp.start_polling(bot, polling_timeout=30)


if __name__ == "__main__":
    asyncio.run(main())
