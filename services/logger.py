import logging

from aiogram import Bot
from aiogram.exceptions import TelegramNetworkError, TelegramAPIError

from datetime import datetime

from config import ADMIN_LOG_CHAT




class TelegramLogger:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.admin_chat_id = int(ADMIN_LOG_CHAT)

        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        # self.thread_ids = THREAD_IDS
        
    async def log_message(self, text: str):
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            formatted_text = f"[{timestamp}] {text}"
            
            await self.bot.send_message(chat_id=self.admin_chat_id, text=formatted_text)
            self.logger.info(f"Log message sent: {formatted_text}")

        
        except (TelegramNetworkError, TelegramAPIError) as e:
            self.logger.error(f"Failed to send log message: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected error while sending log message: {e}")