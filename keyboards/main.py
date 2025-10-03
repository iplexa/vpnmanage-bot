from aiogram.types import (
  KeyboardButton, ReplyKeyboardRemove,
  ReplyKeyboardMarkup,InlineKeyboardMarkup, InlineKeyboardButton
  )

class MainKeyboards:
    # COMMAND_LIST_BUTTON = InlineKeyboardButton(text='Команды', callback_data = 'command_list')
    SERVER_MANAGE_BUTTON = InlineKeyboardButton(text='Управление серверами', callback_data='manage_server')
    USERS_MANAGE_BUTTON = InlineKeyboardButton(text='Управление пользователями', callback_data='manage_users')

    @classmethod
    def get_main_keyboard(cls):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            cls.SERVER_MANAGE_BUTTON,
            cls.USERS_MANAGE_BUTTON
        ]])
        return keyboard
    
    @classmethod
    def get_additional_main_keyboard(cls, name: str) -> InlineKeyboardMarkup:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            cls.SERVER_MANAGE_BUTTON,
            cls.USERS_MANAGE_BUTTON
        ],[
            InlineKeyboardButton(text=f'Test {name} button', callback_data=f'test_{name}_callback')
        ]])
        return keyboard

