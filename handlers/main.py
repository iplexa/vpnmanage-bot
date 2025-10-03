from aiogram import Router, types, Bot, F
from aiogram.types import CallbackQuery
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.exceptions import TelegramBadRequest
from aiogram.enums.chat_member_status import ChatMemberStatus

from keyboards import MainKeyboards

router = Router()

@router.callback_query(F.data == 'main_menu')
@router.message(CommandStart())
async def start_handler(message: types.Message, command: CommandObject):
    print('Start handler called')
    try:
        await message.answer(f"Hello, {message.from_user.full_name}!", reply_markup=MainKeyboards.get_additional_main_keyboard(message.from_user.username))
    except TelegramBadRequest as e:
        print(f"Failed to send message: {e}")