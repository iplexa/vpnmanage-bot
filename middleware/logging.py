from aiogram import BaseMiddleware


class LoggerMiddleware(BaseMiddleware):
    def __init__(self, telegram_logger):
        self.telegram_logger = telegram_logger

    async def __call__(self, handler, event, data):
        data['telegram_logger'] = self.telegram_logger
        return await handler(event, data)