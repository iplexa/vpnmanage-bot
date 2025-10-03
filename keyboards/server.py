from aiogram.types import (
  KeyboardButton, ReplyKeyboardRemove,
  ReplyKeyboardMarkup,InlineKeyboardMarkup, InlineKeyboardButton
  )



class ServerKeyboards:
    MAIN_MENU_BUTTON = InlineKeyboardButton(text='Главное меню', callback_data = 'main_menu')
    SERVER_MAIN_MENU_BUTTON = InlineKeyboardButton(text='На главную', callback_data='manage_server')
    SERVER_LIST_BUTTON = InlineKeyboardButton(text='Список серверов', callback_data='server_list')
    SERVER_STATUS_BUTTON = InlineKeyboardButton(text='Состояние сервера', callback_data='server_status')

    @classmethod
    def get_server_keyboard(cls):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            cls.SERVER_LIST_BUTTON,
            cls.SERVER_STATUS_BUTTON
        ]])
        return keyboard
    
    @classmethod
    def get_main_menu_keyboard(cls):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            cls.SERVER_MAIN_MENU_BUTTON
        ]])
        return keyboard

    


