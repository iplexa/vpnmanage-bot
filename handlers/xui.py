from py3xui import Client, AsyncApi, Inbound

from aiogram import Router, types, Bot
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.exceptions import TelegramBadRequest
from aiogram.enums.chat_member_status import ChatMemberStatus


router = Router()



@router.message(Command("client"))
async def get_client(message: types.Message):
    pass
    # TODO: return client