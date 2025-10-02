from aiogram import Router, types, Bot
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.exceptions import TelegramBadRequest
from aiogram.enums.chat_member_status import ChatMemberStatus

router = Router()

@router.message(CommandStart())
async def start_handler(message: types.Message, command: CommandObject):
    try:
        await message.answer(f"Hello, {message.from_user.full_name}! I'm a bot that helps you manage your VPN subscriptions.")
    except TelegramBadRequest as e:
        print(f"Failed to send message: {e}")