# import asyncio
# import traceback
# from datetime import datetime
# from typing import Optional
# from aiogram import Bot
# from aiogram.exceptions import TelegramNetworkError, TelegramAPIError


# class TelegramLogger:
#     def __init__(self, bot: Bot, admin_id: int):
#         self.bot = bot
#         self.admin_id = admin_id

#     async def _send_message(self, message: str, parse_mode: str = "HTML") -> bool:
#         if not self.admin_id:
#             return False

#         try:
#             await asyncio.wait_for(
#                 self.bot.send_message(
#                     chat_id=self.admin_id,
#                     text=message,
#                     parse_mode=parse_mode
#                 ),
#                 timeout=10.0
#             )
#             return True
#         except asyncio.TimeoutError:
#             print("⏳ Таймаут при отправке логов админу")
#         except TelegramNetworkError as e:
#             print(f"🌐 Сетевая ошибка при отправке логов: {e}")
#         except TelegramAPIError as e:
#             print(f"🚨 Ошибка API при отправке логов: {e}")
#         except Exception as e:
#             print(f"❌ Неизвестная ошибка при отправке логов: {e}")
#         return False

#     async def log_error(self, error_message: str, exception: Optional[Exception] = None) -> bool:

#         timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         message = f"🚨 <b>ОШИБКА</b> [{timestamp}]\n\n{error_message}"

#         if exception:
#             message += f"\n\n<code>{traceback.format_exc()}</code>"

#         return await self._send_message(message)

#     async def log_user_action(self, user_id: int, action: str) -> bool:
#         timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         message = (
#             f"👤 <b>Действие пользователя</b>\n"
#             f"🆔 {user_id}\n"
#             f"📝 {action}\n"
#             f"⏰ {timestamp}"
#         )
#         return await self._send_message(message)

#     async def log_command(self, user_id: int, command: str) -> bool:
#         timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         message = (
#             f"💬 <b>Команда</b>\n"
#             f"🆔 {user_id}\n"
#             f"📌 {command}\n"
#             f"⏰ {timestamp}"
#         )
#         return await self._send_message(message)

#     async def log_system(self, event: str) -> bool:

#         timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         message = (
#             f"⚙️ <b>Системное событие</b>\n"
#             f"📝 {event}\n"
#             f"⏰ {timestamp}"
#         )
#         return await self._send_message(message)


# telegram_logger: Optional[TelegramLogger] = None


# def init_logger(bot: Bot, admin_id: int):
#     global telegram_logger
#     telegram_logger = TelegramLogger(bot, admin_id)


# def get_logger() -> Optional[TelegramLogger]:
#     return telegram_logger
