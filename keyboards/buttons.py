from aiogram.types import (
  KeyboardButton, ReplayKeyboardRemove,
  ReplayKeyboardMarkup,InlineKeyboardMarkup, InlineKeyboardButton
  )




INBOUND_LIST_BUTTON = InlineKeyboardButton(text='Инбаунды', callback_data = 'inbound_list')
SERVER_STATUS_BUTTON = InlineKeyboardButton(text='Состояние сервера', callback_data = 'server_status')
COMMAND_LIST_BUTTON = InlineKeyboardButton(text='Команды', callback_data = 'command_list')
ALL_CLIENTS_LIST_BUTTON =InlineKeyboardButton(text='Все клиенты', callback_data = 'all_clients')
USAGE_REPORT_MESSAGE_BUTTON = InlineKeyboardButton(text='Отчет об использовании', callback_data = 'usage_report')
BACKUP_BD_GET_BUTTON = InlineKeyboardButton(text='Бэкап БД', callback_data = 'get_backup')
DEPLATE_SOON_GET_BUTTON = InlineKeyboardButton(text='Скоро конец', callback_data = 'deplate_soon')
ONLINE_USERS_STATUS_BUTTON = InlineKeyboardButton(text='Онлайн', callback_data = 'online_users_status')
ADD_CLIENT_CH_EMAIL_BUTTON = InlineKeyboardButton(text='Email', callback_data = 'add_client_ch_default_email')
ADD_CLIENT_CH_ID_BUTTON = InlineKeyboardButton(text='Email', callback_data = 'add_client_ch_default_id')
ADD_CLIENT_CH_EXP_BUTTON = InlineKeyboardButton(text='Дата окончания', callback_data = 'add_client_ch_default_exp')
ADD_CLIENT_SUBMIT_DISABLE_BUTTON = InlineKeyboardButton(text='Добавит отключенным', callback_data = 'add_clietn_submin_disable')
ADD_CLIENT_SUBMIT_ENABLE_BUTTON = InlineKeyboardButton(text='Добавит включенным', callback_data = 'add_clietn_submin_enable')
