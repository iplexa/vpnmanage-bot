import asyncio




from aiogram import Bot, Dispatcher


from app.handlers import xuirouter

from config import BOT_TOKEN



async def main():
    
    # Создаем бота с настройками по умолчанию
    bot = Bot(token=str(BOT_TOKEN))
    dp = Dispatcher()
    

    dp.include_router(xuirouter)


    await dp.start_polling(bot, polling_timeout=30)


if __name__ == "__main__":
    asyncio.run(main())
