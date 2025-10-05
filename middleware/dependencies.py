from aiogram import BaseMiddleware
from services import XuiService

class DependenciesMiddleware(BaseMiddleware):
    def __init__(self, xui_service: XuiService):
        self.xui_service = xui_service
        super().__init__()

    async def __call__(self, handler, event, data):
        data['xui_service'] = self.xui_service
        return await handler(event, data)