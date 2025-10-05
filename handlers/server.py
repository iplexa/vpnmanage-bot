from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton

from keyboards import ServerKeyboards

from utils import MessageUtils

from services import XuiService, TelegramLogger
from services.xui_service import XuiServer

router = Router()

@router.callback_query(F.data == 'manage_server')
async def server_manage_menu(callback: CallbackQuery, telegram_logger: TelegramLogger):
    await callback.answer()
    await telegram_logger.log_message(f"User {callback.from_user.id} accessed server management menu")
    
    keyboard = ServerKeyboards.get_server_keyboard()

    await MessageUtils.safe_edit_message(
        callback=callback,
        text="Выберите действие:",
        reply_markup=keyboard
    )

@router.callback_query(F.data == 'server_list')
async def show_server_list(callback: CallbackQuery, xui_service: XuiService, telegram_logger: TelegramLogger):
    await callback.answer()
    await telegram_logger.log_message(f"User {callback.from_user.id} requested server list")
    
    server_list: list[XuiServer] = xui_service.get_server_list()
    server_list_text = ""
    for server in server_list:
        server_list_text += f"Сервер {server.name} - Хост {server.hostname} - Порт {server.port}\n"

    keyboard = ServerKeyboards.get_main_menu_keyboard()

    await MessageUtils.safe_edit_message(
        callback=callback,
        text="Список серверов:\n"+server_list_text,
        reply_markup=keyboard
    )

@router.callback_query(F.data == 'server_status')
async def show_server_status(callback: CallbackQuery, xui_service: XuiService, telegram_logger: TelegramLogger):
    await callback.answer()
    await telegram_logger.log_message(f"User {callback.from_user.id} requested server status")

    
    server_list: list[XuiServer] = xui_service.get_server_list()
    server_status_text = ""
    for server in server_list:
        server_status_text += f"Сервер {server.hostname} - статус скоро будет\n"

    keyboard = ServerKeyboards.get_main_menu_keyboard()

    await MessageUtils.safe_edit_message(
        callback=callback,
        text="Список серверов:\n"+server_status_text,
        reply_markup=keyboard
    )