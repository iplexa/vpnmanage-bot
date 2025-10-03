from aiogram import Bot, Dispatcher, types
from aiogram.types import CallbackQuery
from aiogram.exceptions import TelegramAPIError, TelegramNetworkError
import asyncio



class MessageUtils:
    async def safe_edit_message(callback: CallbackQuery, text: str, reply_markup=None, parse_mode='HTML'):
        """
        Безопасное редактирование сообщения с обработкой таймаутов]
        """
        try:
            await asyncio.wait_for(
                callback.message.edit_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                ),
                timeout=15.0
            )
            return True
        except asyncio.TimeoutError:
            print(f"Таймаут при редактировании сообщения для пользователя {callback.from_user.id}")
            return False
        except TelegramNetworkError as e:
            print(f"Сетевая ошибка при редактировании сообщения: {e}")
            return False
        except TelegramAPIError as e:
            print(f"Ошибка API при редактировании сообщения: {e}")
            return False
        except Exception as e:
            print(f"Ошибка при редактировании сообщения: {e}")
            return False