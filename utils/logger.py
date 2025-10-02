import logging

from aiogram import Bot
from aiogram.exceptions import TelegramNetworkError, TelegramAPIError

from datetime import datetime

from config import ADMIN_LOG_CHAT




class TelegramLogger:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.admin_chat_id = ADMIN_LOG_CHAT
        # self.thread_ids = THREAD_IDS


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

logger.log()